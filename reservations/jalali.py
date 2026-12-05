"""
reservations/jalali.py
تبدیل تاریخ شمسی (مثل "1405/09/10") به تاریخ میلادی و برعکس.
"""

import re

import jdatetime

_PATTERN = re.compile(r"^[0-9]{4}/[0-9]{2}/[0-9]{2}$")


def jalali_to_date(text):
    """رشته شمسی را به date میلادی تبدیل میکند. اگر نامعتبر باشد ValueError میدهد."""
    text = str(text).strip()
    if not _PATTERN.match(text):
        raise ValueError("فرمت تاریخ باید مثل 1405/09/10 باشد")
    year, month, day = (int(part) for part in text.split("/"))
    return jdatetime.date(year, month, day).togregorian()  # تاریخ غیرممکن ValueError میدهد


def date_to_jalali(value):
    """date میلادی را به رشته شمسی (مثل 1405/09/10) تبدیل میکند."""
    j = jdatetime.date.fromgregorian(date=value)
    return "%04d/%02d/%02d" % (j.year, j.month, j.day)


def site_day_of_week(value):
    """شماره روز هفته به روش سلف: 0 شنبه ... 6 جمعه."""
    # در پایتون دوشنبه 0 است و یکشنبه 6
    return (value.weekday() + 2) % 7