import logging
from typing import List, Dict, Any, Optional
from ..models.canonical import Candidate, Skill, Experience, Education, ProvenanceRecord, Location, Links
from ..normalization.phone import normalize_phone
from ..normalization.date import normalize_date
from ..normalization.skill import normalize_skill
from ..confidence.confidence_scorer import boost_confidence, calculate_overall_confidence, get_base_confidence

logger = logging.getLogger(__name__)

def name_similarity(name1: str, name2: str) -> float:
    # simple token-based jaccard similarity check
    if not name1 or not name2:
        return 0.0
    tokens1 = set(name1.lower().strip().split())
    tokens2 = set(name2.lower().strip().split())
    if not tokens1 or not tokens2:
        return 0.0
    intersection = tokens1.intersection(tokens2)
    union = tokens1.union(tokens2)
    return len(intersection) / len(union)

class CandidateMerger:
    def __init__(self, skill_mapping: Optional[Dict[str, List[str]]] = None):
        self.skill_mapping = skill_mapping

    def match_candidates(self, c1: Candidate, c2: Candidate) -> bool:
        # returns True if candidate profiles refer to same person
        # match by email
        emails1 = {e.lower().strip() for e in c1.emails if e}
        emails2 = {e.lower().strip() for e in c2.emails if e}
        if emails1.intersection(emails2):
            return True

        # match by phone
        phones1 = {normalize_phone(p) for p in c1.phones if p}
        phones2 = {normalize_phone(p) for p in c2.phones if p}
        phones1 = {p for p in phones1 if p}
        phones2 = {p for p in phones2 if p}
        if phones1.intersection(phones2):
            return True

        # match by name similarity + company match
        if c1.full_name and c2.full_name:
            if name_similarity(c1.full_name, c2.full_name) >= 0.8:
                company1 = self._get_current_company(c1)
                company2 = self._get_current_company(c2)
                if company1 and company2 and company1.lower().strip() == company2.lower().strip():
                    return True

        return False

    def _get_current_company(self, candidate: Candidate) -> Optional[str]:
        if not candidate.experience:
            return None
        return candidate.experience[0].company

    def merge_candidates(self, c1: Candidate, c2: Candidate) -> Candidate:
        # merges c2's properties into c1
        c1_is_struct = any("csv" in p.source.lower() or "json" in p.source.lower() for p in c1.provenance)
        c2_is_struct = any("csv" in p.source.lower() or "json" in p.source.lower() for p in c2.provenance)

        # merge name
        if not c1.full_name:
            c1.full_name = c2.full_name
        elif c2.full_name and not c1_is_struct and c2_is_struct:
            c1.full_name = c2.full_name

        # merge emails
        emails_set = {}
        for e in c1.emails + c2.emails:
            emails_set[e.lower().strip()] = e
        c1.emails = list(emails_set.values())

        # merge phones
        phones_set = {}
        for p in c1.phones + c2.phones:
            norm = normalize_phone(p)
            if norm:
                phones_set[norm] = p
        c1.phones = list(phones_set.keys())

        # merge location
        c1.location = self._merge_location(c1.location, c2.location, c1_is_struct, c2_is_struct)

        # merge links
        c1.links.github = c1.links.github or c2.links.github
        c1.links.linkedin = c1.links.linkedin or c2.links.linkedin

        # merge headline
        if not c1.headline:
            c1.headline = c2.headline
        elif c2.headline and not c1_is_struct and c2_is_struct:
            c1.headline = c2.headline

        # merge skills with confidence update
        c1.skills = self._merge_skills(c1.skills, c2.skills)

        # merge career history
        c1.experience = self._merge_experience(c1.experience, c2.experience)

        # merge education
        c1.education = self._merge_education(c1.education, c2.education)

        # merge provenance entries
        seen_provs = set()
        merged_provenance = []
        for p in c1.provenance + c2.provenance:
            key = (p.field.lower(), p.source.lower(), p.method.lower())
            if key not in seen_provs:
                seen_provs.add(key)
                merged_provenance.append(p)
        c1.provenance = merged_provenance

        # merge experience years
        c1.years_experience = max(c1.years_experience, c2.years_experience)

        # recalculate overall confidence
        c1.overall_confidence = calculate_overall_confidence(c1)

        return c1

    def _merge_location(self, loc1: Location, loc2: Location, c1_struct: bool, c2_struct: bool) -> Location:
        city = loc1.city
        region = loc1.region
        country = loc1.country

        if not city:
            city = loc2.city
        elif loc2.city and not c1_struct and c2_struct:
            city = loc2.city

        if not region:
            region = loc2.region
        elif loc2.region and not c1_struct and c2_struct:
            region = loc2.region

        if not country:
            country = loc2.country
        elif loc2.country and not c1_struct and c2_struct:
            country = loc2.country

        from ..normalization.country import normalize_country
        return Location(city=city, region=region, country=normalize_country(country))

    def _merge_skills(self, skills1: List[Skill], skills2: List[Skill]) -> List[Skill]:
        merged_skills = {normalize_skill(s.name, self.skill_mapping).lower(): s for s in skills1}

        for s2 in skills2:
            norm_name = normalize_skill(s2.name, self.skill_mapping)
            key = norm_name.lower()
            if key in merged_skills:
                s1 = merged_skills[key]
                s1.confidence = boost_confidence(s1.confidence, s2.confidence)
                s1.sources = list(set(s1.sources + s2.sources))
            else:
                s2.name = norm_name
                merged_skills[key] = s2

        return list(merged_skills.values())

    def _merge_experience(self, exp1: List[Experience], exp2: List[Experience]) -> List[Experience]:
        merged_exp = {e.company.lower().strip(): e for e in exp1}

        for e2 in exp2:
            key = e2.company.lower().strip()
            if key in merged_exp:
                e1 = merged_exp[key]
                if not e1.title:
                    e1.title = e2.title
                e1.start = normalize_date(e1.start or e2.start)
                e1.end = normalize_date(e1.end or e2.end)
            else:
                e2.start = normalize_date(e2.start)
                e2.end = normalize_date(e2.end)
                merged_exp[key] = e2

        def sort_key(e: Experience) -> str:
            return e.start if e.start else "0000-00"

        return sorted(merged_exp.values(), key=sort_key, reverse=True)

    def _merge_education(self, edu1: List[Education], edu2: List[Education]) -> List[Education]:
        merged_edu = {e.institution.lower().strip(): e for e in edu1}

        for e2 in edu2:
            key = e2.institution.lower().strip()
            if key in merged_edu:
                e1 = merged_edu[key]
                if not e1.degree:
                    e1.degree = e2.degree
                e1.start = e1.start or e2.start
                e1.end = e1.end or e2.end
            else:
                merged_edu[key] = e2

        return list(merged_edu.values())

    def merge_all(self, candidates: List[Candidate]) -> List[Candidate]:
        if not candidates:
            return []

        merged_list: List[Candidate] = []

        for c in candidates:
            matched = False
            for mc in merged_list:
                if self.match_candidates(mc, c):
                    self.merge_candidates(mc, c)
                    matched = True
                    break
            if not matched:
                from ..normalization.country import normalize_country
                c.phones = [normalize_phone(p) for p in c.phones if p]
                c.phones = [p for p in c.phones if p]
                c.location.country = normalize_country(c.location.country)
                for skill in c.skills:
                    skill.name = normalize_skill(skill.name, self.skill_mapping)
                for exp in c.experience:
                    exp.start = normalize_date(exp.start)
                    exp.end = normalize_date(exp.end)
                c.overall_confidence = calculate_overall_confidence(c)
                merged_list.append(c)

        return merged_list
