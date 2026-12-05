"""
reservations/management/commands/auto_reserve.py

اجرا:
    python manage.py auto_reserve --dry-run          (فقط نشان میدهد چه چیزی رزرو میشد)
    python manage.py auto_reserve                    (رزرو واقعی برای همه کاربرهای فعال)
    python manage.py auto_reserve --user maryam      (فقط یک کاربر)
    python manage.py auto_reserve --max 1            (حداکثر یک رزرو موفق برای هر کاربر؛ برای تست امن)
"""

import requests
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from reservations.autoreserve import run_for_user
from reservations.models import ReservationSchedule
from reservations.self_client import SelfError
from reservations.services import get_logged_in_client


class Command(BaseCommand):
    help = "رزرو خودکار غذا برای کاربرهایی که برنامه رزرو فعال دارند"

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="چیزی رزرو نکن، فقط نشان بده")
        parser.add_argument("--user", help="فقط برای این نام کاربری")
        parser.add_argument(
            "--max", type=int, dest="max_reservations",
            help="حداکثر تعداد رزرو موفق برای هر کاربر (برای تست امن)",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]

        schedules = ReservationSchedule.objects.filter(is_active=True).select_related("user")
        if options["user"]:
            schedules = schedules.filter(user__username=options["user"])

        if not schedules:
            self.stdout.write("کاربری با رزرو خودکار فعال پیدا نشد")
            return

        for schedule in schedules:
            user = schedule.user
            self.stdout.write("--- %s ---" % user.username)
            try:
                client = get_logged_in_client(user)
                results = run_for_user(
                    user, client, dry_run=dry_run, max_reservations=options["max_reservations"]
                )
            except (SelfError, requests.RequestException, ValueError) as error:
                # مشکل یک کاربر نباید جلوی بقیه را بگیرد
                self.stdout.write("  خطا: %s" % error)
                continue

            if not results:
                self.stdout.write("  وعده‌ای برای رزرو پیدا نشد (یا همه از قبل رزرو دارند)")
            for r in results:
                price = "" if r["price"] is None else "%d ریال" % r["price"]
                self.stdout.write("  %s %s %s: %s | %s | %s | %s | %s" % (
                    r["date"], r["day_title"], r["meal_name"], r["status"],
                    r["food_name"] or "-", r["self_name"] or "-", price or "-", r["message"],
                ))