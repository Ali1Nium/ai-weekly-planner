# apps/planner/schemas.py
from pydantic import BaseModel, UUID4
from typing import List, Optional
from datetime import date
from enum import Enum


class PriorityEnum(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


# ── Gemini output schemas (internal) ─────────────────────────────────────────

class GeminiTask(BaseModel):
    title: str
    description: str
    estimated_time: int
    priority: PriorityEnum
    start_time: str       
    end_time: str         


class GeminiDayPlan(BaseModel):
    day_name: str
    date: str             
    jalali_date: str       
    tasks: List[GeminiTask]


class GeminiWeeklyPlan(BaseModel):
    days: List[GeminiDayPlan]


# ── Request schemas ───────────────────────────────────────────────────────────

class GeneratePlanIn(BaseModel):
    goal: str


class ConfirmPlanIn(BaseModel):
    goal: str
    days: List[GeminiDayPlan]


# ── Response schemas ──────────────────────────────────────────────────────────

class TaskOut(BaseModel):
    id: UUID4
    title: str
    description: str
    estimated_time: int
    priority: PriorityEnum
    start_time: str
    end_time: str
    is_completed: bool
    completed_at: Optional[str] = None

    class Config:
        from_attributes = True


class DayPlanOut(BaseModel):
    id: UUID4
    day_name: str
    date: date
    jalali_date: str
    tasks: List[TaskOut]

    class Config:
        from_attributes = True


class WeeklyPlanOut(BaseModel):
    id: UUID4
    goal: str
    start_date: date
    end_date: date
    created_at: str
    day_plans: List[DayPlanOut]

    class Config:
        from_attributes = True


class WeeklyPlanListItem(BaseModel):
    id: UUID4
    goal: str
    start_date: date
    end_date: date
    created_at: str

    class Config:
        from_attributes = True


class TaskToggleOut(BaseModel):
    id: UUID4
    is_completed: bool
    completed_at: Optional[str]
