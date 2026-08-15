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
        self.openai_client = None

        if settings.OPENAI_API_KEY:
            try:
                from openai import AsyncOpenAI
                kwargs = {"api_key": settings.OPENAI_API_KEY}
                if settings.OPENAI_BASE_URL:
                    kwargs["base_url"] = settings.OPENAI_BASE_URL.strip()
                self.openai_client = AsyncOpenAI(**kwargs)
                logger.info(f"OpenAI-compatible client initialized (base_url: {settings.OPENAI_BASE_URL or 'default'}).")
            except Exception as e:
                logger.error(f"Failed to initialize OpenAI client: {e}")

    async def _call_gemini_rest(self, prompt: str, system_prompt: str) -> str:
        api_key = settings.GEMINI_API_KEY.strip()
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={api_key}"
        payload = {
            "contents": [{"parts": [{"text": f"{system_prompt}\n\n{prompt}"}]}],
            "generationConfig": {"temperature": 0.7}
        }
        async with aiohttp.ClientSession() as session:
            try:
                async with session.post(url, json=payload, timeout=aiohttp.ClientTimeout(total=30)) as resp:
                    res_json = await resp.json()
                    if resp.status == 200:
                        candidates = res_json.get("candidates", [])
                        if candidates:
                            parts = candidates[0].get("content", {}).get("parts", [])
                            if parts:
                                return parts[0].get("text", "").strip()
                    err_msg = res_json.get("error", {}).get("message", str(res_json))
                    return f"⚠️ Ошибка Gemini (HTTP {resp.status}): {err_msg}"
            except Exception as e:
                return f"⚠️ Ошибка подключения к Gemini: {e}"

    async def _generate_text(self, prompt: str, system_prompt: str = COACH_SYSTEM_PROMPT) -> str:
        # 1. Try OpenAI or OpenAI-compatible proxy (OpenRouter / ProxyAPI / etc.)
        if self.openai_client and (settings.AI_PROVIDER.lower() == "openai" or not settings.GEMINI_API_KEY):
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
                logger.error(f"OpenAI/Proxy Generation error: {e}", exc_info=True)
                return f"⚠️ Ошибка генерации: {e}"

        # 2. Try Gemini
        if settings.GEMINI_API_KEY:
            return await self._call_gemini_rest(prompt, system_prompt)

        return (
            "🤖 [AI-Ассистент]: Отличная запись! Продолжай держать фокус. "
            "(Для подключения AI укажите ключи в файле .env)"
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
        if not self.openai_client:
            return "[Транскрибация аудио доступна при настроенном OPENAI_API_KEY]"
        try:
            import io
            audio_file = io.BytesIO(audio_bytes)
            audio_file.name = filename
            transcript = await self.openai_client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                language="ru"
            )
            return transcript.text
        except Exception as e:
            logger.error(f"Whisper transcription error: {e}")
            return f"⚠️ Ошибка расшифровки аудио: {e}"


ai_service = AIService()
