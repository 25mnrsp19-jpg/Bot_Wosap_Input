import logging
import os
import re
from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

# Fungsi custom untuk escape markdown v2 karena mungkin tidak tersedia
def escape_markdown_v2(text: str) -> str:
    """Escape special characters for MarkdownV2"""
    escape_chars = r'_*[]()~`>#+-=|{}.!'
    return re.sub(f'([{re.escape(escape_chars)}])', r'\\\1', str(text))

# Konfigurasi logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# Ambil konfigurasi dari environment
BOT_TOKEN = os.getenv("BOT_TOKEN")  # masukkan di Railway Variables
TARGET_USER_ID = int(os.getenv("TARGET_USER_ID", "0"))  # default 0 jika belum diisi

class PhoneBot:
    def __init__(self):
        self.waiting_for_number = {}

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        self.waiting_for_number[user_id] = True

        await update.message.reply_text(
            "🤖 *Bot Pengirim Nomor Telepon*\n\n"
            "Silakan masukkan nomor telepon (contoh: 62858578089187)\n"
            "Bot akan mengirim nomor tanpa kode negara (62) ke akun tujuan.",
            parse_mode="Markdown",
        )

    def process_phone_number(self, phone_number: str) -> str:
        """Proses nomor telepon: hapus karakter non-digit dan kode negara 62"""
        clean_number = "".join(filter(str.isdigit, phone_number))
        if clean_number.startswith("62"):
            return clean_number[2:]
        return clean_number

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        
        if not self.waiting_for_number.get(user_id, False):
            await update.message.reply_text("Gunakan /start untuk memulai proses input nomor telepon.")
            return

        text = update.message.text.strip()
        digits_only = "".join(filter(str.isdigit, text))
        
        if not digits_only:
            await update.message.reply_text(
                "❌ *Input tidak valid!*\n\n"
                "Harap masukkan nomor telepon yang valid (minimal satu angka).\n"
                "Contoh: 62858578089187",
                parse_mode="Markdown",
            )
            return

        processed_number = self.process_phone_number(text)

        try:
            await context.bot.send_message(
                chat_id=TARGET_USER_ID,
                text=f"`{processed_number}`",
                parse_mode="Markdown",
            )

            await update.message.reply_text(
                "✅ *Berhasil terkirim!*\n\n"
                f"Nomor asli: `{text}`\n"
                f"Nomor terkirim: `{processed_number}`\n\n"
                "Masukkan nomor lagi atau gunakan /start untuk memulai ulang.",
                parse_mode="Markdown",
            )

        except Exception as e:
            error_msg = str(e).lower()
            logger.error("Error sending message: %s", e)

            if "chat not found" in error_msg:
                error_text = (
                    "❌ *Target chat tidak ditemukan!*\n\n"
                    "User tujuan belum pernah /start bot ini."
                )
            elif "blocked" in error_msg:
                error_text = (
                    "❌ *Bot diblokir oleh user tujuan!*\n\n"
                    "Minta user untuk unblock bot terlebih dahulu."
                )
            elif "forbidden" in error_msg:
                error_text = (
                    "❌ *Tidak ada izin mengirim pesan!*\n\n"
                    "Pastikan user tujuan sudah /start bot ini."
                )
            else:
                error_text = (
                    "❌ *Gagal mengirim pesan!*\n\n"
                    f"Error: `{str(e)}`"
                )

            await update.message.reply_text(error_text, parse_mode="Markdown")

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        help_text = (
            "🤖 *Bot Pengirim Nomor Telepon*\n\n"
            "/start - Mulai proses input nomor\n"
            "/help - Bantuan\n"
            "/myid - Lihat Chat ID Anda\n"
            "/test - Test koneksi ke target user\n\n"
            "Contoh input: `62858578089187`\n"
            "Output: `858578089187`"
        )
        await update.message.reply_text(help_text, parse_mode="Markdown")

    async def get_my_id(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_id = update.effective_user.id
        username = update.effective_user.username or "Tidak ada username"
        first_name = update.effective_user.first_name or "Tidak ada nama"

        await update.message.reply_text(
            "👤 *Info Akun Anda:*\n\n"
            f"Chat ID: `{user_id}`\n"
            f"Username: @{username}\n"
            f"Nama: {first_name}\n\n"
            f"Target saat ini: `{TARGET_USER_ID}`",
            parse_mode="Markdown",
        )

    async def test_connection(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        try:
            await context.bot.send_message(
                chat_id=TARGET_USER_ID,
                text="🔄 Test koneksi dari bot"
            )
            await update.message.reply_text(
                "✅ *Test berhasil!*",
                parse_mode="Markdown",
            )
        except Exception as e:
            error_msg = str(e)
            logger.error("Test connection error: %s", error_msg)
            await update.message.reply_text(
                "❌ *Test gagal!*\n\n"
                f"Error: `{error_msg}`",
                parse_mode="Markdown",
            )

def main():
    if not BOT_TOKEN:
        print("❌ Error: BOT_TOKEN belum diatur di environment variables!")
        return
    if not TARGET_USER_ID:
        print("⚠️ Peringatan: TARGET_USER_ID belum diatur, bot tidak tahu tujuan pesan!")

    phone_bot = PhoneBot()
    application = ApplicationBuilder().token(BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", phone_bot.start))
    application.add_handler(CommandHandler("help", phone_bot.help_command))
    application.add_handler(CommandHandler("myid", phone_bot.get_my_id))
    application.add_handler(CommandHandler("test", phone_bot.test_connection))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, phone_bot.handle_message))

    print("🤖 Bot sedang berjalan...")
    application.run_polling()

if __name__ == "__main__":
    main()
