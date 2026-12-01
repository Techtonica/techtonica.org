import os
from io import BytesIO
import json
import hashlib

from dotenv import load_dotenv
from flask import redirect, request, session, url_for
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaIoBaseUpload
from google.auth.transport.requests import Request
load_dotenv()

DRIVE_SCOPES = [
    "https://www.googleapis.com/auth/drive.file"
]

APPLICANT_SCOPES = [
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
]
CLIENT_SECRETS_FILE = os.getenv("CLIENT_SECRETS_FILE")
DRIVE_SETUP_SECRET = os.getenv("DRIVE_SETUP_SECRET")
REDIRECT_URI = os.getenv("REDIRECT_URI")
GOOGLE_DRIVE_TOKEN_FILE = os.getenv(
    "GOOGLE_DRIVE_TOKEN_FILE",
    os.path.join("secrets", "google_drive_token.json"),
)

GOOGLE_DRIVE_CONFIG_FILE = os.path.join(
    "secrets", "google_drive_config.json"
)


def get_flow(scopes=DRIVE_SCOPES, state=None, code_verifier=None):
    return Flow.from_client_secrets_file(
        CLIENT_SECRETS_FILE,
        scopes=scopes,
        state=state,
        redirect_uri=REDIRECT_URI,
        code_verifier=code_verifier,
        autogenerate_code_verifier=True if code_verifier is None else False,
    )


def credentials_to_dict(credentials):
    return {
        "token": credentials.token,
        "refresh_token": credentials.refresh_token,
        "token_uri": credentials.token_uri,
        "client_id": credentials.client_id,
        "client_secret": credentials.client_secret,
        "scopes": credentials.scopes,
        "expiry": credentials.expiry,
    }


def dict_to_credentials(credentials_dict):
    return Credentials(
        token=credentials_dict["token"],
        refresh_token=credentials_dict.get("refresh_token"),
        token_uri=credentials_dict["token_uri"],
        client_id=credentials_dict["client_id"],
        client_secret=credentials_dict["client_secret"],
        scopes=credentials_dict.get("scopes", []),
        expiry=credentials_dict.get("expiry"),
    )

def load_drive_credentials():
    if not os.path.exists(GOOGLE_DRIVE_TOKEN_FILE):
        return None

    credentials = Credentials.from_authorized_user_file(
        GOOGLE_DRIVE_TOKEN_FILE,
        DRIVE_SCOPES,
    )

    if credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())

        with open(GOOGLE_DRIVE_TOKEN_FILE, "w") as token_file:
            token_file.write(credentials.to_json())

    if not credentials.valid:
        return None

    return credentials_to_dict(credentials)

def save_drive_credentials(credentials):
    os.makedirs(
        os.path.dirname(GOOGLE_DRIVE_TOKEN_FILE) or ".",
        exist_ok=True,
    )

    with open(GOOGLE_DRIVE_TOKEN_FILE, "w") as token_file:
        token_file.write(credentials.to_json())


def load_drive_folder_ids():
    if not os.path.exists(GOOGLE_DRIVE_CONFIG_FILE):
        return {}

    with open(GOOGLE_DRIVE_CONFIG_FILE, "r") as config_file:
        return json.load(config_file)


def save_drive_folder_ids(folder_ids):
    os.makedirs(
        os.path.dirname(GOOGLE_DRIVE_CONFIG_FILE),
        exist_ok=True,
    )

    with open(GOOGLE_DRIVE_CONFIG_FILE, "w") as config_file:
        json.dump(folder_ids, config_file, indent=4)


def get_or_create_root_folder(credentials_dict, folder_name):
    service = build_drive_service(credentials_dict)

    query = (
        f"name = '{folder_name}' and "
        "mimeType = 'application/vnd.google-apps.folder' and "
        "'root' in parents and "
        "trashed = false"
    )

    response = (
        service.files()
        .list(q=query, fields="files(id, name)")
        .execute()
    )

    folders = response.get("files", [])

    if folders:
        return folders[0]["id"]

    folder_metadata = {
        "name": folder_name,
        "mimeType": "application/vnd.google-apps.folder",
    }

    folder = (
        service.files()
        .create(body=folder_metadata, fields="id")
        .execute()
    )

    return folder["id"]

def initialize_drive_folders(credentials_dict):
    folder_ids = load_drive_folder_ids()

    if not folder_ids.get("temp"):
        folder_ids["temp"] = get_or_create_root_folder(
            credentials_dict,
            "Techtonica_Uploads_Temp",
        )

    if not folder_ids.get("permanent"):
        folder_ids["permanent"] = get_or_create_root_folder(
            credentials_dict,
            "Techtonica_Uploads_Permanent",
        )

    save_drive_folder_ids(folder_ids)

    return folder_ids


def build_drive_service(credentials_dict):
    credentials = dict_to_credentials(credentials_dict)
    return build("drive", "v3", credentials=credentials)


def get_or_create_user_folder(credentials_dict, user_email, parent_id):
    service = build_drive_service(credentials_dict)

    query = (
        f"name = '{user_email}' and "
        f"mimeType = 'application/vnd.google-apps.folder' and "
        f"'{parent_id}' in parents and "
        f"trashed = false"
    )

    response = (
        service.files().list(q=query, fields="files(id, name)").execute()
    )

    folders = response.get("files", [])

    if len(folders) > 0:
        return folders[0]["id"]
    else:
        # metadata folder
        folder_metadata = {
            "name": user_email,
            "mimeType": "application/vnd.google-apps.folder",
            "parents": [parent_id],
        }

        # create folder
        folder = (
            service.files().create(body=folder_metadata, fields="id").execute()
        )
        return folder.get("id")


# List files in the folder
def list_files_in_folder(credentials_dict, folder_id):

    service = build_drive_service(credentials_dict)
    query = f"'{folder_id}' in parents and trashed = false"

    response = (
        service.files()
        .list(
            q=query,
            fields="files(id, name, parents, mimeType)",
        )
        .execute()
    )

    return response.get("files", [])


def move_file(credentials_dict, file_id, old_parent_id, new_parent_id):
    service = build_drive_service(credentials_dict)

    return (
        service.files()
        .update(
            fileId=file_id,
            addParents=new_parent_id,
            removeParents=old_parent_id,
            fields="id, name, parents",
        )
        .execute()
    )


def move_user_files_to_permanent(
    credentials_dict,
    user_email,
    temp_root_id,
    permanent_root_id,
):
    temp_folder_id = get_or_create_user_folder(
        credentials_dict,
        user_email,
        temp_root_id,
    )

    permanent_folder_id = get_or_create_user_folder(
        credentials_dict,
        user_email,
        permanent_root_id,
    )

    print("temp folder id:", temp_folder_id)
    print("permanent folder id:", permanent_folder_id)

    files = list_files_in_folder(credentials_dict, temp_folder_id)
    print("files found in temp:", files)

    moved_files = []

    for file in files:
        if file.get("mimeType") == "application/vnd.google-apps.folder":
            continue

        moved = move_file(
            credentials_dict,
            file["id"],
            temp_folder_id,
            permanent_folder_id,
        )
        moved_files.append(moved)

    print("moved file result:", moved_files)

    return moved_files


def upload(credentials_dict, user_folder_id, file_to_upload, custom_name=None):
    final_filename = custom_name if custom_name else file_to_upload.filename
    try:
        ALLOWED_MIME_TYPES = {
            "image/png",
            "image/jpeg",
            "application/pdf",
        }

        if file_to_upload.mimetype not in ALLOWED_MIME_TYPES:
            print("Invalid file type:", file_to_upload.mimetype)
            return None

        # create drive api client
        service = build_drive_service(credentials_dict)

        file_metadata = {
            "name": final_filename,
            "parents": [user_folder_id],
        }

        buffer_memory = BytesIO()
        file_to_upload.save(buffer_memory)
        file_content = buffer_memory.getvalue()
        content_hash = hashlib.sha256(file_content).hexdigest()

        upload_key = hashlib.sha256(
            f"{final_filename}:{content_hash}".encode()
        ).hexdigest()

        # Check whether this exact file has already been uploaded.
        query = (
            f"'{user_folder_id}' in parents and "
            f"appProperties has {{ key='upload_key' and value='{upload_key}' }} and "
            "trashed = false"
        )

        existing_files = (
            service.files()
            .list(q=query, pageSize=1, fields="files(id,name)")
            .execute()
            .get("files", [])
        )

        if existing_files:
            print(f"File already uploaded: {final_filename}")
            return existing_files[0]["id"]

        # Store the identifier with the file in Google Drive.
        file_metadata = {
            "name": final_filename,
            "parents": [user_folder_id],
            "appProperties": {
                "upload_key": upload_key,
            },
        }

        buffer_memory.seek(0)

        media = MediaIoBaseUpload(
            buffer_memory, mimetype=file_to_upload.mimetype
        )

        file = (
            service.files()
            .create(
                body=file_metadata,
                media_body=media,
                fields="id,name",
            )
            .execute()
        )

        print(f'File ID: {file.get("id")}')
        return file.get("id")

    except HttpError as error:
        print(f"An error occurred: {error}")
        return None


def register_drive_routes(app):
    @app.route("/drive-setup", methods=["GET", "POST"])
    def drive_setup():
        if not DRIVE_SETUP_SECRET:
            return "Drive setup is not configured.", 503

        if request.method == "GET":
            return """
                <form method="POST">
                    <label>Drive setup secret:</label>
                    <input type="password" name="setup_secret" required>
                    <button type="submit">Connect Google Drive</button>
                </form>
            """

        if request.form.get("setup_secret") != DRIVE_SETUP_SECRET:
            return "Invalid setup secret.", 403

        flow = get_flow(scopes=DRIVE_SCOPES)

        auth_url, state = flow.authorization_url(
            access_type="offline",
            include_granted_scopes="false",
            prompt="consent",
        )

        session["drive_setup_state"] = state
        session["drive_setup_code_verifier"] = flow.code_verifier
        session["drive_setup_in_progress"] = True

        return redirect(auth_url)
   
    @app.route("/login")
    def login():
        next_url = request.args.get("next")

        if next_url and next_url.startswith("/") and not next_url.startswith("//"):
            session["post_login_redirect"] = next_url

        flow = get_flow(scopes=APPLICANT_SCOPES)

        auth_url, state = flow.authorization_url(
            access_type="offline",
            include_granted_scopes="false",
            prompt="consent",
        )

        session["state"] = state
        session["code_verifier"] = flow.code_verifier

        return redirect(auth_url)

    @app.route("/oauth2callback")
    def oauth2callback():

        # Handle one-time storage account authorization
        if session.get("drive_setup_in_progress"):
            state = session.get("drive_setup_state")
            code_verifier = session.get("drive_setup_code_verifier")

            if not state or not code_verifier:
                return "Missing Drive setup session data. Please try again.", 400

            flow = get_flow(
                scopes=DRIVE_SCOPES,
                state=state,
                code_verifier=code_verifier,
            )

            flow.fetch_token(authorization_response=request.url)

            save_drive_credentials(flow.credentials)

            folder_ids = initialize_drive_folders(
                credentials_to_dict(flow.credentials)
            )

            session.pop("drive_setup_in_progress", None)
            session.pop("drive_setup_state", None)
            session.pop("drive_setup_code_verifier", None)

            return (
                "Google Drive connected successfully! "
                f"Temporary folder ID: {folder_ids['temp']}. "
                f"Permanent folder ID: {folder_ids['permanent']}."
            )

        # Existing OAuth flow
        state = session.get("state")
        code_verifier = session.get("code_verifier")

        if not state or not code_verifier:
            return "Missing OAuth session data. Please log in again.", 400

        flow = get_flow(
            scopes=APPLICANT_SCOPES,
            state=state,
            code_verifier=code_verifier,
)

        flow.fetch_token(authorization_response=request.url)

        credentials = flow.credentials

        # Retrieve the applicant's Google account information
        google_service = build("oauth2", "v2", credentials=credentials)
        user_info = google_service.userinfo().get().execute()

        google_email = user_info.get("email")
        email_verified = user_info.get("verified_email", False)
        submitted_email = session.get("user_email")

        if not google_email or not email_verified:
            return "Could not verify your Google email. Please try again.", 403

        if not submitted_email:
            return "Applicant email is missing. Please restart the application.", 400

        if google_email.strip().lower() != submitted_email.strip().lower():
            return (
                "The Google account you signed into does not match "
                "the email entered on your application.",
                403,
            )

        session["user_email"] = google_email
        session["applicant_authenticated"] = True

        redirect_to = session.pop(
            "post_login_redirect", url_for("app_household")
        )

        return redirect(redirect_to)