"""
User-side OAuth2 (installed-app flow), not a service account.

This matters for the CRM's design: report export writes to *the user's own*
Google Drive, so authorization has to happen as that user, in their browser
— it can't be done silently on a server. The flow runs once; after that the
refresh token is cached to disk and reused, which is what fixes the course
lesson's "please authorize" loop (that version never actually persisted
the refreshed credentials back to the token file).
"""
import json
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    "https://www.googleapis.com/auth/drive.file",
    "https://www.googleapis.com/auth/spreadsheets",
]

CONFIG_DIR = Path("data")
CONFIG_PATH = CONFIG_DIR / "google_config.json"
TOKEN_PATH = CONFIG_DIR / "token.json"


def save_config(oauth_client_secret_path: str | None = None, drive_folder_id: str | None = None) -> dict:
    """Persist the paths/IDs the user enters in Settings, so they survive a restart."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    current = load_config()
    if oauth_client_secret_path is not None:
        current["oauth_client_secret_path"] = oauth_client_secret_path
    if drive_folder_id is not None:
        current["drive_folder_id"] = drive_folder_id
    CONFIG_PATH.write_text(json.dumps(current, ensure_ascii=False, indent=2), encoding="utf-8")
    return current


def load_config() -> dict:
    if CONFIG_PATH.exists():
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    return {}


def get_credentials() -> Credentials:
    """Return valid, refreshed credentials — running the browser consent flow only
    the first time, or after the user revokes access."""
    config = load_config()
    client_secret_path = config.get("oauth_client_secret_path")
    if not client_secret_path or not Path(client_secret_path).exists():
        raise RuntimeError(
            "Google OAuth client secret file is not configured. "
            "Set it from the app's Settings screen first."
        )

    creds: Credentials | None = None
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    else:
        # Fixed port + host="0.0.0.0": the backend runs inside Docker and has
        # no browser of its own, so the flow prints the consent URL to the
        # container logs for the user to open on their own machine. The
        # redirect back has to land on a port that's actually published by
        # docker-compose (see OAUTH_REDIRECT_PORT below) — port=0 (a random
        # ephemeral port) would pick something outside that mapping and the
        # callback would never reach the container.
        import os
        redirect_port = int(os.environ.get("OAUTH_REDIRECT_PORT", "8765"))
        flow = InstalledAppFlow.from_client_secrets_file(client_secret_path, SCOPES)
        creds = flow.run_local_server(
       host="localhost", bind_addr="0.0.0.0", port=redirect_port, open_browser=False
           )

    # This write is the fix: cache the (possibly just-refreshed) credentials
    # immediately, so the next request reuses them instead of re-prompting.
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")
    return creds


def is_authorized() -> bool:
    config = load_config()
    client_secret_path = config.get("oauth_client_secret_path")
    if not client_secret_path or not Path(client_secret_path).exists():
        return False
    if not TOKEN_PATH.exists():
        return False
    try:
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)
    except (ValueError, json.JSONDecodeError):
        return False
    return bool(creds and (creds.valid or creds.refresh_token))
