import logging
from datetime import date
from config import settings
from database.models import HabitLog, DiaryEntry, RelapseLog

logger = logging.getLogger(__name__)

class GoogleSheetsService:
    def __init__(self):
        self.enabled = settings.ENABLE_GOOGLE_SHEETS
        self.client = None
        self.spreadsheet = None

        if self.enabled and settings.GOOGLE_SPREADSHEET_ID:
            try:
                import gspread
                from google.oauth2.service_account import Credentials

                scopes = [
                    "https://www.googleapis.com/auth/spreadsheets",
                    "https://www.googleapis.com/auth/drive"
                ]
                creds = Credentials.from_service_account_file(
                    settings.GOOGLE_SHEETS_CREDENTIALS_FILE,
                    scopes=scopes
                )
                self.client = gspread.authorize(creds)
                self.spreadsheet = self.client.open_by_key(settings.GOOGLE_SPREADSHEET_ID)
                self._ensure_sheets_exist()
            except Exception as e:
                logger.error(f"Google Sheets init failed: {e}")
                self.enabled = False

    def _ensure_sheets_exist(self):
        if not self.spreadsheet:
            return
        required_sheets = {
            "Привычки": [
                "Дата", "User ID", "Курил", "Дрочил", "Качество сна", "Часы сна", 
                "Спорт", "Английский", "Медитация", "Холодный душ", "Норма ккал", "Ккал"
            ],
            "Дневник": [
                "Дата", "User ID", "Описание дня", "Победа дня", "Настроение (1-10)", 
                "Энергия (1-10)", "Стресс (1-10)", "Продуктивность (1-10)", "AI Саммари"
            ],
            "Срывы": [
                "Дата", "User ID", "Привычка", "Триггер", "Состояние до", "План на будущее"
            ]
        }
        existing = [ws.title for ws in self.spreadsheet.worksheets()]
        for title, headers in required_sheets.items():
            if title not in existing:
                ws = self.spreadsheet.add_worksheet(title=title, rows=100, cols=len(headers))
                ws.append_row(headers)

    async def sync_habit_log(self, habit: HabitLog):
        if not self.enabled or not self.spreadsheet:
            return
        try:
            ws = self.spreadsheet.worksheet("Привычки")
            row = [
                str(habit.log_date),
                habit.user_id,
                "Да" if habit.smoked else "Нет",
                "Да" if habit.masturbated else "Нет",
                habit.sleep_quality,
                habit.sleep_hours,
                habit.sport,
                "Да" if habit.english else "Нет",
                "Да" if habit.meditation else "Нет",
                "Да" if habit.cold_shower else "Нет",
                "Да" if habit.calories_norm else "Нет",
                habit.calories_amount
            ]
            ws.append_row(row)
        except Exception as e:
            logger.error(f"Failed to sync habit to Google Sheets: {e}")

    async def sync_diary_entry(self, entry: DiaryEntry):
        if not self.enabled or not self.spreadsheet:
            return
        try:
            ws = self.spreadsheet.worksheet("Дневник")
            row = [
                str(entry.entry_date),
                entry.user_id,
                entry.day_description,
                entry.victory_of_day,
                entry.mood_score,
                entry.energy_score,
                entry.stress_score,
                entry.productivity_score,
                entry.ai_daily_summary or ""
            ]
            ws.append_row(row)
        except Exception as e:
            logger.error(f"Failed to sync diary to Google Sheets: {e}")

    async def sync_relapse_log(self, relapse: RelapseLog):
        if not self.enabled or not self.spreadsheet:
            return
        try:
            ws = self.spreadsheet.worksheet("Срывы")
            row = [
                str(relapse.entry_date),
                relapse.user_id,
                relapse.habit_type,
                relapse.trigger_description,
                relapse.feelings_before,
                relapse.takeaway_plan
            ]
            ws.append_row(row)
        except Exception as e:
            logger.error(f"Failed to sync relapse to Google Sheets: {e}")

sheets_service = GoogleSheetsService()
