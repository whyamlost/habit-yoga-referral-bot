#!/usr/bin/env python3
"""
Habit Yoga Referral Bot - Professional Telegram Bot
Features:
- Auto Used Number Checker (local storage)
- Persistent local JSON storage (used numbers, history, settings)
- Full referral flow with OTP
- Beautiful inline keyboard UI
- Admin-only access (first user becomes admin)
- Stats, History, Settings
- Telegram notifications on success
- HTTP health endpoint on port 8000
"""

import telebot
from telebot import types
import requests
import json
import os
import random
import uuid
import threading
from datetime import datetime
from typing import Tuple, Dict, List, Optional
from http.server import HTTPServer, BaseHTTPRequestHandler

# ============== CONFIG ==============
BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "8602078662:AAGyp2A_0HUgKtKnRidJ906KUV-T3Z7Zxig")
DATA_FILE = os.environ.get("DATA_FILE", "data.json")
DEFAULT_REFER_CODE = "Raunak_tv9xa"
DEFAULT_USAGE_LIMIT = 150
HEALTH_PORT = int(os.environ.get("PORT", 8000))

# ============== DATA MANAGEMENT (Local Storage) ==============
def load_data() -> dict:
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                # Ensure all keys exist
                if "used_numbers" not in data:
                    data["used_numbers"] = []
                if "history" not in data:
                    data["history"] = []
                if "admin_chat_id" not in data:
                    data["admin_chat_id"] = None
                return data
        except:
            pass
    # Default data
    default = {
        "refer_code": DEFAULT_REFER_CODE,
        "usage_limit": DEFAULT_USAGE_LIMIT,
        "used_numbers": [],
        "history": [],
        "admin_chat_id": None
    }
    save_data(default)
    return default

def save_data(data: dict):
    try:
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"Error saving data: {e}")

def get_refer_code() -> str:
    return load_data().get("refer_code", DEFAULT_REFER_CODE)

def get_usage_limit() -> int:
    return int(load_data().get("usage_limit", DEFAULT_USAGE_LIMIT))

def get_current_usage() -> int:
    data = load_data()
    return sum(1 for h in data.get("history", []) if h.get("status") == "success")

def is_number_used(phone: str) -> bool:
    """Auto Used Number Checker - checks local storage"""
    data = load_data()
    clean_phone = clean_phone_number(phone)
    return clean_phone in data.get("used_numbers", [])

def add_used_number(phone: str):
    data = load_data()
    clean_phone = clean_phone_number(phone)
    if clean_phone not in data.get("used_numbers", []):
        data.setdefault("used_numbers", []).append(clean_phone)
        save_data(data)

def add_to_history(phone: str, status: str, message: str):
    data = load_data()
    if "history" not in data:
        data["history"] = []
    data["history"].insert(0, {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "phone": clean_phone_number(phone),
        "status": status,
        "message": message[:250]
    })
    data["history"] = data["history"][:300]  # Keep last 300
    save_data(data)

def update_setting(key: str, value):
    data = load_data()
    data[key] = value
    save_data(data)

def set_admin_chat_id(chat_id: int):
    data = load_data()
    if data.get("admin_chat_id") is None:
        data["admin_chat_id"] = chat_id
        save_data(data)
        return True
    return False

def is_admin(chat_id: int) -> bool:
    data = load_data()
    admin_id = data.get("admin_chat_id")
    return admin_id is None or admin_id == chat_id

def clean_phone_number(phone: str) -> str:
    phone = phone.strip().replace(" ", "").replace("-", "").replace("+", "")
    if phone.startswith("91") and len(phone) == 12:
        return "+" + phone
    if not phone.startswith("+91"):
        phone = "+91" + phone.lstrip("0")
    return phone

# ============== ENHANCED REFERRAL CLASS ==============
class HabitYogaReferral:
    def __init__(self, refer_code: str = None):
        self.refer_code = refer_code or get_refer_code()
        self.auth_url = "https://auth-service.habuild.in"
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Linux; Android 15; Mobile) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Origin": "https://habit.yoga",
            "Referer": f"https://habit.yoga/{self.refer_code}"
        })

    def register_and_send_otp(self, phone: str) -> Tuple[bool, str]:
        phone = clean_phone_number(phone)
        
        # Random realistic name
        first_names = ["Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Reyansh", "Krishna", "Ishaan", "Ananya", "Dhruv", "Aadhya", "Saanvi", "Prisha", "Myra", "Anika", "Sara", "Raj", "Priya", "Amit", "Neha"]
        last_names = ["Sharma", "Verma", "Gupta", "Singh", "Kumar", "Mishra", "Joshi", "Patel", "Yadav", "Chauhan", "Mehta", "Reddy", "Nair", "Iyer"]
        name = f"{random.choice(first_names)} {random.choice(last_names)}"

        payload = {
            "name": name,
            "phoneNumber": phone,
            "referredBy": self.refer_code,
            "sourceData": {
                "type": "Referral",
                "refererurl": f"https://habit.yoga/{self.refer_code}",
                "timezone": "Asia/Kolkata"
            },
            "experimentMetaInfo": {
                "deviceId": str(uuid.uuid4()),
                "sessionId": str(uuid.uuid4())
            }
        }

        try:
            r1 = self.session.post(f"{self.auth_url}/public/user/v1/register-user", json=payload, timeout=20)
            if r1.status_code != 200:
                error_text = r1.text.lower() if r1.text else ""
                if "already" in error_text or "exist" in error_text or "registered" in error_text:
                    return False, "PHONE_ALREADY_REGISTERED"
                return False, f"Registration failed (HTTP {r1.status_code})"

            # Send OTP
            otp_payload = {
                "method": "phone_otp",
                "otpChannel": "sms",
                "phoneNumber": phone,
                "sourceData": {"type": "portal"},
                "registerUser": False,
                "experimentMetaInfo": {
                    "deviceId": str(uuid.uuid4()),
                    "sessionId": str(uuid.uuid4())
                }
            }
            r2 = self.session.post(f"{self.auth_url}/public/auth/v1/login", json=otp_payload, timeout=20)

            if r2.status_code == 200:
                ref_code = r2.json().get('data', {}).get('refrence_code') or r2.json().get('data', {}).get('reference_code')
                return True, ref_code or "OTP_SENT"
            else:
                return False, f"Failed to send OTP (HTTP {r2.status_code})"

        except requests.exceptions.Timeout:
            return False, "Request timed out. Try again."
        except Exception as e:
            return False, f"Error: {str(e)}"

    def verify_otp(self, phone: str, ref_code: str, otp: str) -> Tuple[bool, Dict]:
        phone = clean_phone_number(phone)
        payload = {
            "phone": phone,
            "reference_code": ref_code,
            "otp": otp.strip(),
            "experimentMetaInfo": {
                "deviceId": str(uuid.uuid4()),
                "sessionId": str(uuid.uuid4())
            },
            "registerUser": False
        }

        try:
            r = self.session.post(f"{self.auth_url}/public/auth/v1/verify-otp", json=payload, timeout=20)
            if r.status_code == 200:
                return True, r.json()
            else:
                error_msg = "Invalid or expired OTP"
                try:
                    error_msg = r.json().get('message', error_msg)
                except:
                    pass
                return False, {"error": error_msg}
        except requests.exceptions.Timeout:
            return False, {"error": "Request timed out"}
        except Exception as e:
            return False, {"error": str(e)}

# ============== TELEGRAM BOT ==============
bot = telebot.TeleBot(BOT_TOKEN)

# Store temporary referral state per user
user_states = {}  # chat_id: {"step": "phone" or "otp", "phone": "...", "ref_code": "..."}

def get_main_menu_keyboard():
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("📱 Check Number (Auto)", callback_data="check_number"),
        types.InlineKeyboardButton("➕ New Referral", callback_data="new_referral"),
    )
    markup.add(
        types.InlineKeyboardButton("📊 Stats & History", callback_data="stats"),
        types.InlineKeyboardButton("📋 Used Numbers", callback_data="used_list"),
    )
    markup.add(
        types.InlineKeyboardButton("⚙️ Settings", callback_data="settings"),
        types.InlineKeyboardButton("❓ Help", callback_data="help"),
    )
    return markup

def get_settings_keyboard():
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("🔄 Change Refer Code", callback_data="change_refer"),
        types.InlineKeyboardButton("📈 Change Limit", callback_data="change_limit"),
    )
    markup.add(
        types.InlineKeyboardButton("🗑️ Clear Used Numbers", callback_data="clear_used"),
        types.InlineKeyboardButton("🔙 Back to Menu", callback_data="back_to_menu"),
    )
    return markup

def get_confirmation_keyboard(phone: str):
    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton("✅ Yes, Proceed", callback_data=f"proceed_{phone}"),
        types.InlineKeyboardButton("❌ Cancel", callback_data="cancel_referral"),
    )
    return markup

@bot.message_handler(commands=['start', 'menu'])
def start_command(message):
    chat_id = message.chat.id
    
    # Set first user as admin if not set
    data = load_data()
    if data.get("admin_chat_id") is None:
        set_admin_chat_id(chat_id)
        bot.send_message(chat_id, "🎉 You are now the **Admin** of this bot!")
    
    if not is_admin(chat_id):
        bot.send_message(chat_id, "❌ This bot is for admin use only.")
        return
    
    welcome_text = (
        "🧘 <b>Habit Yoga Referral Bot</b>\n\n"
        f"Fixed Refer Code: <code>{get_refer_code()}</code>\n"
        f"Usage: <b>{get_current_usage()}/{get_usage_limit()}</b>\n\n"
        "Choose an option below:"
    )
    bot.send_message(chat_id, welcome_text, parse_mode="HTML", reply_markup=get_main_menu_keyboard())

@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    chat_id = call.message.chat.id
    data = call.data
    
    if not is_admin(chat_id):
        bot.answer_callback_query(call.id, "Admin only!")
        return
    
    bot.answer_callback_query(call.id)
    
    if data == "new_referral":
        start_new_referral(chat_id)
    elif data == "check_number":
        bot.send_message(chat_id, "📱 Send the phone number to check (e.g. 9876543210):")
        bot.register_next_step_handler(call.message, process_check_number)
    elif data == "stats":
        show_stats(chat_id)
    elif data == "used_list":
        show_used_numbers(chat_id)
    elif data == "settings":
        show_settings(chat_id)
    elif data == "help":
        show_help(chat_id)
    elif data == "back_to_menu":
        start_command(call.message)
    elif data == "change_refer":
        bot.send_message(chat_id, "Enter new refer code:")
        bot.register_next_step_handler(call.message, change_refer_code)
    elif data == "change_limit":
        bot.send_message(chat_id, "Enter new usage limit (number):")
        bot.register_next_step_handler(call.message, change_limit)
    elif data == "clear_used":
        clear_used_numbers(chat_id)
    elif data.startswith("proceed_"):
        phone = data.replace("proceed_", "")
        proceed_with_referral(chat_id, phone)
    elif data == "cancel_referral":
        bot.send_message(chat_id, "❌ Referral cancelled.")
        if chat_id in user_states:
            del user_states[chat_id]

def start_new_referral(chat_id):
    if get_current_usage() >= get_usage_limit():
        bot.send_message(chat_id, f"❌ Usage limit reached ({get_current_usage()}/{get_usage_limit()})")
        return
    
    bot.send_message(chat_id, "📱 Enter phone number for new referral (e.g. 9876543210 or +919876543210):")
    bot.register_next_step_handler_by_chat_id(chat_id, process_phone_input)

def process_phone_input(message):
    chat_id = message.chat.id
    phone = message.text.strip()
    
    if not phone:
        bot.send_message(chat_id, "❌ Invalid phone. Try again.")
        return
    
    clean = clean_phone_number(phone)
    
    # === AUTO USED NUMBER CHECKER ===
    if is_number_used(clean):
        bot.send_message(
            chat_id, 
            f"⚠️ <b>This number is already used!</b>\n"
            f"📱 {clean}\n\n"
            "It was previously referred successfully.\n"
            "Do you want to proceed anyway?",
            parse_mode="HTML",
            reply_markup=get_confirmation_keyboard(clean)
        )
        return
    
    # Not used - ask confirmation to proceed
    bot.send_message(
        chat_id,
        f"✅ Number looks fresh!\n\n"
        f"📱 <b>{clean}</b>\n\n"
        "Proceed with registration & OTP?",
        parse_mode="HTML",
        reply_markup=get_confirmation_keyboard(clean)
    )

def proceed_with_referral(chat_id, phone):
    clean_phone = clean_phone_number(phone)
    
    bot.send_message(chat_id, f"⏳ Registering <b>{clean_phone}</b> with refer code <code>{get_refer_code()}</code>...", parse_mode="HTML")
    
    system = HabitYogaReferral()
    success, result = system.register_and_send_otp(clean_phone)
    
    if success:
        user_states[chat_id] = {
            "step": "otp",
            "phone": clean_phone,
            "ref_code": result
        }
        bot.send_message(
            chat_id,
            f"✅ <b>OTP Sent Successfully!</b>\n\n"
            f"📱 Phone: <code>{clean_phone}</code>\n"
            f"🔢 Reference: <code>{result}</code>\n\n"
            "Please enter the 6-digit OTP you received on SMS:",
            parse_mode="HTML"
        )
        bot.register_next_step_handler_by_chat_id(chat_id, process_otp_input)
    else:
        if result == "PHONE_ALREADY_REGISTERED":
            add_used_number(clean_phone)  # Auto mark as used
            bot.send_message(chat_id, f"❌ This number is <b>already registered</b> in Habit Yoga.\nIt has been automatically added to used numbers list.", parse_mode="HTML")
        else:
            bot.send_message(chat_id, f"❌ Failed: {result}")

def process_otp_input(message):
    chat_id = message.chat.id
    otp = message.text.strip()
    
    if chat_id not in user_states or user_states[chat_id]["step"] != "otp":
        bot.send_message(chat_id, "❌ No active referral session. Start again with /start")
        return
    
    state = user_states[chat_id]
    phone = state["phone"]
    ref_code = state["ref_code"]
    
    bot.send_message(chat_id, "⏳ Verifying OTP...")
    
    system = HabitYogaReferral()
    success, result = system.verify_otp(phone, ref_code, otp)
    
    if success:
        add_used_number(phone)
        add_to_history(phone, "success", f"Successfully registered with refer code {get_refer_code()}")
        
        success_text = (
            "🎉 <b>REFERRAL SUCCESSFUL!</b> 🎉\n\n"
            f"📱 Phone: <code>{phone}</code>\n"
            f"🔗 Refer Code: <code>{get_refer_code()}</code>\n"
            f"✨ Referral credited successfully!\n\n"
            f"Current Usage: <b>{get_current_usage()}/{get_usage_limit()}</b>"
        )
        bot.send_message(chat_id, success_text, parse_mode="HTML")
        
        # Optional: Send Telegram notification to admin (self)
        try:
            bot.send_message(chat_id, "🔔 New successful referral logged!")
        except:
            pass
    else:
        error = result.get("error", "Unknown error") if isinstance(result, dict) else str(result)
        add_to_history(phone, "failed", error)
        bot.send_message(chat_id, f"❌ Verification Failed: {error}")
    
    # Clear state
    if chat_id in user_states:
        del user_states[chat_id]
    
    # Show menu again
    bot.send_message(chat_id, "What would you like to do next?", reply_markup=get_main_menu_keyboard())

def process_check_number(message):
    chat_id = message.chat.id
    phone = message.text.strip()
    clean = clean_phone_number(phone)
    
    if is_number_used(clean):
        bot.send_message(chat_id, f"✅ <b>USED</b>\n📱 {clean}\n\nThis number is in your local used list.", parse_mode="HTML")
    else:
        bot.send_message(chat_id, f"🆕 <b>FRESH / NOT USED</b>\n📱 {clean}\n\nThis number has not been used yet in this bot.", parse_mode="HTML")

def show_stats(chat_id):
    data = load_data()
    usage = get_current_usage()
    limit = get_usage_limit()
    percent = int((usage / limit) * 100) if limit > 0 else 0
    
    stats_text = (
        "📊 <b>Habit Yoga Referral Stats</b>\n\n"
        f"🔗 Refer Code: <code>{get_refer_code()}</code>\n"
        f"📈 Usage: <b>{usage} / {limit}</b> ({percent}%)\n"
        f"📋 Total Used Numbers: <b>{len(data.get('used_numbers', []))}</b>\n"
        f"📝 Total History Entries: <b>{len(data.get('history', []))}</b>\n\n"
        f"Last 5 Referrals:"
    )
    
    history = data.get("history", [])[:5]
    if history:
        for h in history:
            status_emoji = "✅" if h["status"] == "success" else "❌"
            stats_text += f"\n{status_emoji} {h['timestamp']} | {h['phone']}"
    else:
        stats_text += "\nNo history yet."
    
    bot.send_message(chat_id, stats_text, parse_mode="HTML", reply_markup=get_main_menu_keyboard())

def show_used_numbers(chat_id):
    data = load_data()
    used = data.get("used_numbers", [])
    
    if not used:
        bot.send_message(chat_id, "📋 No used numbers yet.", reply_markup=get_main_menu_keyboard())
        return
    
    text = "📋 <b>Used Numbers List</b> (last 50 shown)\n\n"
    for i, num in enumerate(used[-50:], 1):
        text += f"{i}. <code>{num}</code>\n"
    
    if len(used) > 50:
        text += f"\n... and {len(used) - 50} more"
    
    bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=get_main_menu_keyboard())

def show_settings(chat_id):
    data = load_data()
    text = (
        "⚙️ <b>Bot Settings</b>\n\n"
        f"🔗 Current Refer Code: <code>{data.get('refer_code')}</code>\n"
        f"📈 Usage Limit: <b>{data.get('usage_limit')}</b>\n"
        f"👑 Admin Chat ID: <code>{data.get('admin_chat_id')}</code>\n\n"
        "Use buttons below to change settings:"
    )
    bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=get_settings_keyboard())

def change_refer_code(message):
    chat_id = message.chat.id
    new_code = message.text.strip()
    if new_code:
        update_setting("refer_code", new_code)
        bot.send_message(chat_id, f"✅ Refer code updated to: <code>{new_code}</code>", parse_mode="HTML")
    start_command(message)

def change_limit(message):
    chat_id = message.chat.id
    try:
        new_limit = int(message.text.strip())
        if new_limit > 0:
            update_setting("usage_limit", new_limit)
            bot.send_message(chat_id, f"✅ Usage limit updated to: <b>{new_limit}</b>", parse_mode="HTML")
        else:
            bot.send_message(chat_id, "❌ Limit must be positive number.")
    except:
        bot.send_message(chat_id, "❌ Invalid number.")
    start_command(message)

def clear_used_numbers(chat_id):
    data = load_data()
    data["used_numbers"] = []
    save_data(data)
    bot.send_message(chat_id, "🗑️ All used numbers cleared!", reply_markup=get_main_menu_keyboard())

def show_help(chat_id):
    help_text = (
        "❓ <b>Habit Yoga Referral Bot - Help</b>\n\n"
        "• <b>New Referral</b>: Start the full OTP flow\n"
        "• <b>Check Number</b>: Auto checker against local database\n"
        "• <b>Stats</b>: See usage, history\n"
        "• <b>Used Numbers</b>: View all tracked numbers\n"
        "• <b>Settings</b>: Change refer code, limit, clear list\n\n"
        "The bot automatically tracks used numbers and prevents duplicates.\n"
        "All data is saved locally in <code>data.json</code>.\n\n"
        "Made for easy & safe referrals ✨"
    )
    bot.send_message(chat_id, help_text, parse_mode="HTML", reply_markup=get_main_menu_keyboard())

# ============== HEALTH CHECK HTTP SERVER ==============
class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"status":"ok","service":"habit-yoga-referral-bot"}')

    def log_message(self, format, *args):
        pass  # Suppress access logs

def run_health_server():
    server = HTTPServer(("0.0.0.0", HEALTH_PORT), HealthHandler)
    print(f"🌐 Health server listening on 0.0.0.0:{HEALTH_PORT}")
    server.serve_forever()

# ============== RUN BOT ==============
if __name__ == "__main__":
    print("🧘 Habit Yoga Referral Bot is starting...")
    print(f"Bot Token: {BOT_TOKEN[:10]}...")
    print("Local storage: data.json")

    # Create data file if not exists
    load_data()

    # Start health check server in background thread
    health_thread = threading.Thread(target=run_health_server, daemon=True)
    health_thread.start()

    print("🤖 Starting Telegram bot polling...")
    bot.infinity_polling(skip_pending=True)
