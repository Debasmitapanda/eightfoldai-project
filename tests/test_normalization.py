from src.normalization.phone import normalize_phone
from src.normalization.date import normalize_date
from src.normalization.skill import normalize_skill

def test_phone_normalization():
    assert normalize_phone("9876543210") == "+919876543210"
    assert normalize_phone("+91 98765 43210") == "+919876543210"
    assert normalize_phone("00919876543210") == "+919876543210"
    assert normalize_phone("1-800-555-0199", default_country_code="+1") == "+18005550199"
    assert normalize_phone(None) is None
    assert normalize_phone("") is None

def test_date_normalization():
    assert normalize_date("2021-05-15") == "2021-05"
    assert normalize_date("2021-05") == "2021-05"
    assert normalize_date("2021") == "2021-01"
    assert normalize_date("Jan 2021") == "2021-01"
    assert normalize_date("January 2021") == "2021-01"
    assert normalize_date("05/2021") == "2021-05"
    assert normalize_date("Present") is None
    assert normalize_date("Current") is None
    assert normalize_date("") is None

def test_skill_normalization():
    custom_map = {
        "JavaScript": ["js", "javascript", "java script"],
        "Python": ["python3", "python"]
    }
    assert normalize_skill("JS", custom_map) == "JavaScript"
    assert normalize_skill("javascript", custom_map) == "JavaScript"
    assert normalize_skill("java script", custom_map) == "JavaScript"
    assert normalize_skill("Python3", custom_map) == "Python"
    assert normalize_skill("python", custom_map) == "Python"
    assert normalize_skill("AWS", custom_map) == "AWS"
    assert normalize_skill("docker", custom_map) == "Docker"
