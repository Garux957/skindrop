os
import random
import logging

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)

logging.basicConfig(level=logging.INFO)

# Тестовые виртуальные награды — без денежной ценности
PRIZES = ["🎁 Подарок", "⭐ Звезда", "💎 Кристалл", "🧸 Игрушка"]


def main_menu():
    keyboard = [
        [InlineKeyboardButton("📦 Открыть бесплатный кейс", callback_data="open_case")],
        [InlineKeyboardButton("🎒 Мои подарки", callback_data="my_prizes")],
    ]
    return InlineKeyboardMarkup(keyboard)
  async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.setdefault("prizes", [])
    await update.message.reply_text(
        "Добро пожаловать в SkinDrop!\n"
        "Здесь можно бесплатно открыть тестовый кейс. "
        "Награды виртуальные и не имеют денежной ценности.",
        reply_markup=main_menu(),
    )


async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    prizes = context.user_data.setdefault("prizes", [])

    if query.data == "open_case":
        prize = random.choice(PRIZES)
        prizes.append(prize)
        await query.edit_message_text(
            f"В кейсе выпало: {prize}\n\n"
            "Это тестовая виртуальная награда.",
            reply_markup=main_menu(),
        )
    elif query.data == "my_prizes":
        if prizes:
            text = "Твои виртуальные подарки:\n" + "\n".join(
                f"• {prize}" for prize in prizes
            )
        else:
            text = "Подарков пока нет. Открой бесплатный кейс!"
        await query.edit_message_text(text, reply_markup=main_menu())
      def main():
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise RuntimeError("Не задан секрет BOT_TOKEN")

    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(buttons))
    app.run_polling()


if __name__ == "__main__":    main()
