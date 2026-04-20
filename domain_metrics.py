from sheets import get_sheet
import config

# -----------------------------
# LOAD SHEET
# -----------------------------
sheet = get_sheet(config.SHEETS["monthly_health"])
rows = sheet.get_all_records()

print(f"🌍 Updating domain metrics for {len(rows)} rows")


# -----------------------------
# MOCK FUNCTION (REPLACE LATER)
# -----------------------------
def get_domain_metrics(domain):
    """
    Replace this with real API (Ahrefs/Moz/etc)
    """

    # TEMP VALUES (so pipeline works)
    return {
        "domain_authority": 0,
        "referring_domains": 0,
        "backlinks": 0
    }


# -----------------------------
# HELPERS
# -----------------------------
def find_row_index(all_rows, record_id):
    for i, r in enumerate(all_rows, start=2):
        if r.get("Record_ID") == record_id:
            return i
    return None


def extract_domain(client_id):
    return client_id  # matches your structure


# -----------------------------
# MAIN LOOP
# -----------------------------
for row in rows:

    record_id = row.get("Record_ID")
    client_id = row.get("Client_ID")

    if not record_id or not client_id:
        continue

    print(f"\n🌐 Processing: {client_id}")

    domain = extract_domain(client_id)

    metrics = get_domain_metrics(domain)

    print(f"➡️ {metrics}")

    # -------------------------
    # FIND ROW
    # -------------------------
    row_index = find_row_index(rows, record_id)

    if not row_index:
        print("⚠️ Row not found:", record_id)
        continue

    # -------------------------
    # UPDATE
    # -------------------------
    headers = row.keys()

    updated_row = []

    for h in headers:
        if h == "domain_authority":
            updated_row.append(metrics["domain_authority"])
        elif h == "referring_domains":
            updated_row.append(metrics["referring_domains"])
        elif h == "backlinks":
            updated_row.append(metrics["backlinks"])
        else:
            updated_row.append(row.get(h, ""))

    sheet.update(range_name=f"A{row_index}", values=[updated_row])

    print("✅ Updated:", record_id)


print("\n🎉 Domain metrics update complete")
