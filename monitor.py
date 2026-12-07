import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

BASE = "https://direct.playstation.com"
CATALOG = "https://direct.playstation.com/it-it/consoles"
FALLBACK_PRODUCTS = {
    "https://direct.playstation.com/it-it/buy-consoles/playstation5-console-1-tb": "Console PlayStation 5 - 1 TB",
    "https://direct.playstation.com/it-it/buy-consoles/playstation5-console-model-group-slim": "Console PlayStation 5 Slim",
    "https://direct.playstation.com/it-it/buy-consoles/playstation5-digital-edition-825-gb": "Console PlayStation 5 Edizione Digitale - 825 GB",
    "https://direct.playstation.com/it-it/buy-consoles/certified-refurbished-playstation5-console-model-group-slim": "Console PlayStation 5 Slim ricondizionata",
    "https://direct.playstation.com/it-it/buy-consoles/certified-refurbished-playstation5-digital-edition-model-group-slim": "Console PlayStation 5 Digitale ricondizionata",
    "https://direct.playstation.com/it-it/buy-consoles/certified-refurbished-playstation5-console": "Console PlayStation 5 ricondizionata",
}
MAX_PRICE = 750.0
STATE_FILE = Path("state.json")
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; PS5StockMonitor/1.1)"}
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
        href = urljoin(BASE, a.get("href", "")).split("?")[0]
        title = " ".join(a.get_text(" ", strip=True).split())
        if href and title:
            found[href] = title
    # Il negozio puo' caricare i prodotti via JavaScript: se i link non
    # sono presenti nell'HTML, controlliamo comunque le pagine prodotto note.
    return found or FALLBACK_PRODUCTS.copy()


def inspect_product(url, fallback_title):
    html = get_page(url)
    soup = BeautifulSoup(html, "html.parser")
    raw_text = " ".join(soup.get_text(" ", strip=True).split())
    text = raw_text.lower()
    title = fallback_title or (soup.title.get_text(" ", strip=True) if soup.title else "Console PS5")
    title = re.sub(r"\s*\|.*$", "", title).strip()

    prices = []
    for raw in re.findall(r"(?:€\s*)?([0-9]{2,4}(?:[.,][0-9]{2})?)\s*€?", raw_text):
        try:
            value = float(raw.replace(".", "").replace(",", "."))
            if 100 <= value <= 2000:
                prices.append(value)
        except ValueError:
            continue
    price = min(prices) if prices else None

    unavailable = any(marker in text for marker in OUT_OF_STOCK)
    available = any(marker in text for marker in IN_STOCK)
    # Notifica soltanto quando pagina e prezzo confermano positivamente l'acquisto.
    purchasable = available and not unavailable and price is not None and price <= MAX_PRICE
    return {"title": title, "url": url, "price": price, "purchasable": purchasable}


def load_state():
    try:
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {"notified": []}


def save_state(state):
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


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
    # Un avvio manuale invia un messaggio di prova per verificare Telegram.
    if os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch":
        send_telegram("✅ Test PS5 monitor: Telegram è configurato correttamente e il bot può inviarti notifiche.")
        print("Messaggio di prova Telegram inviato.")

    html = get_page(CATALOG)
    products = discover_products(html)
    if not products:
        raise RuntimeError("Nessuna pagina prodotto individuata: il sito potrebbe aver modificato il catalogo o bloccato la richiesta.")

    state = load_state()
    currently_available = set()
    available_items = []

    for url, title in products.items():
        try:
            item = inspect_product(url, title)
        except requests.RequestException as exc:
            print(f"Errore temporaneo su {url}: {exc}", file=sys.stderr)
            continue

        if item["purchasable"]:
            currently_available.add(url)
            available_items.append(item)

    # Invia un avviso a ogni controllo (ogni 5 minuti) finché la console
    # risulta acquistabile, includendo sempre il link diretto alla pagina prodotto.
    if available_items:
        lines = ["🎮 PS5 ANCORA DISPONIBILE SU PLAYSTATION DIRECT!"]
        for item in available_items:
            lines.append(f'\n{item["title"]}\nPrezzo rilevato: €{item["price"]:.2f}\nAcquista: {item["url"]}')
        send_telegram("\n".join(lines))
        print(f"Avviso/i inviato/i per {len(available_items)} prodotto/i attualmente acquistabile/i.")

    # Resetta l'avviso quando il prodotto torna non disponibile, così può notificare una ricomparsa.
    state["notified"] = sorted(currently_available)
    save_state(state)
    print(f"Controllo completato. Pagine prodotto controllate: {len(products)}; disponibilità attuali: {len(available_items)}.")


if __name__ == "__main__":
    main()
