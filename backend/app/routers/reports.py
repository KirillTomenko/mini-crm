from fastapi import APIRouter, HTTPException, Request

from .. import reports
from google_integration import google_auth, google_drive, google_sheets

router = APIRouter(prefix="/api", tags=["reports"])


@router.get("/google/status")
def google_status():
    return {"authorized": google_auth.is_authorized(), "config": google_auth.load_config()}


@router.post("/google/settings")
def save_google_settings(payload: dict, request: Request):
    return google_auth.save_config(
        oauth_client_secret_path=payload.get("oauth_client_secret_path"),
        drive_folder_id=payload.get("drive_folder_id"),
    )


def _export(entity: str, crm, builder, sheet_title: str, **filters):
    config = google_auth.load_config()
    if not config.get("oauth_client_secret_path"):
        raise HTTPException(400, "Сначала укажите файл client_secret в настройках Google")

    if entity == "clients":
        rows = crm.list_clients(**filters)
    elif entity == "deals":
        rows = crm.list_deals(**filters)
    else:
        rows = crm.list_tasks(**filters)

    report = builder(rows)

    try:
        folder_id = config.get("drive_folder_id")
        file_info = google_drive.create_spreadsheet_file(sheet_title, folder_id=folder_id)
        google_sheets.write_report(
            file_info["spreadsheet_id"], report["summary"], report["headers"], report["rows"]
        )
    except RuntimeError as exc:
        raise HTTPException(400, str(exc))

    return {"url": file_info["url"], "spreadsheet_id": file_info["spreadsheet_id"],
            "summary": report["summary"]}


@router.post("/reports/clients")
def export_clients_report(request: Request):
    return _export("clients", request.app.state.crm, reports.build_client_report, "Клиенты — отчёт")


@router.post("/reports/deals")
def export_deals_report(request: Request):
    return _export("deals", request.app.state.crm, reports.build_deal_report, "Сделки — отчёт")


@router.post("/reports/tasks")
def export_tasks_report(request: Request):
    return _export("tasks", request.app.state.crm, reports.build_task_report, "Задачи — отчёт")
