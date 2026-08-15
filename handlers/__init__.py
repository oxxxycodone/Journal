from handlers.common import router as common_router
from handlers.survey import router as survey_router
from handlers.settings import router as settings_router
from handlers.stats import router as stats_router
from handlers.ai_chat import router as ai_chat_router

__all__ = ["common_router", "survey_router", "settings_router", "stats_router", "ai_chat_router"]
