import os
from src.ingestion.csv_reader import CSVReader
from src.ingestion.json_reader import JSONReader
from src.ingestion.resume_parser import ResumeParser

def test_csv_reader(tmp_path):
    csv_file = tmp_path / "test_candidates.csv"
    csv_content = (
        "name,email,phone,company,title,skills,location,years_experience\n"
        "Amit Sharma,amit.sharma@gmail.com,9876543210,Google,Senior Engineer,Python,Bangalore,4\n"
    )
    csv_file.write_text(csv_content)
    
    reader = CSVReader()
    records = reader.read(str(csv_file))
    
    assert len(records) == 1
    rec = records[0]
    assert rec["full_name"] == "Amit Sharma"
    assert rec["emails"] == ["amit.sharma@gmail.com"]
    assert rec["phones"] == ["9876543210"]
    assert rec["headline"] == "Senior Engineer"
    assert rec["years_experience"] == 4.0
    assert len(rec["skills"]) == 1
    assert rec["skills"][0]["name"] == "Python"
    assert rec["location"]["city"] == "Bangalore"

def test_json_reader(tmp_path):
    json_file = tmp_path / "test_candidate.json"
    json_content = """
    {
      "full_name": "Priya Patel",
      "emails": ["patel.priya@outlook.com"],
      "phones": ["+14255550144"],
      "location": {
        "city": "Redmond",
        "country": "USA"
      },
      "headline": "Product Lead",
      "years_experience": 5.0,
      "skills": ["React", "Agile"],
      "experience": [
        {
          "company": "Microsoft",
          "title": "Product Lead",
          "start": "2020-01",
          "end": "2025-01"
        }
      ]
    }
    """
    json_file.write_text(json_content)
    
    reader = JSONReader()
    records = reader.read(str(json_file))
    
    assert len(records) == 1
    rec = records[0]
    assert rec["full_name"] == "Priya Patel"
    assert rec["emails"] == ["patel.priya@outlook.com"]
    assert rec["location"]["city"] == "Redmond"
    assert rec["location"]["country"] == "USA"
    assert len(rec["experience"]) == 1
    assert rec["experience"][0]["company"] == "Microsoft"

def test_resume_parser(tmp_path):
    resume_file = tmp_path / "resume.txt"
    resume_content = (
        "Amit Sharma\n\n"
        "Email: amit.sharma@gmail.com\n"
        "Phone: +91 98765 43210\n"
        "GitHub: github.com/amitsharma\n\n"
        "Experience:\n"
        "Software Engineer at Amazon\n"
        "2021-2025\n\n"
        "Skills:\n"
        "Python\n"
        "Java\n"
        "AWS\n"
    )
    resume_file.write_text(resume_content)
    
    parser = ResumeParser()
    records = parser.read(str(resume_file))
    
    assert len(records) == 1
    rec = records[0]
    assert rec["full_name"] == "Amit Sharma"
    assert "amit.sharma@gmail.com" in rec["emails"]
    assert "+91 98765 43210" in rec["phones"]
    assert rec["links"]["github"] == "https://github.com/amitsharma"
    assert len(rec["experience"]) == 1
    assert rec["experience"][0]["company"] == "Amazon"
    assert rec["experience"][0]["title"] == "Software Engineer"
    assert rec["experience"][0]["start"] == "2021"
    assert rec["experience"][0]["end"] == "2025"
    
    skills = [s["name"] for s in rec["skills"]]
    assert "Python" in skills
    assert "Java" in skills
    assert "AWS" in skills
