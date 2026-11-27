"""One restock check for Yugen Kyoto matcha tools. Run by GitHub Actions on a schedule.

Each run checks every product once, sends an ntfy push alert for anything that
went from sold out to in stock, and saves what it saw to state.json so the next
run doesn't alert again for the same restock.
"""
import json
import os
import time
from datetime import datetime, timezone

import requests

PRODUCT_URLS = [
    "https://www.yugen-kyoto.com/en/products/tea-tool-matcha-brewing-kit",
    "https://www.yugen-kyoto.com/en/products/tea-tool-katakuchi-matcha-brewing-kit",
    "https://www.yugen-kyoto.com/en/products/tea-tool-chasen-black",
    "https://www.yugen-kyoto.com/en/products/tea-tool-katakuchi_matcha-bowl",
]

# Set as a GitHub secret so the topic name isn't visible in this public repo.
NTFY_TOPIC = os.environ["NTFY_TOPIC"]
NTFY_URL = f"https://ntfy.sh/{NTFY_TOPIC}"
STATE_FILE = "state.json"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/124.0 Safari/537.36"
}


def notify(title, message, click_url=None):
    headers = {"Title": title, "Priority": "urgent", "Tags": "tea"}
    if click_url:
        headers["Click"] = click_url
        message += f"\n{click_url}"
    try:
        r = requests.post(NTFY_URL, data=message.encode("utf-8"),
                          headers=headers, timeout=15)
        r.raise_for_status()
        print(f"  -> alert sent: {message.splitlines()[0]}")
    except requests.RequestException as e:
        print(f"  -> failed to send alert: {e}")


def fetch_product(url):
    """Return (title, {variant_title: available}) or None on error."""
    try:
        resp = requests.get(url + ".js", headers=HEADERS, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        return data["title"], {v["title"]: v["available"] for v in data["variants"]}
    except (requests.RequestException, ValueError, KeyError) as e:
        print(f"  error checking {url}: {e}")
        return None


def main():
    try:
        with open(STATE_FILE) as f:
            state = json.load(f)
    except (FileNotFoundError, ValueError):
        state = {}
    stock = state.get("stock", {})

    for url in PRODUCT_URLS:
        result = fetch_product(url)
        if result is not None:
            title, variants = result
            for variant, available in variants.items():
                key = f"{url}|{variant}"
                label = title if variant == "Default Title" else f"{title} – {variant}"
                print(f"  {'IN STOCK' if available else 'sold out'}  {label}")
                if available and not stock.get(key, False):
                    notify("Matcha restock!", f"{label} is in stock on Yugen Kyoto.",
                           click_url=url)
                stock[key] = available
        time.sleep(3)  # be polite between products

    state["stock"] = stock
    # Changes once a month so the repo gets a commit at least monthly;
    # GitHub pauses schedules in public repos after 60 days without activity.
    state["month"] = datetime.now(timezone.utc).strftime("%Y-%m")
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2, sort_keys=True, ensure_ascii=False)
        f.write("\n")


if __name__ == "__main__":
    main()
