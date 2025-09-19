import json
import urllib.request

BOT_TOKEN = "8381966728:AAGB6cba6Sh-Cb4fs29yOc-RnvpszPxApg0"  # এখানে আপনার টোকেন বসান
API_URL = f"https://api.telegram.org/bot{BOT_TOKEN}/"

user_data = {}


def send_message(chat_id, text, buttons=None):
    url = API_URL + "sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "Markdown"
    }
    if buttons:
        payload["reply_markup"] = json.dumps({"inline_keyboard": buttons})

    data = json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    req = urllib.request.Request(url, data=data, headers=headers)
    urllib.request.urlopen(req)


def create_email():
    url = "https://api.internal.temp-mail.io/api/v3/email/new"
    data = json.dumps({"min_name_length": 10, "max_name_length": 10}).encode("utf-8")
    headers = {"Content-Type": "application/json", "accept": "application/json"}
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req) as res:
        r = json.loads(res.read())
        return r["email"], r["token"]


def get_inbox(email):
    url = f"https://api.internal.temp-mail.io/api/v3/email/{email}/messages"
    headers = {"accept": "application/json"}
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req) as res:
        return json.loads(res.read())


def handle_message(chat_id, text):
    if text == "/start":
        buttons = [
            [{"text": "📧 Generate Email", "callback_data": "generate"}],
            [{"text": "📬 Inbox", "callback_data": "inbox"}],
            [{"text": "🗑 Delete Email", "callback_data": "delete"}],
            [{"text": "📊 Statistics", "callback_data": "statistics"}]
        ]
        send_message(chat_id, "👋 Welcome to *Temp Mail Bot*\n\nChoose an option:", buttons)


def handle_callback(chat_id, data):
    user = user_data.get(chat_id)

    if data == "generate":
        email, token = create_email()
        user_data[chat_id] = {"email": email, "token": token}
        send_message(chat_id, f"📧 Your email:\n`{email}`")

    elif data == "inbox":
        if not user:
            send_message(chat_id, "❌ First use Generate Email")
        else:
            inbox = get_inbox(user["email"])
            if inbox:
                for msg in inbox:
                    sender = msg.get("from", "Unknown")
                    subject = msg.get("subject", "No Subject")
                    body = msg.get("body_text", "[No Body]")
                    message_text = f"📨 From: {sender}\n📌 Subject: {subject}\n💬 Message:\n{body[:1000]}"
                    send_message(chat_id, message_text)
            else:
                send_message(chat_id, "📭 Inbox is empty.")

    elif data == "delete":
        if chat_id in user_data:
            del user_data[chat_id]
            send_message(chat_id, "🗑 Email deleted.")
        else:
            send_message(chat_id, "❌ No email to delete.")

    elif data == "statistics":
        total = len(user_data)
        send_message(chat_id, f"📊 Total Emails Generated: {total}")


def handler(event, context):
    try:
        body = json.loads(event["body"])

        if "message" in body:
            chat_id = body["message"]["chat"]["id"]
            text = body["message"].get("text", "")
            handle_message(chat_id, text)

        elif "callback_query" in body:
            chat_id = body["callback_query"]["message"]["chat"]["id"]
            data = body["callback_query"]["data"]
            handle_callback(chat_id, data)

        return {"statusCode": 200, "body": json.dumps({"ok": True})}

    except Exception as e:
        return {"statusCode": 500, "body": str(e)}