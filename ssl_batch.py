import ssl
import socket
from datetime import datetime
from urllib.parse import urlparse

from sheets import get_sheet
import config


clients_sheet = get_sheet("Clients")
health_sheet = get_sheet(config.SHEETS["monthly_health"])

month = datetime.now().strftime("%Y-%m")


# -----------------------------
# SSL CHECK FUNCTION
# -----------------------------
def get_ssl_info(domain):
    try:
        context = ssl.create_default_context()
        with socket.create_connection((domain, 443), timeout=10) as sock:
            with context.wrap_socket(sock, server_hostname=domain) as ssock:

                cert = ssock.getpeercert()
                not_after = cert.get("notAfter")

                expiry_date = datetime.strptime(not_after, "%b %d %H:%M:%S %Y %Z")
                days_left = (expiry_date - datetime.utcnow()).days

                return "Valid", days_left

    except Exception as e:
        return "Invalid", 0


# -----------------------------
# FIND ROW
# -----------------------------
def find_row(rows, record_id):
    for i, r in enumerate(rows, start=2):
        if r.get("Record_ID") == record_id:
            return i
    return None


# -----------------------------
# LOAD DATA
# -----------------------------
clients = clients_sheet.get_all_records()
monthly_rows = health_sheet.get_all_records()

print(f"🔒 Running SSL check for {len(clients)} clients")


# -----------------------------
# MAIN LOOP
# -----------------------------
for client in clients:

    client_id = client.get("Client_ID")
    url = client.get("Website_URL")

    if not client_id or not url:
        print("⚠️ Skipping:", client)
        continue

    domain = urlparse(url).netloc.replace("www.", "")
    record_id = f"{client_id}_{month}"

    print(f"\n🔍 Checking SSL: {domain}")

    status, days_left = get_ssl_info(domain)

    print(f"🔐 Status: {status} | Days left: {days_left}")

    row_index = find_row(monthly_rows, record_id)

    if not row_index:
        print("⚠️ Missing Monthly_Health row:", record_id)
        continue

    # -----------------------------
    # UPDATE ONLY SSL FIELDS
    # -----------------------------
    headers = monthly_rows[0].keys()
    existing = monthly_rows[row_index - 2]

    updated_row = []

    for h in headers:
        if h == "ssl_status":
            updated_row.append(status)
        elif h == "ssl_days_to_expiry":
            updated_row.append(days_left)
        else:
            updated_row.append(existing.get(h, ""))

    health_sheet.update(f"A{row_index}", [updated_row])

    print("✅ Updated SSL for:", record_id)


print("\n🎉 SSL batch complete")