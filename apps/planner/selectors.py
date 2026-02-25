# apps/planner/selectors.py

from datetime import date
from django.db.models import Prefetch
from apps.planner.models import WeeklyPlan, DayPlan, Task
from apps.auth_app.models import User


async def get_today_tasks(user: User, is_completed: bool) -> list[Task]:
    today = date.today()  
    print(f"today ==> {today}")
    return [
        t async for t in Task.objects.filter(
            weekly_plan__user=user,
            day_plan__date=today, 
            is_completed=is_completed,
        ).select_related("day_plan", "weekly_plan")
    ]


async def get_week_tasks(user: User, is_completed: bool) -> list[Task]:
    today = date.today()
    return [
        t async for t in Task.objects.filter(
            weekly_plan__user=user,
            weekly_plan__start_date__lte=today,
            weekly_plan__end_date__gte=today,
            is_completed=is_completed,
        ).select_related("day_plan", "weekly_plan").order_by("day_plan__date", "start_time")
    ]


async def get_user_plans(user: User) -> list[WeeklyPlan]:
    return [p async for p in WeeklyPlan.objects.filter(user=user)]


async def get_plan_detail(user: User, plan_id: str) -> WeeklyPlan | None:
    try:
        return await (
            WeeklyPlan.objects
            .prefetch_related(
                Prefetch(
                    "day_plans",
                    queryset=DayPlan.objects.prefetch_related(
                        Prefetch(
                            "tasks",
                            queryset=Task.objects.order_by("start_time"),
                        )
                    ).order_by("date"),
                )
            )
            .aget(id=plan_id, user=user)
        )
    except WeeklyPlan.DoesNotExist:
        return None