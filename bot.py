import requests
from bs4 import BeautifulSoup
import json
import os
import re
import time
import random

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

def get_price_skapiec(url):
    # Ротация User-Agent для мобильной версии (она легче и реже банится)
    agents = [
        'Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1',
        'Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/112.0.0.0 Mobile Safari/537.36'
    ]
    
    headers = {
        'User-Agent': random.choice(agents),
        'Accept-Language': 'pl-PL,pl;q=0.9',
        'Referer': 'https://www.google.com/'
    }
    
    try:
        print(f"Запрос к Skąpiec...")
        r = requests.get(url, headers=headers, timeout=15)
        
        if r.status_code != 200:
            print(f"Ошибка доступа: {r.status_code}")
            return None
            
        soup = BeautifulSoup(r.text, 'html.parser')
        prices = []
        
        # Skąpiec часто хранит цены в data-атрибутах или специфичных классах
        # Ищем элементы с классом 'price' или 'offer-price'
        price_tags = soup.find_all(class_=re.compile(r'price|offer'))
        
        for tag in price_tags:
            txt = tag.get_text(strip=True)
            # Чистим и ищем число
            clean = re.sub(r'[^\d.,]', '', txt).replace(',', '.')
            try:
                p = float(clean)
                if 50 < p < 50000: # Фильтр адекватных цен
                    prices.append(p)
            except:
                continue
                
        # Резервный метод: поиск по всему тексту страницы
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
            print(f"Успех! Цена: {min_p} zł")
            return min_p
        else:
            print("Цена не найдена на странице.")
            return None
            
    except Exception as e:
        print(f"Критическая ошибка: {e}")
        return None

def main():
    with open('products.json', 'r', encoding='utf-8') as f:
        products = json.load(f)
        
    print(f"Проверка {len(products)} товаров...")
    
    for p in products:
        name = p['name']
        url = p['url']
        target = p['target_price']
        
        print(f"\n--- {name} ---")
        price = get_price_skapiec(url)
        
        if price is not None:
            print(f"Текущая: {price}, Цель: {target}")
            if price <= target:
                msg = (
                    f"🔥 <b>СКИДКА НАЙДЕНА!</b>\n\n"
                    f"<b>{name}</b>\n"
                    f"Цена: <b>{price} zł</b>\n"
                    f"Цель: {target} zł\n"
                    f"Ссылка: {url}"
                )
                send_msg(msg)
        else:
            print("Не удалось получить цену.")
            
        time.sleep(4)

if __name__ == "__main__":
    main()
