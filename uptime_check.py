import requests
import time
from datetime import datetime

from sheets import get_sheet
import config

clients_sheet = get_sheet("Clients")
health_sheet = get_sheet(config.SHEETS["monthly_health"])

month = datetime.now().strftime("%Y-%m")


# -----------------------------
# HELPERS
# -----------------------------
def find_row(rows, record_id):
    for i, r in enumerate(rows, start=2):
        if r.get("Record_ID") == record_id:
            return i
    return None


def check_uptime(url):
    try:
        start = time.time()
        r = requests.get(url, timeout=15)
        duration = round(time.time() - start, 2)

        status_code = r.status_code

        if status_code >= 500:
            return {
                "uptime_percent": 0,
                "downtime_minutes": 0,
                "incident_flag": 1
            }

        return {
            "uptime_percent": 100,
            "downtime_minutes": 0,
            "incident_flag": 0
        }

    except Exception:
        return {
            "uptime_percent": 0,
            "downtime_minutes": 5,
            "incident_flag": 1
        }


def update_sheet(sheet, row_index, existing_row, uptime_data):
    updated = []

    for h, v in existing_row.items():

        if h == "uptime_percent":
            updated.append(uptime_data["uptime_percent"])

        elif h == "downtime_minutes":
            updated.append(uptime_data["downtime_minutes"])

        elif h == "incident_flag":
            updated.append(uptime_data["incident_flag"])

        else:
            updated.append(v)

    sheet.update(f"A{row_index}", [updated])


# -----------------------------
# LOAD DATA
# -----------------------------
clients = clients_sheet.get_all_records()
rows = health_sheet.get_all_records()

print(f"⏱ Checking uptime for {len(clients)} clients")


# -----------------------------
# MAIN LOOP
# -----------------------------
for client in clients:

    client_id = client.get("Client_ID")
    url = client.get("Website_URL")

    if not client_id or not url:
        continue

    record_id = f"{client_id}_{month}"

    print(f"\n🌐 Checking: {client_id}")

    uptime = check_uptime(url)

    row_index = find_row(rows, record_id)

    if not row_index:
        print("⚠️ Missing row:", record_id)
        continue

    existing_row = rows[row_index - 2]

    update_sheet(health_sheet, row_index, existing_row, uptime)

    print("✅ Updated uptime:", uptime)

print("\n🎉 Uptime check complete")