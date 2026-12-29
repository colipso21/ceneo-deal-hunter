import requests
from bs4 import BeautifulSoup
import json
import os
import time
import urllib.parse
import re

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

def get_price_duckduckgo(query):
    encoded_query = urllib.parse.quote(query)
    # Используем DuckDuckGo Shopping (менее защищен, чем Google)
    url = f"https://duckduckgo.com/shopping?q={encoded_query}&kl=pl-pl&ia=shopping"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept-Language': 'pl-PL,pl;q=0.9,en-US;q=0.8'
    }
    
    try:
        print(f"Запрос к DuckDuckGo Shopping...")
        r = requests.get(url, headers=headers, timeout=15)
        
        if r.status_code != 200:
            print(f"DuckDuckGo вернул ошибку: {r.status_code}")
            return None
            
        soup = BeautifulSoup(r.text, 'html.parser')
        prices = []
        
        # DDG часто хранит цены в data-атрибутах или скриптах
        # Ищем все элементы, которые могут содержать цену
        script_tags = soup.find_all('script')
        for tag in script_tags:
            if tag.string and 'price' in tag.string.lower():
                # Ищем паттерн цены в скриптах
                matches = re.findall(r'"price"\s*:\s*(\d+[.,]\d+)', tag.string)
                for m in matches:
                    clean = m.replace(',', '.')
                    try:
                        p = float(clean)
                        if 50 < p < 50000:
                            prices.append(p)
                    except:
                        continue
        
        # Резервный поиск по тексту страницы
        if not prices:
            text = soup.get_text()
            matches = re.findall(r'(\d{1,3}(?:\s?\d{3})*[.,]\d{2})\s*zł', text)
            for m in matches:
                clean = m.replace(' ', '').replace(',', '.')
                try:
                    prices.append(float(clean))
                except:
                    continue
        
        if prices:
            min_p = min(prices)
            print(f"Найдено предложений: {len(prices)}. Мин. цена: {min_p} zł")
            return min_p
        else:
            print("Цены не найдены в DuckDuckGo.")
            return None
            
    except Exception as e:
        print(f"Ошибка парсинга DuckDuckGo: {e}")
        return None

def main():
    with open('products.json', 'r', encoding='utf-8') as f:
        products = json.load(f)
        
    print(f"Проверка {len(products)} товаров через DuckDuckGo...")
    
    for p in products:
        name = p['name']
        target = p['target_price']
        
        print(f"\n--- {name} ---")
        price = get_price_duckduckgo(name)
        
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
