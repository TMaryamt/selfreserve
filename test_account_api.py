"""
test_account_api.py
تست API ویرایش حساب و تغییر رمز.
قبلش سرور را در ترمینال دیگر اجرا کن (python manage.py runserver).
اجرا: python test_account_api.py
"""

import random

import requests

BASE = "http://127.0.0.1:8000/api/auth"
n = random.randint(1000, 9999)
OLD = "Old-strong-pass-111"
NEW = "New-strong-pass-222"


def register(tag, phone):
    body = {
        "first_name": "Test", "last_name": "User",
        "username": "acc%s%d" % (tag, n), "email": "acc%s%d@example.com" % (tag, n),
        "phone_number": phone, "password": OLD, "confirm_password": OLD,
    }
    r = requests.post(BASE + "/register/", json=body)
    return body, r.json()["token"]


a, token_a = register("a", "0920%d" % n)
b, token_b = register("b", "0921%d" % n)
h = {"Authorization": "Token " + token_a}

r = requests.patch(BASE + "/account/", headers=h, json={"first_name": "مریم", "email": "Changed%d@Example.com" % n})
print("ویرایش:", r.status_code, "| نام:", r.json()["first_name"], "| ایمیل:", r.json()["email"])
print("ایمیل خودم دوباره:", requests.patch(BASE + "/account/", headers=h, json={"email": "changed%d@example.com" % n}).status_code)
print("ایمیل دیگری:", requests.patch(BASE + "/account/", headers=h, json={"email": b["email"]}).json())
print("شماره دیگری:", requests.patch(BASE + "/account/", headers=h, json={"phone_number": b["phone_number"]}).json())

cp = lambda body: requests.post(BASE + "/change-password/", headers=h, json=body)
print("رمز فعلی اشتباه:", cp({"old_password": "bad", "new_password": NEW, "confirm_password": NEW}).json())
print("رمز ضعیف:", cp({"old_password": OLD, "new_password": "12345678", "confirm_password": "12345678"}).json())
print("رمزهای متفاوت:", cp({"old_password": OLD, "new_password": NEW, "confirm_password": "x"}).json())

r = cp({"old_password": OLD, "new_password": NEW, "confirm_password": NEW})
print("تغییر رمز:", r.status_code, r.json()["detail"])
new_token = r.json()["token"]

print("توکن قبلی:", requests.get(BASE + "/me/", headers=h).status_code)
print("توکن جدید:", requests.get(BASE + "/me/", headers={"Authorization": "Token " + new_token}).status_code)
print("ورود با رمز قدیمی:", requests.post(BASE + "/login/", json={"username": a["username"], "password": OLD}).status_code)
print("ورود با رمز جدید:", requests.post(BASE + "/login/", json={"username": a["username"], "password": NEW}).status_code)