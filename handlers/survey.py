import io
from datetime import date
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, ContentType
from aiogram.fsm.context import FSMContext
from states.survey_states import SurveyStates
from keyboards.survey_kb import (
    get_yes_no_kb, get_scale_10_kb, get_skip_kb, get_main_menu_kb
)
from database.session import async_session_factory
from database.crud import (
    calculate_clean_streak, calculate_diary_streak, 
    save_or_update_habit_log, save_or_update_diary_entry, 
    save_relapse_log
)
from services.ai_service import ai_service
from services.sheets_service import sheets_service

router = Router()

# ----------------- HABIT TRACKER FLOW -----------------

@router.callback_query(F.data == "start_survey")
async def start_survey_flow(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    async with async_session_factory() as session:
        smoke_clean = await calculate_clean_streak(session, callback.from_user.id, "smoked")
        diary_streak = await calculate_diary_streak(session, callback.from_user.id)

    await state.update_data(
        user_id=callback.from_user.id,
        survey_date=date.today().isoformat(),
        smoke_clean=smoke_clean,
        diary_streak=diary_streak
    )

    text = (
        f"🔥 **Ударный режим дневника:** `{diary_streak}` дн.\n\n"
        f"1️⃣ **Курил ли сегодня?**\n"
        f"🛡 Чистых дней без курения: `{smoke_clean}`"
    )
    await state.set_state(SurveyStates.smoking)
    await callback.message.edit_text(text, reply_markup=get_yes_no_kb("smoke"), parse_mode="Markdown")
    await callback.answer()


@router.callback_query(SurveyStates.smoking, F.data.startswith("smoke_"))
async def process_smoking(callback: CallbackQuery, state: FSMContext):
    smoked = callback.data == "smoke_yes"
    await state.update_data(smoked=smoked)

    async with async_session_factory() as session:
        clean_streak = await calculate_clean_streak(session, callback.from_user.id, "masturbated")
    await state.update_data(clean_streak_masturbation=clean_streak)

    text = (
        f"2️⃣ **Было ли самоудовлетворение / порно сегодня?**\n"
        f"🛡 Дней воздержания: `{clean_streak}`"
    )
    await state.set_state(SurveyStates.masturbation)
    await callback.message.edit_text(text, reply_markup=get_yes_no_kb("fap", back_step="smoking"), parse_mode="Markdown")
    await callback.answer()


@router.callback_query(SurveyStates.masturbation, F.data.startswith("fap_"))
async def process_masturbation(callback: CallbackQuery, state: FSMContext):
    masturbated = callback.data == "fap_yes"
    await state.update_data(masturbated=masturbated)

    text = "3️⃣ **Выспался ли сегодня?**"
    await state.set_state(SurveyStates.sleep_quality)
    await callback.message.edit_text(
        text, 
        reply_markup=get_yes_no_kb("sleep", allow_partial=True, back_step="masturbation"), 
        parse_mode="Markdown"
    )
    await callback.answer()


@router.callback_query(SurveyStates.sleep_quality, F.data.startswith("sleep_"))
async def process_sleep_quality(callback: CallbackQuery, state: FSMContext):
    val_map = {"sleep_yes": "Да", "sleep_no": "Нет", "sleep_partial": "Частично"}
    sleep_quality = val_map.get(callback.data, "Да")
    await state.update_data(sleep_quality=sleep_quality)

    text = "😴 **Сколько часов ты спал?** (Отправь число, например `7.5` или `8`):"
    await state.set_state(SurveyStates.sleep_hours)
    await callback.message.edit_text(text, parse_mode="Markdown")
    await callback.answer()


@router.message(SurveyStates.sleep_hours)
async def process_sleep_hours(message: Message, state: FSMContext):
    try:
        hours = float(message.text.replace(",", "."))
    except (ValueError, AttributeError):
        await message.answer("⚠️ Пожалуйста, введи корректное число (например: 7.5 или 8):")
        return

    await state.update_data(sleep_hours=hours)

    text = "4️⃣ **Занимался ли сегодня спортом / тренировкой?**"
    await state.set_state(SurveyStates.sport)
    await message.answer(
        text, 
        reply_markup=get_yes_no_kb("sport", allow_partial=True, back_step="sleep_quality"), 
        parse_mode="Markdown"
    )


@router.callback_query(SurveyStates.sport, F.data.startswith("sport_"))
async def process_sport(callback: CallbackQuery, state: FSMContext):
    val_map = {"sport_yes": "Да", "sport_no": "Нет", "sport_partial": "Частично"}
    await state.update_data(sport=val_map.get(callback.data, "Нет"))

    text = "5️⃣ **Учил ли сегодня английский язык?**"
    await state.set_state(SurveyStates.english)
    await callback.message.edit_text(text, reply_markup=get_yes_no_kb("eng", back_step="sport"), parse_mode="Markdown")
    await callback.answer()


@router.callback_query(SurveyStates.english, F.data.startswith("eng_"))
async def process_english(callback: CallbackQuery, state: FSMContext):
    await state.update_data(english=(callback.data == "eng_yes"))

    text = "6️⃣ **Медитировал ли сегодня?**"
    await state.set_state(SurveyStates.meditation)
    await callback.message.edit_text(text, reply_markup=get_yes_no_kb("medit", back_step="english"), parse_mode="Markdown")
    await callback.answer()


@router.callback_query(SurveyStates.meditation, F.data.startswith("medit_"))
async def process_meditation(callback: CallbackQuery, state: FSMContext):
    await state.update_data(meditation=(callback.data == "medit_yes"))

    text = "7️⃣ **Принимал ли холодный душ / закаливание?**"
    await state.set_state(SurveyStates.cold_shower)
    await callback.message.edit_text(text, reply_markup=get_yes_no_kb("shower", back_step="meditation"), parse_mode="Markdown")
    await callback.answer()


@router.callback_query(SurveyStates.cold_shower, F.data.startswith("shower_"))
async def process_cold_shower(callback: CallbackQuery, state: FSMContext):
    await state.update_data(cold_shower=(callback.data == "shower_yes"))

    text = "8️⃣ **Соблюдена ли норма калорий за день?**"
    await state.set_state(SurveyStates.calories_norm)
    await callback.message.edit_text(text, reply_markup=get_yes_no_kb("calnorm", back_step="cold_shower"), parse_mode="Markdown")
    await callback.answer()


@router.callback_query(SurveyStates.calories_norm, F.data.startswith("calnorm_"))
async def process_calories_norm(callback: CallbackQuery, state: FSMContext):
    calories_norm = callback.data == "calnorm_yes"
    await state.update_data(calories_norm=calories_norm)

    text = "🥗 **Сколько всего калорий (ккал) потреблено за день?** (Отправь число, например `2200` или `0` если не считал):"
    await state.set_state(SurveyStates.calories_amount)
    await callback.message.edit_text(text, parse_mode="Markdown")
    await callback.answer()


@router.message(SurveyStates.calories_amount)
async def process_calories_amount(message: Message, state: FSMContext):
    try:
        cals = int(message.text.strip())
    except (ValueError, AttributeError):
        cals = 0

    await state.update_data(calories_amount=cals)

    # Move to Diary Section
    text = (
        "📝 **Ведение личного дневника**\n\n"
        "Опиши, как прошел твой сегодняшний день? Что важного произошло, какие мысли и чувства тебя сопровождали?\n\n"
        "💡 *Ты можешь отправить обычный текст или надиктовать голосовое сообщение!*"
    )
    await state.set_state(SurveyStates.day_description)
    await message.answer(text, parse_mode="Markdown")


# ----------------- DIARY FLOW & VOICE SUPPORT -----------------

@router.message(SurveyStates.day_description, F.voice)
async def process_day_voice(message: Message, state: FSMContext, bot: Bot):
    wait_msg = await message.answer("🎙 Расшифровываю твое голосовое сообщение...")
    try:
        file = await bot.get_file(message.voice.file_id)
        file_bytes = io.BytesIO()
        await bot.download_file(file.file_path, destination=file_bytes)
        transcript = await ai_service.transcribe_voice(file_bytes.getvalue(), filename="voice.ogg")
    except Exception as e:
        transcript = f"[Ошибка загрузки голосового]: {e}"

    await wait_msg.delete()
    await state.update_data(day_description=transcript)
    await message.answer(f"🗣 **Распознанный текст:**\n_{transcript}_\n\n🏆 **Теперь напиши главную ПОБЕДУ сегодняшнего дня:** (Обязательно)", parse_mode="Markdown")
    await state.set_state(SurveyStates.victory_of_day)


@router.message(SurveyStates.day_description, F.text)
async def process_day_text(message: Message, state: FSMContext):
    await state.update_data(day_description=message.text.strip())
    text = "🏆 **Главная победа дня!** (Обязательно)\nЧто сегодня получилось лучше всего или за что ты горд собой?"
    await state.set_state(SurveyStates.victory_of_day)
    await message.answer(text, parse_mode="Markdown")


@router.message(SurveyStates.victory_of_day, F.text)
async def process_victory(message: Message, state: FSMContext):
    await state.update_data(victory_of_day=message.text.strip())

    text = "🌟 **Оцени свое НАСТРОЕНИЕ за сегодня (от 1 до 10):**"
    await state.set_state(SurveyStates.mood_score)
    await message.answer(text, reply_markup=get_scale_10_kb("mood"), parse_mode="Markdown")


# ----------------- 1-10 SCALES -----------------

@router.callback_query(SurveyStates.mood_score, F.data.startswith("mood_"))
async def process_mood(callback: CallbackQuery, state: FSMContext):
    score = int(callback.data.replace("mood_", ""))
    await state.update_data(mood_score=score)

    text = "⚡ **Оцени свой УРОВЕНЬ ЭНЕРГИИ (от 1 до 10):**"
    await state.set_state(SurveyStates.energy_score)
    await callback.message.edit_text(text, reply_markup=get_scale_10_kb("energy"), parse_mode="Markdown")
    await callback.answer()


@router.callback_query(SurveyStates.energy_score, F.data.startswith("energy_"))
async def process_energy(callback: CallbackQuery, state: FSMContext):
    score = int(callback.data.replace("energy_", ""))
    await state.update_data(energy_score=score)

    text = "🧘 **Оцени уровень СТРЕССА / ТРЕВОГИ (от 1 до 10):**"
    await state.set_state(SurveyStates.stress_score)
    await callback.message.edit_text(text, reply_markup=get_scale_10_kb("stress"), parse_mode="Markdown")
    await callback.answer()


@router.callback_query(SurveyStates.stress_score, F.data.startswith("stress_"))
async def process_stress(callback: CallbackQuery, state: FSMContext):
    score = int(callback.data.replace("stress_", ""))
    await state.update_data(stress_score=score)

    text = "🎯 **Оцени свою ПРОДУКТИВНОСТЬ (от 1 до 10):**"
    await state.set_state(SurveyStates.productivity_score)
    await callback.message.edit_text(text, reply_markup=get_scale_10_kb("prod"), parse_mode="Markdown")
    await callback.answer()


@router.callback_query(SurveyStates.productivity_score, F.data.startswith("prod_"))
async def process_productivity(callback: CallbackQuery, state: FSMContext):
    score = int(callback.data.replace("prod_", ""))
    await state.update_data(productivity_score=score)

    text = "📸 **Фото дня (необязательно):**\nПрикрепи фото к записи или нажми «Пропустить»."
    await state.set_state(SurveyStates.photo)
    await callback.message.edit_text(text, reply_markup=get_skip_kb("skip_photo"), parse_mode="Markdown")
    await callback.answer()


# ----------------- PHOTO & RELAPSE REFLECTION -----------------

@router.message(SurveyStates.photo, F.photo)
async def process_photo_msg(message: Message, state: FSMContext):
    photo_id = message.photo[-1].file_id
    await state.update_data(photo_file_id=photo_id)
    await continue_after_photo(message, state)


@router.callback_query(SurveyStates.photo, F.data == "skip_photo")
async def skip_photo_cb(callback: CallbackQuery, state: FSMContext):
    await state.update_data(photo_file_id=None)
    await continue_after_photo(callback.message, state)
    await callback.answer()


async def continue_after_photo(event: Message, state: FSMContext):
    data = await state.get_data()
    smoked = data.get("smoked", False)
    masturbated = data.get("masturbated", False)

    # If user had a relapse in smoking or masturbation, trigger CBT reflection
    if smoked or masturbated:
        habit_type = "курению" if smoked else "воздержанию"
        if smoked and masturbated:
            habit_type = "курению и воздержанию"
        await state.update_data(relapse_habit_type=habit_type)

        text = (
            f"🛡 **Рефлексия срыва по {habit_type}**\n\n"
            "Срывы — естественная часть процесса изменений. Давай честно и бережно разберем это:\n\n"
            "1. **Что послужило главным триггером?** (Стресс, усталость, скука, окружение?)"
        )
        await state.set_state(SurveyStates.relapse_trigger)
        await event.answer(text, parse_mode="Markdown")
    else:
        await generate_ai_clarifying_step(event, state)


@router.message(SurveyStates.relapse_trigger)
async def process_relapse_trigger(message: Message, state: FSMContext):
    await state.update_data(relapse_trigger=message.text.strip())
    text = "2. **Какие эмоции и мысли были за 10–15 минут ДО срыва?**"
    await state.set_state(SurveyStates.relapse_feelings)
    await message.answer(text, parse_mode="Markdown")


@router.message(SurveyStates.relapse_feelings)
async def process_relapse_feelings(message: Message, state: FSMContext):
    await state.update_data(relapse_feelings=message.text.strip())
    text = "3. **Как можно обезопасить себя и отреагировать иначе в следующий раз?** (Твой вывод / план)"
    await state.set_state(SurveyStates.relapse_plan)
    await message.answer(text, parse_mode="Markdown")


@router.message(SurveyStates.relapse_plan)
async def process_relapse_plan(message: Message, state: FSMContext):
    await state.update_data(relapse_plan=message.text.strip())
    data = await state.get_data()

    # Save relapse to DB
    async with async_session_factory() as session:
        relapse = await save_relapse_log(
            session,
            user_id=message.from_user.id,
            entry_date=date.today(),
            habit_type=data.get("relapse_habit_type", "привычке"),
            trigger_description=data.get("relapse_trigger", ""),
            feelings_before=data.get("relapse_feelings", ""),
            takeaway_plan=data.get("relapse_plan", "")
        )
        await sheets_service.sync_relapse_log(relapse)

    wait_msg = await message.answer("🤖 AI анализирует ситуацию для поддержки...")
    cbt_reflection = await ai_service.reflect_relapse(
        habit_name=data.get("relapse_habit_type", "привычке"),
        trigger_description=data.get("relapse_trigger", ""),
        feelings_before=data.get("relapse_feelings", ""),
        takeaway_plan=data.get("relapse_plan", "")
    )
    await wait_msg.delete()
    await message.answer(f"🌱 **AI КПТ-Поддержка:**\n\n{cbt_reflection}", parse_mode="Markdown")

    await generate_ai_clarifying_step(message, state)


# ----------------- AI CLARIFYING QUESTIONS & FINAL SUMMARY -----------------

async def generate_ai_clarifying_step(event: Message, state: FSMContext):
    data = await state.get_data()
    wait_msg = await event.answer("🤖 Читаю твою запись и формулирую вопросы...")

    questions = await ai_service.generate_clarifying_questions(
        day_description=data.get("day_description", ""),
        victory_of_day=data.get("victory_of_day", ""),
        mood_score=data.get("mood_score", 7),
        energy_score=data.get("energy_score", 7),
        stress_score=data.get("stress_score", 3),
        productivity_score=data.get("productivity_score", 7)
    )
    await wait_msg.delete()
    await state.update_data(ai_questions=questions)

    text = (
        f"🤔 **Уточняющие вопросы от твоего AI-ментора:**\n\n"
        f"{questions}\n\n"
        "Ответь на них одним сообщением или нажми «Пропустить» для перехода к итогам."
    )
    await state.set_state(SurveyStates.clarifying_qa)
    await event.answer(text, reply_markup=get_skip_kb("skip_clarifying"), parse_mode="Markdown")


@router.message(SurveyStates.clarifying_qa, F.text)
async def process_clarifying_answers(message: Message, state: FSMContext):
    await state.update_data(clarifying_answers=message.text.strip())
    await finish_diary_and_generate_summary(message, state)


@router.callback_query(SurveyStates.clarifying_qa, F.data == "skip_clarifying")
async def skip_clarifying_cb(callback: CallbackQuery, state: FSMContext):
    await state.update_data(clarifying_answers="Пропущено")
    await finish_diary_and_generate_summary(callback.message, state)
    await callback.answer()


async def finish_diary_and_generate_summary(event: Message, state: FSMContext):
    data = await state.get_data()
    user_id = data.get("user_id", event.chat.id)
    today = date.today()

    wait_msg = await event.answer("✨ Формирую финальное коучинг-саммари дня...")

    habits_summary_text = (
        f"Курение: {'Да' if data.get('smoked') else 'Нет'}, "
        f"Воздержание: {'Срыв' if data.get('masturbated') else 'Чисто'}, "
        f"Сон: {data.get('sleep_hours', 8)}ч ({data.get('sleep_quality', 'Да')}), "
        f"Спорт: {data.get('sport', 'Нет')}, Английский: {'Да' if data.get('english') else 'Нет'}, "
        f"Медитация: {'Да' if data.get('meditation') else 'Нет'}, Душ: {'Да' if data.get('cold_shower') else 'Нет'}, "
        f"Калории: {data.get('calories_amount', 0)} ккал ({'Норма' if data.get('calories_norm') else 'Вне нормы'})"
    )

    clarifying_qa_text = f"Вопросы:\n{data.get('ai_questions', '')}\nОтветы:\n{data.get('clarifying_answers', '')}"

    summary = await ai_service.generate_daily_summary(
        day_description=data.get("day_description", ""),
        victory_of_day=data.get("victory_of_day", ""),
        mood_score=data.get("mood_score", 7),
        energy_score=data.get("energy_score", 7),
        stress_score=data.get("stress_score", 3),
        productivity_score=data.get("productivity_score", 7),
        habits_summary=habits_summary_text,
        clarifying_qa=clarifying_qa_text
    )

    # Save to SQLite
    async with async_session_factory() as session:
        habit_obj = await save_or_update_habit_log(
            session,
            user_id=user_id,
            log_date=today,
            data={
                "smoked": data.get("smoked", False),
                "masturbated": data.get("masturbated", False),
                "sleep_quality": data.get("sleep_quality", "Да"),
                "sleep_hours": data.get("sleep_hours", 8.0),
                "sport": data.get("sport", "Нет"),
                "english": data.get("english", False),
                "meditation": data.get("meditation", False),
                "cold_shower": data.get("cold_shower", False),
                "calories_norm": data.get("calories_norm", False),
                "calories_amount": data.get("calories_amount", 0)
            }
        )

        diary_obj = await save_or_update_diary_entry(
            session,
            user_id=user_id,
            entry_date=today,
            data={
                "day_description": data.get("day_description", ""),
                "victory_of_day": data.get("victory_of_day", ""),
                "mood_score": data.get("mood_score", 7),
                "energy_score": data.get("energy_score", 7),
                "stress_score": data.get("stress_score", 3),
                "productivity_score": data.get("productivity_score", 7),
                "photo_file_id": data.get("photo_file_id"),
                "ai_clarifying_questions": data.get("ai_questions"),
                "user_clarifying_answers": data.get("clarifying_answers"),
                "ai_daily_summary": summary
            }
        )

        # Sync to Google Sheets
        await sheets_service.sync_habit_log(habit_obj)
        await sheets_service.sync_diary_entry(diary_obj)

        current_streak = await calculate_diary_streak(session, user_id, today)

    await wait_msg.delete()
    
    final_text = (
        f"🎉 **Дневник за {today.strftime('%d.%m.%Y')} успешно сохранен!**\n\n"
        f"🔥 **Ударный режим:** `{current_streak}` дн. подряд\n\n"
        f"📋 **Твое AI-Саммари:**\n\n"
        f"{summary}\n\n"
        "Спокойной ночи и продуктивного завтрашнего дня!"
    )
    await event.answer(final_text, reply_markup=get_main_menu_kb(), parse_mode="Markdown")
    await state.clear()


# ----------------- BACK NAVIGATION (EDIT PREVIOUS STEP) -----------------

@router.callback_query(F.data.startswith("back_"))
async def handle_back_navigation(callback: CallbackQuery, state: FSMContext):
    target = callback.data.replace("back_", "")
    data = await state.get_data()

    if target == "smoking":
        await state.set_state(SurveyStates.smoking)
        text = f"1️⃣ **Курил ли сегодня?**\n🛡 Чистых дней: `{data.get('smoke_clean', 0)}`"
        await callback.message.edit_text(text, reply_markup=get_yes_no_kb("smoke"), parse_mode="Markdown")
    elif target == "masturbation":
        await state.set_state(SurveyStates.masturbation)
        text = f"2️⃣ **Было ли самоудовлетворение / порно сегодня?**\n🛡 Дней воздержания: `{data.get('clean_streak_masturbation', 0)}`"
        await callback.message.edit_text(text, reply_markup=get_yes_no_kb("fap", back_step="smoking"), parse_mode="Markdown")
    elif target == "sleep_quality":
        await state.set_state(SurveyStates.sleep_quality)
        text = "3️⃣ **Выспался ли сегодня?**"
        await callback.message.edit_text(text, reply_markup=get_yes_no_kb("sleep", allow_partial=True, back_step="masturbation"), parse_mode="Markdown")
    elif target == "sport":
        await state.set_state(SurveyStates.sport)
        text = "4️⃣ **Занимался ли сегодня спортом / тренировкой?**"
        await callback.message.edit_text(text, reply_markup=get_yes_no_kb("sport", allow_partial=True, back_step="sleep_quality"), parse_mode="Markdown")
    elif target == "english":
        await state.set_state(SurveyStates.english)
        text = "5️⃣ **Учил ли сегодня английский язык?**"
        await callback.message.edit_text(text, reply_markup=get_yes_no_kb("eng", back_step="sport"), parse_mode="Markdown")
    elif target == "meditation":
        await state.set_state(SurveyStates.meditation)
        text = "6️⃣ **Медитировал ли сегодня?**"
        await callback.message.edit_text(text, reply_markup=get_yes_no_kb("medit", back_step="english"), parse_mode="Markdown")
    elif target == "cold_shower":
        await state.set_state(SurveyStates.cold_shower)
        text = "7️⃣ **Принимал ли холодный душ / закаливание?**"
        await callback.message.edit_text(text, reply_markup=get_yes_no_kb("shower", back_step="meditation"), parse_mode="Markdown")
    
    await callback.answer()
