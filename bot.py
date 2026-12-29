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

def get_price_ceneo(search_url):
    # Список разных User-Agent, чтобы ротировать их
    user_agents = [
        'Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1',
        'Mozilla/5.0 (Linux; Android 13; SM-S901B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/112.0.0.0 Mobile Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36'
    ]
    
    headers = {
        'User-Agent': random.choice(user_agents),
        'Accept-Language': 'pl-PL,pl;q=0.9,en-US;q=0.8,en;q=0.7',
        'Referer': 'https://www.google.com/', # Притворяемся, что пришли из Google
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8'
    }
    
    try:
        print(f"Запрос к Ceneo...")
        r = requests.get(search_url, headers=headers, timeout=15)
        
        if r.status_code == 403:
            print("Ceneo заблокировал запрос (403 Forbidden). Пробуем альтернативу...")
            # Если bloqueado, пробуем искать через Google Cache или просто возвращаем None
            return None
            
        soup = BeautifulSoup(r.text, 'html.parser')
        
        # ПОПЫТКА 1: Ищем в скриптах JSON (часто там есть данные о ценах)
        script_tags = soup.find_all('script', type='application/ld+json')
        prices = []
        
        for tag in script_tags:
            try:
                data = json.loads(tag.string)
                # Структура Schema.org Offer
                if isinstance(data, dict) and 'offers' in data:
                    offers = data['offers']
                    if isinstance(offers, list):
                        for offer in offers:
                            if 'price' in offer:
                                prices.append(float(offer['price']))
                    elif isinstance(offers, dict) and 'price' in offers:
                        prices.append(float(offers['price']))
            except:
                continue
                
        # ПОПЫТКА 2: Стандартный поиск по тексту, если JSON не сработал
        if not prices:
            text = soup.get_text()
            # Ищем паттерны цен
            pattern = re.compile(r'(\d{1,3}(?:\s?\d{3})*[.,]\d{2})\s*zł')
            matches = pattern.findall(text)
            for m in matches:
                clean = m.replace(' ', '').replace(',', '.')
                try:
                    p = float(clean)
                    if 10 < p < 100000: # Фильтруем странные числа
                        prices.append(p)
                except:
                    continue
        
        if prices:
            min_p = min(prices)
            print(f"Успех! Найдена цена: {min_p} zł")
            return min_p
        else:
            print("Цена не найдена (возможно, CAPTCHA или пустая выдача).")
            return None
            
    except Exception as e:
        print(f"Ошибка соединения: {e}")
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
        price = get_price_ceneo(url)
        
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
            
        time.sleep(5) # Увеличиваем паузу до 5 секунд

if __name__ == "__main__":
    main()
