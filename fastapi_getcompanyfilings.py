import json
import pandas as pd
from fastapi import FastAPI, Query
from typing import List, Optional
from edgar import Company, set_identity
from edgar.entity.facts import NoCompanyFactsFound
from datetime import datetime

app = FastAPI()
set_identity("jkmanukonda@gmail.com")

pd.set_option("display.float_format", lambda x: f"{x:.2f}")
pd.set_option("display.max_colwidth", None)

FINANCIAL_KEYS = {
    "Balance Sheet": "get_balance_sheet",
    "Income Statement": "get_income_statement",
    "Cash Flow Statement": "get_cash_flow_statement",
    "Statement of Changes in Equity": "get_statement_of_changes_in_equity",
    "Comprehensive Income Statement": "get_statement_of_comprehensive_income"
}

ITEM_KEYS_10K = [
    "Item 1", "Item 1A", "Item 1B", "Item 1C", "Item 2", "Item 3", "Item 4",
    "Item 5", "Item 6", "Item 7", "Item 7A", "Item 8", "Item 9", "Item 9A",
    "Item 9B", "Item 10", "Item 11", "Item 12", "Item 13", "Item 14", "Item 15"
]

ITEM_KEYS_10Q = [
    "Item 1", "Item 2", "Item 3", "Item 4", "Item 5", "Item 6"
]

def extract_financials(financials, include_only: Optional[List[str]] = None):
    output = {}
    for label, method in FINANCIAL_KEYS.items():
        if include_only and label.lower() not in [s.lower() for s in include_only]:
            continue
        try:
            df = getattr(financials, method)().get_dataframe()
            output[label] = df.to_markdown(index=False, floatfmt=".2f")
        except Exception:
            output[label] = "Data not available"
    return output

def get_period_dates_from_xbrl(xbrl_facts_df):
    try:
        df = xbrl_facts_df.dropna(subset=["period_key"])
        period_keys = df["period_key"].value_counts()
        for key in period_keys.index:
            if key.startswith("duration_") and "_to_" not in key:
                parts = key.replace("duration_", "").split("_")
                if len(parts) == 2:
                    return parts[0], parts[1]
        return "NA", "NA"
    except Exception:
        return "NA", "NA"

@app.get("/generate_multi_filings")
def generate_multi_filings(
    tickers: List[str] = Query(...),
    years: List[int] = Query(...),
    quarters: Optional[List[int]] = Query(None),
    forms: List[str] = Query(["10-K", "10-Q"]),
    sections: Optional[List[str]] = Query(None),
    output: Optional[str] = Query("response", enum=["response", "file"]),
    max_filings_per_form: Optional[int] = Query(50)
):
    output_files = []

    for ticker in tickers:
        try:
            company = Company(ticker.upper())
        except Exception:
            continue

        for form in forms:
            all_filings = company.get_filings(form=form)
            filtered = [
                f for f in all_filings
                if f.filing_date.year in years and (not quarters or (f.filing_date.month - 1) // 3 + 1 in quarters)
            ][:max_filings_per_form]

            for filing in filtered:
                try:
                    obj = filing.obj()
                    md = f"## {ticker.upper()} - {form} - {filing.filing_date}\n\n"
                    md += f"**Form**: {form}  |  **Date**: {filing.filing_date}  |  **URL**: {filing.url}\n\n"

                    if form == "10-K":
                        keys = [s for s in sections if s in ITEM_KEYS_10K] if sections else ITEM_KEYS_10K
                    else:
                        keys = [s for s in sections if s in ITEM_KEYS_10Q] if sections else ITEM_KEYS_10Q

                    for key in keys:
                        try:
                            section = obj[key]
                        except KeyError:
                            section = "Not Available"
                        md += f"\n### {key}\n"
                        md += "```json\n" + (json.dumps(section, indent=2) if isinstance(section, (dict, list)) else str(section)) + "\n```\n"

                    if not sections or not any(s.startswith("Item") for s in sections):
                        financials = extract_financials(obj.financials, sections)
                        for label, content in financials.items():
                            if content != "Data not available":
                                md += f"### {label}\n{content}\n\n"

                    accession = filing.accession_number
                    xbrl_facts_df = filing.xbrl().facts.to_dataframe()
                    period_from, period_to = get_period_dates_from_xbrl(xbrl_facts_df)

                    year = filing.filing_date.year
                    quarter = (filing.filing_date.month - 1) // 3 + 1
                    qtr_suffix = f"_Q{quarter}" if form == "10-Q" else ""
                    accession_clean = accession.replace('-', '')
                    form_clean = form.replace("-", "")  # Convert 10-K -> 10K, 10-Q -> 10Q

                    filing_date_str = filing.filing_date.strftime('%Y-%m-%d')
                    filename = f"{ticker.upper()}_{year}{qtr_suffix}_{filing_date_str}_{accession_clean}_{period_from}_{period_to}_{form_clean}.md"

                    with open(filename, "w", encoding="utf-8") as f:
                        f.write(md)
                    output_files.append(filename)

                except Exception:
                    continue

    return {"status": "success", "files": output_files} if output == "file" else {"markdown_files": output_files}
