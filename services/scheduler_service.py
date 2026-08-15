import logging
from datetime import datetime, date
import pytz
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from aiogram import Bot
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from database.session import async_session_factory
from database.crud import get_all_active_users, calculate_diary_streak

logger = logging.getLogger(__name__)

class SchedulerService:
    def __init__(self, bot: Bot):
        self.bot = bot
        self.scheduler = AsyncIOScheduler()

    def start(self):
        # Check every minute for users needing reminders
        self.scheduler.add_job(
            self.check_and_send_reminders,
            trigger="cron",
            minute="*",
            id="diary_reminder_job",
            replace_existing=True
        )
        self.scheduler.start()
        logger.info("Scheduler service started.")

    async def check_and_send_reminders(self):
        async with async_session_factory() as session:
            users = await get_all_active_users(session)
            for user in users:
                try:
                    user_tz = pytz.timezone(user.timezone or "Europe/Moscow")
                    now_user = datetime.now(user_tz)
                    current_time_str = now_user.strftime("%H:%M")

                    if current_time_str == user.reminder_time:
                        streak = await calculate_diary_streak(session, user.telegram_id, target_date=now_user.date())
                        await self.send_diary_reminder(user.telegram_id, streak)
                except Exception as e:
                    logger.error(f"Error checking reminder for user {user.telegram_id}: {e}")

    async def send_diary_reminder(self, user_id: int, streak: int):
        streak_emoji = "🔥" if streak > 0 else "✨"
        text = (
            f"🌙 **Время заполнить дневник!**\n\n"
            f"{streak_emoji} **Ударный режим:** `{streak}` дн. подряд\n\n"
            "Выдели 3–5 минут, чтобы подвести итоги дня, зафиксировать привычки и получить вечернее AI-саммари."
        )
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✍️ Заполнить дневник сейчас", callback_data="start_survey")]
        ])
        try:
            await self.bot.send_message(chat_id=user_id, text=text, reply_markup=kb, parse_mode="Markdown")
        except Exception as e:
            logger.error(f"Failed to send reminder to {user_id}: {e}")
