# apps/planner/services/gemini_service.py
import json
from datetime import date, datetime, timedelta
from google import genai
from google.genai import types
from django.conf import settings
from apps.planner.schemas import GeminiWeeklyPlan
from apps.core.exceptions import AppError

# pip install jdatetime langdetect
import jdatetime
from langdetect import detect as detect_language, LangDetectException


# ---------------------------------------------------------------------------
# Date helpers
# ---------------------------------------------------------------------------

JALALI_DAY_NAMES = {
    "Saturday":  "شنبه",
    "Sunday":    "یکشنبه",
    "Monday":    "دوشنبه",
    "Tuesday":   "سه‌شنبه",
    "Wednesday": "چهارشنبه",
    "Thursday":  "پنجشنبه",
}

JALALI_MONTH_NAMES = [
    "", "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
    "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند",
]


def _get_today_context() -> dict:
    today_g = date.today()
    today_j = jdatetime.date.fromgregorian(date=today_g)
    day_name_en = today_g.strftime("%A")
    return {
        "gregorian":      today_g.strftime("%Y-%m-%d"),
        "jalali":         f"{today_j.year}/{today_j.month:02d}/{today_j.day:02d}",
        "jalali_readable": f"{today_j.day} {JALALI_MONTH_NAMES[today_j.month]} {today_j.year}",
        "day_name_en":    day_name_en,
        "day_name_fa":    JALALI_DAY_NAMES.get(day_name_en, day_name_en),
        "current_time":   datetime.now().strftime("%H:%M"),
    }


def _get_upcoming_saturday() -> date:
    today = date.today()
    days_until = (5 - today.weekday()) % 7
    if days_until == 0:
        days_until = 7
    return today + timedelta(days=days_until)


def _build_week_date_context() -> str:
    sat = _get_upcoming_saturday()
    day_names = ["Saturday", "Sunday", "Monday", "Tuesday", "Wednesday", "Thursday"]
    lines = []
    for i, name in enumerate(day_names):
        g = sat + timedelta(days=i)
        j = jdatetime.date.fromgregorian(date=g)
        fa = JALALI_DAY_NAMES[name]
        lines.append(
            f"  - {name} ({fa}): "
            f"Gregorian={g.strftime('%Y-%m-%d')} | "
            f"Jalali={j.year}/{j.month:02d}/{j.day:02d}"
        )
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Language detection
# ---------------------------------------------------------------------------

LANGUAGE_INSTRUCTIONS = {
    "fa": "Respond entirely in Persian (Farsi). All titles and descriptions must be in Persian.",
    "en": "Respond entirely in English.",
    "ar": "Respond entirely in Arabic.",
    "tr": "Respond entirely in Turkish.",
    "fr": "Respond entirely in French.",
    "de": "Respond entirely in German.",
    "es": "Respond entirely in Spanish.",
    "ru": "Respond entirely in Russian.",
}


def _detect_lang(text: str) -> str:
    try:
        return detect_language(text)
    except LangDetectException:
        return "fa"


# ---------------------------------------------------------------------------
# Prompt builder
# ---------------------------------------------------------------------------

def _build_system_prompt(lang: str, today_ctx: dict, week_dates: str) -> str:
    lang_rule = LANGUAGE_INSTRUCTIONS.get(
        lang,
        f"Respond in the same language the user used (detected code: {lang}).",
    )

    return f"""
You are a professional weekly planning assistant. Output ONLY valid JSON — nothing else.

TODAY'S CONTEXT:
- Gregorian: {today_ctx['gregorian']} ({today_ctx['day_name_en']})
- Jalali:    {today_ctx['jalali_readable']} ({today_ctx['day_name_fa']})
- Time now:  {today_ctx['current_time']}

WEEK DATES — copy these EXACTLY into each day's "date" and "jalali_date" fields:
{week_dates}

LANGUAGE RULE:
{lang_rule}
Every text field (title, description) must be in that language. Never mix languages.

OUTPUT STRUCTURE RULES:
1. Root is a JSON object with key "days" (array of 6 day objects) — never a bare array.
2. Days order: Saturday → Sunday → Monday → Tuesday → Wednesday → Thursday.
3. Each day object:
   - "day_name"    : English name (e.g. "Saturday")
   - "date"        : Gregorian date string from the table above (e.g. "2026-03-07")
   - "jalali_date" : Jalali date string from the table above (e.g. "1404/12/16")
   - "tasks"       : array of task objects (3–6 per day)

4. Each task object (ALL fields required):
   - "title"          : short, action-oriented title
   - "description"    : specific, practical 1–2 sentence description
   - "estimated_time" : integer minutes (15–180)
   - "priority"       : "low" | "medium" | "high"
   - "start_time"     : "HH:MM" 24-hour format (e.g. "09:00")
   - "end_time"       : "HH:MM" 24-hour format = start_time + estimated_time

TIME SCHEDULING RULES:
- Tasks within a day MUST NOT overlap. Schedule sequentially.
- Allow 10–15 minute breaks between tasks (don't schedule back-to-back non-stop).
- Morning deep work / study: 08:00–13:00
- Afternoon project work:    14:00–18:00
- Evening gym / review:      18:00–21:00
- Hard stop: nothing after 22:00.
- Gym/exercise: 60–120 min block.
- Study sessions: 60–90 min blocks.

WORKLOAD DISTRIBUTION:
- Saturday–Monday: high-priority, heavy tasks.
- Tuesday–Wednesday: medium tasks, continuation.
- Thursday: review, planning, buffer — lighter load.

QUALITY RULES:
- Tasks must be SPECIFIC to the user's goal, not generic filler.
- No repeated tasks across days (unless explicitly logical, e.g. daily exercise).
- Make the plan realistic for one person to actually execute.
""".strip()


# ---------------------------------------------------------------------------
# Response schema (enforced at API level)
# ---------------------------------------------------------------------------

RESPONSE_SCHEMA = types.Schema(
    type=types.Type.OBJECT,
    required=["days"],
    properties={
        "days": types.Schema(
            type=types.Type.ARRAY,
            items=types.Schema(
                type=types.Type.OBJECT,
                required=["day_name", "date", "jalali_date", "tasks"],
                properties={
                    "day_name":    types.Schema(type=types.Type.STRING),
                    "date":        types.Schema(type=types.Type.STRING),
                    "jalali_date": types.Schema(type=types.Type.STRING),
                    "tasks": types.Schema(
                        type=types.Type.ARRAY,
                        items=types.Schema(
                            type=types.Type.OBJECT,
                            required=[
                                "title", "description",
                                "estimated_time", "priority",
                                "start_time", "end_time",
                            ],
                            properties={
                                "title":          types.Schema(type=types.Type.STRING),
                                "description":    types.Schema(type=types.Type.STRING),
                                "estimated_time": types.Schema(type=types.Type.INTEGER),
                                "priority":       types.Schema(
                                    type=types.Type.STRING,
                                    enum=["low", "medium", "high"],
                                ),
                                "start_time":     types.Schema(type=types.Type.STRING),
                                "end_time":       types.Schema(type=types.Type.STRING),
                            },
                        ),
                    ),
                },
            ),
        )
    },
)


# ---------------------------------------------------------------------------
# Internal parse helpers
# ---------------------------------------------------------------------------

def _extract_raw_text(response) -> str:
    try:
        text = response.text
        if text and text.strip():
            return text.strip()
    except (AttributeError, ValueError):
        pass
    try:
        text = response.candidates[0].content.parts[0].text
        if text and text.strip():
            return text.strip()
    except (IndexError, AttributeError):
        pass
    raise AppError(502, "Gemini returned an empty or unreadable response")


def _normalize_to_dict(raw_text: str) -> dict:
    text = raw_text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        start = 1 if lines[0].startswith("```") else 0
        end = -1 if lines[-1].strip() == "```" else len(lines)
        text = "\n".join(lines[start:end]).strip()

    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise AppError(502, f"Gemini returned invalid JSON: {e}")

    if isinstance(data, dict) and "days" in data:
        return data
    if isinstance(data, list):
        return {"days": data}

    raise AppError(502, f"Unexpected Gemini JSON structure: type={type(data).__name__}")


def _validate_plan(plan: GeminiWeeklyPlan) -> None:
    expected = {"Saturday", "Sunday", "Monday", "Tuesday", "Wednesday", "Thursday"}
    if len(plan.days) != 6:
        raise AppError(502, f"Expected 6 days, got {len(plan.days)}")
    returned = {d.day_name for d in plan.days}
    if returned != expected:
        raise AppError(502, f"Incorrect day names: {returned}")
    for day in plan.days:
        if not day.tasks:
            raise AppError(502, f"Day '{day.day_name}' has no tasks")


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

async def generate_weekly_plan(goal: str) -> GeminiWeeklyPlan:
    lang = _detect_lang(goal)
    today_ctx = _get_today_context()
    week_dates = _build_week_date_context()
    system_prompt = _build_system_prompt(lang, today_ctx, week_dates)

    prompt = (
        "Generate a detailed, time-scheduled 6-day weekly plan based on this goal:\n\n"
        f"{goal}\n\n"
        "Use the exact Gregorian and Jalali dates from the system prompt. "
        "Ensure every task has non-overlapping start_time and end_time."
    )

    client = genai.Client(api_key=settings.GEMINI_API_KEY)
    try:
        response = await client.aio.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.4,
                top_p=0.9,
                response_mime_type="application/json",
                response_schema=RESPONSE_SCHEMA,
            ),
        )
    except Exception as e:
        raise AppError(502, f"Gemini API call failed: {str(e)}")

    raw_text = _extract_raw_text(response)
    normalized = _normalize_to_dict(raw_text)

    try:
        plan = GeminiWeeklyPlan(**normalized)
    except Exception as e:
        raise AppError(502, f"Plan failed schema validation: {str(e)}")

    _validate_plan(plan)

    day_order = ["Saturday", "Sunday", "Monday", "Tuesday", "Wednesday", "Thursday"]
    plan.days = sorted(plan.days, key=lambda d: day_order.index(d.day_name))

    return plan
