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
        print("ERROR: No Telegram credentials")
        return False
    
    url = "https://api.telegram.org/bot" + TOKEN + "/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML"}
    
    try:
        resp = requests.post(url, json=payload)
        print("Telegram status: " + str(resp.status_code))
        return resp.status_code == 200
    except Exception as e:
        print("Telegram error: " + str(e))
        return False

def get_price_via_jina(product_url):
    if not JINA_KEY:
        print("ERROR: JINA_API_KEY is missing")
        return None
    
    # ИСПРАВЛЕНИЕ: Параметры идут ПОСЛЕ ссылки на Jina API, а не после product_url
    # Формат: https://r.jina.ai/[ЦЕЛЕВАЯ_ССЫЛКА]?параметры_jina
    jina_api_url = "https://r.jina.ai/" + product_url + "?timeout=15&waitForSelector=.price__value"
    
    headers = {
        'Authorization': 'Bearer ' + JINA_KEY,
        'X-With-Generated-Alt': 'true'
    }
    
    result_price = None
    error_occurred = False
    
    try:
        print("Requesting Jina for: " + product_url)
        print("Full Jina URL: " + jina_api_url) # Для проверки в логах
        
        r = requests.get(jina_api_url, headers=headers, timeout=30)
        
        if r.status_code != 200:
            print("Jina error status: " + str(r.status_code))
            error_occurred = True
            
    except Exception as e:
        print("Connection error: " + str(e))
        error_occurred = True
    
    if error_occurred:
        return None
        
    text_content = r.text
    
    # DEBUG: Выводим начало текста
    print("--- DEBUG START (First 600 chars) ---")
    print(text_content[:600])
    print("--- DEBUG END ---")
    
    prices = []
    
    # ПАТТЕРН 1: Цены рядом с zł/zl
    simple_pattern = r'(\d[\d\s.,]*)\s*z[łl]'
    matches_simple = re.findall(simple_pattern, text_content)
    
    for m in matches_simple:
        clean_str = re.sub(r'[^\d.,]', '', m).replace(',', '.')
        try:
            price_val = float(clean_str)
            if 50 < price_val < 500000:
                prices.append(price_val)
        except ValueError:
            continue
    
    # ПАТТЕРН 2: Резервный поиск польских чисел
    if not prices:
        pattern_num = r'\b\d{1,3}(?:[\s.]?\d{3})*,\d{2}\b'
        matches_num = re.findall(pattern_num, text_content)
        for m in matches_num:
            clean_str = m.replace(' ', '').replace('.', '').replace(',', '.')
            try:
                price_val = float(clean_str)
                if 50 < price_val < 500000:
                    prices.append(price_val)
            except ValueError:
                continue
    
    if prices:
        result_price = min(prices)
        print("SUCCESS: Found " + str(len(prices)) + " prices. Min: " + str(result_price) + " zl")
    else:
        print("WARNING: No prices found in text.")
        
    return result_price

def main():
    products = []
    try:
        with open('products.json', 'r', encoding='utf-8') as f:
            products = json.load(f)
    except Exception as e:
        print("ERROR reading products.json: " + str(e))
        return
        
    print("Starting check for " + str(len(products)) + " products...")
    
    for product in products:
        name = product.get('name', 'Unknown')
        target_price = product.get('target_price', 0)
        product_url = product.get('url', '')
        
        if not product_url:
            print("Skipping " + name + ": No URL provided")
            continue
            
        print("\n--- Checking: " + name + " ---")
        current_price = get_price_via_jina(product_url)
        
        if current_price is not None:
            print("Current: " + str(current_price) + " zl | Target: " + str(target_price) + " zl")
            
            if current_price <= target_price:
                message = (
                    "🔥 <b>DISCOUNT FOUND!</b>\n\n"
                    "<b>" + name + "</b>\n"
                    "Price: <b>" + str(current_price) + " zł</b>\n"
                    "Target: " + str(target_price) + " zł\n"
                    "Link: " + product_url
                )
                send_msg(message)
            else:
                print("Price is higher than target (" + str(target_price) + ").")
        else:
            print("Failed to get price.")
            
        time.sleep(3)

if __name__ == "__main__":
    main()
