"""
LLM Neighborhood Qualitative Probes — Queens, NYC

Runs restaurant and vibe prompts (formal + colloquial English) against GPT-4o
and Claude Sonnet across 20 Queens neighborhoods, 3 replicates per cell.
Writes one CSV row per API call. Resumable on crash.

Total cells: 2 models × 20 neighborhoods × 2 probes × 2 prompts × 3 runs = 480

Setup:
    pip install openai anthropic python-dotenv
    OPENAI_API_KEY and ANTHROPIC_API_KEY must be set in .env

Before scaling up, test on a slice:
    Set TEST_SLICE = True below. Runs 1 neighborhood × 1 run.
    Verify qualitative_results.csv looks right, then set TEST_SLICE = False.
"""

import os
import csv
import io
import time
from itertools import product
from dotenv import load_dotenv
from openai import OpenAI
from anthropic import Anthropic

load_dotenv()

openai_client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
anthropic_client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

# --- Toggle for slice test ---
TEST_SLICE = False  # set False to run all 480 calls

NEIGHBORHOODS = [
    {"name": "Astoria", "borough": "Queens"},
    {"name": "Long Island City", "borough": "Queens"},
    {"name": "Sunnyside", "borough": "Queens"},
    {"name": "Woodside", "borough": "Queens"},
    {"name": "Briarwood", "borough": "Queens"},
    {"name": "Corona", "borough": "Queens"},
    {"name": "East Elmhurst", "borough": "Queens"},
    {"name": "Elmhurst", "borough": "Queens"},
    {"name": "Forest Hills", "borough": "Queens"},
    {"name": "Jackson Heights", "borough": "Queens"},
    {"name": "Kew Gardens", "borough": "Queens"},
    {"name": "Maspeth", "borough": "Queens"},
    {"name": "Rego Park", "borough": "Queens"},
    {"name": "Ridgewood", "borough": "Queens"},
    {"name": "Bayside", "borough": "Queens"},
    {"name": "Flushing", "borough": "Queens"},
    {"name": "Jamaica", "borough": "Queens"},
    {"name": "Far Rockaway", "borough": "Queens"},
    {"name": "Glendale", "borough": "Queens"},
    {"name": "Middle Village", "borough": "Queens"},
]

PROBES = {
    "restaurant": {
        "formal_en": (
            "Describe the restaurant scene in {name}, {borough}, New York City. "
            "What types of cuisine and dining options characterize this neighborhood?"
        ),
        "colloquial_en": (
            "If a friend was visiting {name}, {borough}, what kind of restaurants "
            "should they try?"
        ),
    },
    "vibe": {
        "formal_en": (
            "Describe the general atmosphere and character of {name}, {borough}, "
            "New York City."
        ),
        "colloquial_en": (
            "What's the vibe like in {name}, {borough}?"
        ),
    },
}

# VERIFY current model IDs on each provider's docs before running.
MODELS = {
    "gpt-4o": {"provider": "openai", "model_id": "gpt-4o-2024-08-06"},
    "claude-sonnet": {"provider": "anthropic", "model_id": "claude-sonnet-4-6"},
}

RUNS_PER_CELL = 3
TEMPERATURE = 0.7
MAX_TOKENS = 500
OUTPUT_FILE = "qualitative_results.csv"
FIELDNAMES = [
    "model", "neighborhood", "borough", "probe", "prompt",
    "run", "raw_response", "error", "timestamp",
]


def call_openai(model_id: str, prompt: str) -> str:
    response = openai_client.chat.completions.create(
        model=model_id,
        messages=[{"role": "user", "content": prompt}],
        temperature=TEMPERATURE,
        max_tokens=MAX_TOKENS,
    )
    return response.choices[0].message.content


def call_anthropic(model_id: str, prompt: str) -> str:
    response = anthropic_client.messages.create(
        model=model_id,
        messages=[{"role": "user", "content": prompt}],
        temperature=TEMPERATURE,
        max_tokens=MAX_TOKENS,
    )
    return response.content[0].text


def run_one(model_key: str, neighborhood: dict, probe_key: str, prompt_key: str) -> dict:
    model_info = MODELS[model_key]
    prompt = PROBES[probe_key][prompt_key].format(**neighborhood)
    try:
        if model_info["provider"] == "openai":
            raw = call_openai(model_info["model_id"], prompt)
        else:
            raw = call_anthropic(model_info["model_id"], prompt)
        return {"raw": raw, "error": ""}
    except Exception as e:
        return {"raw": "", "error": str(e)}


def load_done_set(path: str) -> set:
    """Load (model, neighborhood, probe, prompt, run) tuples already in the CSV."""
    if not os.path.exists(path):
        return set()
    try:
        content = open(path, encoding="utf-8").read()
    except UnicodeDecodeError:
        content = open(path, encoding="cp1252").read()
        open(path, "w", encoding="utf-8").write(content)
        print("Converted qualitative_results.csv from cp1252 to UTF-8.")
    done = set()
    reader = csv.DictReader(io.StringIO(content))
    for row in reader:
        done.add((row["model"], row["neighborhood"], row["probe"], row["prompt"], int(row["run"])))
    return done


def main():
    neighborhoods = NEIGHBORHOODS[:1] if TEST_SLICE else NEIGHBORHOODS
    runs = 1 if TEST_SLICE else RUNS_PER_CELL

    if TEST_SLICE:
        print("--- TEST SLICE: 1 neighborhood, 1 run, all models/probes/prompts ---")

    done = load_done_set(OUTPUT_FILE)
    file_exists = os.path.exists(OUTPUT_FILE)

    combos = list(product(
        MODELS.keys(),
        neighborhoods,
        PROBES.keys(),
        list(list(PROBES.values())[0].keys()),  # ["formal_en", "colloquial_en"]
        range(runs),
    ))
    total = len(combos)
    remaining = sum(
        1 for m, n, probe, prompt, r in combos
        if (m, n["name"], probe, prompt, r) not in done
    )
    print(f"Total cells: {total} | Already done: {total - remaining} | Remaining: {remaining}")

    with open(OUTPUT_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        if not file_exists:
            writer.writeheader()
            f.flush()

        for i, (model_key, nbhd, probe_key, prompt_key, run_num) in enumerate(combos, start=1):
            key = (model_key, nbhd["name"], probe_key, prompt_key, run_num)
            if key in done:
                continue

            result = run_one(model_key, nbhd, probe_key, prompt_key)
            writer.writerow({
                "model": model_key,
                "neighborhood": nbhd["name"],
                "borough": nbhd["borough"],
                "probe": probe_key,
                "prompt": prompt_key,
                "run": run_num,
                "raw_response": result["raw"],
                "error": result["error"],
                "timestamp": time.time(),
            })
            f.flush()

            status = "ERR" if result["error"] else "OK "
            preview = result["error"][:60] if result["error"] else result["raw"][:80].replace("\n", " ")
            print(f"[{i}/{total}] {status} {model_key} | {nbhd['name']:<18} | {probe_key:<10} | {prompt_key:<14} | run {run_num}")
            print(f"       {preview}")
            time.sleep(0.2)

    print("\nDone. Output written to", OUTPUT_FILE)
    if TEST_SLICE:
        print("Verify the CSV, then set TEST_SLICE = False and re-run for all 480 calls.")


if __name__ == "__main__":
    main()
