from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def get_yes_no_kb(prefix: str, allow_partial: bool = False, back_step: str | None = None) -> InlineKeyboardMarkup:
    buttons = []
    row1 = [
        InlineKeyboardButton(text="✅ Да", callback_data=f"{prefix}_yes"),
        InlineKeyboardButton(text="❌ Нет", callback_data=f"{prefix}_no")
    ]
    if allow_partial:
        row1.append(InlineKeyboardButton(text="⏳ Частично", callback_data=f"{prefix}_partial"))
    buttons.append(row1)

    nav_row = []
    if back_step:
        nav_row.append(InlineKeyboardButton(text="⬅️ Исправить прошлый шаг", callback_data=f"back_{back_step}"))
    nav_row.append(InlineKeyboardButton(text="🚫 Отмена", callback_data="cancel_survey"))
    buttons.append(nav_row)

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_scale_10_kb(prefix: str, back_step: str | None = None) -> InlineKeyboardMarkup:
    row1 = [InlineKeyboardButton(text=str(i), callback_data=f"{prefix}_{i}") for i in range(1, 6)]
    row2 = [InlineKeyboardButton(text=str(i), callback_data=f"{prefix}_{i}") for i in range(6, 11)]
    
    buttons = [row1, row2]
    nav_row = []
    if back_step:
        nav_row.append(InlineKeyboardButton(text="⬅️ Исправить прошлый шаг", callback_data=f"back_{back_step}"))
    nav_row.append(InlineKeyboardButton(text="🚫 Отмена", callback_data="cancel_survey"))
    buttons.append(nav_row)

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_skip_kb(skip_action: str, back_step: str | None = None) -> InlineKeyboardMarkup:
    buttons = [[InlineKeyboardButton(text="⏩ Пропустить", callback_data=skip_action)]]
    nav_row = []
    if back_step:
        nav_row.append(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"back_{back_step}"))
    nav_row.append(InlineKeyboardButton(text="🚫 Отмена", callback_data="cancel_survey"))
    buttons.append(nav_row)
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_main_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✍️ Заполнить дневник", callback_data="start_survey")],
        [
            InlineKeyboardButton(text="📊 Статистика и стрики", callback_data="view_stats"),
            InlineKeyboardButton(text="📥 Экспорт файлов", callback_data="open_export")
        ],
        [
            InlineKeyboardButton(text="💬 Спросить AI-коуча", callback_data="start_ai_chat"),
            InlineKeyboardButton(text="⚙️ Настройки времени", callback_data="open_settings")
        ]
    ])


def get_export_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📊 Excel (.xlsx) за месяц", callback_data="export_excel_30"),
            InlineKeyboardButton(text="📖 Markdown-дайджест за неделю", callback_data="export_md_7")
        ],
        [InlineKeyboardButton(text="🏠 Главное меню", callback_data="back_to_menu")]
    ])


def get_settings_kb(current_time: str, current_tz: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"⏰ Время напоминания ({current_time})", callback_data="set_reminder_time")],
        [InlineKeyboardButton(text=f"🌍 Часовой пояс ({current_tz})", callback_data="set_timezone")],
        [InlineKeyboardButton(text="🏠 Главное меню", callback_data="back_to_menu")]
    ])
