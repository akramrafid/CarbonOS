from rest_framework.decorators import api_view, parser_classes, permission_classes, throttle_classes
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework import status
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
import os
import requests
from . import telemetry
from .models import Diagnosis, AgronomistReview, CarbonTelemetry, RejectedTelemetry
from django.db.models import Count, Q
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from .risk_engine import calculate_disease_risk

_BASE_INF = os.getenv("INFERENCE_SERVICE_URL") or os.getenv("FASTAPI_URL") or "http://127.0.0.1:8000"
FASTAPI_URL = _BASE_INF.rstrip("/") if _BASE_INF.rstrip("/").endswith("/predict") else f"{_BASE_INF.rstrip('/')}/predict"
MAX_IMAGE_UPLOAD_BYTES = 10 * 1024 * 1024
NO_TREATMENT_BN = "এখানে চিকিৎসার পরামর্শ দেওয়া হয় না। কোনো ব্যবস্থা নেওয়ার আগে কৃষি সম্প্রসারণ কর্মকর্তার সাথে কথা বলুন।"
NO_WEATHER = {'index': None, 'summary_bn': "আবহাওয়ার তথ্য পাওয়া যায়নি।", 'valid_until': None}


def own(queryset, user):
    """A farmer sees only their own rows; staff see all."""
    return queryset if user.is_staff else queryset.filter(owner=user)


class AuthRateThrottle(AnonRateThrottle):
    scope = 'auth'


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser])
def diagnose(request):
    # Phase 9: Broadcast processing status scoped to authenticated user
    channel_layer = get_channel_layer()
    ws_group = f"inference_updates_user_{request.user.id}"
    if channel_layer:
        try:
            async_to_sync(channel_layer.group_send)(
                ws_group,
                {'type': 'send_status', 'status': 'processing'}
            )
        except Exception:
            pass  # WebSocket broadcast is best-effort

    image = request.FILES.get('image')
    species = request.data.get('species')
    field_id = request.data.get('field_id')
    gps_lat = request.data.get('gps_lat')
    gps_lng = request.data.get('gps_lng')

    if not image or not species:
        return Response({"error": "image and species are required"}, status=status.HTTP_400_BAD_REQUEST)

    if getattr(image, "size", 0) > MAX_IMAGE_UPLOAD_BYTES:
        return Response({"error": "Image file exceeds maximum limit of 10MB."}, status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)

    try:
        image_bytes = image.read(MAX_IMAGE_UPLOAD_BYTES + 1)
        if len(image_bytes) > MAX_IMAGE_UPLOAD_BYTES:
            return Response({"error": "Image file exceeds maximum limit of 10MB."}, status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)
        # Forward the image to the FastAPI service with verified authorization header (never forge operator token)
        files = {'image': (image.name, image_bytes, image.content_type or 'image/jpeg')}
        data = {'species': species}
        headers = {}
        client_auth = request.headers.get("Authorization")
        service_token = os.getenv("INTERNAL_INFERENCE_BEARER_TOKEN", "").strip()
        if client_auth and client_auth.startswith("Bearer "):
            headers["Authorization"] = client_auth
        elif service_token:
            headers["Authorization"] = f"Bearer {service_token}"
        else:
            # [COMMENTED OUT FOR PERSONAL REFERENCE — hardcoded fallback minted operator access on inference service]
            # headers["Authorization"] = "Bearer demo-token-operator"
            return Response({"error": "Missing Authorization bearer token for inference service."}, status=status.HTTP_401_UNAUTHORIZED)
        
        fastapi_response = requests.post(FASTAPI_URL, files=files, data=data, headers=headers, timeout=20)
        
        if fastapi_response.status_code != 200:
            return Response({"error": "Inference service error"}, status=status.HTTP_502_BAD_GATEWAY)
            
        result = fastapi_response.json()
        
        unavailable = result.get("status") == "MODEL_UNAVAILABLE"
        text_bn = result.get('message_bn', NO_TREATMENT_BN) if unavailable else NO_TREATMENT_BN

        diag = Diagnosis.objects.create(
            owner=request.user,
            species=result.get('species', species),
            disease="Diagnosis Unavailable" if unavailable else (result.get('disease') or "Not identified"),
            confidence=0.0 if unavailable else result.get('confidence'),
            severity="unknown" if unavailable else (result.get('severity') or "not_assessed"),
            needs_agronomist_review=True,
            field_id=field_id,
            model_version=str(request.data.get('model_version', 'unrecorded'))[:50],
            treatment_shown=text_bn,
        )

        weather = NO_WEATHER
        if gps_lat and gps_lng and not unavailable:
            try:
                risk_index, summary_bn, _ = calculate_disease_risk(float(gps_lat), float(gps_lng), diag.species)
                weather = {'index': risk_index, 'summary_bn': summary_bn, 'valid_until': None}
            except (TypeError, ValueError):
                pass

        contract_payload = {
            'diagnosis_id': str(diag.id),
            'species': diag.species,
            'disease': diag.disease,
            'confidence': diag.confidence,
            'severity': diag.severity,
            'needs_agronomist_review': True,
            'heatmap_url': result.get('heatmap_url'),
            'treatment_plan': {'text_bn': text_bn, 'voice_url': None},
            'weather_risk': weather,
            'status': 'MODEL_UNAVAILABLE' if unavailable else 'EXPERIMENTAL',
        }

        # Phase 9: Broadcast done status to authenticated user group
        if channel_layer:
            try:
                async_to_sync(channel_layer.group_send)(
                    ws_group,
                    {'type': 'send_status', 'status': 'done'}
                )
            except Exception:
                pass
            
        return Response(contract_payload, status=status.HTTP_200_OK)
        
    except requests.exceptions.RequestException:
        return Response({"error": "Failed to connect to inference service."}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_journal(request):
    """
    Returns a list of past diagnoses for the current farmer/field.
    Acts as a crop health journal showing diagnosis history.
    """
    field_id = request.query_params.get('field_id', None)
    try:
        limit = max(1, min(int(request.query_params.get('limit', 20)), 100))
    except (TypeError, ValueError):
        return Response({"error": "limit must be an integer"}, status=status.HTTP_400_BAD_REQUEST)
    
    queryset = own(Diagnosis.objects.all(), request.user).order_by('-created_at')
    if field_id:
        queryset = queryset.filter(field_id=field_id)
    
    diagnoses = queryset[:limit]
    
    journal_entries = []
    for d in diagnoses:
        entry = {
            'diagnosis_id': str(d.id),
            'species': d.species,
            'disease': d.disease,
            'confidence': d.confidence,
            'severity': d.severity,
            'carbon_asset_risk': d.carbon_asset_risk,
            'created_at': d.created_at.isoformat(),
            'field_id': d.field_id,
            'needs_agronomist_review': d.needs_agronomist_review,
        }
        # Include agronomist review if exists
        try:
            review = d.agronomist_review
            entry['agronomist_review'] = {
                'agronomist_id': review.agronomist_id,
                'verified_disease': review.verified_disease,
                'review_notes': review.review_notes,
                'reviewed_at': review.reviewed_at.isoformat(),
            }
        except AgronomistReview.DoesNotExist:
            entry['agronomist_review'] = None
            
        journal_entries.append(entry)
    
    return Response({
        'count': len(journal_entries),
        'entries': journal_entries
    }, status=status.HTTP_200_OK)

@api_view(['POST'])
@permission_classes([IsAdminUser])
def agronomist_review(request, diagnosis_id):
    """
    Allows an agronomist to submit a review/correction for a diagnosis.
    """
    try:
        diagnosis = Diagnosis.objects.get(id=diagnosis_id)
    except Diagnosis.DoesNotExist:
        return Response({"error": "Diagnosis not found"}, status=status.HTTP_404_NOT_FOUND)
    
    agronomist_id = request.user.get_username()  # the signed-in reviewer, never a name from the request
    verified_disease = request.data.get('verified_disease')
    confidence_override = request.data.get('confidence_override')
    review_notes = request.data.get('review_notes', '')
    
    if not verified_disease:
        return Response(
            {"error": "verified_disease is required"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    review, created = AgronomistReview.objects.update_or_create(
        diagnosis=diagnosis,
        defaults={
            'agronomist_id': agronomist_id,
            'verified_disease': verified_disease,
            'confidence_override': confidence_override,
            'review_notes': review_notes,
        }
    )
    
    # Update the diagnosis review flag
    diagnosis.needs_agronomist_review = False
    diagnosis.save()
    
    return Response({
        'status': 'reviewed',
        'diagnosis_id': str(diagnosis.id),
        'verified_disease': review.verified_disease,
        'reviewed_at': review.reviewed_at.isoformat(),
    }, status=status.HTTP_200_OK)

@api_view(['GET'])
def get_carbon_health_trends(request):
    """
    Counts of the caller's own fruit-tree diagnoses by region. Staff see every farmer's.
    """
    tier_b_species = ['mango', 'jackfruit', 'guava', 'citrus']
    
    trends = own(Diagnosis.objects.filter(species__in=tier_b_species), request.user).values('region').annotate(
        total_diagnoses=Count('id'),
        at_risk=Count('id', filter=Q(carbon_asset_risk=True))
    )
    
    # Calculate percentages
    result = []
    for t in trends:
        total = t['total_diagnoses']
        at_risk = t['at_risk']
        percentage = (at_risk / total * 100) if total > 0 else 0
        result.append({
            "region": t['region'],
            "total_diagnoses": total,
            "at_risk_count": at_risk,
            "risk_percentage": round(percentage, 2)
        })
        
    return Response(result, status=status.HTTP_200_OK)

REJECTED_PER_PERSON = 1000  # ponytail: newest 1,000 refused readings per person, a table of its own quota if that is ever too few


@api_view(['POST'])
def save_telemetry(request):
    """
    Stores a hand-entered air reading, or refuses it with a reason per field and keeps what was sent as evidence.
    """
    data = request.data if hasattr(request.data, "get") else {}
    values, reasons = telemetry.check(data)
    if reasons:
        # repr, not JSON: it can write down everything, also NaN and characters a database refuses
        RejectedTelemetry.objects.create(owner=request.user, reasons=reasons, received=repr(request.data)[:2000])
        kept = RejectedTelemetry.objects.filter(owner=request.user).order_by("-received_at", "-id").values_list("id", flat=True)[:REJECTED_PER_PERSON]
        RejectedTelemetry.objects.filter(owner=request.user).exclude(id__in=list(kept)).delete()
        return Response({"error": "The reading was not stored", "reasons": reasons,
                         "expected": {f: {"min": low, "max": high, "unit": unit} for f, (low, high, unit, _) in telemetry.FIELDS.items()}},
                        status=status.HTTP_400_BAD_REQUEST)
    reading = CarbonTelemetry.objects.create(owner=request.user, **values)
    return Response({"status": "success", "id": str(reading.id), "timestamp": reading.timestamp.isoformat(),
                     "measured_at": reading.measured_at.isoformat()}, status=status.HTTP_201_CREATED)


@api_view(['GET'])
def get_telemetry_history(request):
    """
    The newest 50 usable readings. Rows from before the checks can hold values that are no measurement (even infinity, which
    JSON cannot carry): they stay in the database, are left out here, and their number is in X-Readings-Left-Out.
    """
    result, left_out = [], 0
    for r in own(CarbonTelemetry.objects.all(), request.user).order_by('-timestamp').iterator(chunk_size=200):
        if not telemetry.usable(r):
            left_out += 1
            continue
        result.append({
            "id": str(r.id),
            "timestamp": r.timestamp.isoformat(),
            "measured_at": r.measured_at.isoformat() if r.measured_at else None,
            "temperature": r.temperature,
            "humidity": r.humidity,
            "air_quality": r.air_quality,
            "co2": r.co2
        })
        if len(result) == 50:
            break
    return Response(result, status=status.HTTP_200_OK, headers={"X-Readings-Left-Out": str(left_out)})


@api_view(['GET'])
def get_current_weather(request):
    """
    Proxy weather endpoint with caching (10 minutes) and Open-Meteo fallback.
    Prevents leaking third-party API keys to client-side bundles.
    """
    location = request.query_params.get('location', 'Dhaka').strip()
    lat = request.query_params.get('lat')
    lon = request.query_params.get('lon')

    cache_key = f"weather_current_{location.lower()}_{lat}_{lon}"
    cached_data = None
    try:
        from django.core.cache import cache
        cached_data = cache.get(cache_key)
    except Exception:
        pass

    if cached_data:
        return Response(cached_data, status=status.HTTP_200_OK)

    CITY_COORDS = {
        "dhaka": {"lat": 23.8103, "lon": 90.4125},
        "rajshahi": {"lat": 24.3636, "lon": 88.6241},
        "sylhet": {"lat": 24.8949, "lon": 91.8687},
        "chittagong": {"lat": 22.3569, "lon": 91.7832},
        "khulna": {"lat": 22.8456, "lon": 89.5403},
        "barisal": {"lat": 22.7010, "lon": 90.3535},
        "rangpur": {"lat": 25.7439, "lon": 89.2752},
        "mymensingh": {"lat": 24.7471, "lon": 90.4203},
    }

    selected_coords = CITY_COORDS.get(location.lower())
    if selected_coords is None and not (lat and lon):
        return Response({"error": "Unknown place. Send lat and lon."}, status=status.HTTP_400_BAD_REQUEST)
    selected_coords = selected_coords or {}
    try:
        resolved_lat = float(lat) if lat else selected_coords["lat"]
        resolved_lon = float(lon) if lon else selected_coords["lon"]
    except (TypeError, ValueError):
        return Response({"error": "Invalid lat/lon coordinates"}, status=status.HTTP_400_BAD_REQUEST)
    if not (-90.0 <= resolved_lat <= 90.0 and -180.0 <= resolved_lon <= 180.0):
        return Response({"error": "Coordinates out of valid latitude/longitude bounds"}, status=status.HTTP_400_BAD_REQUEST)

    api_key = os.getenv("OPENWEATHER_API_KEY", "")
    weather_payload = None

    # 1. Try OpenWeatherMap if key is configured
    if api_key:
        try:
            url = f"https://api.openweathermap.org/data/2.5/weather?lat={resolved_lat}&lon={resolved_lon}&units=metric&appid={api_key}"
            resp = requests.get(url, timeout=5)
            if resp.status_code == 200:
                data = resp.json()
                weather_payload = {
                    "temp": round(data['main']['temp']),
                    "humidity": data['main']['humidity'],
                    "description": data['weather'][0]['description'],
                    "icon": data['weather'][0]['icon'],
                    "wind": data.get('wind', {}).get('speed', 0),
                    "source": "OpenWeather API (Proxied)",
                }
        except Exception as e:
            print(f"[Weather Proxy] OpenWeatherMap request failed: {type(e).__name__}")

    # 2. Fallback to Open-Meteo (free, keyless, reliable)
    if not weather_payload:
        try:
            meteo_url = f"https://api.open-meteo.com/v1/forecast?latitude={resolved_lat}&longitude={resolved_lon}&current=temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code&timezone=auto"
            resp = requests.get(meteo_url, timeout=5)
            if resp.status_code == 200:
                data = resp.json()
                current = data.get("current", {})
                w_code = current.get("weather_code", 0)
                desc = "Clear sky" if w_code == 0 else "Partly cloudy" if w_code < 4 else "Overcast" if w_code < 50 else "Rain"
                icon_code = "01d" if w_code == 0 else "02d" if w_code < 4 else "04d" if w_code < 50 else "10d"
                weather_payload = {
                    "temp": round(current["temperature_2m"]),
                    "humidity": current["relative_humidity_2m"],
                    "description": desc,
                    "icon": icon_code,
                    "wind": current.get("wind_speed_10m"),
                    "source": "Open-Meteo (Keyless Fallback)",
                }
        except Exception as e:
            print(f"[Weather Proxy] Open-Meteo request failed: {type(e).__name__}")

    if not weather_payload:
        return Response({"error": "Weather data is unavailable right now."}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

    try:
        from django.core.cache import cache
        cache.set(cache_key, weather_payload, timeout=600)
    except Exception:
        pass

    return Response(weather_payload, status=status.HTTP_200_OK)



# --- Phase 1.3: Secure Server-Side Farmer Authentication ---
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User

@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([AuthRateThrottle])
def register_farmer(request):
    """
    Registers a farmer account with secure salted password hashing (PBKDF2/argon2).
    Sets secure session cookie and returns profile metadata (no passwords or hashes).
    """
    name = request.data.get('name', '').strip()
    phone = request.data.get('phone', '').strip()
    password = request.data.get('password', '')
    language = request.data.get('language', 'bn')

    if not name or not phone or not password:
        return Response({"error": "name, phone, and password are required"}, status=status.HTTP_400_BAD_REQUEST)

    try:
        validate_password(password)
    except DjangoValidationError as exc:
        return Response({"error": " ".join(exc.messages)}, status=status.HTTP_400_BAD_REQUEST)

    user = User.objects.filter(username=phone).first()
    if user:
        return Response({"error": "An account with this phone number already exists"}, status=status.HTTP_409_CONFLICT)

    user = User.objects.create_user(username=phone, password=password, first_name=name)
    user.save()

    # Log in user to establish secure server-side session
    login(request, user)
    request.session['farmer_language'] = language
    request.session.modified = True

    return Response({
        "status": "success",
        "profile": {
            "name": name,
            "phone": phone,
            "language": language,
            "registered_at": user.date_joined.isoformat(),
        }
    }, status=status.HTTP_201_CREATED)


@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([AuthRateThrottle])
def login_farmer(request):
    """
    Authenticates a farmer using phone number and password.
    """
    phone = request.data.get('phone', '').strip()
    password = request.data.get('password', '')

    if not phone or not password:
        return Response({"error": "phone and password are required"}, status=status.HTTP_400_BAD_REQUEST)

    user = authenticate(request, username=phone, password=password)
    if not user:
        return Response({"error": "Invalid phone number or password"}, status=status.HTTP_401_UNAUTHORIZED)

    login(request, user)
    return Response({
        "status": "success",
        "profile": {
            "name": user.first_name,
            "phone": user.username,
            "language": request.session.get('farmer_language', 'bn'),
        }
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([AllowAny])
def get_farmer_me(request):
    """
    Returns current authenticated farmer profile from session.
    """
    if request.user.is_authenticated:
        return Response({
            "authenticated": True,
            "profile": {
                "name": request.user.first_name,
                "phone": request.user.username,
                "language": request.session.get('farmer_language', 'bn'),
            }
        }, status=status.HTTP_200_OK)
    return Response({"authenticated": False}, status=status.HTTP_200_OK)


@api_view(['POST'])
def logout_farmer(request):
    """
    Clears session and logs out farmer.
    """
    logout(request)
    return Response({"status": "success", "message": "Logged out successfully"}, status=status.HTTP_200_OK)
