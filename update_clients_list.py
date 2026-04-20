from sheets import get_sheet
from datetime import datetime

clients_sheet = get_sheet("Clients")
health_sheet = get_sheet("Monthly_Health")

month = datetime.now().strftime("%Y-%m")

print("🔧 Running provisioning for month:", month)


# -----------------------------
# LOAD DATA
# -----------------------------
clients = clients_sheet.get_all_records()
health_rows = health_sheet.get_all_records()


# -----------------------------
# INDEX EXISTING MONTHLY ROWS
# -----------------------------
existing = set()

for r in health_rows:
    if r.get("Record_ID"):
        existing.add(r["Record_ID"])


# -----------------------------
# PROCESS CLIENTS
# -----------------------------
for c in clients:

    client_id = c.get("Client_ID") or c.get("Record_ID")

    # FIX CLIENT SHEET IDS IF MISSING
    if not c.get("Client_ID"):
        c["Client_ID"] = c["Record_ID"]

    if not c.get("Record_ID"):
        c["Record_ID"] = f"client_{client_id}"

    # -----------------------------
    # CREATE MONTHLY RECORD_ID
    # -----------------------------
    record_id = f"{client_id}_{month}"

    print("Checking:", record_id)

    # -----------------------------
    # CREATE MONTHLY ROW IF MISSING
    # -----------------------------
    if record_id not in existing:

        row = {
            "Record_ID": record_id,
            "Client_ID": client_id,
            "Month": month,

            "pagespeed_mobile": "",
            "pagespeed_desktop": "",
            "lcp": "",
            "cls": "",
            "inp": "",
            "page_size_mb": "",
            "requests_count": "",
            "http_4xx": 0,
            "http_5xx": 0,
            "broken_links": 0,
            "redirect_chains": 0,
            "ssl_status": "",
            "ssl_days_to_expiry": "",
            "security_risk": "",
            "domain_authority": "",
            "referring_domains": "",
            "backlinks": "",
            "plugins_added": 0,
            "plugins_removed": 0,
            "plugins_updated": 0,
            "plugin_risk": "",
            "uptime_percent": "",
            "downtime_minutes": "",
            "health_score": "",
            "risk_level": "",
            "incident_flag": ""
        }

        print("➕ Creating row:", record_id)
        health_sheet.append_row(list(row.values()))

    else:
        print("✔ Exists:", record_id)


print("✅ Provisioning complete")