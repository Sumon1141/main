import os
import asyncio
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
    MessageHandler,
    filters
)
import httpx

# Logging setup (Troubleshooting system)
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ==================== CONFIGURATION ====================
BOT_TOKEN = "8781669855:AAF4QuFseW8OEEUeQPv2iYBYQ-LPb9a8yAA"  # আপনার টেলিগ্রাম বট টোকেন দিন
ADMIN_IDS = [7690039209]                # আপনার নিজের Telegram Numeric User ID দিন

# Dynamic Global Panel Configuration
PANEL_CONFIG = {
    "BASE_URL": "https://api.zenexnetwork.com/v1/getnum",
    "API_KEY": "ZNX_I5SATVM9HCEU9WKG5X0YZUH7"
}
# =======================================================

def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS

# --- GUI Keyboards ---

def main_menu_keyboard():
    keyboard = [
        [
            InlineKeyboardButton("🌐 প্যানেল সার্ভিসেস", callback_data="btn_services"),
            InlineKeyboardButton("📊 বটের স্ট্যাটাস", callback_data="btn_status")
        ],
        [
            InlineKeyboardButton("⚙️ অ্যাডমিন কন্ট্রোল প্যানেল", callback_data="btn_admin")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

def admin_keyboard():
    keyboard = [
        [
            InlineKeyboardButton("🔗 Change Panel URL", callback_data="admin_set_url"),
            InlineKeyboardButton("🔑 Change API Key", callback_data="admin_set_key")
        ],
        [
            InlineKeyboardButton("🛠️ API Health Check", callback_data="btn_services"),
            InlineKeyboardButton("🔙 Main Menu", callback_data="btn_main_menu")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

# --- Core Commands ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_first_name = update.effective_user.first_name
    text = (
        f"👑 **WELCOME TO PREMIUM SMS OTP PANEL BOT** 👑\n\n"
        f"হ্যালো **{user_first_name}**! এই বটের মাধ্যমে আপনি আপনার এসএমএস প্যানেল নিয়ন্ত্রণ, "
        f"নম্বর গ্রহণ এবং অটোমেটিক OTP মনিটর করতে পারবেন।\n\n"
        f"💎 **Panel Status:** `{PANEL_CONFIG['BASE_URL']}`\n"
        f"👇 নিচের মেনু থেকে অপশন সিলেক্ট করুন:"
    )
    if update.message:
        await update.message.reply_text(text, reply_markup=main_menu_keyboard(), parse_mode="Markdown")
    else:
        await update.callback_query.edit_message_text(text, reply_markup=main_menu_keyboard(), parse_mode="Markdown")

async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        msg = "❌ **Access Denied!** আপনি এই বটের অ্যাডমিন নন।"
        if update.callback_query:
            return await update.callback_query.answer(msg, show_alert=True)
        return await update.message.reply_text(msg)

    text = (
        "⚙️ **ADMIN CONTROL PANEL**\n"
        "────────────────────────\n"
        f"🔹 **Current URL:** `{PANEL_CONFIG['BASE_URL']}`\n"
        f"🔹 **API Key:** `{PANEL_CONFIG['API_KEY'][:6]}...***`\n"
        "────────────────────────\n"
        "💡 **কমান্ড টিপস:**\n"
        "• ডোমেন পরিবর্তন করতে: `/setpanel https://newpanel.com` \n"
        "• API Key পরিবর্তন করতে: `/setkey YOUR_API_KEY`"
    )
    if update.callback_query:
        await update.callback_query.edit_message_text(text, reply_markup=admin_keyboard(), parse_mode="Markdown")
    else:
        await update.message.reply_text(text, reply_markup=admin_keyboard(), parse_mode="Markdown")

# --- Dynamic Admin Settings via Commands ---

async def set_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return await update.message.reply_text("❌ পারমিশন নেই!")
    
    if not context.args:
        return await update.message.reply_text("⚠️ **ভুল পদ্ধতি!**\nউদাহরণ: `/setpanel https://zenexpanel.com`", parse_mode="Markdown")
    
    new_url = context.args[0].strip().rstrip("/")
    PANEL_CONFIG["BASE_URL"] = new_url
    await update.message.reply_text(f"✅ **Panel URL Successfully Updated!**\nNew Target: `{new_url}`", parse_mode="Markdown")

async def set_key(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        return await update.message.reply_text("❌ পারমিশন নেই!")
    
    if not context.args:
        return await update.message.reply_text("⚠️ **ভুল পদ্ধতি!**\nউদাহরণ: `/setkey your_new_api_key`", parse_mode="Markdown")
    
    new_key = context.args[0].strip()
    PANEL_CONFIG["API_KEY"] = new_key
    await update.message.reply_text("✅ **API Key Successfully Updated!**", parse_mode="Markdown")

# --- API Services & Smart Error Troubleshooting ---

async def fetch_services_logic(chat_id, context):
    url = f"{PANEL_CONFIG['BASE_URL']}/api/liveaccess"
    headers = {"X-API-Key": PANEL_CONFIG["API_KEY"]}
    
    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            res = await client.get(url, headers=headers)
            
            if res.status_code == 200:
                data = res.json()
                msg = f"✅ **প্যানেল কানেকশন সফল!**\n\n```json\n{str(data)[:350]}...\n```"
                await context.bot.send_message(chat_id, msg, parse_mode="Markdown")
            elif res.status_code in [401, 403]:
                msg = (
                    "🚨 **API KEY ERROR! (Status Code: 401/403)**\n\n"
                    "🔍 **সমস্যা:** আপনার দেওয়া API Key টি ভুল অথবা প্যানেলে ব্লক করা হয়েছে।\n"
                    "🛠️ **সমাধান:** `/setkey <সঠিক_কি>` ব্যবহার করে সঠিক API Key সেট করুন।"
                )
                await context.bot.send_message(chat_id, msg, parse_mode="Markdown")
            elif res.status_code == 404:
                msg = (
                    "🚨 **ENDPOINT ERROR! (Status Code: 404)**\n\n"
                    "🔍 **সমস্যা:** প্যানেলের Base URL এ সমস্যা আছে বা `/api/liveaccess` এন্ডপয়েন্ট পাওয়া যাচ্ছে না।\n"
                    "🛠️ **সমাধান:** `/setpanel <সঠিক_ডোমেন>` দিয়ে প্যানেল URL আপডেট করুন।"
                )
                await context.bot.send_message(chat_id, msg, parse_mode="Markdown")
            else:
                await context.bot.send_message(chat_id, f"⚠️ Server Returned Error Code: `{res.status_code}`")

    except httpx.RequestError as e:
        msg = (
            f"🚨 **NETWORK CONNECTION ERROR!**\n\n"
            f"🔍 **টেকনিক্যাল ডিটেইলস:** `{str(e)}`\n"
            f"🛠️ **কীভাবে ঠিক করবেন:**\n"
            f"1. প্যানেলের ওয়েবসাইট লিংক ঠিক আছে কিনা `/setpanel` এ চেক করুন।\n"
            f"2. প্যানেলের সার্ভার ডাউন বা রেন্ডারের ক্লাউড রিকোয়েস্ট ব্লক করছে কিনা দেখুন।"
        )
        await context.bot.send_message(chat_id, msg, parse_mode="Markdown")
    except Exception as e:
        await context.bot.send_message(chat_id, f"🚨 **System Exception:** `{str(e)}`\nকোডে বা ডেটা রিডিং প্রক্রিয়ায় কোনো অনাকাঙ্ক্ষিত এরর হয়েছে।")

# --- Get Number & Auto OTP Monitor ---

async def get_number(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        return await update.message.reply_text("📱 **নম্বর নিতে সার্ভিস আইডি টাইপ করুন!**\nউদাহরণ: `/getnum telegram` বা `/getnum whatsapp`", parse_mode="Markdown")
    
    service_id = context.args[0]
    url = f"{PANEL_CONFIG['BASE_URL']}/api/getnum"
    headers = {"X-API-Key": PANEL_CONFIG["API_KEY"]}
    params = {"service": service_id}
    
    status_msg = await update.message.reply_text(f"⏳ `{service_id}`-এর জন্য প্যানেল থেকে নম্বর রিকোয়েস্ট করা হচ্ছে...", parse_mode="Markdown")
    
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            res = await client.get(url, headers=headers, params=params)
            
            if res.status_code != 200:
                return await status_msg.edit_text(
                    f"❌ **নম্বর নেওয়া যায়নি! (HTTP {res.status_code})**\n"
                    "💡 **সম্ভাব্য কারণ:** প্যানেলে ব্যালেন্স কম বা ওই সার্ভিসের কোনো নম্বর খালি নেই।"
                )
            
            data = res.json()
            phone_num = data.get("number")
            req_id = data.get("id")
            
            if not phone_num:
                return await status_msg.edit_text("❌ প্যানেল নম্বর প্রোভাইড করেনি! কিছুক্ষণ পর ট্রাই করুন।")
            
            card_text = (
                "📱 **NEW NUMBER RECEIVED!**\n"
                "────────────────────────\n"
                f"📞 **Number:** `{phone_num}`\n"
                f"🆔 **Request ID:** `{req_id}`\n"
                f"🛠️ **Service:** `{service_id.upper()}`\n"
                "────────────────────────\n"
                "🔄 *অটোমেটিক OTP চেক সক্রিয় করা হয়েছে... (অপেক্ষা করুন)*"
            )
            await status_msg.edit_text(card_text, parse_mode="Markdown")
            
            # Auto OTP Monitor Process
            asyncio.create_task(auto_monitor_otp(update.effective_chat.id, req_id, context))

    except Exception as e:
        await status_msg.edit_text(f"🚨 **রানিং এরর:** `{str(e)}`")

async def auto_monitor_otp(chat_id, req_id, context):
    """ব্যাগ্রাউন্ডে অটোমেটিক OTP এর জন্য প্যানেলে রিকোয়েস্ট পাঠাবে"""
    url = f"{PANEL_CONFIG['BASE_URL']}/api/otps"
    headers = {"X-API-Key": PANEL_CONFIG["API_KEY"]}
    params = {"id": req_id}
    
    for _ in range(24): # ২ মিনিট ধরে প্রতি ৫ সেকেন্ড পর পর চেষ্টা করবে
        await asyncio.sleep(5)
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.get(url, headers=headers, params=params)
                if res.status_code == 200:
                    data = res.json()
                    otp_code = data.get("otp") or data.get("code")
                    if otp_code:
                        otp_text = (
                            "🎉 **OTP RECEIVED SUCCESSFULLY!** 🎉\n"
                            "────────────────────────\n"
                            f"🔐 **OTP CODE:** `{otp_code}`\n"
                            f"🆔 **Request ID:** `{req_id}`\n"
                            "────────────────────────"
                        )
                        await context.bot.send_message(chat_id, otp_text, parse_mode="Markdown")
                        return
        except Exception:
            pass
            
    await context.bot.send_message(chat_id, f"⏰ Request ID `{req_id}`-এর টাইমআউট হয়ে গেছে! কোনো OTP পাওয়া যায়নি।", parse_mode="Markdown")

# --- Inline Callbacks ---

async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    data = query.data
    chat_id = query.message.chat_id
    
    if data == "btn_main_menu":
        await start(update, context)
    elif data == "btn_admin":
        await admin_panel(update, context)
    elif data == "btn_status":
        status_text = (
            "📊 **SYSTEM STATUS & INFO**\n"
            "────────────────────────\n"
            f"🟢 **Bot Engine:** Online\n"
            f"🌐 **Connected Panel:** `{PANEL_CONFIG['BASE_URL']}`\n"
            f"🔑 **Key Configured:** Yes\n"
            "────────────────────────"
        )
        await query.message.edit_text(status_text, reply_markup=main_menu_keyboard(), parse_mode="Markdown")
    elif data == "btn_services":
        await fetch_services_logic(chat_id, context)
    elif data == "admin_set_url":
        await query.message.reply_text("👉 প্যানেল URL পরিবর্তন করতে লিখুন: `/setpanel https://yourdomain.com`", parse_mode="Markdown")
    elif data == "admin_set_key":
        await query.message.reply_text("👉 API Key পরিবর্তন করতে লিখুন: `/setkey your_api_key`", parse_mode="Markdown")

# --- Main Bot Execution ---

def main():
    if BOT_TOKEN == "YOUR_TELEGRAM_BOT_TOKEN":
        print("❌ Error: BOT_TOKEN সেট করা হয়নি! কোডে আপনার সঠিক বট টোকেন বসান।")
        return

    app = Application.builder().token(BOT_TOKEN).build()

    # Commands
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin_panel))
    app.add_handler(CommandHandler("setpanel", set_panel))
    app.add_handler(CommandHandler("setkey", set_key))
    app.add_handler(CommandHandler("getnum", get_number))
    
    # Callbacks
    app.add_handler(CallbackQueryHandler(callback_handler))

    print("🚀 PREMIUM BOT STARTED SUCCESSFULLY...")
    app.run_polling()

if __name__ == "__main__":
    main()
