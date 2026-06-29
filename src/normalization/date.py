import re
from typing import Optional

MONTHS_MAP = {
    "jan": "01", "january": "01",
    "feb": "02", "february": "02",
    "mar": "03", "march": "03",
    "apr": "04", "april": "04",
    "may": "05",
    "jun": "06", "june": "06",
    "jul": "07", "july": "07",
    "aug": "08", "august": "08",
    "sep": "09", "september": "09",
    "oct": "10", "october": "10",
    "nov": "11", "november": "11",
    "dec": "12", "december": "12"
}

def normalize_date(date_str: Optional[str]) -> Optional[str]:
    # Normalizes varying date formats to YYYY-MM
    if not date_str:
        return None

    cleaned = date_str.strip().lower()
    if cleaned in ["present", "current", "now", "ongoing", "active"]:
        return None

    # standard ISO format: 2021-05-15 / 2021-05
    iso_match = re.match(r"^(\d{4})[-/](\d{1,2})(?:[-/]\d{1,2})?", cleaned)
    if iso_match:
        year = iso_match.group(1)
        month = iso_match.group(2).zfill(2)
        return f"{year}-{month}"

    # standard slash format: 05/2021
    slash_match = re.match(r"^(\d{1,2})[-/](\d{4})$", cleaned)
    if slash_match:
        month = slash_match.group(1).zfill(2)
        year = slash_match.group(2)
        return f"{year}-{month}"

    # text month format: Jan 2021 / January 2021
    month_year_match = re.match(r"^([a-z]+)[,\.\s]+(\d{4})$", cleaned)
    if month_year_match:
        month_name = month_year_match.group(1)
        year = month_year_match.group(2)
        month = MONTHS_MAP.get(month_name)
        if not month:
            for k, v in MONTHS_MAP.items():
                if month_name.startswith(k[:3]):
                    month = v
                    break
        if month:
            return f"{year}-{month}"

    # year first text month: 2021 Jan
    year_month_match = re.match(r"^(\d{4})[,\.\s]+([a-z]+)$", cleaned)
    if year_month_match:
        year = year_month_match.group(1)
        month_name = year_month_match.group(2)
        month = MONTHS_MAP.get(month_name)
        if not month:
            for k, v in MONTHS_MAP.items():
                if month_name.startswith(k[:3]):
                    month = v
                    break
        if month:
            return f"{year}-{month}"

    # 4-digit year fallback: defaults to Jan
    year_only_match = re.match(r"^(\d{4})$", cleaned)
    if year_only_match:
        year = year_only_match.group(1)
        return f"{year}-01"

    return None
