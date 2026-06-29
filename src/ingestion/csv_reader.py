import os
import logging
from typing import List, Dict, Any
import pandas as pd
from .base import BaseReader

logger = logging.getLogger(__name__)

class CSVReader(BaseReader):
    def read(self, filepath: str) -> List[Dict[str, Any]]:
        # reads candidate information from a CSV source file
        if not os.path.exists(filepath):
            logger.warning(f"CSV file not found: {filepath}")
            return []

        try:
            df = pd.read_csv(filepath)
        except pd.errors.EmptyDataError:
            logger.warning(f"CSV file is empty: {filepath}")
            return []
        except Exception as e:
            logger.warning(f"Error parsing CSV file {filepath}: {e}")
            return []

        df = df.where(pd.notnull(df), None)
        candidates = []
        filename = os.path.basename(filepath)

        for _, row in df.iterrows():
            row_dict = row.to_dict()
            if not any(row_dict.values()):
                continue

            candidate = self._parse_row(row_dict, filename)
            candidates.append(candidate)

        return candidates

    def _parse_row(self, row: Dict[str, Any], source_name: str) -> Dict[str, Any]:
        # maps row dictionary values to standard keys
        def get_value(keys: List[str]) -> Any:
            for k in keys:
                if k in row:
                    return row[k]
                for rk in row.keys():
                    if rk.lower().strip() == k.lower().strip():
                        return row[rk]
            return None

        name = get_value(["name", "full_name", "fullname", "candidate_name", "candidate name"])
        email = get_value(["email", "emails", "email_address", "email address"])
        phone = get_value(["phone", "phones", "phone_number", "phone number", "mobile", "contact"])
        company = get_value(["company", "organization", "current_company", "current company"])
        title = get_value(["title", "job_title", "job title", "headline", "designation"])
        location_raw = get_value(["location", "city", "country", "address"])
        skills_raw = get_value(["skills", "skill_list", "skill"])
        github = get_value(["github", "github_profile", "github link"])
        linkedin = get_value(["linkedin", "linkedin_profile", "linkedin link"])
        years_exp = get_value(["years_experience", "years of experience", "experience_years", "exp"])

        emails = [e.strip() for e in str(email).split(",")] if email else []
        phones = [p.strip() for p in str(phone).split(",")] if phone else []

        # location parser
        city, region, country = None, None, None
        if location_raw:
            parts = [p.strip() for p in str(location_raw).split(",")]
            if len(parts) >= 3:
                city, region, country = parts[0], parts[1], parts[2]
            elif len(parts) == 2:
                city, country = parts[0], parts[1]
            elif len(parts) == 1:
                city = parts[0]

        # experience history
        experience = []
        if company or title:
            experience.append({
                "company": company if company else "Unknown",
                "title": title,
                "start": None,
                "end": None
            })

        # list of skills
        skills = []
        if skills_raw:
            raw_list = [s.strip() for s in str(skills_raw).split(",") if s.strip()]
            for s in raw_list:
                skills.append({
                    "name": s,
                    "confidence": 0.95,
                    "sources": [source_name]
                })

        years = 0.0
        if years_exp is not None:
            try:
                years = float(years_exp)
            except ValueError:
                pass

        return {
            "full_name": name,
            "emails": emails,
            "phones": phones,
            "location": {
                "city": city,
                "region": region,
                "country": country
            },
            "links": {
                "github": github,
                "linkedin": linkedin
            },
            "headline": title if title else (experience[0]["title"] if experience else None),
            "years_experience": years,
            "skills": skills,
            "experience": experience,
            "education": [],
            "source": source_name,
            "source_type": "structured"
        }
