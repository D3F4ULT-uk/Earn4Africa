import logging
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Updater, CommandHandler, CallbackQueryHandler, CallbackContext, MessageHandler, Filters

# ---------------- BOT CONFIG ----------------
import os
BOT_TOKEN = os.getenv("7364597136:AAGW3UNBLb6_8772TbOwzchYbY32zPicHEs")


# ✅ NUMERIC IDs (for verification)
GROUP_ID_NUM = -1002942243543
CHANNEL_ID_NUM = -1002593994217

# ✅ REAL INVITE LINKS (for buttons)
GROUP_LINK = "https://t.me/casharena001"
CHANNEL_LINK = "https://t.me/memeareaboy"

ADMIN_ID = 7692060825
MIN_WITHDRAW = 100

# ⚠️ Your real bot username here:
BOT_USERNAME = "Earn4Africa_Bot"

# ---------------- LOGGING ----------------
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

# ---------------- DATABASE ----------------
users = {}
used_referrals = set()
pending_withdrawals = []

# ---------------- HELPERS ----------------
def check_membership(bot, user_id):
    try:
        group_member = bot.get_chat_member(GROUP_ID_NUM, user_id)
        channel_member = bot.get_chat_member(CHANNEL_ID_NUM, user_id)
        if group_member.status not in ["left", "kicked"] and channel_member.status not in ["left", "kicked"]:
            return True
    except:
        return False
    return False

def get_task_buttons():
    return [
        [InlineKeyboardButton("1️⃣ Join Group", url=GROUP_LINK)],
        [InlineKeyboardButton("2️⃣ Join Channel", url=CHANNEL_LINK)],
        [InlineKeyboardButton("✅ Verify Tasks", callback_data="verify_tasks")]
    ]

def get_dashboard_buttons():
    return [
        [InlineKeyboardButton("📊 Dashboard", callback_data="dashboard")],
        [InlineKeyboardButton("💰 Balance", callback_data="balance")],
        [InlineKeyboardButton("🔗 My Referral Link", callback_data="referral")],
        [InlineKeyboardButton("🏆 Leaderboard", callback_data="leaderboard")],
        [InlineKeyboardButton("💸 Withdraw", callback_data="withdraw")],
        [InlineKeyboardButton("❓ Help", callback_data="help")]
    ]

# ---------------- START ----------------
def start(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    args = context.args

    if user_id not in users:
        users[user_id] = {"verified": False, "balance": 0}

        if args:
            referrer = int(args[0])
            if referrer != user_id:
                used_referrals.add(user_id)
                if referrer in users:
                    users[referrer]["balance"] += 1

    update.message.reply_text(
        "✅ Welcome!\n\nComplete the tasks below to start earning GH₵:",
        reply_markup=InlineKeyboardMarkup(get_task_buttons())
    )

# ---------------- BUTTON HANDLER ----------------
def button(update: Update, context: CallbackContext):
    query = update.callback_query
    user_id = query.from_user.id
    query.answer()

    if query.data == "verify_tasks":
        if check_membership(context.bot, user_id):
            if not users[user_id]["verified"]:
                users[user_id]["verified"] = True
                users[user_id]["balance"] += 5

            query.edit_message_text(
                "✅ Tasks verified!\nYou earned GH₵ 5\n\nDashboard unlocked:",
                reply_markup=InlineKeyboardMarkup(get_dashboard_buttons())
            )
        else:
            query.answer("❌ Join BOTH the group & channel first!", show_alert=True)

    elif query.data in ["dashboard", "balance", "leaderboard", "withdraw", "help", "referral"]:
        handle_dashboard(query, user_id, query.data)

# ---------------- DASHBOARD ----------------
def handle_dashboard(query, user_id, action):

    if not users[user_id]["verified"]:
        query.answer("❌ Complete tasks first", show_alert=True)
        return

    if action == "dashboard":
        query.edit_message_text(f"📊 Dashboard\n\nBalance: GH₵ {users[user_id]['balance']}")

    elif action == "balance":
        query.edit_message_text(f"💰 Your Balance: GH₵ {users[user_id]['balance']}")

    elif action == "referral":
        link = f"https://t.me/{BOT_USERNAME}?start={user_id}"
        query.edit_message_text(
            f"🔗 Your Referral Link:\n\n{link}\n\n"
            "Earn GH₵ 1 for every verified referral!"
        )

    elif action == "leaderboard":
        text = "🏆 Leaderboard:\n"
        sorted_users = sorted(users.items(), key=lambda x: x[1]["balance"], reverse=True)
        for i, (uid, data) in enumerate(sorted_users[:10], 1):
            text += f"{i}. User {uid} - GH₵ {data['balance']}\n"
        query.edit_message_text(text)

    elif action == "withdraw":
        if users[user_id]["balance"] < MIN_WITHDRAW:
            query.edit_message_text("❌ Minimum withdrawal is GH₵ 100")
        else:
            query.edit_message_text("Send:\nName, Wallet Number")

    elif action == "help":
        query.edit_message_text(
            "❓ Help\n\n"
            "• Complete tasks to unlock earnings\n"
            "• Earn GH₵ 1 per referral\n"
            "• Withdraw at GH₵ 100"
        )

# ---------------- WITHDRAW INPUT ----------------
def handle_messages(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    text = update.message.text

    if users.get(user_id, {}).get("balance", 0) >= MIN_WITHDRAW:
        if "," in text:
            name, number = [x.strip() for x in text.split(",", 1)]
            pending_withdrawals.append({
                "user_id": user_id,
                "name": name,
                "number": number,
                "amount": users[user_id]["balance"]
            })
            users[user_id]["balance"] = 0
            update.message.reply_text("✅ Withdrawal sent to admin.")

# ---------------- ADMIN PANEL ----------------
def admin(update: Update, context: CallbackContext):
    if update.effective_user.id != ADMIN_ID:
        update.message.reply_text("❌ Access denied")
        return

    if not pending_withdrawals:
        update.message.reply_text("No pending withdrawals")
        return

    text = "📄 Pending Withdrawals:\n"
    for w in pending_withdrawals:
        text += f"\nUser: {w['user_id']}\nGH₵ {w['amount']}\n{w['name']} - {w['number']}\n"

    update.message.reply_text(text)

# ---------------- MAIN ----------------
def main():
    updater = Updater(BOT_TOKEN, use_context=True)
    dp = updater.dispatcher

    dp.add_handler(CommandHandler("start", start, pass_args=True))
    dp.add_handler(CommandHandler("admin", admin))
    dp.add_handler(CallbackQueryHandler(button))
    dp.add_handler(MessageHandler(Filters.text & ~Filters.command, handle_messages))

    updater.start_polling()
    logging.info("Earn4Africa bot started")
    updater.idle()

if __name__ == "__main__":
    main()
