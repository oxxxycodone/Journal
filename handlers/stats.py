from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from database.session import async_session_factory
from database.crud import (
    calculate_diary_streak, calculate_clean_streak, get_user_history
)
from services.export_service import export_service
from keyboards.survey_kb import get_export_kb, get_main_menu_kb

router = Router()

@router.message(Command("stats"))
@router.callback_query(F.data == "view_stats")
async def show_stats(event: Message | CallbackQuery):
    user_id = event.from_user.id
    async with async_session_factory() as session:
        diary_streak = await calculate_diary_streak(session, user_id)
        smoke_clean = await calculate_clean_streak(session, user_id, "smoked")
        fap_clean = await calculate_clean_streak(session, user_id, "masturbated")
        history = await get_user_history(session, user_id, days=30)

    total_entries = sum(1 for _, d in history if d is not None)
    sport_days = sum(1 for h, _ in history if h and h.sport in ("Да", "Частично"))
    english_days = sum(1 for h, _ in history if h and h.english)
    meditation_days = sum(1 for h, _ in history if h and h.meditation)

    stats_text = (
        "📊 **Твоя статистика и прогресс (30 дней):**\n\n"
        f"🔥 **Ударный режим дневника:** `{diary_streak}` дн. подряд\n"
        f"🛡 **Чистых дней без курения:** `{smoke_clean}` дн.\n"
        f"🛡 **Дней чистых от порно/срывов:** `{fap_clean}` дн.\n\n"
        f"📝 Всего записей в дневнике: `{total_entries}` / 30\n"
        f"💪 Тренировок/спорта: `{sport_days}` дн.\n"
        f"🇬🇧 Английского языка: `{english_days}` дн.\n"
        f"🧘 Медитаций: `{meditation_days}` дн.\n\n"
        "Продолжай в том же духе! Каждая отметка приближает тебя к лучшей версии себя."
    )

    if isinstance(event, CallbackQuery):
        await event.message.edit_text(stats_text, reply_markup=get_main_menu_kb(), parse_mode="Markdown")
        await event.answer()
    else:
        await event.answer(stats_text, reply_markup=get_main_menu_kb(), parse_mode="Markdown")


@router.message(Command("export"))
@router.callback_query(F.data == "open_export")
async def open_export_menu(event: Message | CallbackQuery):
    text = "📥 **Выберите формат выгрузки ваших данных:**"
    if isinstance(event, CallbackQuery):
        await event.message.edit_text(text, reply_markup=get_export_kb(), parse_mode="Markdown")
        await event.answer()
    else:
        await event.answer(text, reply_markup=get_export_kb(), parse_mode="Markdown")


@router.callback_query(F.data == "export_excel_30")
async def export_excel_handler(callback: CallbackQuery):
    await callback.answer("⏳ Генерирую файл Excel...")
    async with async_session_factory() as session:
        file = await export_service.generate_excel_export(session, callback.from_user.id, days=30)
    await callback.message.answer_document(file, caption="📊 Ваша выгрузка дневника и привычек за 30 дней в Excel.")


@router.callback_query(F.data == "export_md_7")
async def export_md_handler(callback: CallbackQuery):
    await callback.answer("⏳ Формирую дайджест Markdown...")
    async with async_session_factory() as session:
        file = await export_service.generate_markdown_report(session, callback.from_user.id, days=7)
    await callback.message.answer_document(file, caption="📖 Ваш текстовый отчет и дневник за последние 7 дней.")
