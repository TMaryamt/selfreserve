"""
test_schedule_api.py
تست API سلف‌ها، کیف پول و برنامه رزرو.
قبلش سرور را در ترمینال دیگر اجرا کن و در همین ترمینال SELF_USER و SELF_PASS را set کن.
اجرا: python test_schedule_api.py
"""

import os
import random

import requests

BASE = "http://127.0.0.1:8000/api"
n = random.randint(1000, 9999)

data = {
    "first_name": "Test", "last_name": "User",
    "username": "schtest%d" % n, "email": "schtest%d@example.com" % n,
    "phone_number": "0918000%d" % n,
    "password": "Strong-pass-98765", "confirm_password": "Strong-pass-98765",
}
r = requests.post(BASE + "/auth/register/", json=data)
headers = {"Authorization": "Token " + r.json()["token"]}

r = requests.get(BASE + "/self/selves/", headers=headers)
print("سلف‌ها:", r.status_code, "- تعداد:", len(r.json()))

print("برنامه اولیه:", requests.get(BASE + "/self/schedule/", headers=headers).json())

r = requests.put(BASE + "/self/schedule/", headers=headers, json={"is_active": True})
print("فعال کردن بدون اتصال به سلف:", r.status_code, r.json())

r = requests.post(BASE + "/self/profile/", headers=headers,
                  json={"self_username": os.environ["SELF_USER"], "self_password": os.environ["SELF_PASS"]})
print("اتصال به سلف:", r.status_code)

r = requests.get(BASE + "/self/wallet/", headers=headers)
print("موجودی:", r.status_code, r.json())

r = requests.put(BASE + "/self/schedule/", headers=headers, json={"is_active": True})
print("فعال کردن بدون وعده:", r.status_code, r.json())

body = {
    "is_active": True,
    "start_date": "1405/09/14",
    "end_date": "1405/10/30",
    "skipped_dates": ["1405/09/20", "1405/09/27"],
    "slots": [
        {"day_of_week": 0, "meal_id": 2, "self_id": 11},
        {"day_of_week": 2, "meal_id": 3, "self_id": 23},
        {"day_of_week": 4, "meal_id": 2, "self_id": None},
    ],
}
r = requests.put(BASE + "/self/schedule/", headers=headers, json=body)
print("ذخیره برنامه:", r.status_code)
d = r.json()
print(" فعال:", d["is_active"], "| بازه:", d["start_date"], "تا", d["end_date"])
print(" روزهای نمیخواهم:", d["skipped_dates"])
for s in d["slots"]:
    print("  روز", s["day_of_week"], "وعده", s["meal_id"], "سلف:", s["self_name"] or "(هر سلفی)")

r = requests.put(BASE + "/self/schedule/", headers=headers, json={"start_date": "1405/13/40"})
print("تاریخ نامعتبر:", r.status_code, r.json())

r = requests.put(BASE + "/self/schedule/", headers=headers, json={"is_active": False, "end_date": None})
print("خاموش کردن:", r.status_code, "| فعال:", r.json()["is_active"], "| تعداد وعده‌ها:", len(r.json()["slots"]))

print("حذف اتصال:", requests.delete(BASE + "/self/profile/", headers=headers).status_code)