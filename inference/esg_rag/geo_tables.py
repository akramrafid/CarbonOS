"""
Tables of the Earth Observatory (migration 0022): one for records of sites, images, results and field evidence, one for reviews.

Both are append-only by trigger. They are separate from the greenhouse-gas ledger, which reads neither, and from any registry of
credits, which does not exist. Files (images) lie in the document store under their hash; a row holds the hash.
"""
from sqlalchemy import JSON, CheckConstraint, Column, Date, Index, Integer, String, Text, UniqueConstraint, event

from .climate_tables import DATA_ORIGINS
from .compliance_tables import _own, _protect, _when
from .database import EsgBase
from .ledger_models import _id, _in, _org_fk

KINDS = ("SITE", "SCENE", "RESULT", "FIELD", "REPORT")
DATA_CLASSES = ("STATEMENT", "PUBLIC_OBSERVATION", "PUBLISHED_MAP", "DERIVED", "FIELD_RECORD")
DECISIONS = ("REVIEW_REQUESTED", "REVIEWED", "ACCEPTED_INTERNALLY", "EXTERNALLY_VERIFIED", "REJECTED")
APPEND_ONLY = ("esg_geo_record", "esg_geo_review")


class GeoRecord(EsgBase):
    """One version of one record. A change is a new version; the earlier one stays readable as it was."""
    __tablename__ = "esg_geo_record"
    __table_args__ = (
        UniqueConstraint("organization_id", "id", name="uq_esg_geo_record_org_id"),
        UniqueConstraint("organization_id", "kind", "record_key", "version", name="uq_esg_geo_record_version"),
        UniqueConstraint("organization_id", "client_key", name="uq_esg_geo_record_client_key"),
        CheckConstraint(_in("kind", KINDS), name="ck_esg_geo_record_kind"),
        CheckConstraint(_in("data_class", DATA_CLASSES), name="ck_esg_geo_record_class"),
        CheckConstraint(_in("data_origin", DATA_ORIGINS), name="ck_esg_geo_record_origin"),
        CheckConstraint("version >= 1", name="ck_esg_geo_record_version"),
        CheckConstraint("kind <> 'SCENE' OR file_sha256 IS NOT NULL", name="ck_esg_geo_record_file"),
        Index("ix_esg_geo_record_site", "organization_id", "site_id", "kind"),
    )
    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    kind = Column(String(8), nullable=False)
    site_id = Column(String(36), nullable=False)  # id of the first version of the site; the site's own rows carry it too
    record_key = Column(String(120), nullable=False)
    version = Column(Integer, nullable=False)
    title = Column(String(200), nullable=False)
    data_class = Column(String(20), nullable=False)
    data_origin = Column(String(30), nullable=False)
    observed_on = Column(Date)
    content = Column(JSON, nullable=False)
    content_sha256 = Column(String(64), nullable=False)
    file_sha256 = Column(String(64))
    client_key = Column(String(64))  # given by a device that worked offline, so that sending twice stores once
    created_by = Column(String(255), nullable=False)
    created_at = _when()


class GeoReview(EsgBase):
    """What a person decided about one version. Asking for a review may be done by the author; deciding may not."""
    __tablename__ = "esg_geo_review"
    __table_args__ = (
        UniqueConstraint("organization_id", "record_id", "decision", name="uq_esg_geo_review_decision"),
        _own("esg_geo_review", "record_id", "esg_geo_record", "record"),
        _own("esg_geo_review", "evidence_id", "esg_evidence_document", "evidence"),
        CheckConstraint(_in("decision", DECISIONS), name="ck_esg_geo_review_decision"),
        CheckConstraint("decision = 'REVIEW_REQUESTED' OR reviewed_by <> prepared_by", name="ck_esg_geo_review_two_people"),
        CheckConstraint("decision <> 'EXTERNALLY_VERIFIED' OR (evidence_id IS NOT NULL AND verifier IS NOT NULL)", name="ck_esg_geo_review_proof"),
    )
    id = Column(String(36), primary_key=True, default=_id)
    organization_id = _org_fk()
    record_id = Column(String(36), nullable=False)
    decision = Column(String(20), nullable=False)
    comment = Column(Text, nullable=False)
    verifier = Column(String(200))  # the outside body named on the document
    evidence_id = Column(String(36))
    prepared_by = Column(String(255), nullable=False)
    reviewed_by = Column(String(255), nullable=False)
    reviewed_at = _when()


for _model in (GeoRecord, GeoReview):
    event.listen(_model.__table__, "after_create", _protect)
