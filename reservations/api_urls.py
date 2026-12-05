from django.urls import path

from . import api_views

urlpatterns = [
    path("profile/", api_views.SelfProfileView.as_view()),
    path("selves/", api_views.SelvesView.as_view()),
    path("wallet/", api_views.WalletView.as_view()),
    path("menu/", api_views.MenuView.as_view()),
    path("foods/", api_views.FoodsView.as_view()),
    path("preferences/", api_views.PreferencesView.as_view()),
    path("schedule/", api_views.ScheduleView.as_view()),
    path("estimate/", api_views.EstimateView.as_view()),
    path("reservations/", api_views.ReservationsView.as_view()),
    path("auto-log/", api_views.AutoLogView.as_view()),
    path("reserve/", api_views.ReserveView.as_view()),
    path("cancel/", api_views.CancelView.as_view()),
]