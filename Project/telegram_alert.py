import boto3
import requests
from datetime import datetime
import io

TELEGRAM_BOT_TOKEN = '7730043240:AAE8Xv7X3tJkGsZpEc8gevwz_XljE0gz8xI'
DYNAMODB_REGION = 'us-east-1'
DYNAMODB_TABLE = 'TelegramChatIDs'
S3_BUCKET = 'adp-project-stock-train-12345'
PREDICTIONS_FILE_KEY = 'predictions/predictions_of_reliancens.txt'


def read_predictions_from_s3(bucket_name, file_key):
    s3_client = boto3.client('s3', region_name=DYNAMODB_REGION)


    try:
        response = s3_client.get_object(Bucket=bucket_name, Key=file_key)
        file_content = response['Body'].read().decode('utf-8')
        line = file_content.strip()
        parts = line.split(',')


        if len(parts) == 5:
            stock_name, pred_time, day_pred, week_pred, month_pred = parts
        elif len(parts) == 4:
            stock_name, day_pred, week_pred, month_pred = parts
            pred_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        else:
            raise ValueError("Invalid format in predictions.txt")

        return stock_name, pred_time, float(day_pred), float(week_pred), float(month_pred)
    except Exception as e:
        raise ValueError(f"Failed to read predictions from S3: {e}")

def format_message(stock, pred_time, day, week, month):
    date, time = pred_time.split(" ")
    return f"""
📢 Stock Alert! 🚀
📊 Stock: {stock}
📈 Predicted Change: {((week - day) / day) * 100:.2f}% in the next week
📅 Date: {date}
⏰ Time: {time}
💰 Current Price: ₹{day:.2f}
📉 Predicted Price (Next Week): ₹{week:.2f}
📅 Predicted Price (Next Month): ₹{month:.2f}
🏛️ Exchange: NSE
⚡ Recommendation: {"Buy Now!" if week > day else "⚠️ Consider Selling" if week < day else "🟢 No major fluctuations detected."}
"""


def send_telegram_message(chat_id, message):
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {'chat_id': chat_id, 'text': message}
    requests.post(url, data=payload)


def get_chat_ids():
    dynamodb = boto3.resource('dynamodb', region_name=DYNAMODB_REGION)
    table = dynamodb.Table(DYNAMODB_TABLE)
    response = table.scan()
    return [item['ChatID'] for item in response['Items']]


def main():
    try:

        stock, pred_time, day, week, month = read_predictions_from_s3(S3_BUCKET, PREDICTIONS_FILE_KEY)


        message = format_message(stock, pred_time, day, week, month)


        chat_ids = get_chat_ids()


        for chat_id in chat_ids:
            send_telegram_message(chat_id, message)

        print("✅ Alerts sent to all Telegram users.")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()


