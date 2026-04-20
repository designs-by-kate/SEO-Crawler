import gspread
from oauth2client.service_account import ServiceAccountCredentials
import config


scope = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]


def get_client():
    creds = ServiceAccountCredentials.from_json_keyfile_name(
        config.SERVICE_ACCOUNT_FILE,
        scope
    )
    return gspread.authorize(creds)


client = get_client()
spreadsheet = client.open_by_key(config.SPREADSHEET_ID)


def get_sheet(name):
    try:
        return spreadsheet.worksheet(name)
    except:
        return spreadsheet.add_worksheet(title=name, rows="2000", cols="50")