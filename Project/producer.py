import json
import time
import datetime
import yfinance as yf
from kafka import KafkaProducer

KAFKA_BROKER = "localhost:9092"
KAFKA_TOPIC = "stock_prices"

STOCKS = ["ITC.NS", "SBIN.NS", "RELIANCE.NS"]

producer = KafkaProducer(
    bootstrap_servers=KAFKA_BROKER,
    value_serializer=lambda v: json.dumps(v).encode("utf-8")
)

def fetch_stock_data(stock_symbol):
    """Fetch latest daily stock data from Yahoo Finance"""
    data = yf.download(stock_symbol, period="2d", interval="1d", progress=False, auto_adjust=False)

    if not data.empty:
        latest_data = data.iloc[-1]
        stock_info = {
            "StockSymbol": stock_symbol,
            "Timestamp": str(datetime.datetime.now()),
            "Open": round(float(latest_data["Open"].item()), 2),
            "High": round(float(latest_data["High"].item()), 2),
            "Low": round(float(latest_data["Low"].item()), 2),
            "Close": round(float(latest_data["Close"].item()), 2),
            "AdjClose": round(float(latest_data["Adj Close"].item()), 2),
            "Volume": int(latest_data["Volume"].item())
        }
        return stock_info

    return None

def produce_stock_data():
    """Fetch stock data and send to Kafka topic every 60 seconds"""
    while True:
        for stock in STOCKS:
            stock_data = fetch_stock_data(stock)
            if stock_data:
                producer.send(KAFKA_TOPIC, stock_data)
                producer.flush()
                print(f"Sent: {stock_data}")

        print("\nWaiting for 60 seconds...\n")
        time.sleep(60)

if __name__ == "__main__":
    produce_stock_data()

