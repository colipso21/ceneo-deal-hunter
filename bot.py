import requests
import json
import os
import time
import urllib.parse
import re

# Получаем базовые секреты
TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
CHAT_ID = os.getenv('CHAT_ID')

# УМНЫЙ ПОИСК КЛЮЧА JINA (ищем любую переменную со словом JINA)
JINA_KEY = None
for key, value in os.environ.items():
    if 'JINA' in key.upper() and ('KEY' in key.upper() or 'TOKEN' in key.upper()):
        JINA_KEY = value
        print(f"✅ Найден ключ Jina в переменной: {key}")
        break

if not JINA_KEY:
    safe_keys = [k for k in os.environ.keys() if not k.startswith('RUNNER_') and not k.startswith('GITHUB_')]
    print(f"❌ Ключ Jina НЕ найден! Видимые переменные: {safe_keys}")

def send_msg(text):
    """Отправка сообщения в Telegram"""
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
    """Поиск цены через Jina Reader + Ceneo"""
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
    
    try:
        print(f"Запрос к Jina для: {query}")
        r = requests.get(jina_api_url, headers=headers, timeout=20)
        
        if r.status_code != 200:
            print(f"Jina вернула ошибку {r.status_code}")
            return None
            
        text_content = r.text
        prices = []
        
        # Ищем паттерны цен (например: 1 234,56 zł)
        pattern = r'\d[\d\s.,]*zł'
