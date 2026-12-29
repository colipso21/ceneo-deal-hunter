import requests
import xml.etree.ElementTree as ET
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

def get_price_ceneo_rss(query):
    # Формируем ссылку на RSS фид Ceneo
    # Кодируем запрос, чтобы пробелы и спецсимволы работали
    encoded_query = urllib.parse.quote(query)
    rss_url = f"https://www.ceneo.pl/;szukaj={encoded_query};_rss=1"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Accept': 'application/rss+xml'
    }
    
    try:
        print(f"Запрос RSS: {rss_url}")
        r = requests.get(rss_url, headers=headers, timeout=15)
        
        if r.status_code != 200:
            print(f"Ошибка RSS: {r.status_code}")
            return None
            
        # Парсим XML
        root = ET.fromstring(r.content)
        prices = []
        
        # Ищем элементы <item> в RSS
        for item in root.findall('.//item'):
            title = item.find('title').text if item.find('title') is not None else ""
            desc = item.find('description').text if item.find('description') is not None else ""
            
            # В описании или заголовке часто есть цена
            # Ищем паттерн цены в тексте
            import re
            price_match = re.search(r'(\d+[.,]\d{2})\s*zł', desc + " " + title)
            if price_match:
                p_str = price_match.group(1).replace(',', '.')
                try:
                    prices.append(float(p_str))
                except:
                    continue
        
        if prices:
            min_p = min(prices)
            print(f"Найдено предложений: {len(prices)}. Мин. цена: {min_p} zł")
            return min_p
        else:
            print("В RSS ленте цен не найдено.")
            return None
            
    except Exception as e:
        print(f"Ошибка парсинга RSS: {e}")
        return None

def main():
    with open('products.json', 'r', encoding='utf-8') as f:
        products = json.load(f)
        
    print(f"Проверка {len(products)} товаров через RSS...")
    
    for p in products:
        name = p['name']
        # Для RSS нам нужно только название товара, а не полная ссылка
        # Но если у тебя в json лежит ссылка, мы можем извлечь имя из неё или использовать поле name
        target = p['target_price']
        
        print(f"\n--- {name} ---")
        price = get_price_ceneo_rss(name)
        
        if price is not None:
            print(f"Текущая: {price}, Цель: {target}")
            if price <= target:
                msg = (
                    f"🔥 <b>СКИДКА НАЙДЕНА!</b>\n\n"
                    f"<b>{name}</b>\n"
                    f"Цена: <b>{price} zł</b>\n"
                    f"Цель: {target} zł\n"
                    f"Поиск: https://www.ceneo.pl/;szukaj={urllib.parse.quote(name)}"
                )
                send_msg(msg)
        else:
            print("Не удалось получить цену.")
            
        time.sleep(3)

if __name__ == "__main__":
    main()
