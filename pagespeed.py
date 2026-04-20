import requests
from datetime import datetime
from sheets import get_sheet
import config

clients_sheet = get_sheet("Clients")
health_sheet = get_sheet(config.SHEETS["monthly_health"])

month = datetime.now().strftime("%Y-%m")


# -----------------------------
# HELPERS
# -----------------------------
def parse_metric(value):
    """
    Converts PageSpeed display values into clean floats.
    Examples:
    '3.2 s' -> 3.2
    '0.015' -> 0.015
    '' -> 0
    """
    if value is None:
        return 0

    if isinstance(value, (int, float)):
        return float(value)

    value = str(value).strip().lower()
    value = value.replace("s", "").strip()

    try:
        return float(value)
    except:
        return 0


# -----------------------------
# PAGE SPEED FUNCTION
# -----------------------------
def run_pagespeed(url, strategy):
    endpoint = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"

    params = {
        "url": url,
        "strategy": strategy,
        "key": config.PAGESPEED_API_KEY
    }

    try:
        r = requests.get(endpoint, params=params, timeout=30)
        data = r.json()

        lighthouse = data.get("lighthouseResult", {})
        audits = lighthouse.get("audits", {})

        # Performance score
        score = lighthouse.get("categories", {}).get("performance", {}).get("score", 0)
        score = round(score * 100, 2) if score else 0

        # Raw values
        lcp_raw = audits.get("largest-contentful-paint", {}).get("displayValue", "")
        cls_raw = audits.get("cumulative-layout-shift", {}).get("displayValue", "")
        inp_raw = audits.get("interaction-to-next-paint", {}).get("displayValue", "")

        # Parsed numeric values
        lcp = parse_metric(lcp_raw)
        cls = parse_metric(cls_raw)
        inp = parse_metric(inp_raw)

        return score, lcp, cls, inp

    except Exception as e:
        print("❌ PageSpeed error:", url, e)
        return 0, 0, 0, 0


# -----------------------------
# LOAD DATA
# -----------------------------
clients = clients_sheet.get_all_records()
monthly_rows = health_sheet.get_all_records()

print(f"🚀 Running PageSpeed for {len(clients)} clients")


def find_row_index(record_id):
    for i, r in enumerate(monthly_rows, start=2):
        if r.get("Record_ID") == record_id:
            return i
    return None


# -----------------------------
# MAIN LOOP
# -----------------------------
for client in clients:

    client_id = client.get("Client_ID")
    url = client.get("Website_URL")

    if not client_id or not url:
        print("⚠️ Skipping invalid client:", client)
        continue

    record_id = f"{client_id}_{month}"

    print(f"\n📊 Processing {client_id}")
    print("🌐 URL:", url)

    # Run PageSpeed
    mobile = run_pagespeed(url, "mobile")
    desktop = run_pagespeed(url, "desktop")

    row_index = find_row_index(record_id)

    if not row_index:
        print("⚠️ Missing Monthly_Health row:", record_id)
        continue

    # Update values
    updates = {
        "pagespeed_mobile": mobile[0],
        "pagespeed_desktop": desktop[0],
        "lcp": mobile[1],
        "cls": mobile[2],
        "inp": mobile[3],
    }

    headers = list(monthly_rows[0].keys())
    existing_row = monthly_rows[row_index - 2]

    updated_row = []

    for h in headers:
        if h in updates:
            updated_row.append(updates[h])
        else:
            updated_row.append(existing_row.get(h, ""))

    health_sheet.update(f"A{row_index}", [updated_row])

    print("✅ Updated:", record_id)

print("\n🎉 PageSpeed batch complete")