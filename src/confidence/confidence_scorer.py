from typing import List, Dict, Any
from ..models.canonical import Candidate, ProvenanceRecord

# Base rates for data sources
SOURCE_CONFIDENCE = {
    "structured": 0.95,
    "unstructured": 0.75,
    "recruiter_notes": 0.80,
    "github": 0.90,
    "linkedin": 0.90
}

# Base rates for parser methodologies
METHOD_CONFIDENCE = {
    "direct database": 1.0,
    "explicit field": 0.98,
    "regex pattern match": 0.85,
    "keyword extraction": 0.80,
    "heuristic parsing": 0.70
}

def get_base_confidence(source_type: str, method: str) -> float:
    src_conf = SOURCE_CONFIDENCE.get(source_type.lower(), 0.75)
    meth_conf = METHOD_CONFIDENCE.get(method.lower(), 0.80)
    return round(src_conf * meth_conf, 2)

def boost_confidence(c1: float, c2: float) -> float:
    # boosts scores using simple probability mapping: 1 - (1-c1)*(1-c2)
    boosted = 1.0 - (1.0 - c1) * (1.0 - c2)
    return min(round(boosted, 2), 0.99)

def calculate_overall_confidence(candidate: Candidate) -> float:
    # aggregate scores across basic profile sections
    scores = []

    def get_field_max_confidence(field_name: str) -> float:
        field_provs = [p for p in candidate.provenance if p.field == field_name]
        if not field_provs:
            return 0.0
        c_val = 0.0
        for prov in field_provs:
            src_type = "unstructured"
            if "csv" in prov.source.lower() or "json" in prov.source.lower():
                src_type = "structured"
            elif "github" in prov.source.lower():
                src_type = "github"
            elif "linkedin" in prov.source.lower():
                src_type = "linkedin"

            prov_c = get_base_confidence(src_type, prov.method)
            if c_val == 0.0:
                c_val = prov_c
            else:
                c_val = boost_confidence(c_val, prov_c)
        return c_val

    # name
    if candidate.full_name:
        scores.append(get_field_max_confidence("full_name"))
    else:
        scores.append(0.0)

    # emails
    if candidate.emails:
        scores.append(get_field_max_confidence("emails"))
    else:
        scores.append(0.0)

    # phones
    if candidate.phones:
        scores.append(get_field_max_confidence("phones"))
    else:
        scores.append(0.0)

    # skills
    if candidate.skills:
        skill_scores = [s.confidence for s in candidate.skills]
        scores.append(sum(skill_scores) / len(skill_scores))
    else:
        scores.append(0.0)

    # work experience
    if candidate.experience:
        exp_conf = get_field_max_confidence("experience")
        scores.append(exp_conf if exp_conf > 0 else 0.85)
    else:
        scores.append(0.0)

    if not scores:
        return 0.0
    return round(sum(scores) / len(scores), 2)
