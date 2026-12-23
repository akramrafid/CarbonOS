"""Which documents exist, in which edition, with which rights, and which of them may be cited as official.

`corpus/registry.json` holds the facts about a document, never its text. A file that matches its hash is still not an
official source until its entry here says so: `may_cite` is asked before anything enters the official namespace.
"""
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

REGISTRY_PATH = Path(__file__).resolve().parent / "corpus" / "registry.json"
OFFICIAL_DIR = REGISTRY_PATH.parent / "official"
TIERS = ("official_public", "authorised_private", "tenant_private", "synthetic_demo", "experimental")
STATUSES = ("INDEXED", "METADATA_ONLY", "AWAITING_LICENSED_COPY", "SUPERSEDED", "DEMO_ONLY")
FIELDS = ("id", "tier", "publisher", "title", "edition", "publication_date", "effective_date", "source_url", "retrieved_on",
          "usage_rights", "redistribution", "sha256", "namespace", "version", "supersedes", "superseded_by", "status",
          "citation_eligible", "filename", "note")


def load(path: Optional[Path] = None) -> List[Dict[str, Any]]:
    return json.loads((path or REGISTRY_PATH).read_text(encoding="utf-8"))["documents"]


def problems(documents: List[Dict[str, Any]]) -> List[str]:
    """Everything that contradicts the rules; an empty list means the registry may be used."""
    out, ids = [], [d.get("id") for d in documents]
    by_id = {d.get("id"): d for d in documents}
    for d in documents:
        def bad(text: str) -> None:
            out.append(f"{d.get('id')}: {text}")
        missing = [f for f in FIELDS if f not in d]
        if missing:
            bad("missing " + ", ".join(missing))
            continue
        if ids.count(d["id"]) > 1:
            bad("used twice")
        if d["tier"] not in TIERS or d["status"] not in STATUSES or d["redistribution"] not in ("ALLOWED", "NOT_CONFIRMED", "NOT_ALLOWED"):
            bad("unknown tier, status or redistribution")
        if d["tier"] == "tenant_private":
            bad("documents of an organization are never listed here")
        if d["sha256"] is not None and not re.fullmatch(r"[0-9a-f]{64}", d["sha256"]):
            bad("not a SHA-256")
        if d["tier"] in ("official_public", "authorised_private") and not (d["publisher"] and d["source_url"] and d["publication_date"] and d["usage_rights"]):
            bad("an authority's document needs publisher, address, date and rights")
        if d["citation_eligible"] and not (d["tier"] in ("official_public", "authorised_private") and d["status"] == "INDEXED"
                                           and d["namespace"] == "official" and d["sha256"] and d["filename"] and not d["superseded_by"]):
            bad("may not be cited: only an indexed, current document of an authority with a hash can be")
        if d["namespace"] == "official" and not d["citation_eligible"]:
            bad("in the official namespace without being citable")
        for here, there in (("supersedes", "superseded_by"), ("superseded_by", "supersedes")):
            if d[here] and by_id.get(d[here], {}).get(there) != d["id"]:
                bad(f"{here} {d[here]} is not said on the other side")
        if (d["status"] == "SUPERSEDED") != bool(d["superseded_by"]):
            bad("status and superseded_by disagree")
        if d["redistribution"] == "NOT_ALLOWED" and d["filename"] and (OFFICIAL_DIR / d["filename"]).is_file():
            bad("a file that may not be passed on lies in the repository folder")
    return out


def entry_for(filename: str, documents: Optional[List[Dict[str, Any]]] = None) -> Optional[Dict[str, Any]]:
    return next((d for d in (load() if documents is None else documents) if d.get("filename") == filename), None)


def may_cite(filename: str, sha256: Optional[str], documents: List[Dict[str, Any]]) -> bool:
    """Fail closed: unknown file, another hash or any fault in the registry means no."""
    d = entry_for(filename, documents)
    return bool(d and d.get("citation_eligible") is True and sha256 and d.get("sha256") == sha256 and not problems(documents))


def public_list(is_demo: bool) -> List[Dict[str, Any]]:
    """What the source list on the Copilot page shows; demonstration texts are named only where they are read."""
    keys = ("id", "tier", "publisher", "title", "edition", "publication_date", "source_url", "status", "citation_eligible", "superseded_by", "usage_rights")
    return [{k: d[k] for k in keys} for d in load() if is_demo or d["status"] != "DEMO_ONLY"]
