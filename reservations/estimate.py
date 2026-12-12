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
    FoodPreference,
    FoodPrice,
    FoodPriority,
    MealSlot,
    ReservationSchedule,
    SkippedDate,
)

DEFAULT_DAYS = 28  # اگر تاریخ پایان نداشته باشد، چند روز آینده را حساب کن
MAX_DAYS = 120     # حداکثر بازه‌ای که حساب میشود


def _pick_price(meal_id, self_id, priority_ids, disliked_ids, mode, cache):
    """
    مبلغ تخمینی یک وعده را پیدا میکند و میگوید بر چه اساسی:
      priority: قیمت اولین غذای لیست اولویت که برای این وعده قیمتش را میدانیم
      average:  میانگین قیمت غذاهای دیده‌شده در این وعده (بجز غذاهای «نمیخورم»)
      unknown:  هیچ قیمتی نداریم
    اگر حالت «سلف مهم‌تر» باشد و سلف دلخواه تعیین شده باشد، فقط همان سلف حساب میشود.
    در حالت «غذا مهم‌تر»، غذای اولویت‌دار هر سلفی حساب میشود.
    """
    key = (meal_id, self_id, mode)
    if key in cache:
        return cache[key]

    rows = FoodPrice.objects.filter(meal_id=meal_id).select_related("food")
    rows = [r for r in rows if r.food.food_id not in disliked_ids]

    strict_self = mode == FoodPreference.SELF_FIRST and self_id is not None
    if strict_self:
        rows = [r for r in rows if r.self_id == self_id]

    by_food = {}
    for r in rows:
        entry = by_food.setdefault(r.food.food_id, {"name": r.food.name, "prices": {}})
        entry["prices"][r.self_id] = r.student_price

    result = {"price": None, "basis": "unknown", "food_name": None}
    for food_id in priority_ids:
        if food_id in by_food:
            prices = by_food[food_id]["prices"]
            # سلف دلخواه اگر غذا را داشت قیمت همان؛ وگرنه بیشترین قیمت تا برآورد کمتر از واقعیت نشود
            if self_id is not None and self_id in prices:
                price = prices[self_id]
            else:
                price = max(prices.values())
            result = {"price": price, "basis": "priority", "food_name": by_food[food_id]["name"]}
            break
    else:
        # میانگین: ترجیحاً از سلف دلخواه، وگرنه از همه
        pool = [r for r in rows if self_id is not None and r.self_id == self_id] or rows
        if pool:
            prices = [r.student_price for r in pool]
            result = {"price": round(sum(prices) / len(prices)), "basis": "average", "food_name": None}

    cache[key] = result
    return result


def build_estimate(user, balance):
    schedule = ReservationSchedule.objects.filter(user=user).first()
    skipped = set(SkippedDate.objects.filter(user=user).values_list("date", flat=True))
    slots = list(MealSlot.objects.filter(user=user))
    priority_ids = list(FoodPriority.objects.filter(user=user).values_list("food__food_id", flat=True))
    disliked_ids = set(DislikedFood.objects.filter(user=user).values_list("food__food_id", flat=True))
    preference = FoodPreference.objects.filter(user=user).first()
    mode = preference.priority_mode if preference else FoodPreference.SELF_FIRST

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
                pick = _pick_price(slot.meal_id, slot.self_id, priority_ids, disliked_ids, mode, cache)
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