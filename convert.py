#!/usr/bin/env python3
"""Convert the Odoo Google Merchant Center feed into a ChatGPT product feed.

Reads the GMC XML feed URL from the FEED_URL environment variable and writes
public/products.jsonl.gz in the OpenAI product feed format
(https://developers.openai.com/commerce/specs/file-upload/products).
"""
import gzip
import json
import os
import sys
import urllib.request
import xml.etree.ElementTree as ET

G = "{http://base.google.com/ns/1.0}"
BRAND = "Aftermarket"
SELLER_NAME = "Revline Motors"
SELLER_URL = "https://www.revline.cy"
STORE_COUNTRY = "CY"
TARGET_COUNTRIES = ["CY"]
MIN_ITEMS = 100
AVAILABILITY = {"in_stock", "out_of_stock", "pre_order", "backorder"}
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "public")


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "revline-chatgpt-feed", "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=300) as resp:
        data = resp.read()
    return gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data


def text(item, tag):
    value = item.findtext(G + tag) or item.findtext(tag) or ""
    return value.strip()


def category(item):
    types = [t.text.strip() for t in item.findall(G + "product_type") if t.text]
    parts = [t for t in types if t.startswith("Parts & Tuning")]
    return (parts or types or [""])[0]


def convert(xml_bytes):
    items = ET.fromstring(xml_bytes).findall(".//item")
    products, seen, skipped = [], set(), []
    for item in items:
        item_id = text(item, "id")
        record = {
            "item_id": item_id,
            "title": text(item, "title")[:150],
            "description": text(item, "description")[:5000],
            "url": text(item, "link"),
            "brand": BRAND,
            "seller_name": SELLER_NAME,
            "seller_url": SELLER_URL,
            "image_url": text(item, "image_link"),
            "availability": text(item, "availability") if text(item, "availability") in AVAILABILITY else "unknown",
            "price": text(item, "price"),
            "condition": "new",
            "target_countries": TARGET_COUNTRIES,
            "store_country": STORE_COUNTRY,
            "is_eligible_search": True,
            "is_eligible_checkout": False,
        }
        extra = [e.text.strip() for e in item.findall(G + "additional_image_link") if e.text]
        if extra:
            record["additional_image_urls"] = extra
        group = text(item, "item_group_id")
        if group:
            record["group_id"] = group
            record["listing_has_variations"] = True
        product_category = category(item)
        if product_category:
            record["product_category"] = product_category
        missing = [k for k in ("item_id", "title", "description", "url", "image_url", "price") if not record[k]]
        if missing or item_id in seen:
            skipped.append((item_id, missing or ["duplicate id"]))
            continue
        seen.add(item_id)
        products.append(record)
    return products, skipped


def main():
    url = os.environ.get("FEED_URL")
    if not url:
        sys.exit("FEED_URL is not set")
    products, skipped = convert(fetch(url))
    for item_id, reason in skipped:
        print(f"skipped {item_id}: {', '.join(reason)}")
    if len(products) < MIN_ITEMS:
        sys.exit(f"only {len(products)} products, refusing to publish")
    os.makedirs(OUT_DIR, exist_ok=True)
    with gzip.open(os.path.join(OUT_DIR, "products.jsonl.gz"), "wt", encoding="utf-8") as f:
        for record in products:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    with open(os.path.join(OUT_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write('<!doctype html><meta charset="utf-8"><title>Revline ChatGPT product feed</title>'
                f'<p>{len(products)} products. Feed: <a href="products.jsonl.gz">products.jsonl.gz</a></p>\n')
    print(f"wrote {len(products)} products, skipped {len(skipped)}")


if __name__ == "__main__":
    main()
