import os
import json
import requests
from pathlib import Path

# ---------------- CONFIG ----------------
TICKERS_JSON = r"tickers_of_interest.json"
OUTPUT_DIR = Path("./secedgar_output")
FASTAPI_URL = "http://127.0.0.1:8000/generate_multi_filings"

# ---------------- INPUTS ----------------
YEARS = [2025]
QUARTERS = [3]  # for 10-Q only

# ---------------- SETUP ----------------
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
with open(TICKERS_JSON, "r", encoding="utf-8") as f:
    tickers_map = json.load(f)

all_tickers = list(tickers_map.keys())

# ---------------- HELPERS ----------------
def invoke_fastapi(tickers, years, quarters, forms):
    params = {
        "tickers": tickers,
        "years": years,
        "forms": forms,
        "output": "file"
    }
    if quarters:
        params["quarters"] = quarters
    response = requests.get(FASTAPI_URL, params=params)
    return response.json()

def move_files_to_structure(filing_list):
    for file_path in filing_list:
        file = os.path.basename(file_path)
        parts = file.split("_")
        ticker = parts[0]
        year = parts[1]
        #form = "10-K" if "10-K.md" in file else "10-Q" if "10-Q.md" in file else None
        form = "10-K" if "10K.md" in file else "10-Q" if "10Q.md" in file else None

        if not form:
            print(f"⚠️ Unknown form in filename: {file}")
            continue

        target_dir = OUTPUT_DIR / ticker / year / form
        target_dir.mkdir(parents=True, exist_ok=True)

        source_path = Path(file_path) if Path(file_path).is_absolute() else Path.cwd() / file
        destination_path = target_dir / file

        try:
            if source_path.exists():
                os.replace(source_path, destination_path)
            else:
                print(f"⚠️ File not found: {source_path}")
        except Exception as e:
            print(f"❌ Failed to move {file} — {e}")

# ---------------- ORCHESTRATION ----------------
for ticker in all_tickers:
    print(f"\n🔄 Processing {ticker}...")

    # 10-K (no quarters)
    resp_10k = invoke_fastapi([ticker], YEARS, None, ["10-K"])
    files_10k = resp_10k.get("files", [])
    move_files_to_structure(files_10k)

    # 10-Q (with quarters)
    for yr in YEARS:
        for qtr in QUARTERS:
            print(f"   → {ticker} {yr} Q{qtr} 10-Q")
            resp_10q = invoke_fastapi([ticker], [yr], [qtr], ["10-Q"])
            files_10q = resp_10q.get("files", [])
            move_files_to_structure(files_10q)

print("\n✅ Orchestration complete. Files organized by ticker/year/form.")
