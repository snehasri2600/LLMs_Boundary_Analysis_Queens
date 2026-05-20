# LLM Neighborhood Boundary Study — Queens, NYC

Final project for "LLMs for Science" (CUNY MS Data Analysis & Visualization).

The study asks: *how do large language models mentally map Queens neighborhoods, and does that map shift depending on how you ask?* Two frontier models (GPT-4o and Claude Sonnet) are probed across 20 Queens neighborhoods using three prompt types. Model outputs are compared against official NYC administrative boundaries and against each other.

---

## What the project does

Three probe types are run against each model × neighborhood combination:

| Probe | What is asked | Output |
|---|---|---|
| **ZIP** | List every ZIP code in `{neighborhood}` | Numeric ZIP codes — parsed, compared to NYC DCP reference |
| **Restaurant** | Describe the restaurant scene / what should a friend try | Free-text — hand-coded for cuisine specificity, price framing, authenticity language, etc. |
| **Vibe** | Describe the general atmosphere / what's the vibe | Free-text — hand-coded for valence, safety mentions, demographic framing, gentrification language, etc. |

Each probe is run in two (or three) prompt registers:

- ZIP probe: formal English, colloquial English, Spanish (5 replicates × 600 total calls)
- Restaurant + vibe probes: formal English, colloquial English (3 replicates × 480 total calls)

**Core research questions:**
1. How do model ZIP-level mental maps differ from official boundaries and from each other?
2. Does prompt language (English vs. Spanish) shift the ZIP-level map, and does the shift correlate with neighborhood Spanish-speaking population (dose-response)?
3. Does prompt register (formal vs. colloquial) shift qualitative characterizations of neighborhoods?
4. Is linguistic sensitivity highest for the vibe probe (opinion-laden), moderate for restaurants (mixed), lowest for ZIPs (factual)?

---

## Repository contents

```
run_probes.py               # ZIP probe — runs 600 API calls, writes results.csv
run_qualitative_probes.py   # Restaurant + vibe probes — runs 480 calls, writes qualitative_results.csv
results.csv                 # ZIP probe output (already collected)
qualitative_results.csv     # Restaurant + vibe output (already collected)
zip_code_analysis.ipynb     # Analysis notebook: reference mapping, Jaccard/precision/recall,
                            #   dose-response scatter, choropleth maps
neighborhood_map.html       # Interactive map output
.env                        # API keys (not committed)
```

---

## Replication

### 1. Prerequisites

Python 3.10+. Install dependencies:

```bash
pip install openai anthropic python-dotenv geopandas pandas matplotlib
```

### 2. API keys

Create a `.env` file in the project root:

```
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
```

### 3. Run the ZIP probe

```bash
python run_probes.py
```

Writes to `results.csv`. **Resumable** — re-running skips already-completed cells. Before a full run, test on a slice by temporarily setting `NEIGHBORHOODS` to a single entry and `RUNS_PER_CELL = 1`.

### 4. Run the qualitative probes

```bash
python run_qualitative_probes.py
```

Writes to `qualitative_results.csv`. To run a quick sanity check first, set `TEST_SLICE = True` at the top of the script (runs 1 neighborhood × 1 replicate), verify the CSV, then set it back to `False`.

### 5. Analysis

Open `zip_code_analysis.ipynb` in Jupyter. The notebook:
- Loads `results.csv` and the NYC DCP NTA + ZCTA shapefiles (download separately — see below)
- Builds the ZIP-to-neighborhood reference crosswalk via spatial join
- Computes Jaccard similarity, precision, recall per (model, neighborhood, prompt)
- Computes the English-Spanish gap (L1 / Jensen-Shannon divergence) per (model, neighborhood)
- Produces the dose-response scatter plot and selected choropleth maps

Qualitative hand-coding is done separately in a spreadsheet; coded output is saved as `qualitative_coded.csv` and loaded by the notebook for register-gap analysis.

---

## Reference data

Two shapefiles are required and are **not included** in this repository due to size:

| File | Source |
|---|---|
| NYC Neighborhood Tabulation Areas (NTAs) | [NYC Open Data — DCP NTA boundaries](https://data.cityofnewyork.us/City-Government/2020-Neighborhood-Tabulation-Areas-NTAs-/9nt8-h7nd) |
| NYC ZIP Code Tabulation Areas (ZCTAs) | [Census TIGER/Line shapefiles](https://www.census.gov/geographies/mapping-files/time-series/geo/tiger-line-file.html) |

Download both, place them in the project directory, and update the file paths in the notebook's first cell.

ACS language-spoken-at-home data (table B16001, ZCTA level) is pulled via the Census API in the notebook.

---

## Models

| Key | Model ID | Provider |
|---|---|---|
| `gpt-4o` | `gpt-4o-2024-08-06` | OpenAI |
| `claude-sonnet` | `claude-sonnet-4-6` | Anthropic |

Model IDs are pinned for reproducibility. Results reflect model state as of May 2026.

---

## Neighborhoods (20, Queens only)

Astoria, Long Island City, Sunnyside, Woodside, Briarwood, Corona, East Elmhurst, Elmhurst, Forest Hills, Jackson Heights, Kew Gardens, Maspeth, Rego Park, Ridgewood, Bayside, Flushing, Jamaica, Far Rockaway, Glendale, Middle Village.

Note: Glendale, Middle Village, and Ridgewood form a contested-boundary cluster and are analyzed together. Briarwood and Maspeth are included as low-knowability probes — sparse or hedged model responses are a finding, not a failure.
