# Email_classifier
# 📧 Email Classifier & Smart Inbox System

An AI-powered email classification and management system built using **Machine Learning, IMAP integration, and spam filtering techniques**.

This project fetches real emails from Gmail, detects newsletters, auto-unsubscribe options, spam content, and intelligently classifies emails into structured folders.

---

## 🚀 Features

### 📥 Email Fetching (IMAP Integration)
- Connects securely to Gmail via IMAP
- Fetches latest N emails
- Extracts:
  - Sender
  - Subject
  - Body preview
  - Headers

---

### 🚫 Smart Spam Detection (3-Layer Protection)

1️⃣ **Rspamd Integration**  
- Uses Rspamd server scoring  
- Rejects emails with high spam score  

2️⃣ **Keyword-Based Spam Filtering**  
- Detects common spam patterns:
  - "win money"
  - "lottery"
  - "claim now"
  - "free gift"

3️⃣ **ML-Based Promotions Classification**
- Uses trained `joblib` model
- Vectorizes subject lines
- Classifies into:
  - `PROMOTIONS`
  - `HOME`

---

### 🔔 Newsletter & Unsubscribe Detection

- Detects `List-Unsubscribe` headers
- Extracts unsubscribe URLs
- Scans email body for unsubscribe links
- Supports:
  - HTTPS links
  - mailto links

If supported:
- Shows Unsubscribe button
- Attempts auto-unsubscribe via HTTP request

---

### ⛔ Block & Unsubscribe Management

Maintains:
- `blocklist.json`
- `unsubscribed.json`

Prevents:
- Showing blocked senders
- Reprocessing unsubscribed emails

---

### 🤖 System Email Detection

Detects automated/system emails:
- mailer-daemon@
- noreply@
- delivery failure
- SMTP errors
- security alerts

Classifies emails as:
- newsletter
- system
- personal

---

## 🧠 Classification Flow
#example output
📂 ALL
 - Big sale today only - 50% off!
 - Meeting reminder for tomorrow
 - Win money easily

📂 PROMOTIONS
 - Big sale today only - 50% off!

📂 HOME
 - Meeting reminder for tomorrow

📂 SPAM
 - Win money easily
