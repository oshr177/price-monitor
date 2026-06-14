# Competitor Price Monitor

A lightweight Python tool that tracks competitor and supplier prices automatically.
It scrapes product pages on a schedule, keeps a full price history, exports a tidy
Excel report, and alerts you the moment a price changes.

Built for small businesses that want to react to competitor pricing without paying
for expensive SaaS monitoring tools.

## Features

- **Multi-product, multi-site** — track any number of products via a simple JSON config.
- **Respectful scraping** — honors each site's `robots.txt`, sends an honest
  User-Agent, and rate-limits requests so it never hammers a server.
- **Full price history** — every check is appended to a CSV (the source of truth).
- **Client-ready Excel export** — auto-formatted `.xlsx` with bold headers and sized columns.
- **Change alerts** — console output plus optional email notifications, with a
  configurable percentage threshold so you only hear about meaningful moves.
- **Flexible price extraction** — pull prices from element text or an HTML attribute
  (e.g. `data-price`), and parse US, European, Japanese, and Malaysian number formats.

## Tech stack

`requests` · `BeautifulSoup` + `lxml` · `openpyxl` · standard-library `smtplib`, `csv`, `urllib.robotparser`

## Install

```bash
git clone https://github.com/<your-username>/price-monitor.git
cd price-monitor
pip install -r requirements.txt
```

## Configure

Copy the example config and edit it:

```bash
cp config.example.json config.json
nano config.json
```

Each product needs a `name`, a `url`, and a CSS `selector` pointing at the price element.
To grab the price from an attribute instead of text, add `"attribute": "data-price"`.

```json
{
  "name": "Competitor Widget",
  "url": "https://shop.example.com/widget",
  "selector": "span.product-price",
  "currency": "MYR"
}
```

**Finding the selector:** open the product page, right-click the price → Inspect,
and copy the element's class or a `data-*` attribute.

`alert_threshold_percent` controls sensitivity (`0` = alert on any change, `5` = only
moves of 5% or more).

## Run

```bash
python3 price_monitor.py --config config.json          # normal
python3 price_monitor.py --config config.json --verbose # debug logging
```

Output lands in `data/` — `price_history.csv` and `price_history.xlsx`.

## Schedule it (Linux/cron)

Run it automatically every morning at 9am:

```bash
crontab -e
```

Add:
0 9 * * * cd /full/path/to/price-monitor && /usr/bin/python3 price_monitor.py --config config.json >> data/cron.log 2>&1
## Email alerts (optional)

Credentials are read from environment variables only — never stored in the repo:

```bash
export SMTP_HOST=smtp.gmail.com
export SMTP_PORT=587
export SMTP_USER=you@gmail.com
export SMTP_PASS=your_app_password
```

Then set `email.to` in `config.json`. (For Gmail, create an App Password rather than
using your main password.)

## A note on responsible use

This tool only reads publicly visible pages, respects `robots.txt`, and rate-limits
itself. Always review a site's Terms of Service before monitoring it, and keep request
rates low. It does not bypass logins, paywalls, or anti-bot protections — by design.

## License

MIT
