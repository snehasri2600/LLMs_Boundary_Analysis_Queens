# Implementation Trace
**Date:** 5/18/26, 1:17am

---

## Files created

### `.env`
Stores `OPENAI_API_KEY` and `ANTHROPIC_API_KEY`. Not committed (listed in `.gitignore`).

### `.gitignore`
Excludes: `.env` (API keys), `results.csv` (regenerable output), `data/` and shapefile extensions (Day 2 downloads), Python cache, Jupyter checkpoints, OS files.

---

## Changes to `run_probes.py`

### 1. File renamed
`probes.py` → `run_probes.py` for consistency with CLAUDE.md, which already referred to it as `run_probes.py`.

### 2. Added `python-dotenv` to load `.env`
**Problem:** `run_probes.py` reads API keys via `os.environ[...]` directly. On Windows, `.env` is not auto-loaded into the environment by the shell.
**Fix:** Added `from dotenv import load_dotenv` and `load_dotenv()` before client initialization.
**Requires:** `pip install python-dotenv`

### 3. Fixed `→` Unicode character in print statement
**Problem:** `UnicodeEncodeError: 'charmap' codec can't encode character '→'` — Windows console defaults to `cp1252`, which has no arrow character.
**Fix:** Replaced `→` with `->` in the progress print line.

### 4. Added `encoding="utf-8"` to CSV file opens
**Problem:** After the arrow fix, a Spanish-prompt response at row ~370 contained non-ASCII characters (accented letters) that `cp1252` couldn't encode, crashing the CSV writer mid-run.
**Fix:** Added `encoding="utf-8"` to both `open()` calls — in `load_done_set` and in `main`.

### 5. Auto-conversion of existing cp1252 CSV on resume
**Problem:** The 370 rows already written before the encoding fix were in `cp1252`. After switching to `encoding="utf-8"` for reading, `load_done_set` raised `UnicodeDecodeError` on the existing file.
**Fix:** `load_done_set` now tries UTF-8 first; on failure it reads as `cp1252`, rewrites the file as UTF-8, and logs a one-time message. All subsequent reads and writes are UTF-8. The 370 existing rows are ASCII-safe, so the re-encoding is lossless.
