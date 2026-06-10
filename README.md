# 🧘 Habit Yoga Referral Bot - Professional Telegram Bot

Complete Telegram bot with **Auto Used Number Checker**, **Local Storage**, beautiful UI, and full referral automation.

## ✨ Features

- **Auto Used Number Checker** — Automatically checks if a number was already used before starting referral (local database)
- **Persistent Local Storage** (`data.json`) — Saves used numbers, full history, settings, admin ID
- **Full Referral Flow** — Register → Send OTP → Verify OTP (all inside Telegram)
- **Beautiful Inline Keyboard UI** — Professional menu system with emojis
- **Admin Protection** — First user who starts the bot becomes the admin
- **Stats & History** — Real-time usage, success rate, last referrals
- **Settings Management** — Change refer code, usage limit, clear used list
- **Smart Detection** — Auto-marks already registered numbers as used

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the Bot
```bash
python habit_yoga_referral_bot.py
```

### 3. Use the Bot on Telegram
1. Open Telegram and search for your bot (or use the token to find it)
2. Send `/start`
3. You will automatically become the **Admin**
4. Use the beautiful menu buttons

## 📱 How to Use

### Main Menu Buttons:
- **📱 Check Number (Auto)** — Instantly check if a number is already used
- **➕ New Referral** — Start full referral process (auto checker runs first)
- **📊 Stats & History** — See usage, success count, recent activity
- **📋 Used Numbers** — View all tracked phone numbers
- **⚙️ Settings** — Change refer code, limit, clear data
- **❓ Help** — Full instructions

### Referral Flow (Super Easy):
1. Click **➕ New Referral**
2. Enter phone number
3. Bot **automatically checks** if used
4. If fresh → Confirm → Bot registers + sends OTP
5. Enter the OTP you received on SMS
6. Done! Number is auto-saved as used + added to history

## 🗂️ Local Storage (`data.json`)

Everything is saved locally:
- `refer_code`
- `usage_limit`
- `used_numbers` (auto checker database)
- `history` (all attempts with timestamp)
- `admin_chat_id`

The file is created automatically on first run.

## 🔒 Security

- Only the admin can use the bot
- First person to send `/start` becomes admin permanently
- All sensitive data stays in your `data.json` file

## 📌 Notes

- Default refer code: `Raunak_tv9xa`
- Default limit: 150 referrals
- The bot uses the exact same reliable registration logic as your original script (improved with better error handling)
- Works 24/7 as long as the script is running

## 🛠️ Customization

You can edit these in the code:
- `DEFAULT_REFER_CODE`
- `DEFAULT_USAGE_LIMIT`
- Bot token (already set to yours)

Enjoy automated referrals with zero duplicate risk! 🎉

Made with ❤️ for easy Habit Yoga referrals.