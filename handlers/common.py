from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from database.session import async_session_factory
from database.crud import get_or_create_user, calculate_diary_streak
from keyboards.survey_kb import get_main_menu_kb

router = Router()

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    async with async_session_factory() as session:
        user = await get_or_create_user(
            session,
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            full_name=message.from_user.full_name
        )
        streak = await calculate_diary_streak(session, message.from_user.id)

    welcome_text = (
        f"👋 Привет, **{message.from_user.first_name}**!\n\n"
        f"Я твой **личный AI-дневник и трекер привычек**.\n\n"
        f"🔥 **Текущий ударный режим:** `{streak}` дн. подряд\n\n"
        "✨ **Что я умею:**\n"
        "• ⚡ Трекер привычек с подсчетом «чистых дней»\n"
        "• 📝 Дневник с поддержкой текста и **голосовых сообщений**\n"
        "• 📸 Сохранение фото каждого дня\n"
        "• 🤖 Умные уточняющие вопросы и коучинг-саммари от AI\n"
        "• 🛡 Бережная КПТ-рефлексия при срывах\n"
        "• 📊 Синхронизация в Google Таблицы и выгрузка отчетов в Excel\n\n"
        "Используй меню ниже для управления:"
    )
    await message.answer(welcome_text, reply_markup=get_main_menu_kb(), parse_mode="Markdown")


@router.message(Command("cancel"))
@router.callback_query(F.data == "cancel_survey")
async def cancel_action(event: Message | CallbackQuery, state: FSMContext):
    await state.clear()
    text = "🚫 Текущее действие отменено. Вы вернулись в главное меню."
    if isinstance(event, CallbackQuery):
        await event.message.edit_text(text, reply_markup=get_main_menu_kb())
        await event.answer()
    else:
        await event.answer(text, reply_markup=get_main_menu_kb())


@router.callback_query(F.data == "back_to_menu")
async def back_to_menu_handler(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    async with async_session_factory() as session:
        streak = await calculate_diary_streak(session, callback.from_user.id)

    menu_text = (
        f"🏠 **Главное меню**\n\n"
        f"🔥 **Ударный режим:** `{streak}` дн. подряд\n"
        "Выберите действие:"
    )
    await callback.message.edit_text(menu_text, reply_markup=get_main_menu_kb(), parse_mode="Markdown")
    await callback.answer()


@router.message(Command("help"))
async def cmd_help(message: Message):
    help_text = (
        "💡 **Команды бота:**\n\n"
        "• `/start` — Главное меню и статистика\n"
        "• `/stats` — Подробная статистика привычек и стриков\n"
        "• `/export` — Выгрузка данных в Excel или Markdown\n"
        "• `/cancel` — Сброс текущего опроса или диалога\n"
        "• `/help` — Справка"
    )
    await message.answer(help_text, reply_markup=get_main_menu_kb(), parse_mode="Markdown")
