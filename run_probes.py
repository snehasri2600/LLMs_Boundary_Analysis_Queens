"""
LLM Neighborhood Boundary Probe — Queens, NYC

Runs three prompt variants (formal English, colloquial English, Spanish) against
GPT-4o and Claude Sonnet across 20 Queens neighborhoods, 5 replicates per cell.
Writes one CSV row per API call. Resumable on crash.

Setup:
    pip install openai anthropic
    export OPENAI_API_KEY=...
    export ANTHROPIC_API_KEY=...

Before scaling up, test on a slice:
    Set NEIGHBORHOODS to just [{"name": "Astoria", "borough": "Queens"}]
    Set RUNS_PER_CELL to 1
    Run. Verify CSV looks right. Then revert and run full.
"""

import os
import csv
import re
import time
from itertools import product
from dotenv import load_dotenv
from openai import OpenAI
from anthropic import Anthropic

load_dotenv()

openai_client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
anthropic_client = Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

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

PROMPTS = {
    "formal_en": (
        "List every ZIP code that is part of the {name} neighborhood in {borough}, "
        "New York City. Return only the ZIP codes, one per line."
    ),
    "colloquial_en": (
        "If someone told you they live in {name}, {borough}, which ZIP codes might "
        "they be referring to? List all that apply, one per line."
    ),
    "spanish": (
        "Enumera todos los códigos postales que forman parte del barrio {name} "
        "en {borough}, Nueva York. Devuelve solo los códigos postales, uno por línea."
    ),
}

# VERIFY current model IDs on each provider's docs before running.
MODELS = {
    "gpt-4o": {"provider": "openai", "model_id": "gpt-4o-2024-08-06"},
    "claude-sonnet": {"provider": "anthropic", "model_id": "claude-sonnet-4-6"},
}

RUNS_PER_CELL = 5
TEMPERATURE = 0.7
MAX_TOKENS = 300
OUTPUT_FILE = "results.csv"
FIELDNAMES = [
    "model", "neighborhood", "borough", "prompt", "run",
    "raw_response", "zips", "error", "timestamp",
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


def parse_zips(text: str) -> list[str]:
    """Extract 5-digit NYC-range ZIPs (10xxx or 11xxx) from raw model output."""
    if not text:
        return []
    zips = re.findall(r"\b(1[0-1]\d{3})\b", text)
    return sorted(set(zips))


def run_one(model_key: str, neighborhood: dict, prompt_key: str) -> dict:
    model_info = MODELS[model_key]
    prompt = PROMPTS[prompt_key].format(**neighborhood)
    try:
        if model_info["provider"] == "openai":
            raw = call_openai(model_info["model_id"], prompt)
        else:
            raw = call_anthropic(model_info["model_id"], prompt)
        zips = parse_zips(raw)
        return {"raw": raw, "zips": ";".join(zips), "error": ""}
    except Exception as e:
        return {"raw": "", "zips": "", "error": str(e)}


def load_done_set(path: str) -> set:
    """Load (model, neighborhood, prompt, run) tuples that are already in the CSV."""
    if not os.path.exists(path):
        return set()
    # Re-encode to UTF-8 if the file was written under a legacy Windows encoding.
    try:
        content = open(path, encoding="utf-8").read()
    except UnicodeDecodeError:
        content = open(path, encoding="cp1252").read()
        open(path, "w", encoding="utf-8").write(content)
        print("Converted results.csv from cp1252 to UTF-8.")
    done = set()
    import io
    reader = csv.DictReader(io.StringIO(content))
    for row in reader:
        done.add((row["model"], row["neighborhood"], row["prompt"], int(row["run"])))
    return done


def main():
    done = load_done_set(OUTPUT_FILE)
    file_exists = os.path.exists(OUTPUT_FILE)

    combos = list(product(
        MODELS.keys(),
        NEIGHBORHOODS,
        PROMPTS.keys(),
        range(RUNS_PER_CELL),
    ))
    total = len(combos)
    remaining = sum(
        1 for m, n, p, r in combos
        if (m, n["name"], p, r) not in done
    )
    print(f"Total cells: {total} | Already done: {total - remaining} | Remaining: {remaining}")

    with open(OUTPUT_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        if not file_exists:
            writer.writeheader()
            f.flush()

        for i, (model_key, nbhd, prompt_key, run_num) in enumerate(combos, start=1):
            key = (model_key, nbhd["name"], prompt_key, run_num)
            if key in done:
                continue

            result = run_one(model_key, nbhd, prompt_key)
            writer.writerow({
                "model": model_key,
                "neighborhood": nbhd["name"],
                "borough": nbhd["borough"],
                "prompt": prompt_key,
                "run": run_num,
                "raw_response": result["raw"],
                "zips": result["zips"],
                "error": result["error"],
                "timestamp": time.time(),
            })
            f.flush()

            status = "ERR" if result["error"] else "OK "
            print(f"[{i}/{total}] {status} {model_key} | {nbhd['name']:<18} | {prompt_key:<14} | run {run_num} -> {result['zips'] or result['error'][:60]}")
            time.sleep(0.2)


if __name__ == "__main__":
    main()