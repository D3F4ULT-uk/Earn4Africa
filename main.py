#!/usr/bin/env python3
"""
Earn4Africa Bot - Telegram Referral + Task Verification
Currency: GH₵
Python-Telegram-Bot v13.x
"""

import os
import logging
import sqlite3
import time
from telegram import (
    Bot,
    Update,
    ParseMode,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.ext import (
    Updater,
    CommandHandler,
    CallbackContext,
    CallbackQueryHandler,
    MessageHandler,
    Filters,
    ConversationHandler,
)

# ----------------------
# CONFIGURATION
# ----------------------
BOT_TOKEN = os.environ.get("7364597136:AAGW3UNBLb6_8772TbOwzchYbY32zPicHEs")
CHANNEL_ID = int(os.environ.get("-1002593994217"))
GROUP_ID = int(os.environ.get("-1002942243543"))
ADMINS = {7692060825}  # Replace with your Telegram ID(s)

# Rewards in GH₵
REFEREE_REWARD = 5
REFERRER_REWARD = 1
MIN_WITHDRAWAL = 100

DB_PATH = "refer_tasks.db"

# Logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

# ----------------------
# DATABASE FUNCTIONS
# ----------------------
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            referred_by INTEGER,
            tasks_completed INTEGER DEFAULT 0,
            dashboard_unlocked INTEGER DEFAULT 0,
            balance REAL DEFAULT 0,
            is_admin INTEGER DEFAULT 0,
            created_at INTEGER
        );
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS referrals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            referrer_id INTEGER,
            referee_id INTEGER,
            verified INTEGER DEFAULT 0,
            created_at INTEGER
        );
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            amount REAL,
            reason TEXT,
            created_at INTEGER
        );
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS withdrawals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            wallet_name TEXT,
            wallet_number TEXT,
            amount REAL,
            status TEXT DEFAULT 'pending',
            created_at INTEGER
        );
    """)
    conn.commit()
    conn.close()

def db_execute(query, params=(), fetchone=False, fetchall=False, commit=False):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(query, params)
    if commit:
        conn.commit()
        conn.close()
        return None
    if fetchone:
        res = c.fetchone()
        conn.close()
        return res
    if fetchall:
        res = c.fetchall()
        conn.close()
        return res
    conn.close()
    return None

# ----------------------
# USER & REFERRAL HELPERS
# ----------------------
def ensure_user(user):
    now = int(time.time())
    exists = db_execute("SELECT user_id FROM users WHERE user_id = ?", (user.id,), fetchone=True)
    if not exists:
        db_execute(
            "INSERT INTO users (user_id, username, first_name, created_at, is_admin) VALUES (?, ?, ?, ?, ?)",
            (user.id, user.username or "", user.first_name or "", now, int(user.id in ADMINS)),
            commit=True,
        )

def set_referred(referrer_id, referee_id):
    now = int(time.time())
    existing = db_execute(
        "SELECT id FROM referrals WHERE referrer_id = ? AND referee_id = ?",
        (referrer_id, referee_id),
        fetchone=True,
    )
    if existing:
        return
    db_execute(
        "INSERT INTO referrals (referrer_id, referee_id, created_at) VALUES (?, ?, ?)",
        (referrer_id, referee_id, now),
        commit=True,
    )
    db_execute(
        "UPDATE users SET referred_by = ? WHERE user_id = ?",
        (referrer_id, referee_id),
        commit=True,
    )

def mark_tasks_completed(user_id):
    db_execute(
        "UPDATE users SET tasks_completed = 1, dashboard_unlocked = 1 WHERE user_id = ?",
        (user_id,),
        commit=True,
    )

def add_balance(user_id, amount, reason=""):
    now = int(time.time())
    db_execute(
        "UPDATE users SET balance = balance + ? WHERE user_id = ?",
        (amount, user_id),
        commit=True,
    )
    db_execute(
        "INSERT INTO transactions (user_id, amount, reason, created_at) VALUES (?, ?, ?, ?)",
        (user_id, amount, reason, now),
        commit=True,
    )

def mark_referral_verified(referrer_id, referee_id):
    db_execute(
        "UPDATE referrals SET verified = 1 WHERE referrer_id = ? AND referee_id = ? AND verified = 0",
        (referrer_id, referee_id),
        commit=True,
    )

def get_user_info(user_id):
    return db_execute(
        "SELECT user_id, username, first_name, referred_by, tasks_completed, dashboard_unlocked, balance FROM users WHERE user_id = ?",
        (user_id,),
        fetchone=True,
    )

def top_leaderboard(limit=10):
    return db_execute(
        "SELECT user_id, username, balance FROM users ORDER BY balance DESC LIMIT ?",
        (limit,),
        fetchall=True,
    )

# ----------------------
# CONVERSATION HANDLER FOR WITHDRAW
# ----------------------
WALLET_NAME, WALLET_NUMBER = range(2)

def start_withdraw(update: Update, context: CallbackContext):
    query = update.callback_query
    user_id = query.from_user.id
    info = get_user_info(user_id)
    balance = info[6] or 0
    if balance < MIN_WITHDRAWAL:
        query.edit_message_text(f"❌ Minimum withdrawal is GH₵ {MIN_WITHDRAWAL}. Earn more to withdraw.")
        return ConversationHandler.END
    query.edit_message_text("💳 Enter your Wallet Name:")
    return WALLET_NAME

def wallet_name(update: Update, context: CallbackContext):
    context.user_data['wallet_name'] = update.message.text
    update.message.reply_text("💳 Enter your Wallet Number:")
    return WALLET_NUMBER

def wallet_number(update: Update, context: CallbackContext):
    wallet_number = update.message.text
    wallet_name_text = context.user_data.get('wallet_name')
    user_id = update.message.from_user.id
    info = get_user_info(user_id)
    amount = info[6] or 0
    now = int(time.time())
    
    db_execute(
        "INSERT INTO withdrawals (user_id, wallet_name, wallet_number, amount, created_at) VALUES (?, ?, ?, ?, ?)",
        (user_id, wallet_name_text, wallet_number, amount, now),
        commit=True
    )
    db_execute(
        "UPDATE users SET balance = 0 WHERE user_id = ?",
        (user_id,),
        commit=True
    )
    update.message.reply_text(f"✅ Withdrawal request of GH₵ {amount} submitted to admin.")
    return ConversationHandler.END

# ----------------------
# TELEGRAM HANDLERS
# ----------------------
def start(update: Update, context: CallbackContext):
    user = update.effective_user
    ensure_user(user)
    args = context.args
    referrer_id = None
    if args:
        raw = args[0]
        if raw.startswith("ref"):
            try:
                referrer_id = int(raw[3:])
            except Exception:
                referrer_id = None
        else:
            try:
                referrer_id = int(raw)
            except Exception:
                referrer_id = None
    if referrer_id and referrer_id != user.id:
        existing_user = db_execute("SELECT referred_by FROM users WHERE user_id = ?", (user.id,), fetchone=True)
        if existing_user and existing_user[0] is None:
            set_referred(referrer_id, user.id)

    keyboard = [
        [InlineKeyboardButton("View Tasks", callback_data="view_tasks")],
        [InlineKeyboardButton("Verify Tasks", callback_data="verify_tasks")],
        [InlineKeyboardButton("Dashboard", callback_data="dashboard")],
        [InlineKeyboardButton("Balance", callback_data="balance")],
        [InlineKeyboardButton("Leaderboard", callback_data="leaderboard")],
        [InlineKeyboardButton("💸 Withdraw", callback_data="withdraw")],
        [InlineKeyboardButton("Help", callback_data="help")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    update.message.reply_text(
        f"Welcome, {user.first_name}!\n\n"
        "To unlock your dashboard and start earning, you must complete the tasks:\n\n"
        f"1. Join the group: https://t.me/joinchat/{abs(GROUP_ID)}\n"
        f"2. Join the channel: https://t.me/joinchat/{abs(CHANNEL_ID)}\n\n"
        f"🎁 Completing tasks earns you GH₵ {REFEREE_REWARD}!\n"
        f"💸 Referrers earn GH₵ {REFERRER_REWARD} per verified referral.",
        reply_markup=reply_markup,
        parse_mode=ParseMode.MARKDOWN,
    )

# ----------------------
# BUTTON CALLBACK FUNCTIONS
# ----------------------
def view_tasks_cb(update: Update, context: CallbackContext):
    query = update.callback_query
    user_id = query.from_user.id
    ensure_user(query.from_user)
    info = get_user_info(user_id)
    tasks_completed = info[4] if info else 0
    dashboard_unlocked = info[5] if info else 0
    text = f"Tasks status:\n\nGroup join: {'✅' if tasks_completed else '❌'}\nChannel join: {'✅' if tasks_completed else '❌'}\n\n"
    if dashboard_unlocked:
        text += "Dashboard unlocked. Use Dashboard button to view your referral link and balance."
    else:
        text += "Complete both joins and press Verify Tasks to unlock dashboard."
    query.edit_message_text(text)

def verify_tasks_cb(update: Update, context: CallbackContext):
    query = update.callback_query
    bot: Bot = context.bot
    user = query.from_user
    ensure_user(user)
    user_id = user.id
    try:
        group_status = bot.get_chat_member(GROUP_ID, user_id).status
        channel_status = bot.get_chat_member(CHANNEL_ID, user_id).status
    except Exception:
        query.edit_message_text("Error checking membership. Ensure bot is admin in group and channel.")
        return
    ok_group = group_status in ("member", "administrator", "creator")
    ok_channel = channel_status in ("member", "administrator", "creator")
    if ok_group and ok_channel:
        info = get_user_info(user_id)
        previously_unlocked = info[5] if info else 0
        if not previously_unlocked:
            mark_tasks_completed(user_id)
            add_balance(user_id, REFEREE_REWARD, reason="Tasks Completed - referee reward")
            referred_by = info[3] if info else None
            if referred_by:
                ref_row = db_execute(
                    "SELECT verified FROM referrals WHERE referrer_id = ? AND referee_id = ?",
                    (referred_by, user_id),
                    fetchone=True,
                )
                if ref_row and ref_row[0] == 0:
                    add_balance(referred_by, REFERRER_REWARD, reason=f"Referral verified for {user_id}")
                    mark_referral_verified(referred_by, user_id)
            text = f"🎉 All tasks verified! You earned GH₵ {REFEREE_REWARD}."
        else:
            text = "Your tasks were already verified and dashboard is unlocked."
    else:
        missing = []
        if not ok_group:
            missing.append("Group")
        if not ok_channel:
            missing.append("Channel")
        text = "Could not verify membership in: " + ", ".join(missing) + ". Please join them and try again."
    query.edit_message_text(text)

def dashboard_cb(update: Update, context: CallbackContext):
    query = update.callback_query
    user = query.from_user
    ensure_user(user)
    info = get_user_info(user.id)
    if not info:
        query.edit_message_text("Please /start first.")
        return
    dashboard_unlocked = info[5]
    balance = info[6] or 0
    referred_by = info[3]
    if not dashboard_unlocked:
        query.edit_message_text("Dashboard locked. Complete tasks first.")
        return
    ref_link = f"https://t.me/{context.bot.username}?start=ref{user.id}"
    text = (
        f"👤 Hello, {user.first_name}\n"
        f"💰 Balance: GH₵ {balance}\n"
        f"🔗 Referral link:\n{ref_link}\n"
        f"Referred by: {referred_by if referred_by else 'None'}"
    )
    query.edit_message_text(text)

def balance_cb(update: Update, context: CallbackContext):
    query = update.callback_query
    user = query.from_user
    ensure_user(user)
    info = get_user_info(user.id)
    balance = info[6] or 0
    query.edit_message_text(f"Your balance: GH₵ {balance}")

def leaderboard_cb(update: Update, context: CallbackContext):
    query = update.callback_query
    rows = top_leaderboard(10)
    if not rows:
        query.edit_message_text("No users yet.")
        return
    text_lines = ["🏆 Top Earners:"]
    for rank, row in enumerate(rows, start=1):
        uid, username, balance = row
        name = username or str(uid)
        text_lines.append(f"{rank}. {name} — GH₵ {balance}")
    query.edit_message_text("\n".join(text_lines))

def help_cb(update: Update, context: CallbackContext):
    query = update.callback_query
    query.edit_message_text(
        "Use the buttons to navigate:\n"
        "✅ View Tasks\n"
        "✅ Verify Tasks\n"
        "✅ Dashboard\n"
        "✅ Balance\n"
        "✅ Leaderboard\n"
        "💸 Withdraw"
    )

# ----------------------
# ADMIN FUNCTIONS
# ----------------------
def is_admin_user(user_id):
    return user_id in ADMINS

def admin_stats(update: Update, context: CallbackContext):
    user = update.effective_user
    if not is_admin_user(user.id):
        update.message.reply_text("Not authorized.")
        return
    total_users = db_execute("SELECT COUNT(*) FROM users", fetchone=True)[0]
    total_balance = db_execute("SELECT SUM(balance) FROM users", fetchone=True)[0] or 0
    pending_referrals = db_execute("SELECT COUNT(*) FROM referrals WHERE verified = 0", fetchone=True)[0]
    pending_withdrawals = db_execute("SELECT COUNT(*) FROM withdrawals WHERE status='pending'", fetchone=True)[0]
    update.message.reply_text(
        f"Stats:\nUsers: {total_users}\nTotal balance: GH₵ {total_balance}\n"
        f"Pending referrals: {pending_referrals}\nPending withdrawals: {pending_withdrawals}"
    )

def admin_withdrawals(update: Update, context: CallbackContext):
    user = update.effective_user
    if not is_admin_user(user.id):
        update.message.reply_text("Not authorized.")
        return
    rows = db_execute("SELECT id, user_id, wallet_name, wallet_number, amount, status FROM withdrawals WHERE status='pending'", fetchall=True)
    if not rows:
        update.message.reply_text("No pending withdrawals.")
        return
    text_lines = ["💳 Pending Withdrawals:"]
    for row in rows:
        wid, uid, name, number, amount, status = row
        text_lines.append(f"ID:{wid} | User:{uid} | {name} - {number} | GH₵ {amount} | {status}")
    update.message.reply_text("\n".join(text_lines))

# ----------------------
# CALLBACK HANDLER
# ----------------------
def callback_handler(update: Update, context: CallbackContext):
    query = update.callback_query
    data = query.data
    if data == "view_tasks":
        view_tasks_cb(update, context)
    elif data == "verify_tasks":
        verify_tasks_cb(update, context)
    elif data == "dashboard":
        dashboard_cb(update, context)
    elif data == "balance":
        balance_cb(update, context)
    elif data == "leaderboard":
        leaderboard_cb(update, context)
    elif data == "withdraw":
        start_withdraw(update, context)
    elif data == "help":
        help_cb(update, context)
    else:
        query.answer("Unknown action.")

def error_handler(update: Update, context: CallbackContext):
    logger.error(msg="Exception while handling an update:", exc_info=context.error)

# ----------------------
# START BOT
# ----------------------
def main():
    init_db()
    updater = Updater(token=BOT_TOKEN, use_context=True)
    dp = updater.dispatcher
    
    # Command Handlers
    dp.add_handler(CommandHandler("start", start, pass_args=True))
    dp.add_handler(CommandHandler("admin_stats", admin_stats))
    dp.add_handler(CommandHandler("admin_withdrawals", admin_withdrawals))
    
    # Callback Buttons
    dp.add_handler(CallbackQueryHandler(callback_handler))
    
    # Withdraw Conversation
    conv_handler = ConversationHandler(
        entry_points=[CallbackQueryHandler(start_withdraw, pattern="withdraw")],
        states={
            WALLET_NAME: [MessageHandler(Filters.text & ~Filters.command, wallet_name)],
            WALLET_NUMBER: [MessageHandler(Filters.text & ~Filters.command, wallet_number)],
        },
        fallbacks=[]
    )
    dp.add_handler(conv_handler)
    
    dp.add_error_handler(error_handler)
    
    logger.info("Earn4Africa bot started.")
    updater.start_polling()
    updater.idle()

if __name__ == "__main__":
    main()
