import typing as t

from app.utils.html_sanitizer import HTMLSanitizerAdvanced
from shared.constants.timestamp import UTCDateTime, parse_iso, utc_now

OpportunityDict = t.Dict[str, t.Any]


def _parse_datetime(value: t.Optional[str]) -> t.Optional[UTCDateTime]:
    if not value:
        return None
    try:
        cleaned = value.replace("Z", "+00:00") if isinstance(value, str) else value
        return parse_iso(cleaned)
    except Exception:
        return None


def _safe_float(value: t.Any) -> t.Optional[float]:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _determine_opportunity_type(project: dict[str, t.Any]) -> str:
    haystack = f"{project.get('title', '')} {project.get('description', '')}".lower()
    if "intern" in haystack:
        return "internship"
    return "job"


def _build_description(project: dict[str, t.Any]) -> str:
    description = project.get("description") or ""
    sanitized_description = HTMLSanitizerAdvanced().sanitize_with_structure(description)
    return sanitized_description.strip() or project.get("title", "Superteam Project")


def _get_know_more_link(project: dict[str, t.Any]) -> str:
    slug = project.get("slug")
    project_id = project.get("id", "")
    if slug:
        return f"https://superteam.fun/earn/listing/{slug}"
    return f"https://superteam.fun/earn/listing/{project_id}"


def _get_location(project: dict[str, t.Any]) -> str:
    location = project.get("region") or project.get("location") or "remote"
    if isinstance(location, str) and location.strip().lower() in {"global", "remote", "worldwide"}:
        return "remote"
    return location


def map_superteam_project_to_opportunity(project: dict[str, t.Any]) -> OpportunityDict:
    """Convert a Superteam project listing to a generic opportunity dictionary."""
    sponsor = project.get("sponsor") or {}
    reward_amount = (
        _safe_float(project.get("rewardAmount"))
        or _safe_float(project.get("maxRewardAsk"))
        or _safe_float(project.get("minRewardAsk"))
    )

    return {
        "title": project.get("title", "Superteam Project"),
        "description": _build_description(project),
        "platform_name": "superteam",
        "platform_id": str(project.get("id", "")) if project.get("id") is not None else None,
        "know_more_link": _get_know_more_link(project),
        "opportunity_type": _determine_opportunity_type(project),
        "location": _get_location(project),
        "company_name": sponsor.get("name") or "Superteam",
        "company_logo": sponsor.get("logo"),
        "reward_amount": reward_amount,
        "reward_type": "salary" if reward_amount is not None else None,
        "currency": project.get("token") or "USD",
        "deadline": _parse_datetime(project.get("deadline")),
        "fetched_at": utc_now(),
        "platform_raw": project,
        "metadata": {
            "type": project.get("type"),
            "status": project.get("status"),
            "compensation_type": project.get("compensationType"),
            "agent_access": project.get("agentAccess"),
            "is_featured": project.get("isFeatured"),
            "is_verified_company": sponsor.get("isVerified"),
            "sponsor_slug": sponsor.get("slug"),
            "comment_count": ((project.get("_count") or {}).get("Comments")),
            "submission_count": ((project.get("_count") or {}).get("Submission")),
        },
    }
