import io
import pandas as pd
from datetime import date
from sqlalchemy.ext.asyncio import AsyncSession
from database.crud import get_user_history
from aiogram.types import BufferedInputFile

class ExportService:
    @staticmethod
    async def generate_excel_export(session: AsyncSession, user_id: int, days: int = 30) -> BufferedInputFile:
        history = await get_user_history(session, user_id, days=days)

        habit_rows = []
        diary_rows = []

        for h, d in history:
            if h:
                habit_rows.append({
                    "Дата": h.log_date,
                    "Курил": "Да" if h.smoked else "Нет",
                    "Мастурбация/Порно": "Да" if h.masturbated else "Нет",
                    "Качество сна": h.sleep_quality,
                    "Часов сна": h.sleep_hours,
                    "Спорт": h.sport,
                    "Английский": "Да" if h.english else "Нет",
                    "Медитация": "Да" if h.meditation else "Нет",
                    "Холодный душ": "Да" if h.cold_shower else "Нет",
                    "Норма калорий": "Да" if h.calories_norm else "Нет",
                    "Калории": h.calories_amount
                })
            if d:
                diary_rows.append({
                    "Дата": d.entry_date,
                    "Описание дня": d.day_description,
                    "Победа дня": d.victory_of_day,
                    "Настроение (1-10)": d.mood_score,
                    "Энергия (1-10)": d.energy_score,
                    "Стресс (1-10)": d.stress_score,
                    "Продуктивность (1-10)": d.productivity_score,
                    "AI Саммари": d.ai_daily_summary or ""
                })

        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            if habit_rows:
                pd.DataFrame(habit_rows).to_excel(writer, sheet_name="Привычки", index=False)
            else:
                pd.DataFrame({"Инфо": ["Нет данных"]}).to_excel(writer, sheet_name="Привычки", index=False)

            if diary_rows:
                pd.DataFrame(diary_rows).to_excel(writer, sheet_name="Дневник", index=False)
            else:
                pd.DataFrame({"Инфо": ["Нет данных"]}).to_excel(writer, sheet_name="Дневник", index=False)

        output.seek(0)
        filename = f"diary_export_{user_id}_{date.today()}.xlsx"
        return BufferedInputFile(output.read(), filename=filename)


    @staticmethod
    async def generate_markdown_report(session: AsyncSession, user_id: int, days: int = 7) -> BufferedInputFile:
        history = await get_user_history(session, user_id, days=days)
        
        md_text = f"# 📖 Отчет личного дневника за последние {days} дней\n\n"
        for h, d in history:
            entry_date = (h.log_date if h else (d.entry_date if d else "Неизвестно"))
            md_text += f"## 📅 Дата: {entry_date}\n\n"
            if h:
                md_text += "### ⚡ Привычки:\n"
                md_text += f"- Курение: {'❌ Было' if h.smoked else '✅ Чисто'}\n"
                md_text += f"- Воздержание: {'❌ Срыв' if h.masturbated else '✅ Чисто'}\n"
                md_text += f"- Сон: {h.sleep_hours} ч. ({h.sleep_quality})\n"
                md_text += f"- Спорт: {h.sport}\n"
                md_text += f"- Английский: {'✅' if h.english else '❌'} | Медитация: {'✅' if h.meditation else '❌'} | Холодный душ: {'✅' if h.cold_shower else '❌'}\n"
                md_text += f"- Калории: {h.calories_amount} ккал ({'В норме' if h.calories_norm else 'Вне нормы'})\n\n"

            if d:
                md_text += "### 📝 Дневник:\n"
                md_text += f"**Запись дня:** {d.day_description}\n\n"
                md_text += f"**🏆 Победа дня:** {d.victory_of_day}\n\n"
                md_text += f"**Метрики:** Настроение: {d.mood_score}/10 | Энергия: {d.energy_score}/10 | Стресс: {d.stress_score}/10 | Продуктивность: {d.productivity_score}/10\n\n"
                if d.ai_daily_summary:
                    md_text += f"### 🤖 AI Саммари:\n{d.ai_daily_summary}\n\n"
            md_text += "---\n\n"

        filename = f"diary_report_{user_id}_{date.today()}.md"
        return BufferedInputFile(md_text.encode('utf-8'), filename=filename)

export_service = ExportService()
