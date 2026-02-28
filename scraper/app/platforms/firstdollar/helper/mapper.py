import json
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
    except (ValueError, TypeError):
        return None


def _safe_json_dict(value: t.Any) -> dict[str, t.Any]:
    if not value:
        return {}
    if isinstance(value, dict):
        return value
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            return {}
    return {}


def _get_know_more_link(bounty: dict) -> str:
    slug = bounty.get("slug")
    bounty_id = bounty.get("id", "")
    if slug:
        return f"https://app.firstdollar.money/bounties/{slug}"
    return f"https://app.firstdollar.money/bounties/{bounty_id}"


def _get_location(geo_locking: t.Optional[str]) -> str:
    if not geo_locking:
        return "remote"
    geo = geo_locking.strip()
    if geo.upper() == "GLOBAL":
        return "remote"
    return geo


def _build_description(bounty: dict) -> str:
    description = bounty.get("description") or ""
    sanitized_description = HTMLSanitizerAdvanced().sanitize_with_structure(description)

    questions = bounty.get("questions") or []
    if isinstance(questions, list) and questions:
        question_lines = [f"- {q}" for q in questions if isinstance(q, str) and q.strip()]
        if question_lines:
            sanitized_description = f"{sanitized_description}\n\nQuestions:\n" + "\n".join(question_lines)

    return sanitized_description.strip() or bounty.get("title", "FirstDollar Bounty")


def map_firstdollar_bounty_to_opportunity(bounty: dict) -> OpportunityDict:
    """Convert a FirstDollar bounty into a generic opportunity dictionary."""
    company = bounty.get("company") or {}
    creator = bounty.get("creator") or {}
    prize_distribution = _safe_json_dict(bounty.get("prizeDistribution"))

    reward_amount = (
        _safe_float(bounty.get("totalPrizePool"))
        or _safe_float(bounty.get("firstPlacePrize"))
        or _safe_float(bounty.get("secondPlacePrize"))
        or _safe_float(bounty.get("thirdPlacePrize"))
    )

    return {
        "title": bounty.get("title", "FirstDollar Bounty"),
        "description": _build_description(bounty),
        "platform_name": "firstdollar",
        "platform_id": str(bounty.get("id", "")) if bounty.get("id") is not None else None,
        "know_more_link": _get_know_more_link(bounty),
        "opportunity_type": "freelance",
        "location": _get_location(bounty.get("geoLocking")),
        "company_name": company.get("name") or creator.get("name") or "FirstDollar",
        "company_logo": company.get("logoUrl") or creator.get("profilePictureUrl"),
        "reward_amount": reward_amount,
        "reward_type": "bounty",
        "currency": bounty.get("paymentToken") or "USDC",
        "deadline": _parse_datetime(bounty.get("submissionDeadline")),
        "fetched_at": utc_now(),
        "platform_raw": bounty,
        "metadata": {
            "category": bounty.get("category"),
            "contact": bounty.get("contact") or prize_distribution.get("contact"),
            "accepted_submission_platforms": bounty.get("acceptedSubmissionPlatforms") or [],
            "visibility": bounty.get("visibility"),
            "participants": bounty.get("participants"),
            "submission_type": bounty.get("submissionType"),
            "status": bounty.get("status"),
            "published_at": bounty.get("publishedAt"),
            "winner_announcement_date": bounty.get("winnerAnnouncementDate"),
        },
    }


def _get_job_know_more_link(job: dict) -> str:
    slug = job.get("slug")
    job_id = job.get("id", "")
    if slug:
        return f"https://app.firstdollar.money/jobs/{slug}"
    return f"https://app.firstdollar.money/jobs/{job_id}"


def _determine_job_type(job_type: t.Optional[str], title: t.Optional[str]) -> str:
    haystack = f"{job_type or ''} {title or ''}".lower()
    if "intern" in haystack:
        return "internship"
    return "job"


def map_firstdollar_job_to_opportunity(job: dict) -> OpportunityDict:
    """Convert a FirstDollar job into a generic opportunity dictionary."""
    company = job.get("company") or {}
    creator = job.get("creator") or {}
    job_skills = job.get("jobSkills") or []

    reward_amount = (
        _safe_float(job.get("salaryMax"))
        or _safe_float(job.get("totalSalary"))
        or _safe_float(job.get("salaryMin"))
    )

    key_skills = [
        skill.get("skill")
        for skill in job_skills
        if isinstance(skill, dict) and skill.get("skill")
    ]
    # Deduplicate while preserving order
    key_skills = list(dict.fromkeys(key_skills))

    return {
        "title": job.get("title", "FirstDollar Job"),
        "description": _build_description(job),
        "platform_name": "firstdollar",
        "platform_id": str(job.get("id", "")) if job.get("id") is not None else None,
        "know_more_link": _get_job_know_more_link(job),
        "opportunity_type": _determine_job_type(job.get("jobType"), job.get("title")),
        "location": _get_location(job.get("jobLocation") or job.get("geoLocking")),
        "company_name": company.get("name") or creator.get("name") or "FirstDollar",
        "company_logo": company.get("logoUrl") or creator.get("profilePictureUrl"),
        "reward_amount": reward_amount,
        "reward_type": "salary",
        "currency": job.get("salaryCurrency") or "USD",
        "deadline": _parse_datetime(job.get("deadline")),
        "key_skills": key_skills,
        "fetched_at": utc_now(),
        "platform_raw": job,
        "metadata": {
            "contact": job.get("contact"),
            "status": job.get("status"),
            "job_type": job.get("jobType"),
            "salary_min": job.get("salaryMin"),
            "salary_max": job.get("salaryMax"),
            "salary_frequency": job.get("salaryFrequency"),
            "salary_negotiable": job.get("salaryNegotiable"),
            "experience_level": job.get("experienceLevel"),
            "application_type": job.get("applicationType"),
            "published_at": job.get("publishedAt"),
        },
    }
