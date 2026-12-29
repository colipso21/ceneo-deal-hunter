import requests
import json
import os
import time
import urllib.parse
import re

TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
CHAT_ID = os.getenv('CHAT_ID')
JINA_KEY = os.getenv('JINA_API_KEY')

def send_msg(text):
    if not TOKEN or not CHAT_ID:
        print("Ошибка: Нет токена или Chat ID")
        return False
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML"}
    try:
        resp = requests.post(url, json=payload)
        print(f"Telegram ответ: {resp.status_code}")
        return resp.status_code == 200
    except Exception as e:
        print(f"Ошибка сети Telegram: {e}")
        return False

def get_price_via_jina(query):
    if not JINA_KEY:
        print("❌ Прерывание: Ключ Jina отсутствует")
        return None
    
    encoded_query = urllib.parse.quote(query)
    target_url = f"https://www.ceneo.pl/;szukaj={encoded_query}"
    jina_api_url = f"https://r.jina.ai/{target_url}"
    
    headers = {
        'Authorization': f'Bearer {JINA_KEY}',
        'X-With-Generated-Alt': 'true'
    }
    
    result_price = None
    try:
        print(f"Запрос к Jina для: {query}")
        r = requests.get(jina_api_url, headers=headers, timeout=20)
        
        if r.status_code != 200:
            print(f"Jina вернула ошибку {r.status_code}")
            return None
            
        text_content = r.text
        
        # 🔍 ОТЛАДКА: Выводим первые 600 символов ответа
        print(f"\n🔎 DEBUG: Первые 600 символов ответа Jina:")
        print(text_content[:600])
        print(f"🔎 DEBUG: Конец фрагмента\n")
        
        prices = []
        
        # ПАТТЕРН 1: Цены со знаком zł
        pattern_zl = r'\d[\d\s.,]*zł'
        matches_zl = re.findall(pattern_zl, text_content)
        for m in matches_zl:
            clean_str = re.sub(r'[^\d.,]', '', m).replace(',', '.')
            try:
                price_val = float(clean_str)
                if 50 < price_val < 100000:
                    prices.append(price_val)
            except ValueError:
                continue
        
        # ПАТТЕРН 2: Польский формат чисел без валюты
        if not prices:
            pattern_num = r'\b\d{1,3}(?:[\s.]?\d{3})*,\d{2}\b'
            matches_num = re.findall(pattern_num, text_content)
            for m in matches_num:
                clean_str = m.replace(' ', '').replace('.', '').replace(',', '.')
                try:
                    price_val = float(clean_str)
                    if 50 < price_val < 100000:
                        prices.append(price_val)
                except ValueError:
                    continue
        
        if prices:
            result_price = min(prices)
            print(f"✅ Найдено предложений: {len(prices)}. Мин. цена: {result_price} zł")
        else:
            print("⚠️ Цены не найдены ни по одному паттерну.")
            
    except Exception as e:
        print(f"Критическая ошибка Jina: {
