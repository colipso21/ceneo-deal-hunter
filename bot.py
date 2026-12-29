import requests
import json
import os
import time
import urllib.parse
import re

TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
CHAT_ID = os.getenv('CHAT_ID')

# УМНЫЙ ПОИСК КЛЮЧА JINA
# Ищем любую переменную, содержащую 'JINA' и 'KEY' или 'TOKEN'
JINA_KEY = None
for key, value in os.environ.items():
    if 'JINA' in key.upper() and ('KEY' in key.upper() or 'TOKEN' in key.upper()):
        JINA_KEY = value
        print(f"✅ Найден ключ в переменной: {key}")
        break

if not JINA_KEY:
    # Если не нашли по имени, выводим список ВСЕХ переменных для отладки
    all_keys = [k for k in os.environ.keys() if not k.startswith('RUNNER_') and not k.startswith('GITHUB_')]
    print(f"❌ Ключ Jina не найден! Доступные переменные: {all_keys}")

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
    if not JINA_KEY:
        print("❌ Прерывание: Ключ Jina отсутствует.")
        return None
        
    encoded_query = urllib.parse.quote(query)
    ceneo_url = f"https://www.ceneo.pl/;szukaj={encoded_query}"
    jina_url = f"https://r.jina.ai/{ceneo_url}"
    
    headers = {
        'Authorization': f'Bearer {JINA_KEY}',
        'X-With-Generated-Alt': 'true'
    }
    
    try:
        print(f"Запрос через Jina Reader...")
        r = requests.get(jina_url, headers=headers, timeout=20)
        
        if r.status_code != 200:
            print(f"Jina ошибка {r.status_code}: {r.text[:150]}")
            return None
            
        text = r.text
        prices = []
        matches = re.findall(r'(\d{1,3}(?:\s
