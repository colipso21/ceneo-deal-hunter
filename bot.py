import requests
import json
import os
import time
import urllib.parse

TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
CHAT_ID = os.getenv('CHAT_ID')

def send_msg(text):
    if not TOKEN or not CHAT_ID:
        print("Ошибка: Нет токена или ID")
        return
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    try:
        resp = requests.post(url, json={"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML"})
        print(f"Telegram Status: {resp.status_code}")
    except Exception as e:
        print(f"Telegram Error: {e}")

def get_price_google_shopping(query):
    encoded_query = urllib.parse.quote(query)
    # Используем публичный endpoint Google Shopping для получения JSON
    url = f"https://www.google.com/shopping/product/1?output=json&q={encoded_query}&hl=pl&gl=pl"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept-Language': 'pl-PL,pl;q=0.9,en-US;q=0.8'
    }
    
    try:
        print(f"Запрос к Google Shopping...")
        r = requests.get(url, headers=headers, timeout=15)
        
        if r.status_code != 200:
            print(f"Google вернул ошибку: {r.status_code}")
            return None
            
        data = r.json()
        prices = []
        
        # Парсим цены из ответа Google
        if 'offers' in data:
            for offer in data['offers']:
                if 'price' in offer and 'currency' in offer:
                    if offer['currency'] == 'PLN':
                        try:
                            prices.append(float(offer['price']))
                        except:
                            continue
        
        # Резервный поиск в shopping_results
        if not prices and 'shopping_results' in data:
            for item in data['shopping_results']:
                if 'extracted_price' in item:
                    try:
                        prices.append(float(item['extracted_price']))
                    except:
                        continue
        
        if prices:
            min_p = min(prices)
            print(f"Найдено предложений: {len(prices)}. Мин. цена: {min_p} zł")
            return min_p
        else:
            print("Цены не найдены в ответе Google.")
            return None
            
    except Exception as e:
        print(f"Ошибка парсинга Google: {e}")
        return None

def main():
    with open('products.json', 'r', encoding='utf-8') as f:
        products = json.load(f)
        
    print(f"Проверка {len(products)} товаров через Google Shopping...")
    
    for p in products:
        name = p['name']
        target = p['target_price']
        
        print(f"\n--- {name} ---")
        price = get_price_google_shopping(name)
        
        if price is not None:
            print(f"Текущая: {price}, Цель: {target}")
            if price <= target:
                msg = (
                    f"🔥 <b>СКИДКА НАЙДЕНА!</b>\n\n"
                    f"<b>{name}</b>\n"
                    f"Цена: <b>{price} zł</b>\n"
                    f"Цель: {target} zł\n"
                    f"Искать на Ceneo: https://www.ceneo.pl/;szukaj={urllib.parse.quote(name)}"
                )
                send_msg(msg)
        else:
            print("Не удалось получить цену.")
            
        time.sleep(3)

if __name__ == "__main__":
    main()
