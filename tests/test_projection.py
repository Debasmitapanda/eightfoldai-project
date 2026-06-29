import pytest
from src.models.canonical import Candidate, Skill, Location, ProvenanceRecord
from src.projection.projection_engine import ProjectionEngine
from src.validation.output_validator import OutputValidator

def test_projection_and_validation():
    candidate = Candidate(
        full_name="Amit Sharma",
        emails=["amit.sharma@gmail.com", "amit.s@company.com"],
        phones=["+919876543210"],
        location=Location(city="Bangalore", country="India"),
        skills=[Skill(name="Python", confidence=0.95, sources=["candidates.csv"])],
        provenance=[ProvenanceRecord(field="full_name", source="candidates.csv", method="explicit field")]
    )
    
    config = {
        "fields": [
            {"path": "full_name", "type": "string", "required": True},
            {"path": "primary_email", "from": "emails[0]", "type": "string"},
            {"path": "city", "from": "location.city", "type": "string"},
            {"path": "skills", "from": "skills[].name", "type": "string[]"}
        ],
        "include_confidence": True,
        "include_provenance": True,
        "on_missing": "null"
    }
    
    projector = ProjectionEngine(config)
    projected = projector.project(candidate)
    
    assert projected["full_name"] == "Amit Sharma"
    assert projected["primary_email"] == "amit.sharma@gmail.com"
    assert projected["city"] == "Bangalore"
    assert projected["skills"] == ["Python"]
    assert projected["overall_confidence"] == candidate.overall_confidence
    assert len(projected["provenance"]) == 1

    validator = OutputValidator(config)
    errors = validator.validate(projected)
    assert len(errors) == 0

def test_missing_values_and_toggles():
    candidate = Candidate(
        full_name="Priya Patel",
        emails=[]
    )
    
    config_null = {
        "fields": [
            {"path": "full_name", "type": "string", "required": True},
            {"path": "primary_email", "from": "emails[0]", "type": "string"}
        ],
        "include_confidence": False,
        "include_provenance": False,
        "on_missing": "null"
    }
    
    projector = ProjectionEngine(config_null)
    projected = projector.project(candidate)
    
    assert projected["full_name"] == "Priya Patel"
    assert "primary_email" in projected
    assert projected["primary_email"] is None
    assert "overall_confidence" not in projected
    assert "provenance" not in projected

    config_omit = {
        "fields": [
            {"path": "full_name", "type": "string", "required": True},
            {"path": "primary_email", "from": "emails[0]", "type": "string"}
        ],
        "include_confidence": False,
        "include_provenance": False,
        "on_missing": "omit"
    }
    
    projector_omit = ProjectionEngine(config_omit)
    projected_omit = projector_omit.project(candidate)
    
    assert projected_omit["full_name"] == "Priya Patel"
    assert "primary_email" not in projected_omit

    config_req = {
        "fields": [
            {"path": "headline", "type": "string", "required": True}
        ],
        "on_missing": "null"
    }
    projector_req = ProjectionEngine(config_req)
    
    with pytest.raises(ValueError, match="Required field 'headline' \\(source: 'headline'\\) is missing or empty."):
        projector_req.project(candidate)
