from datetime import datetime, date, time
from sqlalchemy import (
    BigInteger, Integer, Float, String, Text, Boolean, 
    Date, Time, DateTime, ForeignKey
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"

    telegram_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    username: Mapped[str | None] = mapped_column(String(255), nullable=True)
    full_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    timezone: Mapped[str] = mapped_column(String(64), default="Europe/Moscow")
    reminder_time: Mapped[str] = mapped_column(String(5), default="22:00")  # HH:MM format
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    habit_logs: Mapped[list["HabitLog"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    diary_entries: Mapped[list["DiaryEntry"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    relapse_logs: Mapped[list["RelapseLog"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class HabitLog(Base):
    __tablename__ = "habit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.telegram_id", ondelete="CASCADE"), index=True)
    log_date: Mapped[date] = mapped_column(Date, default=date.today, index=True)

    # Habits
    smoked: Mapped[bool] = mapped_column(Boolean, default=False)
    masturbated: Mapped[bool] = mapped_column(Boolean, default=False)
    sleep_quality: Mapped[str] = mapped_column(String(32), default="good")  # "yes", "no", "partial"
    sleep_hours: Mapped[float] = mapped_column(Float, default=8.0)
    sport: Mapped[str] = mapped_column(String(32), default="no")  # "yes", "no", "partial"
    english: Mapped[bool] = mapped_column(Boolean, default=False)
    meditation: Mapped[bool] = mapped_column(Boolean, default=False)
    cold_shower: Mapped[bool] = mapped_column(Boolean, default=False)
    calories_norm: Mapped[bool] = mapped_column(Boolean, default=False)
    calories_amount: Mapped[int] = mapped_column(Integer, default=0)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="habit_logs")


class DiaryEntry(Base):
    __tablename__ = "diary_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.telegram_id", ondelete="CASCADE"), index=True)
    entry_date: Mapped[date] = mapped_column(Date, default=date.today, index=True)

    day_description: Mapped[str] = mapped_column(Text, default="")
    victory_of_day: Mapped[str] = mapped_column(Text, default="")
    
    # 1-10 Metrics
    mood_score: Mapped[int] = mapped_column(Integer, default=7)
    energy_score: Mapped[int] = mapped_column(Integer, default=7)
    stress_score: Mapped[int] = mapped_column(Integer, default=3)
    productivity_score: Mapped[int] = mapped_column(Integer, default=7)

    # Photo and AI coaching
    photo_file_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    ai_clarifying_questions: Mapped[str | None] = mapped_column(Text, nullable=True)
    user_clarifying_answers: Mapped[str | None] = mapped_column(Text, nullable=True)
    ai_daily_summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="diary_entries")


class RelapseLog(Base):
    __tablename__ = "relapse_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.telegram_id", ondelete="CASCADE"), index=True)
    entry_date: Mapped[date] = mapped_column(Date, default=date.today, index=True)

    habit_type: Mapped[str] = mapped_column(String(64))  # e.g., "smoking", "masturbation"
    trigger_description: Mapped[str] = mapped_column(Text, default="")
    feelings_before: Mapped[str] = mapped_column(Text, default="")
    takeaway_plan: Mapped[str] = mapped_column(Text, default="")

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="relapse_logs")
