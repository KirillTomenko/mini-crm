"""Thin wrapper over the Drive API v3 — just what the CRM needs: create a
spreadsheet file inside a chosen folder and hand back its id + link."""
from googleapiclient.discovery import build

from . import google_auth


def _service():
    creds = google_auth.get_credentials()
    return build("drive", "v3", credentials=creds)


def create_spreadsheet_file(title: str, folder_id: str | None = None) -> dict:
    """Create an empty Google Sheets file (via Drive, not Sheets API — this
    is what lets us place it directly inside `folder_id`) and return its
    id and a link the user can open."""
    service = _service()
    metadata = {
        "name": title,
        "mimeType": "application/vnd.google-apps.spreadsheet",
    }
    if folder_id:
        metadata["parents"] = [folder_id]

    file = service.files().create(body=metadata, fields="id, webViewLink").execute()
    return {"spreadsheet_id": file["id"], "url": file.get("webViewLink")}


def ensure_folder(name: str, parent_id: str | None = None) -> str:
    """Find a folder by name (optionally under a parent), creating it if
    missing. Used so report exports have a stable home even if the user
    hasn't set a folder ID yet."""
    service = _service()
    query = (
        f"mimeType = 'application/vnd.google-apps.folder' and name = '{name}' and trashed = false"
    )
    if parent_id:
        query += f" and '{parent_id}' in parents"

    results = service.files().list(q=query, fields="files(id, name)").execute()
    files = results.get("files", [])
    if files:
        return files[0]["id"]

    metadata = {"name": name, "mimeType": "application/vnd.google-apps.folder"}
    if parent_id:
        metadata["parents"] = [parent_id]
    folder = service.files().create(body=metadata, fields="id").execute()
    return folder["id"]
