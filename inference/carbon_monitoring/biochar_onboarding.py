"""
Phase P2.1 — Boichitra CHT Farmer Onboarding, Land Verification (Categories A/B/C),
CarbonZero File Check, and Bilingual Bangla/English Farmer Agreement (Annex A + Form 3 FPIC).
"""
import datetime
import hashlib
import json
from typing import Any, Dict, List, Optional
from fastapi import HTTPException
from sqlalchemy.orm import Session

from .auth import CarbonUser
from .biochar_models import (
    BiocharAgreementRecord,
    BiocharFarmerProfile,
    BiocharLandParcel,
)
from .evidence_vault import canonical_json_sha256
from .spine_service import _assert_tenant, _get_project_scoped

try:
    from shapely.geometry import shape as shapely_shape
    SHAPELY_AVAILABLE = True
except ImportError:
    SHAPELY_AVAILABLE = False

VALID_LAND_CATEGORIES = frozenset({"CATEGORY_A", "CATEGORY_B", "CATEGORY_C"})


def _parse_geom(geojson_str: str):
    parsed = json.loads(geojson_str)
    geom = parsed.get("geometry", parsed) if isinstance(parsed, dict) and parsed.get("type") == "Feature" else parsed
    if not isinstance(geom, dict) or geom.get("type") not in {"Polygon", "MultiPolygon"}:
        raise ValueError("Parcel polygon_geojson must be a GeoJSON Polygon, MultiPolygon, or Feature.")
    return geom


def _check_parcel_overlap(db: Session, project_id: str, new_geojson: str, exclude_parcel_id: Optional[str] = None) -> None:
    try:
        new_geom_dict = _parse_geom(new_geojson)
    except Exception as err:
        raise HTTPException(status_code=422, detail=f"Invalid parcel polygon_geojson: {err}")

    if not SHAPELY_AVAILABLE:
        return

    new_poly = shapely_shape(new_geom_dict)
    if not new_poly.is_valid or new_poly.area <= 0:
        raise HTTPException(status_code=422, detail="Parcel polygon geometry is invalid or has zero area.")

    existing = db.query(BiocharLandParcel).filter(
        BiocharLandParcel.project_id == project_id,
        BiocharLandParcel.land_category != "CATEGORY_C",
    ).all()
    for p in existing:
        if exclude_parcel_id and p.id == exclude_parcel_id:
            continue
        try:
            other = shapely_shape(_parse_geom(p.polygon_geojson))
            if new_poly.intersects(other) and new_poly.intersection(other).area > 1e-10:
                raise HTTPException(
                    status_code=409,
                    detail=f"ParcelOverlapRedFlag: polygon overlaps existing parcel '{p.parcel_code}' (double-counting guard).",
                )
        except HTTPException:
            raise
        except Exception:
            continue


def register_farmer(
    db: Session,
    user: CarbonUser,
    project_id: str,
    farmer_code: str,
    full_name_en: str,
    guardian_name: str,
    nid_number: str,
    para_village: str,
    mouza: str,
    upazila: str,
    district: str,
    payment_account_holder: str,
    payment_account_number: str,
    payment_method: str = "MFS",
    full_name_bn: Optional[str] = None,
    phone: Optional[str] = None,
) -> BiocharFarmerProfile:
    proj = _get_project_scoped(db, user, project_id)
    if proj.project_type != "BIOCHAR":
        raise HTTPException(status_code=422, detail=f"Project '{proj.project_code}' is not a BIOCHAR project (type={proj.project_type}).")

    nid_clean = (nid_number or "").strip()
    if len(nid_clean) < 8:
        raise HTTPException(status_code=422, detail="Valid National ID (or birth registration >= 8 chars) is required.")
    acct_clean = (payment_account_number or "").strip()
    if len(acct_clean) < 6:
        raise HTTPException(status_code=422, detail="Valid farmer payment account number is required.")

    dup = db.query(BiocharFarmerProfile).filter(
        BiocharFarmerProfile.project_id == proj.id,
        BiocharFarmerProfile.farmer_code == farmer_code.strip(),
    ).first()
    if dup:
        raise HTTPException(status_code=409, detail=f"farmer_code '{farmer_code}' already exists in this project.")

    nid_hash = hashlib.sha256(nid_clean.encode("utf-8")).hexdigest()
    masked_acct = f"{'*' * max(0, len(acct_clean) - 4)}{acct_clean[-4:]}"

    farmer = BiocharFarmerProfile(
        organization_id=proj.organization_id,
        project_id=proj.id,
        farmer_code=farmer_code.strip(),
        full_name_en=full_name_en.strip(),
        full_name_bn=full_name_bn.strip() if full_name_bn else None,
        guardian_name=guardian_name.strip(),
        nid_sha256=nid_hash,
        nid_last4=nid_clean[-4:],
        phone=phone.strip() if phone else None,
        para_village=para_village.strip(),
        mouza=mouza.strip(),
        upazila=upazila.strip(),
        district=district.strip(),
        payment_method=(payment_method or "MFS").strip().upper(),
        payment_account_holder=payment_account_holder.strip(),
        payment_account_masked=masked_acct,
        file_check_status="PENDING_SCREENING",
        created_by=user.sub,
    )
    db.add(farmer)
    db.commit()
    db.refresh(farmer)
    return farmer


def register_land_parcel(
    db: Session,
    user: CarbonUser,
    farmer_id: str,
    parcel_code: str,
    land_category: str,
    basis_of_right: str,
    crop_type: str,
    area_acres: float,
    polygon_geojson: str,
    khatian_or_deed_ref: Optional[str] = None,
    exclusion_reason: Optional[str] = None,
    headman_cert_ref: Optional[str] = None,
    circle_chief_countersigned: bool = False,
    karbari_consent_recorded: bool = False,
    counsel_or_council_confirmed: bool = False,
    no_dispute_form4_signed: bool = False,
    dispute_search_clear: bool = False,
    no_forest_clearing_form5: bool = False,
    no_other_carbon_program: bool = False,
    baseline_residue_use: str = "open_burning",
    checklist_docs: Optional[Dict[str, str]] = None,
) -> BiocharLandParcel:
    farmer = db.query(BiocharFarmerProfile).filter(BiocharFarmerProfile.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Biochar farmer profile not found")
    _assert_tenant(farmer, user, "Biochar farmer profile")

    cat = (land_category or "").strip().upper()
    if cat not in VALID_LAND_CATEGORIES:
        raise HTTPException(status_code=422, detail=f"Invalid land_category '{cat}'. Allowed: {sorted(VALID_LAND_CATEGORIES)}")
    if area_acres <= 0:
        raise HTTPException(status_code=422, detail="area_acres must be > 0")

    _check_parcel_overlap(db, farmer.project_id, polygon_geojson)

    parcel = BiocharLandParcel(
        organization_id=farmer.organization_id,
        project_id=farmer.project_id,
        farmer_id=farmer.id,
        parcel_code=parcel_code.strip(),
        land_category=cat,
        exclusion_reason=exclusion_reason.strip() if exclusion_reason else None,
        high_risk_customary_flag=(cat == "CATEGORY_B"),
        basis_of_right=basis_of_right.strip(),
        khatian_or_deed_ref=khatian_or_deed_ref.strip() if khatian_or_deed_ref else None,
        crop_type=crop_type.strip().lower(),
        area_acres=float(area_acres),
        polygon_geojson=polygon_geojson,
        headman_cert_ref=headman_cert_ref.strip() if headman_cert_ref else None,
        circle_chief_countersigned=bool(circle_chief_countersigned),
        karbari_consent_recorded=bool(karbari_consent_recorded),
        counsel_or_council_confirmed=bool(counsel_or_council_confirmed),
        no_dispute_form4_signed=bool(no_dispute_form4_signed),
        dispute_search_clear=bool(dispute_search_clear),
        no_forest_clearing_form5=bool(no_forest_clearing_form5),
        no_other_carbon_program=bool(no_other_carbon_program),
        baseline_residue_use=(baseline_residue_use or "open_burning").strip().lower(),
        checklist_docs_json=json.dumps(checklist_docs, sort_keys=True) if checklist_docs else None,
        overlap_checked_at=datetime.datetime.utcnow(),
    )
    db.add(parcel)

    if cat == "CATEGORY_C":
        farmer.file_check_status = "REJECTED_CATEGORY_C"
        farmer.file_check_note = exclusion_reason or "Category C excluded land (reserved forest / khas / disputed / unconsented)."
        farmer.file_checked_by = user.sub
        farmer.file_checked_at = datetime.datetime.utcnow()

    db.commit()
    db.refresh(parcel)
    return parcel


def run_farmer_file_check(
    db: Session,
    user: CarbonUser,
    farmer_id: str,
    reviewer_note: str = "",
    red_flags: Optional[List[str]] = None,
) -> Dict[str, Any]:
    if not user.can("review"):
        raise HTTPException(status_code=403, detail="Review permission required to execute CarbonZero file check.")

    farmer = db.query(BiocharFarmerProfile).filter(BiocharFarmerProfile.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Biochar farmer profile not found")
    _assert_tenant(farmer, user, "Biochar farmer profile")

    parcels = db.query(BiocharLandParcel).filter(BiocharLandParcel.farmer_id == farmer.id).all()
    deficiencies: List[str] = []
    flags = [f.strip() for f in (red_flags or []) if f and f.strip()]

    if not parcels:
        deficiencies.append("NO_LAND_PARCEL_REGISTERED")

    if any(p.land_category == "CATEGORY_C" for p in parcels):
        farmer.file_check_status = "REJECTED_CATEGORY_C"
        farmer.file_check_note = reviewer_note or "Rejected: parcel falls in Category C excluded land."
        farmer.file_checked_by = user.sub
        farmer.file_checked_at = datetime.datetime.utcnow()
        farmer.red_flags_json = json.dumps(flags) if flags else None
        db.commit()
        return {
            "farmer_id": farmer.id,
            "file_check_status": farmer.file_check_status,
            "approved": False,
            "deficiencies": ["CATEGORY_C_EXCLUDED_LAND"],
            "red_flags": flags,
        }

    if flags:
        farmer.file_check_status = "REJECTED_RED_FLAG"
        farmer.file_check_note = reviewer_note or "Escalated red flags block onboarding."
        farmer.file_checked_by = user.sub
        farmer.file_checked_at = datetime.datetime.utcnow()
        farmer.red_flags_json = json.dumps(flags)
        db.commit()
        return {
            "farmer_id": farmer.id,
            "file_check_status": farmer.file_check_status,
            "approved": False,
            "deficiencies": [],
            "red_flags": flags,
        }

    if farmer.payment_account_holder.strip().lower() != farmer.full_name_en.strip().lower():
        deficiencies.append("PAYMENT_ACCOUNT_NAME_MISMATCH")

    for p in parcels:
        prefix = f"[{p.parcel_code}]"
        if not p.headman_cert_ref:
            deficiencies.append(f"{prefix} MISSING_HEADMAN_CERT_FORM2")
        if not p.no_dispute_form4_signed or not p.dispute_search_clear:
            deficiencies.append(f"{prefix} MISSING_FORM4_OR_DISPUTE_SEARCH")
        if not p.no_forest_clearing_form5:
            deficiencies.append(f"{prefix} MISSING_FORM5_NO_FOREST_CLEARING")
        if not p.no_other_carbon_program:
            deficiencies.append(f"{prefix} MISSING_NO_DOUBLE_COUNTING_DECLARATION")

        if p.land_category == "CATEGORY_A" and not p.khatian_or_deed_ref:
            deficiencies.append(f"{prefix} CATEGORY_A_MISSING_KHATIAN_OR_DEED")
        elif p.land_category == "CATEGORY_B":
            if not p.circle_chief_countersigned:
                deficiencies.append(f"{prefix} CATEGORY_B_MISSING_CIRCLE_CHIEF_COUNTERSIGNATURE")
            if not p.karbari_consent_recorded:
                deficiencies.append(f"{prefix} CATEGORY_B_MISSING_KARBARI_COMMUNITY_CONSENT")
            if not p.counsel_or_council_confirmed:
                deficiencies.append(f"{prefix} CATEGORY_B_MISSING_COUNSEL_OR_COUNCIL_CONFIRMATION")

    if deficiencies:
        farmer.file_check_status = "NEEDS_CORRECTION"
        farmer.file_check_note = reviewer_note or "; ".join(deficiencies)
    else:
        farmer.file_check_status = "APPROVED"
        farmer.file_check_note = reviewer_note or "Passed CarbonZero CHT file check."
    farmer.file_checked_by = user.sub
    farmer.file_checked_at = datetime.datetime.utcnow()
    db.commit()

    return {
        "farmer_id": farmer.id,
        "file_check_status": farmer.file_check_status,
        "approved": farmer.file_check_status == "APPROVED",
        "high_risk_customary_parcels": [p.parcel_code for p in parcels if p.high_risk_customary_flag],
        "deficiencies": deficiencies,
        "red_flags": flags,
    }


def sign_farmer_agreement(
    db: Session,
    user: CarbonUser,
    farmer_id: str,
    parcel_id: str,
    fpic_meeting_date: datetime.date,
    fpic_cooling_off_days: int,
    fpic_decision: str,
    signed_date: datetime.date,
    witness_1_name: str,
    witness_2_name: str,
    benefit_share_pct: float,
    residue_floor_bdt_per_tonne: float = 0.0,
    term_years: int = 10,
    signing_method: str = "SIGNATURE",
    fpic_language: str = "Bangla / Local CHT Language",
    no_land_transfer_clause: bool = True,
    irrevocable_carbon_rights_assigned: bool = True,
    grievance_channel_explained: bool = True,
    signed_agreement_artifact_id: Optional[str] = None,
) -> BiocharAgreementRecord:
    farmer = db.query(BiocharFarmerProfile).filter(BiocharFarmerProfile.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Biochar farmer profile not found")
    _assert_tenant(farmer, user, "Biochar farmer profile")

    if farmer.file_check_status != "APPROVED":
        raise HTTPException(
            status_code=422,
            detail=f"GoldenRuleViolation: Farmer file must pass CarbonZero file check (APPROVED) before signing agreement (current={farmer.file_check_status}).",
        )

    parcel = db.query(BiocharLandParcel).filter(
        BiocharLandParcel.id == parcel_id,
        BiocharLandParcel.farmer_id == farmer.id,
    ).first()
    if not parcel:
        raise HTTPException(status_code=404, detail="Land parcel not found for this farmer")
    if parcel.land_category == "CATEGORY_C":
        raise HTTPException(status_code=422, detail="Category C excluded land cannot be contracted.")

    if fpic_cooling_off_days < 3 or (signed_date - fpic_meeting_date).days < 3:
        raise HTTPException(status_code=422, detail="FPIC cooling-off period must be at least 3 days before signing (Guide Sec 4 Step 7).")
    if (fpic_decision or "").strip().upper() != "AGREES":
        raise HTTPException(status_code=422, detail="Farmer FPIC decision must be AGREES before signing.")
    if not no_land_transfer_clause:
        raise HTTPException(status_code=422, detail="Design principle violation: agreement MUST include No Land Transfer clause.")
    if not irrevocable_carbon_rights_assigned or not grievance_channel_explained:
        raise HTTPException(status_code=422, detail="Irrevocable carbon rights assignment and grievance channel explanation are mandatory.")

    w1, w2 = witness_1_name.strip(), witness_2_name.strip()
    if not w1 or not w2 or w1.lower() == w2.lower():
        raise HTTPException(status_code=422, detail="Two distinct independent witnesses are required.")
    if benefit_share_pct <= 0 or benefit_share_pct > 100:
        raise HTTPException(status_code=422, detail="benefit_share_pct must be in (0, 100].")

    canonical_digest = canonical_json_sha256({
        "farmer_id": farmer.id,
        "parcel_id": parcel.id,
        "fpic_meeting_date": fpic_meeting_date.isoformat(),
        "signed_date": signed_date.isoformat(),
        "witness_1": w1,
        "witness_2": w2,
        "benefit_share_pct": benefit_share_pct,
        "residue_floor_bdt_per_tonne": residue_floor_bdt_per_tonne,
        "term_years": term_years,
        "no_land_transfer_clause": True,
        "irrevocable_carbon_rights_assigned": True,
    })

    rec = BiocharAgreementRecord(
        organization_id=farmer.organization_id,
        project_id=farmer.project_id,
        farmer_id=farmer.id,
        parcel_id=parcel.id,
        fpic_meeting_date=fpic_meeting_date,
        fpic_language=fpic_language.strip(),
        fpic_cooling_off_days=fpic_cooling_off_days,
        fpic_decision="AGREES",
        signed_date=signed_date,
        signing_method=(signing_method or "SIGNATURE").strip().upper(),
        witness_1_name=w1,
        witness_2_name=w2,
        benefit_share_pct=float(benefit_share_pct),
        residue_floor_bdt_per_tonne=float(residue_floor_bdt_per_tonne),
        term_years=int(term_years),
        no_land_transfer_clause=True,
        irrevocable_carbon_rights_assigned=True,
        grievance_channel_explained=True,
        signed_agreement_artifact_id=signed_agreement_artifact_id,
        agreement_sha256=canonical_digest,
        created_by=user.sub,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


def build_bilingual_farmer_agreement_summary(
    farmer: BiocharFarmerProfile,
    parcel: BiocharLandParcel,
    agreement: BiocharAgreementRecord,
) -> Dict[str, Any]:
    return {
        "template_version": agreement.template_version,
        "agreement_sha256": agreement.agreement_sha256,
        "parties": {
            "farmer_code": farmer.farmer_code,
            "farmer_name_en": farmer.full_name_en,
            "farmer_name_bn": farmer.full_name_bn or farmer.full_name_en,
            "guardian_name": farmer.guardian_name,
            "location": f"{farmer.para_village}, {farmer.mouza}, {farmer.upazila}, {farmer.district}",
            "parcel_code": parcel.parcel_code,
            "land_category": parcel.land_category,
            "area_acres": parcel.area_acres,
        },
        "clauses_en": [
            "1. Residue Supply Only — No Land Transfer: This agreement covers agricultural residue supply and associated carbon benefits only. It does NOT transfer, sell, lease, or encumber the farmer's land.",
            f"2. Irrevocable Carbon Rights: Farmer assigns exclusive carbon rights for delivered {parcel.crop_type} residue to Boichitra for onward assignment to CarbonZero Project Proponent for {agreement.term_years} years.",
            f"3. Benefit Share: Farmer receives {agreement.benefit_share_pct}% of Gross Proceeds or floor of BDT {agreement.residue_floor_bdt_per_tonne:.2f}/tonne residue (whichever is higher) to own {farmer.payment_method} account ({farmer.payment_account_masked}).",
            f"4. FPIC & Witnesses: Explained in {agreement.fpic_language} on {agreement.fpic_meeting_date.isoformat()} with {agreement.fpic_cooling_off_days} days cooling-off; signed {agreement.signed_date.isoformat()} ({agreement.signing_method}); witnesses: {agreement.witness_1_name}, {agreement.witness_2_name}.",
            "5. Free Grievance Channel: Farmer may raise complaints at zero cost with documented response and independent mediation.",
        ],
        "clauses_bn": [
            "১. কেবল ফসলের অবশিষ্টাংশ সরবরাহ — জমি হস্তান্তর নয়: এই চুক্তি শুধুমাত্র ফসলের অবশিষ্টাংশ (খড়/আনারস পাতা) ও কার্বন সুবিধার জন্য প্রযোজ্য। এটি কৃষকের জমির মালিকানা, ইজারা বা বন্ধক হস্তান্তর করে না।",
            f"২. কার্বন অধিকার হস্তান্তর: সরবরাহকৃত {parcel.crop_type} অবশিষ্টাংশ থেকে সৃষ্ট কার্বন ক্রেডিট নিবন্ধনের অধিকার {agreement.term_years} বছরের জন্য বৈচিত্র্য ও কার্বনজিরো প্রজেক্ট প্রপোনেন্টের কাছে অর্পিত থাকবে।",
            f"৩. লভ্যাংশ বণ্টন: কৃষক মোট আয়ের {agreement.benefit_share_pct}% অথবা প্রতি টন অবশিষ্টাংশে ন্যূনতম BDT {agreement.residue_floor_bdt_per_tonne:.2f} (যেটি বেশি) সরাসরি নিজস্ব {farmer.payment_method} অ্যাকাউন্টে ({farmer.payment_account_masked}) পাবেন।",
            f"৪. এফপিআইসি ও সাক্ষী: {agreement.fpic_meeting_date.isoformat()} তারিখে {agreement.fpic_language} ভাষায় ব্যাখ্যা ও {agreement.fpic_cooling_off_days} দিন বিবেচনার পর {agreement.signed_date.isoformat()} তারিখে স্বাক্ষরিত; সাক্ষী: {agreement.witness_1_name}, {agreement.witness_2_name}।",
            "৫. বিনামূল্যে অভিযোগ নিষ্পত্তি: কৃষক যেকোনো অভিযোগ বিনামূল্যে জানাতে পারবেন এবং স্বাধীন মধ্যস্থতার অধিকার সংরক্ষিত থাকবে।",
        ],
    }
