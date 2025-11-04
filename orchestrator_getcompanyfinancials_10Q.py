import json
import requests
from pathlib import Path

# ---------------- CONFIG ----------------
TICKERS_JSON = r"tickers_of_interest.json"
YEARS = [2025]
QUARTERS = [3]
OUTPUT_DIR = "./secedgar_output"
FASTAPI_ENDPOINT = "http://127.0.0.1:8000/get_10q_financials"

# ---------------- LOAD TICKERS ----------------
with open(TICKERS_JSON, "r", encoding="utf-8") as f:
    tickers_map = json.load(f)

tickers = list(tickers_map.keys())

# ---------------- RUN REQUESTS ----------------
for ticker in tickers:
    for year in YEARS:
        for quarter in QUARTERS:
            print(f"🔄 {ticker} | {year} Q{quarter}")
            params = {
                "ticker": ticker,
                "year": year,
                "quarter": quarter,
                "output": "file",
                "output_dir": OUTPUT_DIR
            }
            try:
                response = requests.get(FASTAPI_ENDPOINT, params=params)
                response.raise_for_status()
                data = response.json()
                if "files" in data:
                    for f in data["files"]:
                        print(f"✅ Saved: {f}")
                else:
                    print(f"⚠️ No files returned: {data}")
            except Exception as e:
                print(f"❌ Failed: {e}")
