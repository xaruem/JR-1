"""Сайт + приём заявок. Заявка уходит в dental bot, врачу в личку (ID из ALLOWED_IDS).
Запускается вместе с ботом: python bot.py (см. Procfile)."""
import os, re, html, json, time, requests
from datetime import datetime
from zoneinfo import ZoneInfo
from flask import Flask, request, jsonify, send_from_directory
from catalog import money

BASE = os.path.dirname(os.path.abspath(__file__))
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ALLOWED_IDS = [int(x) for x in os.getenv("ALLOWED_IDS", "").replace(" ", "").split(",") if x]
DATA_DIR = os.getenv("DATA_DIR", BASE)
app = Flask(__name__, static_folder=None)   # отдаём только index.html и assets/
HITS = {}

@app.get("/")
def index():
    return send_from_directory(BASE, "index.html")

@app.get("/assets/<path:p>")
def assets(p):
    return send_from_directory(os.path.join(BASE, "assets"), p)

@app.post("/api/lead")
def lead():
    d = request.get_json(silent=True) or {}
    if d.get("website"):                                   # honeypot
        return jsonify(ok=True)
    ip = (request.headers.get("X-Forwarded-For") or request.remote_addr or "").split(",")[0].strip()
    now = time.time()
    hits = [t for t in HITS.get(ip, []) if now - t < 3600]
    if len(hits) >= 5:                                     # не больше 5 заявок в час с одного IP
        return jsonify(ok=False), 429
    HITS[ip] = hits + [now]
    name, phone = str(d.get("name", ""))[:80].strip(), str(d.get("phone", ""))[:30].strip()
    digits = re.sub(r"\D", "", phone)
    if len(name) < 2 or len(digits) < 9:
        return jsonify(ok=False), 400
    if len(digits) == 11 and digits[0] == "8":
        digits = "7" + digits[1:]
    e = lambda k, n=500: html.escape(str(d.get(k, ""))[:n]).strip()
    price = ""
    try:
        price = f" — {'от ' if d.get('from') else ''}{money(int(d['price']))} ₽"
    except Exception:
        pass
    note = e("note")
    t = datetime.now(ZoneInfo("Europe/Moscow"))
    text = (f"🦷 <b>Новая заявка</b>\n\n👤 {html.escape(name)}\n📞 {html.escape(phone)}\n"
            f"🩺 {e('service', 80) or '—'}{price}\n" + (f"💬 {note}\n" if note else "") +
            f"\n🕒 {t:%d.%m %H:%M} МСК · {e('lang', 2).upper() or 'RU'}" + (f" · {e('src', 20)}" if d.get("src") else ""))
    kb = {"inline_keyboard": [[{"text": "💬 Telegram", "url": f"https://t.me/+{digits}"},
                               {"text": "🟢 WhatsApp", "url": f"https://wa.me/{digits}"}],
                              [{"text": "✅ В работе", "callback_data": "lead:done"}]]}
    if not BOT_TOKEN or not ALLOWED_IDS:
        return jsonify(ok=False), 503
    sent = 0
    for uid in ALLOWED_IDS:
        try:
            r = requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage", timeout=10,
                              json={"chat_id": uid, "text": text, "parse_mode": "HTML", "reply_markup": kb})
            sent += r.ok
        except requests.RequestException:
            pass
    try:                                                   # копия заявок для будущей истории
        f = os.path.join(DATA_DIR, "leads.json")
        try: data = json.load(open(f, encoding="utf-8"))
        except Exception: data = []
        data.append({"date": t.isoformat(timespec="seconds"), "name": name, "phone": phone,
                     "service": d.get("service"), "note": d.get("note"), "sent": sent})
        json.dump(data, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception:
        pass
    return jsonify(ok=bool(sent)), (200 if sent else 502)

if __name__ == "__main__":
    app.run(port=int(os.getenv("PORT", 8000)))
