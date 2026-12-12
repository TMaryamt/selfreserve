"""
reservations/autoreserve.py
رزرو خودکار: از روی برنامه رزرو و ترجیحات هر کاربر، غذا را در سلف رزرو میکند.
"""

import requests

from .jalali import jalali_to_date
from .models import (
    DislikedFood,
    FoodPreference,
    FoodPriority,
    MealSlot,
    ReservationLog,
    ReservationSchedule,
    SkippedDate,
)
from .self_client import SelfError
from .services import update_food_catalog

MAX_ATTEMPTS = 5  # برای هر وعده، حداکثر چند غذا را به ترتیب امتحان کند


def student_price(self_item):
    """مبلغی که دانشجو میپردازد = قیمت کامل منهای یارانه."""
    return self_item["price"] - self_item["yarane"]


def build_options(meal, slot, priority_ids, disliked_ids, fallback, mode=FoodPreference.SELF_FIRST):
    """
    فهرست مرتب گزینه‌ها برای یک وعده: هر گزینه (غذا، سلف) است.
    غذاهای «نمیخورم» و سلف‌هایی که قیمت ندارند هیچ‌وقت نمیآیند.

    mode مشخص میکند وقتی «سلف دلخواه» و «غذای مورد علاقه» با هم جور نیستند، کدام مهم‌تر است:
      self_first: فقط در سلف دلخواه دنبال غذا میگردد (غذای اولویت‌دار یک سلف دیگر را نمیگیرد).
      food_first: غذای اولویت‌دار را در هر سلفی که باشد میگیرد؛ ولی اگر آن غذا در سلف دلخواه
                  هم باشد، همان سلف را انتخاب میکند.
    اگر سلف دلخواهی تعیین نشده باشد، هر دو حالت یکی هستند.
    """
    preferred = slot.self_id

    # برای هر غذا: سلف‌هایی که آن را میدهند (و قیمت دارند)
    offers = {}
    for food in meal["foods"]:
        if food["food_id"] in disliked_ids:
            continue
        selfs = [s for s in food["selfs"] if s["price"] > 0]
        if selfs:
            offers[food["food_id"]] = (food, selfs)

    def pick_self(selfs):
        # سلف دلخواه اگر غذا را داشت، وگرنه ارزان‌ترین سلف
        if preferred is not None:
            for s in selfs:
                if s["self_id"] == preferred:
                    return s
        return min(selfs, key=student_price)

    # در حالت «سلف مهم‌تر»، فقط سلف دلخواه را در نظر میگیریم
    if mode == FoodPreference.SELF_FIRST and preferred is not None:
        offers = {
            food_id: (food, [s for s in selfs if s["self_id"] == preferred])
            for food_id, (food, selfs) in offers.items()
        }
        offers = {food_id: value for food_id, value in offers.items() if value[1]}

    # اول غذاهای لیست اولویت، به ترتیب
    ordered = [
        (offers[food_id][0], pick_self(offers[food_id][1]))
        for food_id in priority_ids
        if food_id in offers
    ]

    if fallback == FoodPreference.ANY_AVAILABLE:
        rest = [
            (food, pick_self(selfs))
            for food_id, (food, selfs) in offers.items()
            if food_id not in priority_ids
        ]
        # ارزان‌ترین‌ها اول؛ ولی غذاهای سلف دلخواه از بقیه جلوترند
        rest.sort(key=lambda o: (
            0 if preferred is not None and o[1]["self_id"] == preferred else 1,
            student_price(o[1]),
            o[0]["food_name"],
        ))
        ordered += rest

    return ordered


def reserve_meal(client, meal, options, balance, fallback, dry_run):
    """
    گزینه‌ها را به ترتیب امتحان میکند تا یکی رزرو شود.
    نتیجه: (status, message, food_name, self_name, price)
    """
    if not options:
        if fallback == FoodPreference.SKIP_AND_NOTIFY:
            return ("skipped", "هیچ‌کدام از غذاهای لیست اولویت در منو نبود", "", "", None)
        return ("skipped", "غذای مناسبی برای این وعده در منو نبود", "", "", None)

    last_error = ""
    cheapest_needed = None
    attempts = 0

    for food, self_item in options:
        if attempts >= MAX_ATTEMPTS:
            break

        price = student_price(self_item)
        cheapest_needed = price if cheapest_needed is None else min(cheapest_needed, price)

        # غذایی که موجودی به آن نمیرسد را رد میکنیم و سراغ گزینه بعدی میرویم
        if price > balance:
            continue

        attempts += 1
        if dry_run:
            return ("reserved", "(آزمایشی) رزرو میشد", food["food_name"], self_item["self_name"], price)

        try:
            client.reserve_food(meal, food, self_item)
        except (SelfError, requests.RequestException, ValueError, KeyError) as error:
            last_error = str(error)
            continue

        return ("reserved", "رزرو شد", food["food_name"], self_item["self_name"], price)

    if attempts == 0 and cheapest_needed is not None:
        return (
            "skipped",
            "موجودی کافی نیست (نیاز: %d ریال، موجودی: %d ریال)" % (cheapest_needed, balance),
            "", "", None,
        )
    return ("failed", last_error or "رزرو انجام نشد", "", "", None)


def run_for_user(user, client, dry_run=False, weeks=(0, 1), max_reservations=None):
    """
    برای یک کاربر (که client او واردشده است) رزرو خودکار را انجام میدهد
    و فهرست نتیجه‌ها را برمیگرداند. اگر dry_run باشد چیزی رزرو و ذخیره نمیشود.
    اگر max_reservations داده شود، بعد از آن تعداد رزرو موفق دیگر ادامه نمیدهد (برای تست امن).
    """
    schedule = ReservationSchedule.objects.filter(user=user).first()
    if schedule is None or not schedule.is_active:
        return []

    slots = {(s.day_of_week, s.meal_id): s for s in MealSlot.objects.filter(user=user)}
    if not slots:
        return []

    skipped_dates = set(SkippedDate.objects.filter(user=user).values_list("date", flat=True))
    priority_ids = list(FoodPriority.objects.filter(user=user).values_list("food__food_id", flat=True))
    disliked_ids = set(DislikedFood.objects.filter(user=user).values_list("food__food_id", flat=True))
    preference = FoodPreference.objects.filter(user=user).first()
    fallback = preference.fallback if preference else FoodPreference.ANY_AVAILABLE
    mode = preference.priority_mode if preference else FoodPreference.SELF_FIRST

    balance = client.get_credit()
    results = []
    reserved_count = 0

    for week in weeks:
        menu = client.get_week_menu(week)
        update_food_catalog(menu)

        # وعده‌هایی که از قبل رزرو دارند (دستی یا با اجرای قبلی) را کاری نداریم
        reserved_keys = {
            (r["date"], r["reserved"]["MealId"]) for r in client.get_reservations(menu)
        }

        for meal in client.get_open_meals(menu):
            slot = slots.get((meal["day_index"], meal["meal_id"]))
            if slot is None:
                continue

            day = jalali_to_date(meal["date"])
            if day in skipped_dates:
                continue
            if schedule.start_date and day < schedule.start_date:
                continue
            if schedule.end_date and day > schedule.end_date:
                continue
            if (meal["date"], meal["meal_id"]) in reserved_keys:
                continue

            options = build_options(meal, slot, priority_ids, disliked_ids, fallback, mode)
            status, message, food_name, self_name, price = reserve_meal(
                client, meal, options, balance, fallback, dry_run
            )

            if status == "reserved" and price is not None:
                balance -= price

            if not dry_run:
                ReservationLog.objects.update_or_create(
                    user=user, date=day, meal_id=meal["meal_id"],
                    defaults={
                        "status": status, "message": message[:300],
                        "food_name": food_name, "self_name": self_name, "price": price,
                    },
                )

            results.append({
                "date": meal["date"], "day_title": meal["day_title"],
                "meal_id": meal["meal_id"], "meal_name": meal["meal_name"],
                "status": status, "message": message,
                "food_name": food_name, "self_name": self_name, "price": price,
            })

            if status == "reserved":
                reserved_count += 1
                if max_reservations is not None and reserved_count >= max_reservations:
                    return results

    return results