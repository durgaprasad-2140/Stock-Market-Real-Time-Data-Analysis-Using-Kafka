import json
from kafka import KafkaConsumer
import boto3
from botocore.exceptions import ClientError
from decimal import Decimal


KAFKA_BROKER = "localhost:9092"
KAFKA_TOPIC = "stock_prices"


DYNAMODB_TABLE = "StockPrices"
dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(DYNAMODB_TABLE)


consumer = KafkaConsumer(
    KAFKA_TOPIC,
    bootstrap_servers=KAFKA_BROKER,
    auto_offset_reset='latest',
    value_deserializer=lambda m: json.loads(m.decode('utf-8'), parse_float=Decimal)
)

def store_in_dynamodb(stock_data):
    try:
        table.put_item(Item=stock_data)
        print(f"✅ Stored in DynamoDB: {stock_data}")
    except ClientError as e:
        print(f"❌ Error storing data: {e.response['Error']['Message']}")

def consume_stock_data():
    for message in consumer:
        stock_data = message.value
        store_in_dynamodb(stock_data)

if __name__ == "__main__":
    consume_stock_data()
