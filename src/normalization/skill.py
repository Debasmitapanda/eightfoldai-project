from typing import Optional, Dict, List

DEFAULT_MAPPING = {
    "JavaScript": ["js", "javascript", "java script", "es6"],
    "Python": ["python3", "python", "py"],
    "AWS": ["amazon web services", "aws"],
    "React": ["reactjs", "react.js", "react"],
    "Java": ["java", "jdk"]
}

def build_reverse_mapping(mapping: Dict[str, List[str]]) -> Dict[str, str]:
    # helper to map lowercase aliases to standard names
    reverse_map = {}
    for canonical, aliases in mapping.items():
        reverse_map[canonical.lower()] = canonical
        for alias in aliases:
            reverse_map[alias.lower()] = canonical
    return reverse_map

def normalize_skill(skill_name: str, mapping: Optional[Dict[str, List[str]]] = None) -> str:
    # standardizes skill naming variations
    if not skill_name:
        return ""

    cleaned_skill = skill_name.strip()
    if not cleaned_skill:
        return ""

    target_map = mapping if mapping is not None else DEFAULT_MAPPING
    reverse_map = build_reverse_mapping(target_map)

    lookup_key = cleaned_skill.lower()
    if lookup_key in reverse_map:
        return reverse_map[lookup_key]

    if cleaned_skill.isupper():
        return cleaned_skill
    return cleaned_skill.title()
