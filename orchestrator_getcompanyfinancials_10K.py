import json
import requests

# ---------------- CONFIG ----------------
TICKERS_JSON = r"app\tickers_of_interest.json"
YEARS = [2025]
OUTPUT_DIR = "./secedgar_output"
FASTAPI_ENDPOINT = "http://127.0.0.1:8000/get_10k_financials"

# ---------------- LOAD TICKERS ----------------
with open(TICKERS_JSON, "r", encoding="utf-8") as f:
    tickers_map = json.load(f)

tickers = list(tickers_map.keys())

# ---------------- RUN REQUESTS ----------------
for ticker in tickers:
    for year in YEARS:
        print(f"🔄 {ticker} | {year} 10-K")
        params = {
            "ticker": ticker,
            "year": year,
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
            print(f"❌ Failed for {ticker} {year}: {e}")
