
import telebot
import asyncio
import edge_tts
from datetime import datetime
import threading
import json
import os
import requests
import time
from flask import Flask

app = Flask(__name__)
@app.route('/')
def home():
    return "Panah ishlayapti!"

BOT_KALIT = os.environ.get("BOT_KALIT")
GEMINI_KALIT = os.environ.get("GEMINI_KALIT")

bot = telebot.TeleBot(BOT_KALIT)

XOTIRA_FAYL = "panah_xotira.json"
SUHBAT_FAYL = "panah_suhbat.json"

xotira = {}
if os.path.exists(XOTIRA_FAYL):
    try:
        xotira = json.load(open(XOTIRA_FAYL, encoding="utf-8"))
    except:
        xotira = {}

suhbat = []
if os.path.exists(SUHBAT_FAYL):
    try:
        suhbat = json.load(open(SUHBAT_FAYL, encoding="utf-8"))
    except:
        suhbat = []

def saqlash():
    json.dump(xotira, open(XOTIRA_FAYL, "w", encoding="utf-8"), ensure_ascii=False)
    json.dump(suhbat, open(SUHBAT_FAYL, "w", encoding="utf-8"), ensure_ascii=False)

def gemini_sora(savol):
    modellar = ["gemini-3.5-flash-lite", "gemini-2.0-flash", "gemini-1.5-flash", "gemini-3-flash"]
    xotira_matn = "\n".join([f"- {k}: {v}" for k, v in list(xotira.items())[-5:]])
    suhbat_matn = "\n".join(suhbat[-6:])
    for model in modellar:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEMINI_KALIT}"
            data = {"contents": [{"parts": [{"text": f"Sen Panahsan, o'zbekcha gapiradigan do'stona yordamchi. Egang Ahmadillo. Qisqa javob ber.\nXotira:\n{xotira_matn}\nOldingi gaplar:\n{suhbat_matn}\nSavol: {savol}"}]}]}
            r = requests.post(url, json=data, timeout=60)
            js = r.json()
            if "candidates" not in js:
                time.sleep(2)
                continue
            parts = js["candidates"][0]["content"]["parts"]
            for p in parts:
                if "text" in p:
                    return p["text"]
            continue
        except:
            continue
    return "Hmm, hamma miyalarim band ekan. Yana bir bor so'rab ko'rgin."

def ovoz_yubor(chat_id, matn):
    try:
        qisqa = matn[:400]
        asyncio.run(edge_tts.Communicate(qisqa, "uz-UZ-MadinaNeural").save("yordamchi.mp3"))
        with open("yordamchi.mp3", "rb") as f:
            bot.send_voice(chat_id, f)
    except:
        pass

@bot.message_handler(commands=['eslab', 'xotira', 'tozalash'])
def buyruq(message):
    if "/tozalash" in message.text:
        xotira.clear()
        suhbat.clear()
        saqlash()
        bot.reply_to(message, "Xotiramni tozaladim!")
        return
    if "/xotira" in message.text:
        if not xotira:
            bot.reply_to(message, "Hozircha hech narsa eslab qolmadim.")
        else:
            matn = "Men eslab qolganlarim:\n"
            for k, v in xotira.items():
                matn += f"- {k}: {v}\n"
            bot.reply_to(message, matn)
        return
    if "/eslab" in message.text:
        try:
            matn = message.text.replace("/eslab", "").strip()
            kalit, javob = matn.split("->")
            xotira[kalit.strip().lower()] = javob.strip()
            saqlash()
            bot.reply_to(message, f"Esimda saqladim! '{kalit.strip()}' -> '{javob.strip()}'")
        except:
            bot.reply_to(message, "Shunday yoz: /eslab yoqtirgan narsam -> futbol")

@bot.message_handler(func=lambda m: True)
def hamma(message):
    savol = message.text
    s = savol.lower().strip()
    if s.startswith("/"):
        return
    suhbat.append(f"Foydalanuvchi: {savol}")
    if len(suhbat) > 20:
        suhbat.pop(0)
    if "salom" in s:
        javob = "Salom Ahmadillo! Yaxshi uxlab turdingmi? Energiya to'la, to'g'rimi?"
        bot.reply_to(message, javob)
        suhbat.append(f"Panah: {javob}")
        saqlash()
        threading.Thread(target=ovoz_yubor, args=(message.chat.id, javob)).start()
        return
    if "soat" in s:
        javob = f"Hozir soat {datetime.now().strftime('%H:%M')} bo'ldi."
        bot.reply_to(message, javob)
        suhbat.append(f"Panah: {javob}")
        saqlash()
        threading.Thread(target=ovoz_yubor, args=(message.chat.id, javob)).start()
        return
    bot.reply_to(message, "Xotiramga qarab o'ylayapman... 🧠")
    javob = gemini_sora(savol)
    suhbat.append(f"Panah: {javob}")
    saqlash()
    bot.reply_to(message, javob)
    threading.Thread(target=ovoz_yubor, args=(message.chat.id, javob)).start()

print("Bulutdagi Panah ishga tushdi!")
threading.Thread(target=lambda: bot.infinity_polling(), daemon=True).start()
app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
