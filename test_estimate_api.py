"""
test_estimate_api.py
تست API برآورد هزینه.
قبلش سرور را در ترمینال دیگر اجرا کن و در همین ترمینال SELF_USER و SELF_PASS را set کن.
اجرا: python test_estimate_api.py
"""

import os
import random
from collections import Counter

import requests

BASE = "http://127.0.0.1:8000/api"
n = random.randint(1000, 9999)

data = {
    "first_name": "Test", "last_name": "User",
    "username": "esttest%d" % n, "email": "esttest%d@example.com" % n,
    "phone_number": "0919000%d" % n,
    "password": "Strong-pass-98765", "confirm_password": "Strong-pass-98765",
}
r = requests.post(BASE + "/auth/register/", json=data)
headers = {"Authorization": "Token " + r.json()["token"]}

r = requests.post(BASE + "/self/profile/", headers=headers,
                  json={"self_username": os.environ["SELF_USER"], "self_password": os.environ["SELF_PASS"]})
print("اتصال به سلف:", r.status_code)

# منو را میگیریم تا فهرست غذاها و قیمت‌ها پر شود
requests.get(BASE + "/self/menu/", headers=headers)
foods = requests.get(BASE + "/self/foods/", headers=headers).json()
print("تعداد غذاها:", len(foods))

r = requests.get(BASE + "/self/estimate/", headers=headers)
print("برآورد بدون برنامه:", r.status_code, "- مجموع:", r.json()["estimated_total"], "- تعداد رزرو:", r.json()["reservations_count"])

# اولویت: سه غذای اول؛ برنامه: شنبه ناهار، یکشنبه شام، سه‌شنبه ناهار (هر سلف) و پنج‌شنبه ناهار (کوثر)
ids = [f["food_id"] for f in foods]
requests.put(BASE + "/self/preferences/", headers=headers, json={"priorities": ids[:3]})
r = requests.put(BASE + "/self/schedule/", headers=headers, json={"slots": [
    {"day_of_week": 0, "meal_id": 2, "self_id": None},
    {"day_of_week": 1, "meal_id": 3, "self_id": None},
    {"day_of_week": 3, "meal_id": 2, "self_id": None},
    {"day_of_week": 5, "meal_id": 2, "self_id": 11},
]})
print("ذخیره برنامه:", r.status_code)

r = requests.get(BASE + "/self/estimate/", headers=headers)
print("برآورد:", r.status_code)
e = r.json()
print(" بازه:", e["from_date"], "تا", e["to_date"])
print(" موجودی:", e["balance"], "| مجموع برآورد:", e["estimated_total"])
print(" کافی است؟", e["is_enough"], "| کمبود:", e["shortfall"])
print(" تعداد رزرو:", e["reservations_count"], "| بدون قیمت:", e["unestimated_count"])
print(" مبنای مبلغ‌ها:", dict(Counter(i["basis"] for i in e["items"])))
for item in e["items"][:4]:
    print("  ", item["date"], item["day_title"], "وعده", item["meal_id"], "-", item["price"], "-", item["basis"], "-", item["food_name"])

print("حذف اتصال:", requests.delete(BASE + "/self/profile/", headers=headers).status_code)