import re
import pytz
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from database.session import async_session_factory
from database.crud import get_or_create_user, update_user_settings
from states.survey_states import SettingsStates
from keyboards.survey_kb import get_settings_kb, get_main_menu_kb

router = Router()

@router.callback_query(F.data == "open_settings")
async def open_settings_handler(callback: CallbackQuery):
    async with async_session_factory() as session:
        user = await get_or_create_user(session, callback.from_user.id)
        
    text = (
        "⚙️ **Настройки бота**\n\n"
        f"⏰ Время напоминания: `{user.reminder_time}`\n"
        f"🌍 Часовой пояс: `{user.timezone}`\n\n"
        "Нажмите на кнопку ниже, чтобы изменить параметры:"
    )
    await callback.message.edit_text(
        text, 
        reply_markup=get_settings_kb(user.reminder_time, user.timezone),
        parse_mode="Markdown"
    )
    await callback.answer()


@router.callback_query(F.data == "set_reminder_time")
async def ask_reminder_time(callback: CallbackQuery, state: FSMContext):
    await state.set_state(SettingsStates.setting_time)
    await callback.message.edit_text(
        "⏰ **Введите новое время вечернего напоминания** в формате `ЧЧ:ММ` (например: `21:30` или `23:00`):",
        parse_mode="Markdown"
    )
    await callback.answer()


@router.message(SettingsStates.setting_time)
async def process_reminder_time(message: Message, state: FSMContext):
    time_str = message.text.strip()
    if not re.match(r"^([01]\d|2[0-3]):([0-5]\d)$", time_str):
        await message.answer("⚠️ Неверный формат времени. Введите в формате `ЧЧ:ММ` (например: `22:00`):")
        return

    async with async_session_factory() as session:
        await update_user_settings(session, message.from_user.id, reminder_time=time_str)

    await state.clear()
    await message.answer(
        f"✅ Время вечернего напоминания успешно обновлено на `{time_str}`!",
        reply_markup=get_main_menu_kb(),
        parse_mode="Markdown"
    )


@router.callback_query(F.data == "set_timezone")
async def ask_timezone(callback: CallbackQuery, state: FSMContext):
    await state.set_state(SettingsStates.setting_timezone)
    await callback.message.edit_text(
        "🌍 **Введите ваш часовой пояс** в формате IANA (например: `Europe/Moscow`, `Asia/Almaty`, `Europe/Kiev`, `Asia/Tbilisi`):",
        parse_mode="Markdown"
    )
    await callback.answer()


@router.message(SettingsStates.setting_timezone)
async def process_timezone(message: Message, state: FSMContext):
    tz_str = message.text.strip()
    if tz_str not in pytz.all_timezones:
        await message.answer("⚠️ Неизвестный часовой пояс. Пример корректного: `Europe/Moscow` или `Asia/Yekaterinburg`:")
        return

    async with async_session_factory() as session:
        await update_user_settings(session, message.from_user.id, timezone=tz_str)

    await state.clear()
    await message.answer(
        f"✅ Часовой пояс успешно изменен на `{tz_str}`!",
        reply_markup=get_main_menu_kb(),
        parse_mode="Markdown"
    )
