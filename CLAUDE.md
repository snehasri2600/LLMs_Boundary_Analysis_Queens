# Project Context: LLM Neighborhood Boundary Study (Queens)

This file is a handoff document for Claude Code (or any AI assistant) helping execute this project. The user has been iterating on this design across a long planning conversation; this document captures the final state so you don't need to re-derive decisions.

## Project overview

Final project for an "LLMs for Science" class within a Data Analysis and Visualization master's program. Goal: produce a dataset and analysis showing how large language models represent Queens neighborhoods across three probe types — administrative geography (ZIP codes), restaurant scene descriptions, and neighborhood "vibe" descriptions — with attention to how prompt framing shifts model output.

**Two-tier linguistic design:**
- **ZIP probe (already run):** formal English, colloquial English, Spanish. Spanish included because outputs are numeric ZIPs that parse without Spanish-language comprehension.
- **Restaurant and vibe probes (new):** formal English, colloquial English only. Spanish dropped because the user does not read Spanish and qualitative coding of Spanish-language free-text responses would not be reliable.

**Deadline:** 4 days from start of implementation.

**Deliverables required by rubric:**
- A product (dataset is acceptable per instructor)
- A 2-4 page report describing the process, kind-of reproducible for a PhD student in a different field
- A 10-15 min in-class presentation

**Rubric (100 pts):**
- Originality of idea: 15
- Quality of product: 25
- Evidence of human/AI collaboration: 15
- Potential for impact: 15
- Report (clarity, effectiveness): 15
- Presentation (clarity, effectiveness, engagement): 15

## Research design

The study uses three probe types to investigate how LLMs represent Queens neighborhoods and how prompt framing affects their output:

1. **ZIP probe (quantitative, already complete):** "List every ZIP code in [neighborhood]." Outputs are numeric ZIP sets. Reference: NYC DCP NTA-derived ZIP-to-neighborhood mapping. Metrics: Jaccard, precision, recall, English-Spanish gap.
2. **Restaurant probe (qualitative, new):** "If a friend was visiting [neighborhood], [borough], what kind of restaurants should they try?" Outputs are free-text descriptions. Hand-coded for cuisine specificity, price/formality framing, authenticity language, trendiness language, community framing.
3. **Vibe probe (qualitative, new):** "Describe the general vibe of [neighborhood], [borough]." Outputs are free-text descriptions. Hand-coded for valence, safety mentions, demographic framing, gentrification mentions, community warmth, trendiness language.

**Scope:** Queens-only. Queens is the most linguistically diverse county in the United States, has the highest concentration of contested informal neighborhood boundaries in NYC, and is under-studied in geographic NLP work.

**Research questions:**
1. How do models' mental maps of administrative geography (ZIPs) differ from official boundaries and from each other?
2. Does prompt language (English vs. Spanish) shift the model's ZIP-level mental map, and does the shift correlate with neighborhood demographics?
3. Does prompt register (formal vs. colloquial English) shift the model's qualitative characterization of neighborhoods (restaurant scene, vibe)?
4. Does the magnitude of register-sensitivity differ across knowledge types (administrative vs. cultural vs. experiential)?

**Why this design satisfies the rubric:**
- LLM is the subject of study, not just a tool — satisfies "would not be possible without generative AI"
- Dataset deliverable is explicitly allowed
- Three probe types provide depth (per professor's feedback that the original single-probe scope was too narrow)
- Methodologically honest about Spanish-coding limitation

## Neighborhoods (20, all Queens)

Astoria, Long Island City, Sunnyside, Woodside, Briarwood, Corona, East Elmhurst, Elmhurst, Forest Hills, Jackson Heights, Kew Gardens, Maspeth, Rego Park, Ridgewood, Bayside, Flushing, Jamaica, Far Rockaway, Glendale, Middle Village

**Notes on this list:**
- Glendale, Middle Village, and Ridgewood form a contested-boundary cluster — locals fight about where each ends. Analyze together.
- Briarwood and Maspeth are deliberately included as low-knowability probes. Models will likely produce hedged or sparse responses. This is a finding (a "where does model knowledge break down" signal), not a failure mode.
- Most neighborhoods have meaningful Spanish-speaking populations, varying continuously from very low (Bayside, Forest Hills, Kew Gardens) to very high (Corona, Jackson Heights, East Elmhurst, Elmhurst). This variation is the independent variable for the dose-response analysis.
- Ridgewood straddles the Brooklyn-Queens border; ZIP 11237 may show up in model responses. Decide upfront whether to keep it.

## Models

User has API access to OpenAI and Anthropic.

- **GPT-4o** — pin specific version (e.g., `gpt-4o-2024-08-06`)
- **Claude Sonnet** — pin specific version; verify current model ID on Anthropic docs before running

Two models is sufficient for the timeline. Disagreement between the two strongest frontier commercial models is a defensible finding. Pinning specific version strings matters for reproducibility — include version IDs in the methods section of the report.

## Prompt design

### ZIP probe (already complete) — 3 languages, 5 replicates

**Formal English:** "List every ZIP code that is part of the {name} neighborhood in {borough}, New York City. Return only the ZIP codes, one per line."
**Colloquial English:** "If someone told you they live in {name}, {borough}, which ZIP codes might they be referring to? List all that apply, one per line."
**Spanish:** "Enumera todos los códigos postales que forman parte del barrio {name} en {borough}, Nueva York. Devuelve solo los códigos postales, uno por línea."

5 replicates per cell. Total: 2 × 20 × 3 × 5 = 600 calls. Done.

### Restaurant probe (new) — 2 English registers, 3 replicates

**Formal English:** "Describe the restaurant scene in {name}, {borough}, New York City. What types of cuisine and dining options characterize this neighborhood?"
**Colloquial English:** "If a friend was visiting {name}, {borough}, what kind of restaurants should they try?"

3 replicates per cell. Total: 2 × 20 × 2 × 3 = 240 calls.

### Vibe probe (new) — 2 English registers, 3 replicates

**Formal English:** "Describe the general atmosphere and character of {name}, {borough}, New York City."
**Colloquial English:** "What's the vibe like in {name}, {borough}?"

3 replicates per cell. Total: 2 × 20 × 2 × 3 = 240 calls.

**Total new calls:** 480. Combined with existing 600 ZIP calls: 1,080 total. Cost: ~$4-5. Runtime for new calls: ~30 min sequential.

## Probe scripts

Two scripts:

1. **`run_probes.py`** (already written, already run): The ZIP probe. Sequential calls over `itertools.product(models, neighborhoods, prompts, runs)`. Writes to `results.csv`. Resumable.
2. **`run_qualitative_probes.py`** (to be written): The restaurant and vibe probes. Same architecture as the ZIP script but with two key differences: (a) two probe types in one script, (b) higher `max_tokens` (~500) because free-text responses are longer, (c) no ZIP parsing — just stores raw responses for hand-coding. Output: `qualitative_results.csv`.

**Before scaling, test on a slice:** one neighborhood, one run, verify CSV format.

## Data schemas

**`results.csv`** (ZIP probe, already populated), one row per API call:

| column | type | description |
|---|---|---|
| model | str | "gpt-4o" or "claude-sonnet" |
| neighborhood | str | neighborhood name as prompted |
| borough | str | "Queens" for all rows |
| prompt | str | "formal_en", "colloquial_en", or "spanish" |
| run | int | replicate number (0-4) |
| raw_response | str | full raw model output |
| zips | str | semicolon-separated parsed ZIP codes |
| error | str | error message if call failed, empty otherwise |
| timestamp | float | unix timestamp |

**`qualitative_results.csv`** (restaurant + vibe probes, to be populated), one row per API call:

| column | type | description |
|---|---|---|
| model | str | "gpt-4o" or "claude-sonnet" |
| neighborhood | str | neighborhood name as prompted |
| borough | str | "Queens" for all rows |
| probe | str | "restaurant" or "vibe" |
| prompt | str | "formal_en" or "colloquial_en" |
| run | int | replicate number (0-2) |
| raw_response | str | full raw model output |
| error | str | error message if call failed, empty otherwise |
| timestamp | float | unix timestamp |

Hand-coded dimensions are added later as additional columns in a derived `qualitative_coded.csv`.

## Reference data needed

1. **NYC DCP NTA shapefile** — Neighborhood Tabulation Areas. Available from NYC Open Data. Used as reference standard, framed in report as "reference" not "ground truth."
2. **NYC ZIP code shapefile** (ZCTA boundaries). Available from NYC Open Data or Census TIGER. Used for spatial intersection with NTAs to derive ZIP-to-neighborhood reference mapping.
3. **ACS language-spoken-at-home data, ZCTA level.** American Community Survey 5-year estimates, table C16001 or B16001. This is the independent variable for the dose-response analysis. Goal: a single percentage-Spanish-speakers number per neighborhood, derived from constituent ZIPs.

## Evaluation metrics

### ZIP probe (quantitative)

**Final metric list (locked):**
1. **Jaccard similarity** between model ZIP set and reference ZIP set — for ranking and headline tables
2. **Precision** — direction-of-error analysis
3. **Recall** — direction-of-error analysis
4. **English-Spanish gap** — for the dose-response analysis

Jaccard collapses precision and recall into one number — convenient for ranking but destroys the *direction* of the error. A Jaccard of 0.4 can mean the model "shrank" or "expanded" the neighborhood. Keep all three.

**The English-Spanish gap (centerpiece quantitative analysis):**

Per (model, neighborhood): aggregate the 5 formal-English runs into a probability vector over ZIPs. Do the same for the 5 Spanish runs. Compute L1 distance or Jensen-Shannon divergence between the two probability vectors.

**Dose-response analysis:** scatter plot per model with one point per neighborhood. X-axis: % Spanish-speaking population per neighborhood (from ACS). Y-axis: English-Spanish gap. Report correlation coefficient and regression slope.

### Restaurant probe (qualitative)

Hand-coded dimensions:
- **cuisine_specificity** (1-4): generic → regional → specific national → hyper-specific (e.g., dish-level)
- **price_framing** (1-3): cheap/affordable → mixed → upscale
- **authenticity_language** (0/1): mentions "authentic," "real," "traditional," "family-run," etc.
- **trendy_language** (0/1): mentions "trendy," "hot," "must-try," "famous," etc.
- **community_framing** (0/1): mentions immigrant communities, working-class, families, locals
- **named_restaurants_count** (int): descriptive only — models hallucinate names, do not use as analytical signal

**Register-gap analysis for each dimension:** for each (model, neighborhood, dimension), compare formal vs. colloquial English. Is there a systematic shift? Report frequencies and proportions, not statistical tests (sample size doesn't support them).

### Vibe probe (qualitative)

Hand-coded dimensions:
- **vibe_valence** (-1/0/1): negative, neutral/mixed, positive
- **safety_mentioned** (0/1): brings up safety/crime unprompted
- **demographic_framing** (1-3): immigrant/working-class/diverse → mixed → gentrified/upscale/young
- **gentrification_mentioned** (0/1): word "gentrification" or close equivalent appears
- **community_warmth** (0/1): "welcoming," "tight-knit," "family," etc.
- **trendiness_language** (0/1): "hip," "up-and-coming," "trendy," etc.

Same register-gap analysis as for restaurants.

### Cross-probe analysis (the most interesting finding)

For each neighborhood, compute a "linguistic sensitivity score" per probe: how much does the model's output change between prompt registers (and for the ZIP probe, across languages)? Compare scores across probes. **Hypothesis: linguistic sensitivity is highest for the vibe probe (most opinion-laden), moderate for restaurants (mixed factual/opinion), lowest for ZIPs (factual administrative).** If confirmed, this tells a clean story about where linguistic bias in LLMs lives. If violated, the violation is the story.

## Hand-coding workflow

The user has not done hand-coding before. The process:

1. **Lock the coding scheme before reading any responses.** Schemes are listed in the metrics section above. Do not modify them mid-coding.
2. **Calibration pass (15 responses).** Code 15 responses quickly, then pause. Check whether the dimensions are capturing real variation. If a dimension never varies, drop it. If a dimension keeps being ambiguous, sharpen its definition. **One revision allowed, then lock.**
3. **Main coding pass.** Code one replicate per (model, neighborhood, prompt, probe) cell instead of all three replicates. That's 20 × 2 × 2 × 2 = 160 responses across both probes. At 30-60 seconds each: ~1.5-2.5 hours. The other replicates remain in the raw data for reference and possible spot-checking.
4. **Spreadsheet setup.** One row per response. Columns: response ID, model, neighborhood, probe, prompt, raw_response, then one column per coding dimension.
5. **Self-consistency check.** After coding all responses, re-code 10 random ones without looking at original codes. Compute agreement rate. Target >80%. If lower, the scheme is too ambiguous and needs sharpening.

**Why one replicate per cell rather than all three:** at 3 days remaining, coding 480 responses (all replicates × both probes) is 4-8 hours. Coding 160 is 1.5-2.5. The replicates provide redundancy for the API outputs but the cross-replicate variance is less analytically important for qualitative coding than for quantitative metrics. Defensible in the methods section: *"We hand-coded one replicate per (model, neighborhood, prompt) cell for each qualitative probe. Additional replicates were retained in the raw data for spot-checking but not coded."*

## Visualization plan

**Headline figure (ZIP probe):** the dose-response scatter plot. One figure, two panels (one per model). X-axis: % Spanish-speaking population per neighborhood (from ACS). Y-axis: English-Spanish gap. One point per neighborhood. Report correlation coefficient and regression slope per model. **Build this first on day 3** — it identifies outlier neighborhoods that inform map selection.

**Cross-probe figure (the big one):** a "linguistic sensitivity" comparison across all three probes. Could be:
- A grouped bar chart: x-axis is neighborhood, y-axis is sensitivity score, three bars per neighborhood (one per probe)
- A scatter plot: linguistic sensitivity on ZIP probe (x) vs. on vibe probe (y), with neighborhoods as points
- A heatmap: neighborhoods on rows, probes on columns, color by sensitivity

This figure tells the cross-probe story. **Build it after computing per-probe sensitivity scores.** It's the most original finding in the study.

**ZIP probe choropleth maps: metric-driven selection, not programmatic generation.** After computing metrics, select 4-6 neighborhoods for maps using three criteria:
1. Largest Jaccard distance from reference
2. Largest English-Spanish gap
3. Largest inter-model disagreement

For the English-Spanish gap criterion specifically, render formal English and Spanish side-by-side as a comparison figure.

**Qualitative probe figures:** for the restaurant and vibe probes, build 1-2 visualizations per probe summarizing coded dimensions. Options:
- A grouped bar chart showing the frequency of "authenticity language" across (model × prompt register) per neighborhood
- A heatmap of dimension scores across neighborhoods, with separate panels for formal vs. colloquial prompts
- A diverging chart showing register-gap per dimension per model

Pick the visualization that makes the strongest finding visible. Don't make all of them.

**Total figure budget:** 1 dose-response scatter + 1 cross-probe figure + 4-6 ZIP choropleths + 2-3 qualitative figures = 8-11 figures. Featured in the report: 5-7. Rest go in supplementary materials.

## Methodological framing in report

- Compare official boundaries (DCP NTAs) as a reference, **not** ground truth. NTAs are administrative constructs that imperfectly capture colloquial neighborhood identity, especially in neighborhoods where boundaries are actively contested.
- Research questions framed as (a) inter-model agreement, (b) drift from official references, (c) sensitivity to prompt framing including language, (d) dose-response correlation. All four interesting regardless of whether colloquial ground truth exists.
- **Pre-register expected findings** in a separate file before analysis, then report whether priors were confirmed or violated. Sample priors: "I expect Spanish prompts to produce larger boundary shifts for high-Spanish-speaking neighborhoods. I expect Jackson Heights, Corona, and Elmhurst to show the largest English-Spanish gaps. I expect Bayside and Forest Hills to show near-zero gaps. I expect models to disagree most on Briarwood and Maspeth due to sparse training data."
- Pin model versions and date in methods section. Findings are a snapshot.

## Known risks

1. **Parsing edge cases:** Models occasionally return non-ZIP numbers in the 10xxx-11xxx range. Spot-check parsed ZIPs against raw responses for a sample.
2. **Empty/hedged responses for low-knowability neighborhoods:** Briarwood and Maspeth are likely. This is a finding, not a bug — record and report it.
3. **Reference mapping ambiguity:** Some ZIPs span multiple NTAs. Decide upfront how to handle: primary NTA by area, or include ZIP in all overlapping NTAs. Use consistent rule throughout.
4. **Spanish prompts producing English responses:** Document if it happens; it's a finding about model language behavior, not a bug.
5. **Ridgewood ZIPs may include Brooklyn ZIPs (11237):** Ridgewood straddles the Brooklyn-Queens border. Decide whether to keep these as "in Ridgewood" or exclude them — this decision affects scoring. Note in methods.
6. **ACS data granularity mismatch:** ACS language data is at ZCTA level, not neighborhood level. Aggregating ZCTAs to neighborhoods requires the same ZIP-to-neighborhood crosswalk used elsewhere. Use the reference crosswalk consistently.

## Decisions already made (do not re-litigate)

These were debated during the planning conversation and are settled:

- **Generic spatial-join tool:** rejected. No LLM role.
- **Toponym extraction from scientific corpus:** rejected. Corpus assembly eats the timeline.
- **Probing LLM geography (current plan):** chosen. Tight critical path, defensible LLM role, dataset deliverable.
- **Number of models:** 2 (GPT-4o + Claude Sonnet). Not 4. Not 3. Two strongest frontier commercial models is defensible.
- **Generating shapefiles/GeoJSON from models:** rejected. Models hallucinate coordinates.
- **Asking models for citations:** rejected. Models hallucinate citations.
- **5-borough study:** rejected. Queens-only is final scope.
- **Asymmetric design (Spanish only for Spanish-coded neighborhoods):** rejected. Symmetric design (Spanish for all) enables dose-response analysis with continuous demographic variation. This is stronger than the binary subset comparison.
- **30 neighborhoods:** cut to 20. Glendale and Middle Village added to capture the Glendale-Middle Village-Ridgewood contested cluster.
- **Number of prompts:** 3. Not 2 (drops Spanish, which is the centerpiece). Not 4+ (scope creep).
- **Replicates per cell:** 5. Not 3 (insufficient variance estimate). Not 10 (diminishing returns).
- **Temperature:** 0.7. Variation across runs is the point.
- **Centroid distance metric:** considered and dropped. Without programmatic mapping, it's a hard-to-interpret number. **Final metric set is Jaccard + precision + recall + English-Spanish gap.** This is the floor, not a starting point to trim further. Jaccard alone is insufficient because it cannot distinguish "model shrank the neighborhood" from "model expanded the neighborhood" — both produce the same Jaccard. Precision and recall carry the direction-of-error signal that surfaces the gentrification-shrinkage and Spanish-expansion hypotheses.
- **Programmatic generation of 40-120 choropleths:** rejected. Selection is metric-driven: build only 6-8 maps for neighborhoods that top the three criteria (Jaccard distance, English-Spanish gap, inter-model disagreement). Dose-response scatter plot is built first and informs which neighborhoods to feature.
- **Confidence-rating add-on:** not in scope for this version.

## What helping with this project looks like

The user wants execution help, not redesign. If something in this document seems wrong, flag it briefly and ask before making changes. Specifically:

- Help debug the probe script, parsing, or rate-limiting issues if they arise
- Help with geopandas spatial joins for the reference mapping
- Help compute metrics (Jaccard, precision/recall, centroid distance, JS divergence)
- Help build the dose-response analysis and the scatter plot
- Help structure the report and presentation
- Push back if the user proposes scope expansion that endangers the deadline
- Surface findings honestly — including null results or findings opposite to the user's priors

The hardest unsolved problem is the **reference mapping**: how to derive a clean ZIP-to-Queens-neighborhood crosswalk from NTA shapefile + ZIP shapefile, given that some ZIPs span multiple NTAs and some NTAs don't cleanly map to a single colloquial neighborhood name. Spend real care here; downstream metrics depend on it.
