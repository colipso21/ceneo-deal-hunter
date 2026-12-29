import requests
import json
import os
import time
import re

TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
CHAT_ID = os.getenv('CHAT_ID')
JINA_KEY = os.getenv('JINA_API_KEY')

def send_msg(text):
    if not TOKEN or not CHAT_ID:
        print("ERROR: Missing Telegram credentials")
        return False
    
    url = "https://api.telegram.org/bot" + TOKEN + "/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML"}
    
    try:
        resp = requests.post(url, json=payload)
        print("Telegram status: " + str(resp.status_code))
        return resp.status_code == 200
    except Exception as e:
        print("Telegram network error: " + str(e))
        return False

def get_price_via_jina(product_url):
    if not JINA_KEY:
        print("ERROR: JINA_API_KEY is missing")
        return None
    
    jina_api_url = "https://r.jina.ai/" + product_url
    headers = {
        'Authorization': 'Bearer ' + JINA_KEY,
        'X-With-Generated-Alt': 'true'
    }
    
    result_price = None
    
    try:
        print("Requesting Jina for: " + product_url)
        r = requests.get(jina_api_url, headers=headers, timeout=20)
        
        if r.status_code != 200:
            print("Jina error status: " + str(r.status_code))
            return None
            
        text_content = r.text
        

