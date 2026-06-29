from src.models.canonical import Candidate, Skill, Experience, Location, ProvenanceRecord
from src.merger.candidate_merger import CandidateMerger

def test_candidate_matching():
    merger = CandidateMerger()
    
    # Match by email
    c1 = Candidate(full_name="Amit Sharma", emails=["amit.sharma@gmail.com"])
    c2 = Candidate(full_name="Amit A. Sharma", emails=["AMIT.SHARMA@gmail.com"])
    assert merger.match_candidates(c1, c2) is True
    
    # Match by phone
    c3 = Candidate(full_name="Amit Sharma", phones=["+91 98765 43210"])
    c4 = Candidate(full_name="Amit A. Sharma", phones=["9876543210"])
    assert merger.match_candidates(c3, c4) is True
    
    # Match by Jaccard name similarity + current company match
    c5 = Candidate(
        full_name="Amit Sharma", 
        experience=[Experience(company="Google", title="Engineer")]
    )
    c6 = Candidate(
        full_name="Amit S.", 
        experience=[Experience(company="Google", title="SE")]
    )
    
    c7 = Candidate(
        full_name="Amitash Sharma", 
        experience=[Experience(company="Google", title="SE")]
    )
    c8 = Candidate(
        full_name="Amitash Sharma", 
        experience=[Experience(company="Google", title="Engineer")]
    )
    assert merger.match_candidates(c7, c8) is True
    
    c9 = Candidate(
        full_name="Amitash Sharma", 
        experience=[Experience(company="Amazon")]
    )
    assert merger.match_candidates(c8, c9) is False

def test_candidate_merging():
    merger = CandidateMerger()
    
    c1 = Candidate(
        full_name="Amit Sharma",
        emails=["amit.sharma@gmail.com"],
        phones=["+919876543210"],
        location=Location(city="Bangalore"),
        skills=[Skill(name="Python", confidence=0.95, sources=["candidates.csv"])],
        experience=[Experience(company="Google", title="Senior Engineer", start="2022-01")],
        provenance=[ProvenanceRecord(field="full_name", source="candidates.csv", method="explicit field")]
    )
    
    c2 = Candidate(
        full_name="Amit A. Sharma",
        emails=["amit.sharma@gmail.com"],
        phones=["9876543210"],
        location=Location(city="Bangalore", country="India"),
        skills=[
            Skill(name="Python", confidence=0.75, sources=["resume.txt"]),
            Skill(name="Java", confidence=0.75, sources=["resume.txt"])
        ],
        experience=[
            Experience(company="Google", title="SWE", start="2022-01"),
            Experience(company="Amazon", title="Intern", start="2020-01", end="2021-12")
        ],
        provenance=[ProvenanceRecord(field="full_name", source="resume.txt", method="heuristic parsing")]
    )
    
    merged = merger.merge_candidates(c1, c2)
    
    assert merged.full_name == "Amit Sharma"
    assert len(merged.emails) == 1
    assert "amit.sharma@gmail.com" in merged.emails
    assert len(merged.phones) == 1
    assert "+919876543210" in merged.phones
    
    assert merged.location.city == "Bangalore"
    assert merged.location.country == "IND"
    
    skills_map = {s.name: s for s in merged.skills}
    assert "Python" in skills_map
    assert "Java" in skills_map
    assert skills_map["Python"].confidence == 0.99
    
    assert len(merged.experience) == 2
    companies = [e.company for e in merged.experience]
    assert "Google" in companies
    assert "Amazon" in companies
