import requests
import json
import os
import time
import urllib.parse
import re

TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
CHAT_ID = os.getenv('CHAT_ID')

# УМНЫЙ ПОИСК КЛЮЧА JINA
JINA_KEY = None
for key, value in os.environ.items():
    if 'JINA' in key.upper() and ('KEY' in key.upper() or 'TOKEN' in key.upper()):
        JINA_KEY = value
        print(f"✅ Найден ключ в переменной: {key}")
        break

if not JINA_KEY:
    all_keys = [k for k in os.environ.keys() if not k.startswith('RUNNER_') and not k.startswith('GITHUB_')]
    print(f"❌ Ключ Jina не найден! Доступные переменные: {all_keys}")

def send_msg(text):
    if not TOKEN or not CHAT_ID:
        print("Ошибка: Нет токена или ID")
        return
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    try:
