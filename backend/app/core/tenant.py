from app.core.config import settings


def resolve_org_id(org_id: str | None = None) -> str:
    resolved = org_id or settings.default_org_id
    if not resolved:
        raise ValueError("Organization id is required. Set DEFAULT_ORG_ID or pass org_id explicitly.")
    return resolved
