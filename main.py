import os
import json
import argparse
import logging
from typing import List, Dict, Any

from src.models.canonical import Candidate, Skill, Experience, Education, Location, Links, ProvenanceRecord
from src.ingestion.csv_reader import CSVReader
from src.ingestion.json_reader import JSONReader
from src.ingestion.resume_parser import ResumeParser
from src.merger.candidate_merger import CandidateMerger
from src.projection.projection_engine import ProjectionEngine
from src.validation.output_validator import OutputValidator

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("candidate_pipeline")

def map_raw_to_candidate(raw: Dict[str, Any]) -> Candidate:
    source_name = raw.get("source", "unknown")
    source_type = raw.get("source_type", "unstructured")
    method = "explicit field" if source_type == "structured" else "heuristic parsing"
    
    provenance = []
    if raw.get("full_name"):
        provenance.append(ProvenanceRecord(field="full_name", source=source_name, method=method))
    if raw.get("emails"):
        provenance.append(ProvenanceRecord(
            field="emails", 
            source=source_name, 
            method="regex pattern match" if source_type == "unstructured" else "explicit field"
        ))
    if raw.get("phones"):
        provenance.append(ProvenanceRecord(
            field="phones", 
            source=source_name, 
            method="regex pattern match" if source_type == "unstructured" else "explicit field"
        ))
    if raw.get("skills"):
        provenance.append(ProvenanceRecord(
            field="skills", 
            source=source_name, 
            method="keyword extraction" if source_type == "unstructured" else "explicit field"
        ))
    if raw.get("experience"):
        provenance.append(ProvenanceRecord(
            field="experience", 
            source=source_name, 
            method="heuristic parsing" if source_type == "unstructured" else "explicit field"
        ))

    skills = [
        Skill(
            name=s["name"],
            confidence=s.get("confidence", 0.95 if source_type == "structured" else 0.75),
            sources=s.get("sources", [source_name])
        )
        for s in raw.get("skills", [])
    ]

    experience = [
        Experience(
            company=e["company"],
            title=e.get("title"),
            start=e.get("start"),
            end=e.get("end")
        )
        for e in raw.get("experience", [])
    ]

    education = [
        Education(
            institution=edu["institution"],
            degree=edu.get("degree"),
            start=edu.get("start"),
            end=edu.get("end")
        )
        for edu in raw.get("education", [])
    ]

    return Candidate(
        full_name=raw.get("full_name"),
        emails=raw.get("emails", []),
        phones=raw.get("phones", []),
        location=Location(
            city=raw.get("location", {}).get("city"),
            region=raw.get("location", {}).get("region"),
            country=raw.get("location", {}).get("country")
        ),
        links=Links(
            github=raw.get("links", {}).get("github"),
            linkedin=raw.get("links", {}).get("linkedin")
        ),
        headline=raw.get("headline"),
        years_experience=raw.get("years_experience", 0.0),
        skills=skills,
        experience=experience,
        education=education,
        provenance=provenance
    )

def main():
    parser = argparse.ArgumentParser(description="Multi-Source Candidate Data Transformer Pipeline")
    parser.add_argument("--input", required=True, help="Directory containing raw candidate data files")
    parser.add_argument("--config", required=True, help="Path to config.json mapping output projection")
    parser.add_argument("--output", required=True, help="Path to write the final projected and validated JSON")
    args = parser.parse_args()

    if not os.path.exists(args.config):
        logger.error(f"Configuration file not found: {args.config}")
        return

    try:
        with open(args.config, "r", encoding="utf-8") as f:
            config = json.load(f)
    except Exception as e:
        logger.error(f"Error parsing config file: {e}")
        return

    skill_mapping = config.get("skill_mappings", None)

    if not os.path.isdir(args.input):
        logger.error(f"Input path is not a directory: {args.input}")
        return

    raw_candidates = []
    csv_reader = CSVReader()
    json_reader = JSONReader()
    resume_parser = ResumeParser()

    logger.info(f"Scanning directory: {args.input}")
    for root_dir, _, files in os.walk(args.input):
        for file in files:
            filepath = os.path.join(root_dir, file)
            ext = os.path.splitext(file)[1].lower()
            
            logger.info(f"Parsing file: {file}")
            file_records = []
            if ext == ".csv":
                file_records = csv_reader.read(filepath)
            elif ext == ".json":
                file_records = json_reader.read(filepath)
            elif ext in [".txt", ".pdf", ".docx"]:
                file_records = resume_parser.read(filepath)
            else:
                logger.info(f"Skipping unsupported file extension: {ext}")
                continue

            for rec in file_records:
                try:
                    candidate_obj = map_raw_to_candidate(rec)
                    raw_candidates.append(candidate_obj)
                except Exception as e:
                    logger.warning(f"Error converting raw record from {file} to Candidate model: {e}")

    logger.info(f"Ingested {len(raw_candidates)} candidate records.")

    merger = CandidateMerger(skill_mapping=skill_mapping)
    merged_candidates = merger.merge_all(raw_candidates)
    logger.info(f"Merged into {len(merged_candidates)} unique candidate profiles.")

    projector = ProjectionEngine(config=config)
    validator = OutputValidator(config=config)
    final_output = []

    for mc in merged_candidates:
        try:
            projected = projector.project(mc)
            validation_errors = validator.validate(projected)
            if validation_errors:
                logger.error(f"Validation failed for candidate {mc.full_name or mc.candidate_id}: {validation_errors}")
            
            final_output.append(projected)
        except Exception as e:
            logger.error(f"Error projecting candidate {mc.full_name or mc.candidate_id}: {e}")

    try:
        output_dir = os.path.dirname(args.output)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)
            
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(final_output, f, indent=2)
        logger.info(f"Pipeline executed successfully. Output written to {args.output}")
    except Exception as e:
        logger.error(f"Failed to write output to {args.output}: {e}")

if __name__ == "__main__":
    main()
