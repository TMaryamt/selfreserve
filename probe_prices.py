"""
probe_prices.py
بررسی قیمت‌ها در منوی هفته بعد (فقط خواندن، چیزی را تغییر نمیدهد).
مشخص میکند کدام غذاها «مبلغ پرداختی دانشجو» صفر یا منفی دارند (قیمت کامل منهای یارانه).

اجرا (در ریشه پروژه، بعد از set کردن SELF_USER و SELF_PASS):
    python probe_prices.py
"""

import json
import os
import sys

sys.path.insert(0, "reservations")
from self_client import SelfClient  # noqa: E402

username = os.environ.get("SELF_USER")
password = os.environ.get("SELF_PASS")
if not username or not password:
    raise SystemExit("اول SELF_USER و SELF_PASS را تنظیم کن")

client = SelfClient()
client.login(username, password)

menu = client.get_week_menu(1)

zero = []
normal = {}
for day in menu:
    for meal in day.get("Meals", []):
        if meal.get("MealState") != 0:
            continue
        for food in meal.get("FoodMenu", []):
            for s in food.get("SelfMenu", []):
                pay = s["Price"] - s["Yarane"]
                row = (day["DayDate"], meal["MealName"], food["FoodName"].strip(), s)
                if pay <= 0:
                    zero.append(row)
                else:
                    normal.setdefault(s["SelfId"], row)

print("تعداد موردهایی با مبلغ پرداختی صفر یا کمتر:", len(zero))
for date, meal, food, s in zero[:6]:
    print()
    print(date, meal, "-", food)
    print(json.dumps(s, ensure_ascii=False))

print()
print("نمونه یک مورد عادی از هر سلف برای مقایسه:")
for self_id, (date, meal, food, s) in sorted(normal.items()):
    print(date, meal, "-", food, "|", json.dumps(s, ensure_ascii=False))