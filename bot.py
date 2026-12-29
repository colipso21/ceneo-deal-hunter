
import requests
import re
import time

# ==========================================
# НАСТРОЙКИ ТОВАРОВ
# ==========================================

PRODUCTS = [
    {
        "name": "Laurastar S Pure Xtreme",
        "url": "https://www.ceneo.pl/189750440"
    }
]

# ==========================================
# ПОЛУЧЕНИЕ СТРАНИЦЫ ЧЕРЕЗ JINA
# ==========================================

def get_page(url):
    jina_url = "https://r.jina.ai/" + url

    headers = {
        "Accept": "text/plain",
        "X-Timeout": "30",
        "X-No-Cache": "true"
    }

    try:
        print(f"Requesting Jina for: {url}")

        response = requests.get(
            jina_url,
            headers=headers,
            timeout=45
        )

        response.raise_for_status()

        content = response.text

        print(f"Received characters: {len(content)}")

        if len(content) < 300:
            print("WARNING: Page content is too short.")
            return None

        return content

    except requests.RequestException as error:
        print(f"Jina request error: {error}")
        return None


# ==========================================
# ПОИСК ЦЕНЫ
# ==========================================

def extract_prices(text):

    if not text:
        return []

    patterns = [
        r'(\d[\d\s\xa0]*[,\.]\d{2})\s*zł',
        r'zł\s*(\d[\d\s\xa0]*[,\.]\d{2})',
        r'(\d[\d\s\xa0]*[,\.]\d{2})\s*PLN',
        r'PLN\s*(\d[\d\s\xa0]*[,\.]\d{2})'
    ]

    prices = []

    for pattern in patterns:
        matches = re.findall(
            pattern,
            text,
            re.IGNORECASE
        )

        for match in matches:
            normalized = re.sub(
                r'[\s\xa0]',
                '',
                match
            ).replace(',', '.')

            try:
                price = float(normalized)

                if 100 <= price <= 100000:
                    prices.append(price)

            except ValueError:
                continue

    return sorted(set(prices))


# ==========================================
# ПРОВЕРКА ТОВАРА
# ==========================================

def check_product(product):

    print("\n--------------------------------")
    print("Checking:", product["name"])
    print("--------------------------------")

    content = get_page(product["url"])

    if not content:
        print("Failed to download page.")
        return

    prices = extract_prices(content)

    if not prices:
        print("WARNING: No prices found.")
        print("Page preview:")
        print(content[:2000])
        return

    print("\nFOUND PRICES:")

    for price in prices:
        print(f"{price:.2f} zł")

    print("\nLOWEST PRICE:", f"{min(prices):.2f} zł")


# ==========================================
# ОСНОВНОЙ ЗАПУСК
# ==========================================

def main():

    print("================================")
    print("CENEO DEAL HUNTER")
    print("Free price monitoring")
    print("================================")

    print(f"Products to check: {len(PRODUCTS)}")

    for product in PRODUCTS:
        check_product(product)
        time.sleep(2)

    print("\n================================")
    print("CHECK COMPLETED")
    print("================================")


if __name__ == "__main__":
    main()
