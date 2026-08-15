from aiogram.fsm.state import State, StatesGroup

class SurveyStates(StatesGroup):
    # Habits
    smoking = State()
    masturbation = State()
    sleep_quality = State()
    sleep_hours = State()
    sport = State()
    english = State()
    meditation = State()
    cold_shower = State()
    calories_norm = State()
    calories_amount = State()

    # Diary reflection
    day_description = State()
    victory_of_day = State()
    
    # 1-10 Scores
    mood_score = State()
    energy_score = State()
    stress_score = State()
    productivity_score = State()

    # Photo (optional)
    photo = State()

    # Relapse reflection (if bad habit triggered)
    relapse_trigger = State()
    relapse_feelings = State()
    relapse_plan = State()

    # AI Clarifying Q&A
    clarifying_qa = State()

class SettingsStates(StatesGroup):
    setting_time = State()
    setting_timezone = State()

class AIChatStates(StatesGroup):
    chatting = State()
