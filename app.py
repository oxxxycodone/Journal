import asyncio
import threading
import gradio as gr
import logging
from bot import main as run_bot

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - [%(levelname)s] - %(name)s - %(message)s"
)
logger = logging.getLogger(__name__)

def start_bot_thread():
    """Run asyncio bot event loop in background thread."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        loop.run_until_complete(run_bot())
    except Exception as e:
        logger.error(f"Telegram Bot crashed: {e}", exc_info=True)

# Start Telegram Bot in background
bot_thread = threading.Thread(target=start_bot_thread, daemon=True)
bot_thread.start()

# Build simple status interface for Hugging Face Spaces
with gr.Blocks(title="AI Diary Telegram Bot") as demo:
    gr.Markdown(
        """
        # 🤖 AI Личный Дневник & Трекер Привычек
        ### Статус: ✅ **Бот запущен и работает в Telegram 24/7**
        
        Этот Hugging Face Space обеспечивает работу Telegram-бота и обработку запросов нейросетью Google Gemini.
        
        - 📱 **Telegram:** Откройте вашего бота в Telegram и отправьте `/start`
        - ⚡ **AI-движок:** Google Gemini API
        - 🛡 **CBT-рефлексия:** Активна
        """
    )

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7860)
