"""Persist price history to CSV (the source of truth) and optionally to Excel."""
import csv
import os

FIELDNAMES = ["timestamp", "product", "price", "currency", "url"]


def append_records(csv_path, records):
    """Append rows to the history CSV, writing a header if the file is new."""
    os.makedirs(os.path.dirname(csv_path) or ".", exist_ok=True)
    file_exists = os.path.isfile(csv_path)
    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        if not file_exists:
            writer.writeheader()
        writer.writerows(records)


def last_price(csv_path, product_name):
    """Return the most recently recorded price for a product, or None."""
    if not os.path.isfile(csv_path):
        return None
    last = None
    with open(csv_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["product"] == product_name and row["price"]:
                try:
                    last = float(row["price"])
                except ValueError:
                    pass
    return last


def export_excel(csv_path, xlsx_path):
    """Render the full CSV history into a tidy, client-ready .xlsx file."""
    from openpyxl import Workbook
    from openpyxl.styles import Font

    wb = Workbook()
    ws = wb.active
    ws.title = "Price History"
    ws.append(FIELDNAMES)

    if os.path.isfile(csv_path):
        with open(csv_path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                price = row.get("price", "")
                try:
                    price = float(price)
                except (ValueError, TypeError):
                    pass
                ws.append([row.get("timestamp", ""), row.get("product", ""),
                           price, row.get("currency", ""), row.get("url", "")])

    for cell in ws[1]:
        cell.font = Font(bold=True)
    for col in ws.columns:
        width = max((len(str(c.value)) for c in col if c.value is not None), default=10)
        ws.column_dimensions[col[0].column_letter].width = min(width + 2, 60)

    os.makedirs(os.path.dirname(xlsx_path) or ".", exist_ok=True)
    wb.save(xlsx_path)
