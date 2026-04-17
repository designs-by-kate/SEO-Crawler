import requests
import gspread
from datetime import datetime
from oauth2client.service_account import ServiceAccountCredentials

# ---------------------------
# CONFIG
# ---------------------------

API_KEY = ""

PAGES_FILE = "pages.txt"
CREDENTIALS_FILE = "service-account.json"

SPREADSHEET_ID = "1Rr6ngWJnjtjYeceYNXe7bqoxv0TgUfWXet-Cq_2lvtw"
SHEET_NAME = "pagespeed_data"

DEBUG = False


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
spreadsheet = client.open_by_key(SPREADSHEET_ID)

try:
    sheet = spreadsheet.worksheet(SHEET_NAME)
except:
    sheet = spreadsheet.add_worksheet(title=SHEET_NAME, rows="2000", cols="20")

print("🔗 Connected to Google Sheets")


# ---------------------------
# LOAD PAGES
# ---------------------------

pages = []

with open(PAGES_FILE, "r") as f:
    for line in f:
        parts = line.strip().split(",")

        if len(parts) == 3:
            pages.append({
                "client": parts[0],
                "type": parts[1],
                "url": parts[2]
            })

print(f"📄 Loaded {len(pages)} pages")


# ---------------------------
# PAGE SPEED FUNCTION
# ---------------------------

def run_pagespeed(url, strategy):
    endpoint = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"

    params = {
        "url": url,
        "strategy": strategy,
        "key": API_KEY
    }

    try:
        response = requests.get(endpoint, params=params)
        data = response.json()

        if DEBUG:
            print(data)

        if "lighthouseResult" not in data:
            print(f"❌ API error for {url}: {data.get('error', {}).get('message')}")
            return "", "", "", ""

        lighthouse = data["lighthouseResult"]
        audits = lighthouse["audits"]

        score = lighthouse["categories"]["performance"]["score"] * 100

        lcp = audits.get("largest-contentful-paint", {}).get("displayValue", "")
        cls = audits.get("cumulative-layout-shift", {}).get("displayValue", "")
        tbt = audits.get("total-blocking-time", {}).get("displayValue", "")

        return score, lcp, cls, tbt

    except Exception as e:
        print(f"❌ Request failed for {url} ({strategy}): {e}")
        return "", "", "", ""


# ---------------------------
# PERFORMANCE LABEL
# ---------------------------

def performance_label(score):
    try:
        score = float(score)
        if score >= 90:
            return "Good"
        elif score >= 50:
            return "Needs Improvement"
        else:
            return "Poor"
    except:
        return ""


# ---------------------------
# HEADER (FIXED & RELIABLE)
# ---------------------------

HEADER = [
    "Date",
    "Client",
    "Page_Type",
    "URL",

    "Mobile_Score",
    "Mobile_Rating",
    "Mobile_LCP",
    "Mobile_CLS",
    "Mobile_TBT",

    "Desktop_Score",
    "Desktop_Rating",
    "Desktop_LCP",
    "Desktop_CLS",
    "Desktop_TBT"
]

# FORCE HEADER ALWAYS
sheet.update("A1", [HEADER])
sheet.freeze(rows=1)


# ---------------------------
# MAIN LOOP
# ---------------------------

today = datetime.now().strftime("%Y-%m-%d %H:%M")

rows = []

for page in pages:
    print(f"\n🚀 Testing: {page['url']} ({page['type']})")

    mobile = run_pagespeed(page["url"], "mobile")
    desktop = run_pagespeed(page["url"], "desktop")

    rows.append([
        today,
        page["client"],
        page["type"],
        page["url"],

        mobile[0],
        performance_label(mobile[0]),
        mobile[1],
        mobile[2],
        mobile[3],

        desktop[0],
        performance_label(desktop[0]),
        desktop[1],
        desktop[2],
        desktop[3],
    ])


# ---------------------------
# WRITE TO SHEETS (FAST)
# ---------------------------

if rows:
    sheet.append_rows(rows)

print("\n✅ PageSpeed data uploaded successfully!")