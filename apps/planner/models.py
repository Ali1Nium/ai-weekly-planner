# apps/planner/models.py
import uuid
from django.db import models
from django.conf import settings


class WeeklyPlan(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="weekly_plans",
    )
    goal = models.TextField()
    start_date = models.DateField()   # Gregorian — always a Saturday
    end_date = models.DateField()     # Gregorian — always a Thursday
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "weekly_plans"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "start_date"]),
        ]

    def __str__(self):
        return f"{self.user} | {self.start_date}"


class DayPlan(models.Model):
    DAY_CHOICES = [
        ("Saturday",  "Saturday"),
        ("Sunday",    "Sunday"),
        ("Monday",    "Monday"),
        ("Tuesday",   "Tuesday"),
        ("Wednesday", "Wednesday"),
        ("Thursday",  "Thursday"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    weekly_plan = models.ForeignKey(
        WeeklyPlan,
        on_delete=models.CASCADE,
        related_name="day_plans",
    )
    day_name = models.CharField(max_length=10, choices=DAY_CHOICES)
    date = models.DateField()                          # Gregorian
    jalali_date = models.CharField(max_length=12)      # e.g. "1404/12/16"
    class Meta:
        db_table = "day_plans"
        unique_together = [("weekly_plan", "day_name")]
        ordering = ["date"]
        indexes = [
            models.Index(fields=["date"]),
            models.Index(fields=["weekly_plan", "date"]),
        ]

    def __str__(self):
        return f"{self.day_name} ({self.date} / {self.jalali_date})"


class Task(models.Model):
    PRIORITY_CHOICES = [
        ("low",    "Low"),
        ("medium", "Medium"),
        ("high",   "High"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    weekly_plan = models.ForeignKey(
        WeeklyPlan,
        on_delete=models.CASCADE,
        related_name="tasks",
    )
    day_plan = models.ForeignKey(
        DayPlan,
        on_delete=models.CASCADE,
        related_name="tasks",
    )
    title = models.CharField(max_length=255)
    description = models.TextField()
    estimated_time = models.PositiveIntegerField(help_text="Minutes")
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES)
    start_time = models.CharField(max_length=5)   # "HH:MM"
    end_time = models.CharField(max_length=5)      # "HH:MM"
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "tasks"
        ordering = ["start_time"]          # natural daily order
        indexes = [
            models.Index(fields=["day_plan", "is_completed"]),
            models.Index(fields=["weekly_plan", "is_completed"]),
            models.Index(fields=["day_plan", "start_time"]),
        ]

    def __str__(self):
        return f"{self.title} | {self.day_plan.date} {self.start_time}–{self.end_time}"