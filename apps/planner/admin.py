from django.contrib import admin
from .models import WeeklyPlan, DayPlan, Task

@admin.register(WeeklyPlan)
class WeeklyPlanAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "goal", "start_date", "end_date", "created_at")
    search_fields = ("goal", "user__phone_number")
    list_filter = ("start_date", "end_date")
    ordering = ("-created_at",)

@admin.register(DayPlan)
class DayPlanAdmin(admin.ModelAdmin):
    list_display = ("id", "weekly_plan", "day_name", "date", "jalali_date")
    list_filter = ("day_name",)
    search_fields = ("weekly_plan__goal",)
    ordering = ("date",)

@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ("title", "weekly_plan", "day_plan", "priority", "start_time", "end_time", "is_completed")
    list_filter = ("priority", "is_completed")
    search_fields = ("title", "weekly_plan__goal", "day_plan__day_name")
    ordering = ("day_plan", "start_time")