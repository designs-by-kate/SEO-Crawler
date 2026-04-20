import os
import time
import shutil
import pandas as pd
import subprocess
from datetime import datetime
from urllib.parse import urlparse

from sheets import get_sheet
import config


clients_sheet = get_sheet("Clients")
health_sheet = get_sheet(config.SHEETS["monthly_health"])

month = datetime.now().strftime("%Y-%m")

CRAWL_ROOT = config.CRAWL_ROOT
SF_PATH = config.SCREAMING_FROG_PATH

SF_DB = os.path.expanduser("~/.ScreamingFrogSEOSpider")


# -----------------------------
# SAFETY: DISK CHECK
# -----------------------------
def check_disk():
    stat = os.statvfs(SF_DB)
    free_gb = (stat.f_bavail * stat.f_frsize) / 1024 / 1024 / 1024

    print(f"💾 Free disk space: {free_gb:.2f} GB")

    if free_gb < 6:
        raise Exception("❌ Not enough disk space for Screaming Frog (need 6GB+)")

    return free_gb


# -----------------------------
# CLEANUP SF (IMPORTANT FIX)
# -----------------------------
def cleanup_screaming_frog():
    print("🧹 Cleaning Screaming Frog temp data...")

    project_data = os.path.join(SF_DB, "ProjectInstanceData")
    locks = os.path.join(SF_DB, "instance_locks")

    if os.path.exists(project_data):
        shutil.rmtree(project_data, ignore_errors=True)

    if os.path.exists(locks):
        shutil.rmtree(locks, ignore_errors=True)


# -----------------------------
# HELPERS
# -----------------------------
def clean_domain(url):
    if not url.startswith("http"):
        url = "https://" + url
    return urlparse(url).netloc.replace("www.", "")


def find_row_index(rows, record_id):
    for i, r in enumerate(rows, start=2):
        if r.get("Record_ID") == record_id:
            return i
    return None


def find_csvs(folder):
    csv_files = []
    for root, _, files in os.walk(folder):
        for f in files:
            if f.endswith(".csv"):
                csv_files.append(os.path.join(root, f))
    return csv_files


# -----------------------------
# SF DATA PROCESSING
# -----------------------------
def load_sf_data(csv_files):

    data = {
        "http_4xx": 0,
        "http_5xx": 0,
        "redirect_chains": 0,
        "requests_count": 0,
        "page_size_mb": 0.0
    }

    total_size_bytes = 0
    total_requests = 0

    for file in csv_files:
        df = pd.read_csv(file).fillna("")

        cols = [c.lower() for c in df.columns]

        if "status code" in cols:
            status_col = df.columns[cols.index("status code")]

            data["http_4xx"] += len(df[df[status_col].astype(str).str.startswith("4")])
            data["http_5xx"] += len(df[df[status_col].astype(str).str.startswith("5")])
            data["redirect_chains"] += len(df[df[status_col].astype(str).str.startswith("3")])

        total_requests += len(df)

        size_cols = [c for c in df.columns if "size" in c.lower()]
        if size_cols:
            try:
                total_size_bytes += df[size_cols[0]].replace("", 0).astype(float).sum()
            except:
                pass

    data["requests_count"] = total_requests
    data["page_size_mb"] = round(total_size_bytes / 1024 / 1024, 2)

    return data


# -----------------------------
# UPDATE SHEET
# -----------------------------
def update_row(sheet, row_index, existing_row, sf_data):

    updated_row = []

    for h in existing_row.keys():

        if h == "http_4xx":
            updated_row.append(sf_data["http_4xx"])
        elif h == "http_5xx":
            updated_row.append(sf_data["http_5xx"])
        elif h == "redirect_chains":
            updated_row.append(sf_data["redirect_chains"])
        elif h == "requests_count":
            updated_row.append(sf_data["requests_count"])
        elif h == "page_size_mb":
            updated_row.append(sf_data["page_size_mb"])
        else:
            updated_row.append(existing_row.get(h, ""))

    sheet.update(values=[updated_row], range_name=f"A{row_index}")


# -----------------------------
# LOAD DATA
# -----------------------------
clients = clients_sheet.get_all_records()
monthly_rows = health_sheet.get_all_records()

print(f"🚀 Screaming Frog batch for {len(clients)} clients")


# -----------------------------
# MAIN LOOP
# -----------------------------
for client in clients:

    client_id = client.get("Client_ID")
    url = client.get("Website_URL")

    if not client_id or not url:
        continue

    record_id = f"{client_id}_{month}"

    print(f"\n🕷 {client_id} → {url}")

    # -------------------------
    # SAFE CLEAN BEFORE RUN
    # -------------------------
    cleanup_screaming_frog()

    check_disk()

    crawl_folder = os.path.join(CRAWL_ROOT, clean_domain(url), month)
    os.makedirs(crawl_folder, exist_ok=True)

    # -------------------------
    # MODE
    # -------------------------
    cmd = [
        SF_PATH,
        "--crawl", url,
        "--headless",

        "--config", "/FULL/PATH/lite-crawl.seospiderconfig",

        "--export-tabs",
        "Response Codes:Client Error (4xx),"
        "Response Codes:Server Error (5xx),"
        "Response Codes:Redirection (3xx),"
        "Internal:All",

        "--output-folder", crawl_folder
    ]

    result = subprocess.run(cmd)

    if result.returncode != 0:
        print("❌ Screaming Frog failed for:", client_id)
        continue

    time.sleep(5)

    csv_files = find_csvs(crawl_folder)

    if not csv_files:
        print("❌ No CSVs:", client_id)
        continue

    sf_data = load_sf_data(csv_files)

    print("📊", sf_data)

    row_index = find_row_index(monthly_rows, record_id)

    if not row_index:
        print("⚠️ Missing row:", record_id)
        continue

    update_row(health_sheet, row_index, monthly_rows[row_index - 2], sf_data)

    print("✅ Updated:", record_id)

print("\n🎉 Screaming Frog batch complete")