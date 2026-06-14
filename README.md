# Redrob AI Candidate Discovery & Ranking System

This repository contains the candidate discoverer and ranker codebase developed for the Redrob Intelligent Candidate Discovery & Ranking Hackathon.

## Overview

The system is designed to identify the top 100 candidates for the **Senior AI Engineer — Founding Team** role from a pool of 100,000 candidates (`candidates.jsonl`). It operates within a strict CPU-only execution window of under 10 seconds, leveraging a multi-stage filtering pipeline to eliminate synthetic "honeypot" profiles, screen out non-technical applicants, and calculate candidate fit based on a weighted multi-dimensional rubric.

## System Architecture

The ranking pipeline consists of four serial stages:

1. **Load and Stream Parse**: Candidacy records are loaded line-by-line using Python streams to maintain a negligible RAM footprint (<20MB).
2. **Integrity & Honeypot Filter**: Candidate data is audited for synthetic generation signatures:
   - Skill durations exceeding total career experience.
   - Skill items claiming advanced/expert proficiency with 0 duration.
   - Duplicate career history descriptions.
   - Disjointed career histories (e.g. Sales Executive title with Brand Design descriptions).
3. **Role Alignment (Technical Screening)**: Excludes non-technical roles (Sales, HR, Mechanical, Civil, Operations, Marketing) by checking current titles and headlines against blocked keywords, ensuring only software/data/ML engineers proceed.
4. **Weighted Rubric Scoring**: Scores candidates across:
   - **Skills Match (30%)**: Matches must-have skills (Python, Embeddings, Vector Search, Search Evaluation NDCG/MRR/MAP, FAISS, Pinecone) and nice-to-haves (fine-tuning, LoRA, PyTorch).
   - **Career Trajectory (25%)**: Prioritizes candidates in the 6-8 year experience range with titles in ML/AI/Search, penalizing job hoppers and consulting-only backgrounds.
   - **Impact Signals (25%)**: Scans job descriptions for shipping verbs and quantifiable metric achievements.
   - **Behavioral Fit (20%)**: Checks notice period (sub-30 day buyout is highly prioritized), recruiter response rates, response times, target location proximity (Noida, Pune, Delhi NCR), and willingness to relocate.
5. **Tie-Breaking**: Sorts final scores descending, and candidate IDs ascending to break score ties deterministically.

## Benchmarks & Performance
- **Dataset Size**: 100,000 candidates
- **Honeypots Disqualified**: 55,942
- **Non-Technical Roles Screened Out**: 30,504
- **Scored Technical Profiles**: 13,554
- **Total Pipeline Execution Latency**: **4.35 seconds** (on CPU only)

---

## Installation & Setup

Ensure you have Python 3.10+ installed.

1. **Clone the Repository**:
   ```bash
   git clone https://github.com/antigravity/redrob-candidate-ranker.git
   cd redrob-candidate-ranker
   ```

2. **Install Dependencies**:
   The primary candidate ranker runs on standard Python libraries. To generate the deck PDF, install the required packages:
   ```bash
   pip install -r requirements.txt
   ```

---

## Usage Commands

### 1. Run the Candidate Ranker
Execute the following command to process the candidate pool and write the top 100 ranks to a CSV:
```bash
python rank.py --candidates ./candidates.jsonl --out ./submission.csv
```
*(Supports reading `.jsonl` or `.jsonl.gz` formats directly)*

### 2. Validate the Output File
Run the hackathon validator script on the generated CSV file to confirm formatting and rules:
```bash
python validate_submission.py submission.csv
```

### 3. Generate the Slide Deck PDF
To build the slide deck detailing the technical approach, run:
```bash
python generate_pdf.py presentation.pdf
```
This produces `presentation.pdf` in your directory.

---

## Code Deliverables

The repository includes:
- [rank.py](file:///c:/Users/Nishita%20rana/Desktop/india%20runs/rank.py): CLI runner for the pipeline.
- [utils.py](file:///c:/Users/Nishita%20rana/Desktop/india%20runs/utils.py): Filtering, scoring, and recruiter reasoning modules.
- [generate_pdf.py](file:///c:/Users/Nishita%20rana/Desktop/india%20runs/generate_pdf.py): Script generating the landscape presentation PDF.
- [submission_metadata.yaml](file:///c:/Users/Nishita%20rana/Desktop/india%20runs/submission_metadata.yaml): Meta metadata mapping for evaluation verification.
- [requirements.txt](file:///c:/Users/Nishita%20rana/Desktop/india%20runs/requirements.txt): Declared Python packages list.
