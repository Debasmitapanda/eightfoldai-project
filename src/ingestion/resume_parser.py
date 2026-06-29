import os
import re
import logging
from typing import List, Dict, Any, Optional
from .base import BaseReader

logger = logging.getLogger(__name__)

class ResumeParser(BaseReader):
    def read(self, filepath: str) -> List[Dict[str, Any]]:
        # entry point to load and parse a text resume
        if not os.path.exists(filepath):
            logger.warning(f"Resume file not found: {filepath}")
            return []

        try:
            with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()
        except Exception as e:
            logger.warning(f"Error reading resume file {filepath}: {e}")
            return []

        if not text.strip():
            logger.warning(f"Resume file is empty: {filepath}")
            return []

        filename = os.path.basename(filepath)
        candidate = self.parse_text(text, filename)
        return [candidate]

    def parse_text(self, text: str, source_name: str) -> Dict[str, Any]:
        lines = [line.strip() for line in text.split("\n")]
        non_empty_lines = [l for l in lines if l]

        emails = self._extract_emails(text)
        phones = self._extract_phones(text)
        name = self._extract_name(non_empty_lines)

        skills = []
        experience = []
        education = []
        current_section = None

        experience_block: List[str] = []
        education_block: List[str] = []

        skills_header = re.compile(r"^(skills|technologies|technical skills|expertise|tools):?$", re.IGNORECASE)
        experience_header = re.compile(r"^(experience|work experience|employment history|work history|career):?$", re.IGNORECASE)
        education_header = re.compile(r"^(education|academic background|education history):?$", re.IGNORECASE)

        for line in lines:
            line_lower = line.lower().strip()
            if not line_lower:
                continue

            if skills_header.match(line_lower):
                current_section = "skills"
                continue
            elif experience_header.match(line_lower):
                current_section = "experience"
                continue
            elif education_header.match(line_lower):
                current_section = "education"
                continue
            elif re.match(r"^[a-zA-Z\s]{3,20}:$", line):
                current_section = "other"
                continue

            if current_section == "skills":
                cleaned_line = re.sub(r"^[\*\-\•]\s*", "", line)
                parts = re.split(r"[,;]|\s{2,}", cleaned_line)
                for part in parts:
                    part_clean = part.strip()
                    if part_clean and len(part_clean) < 30:
                        skills.append({
                            "name": part_clean,
                            "confidence": 0.75,
                            "sources": [source_name]
                        })
            elif current_section == "experience":
                experience_block.append(line)
            elif current_section == "education":
                education_block.append(line)

        experience = self._parse_experience_block(experience_block)
        education = self._parse_education_block(education_block)

        headline = None
        if experience:
            headline = experience[0].get("title")

        github = self._extract_link(text, r"github\.com/[a-zA-Z0-9\-\_]+")
        linkedin = self._extract_link(text, r"linkedin\.com/in/[a-zA-Z0-9\-\_]+")

        return {
            "full_name": name,
            "emails": emails,
            "phones": phones,
            "location": {"city": None, "region": None, "country": None},
            "links": {
                "github": github,
                "linkedin": linkedin
            },
            "headline": headline,
            "years_experience": self._infer_years_experience(experience),
            "skills": skills,
            "experience": experience,
            "education": education,
            "source": source_name,
            "source_type": "unstructured"
        }

    def _extract_emails(self, text: str) -> List[str]:
        pattern = r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b"
        return list(set(re.findall(pattern, text)))

    def _extract_phones(self, text: str) -> List[str]:
        pattern = r"(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}|(?:\+?\d{1,3}[-.\s]?)?\d{5}[-.\s]?\d{5}|\b\d{10}\b"
        matches = re.findall(pattern, text)
        return list(set(matches))

    def _extract_name(self, non_empty_lines: List[str]) -> Optional[str]:
        if not non_empty_lines:
            return None
        for line in non_empty_lines[:3]:
            if "@" in line or "http" in line or "github" in line:
                continue
            if re.search(r"\b(cv|resume|resume:|portfolio|page|curriculum vitae)\b", line, re.IGNORECASE):
                continue
            if re.match(r"^[a-zA-Z\s\.\']{2,40}$", line):
                return line.strip()
        return None

    def _extract_link(self, text: str, regex_pattern: str) -> Optional[str]:
        match = re.search(regex_pattern, text, re.IGNORECASE)
        if match:
            found = match.group(0)
            if not found.startswith("http"):
                found = "https://" + found
            return found
        return None

    def _parse_experience_block(self, lines: List[str]) -> List[Dict[str, Any]]:
        experience = []
        current_exp: Optional[Dict[str, Any]] = None

        role_pattern = re.compile(
            r"^(.*?)\s+(?:at|@|for|in)\s+([a-zA-Z0-9\s\.,&]+)$"
            r"|^([a-zA-Z0-9\s\.,&]+)\s*-\s*(.*?)$"
        )
        
        date_pattern = re.compile(
            r"(\b\d{4}(?:-\d{2})?|\b[a-zA-Z]+\b\s*\d{4})\s*(?:-|to)\s*(\b\d{4}(?:-\d{2})?|\b[a-zA-Z]+\b\s*\d{4}|present|current|now)",
            re.IGNORECASE
        )

        for line in lines:
            line_cleaned = re.sub(r"^[\*\-\•]\s*", "", line).strip()
            role_match = role_pattern.match(line_cleaned)
            date_match = date_pattern.search(line_cleaned)

            if role_match and not date_match:
                if current_exp:
                    experience.append(current_exp)
                
                groups = role_match.groups()
                if groups[0] and groups[1]:
                    title, company = groups[0].strip(), groups[1].strip()
                else:
                    company, title = groups[2].strip(), groups[3].strip()

                current_exp = {
                    "company": company,
                    "title": title,
                    "start": None,
                    "end": None
                }
            elif date_match:
                start_date = date_match.group(1).strip()
                end_date = date_match.group(2).strip()
                if current_exp:
                    current_exp["start"] = start_date
                    current_exp["end"] = end_date
            else:
                combined_match = re.search(r"(.*?)\s+(?:at|@)\s+(.*?)\s+(\d{4}.*)$", line_cleaned, re.IGNORECASE)
                if combined_match:
                    if current_exp:
                        experience.append(current_exp)
                    
                    title = combined_match.group(1).strip()
                    company = combined_match.group(2).strip()
                    date_part = combined_match.group(3).strip()
                    
                    d_match = date_pattern.search(date_part)
                    start, end = None, None
                    if d_match:
                        start = d_match.group(1).strip()
                        end = d_match.group(2).strip()
                        
                    current_exp = {
                        "company": company,
                        "title": title,
                        "start": start,
                        "end": end
                    }

        if current_exp:
            experience.append(current_exp)

        return experience

    def _parse_education_block(self, lines: List[str]) -> List[Dict[str, Any]]:
        education = []
        edu_pattern = re.compile(
            r"^(Bachelor|Master|B\.S\.|M\.S\.|Ph\.D\.|B\.Tech|M\.Tech|B\.A\.|M\.A\.|Degree)\s+(?:of|in)?\s*(.*?)\s+(?:from|at)\s+(.*?)$"
            r"|^([a-zA-Z\s\.,&]+University|[a-zA-Z\s\.,&]+College|[a-zA-Z\s\.,&]+Institute)\s*-\s*(.*?)$",
            re.IGNORECASE
        )
        date_pattern = re.compile(r"(\b\d{4})\s*(?:-|to)\s*(\b\d{4}|present|current)", re.IGNORECASE)

        current_edu: Optional[Dict[str, Any]] = None

        for line in lines:
            line_cleaned = re.sub(r"^[\*\-\•]\s*", "", line).strip()
            edu_match = edu_pattern.match(line_cleaned)
            date_match = date_pattern.search(line_cleaned)

            if edu_match:
                if current_edu:
                    education.append(current_edu)
                groups = edu_match.groups()
                if groups[0]:
                    degree = f"{groups[0]} {groups[1]}".strip()
                    institution = groups[2].strip()
                else:
                    institution = groups[3].strip()
                    degree = groups[4].strip()

                current_edu = {
                    "institution": institution,
                    "degree": degree,
                    "start": None,
                    "end": None
                }
            elif date_match and current_edu:
                current_edu["start"] = date_match.group(1)
                current_edu["end"] = date_match.group(2)

        if current_edu:
            education.append(current_edu)

        return education

    def _infer_years_experience(self, experience: List[Dict[str, Any]]) -> float:
        # heuristic year estimation
        total_years = 0.0
        for exp in experience:
            start = exp.get("start")
            end = exp.get("end")
            if not start:
                continue

            try:
                start_year_match = re.search(r"\b(\d{4})\b", start)
                if not start_year_match:
                    continue
                start_year = int(start_year_match.group(1))

                if not end or end.lower() in ["present", "current", "now"]:
                    end_year = 2025
                else:
                    end_year_match = re.search(r"\b(\d{4})\b", end)
                    end_year = int(end_year_match.group(1)) if end_year_match else 2025

                diff = end_year - start_year
                if diff > 0:
                    total_years += diff
            except Exception:
                pass

        return total_years
