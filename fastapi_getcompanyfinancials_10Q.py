from fastapi import FastAPI, Query
from edgar import Company, set_identity
from edgar.xbrl import XBRLS
from typing import Optional
import json
from pathlib import Path

app = FastAPI()
set_identity("jkmanukonda@gmail.com")

@app.get("/get_10q_financials")
def get_10q_financials(
    ticker: str = Query(...),
    year: int = Query(...),
    quarter: int = Query(...),
    output: str = Query("file", enum=["file", "response"]),
    output_dir: Optional[str] = Query("./secedgar_output")
):
    output_files = []
    try:
        company = Company(ticker.upper())
        filings = company.get_filings(form="10-Q")
        filings = [
            f for f in filings
            if f.filing_date.year == year and ((f.filing_date.month - 1) // 3 + 1) == quarter
        ]

        for filing in filings:
            try:
                xbrl = XBRLS.from_filings([filing])
                names = [
                    "IncomeStatement", "BalanceSheet", "CashFlowStatement",
                    "StatementOfEquity", "ComprehensiveIncome"
                ]
                statements = {}
                for name in names:
                    try:
                        stmt = xbrl.get_statement(name)
                        if stmt and stmt.get("periods"):
                            statements[name] = stmt
                    except Exception:
                        continue

                duration_keys = {
                    key
                    for stmt in statements.values()
                    if stmt and stmt.get("periods")
                    for key, _ in stmt["periods"]
                    if key.startswith("duration_")
                }

                if len(duration_keys) != 1:
                    raise RuntimeError(f"❌ Unexpected duration periods: {duration_keys}")

                duration = duration_keys.pop()
                _, start_date, end_date = duration.split("_")

                sections = {}
                for name, stmt in statements.items():
                    if not stmt or not stmt.get("periods"):
                        continue
                    stmt_period = stmt["periods"][0][0]
                    sections[name] = {
                        row["label"]: row["values"].get(stmt_period)
                        for row in stmt["statement_data"]
                        if stmt_period in row["values"]
                    }

                obj = {
                    "CompanyName":     filing.company,
                    "TickerSymbol":    ticker.upper(),
                    "FilingDate":      str(filing.filing_date),
                    "SourceURL":       filing.url,
                    "AccessionNumber": filing.accession_number,
                    "Form":            filing.form,
                    "PeriodFrom":      start_date,
                    "PeriodTo":        end_date,
                    "Sections":        sections
                }

                if filing.form.replace("-", "").upper() == "10Q":
                    obj["Year"] = int(end_date.split("-")[0])

                json_text = json.dumps(obj, indent=2)

                filing_date  = filing.filing_date.strftime("%Y-%m-%d")
                form_clean   = filing.form.replace(" ", "")
                accn_clean   = filing.accession_number.replace("-", "")
                filename = f"{ticker.upper()}_{year}_Q{quarter}_{filing_date}_{accn_clean}_{start_date}_{end_date}_10Q.json"

                if output == "file":
                    target_dir = Path(output_dir) / ticker.upper() / str(year) / form_clean
                    target_dir.mkdir(parents=True, exist_ok=True)
                    full_path = target_dir / filename
                    with open(full_path, "w", encoding="utf-8") as f:
                        f.write(json_text)
                    output_files.append(str(full_path))
                else:
                    output_files.append(obj)

            except Exception as e:
                return {"error": f"❌ Failed to process filing: {e}"}

        return {"status": "success", "files": output_files}

    except Exception as e:
        return {"error": f"❌ Unable to retrieve filings: {e}"}
