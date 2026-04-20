from sheets import get_sheet
import config

# -----------------------------
# LOAD SHEET
# -----------------------------
sheet = get_sheet(config.SHEETS["monthly_health"])
rows = sheet.get_all_records()

print(f"🧠 Calculating health metrics for {len(rows)} rows")


# -----------------------------
# CALCULATIONS
# -----------------------------
def calculate_security_risk(ssl_status, days):
    try:
        days = int(days)

        if ssl_status != "Valid":
            return "High"

        if days < 7:
            return "High"
        elif days < 30:
            return "Medium"
        else:
            return "Low"

    except:
        return "Unknown"


def calculate_health_score(row):
    score = 100

    # PageSpeed
    try:
        mobile = float(row.get("pagespeed_mobile", 0))
        if mobile < 50:
            score -= 25
        elif mobile < 90:
            score -= 10
    except:
        pass

    # Errors
    try:
        score -= min(int(row.get("http_4xx", 0)) * 1, 20)
    except:
        pass

    try:
        score -= min(int(row.get("http_5xx", 0)) * 5, 30)
    except:
        pass

    # SSL
    if row.get("ssl_status") != "Valid":
        score -= 30

    return max(score, 0)


def calculate_risk_level(score):
    if score >= 85:
        return "Low"
    elif score >= 60:
        return "Medium"
    else:
        return "High"


def calculate_incident(row):
    try:
        if int(row.get("http_5xx", 0)) > 0:
            return "YES"
    except:
        pass

    if row.get("ssl_status") != "Valid":
        return "YES"

    return "NO"


# -----------------------------
# HELPERS
# -----------------------------
def find_row_index(all_rows, record_id):
    for i, r in enumerate(all_rows, start=2):
        if r.get("Record_ID") == record_id:
            return i
    return None


# -----------------------------
# MAIN LOOP
# -----------------------------
for i, row in enumerate(rows):

    record_id = row.get("Record_ID")

    if not record_id:
        continue

    print(f"\n🔎 Processing: {record_id}")

    # -------------------------
    # CALCULATE VALUES
    # -------------------------
    security_risk = calculate_security_risk(
        row.get("ssl_status"),
        row.get("ssl_days_to_expiry")
    )

    health_score = calculate_health_score(row)
    risk_level = calculate_risk_level(health_score)
    incident_flag = calculate_incident(row)

    print(f"➡️ security_risk: {security_risk}")
    print(f"➡️ health_score: {health_score}")
    print(f"➡️ risk_level: {risk_level}")
    print(f"➡️ incident_flag: {incident_flag}")

    # -------------------------
    # FIND ROW INDEX
    # -------------------------
    row_index = find_row_index(rows, record_id)

    if not row_index:
        print("⚠️ Row not found:", record_id)
        continue

    # -------------------------
    # UPDATE ROW (SAFE UPDATE)
    # -------------------------
    headers = row.keys()

    updated_row = []

    for h in headers:
        if h == "security_risk":
            updated_row.append(security_risk)
        elif h == "health_score":
            updated_row.append(health_score)
        elif h == "risk_level":
            updated_row.append(risk_level)
        elif h == "incident_flag":
            updated_row.append(incident_flag)
        else:
            updated_row.append(row.get(h, ""))

    sheet.update(range_name=f"A{row_index}", values=[updated_row])

    print("✅ Updated:", record_id)


print("\n🎉 Health calculation complete")