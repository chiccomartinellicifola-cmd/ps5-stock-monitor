import os
import re
import sys
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

BASE = "https://direct.playstation.com"
CATALOG = "https://direct.playstation.com/it-it/hardware/ps5"
MAX_PRICE = 750.0
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; PS5StockMonitor/1.0)"}
OUT_OF_STOCK = (
    "scorte attualmente esaurite",
    "attualmente non disponibile",
    "non disponibile per l'acquisto",
    "esaurito",
)
IN_STOCK = ("aggiungi al carrello", "disponibili ora", "acquista ora")

def get_page(url):
    response = requests.get(url, headers=HEADERS, timeout=25)
    response.raise_for_status()
    return response.text

def discover_products(html):
    soup = BeautifulSoup(html, "html.parser")
    found = {}
    for a in soup.select('a[href*="/it-it/buy-consoles/"]'):
        href = urljoin(BASE, a.get("href", ""))
        title = " ".join(a.get_text(" ", strip=True).split())
        if href and title:
            found[href.split("?")[0]] = title
    return found

def inspect_product(url, fallback_title):
    html = get_page(url)
    soup = BeautifulSoup(html, "html.parser")
    text = " ".join(soup.get_text(" ", strip=True).lower().split())
    title = fallback_title or (soup.title.get_text(" ", strip=True) if soup.title else "Console PS5")
    title = re.sub(r"\s*\|.*$", "", title).strip()

    # Find euro prices in the product page; use the lowest displayed price.
    prices = []
    for raw in re.findall(r"(?:€\s*)?([0-9]{2,4}(?:[.,][0-9]{2})?)\s*€?", soup.get_text(" ", strip=True)):
        try:
            value = float(raw.replace(".", "").replace(",", "."))
            if 100 <= value <= 2000:
                prices.append(value)
        except ValueError:
            pass
    price = min(prices) if prices else None

    unavailable = any(marker in text for marker in OUT_OF_STOCK)
    available = any(marker in text for marker in IN_STOCK)
    # Fail closed: only notify when the page positively indicates availability.
    purchasable = available and not unavailable and price is not None and price <= MAX_PRICE
    return {
        "title": title,
        "url": url,
        "price": price,
        "purchasable": purchasable,
        "status": "disponibile" if purchasable else "non confermata",
    }

def send_telegram(message):
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat_id = os.environ["TELEGRAM_CHAT_ID"]
    response = requests.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data={"chat_id": chat_id, "text": message, "disable_web_page_preview": False},
        timeout=20,
    )
    response.raise_for_status()

def main():
    html = get_page(CATALOG)
    products = discover_products(html)
    if not products:
        raise RuntimeError("Nessuna pagina prodotto trovata nel catalogo PS5: controllo interrotto per sicurezza.")

    offers = []
    for url, title in products.items():
        try:
            item = inspect_product(url, title)
            if item["purchasable"]:
                offers.append(item)
        except requests.RequestException as exc:
            print(f"Errore temporaneo su {url}: {exc}", file=sys.stderr)

    if offers:
        lines = ["🎮 PS5 DISPONIBILE SU PLAYSTATION DIRECT!"]
        for item in offers:
            lines.append(f'\n{item["title"]}\nPrezzo: €{item["price"]:.2f}\n{item["url"]}')
        send_telegram("\n".join(lines))
        print(f"Notifica inviata: {len(offers)} prodotto/i.")
    else:
        print(f"Nessuna PS5 acquistabile entro €{MAX_PRICE:.0f}. Pagine controllate: {len(products)}.")

if __name__ == "__main__":
    main()
