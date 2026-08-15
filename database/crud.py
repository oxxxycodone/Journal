from datetime import date, timedelta
from sqlalchemy import select, update, desc
from sqlalchemy.ext.asyncio import AsyncSession
from database.models import User, HabitLog, DiaryEntry, RelapseLog

async def get_or_create_user(
    session: AsyncSession, 
    telegram_id: int, 
    username: str | None = None, 
    full_name: str | None = None
) -> User:
    query = select(User).where(User.telegram_id == telegram_id)
    result = await session.execute(query)
    user = result.scalar_one_or_none()

    if not user:
        user = User(
            telegram_id=telegram_id,
            username=username,
            full_name=full_name
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
    return user


async def update_user_settings(
    session: AsyncSession,
    telegram_id: int,
    reminder_time: str | None = None,
    timezone: str | None = None,
    is_active: bool | None = None
) -> User | None:
    query = select(User).where(User.telegram_id == telegram_id)
    result = await session.execute(query)
    user = result.scalar_one_or_none()
    if not user:
        return None

    if reminder_time is not None:
        user.reminder_time = reminder_time
    if timezone is not None:
        user.timezone = timezone
    if is_active is not None:
        user.is_active = is_active

    await session.commit()
    await session.refresh(user)
    return user


async def save_or_update_habit_log(
    session: AsyncSession,
    user_id: int,
    log_date: date,
    data: dict
) -> HabitLog:
    query = select(HabitLog).where(
        HabitLog.user_id == user_id,
        HabitLog.log_date == log_date
    )
    result = await session.execute(query)
    habit_log = result.scalar_one_or_none()

    if not habit_log:
        habit_log = HabitLog(user_id=user_id, log_date=log_date, **data)
        session.add(habit_log)
    else:
        for key, value in data.items():
            setattr(habit_log, key, value)

    await session.commit()
    await session.refresh(habit_log)
    return habit_log


async def save_or_update_diary_entry(
    session: AsyncSession,
    user_id: int,
    entry_date: date,
    data: dict
) -> DiaryEntry:
    query = select(DiaryEntry).where(
        DiaryEntry.user_id == user_id,
        DiaryEntry.entry_date == entry_date
    )
    result = await session.execute(query)
    entry = result.scalar_one_or_none()

    if not entry:
        entry = DiaryEntry(user_id=user_id, entry_date=entry_date, **data)
        session.add(entry)
    else:
        for key, value in data.items():
            setattr(entry, key, value)

    await session.commit()
    await session.refresh(entry)
    return entry


async def save_relapse_log(
    session: AsyncSession,
    user_id: int,
    entry_date: date,
    habit_type: str,
    trigger_description: str,
    feelings_before: str,
    takeaway_plan: str
) -> RelapseLog:
    relapse = RelapseLog(
        user_id=user_id,
        entry_date=entry_date,
        habit_type=habit_type,
        trigger_description=trigger_description,
        feelings_before=feelings_before,
        takeaway_plan=takeaway_plan
    )
    session.add(relapse)
    await session.commit()
    await session.refresh(relapse)
    return relapse


async def calculate_diary_streak(session: AsyncSession, user_id: int, target_date: date = date.today()) -> int:
    """Calculates continuous consecutive days diary was filled."""
    query = (
        select(DiaryEntry.entry_date)
        .where(DiaryEntry.user_id == user_id)
        .order_by(desc(DiaryEntry.entry_date))
    )
    result = await session.execute(query)
    entry_dates = {row[0] for row in result.all()}

    streak = 0
    check_date = target_date
    
    # If today hasn't been filled yet, check from yesterday
    if check_date not in entry_dates:
        check_date = target_date - timedelta(days=1)

    while check_date in entry_dates:
        streak += 1
        check_date -= timedelta(days=1)

    return streak


async def calculate_clean_streak(
    session: AsyncSession, 
    user_id: int, 
    habit_field: str,  # "smoked" or "masturbated"
    target_date: date = date.today()
) -> int:
    """Calculates consecutive days without relapse (habit_field == False)."""
    query = (
        select(HabitLog.log_date, getattr(HabitLog, habit_field))
        .where(HabitLog.user_id == user_id)
        .order_by(desc(HabitLog.log_date))
    )
    result = await session.execute(query)
    logs = result.all()

    streak = 0
    # Search backwards in time
    for log_date, had_habit in logs:
        if log_date > target_date:
            continue
        if had_habit:
            break
        streak += 1

    return streak


async def get_all_active_users(session: AsyncSession) -> list[User]:
    query = select(User).where(User.is_active == True)
    result = await session.execute(query)
    return list(result.scalars().all())


async def get_user_history(
    session: AsyncSession, 
    user_id: int, 
    days: int = 30
) -> list[tuple[HabitLog | None, DiaryEntry | None]]:
    start_date = date.today() - timedelta(days=days)
    
    # Habit query
    h_query = (
        select(HabitLog)
        .where(HabitLog.user_id == user_id, HabitLog.log_date >= start_date)
        .order_by(HabitLog.log_date)
    )
    h_res = await session.execute(h_query)
    habits_by_date = {h.log_date: h for h in h_res.scalars().all()}

    # Diary query
    d_query = (
        select(DiaryEntry)
        .where(DiaryEntry.user_id == user_id, DiaryEntry.entry_date >= start_date)
        .order_by(DiaryEntry.entry_date)
    )
    d_res = await session.execute(d_query)
    diary_by_date = {d.entry_date: d for d in d_res.scalars().all()}

    all_dates = sorted(set(habits_by_date.keys()).union(set(diary_by_date.keys())))
    history = []
    for d in all_dates:
        history.append((habits_by_date.get(d), diary_by_date.get(d)))
    return history
