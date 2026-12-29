import requests
from bs4 import BeautifulSoup
import json
import os
import re
import time

# Получаем секретные данные
TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
CHAT_ID = os.getenv('CHAT_ID')

def send_msg(text):
    if not TOKEN or not CHAT_ID:
        print("Ошибка: Нет токена или ID")
        return
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    try:
        resp = requests.post(url, json={"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML"})
        print(f"Telegram ответ: {resp.status_code}") # Добавили вывод статуса
        if resp.status_code != 200:
            print(f"Ошибка Telegram: {resp.text}")
    except Exception as e:
        print(f"Ошибка сети Telegram: {e}")

def check_ceneo(url):
    # Более "человеческие" заголовки, чтобы Ceneo не блокировал
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept-Language': 'pl-PL,pl;q=0.9,en-US;q=0.8,en;q=0.7',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Connection': 'keep-alive'
    }
    
    try:
        print(f"Запрос к: {url}")
        r = requests.get(url, headers=headers, timeout=15)
        
        # Проверка, не заблокировал ли нас сайт (код 403 или 429)
        if r.status_code != 200:
            print(f"Ceneo вернул ошибку: {r.status_code}")
            return None
            
        soup = BeautifulSoup(r.text, 'html.parser')
        
        # Ищем цены. Ceneo часто прячет их в span с классами типа 'price__value'
        # Попробуем несколько способов поиска
        
        prices = []
        
        # Способ 1: Ищем по специфичным классам Ceneo (они могут меняться, но это частый вариант)
        price_elements = soup.find_all('span', class_='price__value')
        for el in price_elements:
            txt = el.get_text(strip=True)
            # Чистим текст от пробелов и заменяем запятую на точку
            clean = txt.replace(' ', '').replace(',', '.').replace('zł', '')
            try:
                prices.append(float(clean))
            except:
                pass
                
        # Способ 2: Если способ 1 не сработал, ищем по регулярке во всем тексте
        if not prices:
            text_content = soup.get_text()
            pattern = re.compile(r'(\d{1,3}(?:\s?\d{3})*[.,]\d{2})\s*zł')
            matches = pattern.findall(text_content)
            for m in matches:
                clean = m.replace(' ', '').replace(',', '.')
                try:
                    prices.append(float(clean))
                except:
                    continue
        
        if prices:
            min_price = min(prices)
            print(f"Найдены цены: {prices}. Минимальная: {min_price}")
            return min_price
        else:
            print("Цены не найдены ни одним из способов.")
            return None
            
    except Exception as e:
        print(f"Критическая ошибка парсинга: {e}")
        return None

def main():
    with open('products.json', 'r', encoding='utf-8') as f:
        products = json.load(f)
        
    print(f"Начинаем проверку {len(products)} товаров...")
    
    for p in products:
        name = p['name']
        url = p['url']
        target = p['target_price']
        
        print(f"\n--- Проверка: {name} ---")
        price = check_ceneo(url)
        
        if price is not None:
            print(f"Текущая цена: {price} zł (Цель: {target})")
            if price <= target:
                msg = (
                    f"🔥 <b>ВНИМАНИЕ! ЦЕНА УПАЛА!</b>\n\n"
                    f"<b>{name}</b>\n"
                    f"Цена: <b>{price} zł</b>\n"
                    f"Твоя цель: {target} zł\n"
                    f"Ссылка: {url}"
                )
                send_msg(msg)
            else:
                print("Цена выше целевой, уведомление не отправляем.")
        else:
            print("Не удалось получить цену (сайт заблокировал или структура изменилась).")
            
        time.sleep(3) # Увеличили паузу до 3 секунд

if __name__ == "__main__":
    main()
