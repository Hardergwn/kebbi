import csv
import json
import urllib.request
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path


API_URL = (
    "https://api.coingecko.com/api/v3/simple/price"
    "?ids=bitcoin,ethereum&vs_currencies=usd"
)
COINS = {"bitcoin": "BTC", "ethereum": "ETH"}
CSV_PATH = Path(__file__).resolve().parents[1] / "data" / "daily-crypto-prices.csv"


def fetch_prices():
    request = urllib.request.Request(
        API_URL,
        headers={"Accept": "application/json", "User-Agent": "kebbi-daily-price-update"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)

    if not isinstance(payload, dict):
        raise ValueError("CoinGecko returned an invalid response")

    prices = {}
    for coin_id, symbol in COINS.items():
        try:
            price = Decimal(str(payload[coin_id]["usd"]))
        except (KeyError, TypeError, InvalidOperation) as error:
            raise ValueError(f"CoinGecko response is missing a valid USD price for {symbol}") from error
        if not price.is_finite() or price <= 0:
            raise ValueError(f"CoinGecko returned an invalid USD price for {symbol}")
        prices[symbol] = format(price, "f")
    return prices


def append_prices(prices):
    fetched_at = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    needs_header = not CSV_PATH.exists() or CSV_PATH.stat().st_size == 0
    with CSV_PATH.open("a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        if needs_header:
            writer.writerow(("date_utc", "fetched_at_utc", "symbol", "price_usd", "source"))
        for symbol, price in prices.items():
            writer.writerow((fetched_at[:10], fetched_at, symbol, price, "CoinGecko"))


def main():
    prices = fetch_prices()
    append_prices(prices)
    print(f"Recorded BTC and ETH prices at {datetime.now(timezone.utc).isoformat()}")


if __name__ == "__main__":
    main()
