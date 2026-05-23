import telebot
from telebot import types
import pywhatkit
import pyautogui
import time
import os
import pyttsx3
import ctypes
import cv2
import sounddevice as sd
import scipy.io.wavfile as wav
import numpy as np
import json
import threading
import webbrowser
import google.generativeai as genai
from dotenv import load_dotenv  # استدعاء مكتبة تحميل متغيرات البيئة

# تحميل الإعدادات من ملف .env
load_dotenv()

# ================= إعدادات البوت الآمنة =================
API_TOKEN = os.getenv('TELEGRAM_TOKEN')
GEMINI_KEY = os.getenv('GEMINI_API_KEY')

bot = telebot.TeleBot(API_TOKEN)
engine = pyttsx3.init()

# تنظيف الاتصال
try:
    bot.remove_webhook()
except:
    pass

# إعداد الذكاء الاصطناعي
try:
    genai.configure(api_key=GEMINI_KEY)
    model = genai.GenerativeModel('gemini-1.5-flash')
    ai_available = True
    print("🧠 JARVIS AI Online")
except:
    ai_available = False
    print("⚠️ AI Error")

watch_mode = False

# ==========================================
# ☕ منع الكمبيوتر من النوم (وضع الأرق)
# ==========================================
def prevent_sleep():
    # منع الشاشة والنظام من النوم تلقائياً
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000003)

prevent_sleep()
print("✅ JARVIS RUNNING (ANTI-SLEEP ACTIVE) ☕🚀")

# ==========================================
# 💾 البيانات والذاكرة
# ==========================================
def load_contacts():
    try:
        with open("contacts.json", "r", encoding='utf-8') as f: return json.load(f)
    except: return {}
contacts = load_contacts()

def save_contact_to_file(data):
    with open("contacts.json", "w", encoding='utf-8') as f: json.dump(data, f, ensure_ascii=False)

# --- الترحيب ---
@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    help_text = """
🤖 **أهلاً سيدي.. جارفس (النسخة الأصلية + مانع النوم) في الخدمة!**

☕ **تنبيه:** الكمبيوتر لن ينطفئ (Sleep) طالما البوت يعمل.

🎛 **للتحكم السريع:** اكتب /menu

🎧 **ميديا:** /yt [بحث] - /anghami
🚨 **حماية:** /watch - /stop
💾 **ذاكرة:** /save [الاسم] [الرقم] - /delete - /list
📞 **تواصل:** /whatsapp
🕵️‍♂️ **تجسس:** /cam - /record - /screen
🛋️ **تحكم:** /shutdown - /virus - /launch

🗣️ **للدردشة:** كلمني في أي وقت!
    """
    bot.reply_to(message, help_text)

# ==========================================
# 🎛 القائمة والتحكم
# ==========================================
@bot.message_handler(commands=['menu'])
def show_menu(message):
    markup = types.InlineKeyboardMarkup(row_width=2)
    btn_yt = types.InlineKeyboardButton("📺 يوتيوب", callback_data='yt')
    btn_watch = types.InlineKeyboardButton("🛡️ تشغيل الحارس", callback_data='watch_on')
    btn_stop = types.InlineKeyboardButton("🛑 إيقاف الحارس", callback_data='watch_off')
    btn_cam = types.InlineKeyboardButton("📸 كاميرا", callback_data='cam')
    markup.add(btn_yt, btn_watch, btn_stop, btn_cam)
    bot.reply_to(message, "🎛 **لوحة التحكم:**", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data in ['yt', 'watch_on', 'watch_off', 'cam'])
def handle_menu_query(call):
    global watch_mode
    
    if call.data == 'yt':
        webbrowser.open("https://youtube.com")
        bot.answer_callback_query(call.id, "تم")
        
    elif call.data == 'watch_on':
        watch_mode = True
        threading.Thread(target=monitor_movement, args=(call.message.chat.id,)).start()
        bot.answer_callback_query(call.id, "تم التفعيل")
        bot.edit_message_text("🛡️ الحارس: **يعمل**", call.message.chat.id, call.message.message_id)
        
    elif call.data == 'watch_off':
        watch_mode = False
        bot.answer_callback_query(call.id, "تم الإيقاف")
        bot.edit_message_text("🛑 الحارس: **متوقف**", call.message.chat.id, call.message.message_id)

    elif call.data == 'cam':
        cap = cv2.VideoCapture(2); ret, f = cap.read(); cap.release()
        if ret: 
            cv2.imwrite('c.jpg', f)
            bot.send_photo(call.message.chat.id, open('c.jpg', 'rb'))
            bot.answer_callback_query(call.id, "تم التصوير")

# ==========================================
# ⚡ الأوامر الأساسية
# ==========================================

# 💾 جهات الاتصال
@bot.message_handler(commands=['save'])
def save_contact(message):
    try:
        parts = message.text.split()
        if len(parts) < 3: return bot.reply_to(message, "❌ /save الاسم الرقم")
        contacts[parts[1]] = parts[2]
        save_contact_to_file(contacts)
        bot.reply_to(message, "✅ تم الحفظ")
    except: pass

@bot.message_handler(commands=['delete'])
def delete_contact(message):
    try:
        name = message.text.split()[1]
        if name in contacts:
            del contacts[name]; save_contact_to_file(contacts)
            bot.reply_to(message, "🗑️ تم الحذف")
    except: pass

@bot.message_handler(commands=['list'])
def list_contacts(message):
    res = "📒 **جهات الاتصال:**\n"
    for k, v in contacts.items(): res += f"👤 {k}: {v}\n"
    bot.reply_to(message, res if contacts else "فارغة")

# 📞 واتساب
@bot.message_handler(commands=['whatsapp'])
def whatsapp(message):
    msg = bot.reply_to(message, "📞 ابعتلي الاسم أو الرقم:")
    bot.register_next_step_handler(msg, lambda m: [
        bot.reply_to(m, "📝 اكتب الرسالة:"), 
        bot.register_next_step_handler(m, lambda t: [
            pywhatkit.sendwhatmsg_instantly(contacts.get(m.text, m.text), t.text, 20), 
            pyautogui.press('enter'), 
            bot.reply_to(m, "✅ جاري الإرسال...")
        ])
    ])

# 🎵 ميديا وتجسس
@bot.message_handler(commands=['yt'])
def open_yt(m): webbrowser.open("https://youtube.com")

@bot.message_handler(commands=['anghami'])
def open_ang(m): webbrowser.open("https://play.anghami.com")

@bot.message_handler(commands=['watch'])
def w(m): 
    global watch_mode; watch_mode=True
    threading.Thread(target=monitor_movement, args=(m.chat.id,)).start()
    bot.reply_to(m, "👀 الحارس يعمل")

@bot.message_handler(commands=['stop'])
def s(m): 
    global watch_mode; watch_mode=False
    bot.reply_to(m, "🛑 توقف الحارس")

@bot.message_handler(commands=['cam'])
def c(m): 
    cap=cv2.VideoCapture(0); ret,f=cap.read(); cap.release()
    if ret: cv2.imwrite('c.jpg',f); bot.send_photo(m.chat.id, open('c.jpg','rb'))

@bot.message_handler(commands=['screen'])
def sc(m): pyautogui.screenshot('s.png'); bot.send_photo(m.chat.id, open('s.png', 'rb'))

@bot.message_handler(commands=['record'])
def rec(m):
    bot.reply_to(m, "🎙️ تسجيل 5 ثواني...")
    fs=44100; r=sd.rec(int(5*fs), samplerate=fs, channels=2); sd.wait()
    wav.write('r.wav', fs, r)
    bot.send_voice(m.chat.id, open('r.wav', 'rb'))

@bot.message_handler(commands=['shutdown'])
def off(m): os.system("shutdown /s /t 5")

@bot.message_handler(commands=['virus'])
def vir(m): ctypes.windll.user32.MessageBoxW(0, "System Hacked!", "Alert", 0x10)

@bot.message_handler(commands=['launch'])
def launch(m): os.system('start chrome')

# كود الحارس (CV2)
def monitor_movement(chat_id):
    global watch_mode
    cap = cv2.VideoCapture(0)
    ret, frame1 = cap.read()
    if not ret: return
    gray1 = cv2.cvtColor(frame1, cv2.COLOR_BGR2GRAY)
    gray1 = cv2.GaussianBlur(gray1, (21, 21), 0)
    while watch_mode:
        ret, frame2 = cap.read()
        if not ret: break
        gray2 = cv2.cvtColor(frame2, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.GaussianBlur(gray2, (21, 21), 0)
        diff = cv2.absdiff(gray1, gray2)
        thresh = cv2.threshold(diff, 30, 255, cv2.THRESH_BINARY)[1]
        dilated = cv2.dilate(thresh, None, iterations=2)
        if cv2.countNonZero(dilated) > 5000:
            cv2.imwrite('intruder.jpg', frame2)
            with open('intruder.jpg', 'rb') as p: bot.send_photo(chat_id, p, caption="🚨 حركة!")
            engine.say("Intruder!"); engine.runAndWait(); time.sleep(4)
            ret, frame1 = cap.read()
            gray1 = cv2.cvtColor(frame1, cv2.COLOR_BGR2GRAY)
            gray1 = cv2.GaussianBlur(gray1, (21, 21), 0)
        time.sleep(0.1)
    cap.release()

@bot.message_handler(func=lambda message: True)
def chat_with_ai(message):
    if message.text.startswith('/'): return 
    bot.send_chat_action(message.chat.id, 'typing')
    try:
        response = model.generate_content(message.text)
        bot.reply_to(message, response.text)
    except:
        bot.reply_to(message, "🤖 (مشغول حالياً)")

bot.infinity_polling()