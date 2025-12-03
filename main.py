import logging
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Updater, CommandHandler, CallbackQueryHandler, CallbackContext, MessageHandler, Filters

# ---------------- BOT CONFIG ----------------
BOT_TOKEN = "7364597136:AAGW3UNBLb6_8772TbOwzchYbY32zPicHEs"
GROUP_ID = "https://t.me/casharena001"
CHANNEL_ID = "https://t.me/memeareaboy"
ADMIN_ID = 7692060825  # Replace with your Telegram ID
MIN_WITHDRAW = 100

# ---------------- LOGGING ----------------
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO
)
logger = logging.getLogger(__name__)

# ---------------- USER DATABASE ----------------
users = {}  # {user_id: {"tasks_done": False, "balance": 0, "verified": False}}
referrals = {}  # {referrer_id: [list of referred user_ids]}
pending_withdrawals = []  # list of dicts {"user_id":..., "wallet_name":..., "wallet_number":..., "amount":...}

# ---------------- HELPER FUNCTIONS ----------------
def give_referral_reward(referrer_id):
    if referrer_id in users:
        users[referrer_id]["balance"] += 1  # GH₵ 1 for successful referral

def check_membership(bot, user_id):
    """Check if the user has joined both group and channel"""
    try:
        group_member = bot.get_chat_member(GROUP_ID, user_id)
        channel_member = bot.get_chat_member(CHANNEL_ID, user_id)
        if group_member.status not in ["left", "kicked"] and channel_member.status not in ["left", "kicked"]:
            return True
    except:
        return False
    return False

def get_task_buttons():
    return [
        [InlineKeyboardButton("1️⃣ Join Group", url=f"https://t.me/joinchat/{GROUP_ID}")],
        [InlineKeyboardButton("2️⃣ Join Channel", url=f"https://t.me/joinchat/{CHANNEL_ID}")],
        [InlineKeyboardButton("✅ Verify Tasks", callback_data="verify_tasks")],
    ]

def get_dashboard_buttons():
    return [
        [InlineKeyboardButton("📊 Dashboard", callback_data="dashboard")],
        [InlineKeyboardButton("💰 Balance", callback_data="balance")],
        [InlineKeyboardButton("🏆 Leaderboard", callback_data="leaderboard")],
        [InlineKeyboardButton("💸 Withdraw", callback_data="withdraw")],
        [InlineKeyboardButton("❓ Help", callback_data="help")],
    ]

# ---------------- COMMAND HANDLERS ----------------
def start(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    args = context.args

    # Handle referrals
    referrer_id = None
    if args:
        try:
            referrer_id = int(args[0])
            if referrer_id != user_id:
                give_referral_reward(referrer_id)
        except:
            pass

    if user_id not in users:
        users[user_id] = {"tasks_done": False, "balance": 0, "verified": False}

    update.message.reply_text(
        "Welcome! Complete the tasks below to start earning:",
        reply_markup=InlineKeyboardMarkup(get_task_buttons())
    )

# ---------------- BUTTON HANDLER ----------------
def button(update: Update, context: CallbackContext):
    query = update.callback_query
    user_id = query.from_user.id
    query.answer()

    if query.data == "verify_tasks":
        if check_membership(context.bot, user_id):
            users[user_id]["verified"] = True
            users[user_id]["tasks_done"] = True
            users[user_id]["balance"] += 5  # GH₵ 5 reward

            query.edit_message_text(
                "✅ Tasks verified! You earned GH₵ 5. Welcome to your dashboard:",
                reply_markup=InlineKeyboardMarkup(get_dashboard_buttons())
            )
        else:
            query.answer("❌ You must join both the group and channel first!", show_alert=True)

    elif query.data in ["dashboard", "balance", "leaderboard", "withdraw", "help"]:
        handle_main_buttons(query, user_id, query.data)

# ---------------- DASHBOARD LOGIC ----------------
def handle_main_buttons(query, user_id, button):
    if not users[user_id]["verified"]:
        query.answer("❌ You must complete tasks first!", show_alert=True)
        return

    if button == "dashboard":
        query.edit_message_text(
            f"📊 Dashboard\nBalance: GH₵ {users[user_id]['balance']}"
        )
    elif button == "balance":
        query.edit_message_text(
            f"💰 Your Balance: GH₵ {users[user_id]['balance']}"
        )
    elif button == "leaderboard":
        leaderboard_text = "🏆 Leaderboard:\n"
        sorted_users = sorted(users.items(), key=lambda x: x[1]["balance"], reverse=True)
        for idx, (uid, data) in enumerate(sorted_users[:10], 1):
            leaderboard_text += f"{idx}. User {uid} - GH₵ {data['balance']}\n"
        query.edit_message_text(leaderboard_text)
    elif button == "withdraw":
        if users[user_id]["balance"] < MIN_WITHDRAW:
            query.edit_message_text(f"❌ Minimum withdrawal is GH₵ {MIN_WITHDRAW}.")
        else:
            query.edit_message_text(
                "Enter your wallet name and number separated by comma (e.g., John Doe, 0541234567):"
            )
    elif button == "help":
        query.edit_message_text(
            "❓ Help:\nComplete tasks to earn GH₵.\nRefer friends to earn more.\nWithdraw when balance >= GH₵ 100."
        )

# ---------------- HANDLE WITHDRAW INPUT ----------------
def handle_messages(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    text = update.message.text

    if users.get(user_id, {}).get("balance", 0) >= MIN_WITHDRAW:
        if "," in text:
            wallet_name, wallet_number = [x.strip() for x in text.split(",", 1)]
            pending_withdrawals.append({
                "user_id": user_id,
                "wallet_name": wallet_name,
                "wallet_number": wallet_number,
                "amount": users[user_id]["balance"]
            })
            users[user_id]["balance"] = 0
            update.message.reply_text("✅ Withdrawal request submitted. Admin will process it.")
        else:
            update.message.reply_text("❌ Invalid format. Use: Name, WalletNumber")

# ---------------- ADMIN COMMAND ----------------
def admin(update: Update, context: CallbackContext):
    user_id = update.effective_user.id
    if user_id != ADMIN_ID:
        update.message.reply_text("❌ You are not an admin.")
        return

    if not pending_withdrawals:
        update.message.reply_text("No pending withdrawals.")
        return

    text = "📄 Pending Withdrawals:\n"
    for wd in pending_withdrawals:
        text += f"User {wd['user_id']} - GH₵ {wd['amount']} - {wd['wallet_name']} / {wd['wallet_number']}\n"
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
    logging.info("Earn4Africa bot started.")
    updater.idle()

if __name__ == "__main__":
    main()
