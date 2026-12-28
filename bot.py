import os
import time
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
import telebot
import requests

# 1. ضع التوكن الخاص بك هنا بين علامتي التنصيص
BOT_TOKEN = "9019613965:AAGyQfYsPqN6QY7NoNCMtvt2mVrMMAb5dz8"
bot = telebot.TeleBot(BOT_TOKEN)

# 2. ضع عنوان عقد عملتك POLD هنا بعد إنشائها على Clanker
POLD_CONTRACT = "0xYourPoldContractAddressHere"

# روابط الشراء والتشارت مقسمة لمنع الاختصار أثناء النسخ
POLD_BUY_LINK = "https://" + "app.uniswap.org" + "/swap?chain=base&outputCurrency=" + POLD_CONTRACT
POLD_CHART_LINK = "https://" + "dexscreener.com" + "/base/" + POLD_CONTRACT

# سيرفر خفيف لإبقاء استضافة Render المجانية نشطة
class HealthCheckHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/plain")
        self.end_headers()
        self.wfile.write(b"POLD Shield Bot is Alive!")
    def log_message(self, format, *args):
        pass

def run_web_server():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(("0.0.0.0", port), HealthCheckHandler)
    server.serve_forever()

# رسالة الترحيب وقصة الدرع
@bot.message_handler(commands=['start'])
def send_welcome(message):
    welcome_text = (
        "🛡️ **أهلاً بك في درع POLD الأمني (POLD Shield)**\n\n"
        "في سوق مليء بالمخاطر، كن جريئاً (**Be BOLD**) واستثمر بأمان.\n"
        "أرسل لي **عنوان العقد (Contract Address)** لأي عملة على شبكة **Base** أو **Clanker** وسأفحصها لك فوراً.\n\n"
        f"🔋 *مدعوم بطاقة عملة $POLD* | [اشترِ الدرع الآن]({POLD_BUY_LINK})"
    )
    bot.reply_to(message, welcome_text, parse_mode="Markdown", disable_web_page_preview=True)

# أمر عرض معلومات عملة POLD وقصتها
@bot.message_handler(commands=['pold'])
def send_pold_info(message):
    pold_text = (
        "🛡️ **عملة درع POLD ($POLD)**\n"
        "━━━━━━━━━━━━━━━━━━\n"
        "• **القصة:** الوقود ومفتاح الأمان لمنظومة POLD Shield.\n"
        "• **الشبكة:** Base (Clanker Fair Launch)\n"
        "• **السيولة:** مقفلة 100% للأبد 🔒\n"
        f"• **عنوان العقد (CA):** `{POLD_CONTRACT}`\n\n"
        f"💰 [الشراء عبر Uniswap]({POLD_BUY_LINK}) | 📈 [الشارت المباشر]({POLD_CHART_LINK})"
    )
    bot.reply_to(message, pold_text, parse_mode="Markdown", disable_web_page_preview=True)

# استقبال عنوان العقد وفحصه على شبكة Base
@bot.message_handler(func=lambda message: message.text and message.text.strip().startswith("0x") and len(message.text.strip()) == 42)
def scan_token(message):
    contract = message.text.strip().lower()
    wait_msg = bot.reply_to(message, "⏳ **درع POLD يفحص العقد الذكي على شبكة Base...**", parse_mode="Markdown")

    # روابط الفحص وجلب السعر مقسمة لضمان عملها 100%
    sec_url = "https://" + "api.gopluslabs.io" + "/api/v1/token_security/8453?contract_addresses=" + contract
        dex_url = "https://" + "api." + "dexscreener.com" + "/latest/dex/tokens/" + contract
    chart_url = "https://" + "dexscreener.com" + "/base/" + contract

    try:
        sec_res = requests.get(sec_url, timeout=15).json()
        result_dict = sec_res.get("result") or {}
        data = result_dict.get(contract)

        if not data:
            bot.edit_message_text("❌ لم أجد بيانات لهذا العقد على شبكة Base. تأكد من صحة العنوان.", message.chat.id, wait_msg.message_id)
            return

        # جلب السعر والسيولة من DexScreener
        price_usd = "غير متوفر"
        liquidity_usd = "غير متوفر"
        try:
            dex_res = requests.get(dex_url, timeout=15).json()
            pairs = dex_res.get("pairs") or []
            if pairs:
                price_usd = "$" + str(pairs[0].get("priceUsd", "0"))
                liq = pairs[0].get("liquidity", {}).get("usd", 0)
                liquidity_usd = f"${liq:,.0f}"
        except Exception:
            pass

        name = data.get("token_name", "غير معروف")
        symbol = data.get("token_symbol", "N/A")
        is_honeypot = "🔴 نعم (فخ بيع!)" if data.get("is_honeypot") == "1" else "🟢 لا (آمن للبيع)"
        is_open = "🟢 نعم (موثق)" if data.get("is_open_source") == "1" else "🔴 لا (مخفي)"
        
        buy_tax = float(data.get("buy_tax") or 0) * 100
        sell_tax = float(data.get("sell_tax") or 0) * 100

        if data.get("is_honeypot") == "1" or sell_tax > 15:
            shield_status = "🔴 **تحذير: العملة لم تجتز فحص درع POLD!**"
        else:
            shield_status = "🟢 **الحالة: اجتاز فحص درع POLD (+) بنجاح**"

        report = (
            f"🛡️ **تقرير درع POLD: {name} (${symbol})**\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"{shield_status}\n\n"
            f"💰 **السعر:** {price_usd}\n"
            f"💧 **السيولة:** {liquidity_usd}\n"
            f"🍯 **هل هي Honeypot؟:** {is_honeypot}\n"
            f"📄 **العقد مفتوح المصدر؟:** {is_open}\n"
            f"📊 **الضرائب:** شراء {buy_tax:.1f}% | بيع {sell_tax:.1f}%\n"
            f"━━━━━━━━━━━━━━━━━━\n"
            f"⚡ *تم الفحص مجاناً عبر نظام POLD*\n"
            f"🔗 [شراء $POLD]({POLD_BUY_LINK}) | [تشارت العملة]({chart_url})"
        )

        bot.edit_message_text(report, message.chat.id, wait_msg.message_id, parse_mode="Markdown", disable_web_page_preview=True)

    except Exception as e:
        print("Scan Error:", e)
        bot.edit_message_text("⚠️ تعذر جلب البيانات حالياً، حاول مرة أخرى بعد ثوانٍ.", message.chat.id, wait_msg.message_id)

if __name__ == "__main__":
    threading.Thread(target=run_web_server, daemon=True).start()
    bot.remove_webhook()
    time.sleep(2)
    print("✅ البوت يعمل الآن بنجاح...")
    bot.infinity_polling(skip_pending=True)
