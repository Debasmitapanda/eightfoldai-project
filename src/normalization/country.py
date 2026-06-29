from typing import Optional

# ISO-3166 alpha-3 mapping for key countries
COUNTRY_MAP = {
    "india": "IND", "ind": "IND", "in": "IND",
    "united states": "USA", "usa": "USA", "us": "USA", "united states of america": "USA",
    "united kingdom": "GBR", "uk": "GBR", "gbr": "GBR",
    "canada": "CAN", "can": "CAN",
    "germany": "DEU", "deu": "DEU", "de": "DEU",
    "australia": "AUS", "aus": "AUS",
    "singapore": "SGP", "sgp": "SGP",
    "france": "FRA", "fra": "FRA",
}

def normalize_country(country_str: Optional[str]) -> Optional[str]:
    # normalizes country names/codes to ISO alpha-3
    if not country_str:
        return None

    cleaned = country_str.strip().lower()
    if cleaned in COUNTRY_MAP:
        return COUNTRY_MAP[cleaned]

    if len(cleaned) == 3:
        return cleaned.upper()

    return country_str.strip().upper()
