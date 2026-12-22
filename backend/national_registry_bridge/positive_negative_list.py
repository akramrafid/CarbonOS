"""Project screening against rules an administrator has entered.

CarbonOS ships no rules: none has been confirmed with a government body. With no
matching rule the answer is always 'pending_review'.
"""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


def check_eligibility(sector: str, mitigation_type: str, ndc_commitment_type: str) -> str:
    """
    Match a project against the administrator's rules. The result is not an official decision.

    Args:
        sector: Project sector (e.g. 'Forestry', 'Agriculture', 'Energy', 'Waste')
        mitigation_type: Mitigation activity (e.g. 'Afforestation', 'Methane Avoidance')
        ndc_commitment_type: 'unconditional' | 'conditional' | 'beyond_ndc'

    Returns:
        'positive_list' | 'negative_list' | 'pending_review'

    Evaluation Hierarchy:
    1. Exact match on (sector, mitigation_type, ndc_commitment_type)
    2. Specific match on (sector, mitigation_type, 'any')
    3. Sector-wide match on (sector, '*', ndc_commitment_type)
    4. Sector-wide match on (sector, '*', 'any')
    5. Fallback: 'pending_review' (conservative default: never assume eligible without evidence)
    """
    from .models import PositiveNegativeRule

    sector_clean = (sector or "").strip().lower()
    mitigation_clean = (mitigation_type or "").strip().lower()
    ndc_clean = (ndc_commitment_type or "").strip().lower()

    try:
        active_rules = list(PositiveNegativeRule.objects.filter(is_active=True))
    except Exception as e:
        logger.error(f"Error querying PositiveNegativeRule table: {e}")
        return "pending_review"

    # Priority 1: Exact match on sector, mitigation, ndc
    for rule in active_rules:
        r_sec = rule.sector.strip().lower()
        r_mit = rule.mitigation_type.strip().lower()
        r_ndc = rule.ndc_commitment_type.strip().lower()

        if r_sec == sector_clean and r_mit == mitigation_clean and r_ndc == ndc_clean:
            return rule.status

    # Priority 2: Match on sector, mitigation, and ndc='any'
    for rule in active_rules:
        r_sec = rule.sector.strip().lower()
        r_mit = rule.mitigation_type.strip().lower()
        r_ndc = rule.ndc_commitment_type.strip().lower()

        if r_sec == sector_clean and r_mit == mitigation_clean and r_ndc == "any":
            return rule.status

    # Priority 3: Match on sector, wildcard mitigation ('*'), and ndc
    for rule in active_rules:
        r_sec = rule.sector.strip().lower()
        r_mit = rule.mitigation_type.strip().lower()
        r_ndc = rule.ndc_commitment_type.strip().lower()

        if r_sec == sector_clean and r_mit in ("*", "all") and (r_ndc == ndc_clean or r_ndc == "any"):
            return rule.status

    # Priority 4: Universal wildcard rule if configured
    for rule in active_rules:
        r_sec = rule.sector.strip().lower()
        r_mit = rule.mitigation_type.strip().lower()
        r_ndc = rule.ndc_commitment_type.strip().lower()

        if r_sec in ("*", "all") and r_mit in ("*", "all") and (r_ndc == ndc_clean or r_ndc == "any"):
            return rule.status

    # Default conservative position: needs a person to review it
    return "pending_review"


def evaluate_and_update_project(registry_project, auto_save: bool = True) -> str:
    """
    Evaluates a RegistryProject instance against the current Positive/Negative list
    and updates its eligibility_status field.
    """
    status = check_eligibility(
        sector=registry_project.sector,
        mitigation_type=registry_project.mitigation_type,
        ndc_commitment_type=registry_project.ndc_commitment_type,
    )
    registry_project.eligibility_status = status
    if auto_save:
        registry_project.save(update_fields=["eligibility_status", "updated_at"])
    return status
