import os
import subprocess
import time
import pandas as pd
import gspread
from datetime import datetime
from urllib.parse import urlparse
from oauth2client.service_account import ServiceAccountCredentials
from gspread.exceptions import WorksheetNotFound

# ---------------------------
# CONFIG
# ---------------------------

SITES_FILE = "sites.txt"
CRAWL_ROOT = "/Users/katepospiech/Desktop/seo-crawler/crawls"
CREDENTIALS_FILE = "service-account.json"

SPREADSHEET_URL = "https://docs.google.com/spreadsheets/d/1Rr6ngWJnjtjYeceYNXe7bqoxv0TgUfWXet-Cq_2lvtw/edit"

SCREAMING_FROG_PATH = "/Applications/Screaming Frog SEO Spider.app/Contents/MacOS/ScreamingFrogSEOSpiderLauncher"

CRAWL_DATE = datetime.today().strftime("%Y-%m-%d")


# ---------------------------
# HELPERS
# ---------------------------

def clean_domain(url: str) -> str:
    url = url.strip().lower()

    if not url.startswith("http"):
        url = "https://" + url

    domain = urlparse(url).netloc
    domain = domain.replace("www.", "").strip()

    return domain or "unknown_site"


def find_csv_files(folder: str):
    """Find all response code CSVs (4xx + 5xx)"""
    csv_files = []

    for root, _, files in os.walk(folder):
        for f in files:
            f_lower = f.lower()

            if f_lower.endswith(".csv") and (
                "response_codes_client_error" in f_lower or
                "response_codes_server_error" in f_lower
            ):
                csv_files.append(os.path.join(root, f))

    return csv_files


# ---------------------------
# GOOGLE SHEETS AUTH
# ---------------------------

scope = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]

credentials = ServiceAccountCredentials.from_json_keyfile_name(
    CREDENTIALS_FILE,
    scope
)

client = gspread.authorize(credentials)

print("🔗 Connecting to Google Sheet...")
spreadsheet = client.open_by_url(SPREADSHEET_URL)
print("✅ Connected")


# ---------------------------
# LOAD SITES
# ---------------------------

with open(SITES_FILE, "r") as f:
    sites = [s.strip() for s in f if s.strip()]


# ---------------------------
# MAIN LOOP
# ---------------------------

for site in sites:

    print(f"\n🚀 Crawling: {site}")

    domain = clean_domain(site)
    sheet_name = f"{domain}_{CRAWL_DATE}"

    print(f"📌 Domain: {domain}")
    print(f"📌 Sheet Name: {sheet_name}")

    crawl_folder = os.path.join(CRAWL_ROOT, domain, CRAWL_DATE)
    os.makedirs(crawl_folder, exist_ok=True)

    print(f"📁 Output folder: {crawl_folder}")

    # ---------------------------
    # RUN SCREAMING FROG
    # ---------------------------

    cmd = [
        SCREAMING_FROG_PATH,
        "--crawl", site,
        "--headless",
        "--export-tabs", "Response Codes:Client Error (4xx),Response Codes:Server Error (5xx)",
        "--output-folder", crawl_folder,
        "--save-crawl"
    ]

    subprocess.run(cmd)

    # ---------------------------
    # WAIT FOR CSVs
    # ---------------------------

    print("⏳ Waiting for CSV files...")

    csv_files = []
    wait = 0

    while wait < 900:
        csv_files = find_csv_files(crawl_folder)
        if csv_files:
            break
        time.sleep(5)
        wait += 5

    if not csv_files:
        print(f"❌ No CSV files found for {site}")
        continue

    print(f"📄 Found {len(csv_files)} CSV file(s)")

    # ---------------------------
    # LOAD + COMBINE DATA
    # ---------------------------

    dfs = []

    for file in csv_files:
        print(f"📄 Loading: {file}")
        dfs.append(pd.read_csv(file).fillna(""))

    df = pd.concat(dfs, ignore_index=True)

    print(f"⚠️ Total errors found: {len(df)}")

    # Optional: sort by status code
    if "Status Code" in df.columns:
        df = df.sort_values(by="Status Code")

    data = [df.columns.tolist()] + df.astype(str).values.tolist()

    # ---------------------------
    # GOOGLE SHEETS
    # ---------------------------

    try:
        sheet = spreadsheet.worksheet(sheet_name)
    except WorksheetNotFound:
        sheet = spreadsheet.add_worksheet(
            title=sheet_name[:100],
            rows="2000",
            cols="50"
        )

    sheet.clear()
    sheet.update(values=data, range_name="A1")

    print(f"📊 Uploaded: {sheet_name}")


print("\n🎉 ALL CRAWLS COMPLETED")