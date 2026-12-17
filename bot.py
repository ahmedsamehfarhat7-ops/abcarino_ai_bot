"""
بوت تليجرام بيرد باستخدام Google Gemini API (مجاني).
"""

import os
import logging
from collections import defaultdict

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

from google import genai

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

MODEL_NAME = "gemini-2.5-flash"
MAX_HISTORY_MESSAGES = 20
SYSTEM_PROMPT = (
    "إنت مساعد ذكاء اصطناعي ودود بيرد على الناس في بوت تليجرام. "
    "رد بنفس لغة المستخدم (عربي أو إنجليزي)، وخلي ردودك واضحة ومختصرة "
    "إلا لو المستخدم طلب تفاصيل أكتر."
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

gemini_client = genai.Client(api_key=GEMINI_API_KEY)

conversation_history: dict[int, list[dict]] = defaultdict(list)


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    conversation_history[chat_id] = []
    await update.message.reply_text(
        "أهلاً! أنا بوت بيرد عليك باستخدام Gemini 🤖\n"
        "ابعتلي أي رسالة وهرد عليك.\n"
        "استخدم /reset لو عايز تبدأ محادثة جديدة."
    )


async def reset_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    conversation_history[chat_id] = []
    await update.message.reply_text("تم مسح المحادثة، ابدأ من جديد 👍")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    user_text = update.message.text

    conversation_history[chat_id].append({"role": "user", "parts": [{"text": user_text}]})
    conversation_history[chat_id] = conversation_history[chat_id][-MAX_HISTORY_MESSAGES:]

    await context.bot.send_chat_action(chat_id=chat_id, action="typing")

    try:
        response = gemini_client.models.generate_content(
            model=MODEL_NAME,
            contents=conversation_history[chat_id],
            config={"system_instruction": SYSTEM_PROMPT},
        )
        reply_text = (response.text or "").strip()

        if not reply_text:
            reply_text = "معلش، مقدرتش أرد على كده دلوقتي."

    except Exception as exc:  # noqa: BLE001
        logger.exception("Error calling Gemini API")
        reply_text = "حصل خطأ وأنا بحاول أرد، جرب تاني بعد شوية."

    conversation_history[chat_id].append({"role": "model", "parts": [{"text": reply_text}]})

    await update.message.reply_text(reply_text)


def main() -> None:
    if not TELEGRAM_BOT_TOKEN:
        raise RuntimeError("حدد متغير البيئة TELEGRAM_BOT_TOKEN الأول")
    if not GEMINI_API_KEY:
        raise RuntimeError("حدد متغير البيئة GEMINI_API_KEY الأول")

    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("reset", reset_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("البوت شغال...")
    application.run_polling()


if __name__ == "__main__":
    main()
