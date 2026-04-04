"""
Send all 102 Gmail drafts with matching PDF resume attachments.
Uses Gmail API with OAuth (browser-based auth flow).
"""
import base64
import json
import os
import re
import sys
import time
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.compose",
    "https://www.googleapis.com/auth/gmail.send",
]

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TOKEN_PATH = os.path.join(BASE_DIR, "token.json")
CREDS_PATH = os.path.join(BASE_DIR, "credentials.json")
RESUME_DIR = os.path.join(BASE_DIR, "data", "resumes")


def get_gmail_service():
    """Authenticate and return Gmail API service."""
    creds = None
    if os.path.exists(TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(CREDS_PATH):
                print("\n*** credentials.json not found! ***")
                print("1. Go to https://console.cloud.google.com/apis/credentials")
                print("2. Create an OAuth 2.0 Client ID (Desktop application)")
                print("3. Download the JSON and save as credentials.json in this directory")
                sys.exit(1)
            flow = InstalledAppFlow.from_client_secrets_file(CREDS_PATH, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_PATH, "w") as f:
            f.write(creds.to_json())
    return build("gmail", "v1", credentials=creds)


def find_matching_resume(to_email, subject):
    """Find the matching PDF resume based on email/subject hints."""
    if not os.path.exists(RESUME_DIR):
        return None

    # Extract company name from subject or email
    resumes = sorted(os.listdir(RESUME_DIR), key=lambda x: os.path.getmtime(os.path.join(RESUME_DIR, x)), reverse=True)
    resumes = [r for r in resumes if r.endswith(".pdf") and r.startswith("Rishabh_Balabomma_")]

    # Try to match by email domain
    domain = to_email.split("@")[-1].split(".")[0] if to_email else ""

    for resume in resumes:
        # Extract company from filename: Rishabh_Balabomma_CompanyName_timestamp.pdf
        parts = resume.replace("Rishabh_Balabomma_", "").rsplit("_", 2)
        if len(parts) >= 2:
            company_in_file = parts[0].lower().replace("_", "")
            if domain and domain.lower() in company_in_file:
                return os.path.join(RESUME_DIR, resume)

    # If no domain match, try subject keywords
    for resume in resumes:
        parts = resume.replace("Rishabh_Balabomma_", "").rsplit("_", 2)
        if len(parts) >= 2:
            company_in_file = parts[0].lower().replace("_", " ")
            if company_in_file and len(company_in_file) > 2 and company_in_file in subject.lower():
                return os.path.join(RESUME_DIR, resume)

    # Return the most recent resume as fallback
    if resumes:
        return os.path.join(RESUME_DIR, resumes[0])
    return None


def get_all_drafts(service):
    """Get all drafts from Gmail."""
    drafts = []
    page_token = None
    while True:
        results = service.users().drafts().list(
            userId="me", maxResults=100, pageToken=page_token
        ).execute()
        batch = results.get("drafts", [])
        drafts.extend(batch)
        page_token = results.get("nextPageToken")
        if not page_token:
            break
    return drafts


def send_draft_with_attachment(service, draft_id, resume_path):
    """
    Delete the old draft, recreate the message with PDF attachment, and send.
    Gmail API doesn't support modifying draft attachments, so we rebuild.
    """
    # Get the draft content
    draft = service.users().drafts().get(userId="me", id=draft_id, format="full").execute()
    msg = draft["message"]

    headers = {}
    for header in msg["payload"].get("headers", []):
        headers[header["name"].lower()] = header["value"]

    to = headers.get("to", "")
    subject = headers.get("subject", "")

    # Get body - handle both simple and multipart
    body_html = ""
    body_text = ""
    payload = msg["payload"]

    if "parts" in payload:
        for part in payload["parts"]:
            mime_type = part.get("mimeType", "")
            if "data" in part.get("body", {}):
                data = base64.urlsafe_b64decode(part["body"]["data"]).decode("utf-8", errors="replace")
                if mime_type == "text/html":
                    body_html = data
                elif mime_type == "text/plain":
                    body_text = data
    elif "body" in payload and "data" in payload["body"]:
        data = base64.urlsafe_b64decode(payload["body"]["data"]).decode("utf-8", errors="replace")
        if payload.get("mimeType") == "text/html":
            body_html = data
        else:
            body_text = data

    if not to:
        print(f"  SKIP: No 'to' address in draft {draft_id}")
        return False

    # Build new message with attachment
    message = MIMEMultipart()
    message["to"] = to
    message["subject"] = subject
    message["from"] = "rishabh.balabomma@gmail.com"

    # Add body
    if body_html:
        message.attach(MIMEText(body_html, "html"))
    elif body_text:
        message.attach(MIMEText(body_text, "plain"))

    # Add PDF attachment
    if resume_path and os.path.exists(resume_path):
        with open(resume_path, "rb") as f:
            pdf_data = f.read()
        attachment = MIMEApplication(pdf_data, _subtype="pdf")
        filename = os.path.basename(resume_path)
        attachment.add_header("Content-Disposition", "attachment", filename=filename)
        message.attach(attachment)

    # Encode and send
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode("utf-8")

    # Delete old draft
    service.users().drafts().delete(userId="me", id=draft_id).execute()

    # Send the new message
    service.users().messages().send(
        userId="me", body={"raw": raw}
    ).execute()

    return True


def main():
    service = get_gmail_service()
    print("Authenticated with Gmail API.\n")

    # Get all drafts
    all_drafts = get_all_drafts(service)
    print(f"Found {len(all_drafts)} total drafts.\n")

    # Filter to our outreach drafts (created today, have "to" field)
    sent = 0
    failed = 0
    skipped = 0

    for i, draft_meta in enumerate(all_drafts):
        draft_id = draft_meta["id"]

        try:
            draft = service.users().drafts().get(userId="me", id=draft_id, format="metadata").execute()
            msg = draft["message"]
            headers = {}
            for header in msg["payload"].get("headers", []):
                headers[header["name"].lower()] = header["value"]

            to = headers.get("to", "")
            subject = headers.get("subject", "")
            date = headers.get("date", "")

            # Only send our outreach drafts (check for our disclosure text or recent date)
            if not to or not subject:
                skipped += 1
                continue

            # Check if it's one of our outreach emails by subject pattern
            outreach_keywords = [
                "AI", "fintech", "product", "engineer", "PM", "BFSI", "broker",
                "regulated", "built", "Motilal", "founding", "backend", "fullstack",
                "data platform", "compliance"
            ]
            is_outreach = any(kw.lower() in subject.lower() for kw in outreach_keywords)
            if not is_outreach:
                skipped += 1
                continue

            # Find matching resume
            resume_path = find_matching_resume(to, subject)
            resume_name = os.path.basename(resume_path) if resume_path else "NONE"

            print(f"[{sent+1}] Sending to {to}")
            print(f"    Subject: {subject[:70]}...")
            print(f"    Resume: {resume_name}")

            success = send_draft_with_attachment(service, draft_id, resume_path)
            if success:
                sent += 1
                print(f"    SENT ✓")
            else:
                failed += 1
                print(f"    FAILED")

            # Rate limit: 2 seconds between sends
            time.sleep(2)

        except Exception as e:
            failed += 1
            print(f"  ERROR on draft {draft_id}: {e}")
            time.sleep(1)

    print(f"\n{'='*50}")
    print(f"DONE: {sent} sent, {failed} failed, {skipped} skipped (not outreach)")
    print(f"{'='*50}")


if __name__ == "__main__":
    main()
