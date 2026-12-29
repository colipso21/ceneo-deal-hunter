import requests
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

def get_price_via_jina(query):
    # Формируем ссылку на поиск Ceneo
    encoded_query = urllib.parse.quote(query)
    ceneo_url = f"https://www.ceneo.pl/;szukaj={encoded_query}"
    
    # Используем Jina Reader для обхода защиты Ceneo
    # Jina зайдет на сайт как браузер и вернет чистый текст
    jina_url = f"https://r.jina.ai/{ceneo_url}"
    
    headers = {
        'X-With-Generated-Alt': 'true' # Опционально: улучшает описание картинок
    }
    
    try:
        print(f"Запрос через Jina Reader...")
        r = requests.get(jina_url, headers=headers, timeout=20)
        
        if r.status_code != 200:
            print(f"Jina вернула ошибку: {r.status_code}")
            return None
            
        text = r.text
        prices = []
        
        # Ищем цены в очищенном тексте
        # Jina обычно форматирует текст очень чисто, поэтому регулярка сработает отлично
        matches = re.findall(r'(\d{1,3}(?:\s?\d{3})*[.,]\d{2})\s*zł', text)
        
        for m in matches:
            clean = m.replace(' ', '').replace(',', '.')
            try:
                p = float(clean)
                # Фильтруем адекватные цены (от 50 до 100000 злотых)
                if 50 < p < 100000:
                    prices.append(p)
            except:
                continue
        
        if prices:
            min_p = min(prices)
            print(f"Найдено цен: {len(prices)}. Минимальная: {min_p} zł")
            return min_p
        else:
            print("Цены не найдены в ответе Jina.")
            # Для отладки можно раскомментировать следующую строку, чтобы видеть текст
            # print(text[:500]) 
            return None
            
    except Exception as e:
        print(f"Ошибка Jina: {e}")
        return None

def main():
    with open('products.json', 'r', encoding='utf-8') as f:
        products = json.load(f)
        
    print(f"Проверка {len(products)} товаров через Jina...")
    
    for p in products:
        name = p['name']
        target = p['target_price']
        
        print(f"\n--- {name} ---")
        price = get_price_via_jina(name)
        
        if price is not None:
            print(f"Текущая: {price}, Цель: {target}")
            if price <= target:
                msg = (
                    f"🔥 <b>СКИДКА НАЙДЕНА!</b>\n\n"
                    f"<b>{name}</b>\n"
                    f"Цена: <b>{price} zł</b>\n"
                    f"Цель: {target} zł\n"
                    f"Ссылка: https://www.ceneo.pl/;szukaj={urllib.parse.quote(name)}"
                )
                send_msg(msg)
        else:
            print("Не удалось получить цену.")
            
        time.sleep(3)

if __name__ == "__main__":
    main()
