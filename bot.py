import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from config import settings
from database.session import init_db
from handlers import (
    common_router, survey_router, settings_router, stats_router, ai_chat_router
)
from services.scheduler_service import SchedulerService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - [%(levelname)s] - %(name)s - %(message)s"
)
logger = logging.getLogger(__name__)

async def main():
    logger.info("Starting AI Diary Bot...")

    # 1. Initialize SQLite database schemas
    await init_db()
    logger.info("Database initialized.")

    # 2. Setup Bot and Dispatcher
    bot = Bot(token=settings.BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())

    # 3. Include Handlers
    dp.include_router(common_router)
    dp.include_router(survey_router)
    dp.include_router(settings_router)
    dp.include_router(stats_router)
    dp.include_router(ai_chat_router)

    # 4. Start Background Scheduler for Reminders
    scheduler_service = SchedulerService(bot=bot)
    scheduler_service.start()

    logger.info("Bot is ready and listening for events!")
    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
    finally:
        await bot.session.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot stopped.")
