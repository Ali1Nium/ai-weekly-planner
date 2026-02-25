# apps/planner/services/plan_service.py
from datetime import date, timedelta
from apps.planner.models import WeeklyPlan, DayPlan, Task
from apps.planner.schemas import GeminiDayPlan
from apps.auth_app.models import User

DAY_ORDER = ["Saturday", "Sunday", "Monday", "Tuesday", "Wednesday", "Thursday"]


def get_upcoming_saturday() -> date:
    today = date.today()
    days_until = (5 - today.weekday()) % 7
    if days_until == 0:
        days_until = 7
    return today + timedelta(days=days_until)


async def confirm_and_save_plan(
    user: User,
    goal: str,
    days: list[GeminiDayPlan],
) -> WeeklyPlan:
    start_date = get_upcoming_saturday()
    end_date = start_date + timedelta(days=5)

    weekly_plan = await WeeklyPlan.objects.acreate(
        user=user,
        goal=goal,
        start_date=start_date,
        end_date=end_date,
    )

    # Sort by canonical order in case frontend sends them out of order
    days_sorted = sorted(days, key=lambda d: DAY_ORDER.index(d.day_name))

    for i, day_data in enumerate(days_sorted):
        day_plan = await DayPlan.objects.acreate(
            weekly_plan=weekly_plan,
            day_name=day_data.day_name,
            date=start_date + timedelta(days=i),
            jalali_date=day_data.jalali_date,   # already computed by Gemini
        )

        task_objs = [
            Task(
                weekly_plan=weekly_plan,
                day_plan=day_plan,
                title=t.title,
                description=t.description,
                estimated_time=t.estimated_time,
                priority=t.priority,
                start_time=t.start_time,
                end_time=t.end_time,
            )
            for t in day_data.tasks
        ]
        await Task.objects.abulk_create(task_objs)

    return weekly_plan
