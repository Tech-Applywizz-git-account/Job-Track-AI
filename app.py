from flask import Flask, render_template
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
import os.path
import base64
from google.auth.transport.requests import Request

app = Flask(__name__)

# Permission scope
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']

# Function to authenticate and get Gmail service
def get_gmail_service():
    creds = None
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            # OAuth flow
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_console()
        with open('token.json', 'w') as token:
            token.write(creds.to_json())
    service = build('gmail', 'v1', credentials=creds)
    return service

# Function to fetch email details
def get_emails():
    service = get_gmail_service()
    results = service.users().messages().list(userId='me', labelIds=['INBOX'], maxResults=10).execute()
    messages = results.get('messages', [])
    emails = []

    if not messages:
        return []

    for msg in messages:
        msg_id = msg['id']
        email = service.users().messages().get(userId='me', id=msg_id).execute()
        headers = email['payload']['headers']
        subject = next((h['value'] for h in headers if h['name'] == 'Subject'), "(No Subject)")
        snippet = email.get('snippet', "(No Snippet)")

        # Extracting the email body (Plain text or HTML)
        body_content = ""
        parts = email['payload'].get('parts', [])
        for part in parts:
            mime_type = part['mimeType']
            if mime_type == 'text/plain':
                body_content = part['body']['data']
                body_content = base64.urlsafe_b64decode(body_content).decode('utf-8')
                break
            elif mime_type == 'text/html':
                body_content = part['body']['data']
                body_content = base64.urlsafe_b64decode(body_content).decode('utf-8')

        emails.append({"subject": subject, "snippet": snippet, "body": body_content})

    return emails

# Flask route to render the emails on the dashboard
@app.route('/')
def index():
    emails = get_emails()  # Get emails from Gmail API
    return render_template('index.html', emails=emails)

if __name__ == '__main__':
    app.run(debug=True)
