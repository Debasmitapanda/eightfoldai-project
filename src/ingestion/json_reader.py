import os
import json
import logging
from typing import List, Dict, Any
from .base import BaseReader

logger = logging.getLogger(__name__)

class JSONReader(BaseReader):
    def read(self, filepath: str) -> List[Dict[str, Any]]:
        # loads candidate JSON profiles
        if not os.path.exists(filepath):
            logger.warning(f"JSON file not found: {filepath}")
            return []

        try:
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read().strip()
                if not content:
                    logger.warning(f"JSON file is empty: {filepath}")
                    return []
                data = json.loads(content)
        except json.JSONDecodeError as e:
            logger.warning(f"Malformed JSON file {filepath}: {e}")
            return []
        except Exception as e:
            logger.warning(f"Error reading JSON file {filepath}: {e}")
            return []

        filename = os.path.basename(filepath)

        if isinstance(data, list):
            return [self._normalize_json_candidate(c, filename) for c in data if isinstance(c, dict)]
        elif isinstance(data, dict):
            return [self._normalize_json_candidate(data, filename)]
        else:
            logger.warning(f"JSON structure in {filepath} is not a valid list or object.")
            return []

    def _normalize_json_candidate(self, raw: Dict[str, Any], source_name: str) -> Dict[str, Any]:
        # maps keys to target standardized dictionary keys
        def get_field(keys: List[str], default: Any = None) -> Any:
            for k in keys:
                if k in raw:
                    return raw[k]
                for rk in raw.keys():
                    if rk.lower().strip() == k.lower().strip():
                        return raw[rk]
            return default

        name = get_field(["full_name", "name", "fullname", "candidate_name"])
        
        # email parsing
        emails_raw = get_field(["emails", "email", "email_address"])
        if isinstance(emails_raw, list):
            emails = [str(e).strip() for e in emails_raw]
        elif emails_raw:
            emails = [str(emails_raw).strip()]
        else:
            emails = []

        # phone parsing
        phones_raw = get_field(["phones", "phone", "phone_number", "contact"])
        if isinstance(phones_raw, list):
            phones = [str(p).strip() for p in phones_raw]
        elif phones_raw:
            phones = [str(phones_raw).strip()]
        else:
            phones = []

        # location fields
        location_raw = get_field(["location"], {})
        city = None
        region = None
        country = None
        if isinstance(location_raw, dict):
            city = location_raw.get("city")
            region = location_raw.get("region")
            country = location_raw.get("country")
        elif isinstance(location_raw, str):
            parts = [p.strip() for p in location_raw.split(",")]
            if len(parts) >= 3:
                city, region, country = parts[0], parts[1], parts[2]
            elif len(parts) == 2:
                city, country = parts[0], parts[1]
            elif len(parts) == 1:
                city = parts[0]

        # social/profile links
        links_raw = get_field(["links", "profiles"], {})
        github = None
        linkedin = None
        if isinstance(links_raw, dict):
            github = links_raw.get("github")
            linkedin = links_raw.get("linkedin")

        headline = get_field(["headline", "title", "job_title"])
        years_exp = get_field(["years_experience", "years_exp", "experience_years"], 0.0)
        try:
            years_experience = float(years_exp) if years_exp is not None else 0.0
        except ValueError:
            years_experience = 0.0

        # skill tags
        raw_skills = get_field(["skills"], [])
        skills = []
        if isinstance(raw_skills, list):
            for s in raw_skills:
                if isinstance(s, dict) and "name" in s:
                    skills.append({
                        "name": s["name"],
                        "confidence": s.get("confidence", 0.95),
                        "sources": s.get("sources", [source_name])
                    })
                elif isinstance(s, str):
                    skills.append({
                        "name": s,
                        "confidence": 0.95,
                        "sources": [source_name]
                    })
        elif isinstance(raw_skills, str):
            skills.append({
                "name": raw_skills,
                "confidence": 0.95,
                "sources": [source_name]
            })

        # career experiences
        raw_exp = get_field(["experience", "work_history"], [])
        experience = []
        if isinstance(raw_exp, list):
            for e in raw_exp:
                if isinstance(e, dict):
                    experience.append({
                        "company": e.get("company", "Unknown"),
                        "title": e.get("title"),
                        "start": e.get("start"),
                        "end": e.get("end")
                    })

        # school/education records
        raw_edu = get_field(["education"], [])
        education = []
        if isinstance(raw_edu, list):
            for edu in raw_edu:
                if isinstance(edu, dict):
                    education.append({
                        "institution": edu.get("institution", "Unknown"),
                        "degree": edu.get("degree"),
                        "start": edu.get("start"),
                        "end": edu.get("end")
                    })

        return {
            "full_name": name,
            "emails": emails,
            "phones": phones,
            "location": {"city": city, "region": region, "country": country},
            "links": {"github": github, "linkedin": linkedin},
            "headline": headline,
            "years_experience": years_experience,
            "skills": skills,
            "experience": experience,
            "education": education,
            "source": source_name,
            "source_type": "structured"
        }
