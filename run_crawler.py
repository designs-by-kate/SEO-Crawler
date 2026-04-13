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

    # If no scheme, add one so urlparse works properly
    if not url.startswith("http"):
        url = "https://" + url

    domain = urlparse(url).netloc

    domain = domain.replace("www.", "").strip()

    return domain or "unknown_site"


def find_csv(folder: str):
    """Find SF export CSV anywhere in folder"""
    for root, _, files in os.walk(folder):
        for f in files:
            if f.lower().endswith(".csv") and "internal" in f.lower():
                return os.path.join(root, f)
    return None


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

    # IMPORTANT: unique folder per site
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
        "--export-tabs", "Internal:All",
        "--output-folder", crawl_folder,
        "--save-crawl"
    ]

    subprocess.run(cmd)

    # ---------------------------
    # WAIT FOR CSV
    # ---------------------------

    print("⏳ Waiting for CSV...")

    csv_path = None
    wait = 0

    while wait < 900:
        csv_path = find_csv(crawl_folder)
        if csv_path:
            break
        time.sleep(5)
        wait += 5

    if not csv_path:
        print(f"❌ No CSV for {site}")
        continue

    print(f"📄 CSV found: {csv_path}")

    # ---------------------------
    # LOAD DATA
    # ---------------------------

    df = pd.read_csv(csv_path).fillna("")
    data = [df.columns.tolist()] + df.astype(str).values.tolist()

    # ---------------------------
    # GOOGLE SHEETS (FIXED)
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