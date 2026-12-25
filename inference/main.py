import sys
import os
# Cap numeric thread pools before numpy/openblas/numexpr import to avoid excess arena memory on small containers
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("NUMEXPR_NUM_THREADS", "1")
import io
import base64
import json
import logging
import threading
import time
import uuid
import requests
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = 10_000_000
from fastapi import FastAPI, File, UploadFile, Form, HTTPException, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from dotenv import load_dotenv

# Add inference directory and backend directory to sys.path BEFORE local package imports
inference_dir = os.path.dirname(os.path.abspath(__file__))
if inference_dir not in sys.path:
    sys.path.insert(0, inference_dir)

backend_dir = os.path.join(inference_dir, '../backend')
if backend_dir not in sys.path:
    sys.path.append(backend_dir)

# Load environment variables from .env
env_path = os.path.join(inference_dir, '.env')
load_dotenv(dotenv_path=env_path)

from carbon_monitoring.auth import CarbonUser, get_current_user
from esg_rag.capabilities import capability
from carbon_monitoring.rate_limiter import rate_limit_predict
from carbon_monitoring.router import router as carbon_router
from carbon_monitoring.spine_router import router as dmrv_spine_router
from carbon_monitoring.biochar_router import router as dmrv_biochar_router
from carbon_monitoring.forestry_router import router as dmrv_forestry_router
from carbon_monitoring.solar_router import router as dmrv_solar_router
from carbon_monitoring.database import init_db
import carbon_monitoring.models  # ensure models are registered on Base.metadata
from esg_rag.router import plain_refusals, router as esg_router
import esg_rag.models  # ensure ESG RAG models are registered on Base.metadata
from esg_rag.database import init_db as init_esg_db

# Create database tables on startup (no-op if they already exist)
init_db()
init_esg_db()

is_prod = os.getenv("ESG_ENV") == "production" or os.getenv("CARBON_ENV") == "production"
if os.getenv("ESG_ENV") == "production":
    from esg_app import validate_config as validate_esg_config
    validate_esg_config()

app = FastAPI(
    title="Farmer's AI Inference Service",
    docs_url=None if is_prod else "/docs",
    redoc_url=None,
)

log = logging.getLogger("carbonos.inference")

# Startup validation for environment configuration
@app.on_event("startup")
async def startup_event():
    # [COMMENTED OUT FOR PERSONAL REFERENCE — hard crash when GEMINI_API_KEY was absent broke offline/local checkpoint inference]
    # required_env_vars = ["GEMINI_API_KEY"]
    # for var in required_env_vars:
    #     if not os.getenv(var):
    #         raise RuntimeError(f"Missing critical environment variable: {var}")
    if not os.getenv("GEMINI_API_KEY"):
        if os.getenv("REQUIRE_GEMINI_KEY", "").lower() == "true":
            raise RuntimeError("Missing required environment variable: GEMINI_API_KEY")
        log.warning("GEMINI_API_KEY is unset; cloud LLM/vision fallback unavailable unless local checkpoint or deterministic RAG fallback serves.")
    if is_prod:
        from esg_rag.auth import get_jwt_secret
        if not get_jwt_secret() and not os.getenv("ESG_AUTH_JWKS_URL"):
            raise RuntimeError("Production deployment requires ESG_AUTH_JWT_SECRET or ESG_AUTH_JWKS_URL")

# Tighten CORS: bearer-token API, disallow wildcard/cookies and expose download headers
allowed_origins_str = os.getenv(
    "ALLOWED_ORIGINS", 
    "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000,https://carbon-os-beta.vercel.app"
)
allowed_origins = [orig.strip() for orig in allowed_origins_str.split(",") if orig.strip()]


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    request_id = request.headers.get("x-request-id", "")[:64] or uuid.uuid4().hex
    started = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        log.exception("unhandled error request_id=%s path=%s", request_id, request.url.path)
        response = JSONResponse({"detail": "Internal error", "request_id": request_id}, status_code=500)
    response.headers["X-Request-Id"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    log.info(json.dumps({
        "service": "carbonos-inference",
        "request_id": request_id,
        "method": request.method,
        "path": request.url.path,
        "status": response.status_code,
        "latency_ms": round((time.perf_counter() - started) * 1000, 1),
    }))
    return response

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    # allow_credentials=True,  # [COMMENTED OUT FOR PERSONAL REFERENCE — unnecessary with Authorization Bearer headers]
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Organization-Id", "X-Request-Id", "X-VVB-Token"],
    expose_headers=["X-Request-Id", "X-Content-SHA256", "Content-Disposition", "X-Page-Count", "X-Coord-Width", "X-Coord-Height"],
)

app.include_router(carbon_router)
app.include_router(dmrv_spine_router)
app.include_router(dmrv_biochar_router)
app.include_router(dmrv_forestry_router)
app.include_router(dmrv_solar_router)
app.include_router(esg_router)
plain_refusals(app)

# Lazy-loaded Farmers AI local checkpoint state (avoids importing torch/cv2 & EfficientNet-B3 at boot)
SPECIES_COUNTS = {
    'rice': 4, 'potato': 3, 'tomato': 10, 'maize': 4,
    'mango': 8, 'jackfruit': 3, 'guava': 5, 'citrus': 5
}
model_path = os.path.join(os.path.dirname(__file__), '../backend/multi_head_farmer_ai.pth')
device = None
model = None
transform = None
checkpoint_loaded = False
_model_initialized = False

# Thread-safe Grad-CAM & lazy-load lock (avoids concurrent race conditions)
_model_lock = threading.Lock()


def _ensure_farmer_model():
    """Load PyTorch/torchvision/EfficientNet-B3 only if a trained checkpoint exists on disk."""
    global device, model, transform, checkpoint_loaded, _model_initialized
    if _model_initialized:
        return model, device, transform, checkpoint_loaded
    with _model_lock:
        if _model_initialized:
            return model, device, transform, checkpoint_loaded
        _model_initialized = True
        if not os.path.exists(model_path):
            print(f"Notice: Checkpoint {model_path} not found. Local PyTorch model skipped to conserve memory.")
            checkpoint_loaded = False
            return None, None, None, False
        try:
            import torch
            import torchvision.transforms as tv_transforms
            from ml_pipeline.model import MultiHeadFarmerAIModel

            device = torch.device('cpu')
            m = MultiHeadFarmerAIModel(SPECIES_COUNTS)
            m.load_state_dict(torch.load(model_path, map_location=device, weights_only=True))
            m.eval()
            model = m
            transform = tv_transforms.Compose([
                tv_transforms.Resize(256),
                tv_transforms.CenterCrop(224),
                tv_transforms.ToTensor(),
                tv_transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
            ])
            checkpoint_loaded = True
            print(f"Loaded trained Farmers AI checkpoint from {model_path}")
        except Exception as e:
            print(f"Warning: Failed to load checkpoint from {model_path}: {e}")
            model = None
            checkpoint_loaded = False
        return model, device, transform, checkpoint_loaded


class GradCamExtractor:
    def __init__(self, target_layer):
        self.target_layer = target_layer
        self.activations = None
        self.gradients = None
        self._fwd_handle = None

    def _save_gradient(self, grad):
        self.gradients = grad

    def _forward_hook(self, module, input, output):
        self.activations = output
        if output.requires_grad:
            output.register_hook(self._save_gradient)

    def __enter__(self):
        self._fwd_handle = self.target_layer.register_forward_hook(self._forward_hook)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._fwd_handle:
            self._fwd_handle.remove()

DISEASE_MAPS = {
    'rice': ["bacterialblight", "blast", "brownspot", "tungro"],
    'potato': ["early_blight", "healthy", "late_blight"],
    'tomato': ["bacterial_spot", "early_blight", "healthy", "late_blight", "leaf_mold", "septoria_leaf_spot", "spider_mites_two-spotted_spider_mite", "target_spot", "tomato_mosaic_virus", "tomato_yellow_leaf_curl_virus"],
    'maize': ["cercospora_leaf_spot_gray_leaf_spot", "common_rust", "healthy", "northern_leaf_blight"],
    'mango': ["anthracnose", "bacterial_canker", "cutting_weevil", "die_back", "gall_midge", "healthy", "powdery_mildew", "sooty_mould"],
    'jackfruit': ["Algal_Leaf_Spot_of_Jackfruit", "Black_Spot_of_Jackfruit", "Healthy_Leaf_of_Jackfruit"],
    'guava': ["Canker", "Dot", "Healthy", "Mummification", "Rust"],
    'citrus': ["Citrus_Canker_Diseases_Leaf_Orange", "Citrus_Nutrient_Deficiency_Yellow_Leaf_Orange", "Healthy_Leaf_Orange", "Multiple_Diseases_Leaf_Orange", "Young_Healthy_Leaf_Orange"]
}

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

def predict_with_gemini(pil_img: Image.Image, selected_species: str) -> dict:
    """
    Classify the plant disease using the Google Gemini 2.5 Flash API.
    Auto-detects species and falls back if there's a mismatch.
    """
    api_key = os.getenv("GEMINI_API_KEY") or GEMINI_API_KEY
    if not api_key:
        raise ValueError("GEMINI_API_KEY is not configured.")

    # Convert PIL Image to base64 jpeg
    buffered = io.BytesIO()
    pil_img.save(buffered, format="JPEG", quality=85)
    image_base64 = base64.b64encode(buffered.getvalue()).decode('utf-8')

    # Construct permitted classes info
    crops_info = ""
    for sp, classes in DISEASE_MAPS.items():
        crops_info += f"- Crop: '{sp}', Permitted Classes: {', '.join(classes)}\n"

    prompt = f"""
You are an expert plant pathologist AI. Analyze this leaf/crop image and diagnose the disease.

The user selected the crop: '{selected_species}'.
However, if the leaf is clearly from a different crop, auto-detect the correct crop from our supported list.

Here are the supported crops and their permitted disease classes:
{crops_info}

If the image is not a plant, is unclear, or matches none of the permitted classes, answer "Not identified" for the disease.
Return your response in JSON format matching this schema:
{{
  "species": "<the auto-detected or selected crop species, must be one of: rice, potato, tomato, maize, mango, jackfruit, guava, citrus>",
  "disease": "<the exact disease class string from the permitted list for that crop, case-sensitive match>",
  "confidence": <float between 0.0 and 1.0, your own rating>,
  "explanation": "<brief diagnostic explanation>"
}}
"""

    models = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-flash-latest"]
    last_err = None
    parsed = None

    for model_name in models:
        # url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={GEMINI_API_KEY}"  # [COMMENTED OUT FOR PERSONAL REFERENCE]
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
        headers = {"Content-Type": "application/json", "x-goog-api-key": api_key}
        payload = {
            "contents": [{
                "parts": [
                    {"text": prompt},
                    {
                        "inlineData": {
                            "mimeType": "image/jpeg",
                            "data": image_base64
                        }
                    }
                ]
            }],
            "generationConfig": {
                "responseMimeType": "application/json"
            }
        }

        try:
            response = requests.post(url, headers=headers, json=payload, timeout=15)
            if response.status_code == 200:
                result = response.json()
                text_content = result['candidates'][0]['content']['parts'][0]['text']
                parsed = json.loads(text_content)
                break
            else:
                last_err = f"Status {response.status_code}: {response.text}"
        except Exception as e:
            last_err = str(e)

    if parsed is None:
        raise RuntimeError(f"All Gemini models failed. Last error: {last_err}")

    return normalize_crop_answer(parsed, selected_species)


NOT_IDENTIFIED = "Not identified"
# ponytail: fixed cut-off, not calibrated on Bangladeshi field photos; calibrate before this leaves EXPERIMENTAL.
MIN_LOCAL_CONFIDENCE = 0.55


def normalize_crop_answer(parsed: dict, selected_species: str) -> dict:
    """Keep only labels the product knows. Anything else is "Not identified", never a guess."""
    species = str(parsed.get("species") or selected_species).strip().lower()
    label = str(parsed.get("disease") or "").strip().lower()
    disease = next((d for d in DISEASE_MAPS.get(species, []) if d.lower() == label), None)
    try:
        confidence = float(parsed.get("confidence"))
    except (TypeError, ValueError):
        confidence = None
    if disease is None or confidence is None or not 0.0 <= confidence <= 1.0:
        confidence = None
    return {
        "species": species if species in DISEASE_MAPS else selected_species,
        "disease": disease or NOT_IDENTIFIED,
        "confidence": confidence,
        "explanation": str(parsed.get("explanation") or ""),
    }


@app.post("/predict", dependencies=[Depends(rate_limit_predict)])
async def predict(
    image: UploadFile = File(...),
    species: str = Form(...),
    current_user: CarbonUser = Depends(get_current_user)
):
    species = species.lower()
    if species not in SPECIES_COUNTS:
        raise HTTPException(status_code=400, detail=f"Species '{species}' not supported.")

    # Enforce maximum image size limit of 10MB (bounded read prevents OOM)
    # contents = await image.read()  # [COMMENTED OUT FOR PERSONAL REFERENCE]
    contents = await image.read(10 * 1024 * 1024 + 1)
    if len(contents) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Image file exceeds maximum limit of 10MB.")

    # Validate MIME type
    if image.content_type and not image.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Invalid file type. Only image files are accepted.")

    try:
        pil_img = Image.open(io.BytesIO(contents)).convert('RGB')
    except Exception as img_err:
        raise HTTPException(status_code=400, detail=f"Invalid or corrupted image: {str(img_err)}")

    gemini_success = False
    best_species = species
    predicted_class = None
    conf_val = None

    try:
        gemini_res = predict_with_gemini(pil_img, species)
        best_species = gemini_res["species"]
        predicted_class = gemini_res["disease"]
        conf_val = gemini_res["confidence"]
        gemini_success = True
        print(f"[Gemini API] Success: {best_species} -> {predicted_class} (confidence: {conf_val})")
    except Exception as e:
        print(f"[Gemini API] Failed (falling back to local model): {e}")

    local_model, local_device, local_transform, has_checkpoint = _ensure_farmer_model()
    input_tensor = local_transform(pil_img).unsqueeze(0).to(local_device) if (has_checkpoint and local_transform is not None) else None

    # Fallback to local model if Gemini failed
    if not gemini_success:
        if not has_checkpoint or local_model is None or input_tensor is None:
            # Prohibit untrained inference (Master Prompt Section 11.2 & Scenario E)
            print("[Farmers AI] Untrained inference prohibited: checkpoint unavailable and Gemini failed.")
            return {
                "status": "MODEL_UNAVAILABLE",
                "error": "Trained crop diagnosis model checkpoint unavailable and cloud inference unreachable.",
                "species": species,
                "disease": "Diagnosis Unavailable",
                "confidence": 0.0,
                "severity": "unknown",
                "needs_agronomist_review": True,
                "message_bn": "বর্তমানে স্বয়ংক্রিয় রোগ নির্ণয় মডেল অনুপলব্ধ। অনুগ্রহ করে অভিজ্ঞ কৃষি কর্মকর্তার সাথে যোগাযোগ করুন।",
                "heatmap_url": None,
                "data_origin": "model_unavailable"
            }

        import torch
        import torch.nn.functional as F

        # Auto-detect the species among 8 products by running all heads!
        best_species = species
        max_conf = -1.0
        best_idx_local = 0

        with torch.no_grad():
            for sp in SPECIES_COUNTS.keys():
                outputs = local_model(input_tensor, species_name=sp)
                probs = F.softmax(outputs, dim=1)[0]
                conf, idx = torch.max(probs, 0)
                conf_val_local = conf.item()

                # Boost the user's selected species slightly (e.g. by 1.15) to prevent accidental mismatches
                # for crops that look similar, but allow clear overrides (e.g. Tomato leaf on Rice selector)
                weight = 1.15 if sp == species else 1.0
                weighted_conf = conf_val_local * weight
                if weighted_conf > max_conf:
                    max_conf = weighted_conf
                    best_species = sp
                    best_idx_local = idx.item()

        predicted_class = DISEASE_MAPS[best_species][best_idx_local]
        conf_val = max_conf / 1.15 if best_species == species else max_conf

        if conf_val < MIN_LOCAL_CONFIDENCE:
            predicted_class, conf_val = NOT_IDENTIFIED, None

    identified = predicted_class != NOT_IDENTIFIED
    predicted_idx = DISEASE_MAPS[best_species].index(predicted_class) if identified else None

    # Thread-safe Grad-CAM inference execution (only when trained local checkpoint is loaded; avoid random-weight heatmaps)
    heatmap_url = None
    if identified and has_checkpoint and local_model is not None and input_tensor is not None:
        import torch
        import torch.nn.functional as F
        import cv2
        with _model_lock:
            with GradCamExtractor(local_model.features[-1]) as cam:
                local_model.zero_grad()
                outputs = local_model(input_tensor, species_name=best_species)
                probabilities = F.softmax(outputs, dim=1)[0]

                if not gemini_success:
                    conf_val = probabilities[predicted_idx].item()

                outputs[0, predicted_idx].backward()

                cam_gradients = cam.gradients
                cam_activations = cam.activations

                if cam_gradients is not None and cam_activations is not None:
                    pooled_gradients = torch.mean(cam_gradients, dim=[0, 2, 3])
                    act_cloned = cam_activations.clone()
                    for i in range(act_cloned.shape[1]):
                        act_cloned[:, i, :, :] *= pooled_gradients[i]

                    heatmap = torch.mean(act_cloned, dim=1).squeeze().detach().numpy()
                    heatmap = np.maximum(heatmap, 0)
                    heatmap /= (np.max(heatmap) + 1e-8)

                    heatmap = cv2.resize(heatmap, (pil_img.width, pil_img.height))
                    heatmap = np.uint8(255 * heatmap)
                    heatmap = cv2.applyColorMap(heatmap, cv2.COLORMAP_JET)

                    original_img = np.array(pil_img)[:, :, ::-1]
                    superimposed_img = heatmap * 0.4 + original_img * 0.6

                    _, buffer = cv2.imencode('.jpg', superimposed_img)
                    dummy_heatmap_b64 = base64.b64encode(buffer).decode('utf-8')
                    heatmap_url = f"data:image/jpeg;base64,{dummy_heatmap_b64}" 

    # A model's confidence says nothing about how badly a plant is affected, so severity is not reported.
    return {
        "species": best_species,
        "disease": predicted_class,
        "confidence": conf_val,
        "severity": "not_assessed",
        "needs_agronomist_review": True,
        "heatmap_url": heatmap_url,
        **{k: v for k, v in capability("crop_diagnosis").items() if k != "capability"},
    }

@app.get("/health")
@app.get("/healthz")
def health_check():
    return {"status": "ok", "service": "carbonos-inference"}


@app.get("/readyz")
def readiness_check():
    from carbon_monitoring.database import SessionLocal as CarbonSessionLocal
    from esg_rag.database import SessionLocal as EsgSessionLocal
    checks = {"carbon_db": "ok", "esg_db": "ok"}
    ready = True
    try:
        with CarbonSessionLocal() as db:
            db.execute(text("SELECT 1"))
    except Exception:
        checks["carbon_db"] = "unavailable"
        ready = False
    try:
        with EsgSessionLocal() as db:
            db.execute(text("SELECT 1"))
    except Exception:
        checks["esg_db"] = "unavailable"
        ready = False
    if not ready:
        return JSONResponse({"status": "unavailable", "checks": checks}, status_code=503)
    return {"status": "ready", "service": "carbonos-inference", "checks": checks}
