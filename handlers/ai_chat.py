from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from states.survey_states import AIChatStates
from database.session import async_session_factory
from database.crud import get_user_history
from services.ai_service import ai_service
from keyboards.survey_kb import get_main_menu_kb

router = Router()

@router.callback_query(F.data == "start_ai_chat")
async def start_ai_chat_session(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AIChatStates.chatting)
    text = (
        "🤖 **Режим консультации с личным AI-коучем**\n\n"
        "Ты можешь задать любой вопрос о своем самочувствии, привычках, целях или попросить совет по дисциплине.\n"
        "AI помнит твои недавние записи и динамику.\n\n"
        "Напиши свой вопрос или отправь `/cancel` для выхода в главное меню."
    )
    await callback.message.edit_text(text, parse_mode="Markdown")
    await callback.answer()


@router.message(AIChatStates.chatting, F.text)
async def process_ai_chat_question(message: Message, state: FSMContext):
    user_id = message.from_user.id
    user_msg = message.text.strip()

    # Collect last 7 days context
    async with async_session_factory() as session:
        history = await get_user_history(session, user_id, days=7)

    context_lines = []
    for h, d in history:
        date_str = str(h.log_date if h else (d.entry_date if d else ""))
        h_str = (
            f"Курил: {'Да' if h.smoked else 'Нет'}, Мастурбация/порно: {'Срыв' if h.masturbated else 'Чисто'}, "
            f"Сон: {h.sleep_hours}ч, Спорт: {h.sport}, Калории: {h.calories_amount} ккал"
        ) if h else ""
        d_str = (
            f"Запись: {d.day_description} | Победа: {d.victory_of_day} | "
            f"Настроение: {d.mood_score}/10, Энергия: {d.energy_score}/10"
        ) if d else ""
        context_lines.append(f"[{date_str}] Привычки: {h_str} | Дневник: {d_str}")

    context_str = "\n".join(context_lines) if context_lines else "Нет недавних записей"

    wait_msg = await message.answer("🧠 Обдумываю ответ на основе твоих записей...")
    response = await ai_service.chat_consultation(user_msg, context_str)
    await wait_msg.delete()

    await message.answer(
        f"🤖 **Ответ AI-коуча:**\n\n{response}\n\n"
        "💡 *Ты можешь продолжить диалог или отправить `/cancel` для возврата в меню.*",
        parse_mode="Markdown"
    )
