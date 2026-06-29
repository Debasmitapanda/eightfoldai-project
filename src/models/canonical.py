from typing import List, Optional
from uuid import UUID, uuid4
from pydantic import BaseModel, Field

class Location(BaseModel):
    city: Optional[str] = None
    region: Optional[str] = None
    country: Optional[str] = None

class Links(BaseModel):
    github: Optional[str] = None
    linkedin: Optional[str] = None

class Skill(BaseModel):
    name: str
    confidence: float = 1.0
    sources: List[str] = Field(default_factory=list)

class Experience(BaseModel):
    company: str
    title: Optional[str] = None
    start: Optional[str] = None  # YYYY-MM
    end: Optional[str] = None    # YYYY-MM

class Education(BaseModel):
    institution: str
    degree: Optional[str] = None
    start: Optional[str] = None
    end: Optional[str] = None

class ProvenanceRecord(BaseModel):
    field: str
    source: str
    method: str

class Candidate(BaseModel):
    candidate_id: UUID = Field(default_factory=uuid4)
    full_name: Optional[str] = None
    emails: List[str] = Field(default_factory=list)
    phones: List[str] = Field(default_factory=list)
    location: Location = Field(default_factory=Location)
    links: Links = Field(default_factory=Links)
    headline: Optional[str] = None
    years_experience: float = 0.0
    skills: List[Skill] = Field(default_factory=list)
    experience: List[Experience] = Field(default_factory=list)
    education: List[Education] = Field(default_factory=list)
    provenance: List[ProvenanceRecord] = Field(default_factory=list)
    overall_confidence: float = 1.0
