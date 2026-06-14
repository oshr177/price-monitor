#!/usr/bin/env python3
"""
Competitor Price Monitor
=========================
Scrapes product prices from configured pages, records a full price history,
and alerts you when a price changes.

Usage:
    python3 price_monitor.py --config config.json
    python3 price_monitor.py --config config.json --verbose
"""
import argparse
import json
import logging
import sys
import time
from datetime import datetime

import scraper
import storage
import notifier


def load_config(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def run(config_path):
    config = load_config(config_path)
    settings = config.get("settings", {})
    user_agent = settings.get("user_agent", "PriceMonitorBot/1.0 (+contact@example.com)")
    rate_limit = settings.get("rate_limit_seconds", 5)
    threshold = settings.get("alert_threshold_percent", 0)  # 0 = alert on any change
    csv_path = settings.get("csv_path", "data/price_history.csv")
    products = config.get("products", [])

    records, alerts = [], []
    now = datetime.now().isoformat(timespec="seconds")

    for i, product in enumerate(products):
        name = product["name"]
        logging.info("Checking: %s", name)
        try:
            price = scraper.fetch_price(product, user_agent)
        except Exception as e:
            logging.error("Failed to fetch %s: %s", name, e)
            price = None

        if price is None:
            logging.warning("No price captured for %s this run.", name)
        else:
            previous = storage.last_price(csv_path, name)
            records.append({
                "timestamp": now, "product": name, "price": price,
                "currency": product.get("currency", ""), "url": product["url"],
            })
            logging.info("  current: %s%s (was %s)", product.get("currency", ""),
                         price, previous if previous is not None else "n/a")
            if previous is not None and previous != price:
                change_pct = round(abs(price - previous) / previous * 100, 2)
                if change_pct >= threshold:
                    alerts.append({"product": name, "old": previous, "new": price,
                                   "url": product["url"], "change_pct": change_pct})

        if i < len(products) - 1:
            time.sleep(rate_limit)  # be polite between requests

    if records:
        storage.append_records(csv_path, records)
        if settings.get("excel_export"):
            storage.export_excel(csv_path, settings.get("xlsx_path", "data/price_history.xlsx"))

    if alerts:
        logging.info("%d price change(s) detected:", len(alerts))
        notifier.notify_console(alerts)
        notifier.notify_email(alerts, config.get("email", {}))
    else:
        logging.info("No price changes detected.")

    return records, alerts


def main():
    parser = argparse.ArgumentParser(description="Competitor price monitor")
    parser.add_argument("--config", default="config.json", help="Path to config JSON")
    parser.add_argument("--verbose", "-v", action="store_true", help="Debug logging")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        datefmt="%H:%M:%S",
    )
    try:
        run(args.config)
    except FileNotFoundError:
        logging.error("Config file not found: %s", args.config)
        sys.exit(1)


if __name__ == "__main__":
    main()
