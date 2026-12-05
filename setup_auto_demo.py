"""
setup_auto_demo.py
یک کاربر آزمایشی (autodemo) میسازد، به سلف وصلش میکند و ترجیحات و برنامه رزرو و رزرو خودکار فعال را برایش میگذارد.
هنوز چیزی در سلف رزرو نمیشود! فقط آماده میکند تا بعد با دستور auto_reserve امتحان کنیم.

قبلش سرور را در ترمینال دیگر اجرا کن و در همین ترمینال SELF_USER و SELF_PASS را set کن.
اجرا: python setup_auto_demo.py
"""

import os

import requests

BASE = "http://127.0.0.1:8000/api"

user = {
    "first_name": "Auto", "last_name": "Demo",
    "username": "autodemo", "email": "autodemo@example.com",
    "phone_number": "09100000001",
    "password": "Strong-pass-98765", "confirm_password": "Strong-pass-98765",
}

r = requests.post(BASE + "/auth/register/", json=user)
if r.status_code != 201:
    # از قبل ساخته شده؛ وارد میشویم
    r = requests.post(BASE + "/auth/login/", json={"username": user["username"], "password": user["password"]})
token = r.json()["token"]
headers = {"Authorization": "Token " + token}
print("کاربر autodemo آماده است")

r = requests.post(BASE + "/self/profile/", headers=headers,
                  json={"self_username": os.environ["SELF_USER"], "self_password": os.environ["SELF_PASS"]})
print("اتصال به سلف:", r.status_code)

# منوی این هفته و هفته بعد را میگیریم تا فهرست غذاها و قیمت‌ها پر شود
for week in (0, 1):
    r = requests.get(BASE + "/self/menu/", headers=headers, params={"week": week})
    print("منوی هفته %d:" % week, r.status_code, "- وعده‌های قابل رزرو:", len(r.json()))

foods = requests.get(BASE + "/self/foods/", headers=headers).json()
ids = [f["food_id"] for f in foods]
print("تعداد غذاها:", len(foods))

r = requests.put(BASE + "/self/preferences/", headers=headers,
                 json={"priorities": ids[:3], "disliked": [], "fallback": "any_available"})
print("ترجیحات:", r.status_code, [p["name"] for p in r.json()["priorities"]])

# شنبه تا چهارشنبه ناهار (هر سلف) و یکشنبه شام
slots = [{"day_of_week": d, "meal_id": 2, "self_id": None} for d in range(0, 5)]
slots.append({"day_of_week": 1, "meal_id": 3, "self_id": None})
r = requests.put(BASE + "/self/schedule/", headers=headers,
                 json={"is_active": True, "start_date": None, "end_date": None, "skipped_dates": [], "slots": slots})
print("برنامه رزرو:", r.status_code, "| فعال:", r.json().get("is_active"), "| تعداد وعده‌ها:", len(r.json().get("slots", [])))
print()
print("آماده شد. هنوز چیزی رزرو نشده است.")