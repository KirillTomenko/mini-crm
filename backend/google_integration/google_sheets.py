"""Thin wrapper over the Sheets API v4 — writes a summary block plus a
formatted data table into a spreadsheet the Drive module just created."""
from googleapiclient.discovery import build

from . import google_auth


def _service():
    creds = google_auth.get_credentials()
    return build("sheets", "v4", credentials=creds)


def write_report(spreadsheet_id: str, summary: dict, headers: list[str], rows: list[list]) -> None:
    """Write two blocks to the first sheet:
    - a small key/value summary at the top
    - a formatted table (bold header row, frozen, auto-resized columns) below it
    """
    service = _service()

    summary_values = [[k, v] for k, v in summary.items()]
    table_start_row = len(summary_values) + 2  # 1 blank row of separation

    values = summary_values + [[]] + [headers] + rows

    service.spreadsheets().values().update(
        spreadsheetId=spreadsheet_id,
        range="A1",
        valueInputOption="RAW",
        body={"values": values},
    ).execute()

    sheet_id = service.spreadsheets().get(spreadsheetId=spreadsheet_id).execute()["sheets"][0][
        "properties"
    ]["sheetId"]

    header_row_index = table_start_row - 1  # 0-indexed for the API

    requests = [
        # Bold + shade the summary labels
        {
            "repeatCell": {
                "range": {"sheetId": sheet_id, "startRowIndex": 0, "endRowIndex": len(summary_values),
                           "startColumnIndex": 0, "endColumnIndex": 1},
                "cell": {"userEnteredFormat": {"textFormat": {"bold": True}}},
                "fields": "userEnteredFormat.textFormat.bold",
            }
        },
        # Bold the data table header row
        {
            "repeatCell": {
                "range": {"sheetId": sheet_id, "startRowIndex": header_row_index,
                          "endRowIndex": header_row_index + 1, "startColumnIndex": 0,
                          "endColumnIndex": len(headers)},
                "cell": {"userEnteredFormat": {
                    "textFormat": {"bold": True},
                    "backgroundColor": {"red": 0.90, "green": 0.93, "blue": 0.90},
                }},
                "fields": "userEnteredFormat(textFormat,backgroundColor)",
            }
        },
        # Freeze the header row of the table so it stays visible on scroll
        {
            "updateSheetProperties": {
                "properties": {"sheetId": sheet_id,
                                "gridProperties": {"frozenRowCount": header_row_index + 1}},
                "fields": "gridProperties.frozenRowCount",
            }
        },
        # Auto-resize columns to fit content
        {
            "autoResizeDimensions": {
                "dimensions": {"sheetId": sheet_id, "dimension": "COLUMNS",
                                "startIndex": 0, "endIndex": max(2, len(headers))}
            }
        },
    ]

    service.spreadsheets().batchUpdate(
        spreadsheetId=spreadsheet_id, body={"requests": requests}
    ).execute()
