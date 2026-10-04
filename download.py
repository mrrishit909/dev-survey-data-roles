"""Step 1: the Stack Overflow Annual Developer Survey, 2025 and 2024 editions (public response files).

    ./venv/bin/python download.py   -> data/so2025.csv  data/so2024.csv, results/pull.json

Source: Stack Overflow, Annual Developer Survey, https://survey.stackoverflow.co/ . The survey site's own machine-readable catalogue (JSON-LD on the home page) points to
the CSVs in the public repository https://github.com/StackExchange/Survey (packages/archive/<year>/results.csv); no login is needed. Licence: Open Database Licence
(ODbL) 1.0, https://opendatacommons.org/licenses/odbl/1-0/ (stated by the survey site). Cite: Stack Overflow, "Stack Overflow Annual Developer Survey 2025" and "... 2024".
The files hold one row per respondent and are fetched, never committed; this repo publishes only aggregate tables (cells under 30 respondents are suppressed) and results/pull.json
with the checksums. robots.txt of survey.stackoverflow.co allows all agents.
"""
import hashlib
import json
import ssl
import time
import urllib.request
from datetime import date
from pathlib import Path

import certifi

HERE = Path(__file__).parent
BASE = "https://github.com/StackExchange/Survey/raw/refs/heads/main/packages/archive/{y}/results.csv"
FILES = {f"so{y}.csv": BASE.format(y=y) for y in (2025, 2024)}
CTX = ssl.create_default_context(cafile=certifi.where())


def main():
    (HERE / "data").mkdir(exist_ok=True)
    (HERE / "results").mkdir(exist_ok=True)
    info = {"pulled": date.today().isoformat(), "files": {}}
    for name, url in FILES.items():
        for attempt in range(4):
            try:
                raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-portfolio (Rishit Raj Mathur)"}), context=CTX, timeout=300).read(); break
            except OSError:
                if attempt == 3: raise
                time.sleep(5)
        (HERE / "data" / name).write_bytes(raw)
        info["files"][name] = {"url": url, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
    (HERE / "results" / "pull.json").write_text(json.dumps(info, indent=2) + "\n")
    print(json.dumps({k: v["bytes"] for k, v in info["files"].items()}))


if __name__ == "__main__":
    main()
