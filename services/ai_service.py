import json
import logging
import aiohttp
from config import settings

logger = logging.getLogger(__name__)

# System Prompts
COACH_SYSTEM_PROMPT = """
Ты — мудрый, эмпатичный и поддерживающий личный коуч, психолог, аналитик и советник.
Твоя цель — помогать человеку расти, сохранять дисциплину, понимать свои эмоции, рефлексировать день и преодолевать слабости без самобичевания и стыда.

Твой стиль общения:
- Уважительный, глубокий, дружелюбный и структурированный.
- Без шаблонной токсичной позитивности — цени честность и реализм.
- Используй понятное форматирование с эмодзи и абзацами.
- Отвечай строго на русском языке.
"""

CLARIFYING_QUESTIONS_PROMPT = """
Пользователь записал свой день в дневник.
Твоя задача — задать от 1 до 3 глубоких, точных и уточняющих вопросов, чтобы помочь ему лучше понять свои эмоции, состояние, причины событий или то, что осталось недосказанным.
Вопросы должны быть краткими, побуждающими к мягкой рефлексии.

Данные дня:
- Описание дня: {day_description}
- Главная победа дня: {victory_of_day}
- Оценки (по 10-бальной шкале): Настроение {mood_score}/10, Энергия {energy_score}/10, Стресс {stress_score}/10, Продуктивность {productivity_score}/10.

Верни ответ в виде нумерованного списка из 1-3 вопросов.
"""

DAILY_SUMMARY_PROMPT = """
Проанализируй сегодняшний день пользователя на основе всех данных:
- Описание дня: {day_description}
- Главная победа: {victory_of_day}
- Метрики дня: Настроение {mood_score}/10, Энергия {energy_score}/10, Стресс {stress_score}/10, Продуктивность {productivity_score}/10.
- Привычки за день: {habits_summary}
- Ответы на уточняющие вопросы: {clarifying_qa}

Составь итоговое самари дня в роли личного ментора и психолога по следующей структуре:
1. 💡 **Главный инсайт дня** (суть того, что происходило, паттерны поведения или эмоций)
2. 🏆 **Разбор победы и успехов** (подкрепи положительное подкрепление)
3. ⚖️ **Баланс ресурсов и привычек** (как сон, спорт, калории и привычки повлияли на энергию и настроение)
4. 🧭 **Совет и фокус на завтра** (одно четкое, вдохновляющее действие)
"""

RELAPSE_REFLECTION_PROMPT = """
Пользователь зафиксировал срыв по вредной привычке: {habit_name}.
Он описал:
- Что произошло и триггер: {trigger_description}
- Чувства и состояние до срыва: {feelings_before}
- Свой вывод / план: {takeaway_plan}

Проведи краткую, бережную и конструктивную когнитивно-поведенческую рефлексию (CBT):
1. Сними чувство вины и стыда: срыв — это не поражение, а сигнал о неудовлетворенной потребности или усталости.
2. Проанализируй триггерную цепочку (Триггер -> Мысль -> Действие).
3. Дай 1-2 конкретные техники (правило 10 минут, замена стимула, работа со стрессом), чтобы защитить себя в будущем.
"""


class AIService:
    def __init__(self):
        self.groq_client = None
        self.openai_client = None

        # 1. Initialize Groq client
        if settings.GROQ_API_KEY:
            try:
                from openai import AsyncOpenAI
                self.groq_client = AsyncOpenAI(
                    api_key=settings.GROQ_API_KEY.strip(),
                    base_url="https://api.groq.com/openai/v1"
                )
                logger.info(f"Groq client initialized with model {settings.GROQ_MODEL}.")
            except Exception as e:
                logger.error(f"Failed to initialize Groq client: {e}")

        # 2. Initialize OpenAI client
        if settings.OPENAI_API_KEY:
            try:
                from openai import AsyncOpenAI
                kwargs = {"api_key": settings.OPENAI_API_KEY.strip()}
                if settings.OPENAI_BASE_URL:
                    kwargs["base_url"] = settings.OPENAI_BASE_URL.strip()
                self.openai_client = AsyncOpenAI(**kwargs)
                logger.info("OpenAI client initialized.")
            except Exception as e:
                logger.error(f"Failed to initialize OpenAI client: {e}")

    async def _generate_text(self, prompt: str, system_prompt: str = COACH_SYSTEM_PROMPT) -> str:
        # 1. Try Groq (Default / Fastest)
        if self.groq_client and (settings.AI_PROVIDER.lower() == "groq" or not self.openai_client):
            try:
                models_to_try = [
                    settings.GROQ_MODEL,
                    "llama-3.3-70b-versatile",
                    "llama-3.1-8b-instant",
                    "mixtral-8x7b-32768"
                ]
                for model in models_to_try:
                    try:
                        response = await self.groq_client.chat.completions.create(
                            model=model,
                            messages=[
                                {"role": "system", "content": system_prompt},
                                {"role": "user", "content": prompt}
                            ],
                            temperature=0.7,
                            max_tokens=1500
                        )
                        return response.choices[0].message.content or ""
                    except Exception as me:
                        logger.warning(f"Groq model {model} failed: {me}")
                        continue
            except Exception as e:
                logger.error(f"Groq generation error: {e}", exc_info=True)
                return f"⚠️ Ошибка вызова Groq API: {e}"

        # 2. Try OpenAI
        if self.openai_client:
            try:
                response = await self.openai_client.chat.completions.create(
                    model=settings.OPENAI_MODEL,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.7,
                )
                return response.choices[0].message.content or ""
            except Exception as e:
                logger.error(f"OpenAI error: {e}", exc_info=True)
                return f"⚠️ Ошибка OpenAI: {e}"

        return (
            "🤖 [AI-Ассистент]: Отличная запись! Продолжай держать фокус. "
            "(Для подключения AI укажите GROQ_API_KEY в файле .env)"
        )

    async def generate_clarifying_questions(
        self,
        day_description: str,
        victory_of_day: str,
        mood_score: int,
        energy_score: int,
        stress_score: int,
        productivity_score: int
    ) -> str:
        prompt = CLARIFYING_QUESTIONS_PROMPT.format(
            day_description=day_description,
            victory_of_day=victory_of_day,
            mood_score=mood_score,
            energy_score=energy_score,
            stress_score=stress_score,
            productivity_score=productivity_score
        )
        return await self._generate_text(prompt)

    async def generate_daily_summary(
        self,
        day_description: str,
        victory_of_day: str,
        mood_score: int,
        energy_score: int,
        stress_score: int,
        productivity_score: int,
        habits_summary: str,
        clarifying_qa: str
    ) -> str:
        prompt = DAILY_SUMMARY_PROMPT.format(
            day_description=day_description,
            victory_of_day=victory_of_day,
            mood_score=mood_score,
            energy_score=energy_score,
            stress_score=stress_score,
            productivity_score=productivity_score,
            habits_summary=habits_summary,
            clarifying_qa=clarifying_qa
        )
        return await self._generate_text(prompt)

    async def reflect_relapse(
        self,
        habit_name: str,
        trigger_description: str,
        feelings_before: str,
        takeaway_plan: str
    ) -> str:
        prompt = RELAPSE_REFLECTION_PROMPT.format(
            habit_name=habit_name,
            trigger_description=trigger_description,
            feelings_before=feelings_before,
            takeaway_plan=takeaway_plan
        )
        return await self._generate_text(prompt)

    async def chat_consultation(self, user_question: str, history_context: str) -> str:
        prompt = f"""
Контекст недавних записей и привычек пользователя:
{history_context}

Вопрос или размышление пользователя:
"{user_question}"

Ответь в роли личного коуча, опираясь на контекст, если он применим, давая практичные и заботливые рекомендации.
"""
        return await self._generate_text(prompt)

    async def transcribe_voice(self, audio_bytes: bytes, filename: str = "voice.ogg") -> str:
        client_to_use = self.groq_client or self.openai_client
        if not client_to_use:
            return "[Транскрибация аудио доступна при настроенном GROQ_API_KEY]"
        try:
            import io
            audio_file = io.BytesIO(audio_bytes)
            audio_file.name = filename
            
            # Groq uses whisper-large-v3 for ultra-fast free transcription
            model_name = "whisper-large-v3" if self.groq_client else "whisper-1"
            transcript = await client_to_use.audio.transcriptions.create(
                model=model_name,
                file=audio_file,
                language="ru"
            )
            return transcript.text
        except Exception as e:
            logger.error(f"Voice transcription error: {e}")
            return f"⚠️ Ошибка расшифровки аудио: {e}"


ai_service = AIService()
