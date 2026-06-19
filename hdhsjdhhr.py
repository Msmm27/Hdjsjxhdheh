import requests
import json
import time
import os

# ===== КОНФИГ =====
BOT_TOKEN = '8691315497:AAE5JuMOGKrQNLEmr-YckUJvNRhwoDB6AU4'
CHAT_IDS = ['7950533047', '5878306177']
LOG_FILE = 'visits.log'
OFFSET_FILE = 'offset.txt'
# ==================

def get_updates(offset=0):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/getUpdates?timeout=30&offset={offset + 1}"
    try:
        r = requests.get(url, timeout=30)
        return r.json().get('result', [])
    except:
        return []

def send_message(chat_id, text, keyboard=None):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = {'chat_id': chat_id, 'text': text, 'parse_mode': 'HTML'}
    if keyboard:
        data['reply_markup'] = json.dumps(keyboard)
    try:
        requests.post(url, data=data)
    except:
        pass

def answer_callback(callback_id):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/answerCallbackQuery"
    try:
        requests.post(url, data={'callback_query_id': callback_id})
    except:
        pass

def send_menu(chat_id):
    kb = {
        'inline_keyboard': [
            [{'text': '📊 За день', 'callback_data': 'daily'}, {'text': '📈 За час', 'callback_data': 'hourly'}],
            [{'text': '📅 За месяц', 'callback_data': 'monthly'}, {'text': '📊 Вся статистика', 'callback_data': 'total'}]
        ]
    }
    send_message(chat_id, "🤖 <b>Статистика TENDO</b>\n\nВыберите отчёт:", kb)

def get_stats(chat_id, period):
    if not os.path.exists(LOG_FILE):
        send_message(chat_id, f"📊 {period}: 0 посетителей")
        return
    
    with open(LOG_FILE, 'r') as f:
        lines = f.readlines()
    
    now = time.time()
    today = time.strftime('%Y-%m-%d')
    month_start = time.strftime('%Y-%m-01')
    
    count = 0
    unique = set()
    first = None
    
    for line in lines:
        try:
            data = json.loads(line.strip())
            t = data.get('time', '')
            if not t:
                continue
            
            ts = time.mktime(time.strptime(t, '%Y-%m-%d %H:%M:%S'))
            
            if period == 'hour' and ts >= now - 3600:
                count += 1
            elif period == 'day' and t.startswith(today):
                count += 1
                unique.add(data.get('userAgent', ''))
            elif period == 'month' and t.startswith(month_start):
                count += 1
                unique.add(data.get('userAgent', ''))
            elif period == 'total':
                count += 1
                unique.add(data.get('userAgent', ''))
                if not first:
                    first = t
        except:
            pass
    
    if period == 'hour':
        send_message(chat_id, f"📈 <b>ЗА ЧАС</b>\n🕒 {time.strftime('%H:%M')}\n━━━━━━━━━━━━\n👥 {count}")
    elif period == 'day':
        send_message(chat_id, f"📊 <b>ЗА ДЕНЬ</b>\n📅 {time.strftime('%d.%m.%Y')}\n━━━━━━━━━━━━\n👥 {count}\n👤 {len(unique)}")
    elif period == 'month':
        days = int(time.strftime('%d'))
        avg = round(count / days) if days > 0 else 0
        send_message(chat_id, f"📅 <b>ЗА МЕСЯЦ</b>\n📆 {time.strftime('%B %Y')}\n━━━━━━━━━━━━\n👥 {count}\n👤 {len(unique)}\n🔄 {avg}/день")
    elif period == 'total':
        first_str = time.strftime('%d.%m.%Y %H:%M', time.strptime(first, '%Y-%m-%d %H:%M:%S')) if first else '—'
        send_message(chat_id, f"📊 <b>ВСЯ СТАТИСТИКА</b>\n━━━━━━━━━━━━\n👥 {count}\n👤 {len(unique)}\n🕐 {first_str}")

print("🤖 Бот запущен!")

while True:
    try:
        offset = int(open(OFFSET_FILE).read()) if os.path.exists(OFFSET_FILE) else 0
        updates = get_updates(offset)
        
        for u in updates:
            if 'message' in u:
                chat_id = u['message']['chat']['id']
                text = u['message'].get('text', '')
                
                if str(chat_id) not in CHAT_IDS:
                    send_message(chat_id, "⛔ Нет доступа")
                    continue
                
                if text == '/start':
                    send_menu(chat_id)
                elif text in ['📊 За день', '/day']:
                    get_stats(chat_id, 'day')
                elif text in ['📈 За час', '/hour']:
                    get_stats(chat_id, 'hour')
                elif text in ['📅 За месяц', '/month']:
                    get_stats(chat_id, 'month')
                elif text in ['📊 Вся статистика', '/total']:
                    get_stats(chat_id, 'total')
                else:
                    send_menu(chat_id)
                
                open(OFFSET_FILE, 'w').write(str(u['update_id'] + 1))
            
            elif 'callback_query' in u:
                cb = u['callback_query']
                chat_id = cb['message']['chat']['id']
                data = cb['data']
                
                if str(chat_id) not in CHAT_IDS:
                    answer_callback(cb['id'])
                    continue
                
                answer_callback(cb['id'])
                
                if data == 'daily':
                    get_stats(chat_id, 'day')
                elif data == 'hourly':
                    get_stats(chat_id, 'hour')
                elif data == 'monthly':
                    get_stats(chat_id, 'month')
                elif data == 'total':
                    get_stats(chat_id, 'total')
                
                open(OFFSET_FILE, 'w').write(str(u['update_id'] + 1))
        
        time.sleep(3)
        
    except Exception as e:
        print(f"Ошибка: {e}")
        time.sleep(10)