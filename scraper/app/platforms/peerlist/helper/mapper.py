import typing as t
from app.platforms.peerlist.models import PeerlistJob
from app.utils import HTMLSanitizerAdvanced, get_favicon_url, normalize_description_text
from shared.constants.timestamp import utc_now

class PeerlistMapper:
    """Mapper for converting Peerlist raw data/models into a generic format for OpportunityProcessor."""

    @staticmethod
    def map_job_to_resource_dict(job: t.Union[PeerlistJob, dict], platform_name: str) -> dict:
        """Map a PeerlistJob (model or dict) to the resource data dictionary format."""
        if isinstance(job, PeerlistJob):
            item = job.model_dump(by_alias=True)
        else:
            item = job.copy()

        company = item.get("company", {})
        
        # Format location
        locations = item.get("location", [])
        location_str = None
        if locations:
            loc_strs = []
            for loc in locations:
                city = loc.get("city")
                country = loc.get("country")
                if city and country:
                    loc_strs.append(f"{city}, {country}")
                elif city:
                    loc_strs.append(city)
                elif country:
                    loc_strs.append(country)
            location_str = ", ".join(loc_strs)
        else:
            location_str = "remote" if item.get("locationPreference") == "remote" else None

        # Determine opportunity type
        job_type = item.get("jobType", "").lower()
        opportunity_type = "internship" if "internship" in job_type else "job"

        # Sanitize description
        description = item.get("jobDescription", "")
        if description:
            description = HTMLSanitizerAdvanced().sanitize_with_structure(description)
            description = normalize_description_text(description)

        # Format know_more_link
        know_more_link = item.get("applyLink")
        if not know_more_link:
            profile_handle = company.get("profileHandle")
            job_id = item.get("jobId")
            if profile_handle and job_id:
                know_more_link = f"https://peerlist.io/company/{profile_handle}/careers/{job_id}/apply"

        company_logo = company.get("logo")
        if company_logo and "logo.clearbit.com" in company_logo:
            domain = company.get("domain") or company_logo.split("/")[-1]
            company_logo = get_favicon_url(domain)

        mapped_data = {
            "title": item.get("jobTitle"),
            "company_name": company.get("name"),
            "company_logo": company_logo,
            "know_more_link": know_more_link,
            "location": location_str,
            "opportunity_type": opportunity_type,
            "description": description,
            "platform_name": platform_name,
            "fetched_at": utc_now(),
            "platform_id": item.get("jobId"),
            "published_at": item.get("publishedAt"),
            "skills": [s.get("name") for s in item.get("skills", []) if s.get("name")],
            "secondary_skills": [s.get("name") for s in item.get("secondarySkills", []) if s.get("name")],
            "roles": [r.get("name") for r in item.get("roles", []) if r.get("name")],
            "department": item.get("department"),
            "salary": item.get("salary"),
            "internship_duration": item.get("internshipDuration"),
            "apply_with_peerlist": item.get("applyWPeerlist", False),
            "status": item.get("status"),
        }

        return mapped_data
