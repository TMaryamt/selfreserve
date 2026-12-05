"""
probe_self.py
یک بررسی سریع از سایت سلف (فقط خواندن، چیزی را تغییر نمیدهد):
  1) جواب API موجودی کیف پول
  2) آیا navigation=1 منوی هفته بعد را میدهد؟
  3) فهرست سلف‌هایی که در منوها دیده میشوند

اجرا (در ریشه پروژه، بعد از set کردن SELF_USER و SELF_PASS):
    python probe_self.py
"""

import json
import os
import sys

# self_client.py به جنگو نیاز ندارد، پس مستقیم از پوشه reservations خوانده میشود
sys.path.insert(0, "reservations")
from self_client import SelfClient  # noqa: E402

username = os.environ.get("SELF_USER")
password = os.environ.get("SELF_PASS")
if not username or not password:
    raise SystemExit("اول SELF_USER و SELF_PASS را تنظیم کن")

client = SelfClient()
client.login(username, password)
print("ورود موفق بود")

# ---------- 1) موجودی ----------
print()
print("=== 1) جواب /api/v0/Credit ===")
try:
    print(json.dumps(client.api_get("/api/v0/Credit"), ensure_ascii=False, indent=2))
except Exception as error:
    print("خطا:", error)

# ---------- 2) هفته‌ها ----------
print()
print("=== 2) بررسی هفته بعد ===")
selves = {}
from collections import Counter  # noqa: E402


def show(label, params):
    """یک درخواست منو میفرستد و خلاصه‌اش را چاپ میکند."""
    try:
        menu = client.api_get("/api/v0/Reservation", params=params)
    except Exception as error:
        print("%s -> خطا: %s" % (label, error))
        return None

    dates = [day["DayDate"] for day in menu]
    states = Counter(
        meal.get("MealState") for day in menu for meal in day.get("Meals", [])
    )
    print("%s -> %d روز، از %s تا %s | وضعیت وعده‌ها (کد: تعداد): %s" % (
        label, len(menu), dates[0] if dates else "-", dates[-1] if dates else "-", dict(states)
    ))

    for day in menu:
        for meal in day.get("Meals", []):
            for food in meal.get("FoodMenu", []):
                for s in food.get("SelfMenu", []):
                    selves[s["SelfId"]] = s["SelfName"]
    return menu


current = show("هفته جاری (navigation=0)", {"lastdate": "", "navigation": 0})
show("navigation=1 بدون lastdate", {"lastdate": "", "navigation": 1})

if current:
    last_jalali = current[-1]["DayDate"]
    last_miladi = current[-1]["MiladiDayDate"]
    show("lastdate=%s navigation=1" % last_jalali, {"lastdate": last_jalali, "navigation": 1})
    show("lastdate=%s navigation=1" % last_miladi, {"lastdate": last_miladi, "navigation": 1})
    show("lastdate=%s navigation=1" % last_miladi[:10], {"lastdate": last_miladi[:10], "navigation": 1})

# ---------- 3) سلف‌ها ----------
print()
print("=== 3) سلف‌های دیده‌شده ===")
for self_id, name in sorted(selves.items()):
    print(self_id, name)