# Earn4Africa Telegram Bot

Earn4Africa is a Telegram bot that allows users to earn GH₵ by completing tasks and referring others.

## Features

- Users complete tasks (join a group and a channel) before earning.
- Automatic task verification using Telegram's `get_chat_member`.
- Users earn GH₵ 5 for completing tasks.
- Referrers earn GH₵ 1 per successful referral.
- Dashboard with balance, leaderboard, and help.
- Withdraw functionality (minimum GH₵ 100).
- Admin panel to view pending withdrawals.

## Setup

### Requirements

- Python 3.11+
- Telegram Bot Token
- Render account or any Python worker hosting

### Files

- `main.py` → main bot code  
- `requirements.txt` → dependencies  
- `start.sh` → start script (`python3 main.py`)  
- `runtime.txt` → Python version (e.g., `python-3.11.16`)

---

## Installation (Local)

1. Clone the repository:

```bash
git clone https://github.com/YOUR_USERNAME/Earn4Africa.git
cd Earn4Africa



pip install -r requirements.txt



python3 main.py
