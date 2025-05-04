import time
import requests
import logging
import boto3
from botocore.exceptions import ClientError

BOT_TOKEN = "7730043240:AAE8Xv7X3tJkGsZpEc8gevwz_XljE0gz8xI"
AWS_REGION = "us-east-1"
DYNAMODB_TABLE = "TelegramChatIDs"
BASE_URL = f"https://api.telegram.org/bot{BOT_TOKEN}"
logging.basicConfig(level=logging.INFO)
dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)
table = dynamodb.Table(DYNAMODB_TABLE)

def add_chat_id(chat_id):
    try:
        table.put_item(Item={"ChatID": str(chat_id)})
        logging.info(f"Added ChatID to DynamoDB: {chat_id}")
    except ClientError as e:
        logging.error(f"Error adding ChatID to DynamoDB: {e.response['Error']['Message']}")

def remove_chat_id(chat_id):
    try:
        table.delete_item(Key={"ChatID": str(chat_id)})
        logging.info(f"Removed ChatID from DynamoDB: {chat_id}")
    except ClientError as e:
        logging.error(f"Error removing ChatID from DynamoDB: {e.response['Error']['Message']}")

def is_chat_id_exists(chat_id):
    try:
        response = table.get_item(Key={"ChatID": str(chat_id)})
        return "Item" in response
    except ClientError as e:
        logging.error(f"Error checking ChatID in DynamoDB: {e.response['Error']['Message']}")
        return False

def get_all_chat_ids():
    try:
        response = table.scan()
        return [item["ChatID"] for item in response.get("Items", [])]
    except ClientError as e:
        logging.error(f"Error retrieving chat IDs from DynamoDB: {e.response['Error']['Message']}")
        return []

def send_telegram_alert(message):
    chat_ids = get_all_chat_ids()
    for chat_id in chat_ids:
        try:
            payload = {"chat_id": chat_id, "text": message}
            response = requests.post(f"{BASE_URL}/sendMessage", data=payload)
            if response.status_code != 200:
                logging.error(f"Failed to send Telegram alert to {chat_id}: {response.text}")
        except Exception as e:
            logging.error(f"Exception sending alert to {chat_id}: {str(e)}")

def poll_new_chats():
    last_update_id = None

    while True:
        try:
            url = f"{BASE_URL}/getUpdates"
            if last_update_id:
                url += f"?offset={last_update_id + 1}"

            response = requests.get(url)
            if response.status_code == 200:
                data = response.json()
                for result in data.get("result", []):
                    last_update_id = result["update_id"]
                    message = result.get("message")
                    if not message:
                        continue

                    chat_id = str(message["chat"]["id"])
                    text = message.get("text", "")

                    if text == "/start":
                        if not is_chat_id_exists(chat_id):
                            add_chat_id(chat_id)
                        welcome = (
                            "👋 Welcome! You’ll now receive stock prediction alerts.\n"
                            "Send /stop to unsubscribe anytime."
                        )
                        requests.post(f"{BASE_URL}/sendMessage", data={"chat_id": chat_id, "text": welcome})

                    elif text == "/stop":
                        if is_chat_id_exists(chat_id):
                            remove_chat_id(chat_id)
                            requests.post(f"{BASE_URL}/sendMessage", data={
                                "chat_id": chat_id,
                                "text": "❌ You’ve been unsubscribed from stock alerts."
                            })
                        else:
                            requests.post(f"{BASE_URL}/sendMessage", data={
                                "chat_id": chat_id,
                                "text": "You were not subscribed."
                            })

        except Exception as e:
            logging.error(f"Error polling new chats: {str(e)}")

        time.sleep(5)


if __name__ == "__main__":
    poll_new_chats()
