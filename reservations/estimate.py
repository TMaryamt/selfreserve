"""
reservations/estimate.py
برآورد هزینه رزرو خودکار از روی برنامه رزرو و ترجیحات کاربر.
"""

from datetime import timedelta

from django.utils import timezone

from .constants import DAY_NAMES, SELF_NAMES
from .jalali import date_to_jalali, site_day_of_week
from .models import (
    DislikedFood,
    FoodPrice,
    FoodPriority,
    MealSlot,
    ReservationSchedule,
    SkippedDate,
)

DEFAULT_DAYS = 28  # اگر تاریخ پایان نداشته باشد، چند روز آینده را حساب کن
MAX_DAYS = 120     # حداکثر بازه‌ای که حساب میشود


def _pick_price(meal_id, self_id, priority_ids, disliked_ids, cache):
    """
    مبلغ تخمینی یک وعده را پیدا میکند و میگوید بر چه اساسی:
      priority: قیمت اولین غذای لیست اولویت که برای این وعده و سلف قیمتش را میدانیم
      average:  میانگین قیمت غذاهای دیده‌شده در این وعده و سلف (بجز غذاهای «نمیخورم»)
      unknown:  هیچ قیمتی نداریم
    """
    key = (meal_id, self_id)
    if key in cache:
        return cache[key]

    rows = FoodPrice.objects.filter(meal_id=meal_id).select_related("food")
    if self_id is not None:
        rows = rows.filter(self_id=self_id)
    rows = [r for r in rows if r.food.food_id not in disliked_ids]

    # اگر سلف مشخص نباشد، یک غذا ممکن است در چند سلف باشد؛ بیشترین قیمت را میگیریم
    # تا برآورد کمتر از واقعیت نشود
    by_food = {}
    for r in rows:
        entry = by_food.setdefault(r.food.food_id, {"name": r.food.name, "prices": []})
        entry["prices"].append(r.student_price)

    result = {"price": None, "basis": "unknown", "food_name": None}
    for food_id in priority_ids:
        if food_id in by_food:
            result = {
                "price": max(by_food[food_id]["prices"]),
                "basis": "priority",
                "food_name": by_food[food_id]["name"],
            }
            break
    else:
        if rows:
            prices = [r.student_price for r in rows]
            result = {"price": round(sum(prices) / len(prices)), "basis": "average", "food_name": None}

    cache[key] = result
    return result


def build_estimate(user, balance):
    schedule = ReservationSchedule.objects.filter(user=user).first()
    skipped = set(SkippedDate.objects.filter(user=user).values_list("date", flat=True))
    slots = list(MealSlot.objects.filter(user=user))
    priority_ids = list(FoodPriority.objects.filter(user=user).values_list("food__food_id", flat=True))
    disliked_ids = set(DislikedFood.objects.filter(user=user).values_list("food__food_id", flat=True))

    # بازه‌ای که حساب میشود: از امروز (یا تاریخ شروع، اگر بعد از امروز باشد) تا تاریخ پایان
    today = timezone.localdate()
    start = today
    if schedule and schedule.start_date and schedule.start_date > today:
        start = schedule.start_date
    if schedule and schedule.end_date:
        end = schedule.end_date
    else:
        end = start + timedelta(days=DEFAULT_DAYS - 1)
    end = min(end, start + timedelta(days=MAX_DAYS - 1))

    items = []
    total = 0
    unknown_count = 0
    cache = {}

    day = start
    while day <= end:
        if day not in skipped:
            weekday = site_day_of_week(day)
            for slot in slots:
                if slot.day_of_week != weekday:
                    continue
                pick = _pick_price(slot.meal_id, slot.self_id, priority_ids, disliked_ids, cache)
                if pick["price"] is None:
                    unknown_count += 1
                else:
                    total += pick["price"]
                items.append({
                    "date": date_to_jalali(day),
                    "day_title": DAY_NAMES[weekday],
                    "meal_id": slot.meal_id,
                    "self_id": slot.self_id,
                    "self_name": SELF_NAMES.get(slot.self_id, ""),
                    "price": pick["price"],
                    "basis": pick["basis"],
                    "food_name": pick["food_name"],
                })
        day += timedelta(days=1)

    shortfall = max(0, total - balance)
    return {
        "balance": balance,
        "estimated_total": total,
        "is_enough": balance >= total,
        "shortfall": shortfall,
        "from_date": date_to_jalali(start),
        "to_date": date_to_jalali(end),
        "reservations_count": len(items),
        "unestimated_count": unknown_count,
        "items": items,
    }