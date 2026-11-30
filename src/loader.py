"""
loader.py
Loads a small part of Natural Questions, keeps only the useful fields,
and saves a slim copy to disk. Later runs load the slim copy (fast).

Run:   python3 loader.py
Use:   from loader import get_data
       ds = get_data()
"""

from pathlib import Path
from datasets import load_dataset, load_from_disk
import re 
from html import unescape 

NUM_FILES = 1            # each file is ~200MB and ~1,070 questions (max 287)
SAVE_DIR = Path(__file__).resolve().parent.parent / "data" / "nq_slim"
REPO = "google-research-datasets/natural_questions"

def html_text(html_bytes, start, end):
    raw = html_bytes[start:end].decode("utf-8", errors="ignore")
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", raw))).strip() 


def slim(ex):
    ann = ex["annotations"]

    html_bytes = ex["document"]["html"].encode("utf-8")
    la = ann["long_answer"][0]

    long_answer = ""
    if la["start_byte"] >= 0:
        long_answer = html_text(html_bytes, la["start_byte"], la["end_byte"])

    cands = ex["long_answer_candidates"]
    negatives = []
    for j in range(len(cands["start_byte"])):
        if not cands["top_level"][j] or j == la["candidate_index"]:
            continue 
        s, e = cands["start_byte"][j], cands["end_byte"][j]
        if html_bytes[s:e].startswith(b"<P>"):
            text = html_text(html_bytes, s, e)
            if len(text.split()) > 20:
                negatives.append(text)

    short_answers = list(ann["short_answers"][0]["text"])

    yes_no = ann["yes_no_answer"][0]

    return {
        "id": ex["id"],
        "question": ex["question"]["text"],
        "title": ex["document"]["title"],
        "url": ex["document"]["url"],
        "long_answer": long_answer,
        "short_answers": short_answers,
        "yes_no": yes_no,
        "has_answer": bool(long_answer) or bool(short_answers) or yes_no != -1,
        "negatives": negatives[:10]
    }

def build():
    files = [f"default/train-{i:05d}-of-00287.parquet" for i in 
             range(NUM_FILES)]
    print(f"Loading {len(files)} file(s)...")
    raw = load_dataset(REPO, data_files=files, split="train")

    print("Slimming...")
    ds = raw.map(slim, remove_columns=raw.column_names)


    SAVE_DIR.parent.mkdir(parents=True, exist_ok=True)
    ds.save_to_disk(str(SAVE_DIR))
    print(f"Saved {len(ds)} rows to {SAVE_DIR}")
    return ds 

def get_data(rebuild=False):
    if SAVE_DIR.exists() and not rebuild:
        return load_from_disk(str(SAVE_DIR))

    return build() 

if __name__ == "__main__":
    ds = get_data() 

    print(f"\nRows: {len(ds)}")
    print(f"With an answer: {sum(ds['has_answer'])}")
    print(f"Columns: {len(ds.column_names)}")

    ex = next(r for r in ds if r["short_answers"])
    print("\nExamples:")
    print(" Q: ", ex["question"])
    print(" Page: ", ex["title"])
    print(" Short: ", ex["short_answers"])
    print(" Long: ", ex["long_answer"][:200], "...")