import json
import argparse
import csv
import gzip
import time
import os
import sys
from utils import is_honeypot, is_technical_engineer, score_candidate, generate_reasoning

def parse_args():
    parser = argparse.ArgumentParser(description="Redrob Candidate Discovery & Ranking Ranker")
    parser.add_argument("--candidates", required=True, help="Path to candidates.jsonl or candidates.jsonl.gz")
    parser.add_argument("--out", required=True, help="Path to output submission.csv")
    return parser.parse_args()

def open_candidates_file(path):
    if path.endswith('.gz'):
        return gzip.open(path, 'rt', encoding='utf-8')
    return open(path, 'r', encoding='utf-8')

def main():
    args = parse_args()
    
    print(f"Starting candidate discovery pipeline...")
    print(f"Input: {args.candidates}")
    print(f"Output: {args.out}")
    
    start_time = time.time()
    
    total_processed = 0
    total_honeypots = 0
    total_non_tech = 0
    total_qualified = 0
    
    scored_candidates = []
    
    try:
        with open_candidates_file(args.candidates) as f:
            for line in f:
                if not line.strip():
                    continue
                total_processed += 1
                
                if total_processed % 20000 == 0:
                    print(f"Processed {total_processed} candidates...")
                    
                c = json.loads(line)
                
                # Step 1: Filter out honeypots (integrity check)
                if is_honeypot(c):
                    total_honeypots += 1
                    continue
                    
                # Step 2: Screen out non-technical titles and profiles
                if not is_technical_engineer(c):
                    total_non_tech += 1
                    continue
                    
                # Step 3: Score the valid candidates
                total_qualified += 1
                score, s, t, imp, b = score_candidate(c)
                
                scored_candidates.append({
                    "candidate_id": c.get("candidate_id"),
                    "score": round(score, 3),
                    "s_score": s,
                    "t_score": t,
                    "i_score": imp,
                    "b_score": b,
                    "raw_candidate": c
                })
    except FileNotFoundError:
        print(f"Error: Candidates file '{args.candidates}' not found.")
        sys.exit(1)
    except Exception as e:
        print(f"Error reading file: {e}")
        sys.exit(1)
        
    print(f"Filtering and scoring complete. Summary:")
    print(f"  - Total processed: {total_processed}")
    print(f"  - Honeypots filtered: {total_honeypots}")
    print(f"  - Non-technical roles filtered: {total_non_tech}")
    print(f"  - Qualified candidates: {total_qualified}")
    
    # Step 4: Sort. Primary key: score (descending), Secondary key: candidate_id (ascending)
    # Python's sort is stable. We sort by candidate_id ascending first, then by score descending.
    scored_candidates.sort(key=lambda x: x["candidate_id"])
    scored_candidates.sort(key=lambda x: x["score"], reverse=True)
    
    # Step 5: Select top 100 and write CSV
    top_100 = scored_candidates[:100]
    
    # Ensure parent directory of output exists
    out_dir = os.path.dirname(args.out)
    if out_dir and not os.path.exists(out_dir):
        os.makedirs(out_dir, exist_ok=True)
        
    try:
        with open(args.out, 'w', encoding='utf-8', newline='') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(["candidate_id", "rank", "score", "reasoning"])
            
            for rank_idx, item in enumerate(top_100, 1):
                c = item["raw_candidate"]
                final_score = item["score"]
                
                # Generate natural 1-2 sentence justification
                reasoning = generate_reasoning(
                    c, final_score, 
                    item["s_score"], item["t_score"], 
                    item["i_score"], item["b_score"]
                )
                
                writer.writerow([
                    item["candidate_id"],
                    rank_idx,
                    round(final_score, 3),
                    reasoning
                ])
                
        print(f"Successfully wrote top 100 rankings to '{args.out}'.")
    except Exception as e:
        print(f"Error writing output file: {e}")
        sys.exit(1)
        
    elapsed = time.time() - start_time
    print(f"Pipeline finished in {elapsed:.2f} seconds.")

if __name__ == '__main__':
    main()
