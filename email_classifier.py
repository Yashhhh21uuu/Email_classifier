import requests
from joblib import load

# Load ML model & vectorizer
promo_model = load("promo_model.joblib")
promo_vectorizer = load("promo_vectorizer.joblib")

# Rspamd server URL
RSPAMD_URL = "http://127.0.0.1:11333/checkv2"

# Basic spam keywords for extra check  
SPAM_KEYWORDS = [
    "win money", "lottery", "claim now", "prize", "credit card",
    "free gift", "earn $", "click here", "exclusive offer"
]

def rspamd_check(email_text):
    """Send email to Rspamd server and return (score, action)."""
    try:
        response = requests.post(RSPAMD_URL, data=email_text.encode("utf-8"))
        if response.status_code == 200:
            result = response.json()
            return result.get("score", 0), result.get("action", "no action")
        else:
            print(f"⚠️ Rspamd returned status: {response.status_code}")
            return 0, "no action"
    except requests.exceptions.RequestException as e:
        print(f"⚠️ Error connecting to Rspamd: {e}")
        return 0, "no action"

def classify_email(subject, body):
    """Classify email into SPAM / PROMOTIONS / HOME."""
    email_text = f"Subject: {subject}\n\n{body}"
    score, action = rspamd_check(email_text)

    # 1️⃣ Rspamd Spam Check (only reject if score is very high)
    if action == "reject" and score > 10:
        return "SPAM"

    # 2️⃣ Keyword-based Spam Check (extra layer)
    combined_text = f"{subject} {body}".lower()
    if any(word in combined_text for word in SPAM_KEYWORDS):
        return "SPAM"

    # 3️⃣ Promotions Classification using ML model
    subject_vec = promo_vectorizer.transform([subject])
    prediction = promo_model.predict(subject_vec)[0]
    return "PROMOTIONS" if prediction == "promotion" else "HOME"

# Sample emails for testing
emails = [
    {"subject": "Big sale today only - 50% off!", "body": "Don't miss this sale!"},
    {"subject": "Meeting reminder for tomorrow", "body": "Please join at 10AM."},
    {"subject": "Win money easily", "body": "You have won a lottery! Claim now!"},
]

# Folder structure
folders = {"ALL": [], "HOME": [], "PROMOTIONS": [], "SPAM": []}

# Classify and store emails
for email in emails:
    folder = classify_email(email["subject"], email["body"])
    folders["ALL"].append(email)
    folders[folder].append(email)

# Print results folder-wise
for folder, msgs in folders.items():
    print(f"\n📂 {folder}")
    for msg in msgs:
        print(f" - {msg['subject']}")

