
import os
import sqlite3
import time
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler, ContextTypes
)

TOKEN = os.getenv("BOT_TOKEN")
DB = "game.db"

def setup():
    with sqlite3.connect(DB) as con:
        con.execute("""
        CREATE TABLE IF NOT EXISTS players (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            coins INTEGER DEFAULT 0,
            energy INTEGER DEFAULT 100,
            energy_at REAL DEFAULT 0,
            power INTEGER DEFAULT 1
        )
        """)

def get_player(user):
    now = time.time()
    with sqlite3.connect(DB) as con:
        con.execute(
            "INSERT OR IGNORE INTO players (user_id, username, energy_at) VALUES (?, ?, ?)",
            (user.id, user.username or user.first_name, now)
        )
        row = con.execute(
            "SELECT coins, energy, energy_at, power FROM players WHERE user_id=?",
            (user.id,)
        ).fetchone()

        coins, energy, energy_at, power = row
        energy = min(100, energy + int((now - energy_at) / 5))
        energy_at = now

        con.execute(
            "UPDATE players SET username=?, energy=?, energy_at=? WHERE user_id=?",
            (user.username or user.first_name, energy, energy_at, user.id)
        )
        return coins, energy, power

def keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🪙 Нажать на монету", callback_data="tap")],
        [
            InlineKeyboardButton("⚡ Улучшить", callback_data="upgrade"),
            InlineKeyboardButton("👛 Баланс", callback_data="balance")
        ],
        [
            InlineKeyboardButton("🏆 Рейтинг", callback_data="top"),
            InlineKeyboardButton("🔄 Обновить", callback_data="refresh")
        ]
    ])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    coins, energy, power = get_player(update.effective_user)
    await update.message.reply_text(
        "🇺🇦 Добро пожаловать в UA COIN!\n\n"
        "🪙 Нажимай на монету и собирай игровые монеты.\n"
        "⚡ Энергия восстанавливается со временем.\n"
        "🚀 Улучшай силу нажатия!",
        reply_markup=keyboard()
    )

async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = query.from_user
    coins, energy, power = get_player(user)

    if query.data == "tap":
        if energy <= 0:
            text = "⚡ Энергия закончилась. Подожди её восстановления!"
        else:
            with sqlite3.connect(DB) as con:
                con.execute(
                    "UPDATE players SET coins=coins+?, energy=energy-1 WHERE user_id=?",
                    (power, user.id)
                )
            coins += power
            energy -= 1
            text = f"🪙 +{power} монет!\n💰 Баланс: {coins}\n⚡ Энергия: {energy}/100"

    elif query.data == "upgrade":
        cost = power * 50
        if coins >= cost:
            with sqlite3.connect(DB) as con:
                con.execute(
                    "UPDATE players SET coins=coins-?, power=power+1 WHERE user_id=?",
                    (cost, user.id)
                )
            coins -= cost
            power += 1
            text = f"🚀 Улучшение куплено!\nСила нажатия: {power}\n💰 Баланс: {coins}"
        else:
            text = f"❌ Нужно ещё {cost - coins} монет.\nСтоимость улучшения: {cost}"

    elif query.data == "balance":
        text = f"👛 Твой баланс: {coins} монет\n⚡ Энергия: {energy}/100\n🪙 За нажатие: {power}"

    elif query.data == "top":
        with sqlite3.connect(DB) as con:
            rows = con.execute(
                "SELECT username, coins FROM players ORDER BY coins DESC LIMIT 10"
            ).fetchall()
        text = "🏆 ТОП-10 ИГРОКОВ\n\n"
        for i, row in enumerate(rows, 1):
            text += f"{i}. {row[0]} — {row[1]} монет\n"

    else:
        text = f"🇺🇦 UA COIN\n\n💰 Баланс: {coins}\n⚡ Энергия: {energy}/100\n🪙 За нажатие: {power}"

    await query.edit_message_text(text, reply_markup=keyboard())

def main():
    if not TOKEN:
        raise RuntimeError("Не задан BOT_TOKEN")
    setup()
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(buttons))
    app.run_polling()

if __name__ == "__main__":
    main()
  
