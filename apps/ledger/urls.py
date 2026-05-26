"""Ledger URLs"""
from django.urls import path
from . import views

urlpatterns = [
    path('', views.ledger_home, name='ledger_home'),
    path('history/', views.ledger_history, name='ledger_history'),
    path('week/<int:pk>/', views.ledger_week_detail, name='ledger_week_detail'),
    path('player/<int:player_id>/', views.player_ledger, name='player_ledger'),
    path('mark-paid/<int:entry_id>/', views.mark_paid, name='mark_paid'),
    path('reset/', views.reset_ledger, name='reset_ledger'),
]
