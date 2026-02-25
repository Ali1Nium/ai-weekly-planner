# apps/planner/api.py
from ninja import Router
from ninja.responses import Response
from django.utils import timezone
from apps.core.auth import JWTAuth
from apps.core.exceptions import AppError
from apps.planner.schemas import (
    GeneratePlanIn, ConfirmPlanIn,
    WeeklyPlanOut, WeeklyPlanListItem,
    TaskOut, TaskToggleOut, GeminiWeeklyPlan
)
from apps.planner.services.gemini_service import generate_weekly_plan
from apps.planner.services.plan_service import confirm_and_save_plan
from apps.planner.models import Task, WeeklyPlan
from apps.planner import selectors

router = Router(auth=JWTAuth())


@router.post("/generate-weekly-plan", response=GeminiWeeklyPlan)
async def generate_plan(request, payload: GeneratePlanIn):
    """Generate a plan via Gemini. Does NOT save to DB yet."""
    try:
        plan = await generate_weekly_plan(payload.goal)
        return plan
    except AppError as e:
        return Response({"detail": e.message}, status=e.status_code)


@router.post("/confirm-plan", response=WeeklyPlanListItem)
async def confirm_plan(request, payload: ConfirmPlanIn):
    """User confirms generated plan — save to DB and assign dates."""
    try:
        weekly_plan = await confirm_and_save_plan(
            user=request.auth,
            goal=payload.goal,
            days=payload.days,
        )
        return WeeklyPlanListItem(
            id=weekly_plan.id,
            goal=weekly_plan.goal,
            start_date=weekly_plan.start_date,
            end_date=weekly_plan.end_date,
            created_at=str(weekly_plan.created_at),
        )
    except AppError as e:
        return Response({"detail": e.message}, status=e.status_code)


@router.get("/plans", response=list[WeeklyPlanListItem])
async def list_plans(request):
    plans = await selectors.get_user_plans(request.auth)
    return [
        WeeklyPlanListItem(
            id=p.id, goal=p.goal,
            start_date=p.start_date, end_date=p.end_date,
            created_at=str(p.created_at)
        )
        for p in plans
    ]


@router.get("/plans/{plan_id}", response=WeeklyPlanOut)
async def plan_detail(request, plan_id: str):
    plan = await selectors.get_plan_detail(request.auth, plan_id)
    if not plan:
        return Response({"detail": "Plan not found"}, status=404)

    day_plans_data = []
    async for dp in plan.day_plans.prefetch_related("tasks").all():
        tasks = [
            TaskOut(
                id=t.id,
                title=t.title,
                description=t.description,
                estimated_time=t.estimated_time,
                priority=t.priority,
                start_time=t.start_time,
                end_time=t.end_time,
                is_completed=t.is_completed,
                completed_at=str(t.completed_at) if t.completed_at else None,
            )
            async for t in dp.tasks.all()
        ]
        day_plans_data.append({
            "id": dp.id,
            "day_name": dp.day_name,
            "date": dp.date,
            "jalali_date": dp.jalali_date,
            "tasks": tasks
        })

    return WeeklyPlanOut(
        id=plan.id, goal=plan.goal,
        start_date=plan.start_date, end_date=plan.end_date,
        created_at=str(plan.created_at),
        day_plans=day_plans_data,
    )


@router.patch("/tasks/{task_id}/toggle", response=TaskToggleOut)
async def toggle_task(request, task_id: str):
    try:
        task = await Task.objects.aget(id=task_id, weekly_plan__user=request.auth)
    except Task.DoesNotExist:
        return Response({"detail": "Task not found"}, status=404)

    task.is_completed = not task.is_completed
    task.completed_at = timezone.now() if task.is_completed else None
    await task.asave(update_fields=["is_completed", "completed_at"])

    return TaskToggleOut(
        id=task.id,
        is_completed=task.is_completed,
        completed_at=str(task.completed_at) if task.completed_at else None,
    )


@router.get("/tasks/today/pending", response=list[TaskOut])
async def today_pending(request):
    print(f"===> {request.auth}")
    tasks = await selectors.get_today_tasks(request.auth, is_completed=False)
    return [_task_to_schema(t) for t in tasks]


@router.get("/tasks/today/completed", response=list[TaskOut])
async def today_completed(request):
    tasks = await selectors.get_today_tasks(request.auth, is_completed=True)
    return [_task_to_schema(t) for t in tasks]


@router.get("/tasks/week/pending", response=list[TaskOut])
async def week_pending(request):
    tasks = await selectors.get_week_tasks(request.auth, is_completed=False)
    return [_task_to_schema(t) for t in tasks]


@router.get("/tasks/week/completed", response=list[TaskOut])
async def week_completed(request):
    tasks = await selectors.get_week_tasks(request.auth, is_completed=True)
    return [_task_to_schema(t) for t in tasks]


def _task_to_schema(t: Task) -> TaskOut:
    return TaskOut(
        id=t.id,
        title=t.title,
        description=t.description,
        estimated_time=t.estimated_time,
        priority=t.priority,
        start_time=t.start_time,
        end_time=t.end_time,       
        is_completed=t.is_completed,
        completed_at=str(t.completed_at) if t.completed_at else None,
    )