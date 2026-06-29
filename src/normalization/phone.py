import re
from typing import Optional

def normalize_phone(phone_str: Optional[str], default_country_code: str = "+91") -> Optional[str]:
    # formats phone numbers to standard E.164 format. default is +91.
    if not phone_str:
        return None

    cleaned = phone_str.strip()
    if not cleaned:
        return None

    # handle leading double zeros
    if cleaned.startswith("00"):
        cleaned = "+" + cleaned[2:]

    has_plus = cleaned.startswith("+")
    digits = "".join(re.findall(r"\d", cleaned))

    if not digits:
        return None

    if has_plus:
        return f"+{digits}"

    # standard 10 digit number
    if len(digits) == 10:
        cc = default_country_code.lstrip("+")
        return f"+{cc}{digits}"

    # 12 digits starting with country code
    cc_digits = default_country_code.lstrip("+")
    if len(digits) == 10 + len(cc_digits) and digits.startswith(cc_digits):
        return f"+{digits}"

    if len(digits) > 10:
        return f"+{digits}"
    
    cc = default_country_code.lstrip("+")
    return f"+{cc}{digits}"
