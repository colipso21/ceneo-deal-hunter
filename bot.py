import requests
from bs4 import BeautifulSoup
import json
import os
import re
import time

# Получаем секретные данные из настроек GitHub
TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
CHAT_ID = os.getenv('CHAT_ID')

def send_msg(text):
    """Функция отправки сообщения в Telegram"""
    if not TOKEN or not CHAT_ID:
        print("Ошибка: Не настроены TOKEN или CHAT_ID")
        return
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    try:
        requests.post(url, json={"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML"})
        print("Сообщение отправлено!")
    except Exception as e:
        print(f"Ошибка отправки: {e}")

def check_ceneo(url):
    """Функция поиска минимальной цены на Ceneo"""
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/5/7.36'}
    try:
        r = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(r.text, 'html.parser')
        
        # Ищем все цены на странице по паттерну "число zł"
        prices = []
        text = soup.get_text()
        
        # Регулярное выражение для поиска цен (например: 1 234,56 zł)
        pattern = re.compile(r'(\d{1,3}(?:\s?\d{3})*[.,]\d{2})\s*zł')
        matches = pattern.findall(text)
        
        for m in matches:
            clean = m.replace(' ', '').replace(',', '.')
            try:
                prices.append(float(clean))
            except:
                continue
                
        return min(prices) if prices else None
        
    except Exception as e:
        print(f"Ошибка парсинга: {e}")
        return None

def main():
    # Загружаем список товаров из файла
    with open('products.json', 'r', encoding='utf-8') as f:
        products = json.load(f)
        
    print(f"Начинаем проверку {len(products)} товаров...")
    
    for p in products:
        name = p['name']
        url = p['url']
        target = p['target_price']
        
        print(f"Проверяем: {name}")
        price = check_ceneo(url)
        
        if price is not None:
            print(f"Найдена цена: {price} zł")
            # Если цена ниже или равна целевой - шлем уведомление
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
                print("Цена пока выше целевой.")
        else:
            print("Не удалось получить цену.")
            
        time.sleep(2) # Пауза между запросами

if __name__ == "__main__":
    main()
