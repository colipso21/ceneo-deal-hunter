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

def get_price_via_jina(query):
    if not JINA_KEY:
        print("ERROR: JINA_API_KEY is missing")
        return None
    
    # ИСПРАВЛЕНИЕ: Используем quote_plus вместо quote
    # Это заменит пробелы на '+', что правильно для Ceneo
    encoded_query = urllib.parse.quote_plus(query)
    target_url = "https://www.ceneo.pl/;szukaj=" + encoded_query
    jina_api_url = "https://r.jina.ai/" + target_url
    
    headers = {
        'Authorization': 'Bearer ' + JINA_KEY,
        'X-With-Generated-Alt': 'true'
    }
    
    result_price = None
    try:
        print("Requesting Jina for: " + query)
        print("Target URL: " + target_url)  # Для проверки в логах
        
        r = requests.get(jina_api_url, headers=headers, timeout=20)
        
        if r.status_code != 200:
            print("Jina error status: " + str(r.status_code))
            return None
            
        text_content = r.text
        
        # DEBUG: Print first 600 chars to verify content
        print("--- DEBUG START (First 600 chars) ---")
        print(text_content[:600])
        print("--- DEBUG END ---")
        
        prices = []
        
        # PATTERN 1: Prices with 'zł'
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
        
        # PATTERN 2: Polish number format without currency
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
            print("SUCCESS: Found " + str(len(prices)) + " prices. Min: " + str(result_price) + " zl")
        else:
            print("WARNING: No prices found in text.")
            
    except Exception as e:
        print("CRITICAL JINA ERROR: " + str(e))
        
    return result_price

def main():
    with open('products.json', 'r', encoding='utf-8') as f:
        products = json.load(f)
        
    print("Starting check for " + str(len(products)) + " products...")
    
    for product in products:
        name = product['name']
        target_price = product['target_price']
        
        print("\n--- Checking: " + name + " ---")
        current_price = get_price_via_jina(name)
        
        if current_price is not None:
            print("Current: " + str(current_price) + " zl | Target: " + str(target_price) + " zl")
            if current_price <= target_price:
                message = (
                    "🔥 <b>DISCOUNT FOUND!</b>\n\n"
                    "<b>" + name + "</b>\n"
                    "Price: <b>" + str(current_price) + " zł</b>\n"
                    "Target: " + str(target_price) + " zł\n"
                    "Link: https://www.ceneo.pl/;szukaj=" + urllib.parse.quote_plus(name)
                )
                send_msg(message)
            else:
                print("Price is higher than target.")
        else:
            print("Failed to get price.")
            
        time.sleep(3)

if __name__ == "__main__":
    main()
