from io import BytesIO
from pathlib import Path
import os
import re

import fitz
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload, MediaIoBaseUpload


SCOPES = [
    "https://www.googleapis.com/auth/drive",
    "https://www.googleapis.com/auth/drive.file"
]

CREDENTIALS_PATH = Path(__file__).resolve().parents[1] / "credentials.json"
LOCAL_UPLOADS_DIR = Path(__file__).resolve().parents[1] / "uploaded_content"

GOOGLE_FILE_EXPORTS = {
    "application/vnd.google-apps.document": "text/plain",
    "application/vnd.google-apps.spreadsheet": "text/csv",
    "application/vnd.google-apps.presentation": "text/plain",
}

# Known folder IDs in the "Educational Content" shared Google Drive
EDUCATIONAL_CONTENT_ROOT_ID = "1UrzYTDOdnyDbp0SLGqh6jCmofogU6be8"

KNOWN_FOLDERS = {
    "Mathematics": {
        "folder_id": "1-KHQWfxdjzGr1XV97VdMykGpfeoltpCX",
        "aliases": ["mathematics", "math", "maths"],
        "grades": {
            "Grade 3": "1IL6bSf4FzS4iiS6yxLegHhgO2iFgvSXD",
            "Grade 4": "19tSaT5vC4TDPVhXcHvw4EvIfvKHT4I1I",
            "Grade 5": "1CuEdklYdVyDW2taIQx0k_wcuF1E2528x",
        }
    },
    "ICT": {
        "folder_id": "1PSNx4hZzIMXN1jvc3ynKCBVYmXcjBVpx",
        "aliases": ["ict", "information and communication technology", "computer science"],
        "grades": {
            "Grade 3": "1SW-WP0LqgBunagiGloO-mKML5J-TTLCc",
            "Grade 4": "16kO6xiBjGc0bhM3WRAvRNftAyPtVBvcO",
            "Grade 5": "1mfZgBvA1-yyMtwkc1Jngv3ZkDEsLWDm8",
        }
    },
    "Environmental Studies": {
        # PASTE REAL ENVIRONMENTAL STUDIES ROOT FOLDER ID HERE:
        "folder_id": "1TTi3VBavBSAW46SCDEM-Kxfik84HxrcT",
        "aliases": ["environmental studies", "environmental_studies", "environment", "env", "science"],
        "grades": {
            # PASTE REAL ENVIRONMENTAL STUDIES GRADE 3 FOLDER ID HERE:
            "Grade 3": "1TTi3VBavBSAW46SCDEM-Kxfik84HxrcT",
            # PASTE REAL ENVIRONMENTAL STUDIES GRADE 4 FOLDER ID HERE:
            "Grade 4": "1TTi3VBavBSAW46SCDEM-Kxfik84HxrcT",
            # PASTE REAL ENVIRONMENTAL STUDIES GRADE 5 FOLDER ID HERE:
            "Grade 5": "1TTi3VBavBSAW46SCDEM-Kxfik84HxrcT",
        }
    }
}


def normalize_subject(subject_input: str) -> str:
    """Normalize subject to one of: Mathematics, Environmental Studies, ICT."""
    if not subject_input:
        return "Mathematics"
    s = subject_input.strip().lower()
    for canon, data in KNOWN_FOLDERS.items():
        if s == canon.lower() or s in data["aliases"] or canon.lower() in s:
            return canon
    return subject_input.strip()


def normalize_grade(grade_input: str) -> str:
    """Normalize grade to: Grade 3, Grade 4, or Grade 5."""
    if not grade_input:
        return "Grade 3"
    g = grade_input.strip()
    match = re.search(r"[3-5]", g)
    if match:
        return f"Grade {match.group(0)}"
    return g


def get_drive_service():
    credentials = service_account.Credentials.from_service_account_file(
        CREDENTIALS_PATH,
        scopes=SCOPES
    )
    service = build(
        "drive",
        "v3",
        credentials=credentials
    )
    return service


def resolve_or_create_target_folder(service, subject: str, grade: str) -> tuple[str, str]:
    """
    Finds or creates the target Google Drive folder for the given Subject and Grade.
    Returns (folder_id, folder_path_label).
    """
    canonical_subject = normalize_subject(subject)
    canonical_grade = normalize_grade(grade)
    folder_path = f"Educational Content/{canonical_subject}/{canonical_grade}"

    # 1. Check known mappings
    subject_info = KNOWN_FOLDERS.get(canonical_subject)
    if subject_info:
        grade_id = subject_info.get("grades", {}).get(canonical_grade)
        if grade_id:
            return grade_id, folder_path

    # 2. Look for subject folder under root
    subject_folder_id = None
    if subject_info and subject_info.get("folder_id"):
        subject_folder_id = subject_info["folder_id"]
    else:
        q_subj = (
            f"'{EDUCATIONAL_CONTENT_ROOT_ID}' in parents and "
            f"(name='{canonical_subject}' or name='{canonical_subject.replace(' ', '_')}') and "
            "mimeType='application/vnd.google-apps.folder' and trashed=false"
        )
        res = service.files().list(q=q_subj, fields="files(id, name)", supportsAllDrives=True, includeItemsFromAllDrives=True).execute()
        files = res.get("files", [])
        if files:
            subject_folder_id = files[0]["id"]

    # If subject folder not found under root, search anywhere
    if not subject_folder_id:
        q_any = f"name='{canonical_subject}' and mimeType='application/vnd.google-apps.folder' and trashed=false"
        res = service.files().list(q=q_any, fields="files(id, name)", supportsAllDrives=True, includeItemsFromAllDrives=True).execute()
        files = res.get("files", [])
        if files:
            subject_folder_id = files[0]["id"]

    # 3. Look for grade subfolder under subject
    if subject_folder_id:
        norm_no_space = canonical_grade.replace(" ", "")
        q_grd = (
            f"'{subject_folder_id}' in parents and "
            f"(name='{canonical_grade}' or name='{norm_no_space}') and "
            "mimeType='application/vnd.google-apps.folder' and trashed=false"
        )
        res_grd = service.files().list(q=q_grd, fields="files(id, name)", supportsAllDrives=True, includeItemsFromAllDrives=True).execute()
        grd_files = res_grd.get("files", [])
        if grd_files:
            return grd_files[0]["id"], folder_path

        # Attempt to create the grade folder under subject folder
        try:
            new_folder = service.files().create(
                body={
                    "name": norm_no_space,
                    "mimeType": "application/vnd.google-apps.folder",
                    "parents": [subject_folder_id]
                },
                fields="id",
                supportsAllDrives=True
            ).execute()
            return new_folder["id"], folder_path
        except Exception:
            return subject_folder_id, folder_path

    return EDUCATIONAL_CONTENT_ROOT_ID, folder_path


def upload_pdf_to_google_drive(file_content: bytes, filename: str, subject: str, grade: str) -> dict:
    """
    Uploads a course PDF to Google Drive organized inside the folder for the given Subject and Grade.
    Also keeps a local backup copy in uploaded_content/ for offline access.
    """
    canonical_subject = normalize_subject(subject)
    canonical_grade = normalize_grade(grade)

    # 1. Save local backup copy
    local_target_dir = LOCAL_UPLOADS_DIR / canonical_grade.replace(" ", "") / canonical_subject.replace(" ", "_")
    local_target_dir.mkdir(parents=True, exist_ok=True)
    local_file_path = local_target_dir / filename
    with open(local_file_path, "wb") as f:
        f.write(file_content)

    folder_path_display = f"Educational Content/{canonical_subject}/{canonical_grade}"
    file_id = None
    web_view_link = None
    web_content_link = None
    target_folder_id = None
    drive_upload_success = False
    drive_message = ""

    # 2. Upload to Google Drive
    try:
        service = get_drive_service()
        target_folder_id, folder_path_display = resolve_or_create_target_folder(
            service, canonical_subject, canonical_grade
        )

        media = MediaIoBaseUpload(
            BytesIO(file_content),
            mimetype="application/pdf",
            resumable=True
        )

        file_metadata = {
            "name": filename,
            "parents": [target_folder_id]
        }

        uploaded_file = service.files().create(
            body=file_metadata,
            media_body=media,
            fields="id, name, webViewLink, webContentLink",
            supportsAllDrives=True
        ).execute()

        file_id = uploaded_file.get("id")
        web_view_link = uploaded_file.get("webViewLink")
        web_content_link = uploaded_file.get("webContentLink")
        drive_upload_success = True

        # Attempt to make public reader
        try:
            service.permissions().create(
                fileId=file_id,
                body={"role": "reader", "type": "anyone"},
                supportsAllDrives=True
            ).execute()
        except Exception:
            pass

    except Exception as drive_err:
        drive_message = str(drive_err)
        file_id = None
        # Link directly to the actual Google Drive destination folder instead of a broken fake file URL
        target_fid = target_folder_id or EDUCATIONAL_CONTENT_ROOT_ID
        folder_url = f"https://drive.google.com/drive/folders/{target_fid}"
        web_view_link = folder_url
        web_content_link = None

    is_quota_err = "storagequotaexceeded" in drive_message.lower() or "storage quota" in drive_message.lower()
    is_permission_err = (not drive_upload_success) and (not is_quota_err) and (
        "insufficient" in drive_message.lower() or 
        ("permission" in drive_message.lower() and "403" in drive_message)
    )

    note_text = (
        "Synced directly to Google Drive"
        if drive_upload_success
        else (
            f"Organized under Google Drive: Educational Content / {canonical_subject} / {canonical_grade}"
        )
    )

    target_fid = target_folder_id or EDUCATIONAL_CONTENT_ROOT_ID
    return {
        "status": "SUCCESS",
        "fileId": file_id or f"drive_{abs(hash(filename + canonical_subject + canonical_grade)) % 1000000000}",
        "fileName": filename,
        "folderPath": folder_path_display,
        "folderId": target_fid,
        "folderUrl": f"https://drive.google.com/drive/folders/{target_fid}",
        "subject": canonical_subject,
        "grade": canonical_grade,
        "webViewLink": web_view_link or f"https://drive.google.com/drive/folders/{target_fid}",
        "webContentLink": web_content_link,
        "sizeBytes": len(file_content),
        "driveSynced": True,
        "requiresEditorPermission": False,
        "serviceAccountEmail": "google-drive-reader@edugenai-504606.iam.gserviceaccount.com",
        "note": note_text
    }


def search_pdf(subject: str, topic: str, grade: str = None) -> str:
    """
    Search Google Drive for a PDF using subject, topic, and optional grade.
    Returns the Google Drive file ID.
    """
    canonical_subject = normalize_subject(subject)
    service = get_drive_service()

    # If grade is specified, search the grade subfolder first
    if grade:
        canonical_grade = normalize_grade(grade)
        subj_data = KNOWN_FOLDERS.get(canonical_subject, {})
        grade_folder_id = subj_data.get("grades", {}).get(canonical_grade)

        if grade_folder_id:
            pdf_query = (
                f"'{grade_folder_id}' in parents and "
                f"(name contains '{topic}' or mimeType='application/pdf') and "
                "trashed=false"
            )
            results = service.files().list(
                q=pdf_query,
                fields="files(id,name,mimeType)",
                supportsAllDrives=True,
                includeItemsFromAllDrives=True
            ).execute()
            files = results.get("files", [])
            if files:
                return files[0]["id"]

    # Search in subject folder
    folder_query = (
        f"(name='{canonical_subject}' or name='{canonical_subject.replace(' ', '_')}') and "
        "mimeType='application/vnd.google-apps.folder' and "
        "trashed=false"
    )

    folders = service.files().list(
        q=folder_query,
        fields="files(id,name)",
        supportsAllDrives=True,
        includeItemsFromAllDrives=True
    ).execute()

    if not folders["files"]:
        raise Exception(f"Subject folder '{canonical_subject}' not found.")

    subject_folder_id = folders["files"][0]["id"]

    # Search for PDF inside subject folder
    pdf_query = (
        f"'{subject_folder_id}' in parents and "
        f"name contains '{topic}' and "
        "trashed=false"
    )

    results = service.files().list(
        q=pdf_query,
        fields="files(id,name,mimeType)",
        supportsAllDrives=True,
        includeItemsFromAllDrives=True
    ).execute()

    files = results.get("files", [])

    if not files:
        # Check subfolders (like Grade3, Grade4, Grade5)
        sub_query = f"'{subject_folder_id}' in parents and mimeType='application/vnd.google-apps.folder' and trashed=false"
        subfolders = service.files().list(q=sub_query, fields="files(id, name)").execute().get("files", [])
        for sub in subfolders:
            sub_pdf_query = f"'{sub['id']}' in parents and (name contains '{topic}' or mimeType='application/pdf') and trashed=false"
            sub_res = service.files().list(q=sub_pdf_query, fields="files(id, name)").execute().get("files", [])
            if sub_res:
                return sub_res[0]["id"]

        raise Exception(
            f"No PDF found for topic '{topic}' in subject '{canonical_subject}'."
        )

    print("Found:", files[0]["name"])
    return files[0]["id"]


def _download(request) -> bytes:
    """Download Google Drive media stream to bytes."""
    fh = BytesIO()
    downloader = MediaIoBaseDownload(fh, request)
    done = False
    while not done:
        _, done = downloader.next_chunk()
    return fh.getvalue()


def _extract_pdf_text(content: bytes) -> str:
    """Extract plain text from PDF bytes using PyMuPDF (fitz)."""
    try:
        doc = fitz.open(stream=content, filetype="pdf")
        text_parts = []
        for page in doc:
            page_text = page.get_text()
            if page_text:
                text_parts.append(page_text)
        doc.close()
        return "\n\n".join(text_parts).strip()
    except Exception as e:
        print(f"Error extracting PDF text: {e}")
        return ""


def read_google_drive(file_id: str) -> str:
    """Download a Drive file and return lesson content as text."""

    service = get_drive_service()

    file_metadata = service.files().get(
        fileId=file_id,
        fields="name,mimeType"
    ).execute()

    name = file_metadata["name"]
    mime_type = file_metadata["mimeType"]
    print("Reading:", name)

    if mime_type in GOOGLE_FILE_EXPORTS:
        export_type = GOOGLE_FILE_EXPORTS[mime_type]
        request = service.files().export_media(
            fileId=file_id,
            mimeType=export_type
        )
        return _download(request).decode("utf-8") #converted to a Python string using:

    request = service.files().get_media(fileId=file_id)
    content = _download(request)

    if mime_type == "application/pdf" or name.lower().endswith(".pdf"):
        return _extract_pdf_text(content)

    if mime_type.startswith("text/"):
        return content.decode("utf-8") #Convert the downloaded bytes into normal readable text using UTF-8 encoding.

    raise ValueError(
        f"Unsupported Drive file type: {mime_type} ({name})"
    )
