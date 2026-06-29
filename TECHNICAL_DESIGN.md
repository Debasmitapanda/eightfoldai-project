# Technical Design: Multi-Source Candidate Data Transformer

This document outlines the architecture, data structures, merging rules, and design choices of the Multi-Source Candidate Data Transformer.

---

## 1. Pipeline Stages & Architectural Breakdown

The ingestion and normalization engine is structured as a deterministic pipeline comprising seven consecutive, isolated stages:

```
[Detect] ➔ [Extract] ➔ [Normalize] ➔ [Merge] ➔ [Confidence Scorer] ➔ [Project] ➔ [Validate]
```

1. **Detect**: Systematically crawls the input directory to locate target candidate files (CSV, JSON, Resume Text).
2. **Extract**: Selects reader modules (`CSVReader`, `JSONReader`, `ResumeParser`) based on file extension to parse attributes.
3. **Normalize**: Cleans attributes: phone numbers to E.164, dates to ISO `YYYY-MM`, skills to standard keywords, and countries to ISO-3166 Alpha-3.
4. **Merge**: Deduplicates profiles using a priority-matching heuristic (matching emails, phones, or token name similarity + current company).
5. **Confidence Scorer**: Computes field-level accuracy and boosts confidence when multiple sources agree on a property.
6. **Project**: Reshapes the unified profile into the configured output format defined by `config.json` (resolving path/from routings and list extractions).
7. **Validate**: Ensures the final JSON conforms to type constraints and mandatory field requirements.

---

## 2. Canonical Output Schema & Standardized Formats

The internal canonical profile format is enforced using **Pydantic** models to guarantee schema integrity:

- **Dates**: Standardized strictly as `YYYY-MM` (e.g. `2021-05`). Present/ongoing fields are represented as `null`.
- **Phones**: Formatted to E.164 (e.g. `+919876543210`). Messy inputs are stripped of symbols/spaces and prepended with a default country code if length is 10 digits.
- **Country**: Standardized to ISO-3166 Alpha-3 (e.g. `India` -> `IND`, `United States` -> `USA`) using a fast-lookup map.
- **Skill Names**: Canonicalized through a standard skills vocabulary (e.g., `JS`, `java script` -> `JavaScript`).
- **Location**: Structured as `{ city: string, region: string, country: string }` supporting 3-part comma splits.

---

## 3. Merge & Conflict-Resolution Policy

### Duplicate Matching Priority:
1. **Email**: Case-insensitive intersection check on all listed emails.
2. **Phone**: Exact comparison of normalized E.164 phone numbers.
3. **Name & Company**: Token-based Jaccard similarity score $\ge 0.8$ of candidate full names AND exact string match on current company.

### Conflict Resolution Strategy:
- **Field Overrides**: Structured source data (CSV/ATS JSON) automatically overrides unstructured resume extraction details.
- **List Union**: Skill sets, education, and career histories are combined, normalized, and deduplicated.
- **Confidence Scoring**: Aggregate confidence uses a probabilistic Noisy-OR calculation: $C_{merged} = 1 - (1 - C_1) \times (1 - C_2)$ when independent sources agree on a property.

---

## 4. Runtime Custom-Output Configuration

The dynamic projection engine decouples the internal canonical representation from the final API output format using a runtime `config.json`:
- **Path Routing**: Maps canonical paths using `from` to the output key specified in `path` (e.g., `"path": "primary_email", "from": "emails[0]"`).
- **Array Traversal**: Strips list brackets `[]` (e.g. `skills[].name`) to map all sub-properties into flat lists.
- **Missing Values**: Toggles missing fields to be returned as `null` or omitted completely using `on_missing` settings.

---

## 5. Edge Cases Handled & Scope Descoped

### Handled:
1. **Name Initials/Casing**: Standardized and compared via case-insensitive Jaccard token splits (e.g., `John A. Doe` matches `John Doe`).
2. **Malformed or Empty Inputs**: Parser isolates faulty files, logs error events, and processes remainder files without failing the pipeline.
3. **Years of Experience Heuristic**: Calculated chronologically from experience start/end dates, automatically replacing "Present" with the current year (2025).

### Descoped under Time Pressure:
1. **Real-time API/Web UI**: Excluded to focus on core CLI pipeline, correctness, and speed.
2. **AI-based Resume NLP**: Opted for a fast, local, deterministic regex-based text parser to keep dependencies minimal and scale efficiently.
3. **External Database**: Stored data in memory during processing, keeping setup lightweight.
