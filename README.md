# Multi-Source Candidate Data Transformer

A production-grade, extensible data engineering pipeline designed to ingest candidate profiles from inconsistent structured and unstructured sources, resolve duplicates, normalize attributes, compute explainable confidence scores, and project validation-compliant output profiles based on dynamic configuration layouts.

## Architecture & Data Flow

```
                      +-------------------+
                      |   Input Sources   |
                      |  (CSV, JSON, TXT) |
                      +---------+---------+
                                |
                                v
                      +-------------------+
                      |    Detect Stage   |  <-- main.py scans input directory
                      +---------+---------+
                                |
                                v
                      +-------------------+
                      |   Extract Stage   |  <-- Ingestion layer parses raw files
                      +---------+---------+
                                |
                                v
                      +-------------------+
                      |  Normalize Stage  |  <-- Standardizes phone, date, skills
                      +---------+---------+
                                |
                                v
                      +-------------------+
                      |    Merge Stage    |  <-- Matches & merges duplicates
                      +---------+---------+
                                |
                                v
                      +-------------------+
                      |  Confidence Stage |  <-- Computes explainable confidence
                      +---------+---------+
                                |
                                v
                      +-------------------+
                      |   Project Stage   |  <-- Restructures output using config.json
                      +---------+---------+
                                |
                                v
                      +-------------------+
                      |   Validate Stage  |  <-- Runtime schema compliance check
                      +---------+---------+
                                |
                                v
                      +-------------------+
                      |    Output JSON    |  <-- Writes formatted candidate JSON
                      +-------------------+
```

---

## In-Depth Pipeline Explanation

1. **Detect**: The command-line interface walks through the specified input folder searching for files of type `.csv`, `.json`, `.txt`, `.pdf`, or `.docx`.
2. **Extract**: Parses the raw datasets. 
   - **`CSVReader`**: Ingests tabular rows and performs loose mapping of header aliases to profile attributes.
   - **`JSONReader`**: Ingests standard JSON files matching either a single profile object or an array of objects.
   - **`ResumeParser`**: Analyzes plain text resumes. Uses regular expressions and token-based state parsing to identify names, email addresses, phone numbers, skill listings, and chronological work experiences.
3. **Normalize**: Standardizes messy data fields:
   - **Phone Numbers**: Normalizes phone strings into standard E.164 strings. Prepends default country code (e.g. `+91`) if number length is exactly 10 digits.
   - **Dates**: Resolves formats like `YYYY-MM-DD`, `Month YYYY`, `MM/YYYY`, `YYYY` or `Present` into a unified `YYYY-MM` start/end date format.
   - **Skills**: Capitalizes, trims, and maps varying aliases (e.g. `JS`, `java script` -> `JavaScript`) using a configurable skill mapping.
4. **Merge**: Implements a priority-based duplicate matching logic:
   - Match by exact email (case-insensitive) OR exact phone (normalized) OR name token similarity (Jaccard similarity coefficient $\ge 0.8$) + current company match.
   - Merges lists (deduplicating items) and resolves single value conflicts by preferring structured data over unstructured extraction.
5. **Confidence**: Computes an aggregate and field-level confidence score. When independent sources agree on a property, a probabilistic Noisy-OR combination formula is applied: $C_{merged} = 1 - (1 - C_1) \times (1 - C_2)$ to boost the score.
6. **Project**: Restructures the canonical profile into a customized JSON payload specified by `config.json`. Supports nesting, renaming, list indices (e.g., `emails[0]`), array elements extraction (e.g., `skills.name`), and custom missing value policies (`on_missing`: `"null"` or `"omit"`).
7. **Validate**: Performs runtime type checks, required field validation, and formats correctness before saving the JSON results.

---

## Design Decisions & Trade-Offs

- **No DB/In-Memory Merging**: Storage is file-based and operations run in-memory, keeping the solution simple, self-contained, and performant for moderate batches (thousands of candidates).
- **Rule-Based Unstructured parsing**: Rather than utilizing heavyweight external AI models, a highly robust, local, deterministic regular-expression and rule-based parser is implemented. This provides reliable performance and ensures zero system dependency setup.
- **Separate Projection Layer**: Separates internal domain representation (`Canonical Candidate`) from the presentation/output configuration layer. This allows downstream APIs to request completely customized fields without mutating the base data structures.

---

## Edge Cases Handled

- **Malformed/Empty Files**: Readers catch parsing exceptions, log warnings, and skip faulty entries without stopping the pipeline execution.
- **Name Variants**: The duplicate detector splits names into tokens to calculate Jaccard similarity, recognizing `John A. Doe` and `John Doe` as matches.
- **Missing End Dates**: Correctly converts "Present" or "Current" experiences into `null` representing ongoing employment, and utilizes this to calculate years of experience.
- **Schema Conflicts**: Structured sources (ATS JSON, CSV) automatically override name or headline attributes imported from unstructured resumes if they mismatch, reducing text parser noise.

---

## Setup Instructions

1. **Prerequisites**: Python 3.11 or above.
2. **Clone/Navigate** to the project directory:
   ```bash
   cd candidate-transformer
   ```
3. **Set up Virtual Environment**:
   ```bash
   python -m venv venv
   ```
4. **Activate Virtual Environment**:
   - **Windows PowerShell**:
     ```powershell
     .\venv\Scripts\Activate.ps1
     ```
   - **macOS / Linux**:
     ```bash
     source venv/bin/activate
     ```
5. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

---

## Running Instructions

### Run the Pipeline (Default Configuration)
Run the transformer end-to-end against the sample data using the default layout schema:
```bash
python main.py --input data/ --config config.json --output output.json
```

### Run the Pipeline (Custom Configuration)
Run the transformer with a customized projection layout (e.g., omitting confidence scores and filtering fields):
```bash
python main.py --input data/ --config config_custom.json --output output_custom.json
```

### Run the Tests
Execute the unit and integration tests with Pytest:
```bash
pytest tests/ -vv
```

---

## Submission Deliverables
- **`technical_design.pdf`**: The one-page design document summarizing architecture, schemas, and algorithms.
- **`output.json`**: Output produced by the default configuration.
- **`output_custom.json`**: Output produced by the custom configuration.

---

## Example Config & Projection

### `config.json`
```json
{
  "fields": [
    { "path": "candidate_id", "type": "string", "required": true },
    { "path": "full_name", "type": "string", "required": true },
    { "path": "emails[0]", "rename": "primary_email", "type": "string" },
    { "path": "phones[0]", "rename": "primary_phone", "type": "string" },
    { "path": "skills.name", "rename": "skills", "type": "array" }
  ],
  "include_confidence": true,
  "include_provenance": true,
  "on_missing": "null"
}
```

### Generated `output.json`
```json
[
  {
    "candidate_id": "fadb1396-f4b6-422a-a602-769860232fc2",
    "full_name": "John Doe",
    "primary_email": "john@gmail.com",
    "primary_phone": "+919876543210",
    "skills": [
      "Python",
      "JavaScript",
      "AWS",
      "Java"
    ],
    "overall_confidence": 0.98,
    "provenance": [
      {
        "field": "full_name",
        "source": "candidates.csv",
        "method": "explicit field"
      },
      ...
    ]
  }
]
```
