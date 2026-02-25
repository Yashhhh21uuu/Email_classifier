import imaplib, email, json, os, re, requests

BLOCKLIST_FILE = "blocklist.json"
UNSUB_FILE = "unsubscribed.json"

def load_list(file):
    if not os.path.exists(file):
        return []
    with open(file, "r") as f:
        return json.load(f)

def save_list(file, data):
    with open(file, "w") as f:
        json.dump(data, f, indent=4)

def is_blocked(sender):
    return sender in load_list(BLOCKLIST_FILE)

def is_unsubscribed(sender):
    return sender in load_list(UNSUB_FILE)

def block_sender(sender):
    data = load_list(BLOCKLIST_FILE)
    if sender not in data:
        data.append(sender)
        save_list(BLOCKLIST_FILE, data)

def unsubscribe_sender(sender, unsubscribe_link=None):
    """
    Tries to auto-unsubscribe by calling the provided unsubscribe link.
    If successful, logs the sender in unsubscribed.json.
    Returns True if unsubscribe was successful, False otherwise.
    """
    if unsubscribe_link:
        try:
            # Some links may need GET, others POST — try GET first
            r = requests.get(unsubscribe_link, timeout=10)
            if r.status_code not in (200, 202):
                # fallback POST
                r = requests.post(unsubscribe_link, timeout=10)

            if r.status_code in (200, 202):
                # Save sender to unsub list
                data = load_list(UNSUB_FILE)
                if sender not in data:
                    data.append(sender)
                    save_list(UNSUB_FILE, data)
                return True
        except Exception as e:
            print(f"Error unsubscribing from {sender}: {e}")
            return False

    # No link, cannot unsubscribe automatically
    return False

def find_unsubscribe_info(email_data):
    """
    Check email headers/body for unsubscribe info.
    Returns (unsubscribe_supported, unsubscribe_link)
    """
    headers = email_data.get("headers", {})

    # Check List-Unsubscribe header first
    list_unsub = headers.get("List-Unsubscribe")
    if list_unsub:
        # Extract URL from header (can be mailto: or https://)
        urls = re.findall(r"<(https?://[^>]+)>", list_unsub)
        if urls:
            return True, urls[0]
        # Also check for mailto links
        mailto = re.findall(r"<mailto:([^>]+)>", list_unsub)
        if mailto:
            return True, f"mailto:{mailto[0]}"

    # Check for common unsubscribe headers
    for header_name in ["List-Unsubscribe-Post", "Precedence", "X-Unsubscribe"]:
        if headers.get(header_name):
            return True, None  # Supports unsubscribe but no direct link

    # Fallback: look in email body for unsubscribe links
    body = email_data.get("body", "")
    unsubscribe_patterns = [
        r"https?://[^\"'<>\s]*(unsubscribe|optout|opt-out|remove|subscription)[^\"'<>\s]*",
        r"unsubscribe[^\"'<>\s]*https?://[^\"'<>\s]+",
    ]
    
    for pattern in unsubscribe_patterns:
        match = re.search(pattern, body, re.IGNORECASE)
        if match:
            link = match.group(0)
            # Extract just the URL if it's embedded in text
            url_match = re.search(r"(https?://[^\"'<>\s]+)", link)
            if url_match:
                return True, url_match.group(1)
            return True, link

    return False, None

def can_unsubscribe(email_data):
    """
    Check if an email can be unsubscribed from.
    Returns True if unsubscribe is possible, False otherwise.
    """
    has_unsubscribe, _ = find_unsubscribe_info(email_data)
    return has_unsubscribe

def fetch_emails(user_email, password, max_emails=10):
    """Fetch latest emails from Gmail inbox with headers and partial body"""
    emails = []
    try:
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(user_email, password)
        mail.select("inbox")

        result, data = mail.search(None, "ALL")
        if result != "OK":
            return []

        mail_ids = data[0].split()
        latest_ids = mail_ids[-max_emails:]  # last N emails

        for i in latest_ids[::-1]:  # newest first
            result, data = mail.fetch(i, "(RFC822)")
            if result != "OK":
                continue

            msg = email.message_from_bytes(data[0][1])
            sender = email.utils.parseaddr(msg["From"])[1]
            subject = msg.get("Subject", "")
            headers = dict(msg.items())  # store all headers
            body = ""

            if msg.is_multipart():
                for part in msg.walk():
                    if part.get_content_type() == "text/plain":
                        try:
                            body = part.get_payload(decode=True).decode(errors="ignore")
                        except:
                            body = ""
                        break
            else:
                try:
                    body = msg.get_payload(decode=True).decode(errors="ignore")
                except:
                    body = ""

            if not (is_blocked(sender) or is_unsubscribed(sender)):
                # Check if this email can be unsubscribed from
                email_info = {
                    "sender": sender,
                    "subject": subject,
                    "body": body[:500],  # More content for better pattern matching
                    "headers": headers
                }
                
                can_unsub = can_unsubscribe(email_info)
                unsubscribe_supported, unsubscribe_link = find_unsubscribe_info(email_info)
                
                emails.append({
                    "sender": sender,
                    "subject": subject,
                    "body_preview": body[:200],  # preview only
                    "headers": headers,
                    "can_unsubscribe": can_unsub,
                    "unsubscribe_link": unsubscribe_link,
                    "is_newsletter": can_unsub,  # Likely a newsletter if it can be unsubscribed
                    "is_system_email": is_system_email(sender, subject, body)
                })

        mail.logout()
    except Exception as e:
        print("Error fetching emails:", e)

    return emails

def is_system_email(sender, subject, body):
    """
    Detect if an email is a system/automated message.
    System emails typically don't have unsubscribe options.
    """
    system_indicators = [
        # Common system senders
        r"mailer-daemon@|noreply@|no-reply@|donotreply@",
        r"bounce@|notification@|alert@",
        # Common system email subjects
        r"delivery failure|undeliverable|returned mail|mail delivery",
        r"error|alert|notification|security",
        # Common system email content
        r"SMTP|IMAP|delivery failed|permanent error|access denied"
    ]
    
    combined_text = f"{sender} {subject} {body}".lower()
    
    for pattern in system_indicators:
        if re.search(pattern, combined_text, re.IGNORECASE):
            return True
    
    return False

# Example usage and UI integration
def get_email_display_data(emails):
    """Prepare email data for UI display with button visibility"""
    display_emails = []
    
    for email_data in emails:
        display_email = {
            "sender": email_data["sender"],
            "subject": email_data["subject"],
            "body_preview": email_data["body_preview"],
            "show_unsubscribe_button": email_data["can_unsubscribe"],
            "show_block_button": True,  # Always show block button
            "unsubscribe_link": email_data["unsubscribe_link"],
            "email_type": "newsletter" if email_data["can_unsubscribe"] else 
                         "system" if email_data["is_system_email"] else "personal"
        }
        display_emails.append(display_email)
    
    return display_emails

# Frontend integration example
def generate_email_html(emails):
    """Generate HTML with conditional unsubscribe buttons"""
    html_emails = []
    
    for email_data in emails:
        buttons_html = ""
        
        # Always show block button
        buttons_html += f'<button class="block-btn" onclick="blockSender(\'{email_data["sender"]}\')">Block Sender</button>'
        
        # Only show unsubscribe button if supported
        if email_data["show_unsubscribe_button"]:
            buttons_html += f'<button class="unsubscribe-btn" onclick="unsubscribeFrom(\'{email_data["sender"]}\', \'{email_data.get("unsubscribe_link", "")}\')">Unsubscribe</button>'
        
        email_html = f"""
        <div class="email-item" data-type="{email_data['email_type']}">
            <div class="email-header">
                <strong>From:</strong> {email_data['sender']}<br>
                <strong>Subject:</strong> {email_data['subject']}
            </div>
            <div class="email-preview">
                {email_data['body_preview']}...
            </div>
            <div class="email-actions">
                {buttons_html}
            </div>
        </div>
        """
        html_emails.append(email_html)
    
    return "\n".join(html_emails)

# Test the functionality
if __name__ == "__main__":
    # Example test
    test_emails = fetch_emails("yyour gmail id@gmail.com", "your gmail app password", 5)
    display_data = get_email_display_data(test_emails)
    
    for email_display in display_data:
        print(f"From: {email_display['sender']}")
        print(f"Subject: {email_display['subject']}")
        print(f"Show Unsubscribe: {email_display['show_unsubscribe_button']}")
        print(f"Email Type: {email_display['email_type']}")
        print("---")