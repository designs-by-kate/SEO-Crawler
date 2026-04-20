# engine.py
from sheets import get_sheet
import config


def get_record_id(client_id, month):
    return f"{client_id}_{month}"


def upsert_monthly(record_id, headers, data):
    sheet = get_sheet(config.SHEETS["monthly_health"])

    rows = sheet.get_all_records()

    row_index = None

    for i, r in enumerate(rows, start=2):
        if r.get("record_id") == record_id:
            row_index = i
            break

    row = [data.get(h, "") for h in headers]

    if row_index:
        sheet.update(f"A{row_index}", [row])
        print("UPDATED:", record_id)
    else:
        sheet.append_row(row)
        print("INSERTED:", record_id)