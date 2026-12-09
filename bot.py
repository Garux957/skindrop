import os
import random
import sqlite3
import logging
from telegram import Update, LabeledPrice, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    PreCheckoutQueryHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

logging.basicConfig(level=logging.INFO)
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

CASES = {
    "starter": {
        "name": "📦 Базовый кейс",
        "price": 25,
        "items": [
            {"name": "🧸 Мишка (15 ⭐)", "value": 15, "weight": 75.0, "gift_id": "5170145012310081615"},
            {"name": "💝 Сердечко (15 ⭐)", "value": 15, "weight": 15.0, "gift_id": "5170233102089322756"},
            {"name": "🌹 Роза (25 ⭐)", "value": 25, "weight": 7.0, "gift_id": "5168103777563050263"},
            {"name": "🎂 Торт (50 ⭐)", "value": 50, "weight": 2.5, "gift_id": "5170144170496491616"},
            {"name": "🏆 Кубок (100 ⭐)", "value": 100, "weight": 0.5, "gift_id": "5168043875654172773"},
        ],
    },
    "medium": {
        "name": "🔥 Огненный кейс",
        "price": 75,
        "items": [
            {"name": "🌹 Роза (25 ⭐)", "value": 25, "weight": 60.0, "gift_id": "5168103777563050263"},
            {"name": "🎂 Торт (50 ⭐)", "value": 50, "weight": 25.0, "gift_id": "5170144170496491616"},
            {"name": "🏆 Кубок (100 ⭐)", "value": 100, "weight": 10.0, "gift_id": "5168043875654172773"},
            {"name": "💍 Кольцо (100 ⭐)", "value": 100, "weight": 4.0, "gift_id": "5170690322832818290"},
            {"name": "💎 Бриллиант (500 ⭐)", "value": 500, "weight": 1.0, "gift_id": "5170521118301225164"},
        ],
    },
    "elite": {
        "name": "💎 Элитный NFT кейс",
        "price": 250,
        "items": [
            {"name": "🏆 Кубок (100 ⭐)", "value": 100, "weight": 55.0, "gift_id": "5168043875654172773"},
            {"name": "💍 Кольцо (100 ⭐)", "value": 100, "weight": 25.0, "gift_id": "5170690322832818290"},
            {"name": "💎 Бриллиант (500 ⭐)", "value": 500, "weight": 15.0, "gift_id": "5170521118301225164"},
            {"name": "🧢 Редкий NFT Подарок", "value": 1000, "weight": 4.5, "gift_id": None},
            {"name": "🐸 Легендарный NFT (Pepe/Cap)", "value": 2500, "weight": 0.5, "gift_id": None},
        ],
    },
}
def init_db():
    with sqlite3.connect("giftcase.db") as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, balance INTEGER DEFAULT 0)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS inventory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                item_name TEXT,
                item_value INTEGER,
                gift_id TEXT,
                status TEXT DEFAULT 'active'
            )
        """)

def get_balance(user_id: int) -> int:
    with sqlite3.connect("giftcase.db") as conn:
        conn.execute("INSERT OR IGNORE INTO users (user_id, balance) VALUES (?, 0)", (user_id,))
        row = conn.execute("SELECT balance FROM users WHERE user_id = ?", (user_id,)).fetchone()
        return row[0] if row else 0

def change_balance(user_id: int, delta: int):
    with sqlite3.connect("giftcase.db") as conn:
        conn.execute("INSERT OR IGNORE INTO users (user_id, balance) VALUES (?, 0)", (user_id,))
        conn.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (delta, user_id))

def add_item(user_id: int, item: dict):
    with sqlite3.connect("giftcase.db") as conn:
        conn.execute(
            "INSERT INTO inventory (user_id, item_name, item_value, gift_id) VALUES (?, ?, ?, ?)",
            (user_id, item["name"], item["value"], item["gift_id"]),
        )

def get_inventory(user_id: int):
    with sqlite3.connect("giftcase.db") as conn:
        return conn.execute(
            "SELECT id, item_name, item_value, gift_id FROM inventory WHERE user_id = ? AND status = 'active'",
            (user_id,),
        ).fetchall()

def main_menu(balance: int):
    keyboard = [
        [InlineKeyboardButton("📦 Базовый — 25 ⭐", callback_data="case_starter")],
        [InlineKeyboardButton("🔥 Огненный — 75 ⭐", callback_data="case_medium")],
        [InlineKeyboardButton("💎 Элитный NFT — 250 ⭐", callback_data="case_elite")],
        [InlineKeyboardButton(f"🎒 Мой инвентарь | Баланс: {balance} ⭐", callback_data="inventory")],
    ]
    return InlineKeyboardMarkup(keyboard)

def roll_case(case_key: str) -> dict:
    items = CASES[case_key]["items"]
    weights = [i["weight"] for i in items]
    return random.choices(items, weights=weights, k=1)[0]

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    bal = get_balance(user_id)
    await update.message.reply_text(
        "🎰 **Добро пожаловать в GiftCase!**\n\n"
        "Открывай кейсы за Telegram Stars и выигрывай подарки и NFT!\nВыбери кейс ниже:",
        reply_markup=main_menu(bal),
        parse_mode="Markdown",
    )
async def show_inventory(query, user_id: int):
    items = get_inventory(user_id)
    if not items:
        await query.edit_message_text("🎒 Твой инвентарь пуст.", reply_markup=main_menu(get_balance(user_id)))
        return
    buttons = []
    for inv_id, name, val, _ in items[:10]:
        sell_price = int(val * 0.8)
        buttons.append([
            InlineKeyboardButton(f"📤 Вывести {name}", callback_data=f"claim_{inv_id}"),
            InlineKeyboardButton(f"♻️ Продать ({sell_price} ⭐)", callback_data=f"sell_{inv_id}"),
        ])
    buttons.append([InlineKeyboardButton("⬅️ Назад", callback_data="back_main")])
    await query.edit_message_text("🎒 **Твой инвентарь:**", reply_markup=InlineKeyboardMarkup(buttons), parse_mode="Markdown")

async def handle_callbacks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    data = query.data

    if data == "back_main":
        await query.answer()
        await query.edit_message_text("Выбери кейс:", reply_markup=main_menu(get_balance(user_id)))

    elif data.startswith("case_"):
        await query.answer()
        case_key = data.split("_")[1]
        case = CASES[case_key]
        bal = get_balance(user_id)
        items_text = "\n".join([f"• {i['name']} — {i['weight']}%" for i in case["items"]])
        buttons = [[InlineKeyboardButton(f"💳 Открыть за {case['price']} ⭐", callback_data=f"pay_{case_key}")]]
        if bal >= case["price"]:
            buttons.append([InlineKeyboardButton(f"💰 С баланса ({bal} ⭐)", callback_data=f"balopen_{case_key}")])
        buttons.append([InlineKeyboardButton("⬅️ Назад", callback_data="back_main")])
        await query.edit_message_text(f"**{case['name']}**\n\n🎁 **Дроп:**\n{items_text}", reply_markup=InlineKeyboardMarkup(buttons), parse_mode="Markdown")

    elif data.startswith("pay_"):
        await query.answer()
        case_key = data.split("_")[1]
        case = CASES[case_key]
        await context.bot.send_invoice(query.message.chat_id, case["name"], f"Открытие {case['name']}", f"buy_{case_key}", "", "XTR", [LabeledPrice(case["name"], case["price"])])

    elif data.startswith("balopen_"):
        case_key = data.split("_")[1]
        case = CASES[case_key]
        if get_balance(user_id) < case["price"]:
            await query.answer("Мало звёзд!", show_alert=True)
            return
        await query.answer()
        change_balance(user_id, -case["price"])
        won = roll_case(case_key)
        add_item(user_id, won)
        await query.edit_message_text(f"🎉 Выпало: **{won['name']}**!", reply_markup=main_menu(get_balance(user_id)), parse_mode="Markdown")

    elif data == "inventory":
        await query.answer()
        await show_inventory(query, user_id)

    elif data.startswith("sell_"):
        inv_id = int(data.split("_")[1])
        with sqlite3.connect("giftcase.db") as conn:
            row = conn.execute("SELECT item_value FROM inventory WHERE id = ? AND user_id = ? AND status = 'active'", (inv_id, user_id)).fetchone()
            if row:
                sp = int(row[0] * 0.8)
                conn.execute("UPDATE inventory SET status = 'sold' WHERE id = ?", (inv_id,))
                change_balance(user_id, sp)
                await query.answer(f"Продано за {sp} ⭐!", show_alert=True)
        await show_inventory(query, user_id)

    elif data.startswith("claim_"):
        inv_id = int(data.split("_")[1])
        with sqlite3.connect("giftcase.db") as conn:
            row = conn.execute("SELECT item_name, gift_id FROM inventory WHERE id = ? AND user_id = ? AND status = 'active'", (inv_id, user_id)).fetchone()
            if not row:
                return
            name, gift_id = row
            if gift_id:
                try:
                    await context.bot.send_gift(user_id=user_id, gift_id=gift_id)
                    conn.execute("UPDATE inventory SET status = 'claimed' WHERE id = ?", (inv_id,))
                    await query.answer("✅ Подарок отправлен!", show_alert=True)
                except Exception as e:
                    logging.error(f"send_gift error: {e}")
                    await query.answer("Админ скоро выдаст подарок!", show_alert=True)
                    if ADMIN_ID:
                        await context.bot.send_message(ADMIN_ID, f"⚠️ Выдать {name} юзеру {user_id}")
            else:
                conn.execute("UPDATE inventory SET status = 'pending_nft' WHERE id = ?", (inv_id,))
                await query.answer("💎 Заявка на вывод NFT создана!", show_alert=True)
                if ADMIN_ID:
                    await context.bot.send_message(ADMIN_ID, f"🔥 ВЫВОД NFT: @{query.from_user.username} ({user_id}) — {name}")
        await show_inventory(query, user_id)

async def precheckout_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.pre_checkout_query.answer(ok=True)

async def successful_payment_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    case_key = update.message.successful_payment.invoice_payload.split("_")[1]
    won = roll_case(case_key)
    add_item(user_id, won)
    await update.message.reply_text(f"✅ Оплачено!\n🎉 Выпало: **{won['name']}**!", reply_markup=main_menu(get_balance(user_id)), parse_mode="Markdown")

async def paysupport(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("По вопросам возврата и NFT напишите администратору.")

def main():
    init_db()
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise RuntimeError("Не задан BOT_TOKEN")
    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("paysupport", paysupport))
    app.add_handler(CallbackQueryHandler(handle_callbacks))
    app.add_handler(PreCheckoutQueryHandler(precheckout_callback))
    app.add_handler(MessageHandler(filters.SUCCESSFUL_PAYMENT, successful_payment_callback))
    app.run_polling()

if __name__ == "__main__":
    main()
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler

class PingHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")

def run_web():
    HTTPServer(("0.0.0.0", 8080), PingHandler).serve_forever()

def main():
    init_db()
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise RuntimeError("Не задан BOT_TOKEN")
    threading.Thread(target=run_web, daemon=True).start()
    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("paysupport", paysupport))
    app.add_handler(CallbackQueryHandler(handle_callbacks))
    app.add_handler(PreCheckoutQueryHandler(precheckout_callback))
    app.add_handler(MessageHandler(filters.SUCCESSFUL_PAYMENT, successful_payment_callback))
    app.run_polling()

if __name__ == "__main__":
    main()
