"""Sign-in for the dMRV routes: the same check the ESG ledger uses.

A token proves only who is calling. The organization and role come from the membership table
and operator status from ESG_PLATFORM_OPERATOR_SUBS, so nothing a token claims can widen access.
"""
from esg_rag.auth import Principal as CarbonUser
from esg_rag.auth import get_principal as get_current_user
from esg_rag.auth import require as require_permission

__all__ = ["CarbonUser", "get_current_user", "require_permission"]
