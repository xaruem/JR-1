import html
import json
import logging
import threading
import os
from datetime import datetime
from zoneinfo import ZoneInfo

from telegram import InlineKeyboardMarkup, ReplyKeyboardMarkup, ReplyKeyboardRemove, Update
from telegram.constants import ParseMode
from telegram.ext import (Application, ApplicationHandlerStop, CallbackQueryHandler, CommandHandler,
                          ContextTypes, MessageHandler, TypeHandler, filters)

from catalog import CATALOG, SERVICES, money, service_button
from pdf_gen import build_invoice

logging.basicConfig(level=logging.INFO)

TOKEN = os.environ["BOT_TOKEN"]
# Ключевые ID через запятую: ALLOWED_IDS=123456789,987654321
ALLOWED_IDS = {int(x) for x in os.environ.get("ALLOWED_IDS", "").replace(" ", "").split(",") if x}
DATA_DIR = os.environ.get("DATA_DIR", ".")
VISITS_FILE = os.path.join(DATA_DIR, "visits.json")

BTN_NEW = "➕ Новый пациент"
BTN_HISTORY = "📋 История пациентов"
BTN_OK = "✅ Верно, продолжить"
BTN_RETRY = "✏️ Ввести заново"
BTN_BACK = "🔙 Назад к разделам"
BTN_BACK2 = "🔙 Вернуться к разделам"
BTN_DEL = "❌ Удалить услугу"
BTN_TOTAL = "📄 Итог и PDF"
BTN_CREATE = "✅ Да, создать PDF"

SERVICE_BTN = {service_button(n, p, f): n for items in CATALOG.values() for n, p, f in items}


def kb(rows):
    return ReplyKeyboardMarkup([[r] for r in rows], resize_keyboard=True)


START_KB = kb([BTN_NEW, BTN_HISTORY])


def total_of(items):
    return sum(SERVICES[n][0] * q for n, q in items.items())


def menu_kb(items):
    return kb(list(CATALOG) + [BTN_DEL, f"{BTN_TOTAL}  ({money(total_of(items))}₽)"])


def section_kb(section):
    return kb([service_button(n, p, f) for n, p, f in CATALOG[section]] + [BTN_BACK])


async def send(update, text, markup=None):
    await update.effective_message.reply_text(text, parse_mode=ParseMode.HTML, reply_markup=markup)


# ---------- доступ ----------
async def access_guard(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if user is None or user.id in ALLOWED_IDS:
        return
    if update.effective_message:
        await update.effective_message.reply_text("⛔ У вас нет доступа к этому боту.",
                                                  reply_markup=ReplyKeyboardRemove())
    raise ApplicationHandlerStop


# ---------- команды ----------
async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ctx.user_data.clear()
    await send(update, "👋 Добро пожаловать в бот Доктора Рахимова!", START_KB)


# /admin сейчас открывает то же главное меню (доступ только по ID)
async def admin(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    try:
        leads = json.load(open(os.path.join(DATA_DIR, "leads.json"), encoding="utf-8"))[-5:]
    except Exception:
        leads = []
    if leads:
        lines = "\n".join(f"• {l['date'][8:10]}.{l['date'][5:7]} {l['date'][11:16]} · <b>{html.escape(l['name'])}</b>"
                          f" · {html.escape(l['phone'])} · {html.escape(str(l.get('service') or '—'))}"
                          for l in reversed(leads))
        await send(update, "📥 <b>Последние заявки с сайта:</b>\n" + lines)
    else:
        await send(update, "📥 Заявок с сайта пока нет.")
    await start(update, ctx)


# ---------- основной поток ----------
async def on_text(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    t = update.effective_message.text.strip()
    ud = ctx.user_data
    step = ud.get("step")

    if t == BTN_NEW:
        ud.clear()
        ud["step"] = "name"
        await send(update, "Введите имя и фамилию пациента:", ReplyKeyboardRemove())
        return

    if t == BTN_HISTORY:
        await send(update, "📋 История пациентов — скоро будет доступна.", START_KB)
        return

    if step == "name":
        ud["name"] = t
        ud["step"] = "confirm"
        await send(update, f"Имя пациента: <b>{html.escape(t)}</b>\n\nВсё верно?",
                   kb([BTN_OK, BTN_RETRY]))
        return

    if step == "confirm":
        if t == BTN_OK:
            ud["step"] = "menu"
            ud["items"] = {}
            await send(update, f"✅ Пациент: <b>{html.escape(ud['name'])}</b>\n\nВыберите раздел:",
                       menu_kb(ud["items"]))
        elif t == BTN_RETRY:
            ud["step"] = "name"
            await send(update, "Введите имя и фамилию пациента:", ReplyKeyboardRemove())
        return

    if step != "menu":
        await send(update, "Нажмите кнопку ниже 👇", START_KB)
        return

    items = ud["items"]

    if t in CATALOG:
        await send(update, f"{t.split(' ', 1)[0]} <b>{t.split(' ', 1)[1]}</b> — выберите услугу:",
                   section_kb(t))
    elif t in (BTN_BACK, BTN_BACK2):
        ud.pop("delete_map", None)
        await send(update, "Выберите раздел:", menu_kb(items))
    elif t in SERVICE_BTN:
        name = SERVICE_BTN[t]
        items[name] = items.get(name, 0) + 1
        await send(update, f"✅ Добавлено: <b>{name}</b>")
    elif t == BTN_DEL:
        if not items:
            await send(update, "Список услуг пуст.", menu_kb(items))
            return
        ud["delete_map"] = {f"❌ {n} × {q}": n for n, q in items.items()}
        await send(update, "Выберите услугу для удаления:", kb(list(ud["delete_map"]) + [BTN_BACK]))
    elif t in ud.get("delete_map", {}):
        name = ud["delete_map"][t]
        items[name] -= 1
        if items[name] <= 0:
            del items[name]
        await send(update, f"🗑 Удалено: <b>{name}</b>")
        if items:
            ud["delete_map"] = {f"❌ {n} × {q}": n for n, q in items.items()}
            await send(update, "Выберите услугу для удаления:",
                       kb(list(ud["delete_map"]) + [BTN_BACK]))
        else:
            ud.pop("delete_map", None)
            await send(update, "Выберите раздел:", menu_kb(items))
    elif t.startswith(BTN_TOTAL):
        if not items:
            await send(update, "Сначала выберите хотя бы одну услугу.", menu_kb(items))
            return
        lines = "\n".join(f"• {n} × {q} = {money(SERVICES[n][0] * q)}₽" for n, q in items.items())
        await send(update,
                   f"👤 Пациент: <b>{html.escape(ud['name'])}</b>\n\n"
                   f"📋 <b>Выбранные услуги:</b>\n{lines}\n\n"
                   f"💰 <b>Итого: {money(total_of(items))}₽</b>\n\nПодтвердить и получить PDF?",
                   kb([BTN_CREATE, BTN_BACK2]))
    elif t == BTN_CREATE:
        await send(update, "⏳ Создаю PDF...", ReplyKeyboardRemove())
        name = ud["name"]
        pdf = build_invoice(name, items)
        safe = "_".join(name.split())
        msg = update.effective_message
        await msg.reply_document(document=pdf, filename=f"Счёт_{safe}.pdf",
                                 caption=f"📄 Счёт для пациента <b>{html.escape(name)}</b>",
                                 parse_mode=ParseMode.HTML)
        save_visit(update.effective_user.id, name, items)
        ud.clear()
        await send(update, "✅ Готово! Визит сохранён в историю.", START_KB)


async def lead_cb(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Кнопка «✅ В работе» под заявкой с сайта."""
    q = update.callback_query
    m = q.message
    if q.data != "lead:done" or "В работе" in (m.text or ""):
        await q.answer("Уже в работе" if q.data == "lead:done" else None)
        return
    who = html.escape(q.from_user.first_name or "—")
    t = datetime.now(ZoneInfo("Europe/Moscow"))
    kb = InlineKeyboardMarkup([m.reply_markup.inline_keyboard[0]])   # оставляем только кнопки связи
    await q.edit_message_text(f"{m.text_html}\n\n✅ <b>В работе</b> · {who} · {t:%H:%M}",
                              parse_mode=ParseMode.HTML, reply_markup=kb)
    await q.answer("Отмечено")


def save_visit(user_id, name, items):
    try:
        data = json.load(open(VISITS_FILE, encoding="utf-8"))
    except Exception:
        data = []
    data.append({"date": datetime.now(ZoneInfo("Europe/Moscow")).isoformat(timespec="seconds"),
                 "user_id": user_id, "patient": name, "items": items, "total": total_of(items)})
    with open(VISITS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


def main():
    from server import app as site
    port = int(os.environ.get("PORT", "8000"))
    threading.Thread(target=lambda: site.run(host="0.0.0.0", port=port, use_reloader=False),
                     daemon=True).start()                      # сайт + /api/lead в соседнем потоке
    app = Application.builder().token(TOKEN).build()
    app.add_handler(TypeHandler(Update, access_guard), group=-1)
    app.add_handler(CallbackQueryHandler(lead_cb, pattern="^lead:"))
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    app.run_polling()


if __name__ == "__main__":
    main()
