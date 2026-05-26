"""API URLs"""
from django.urls import path
from . import views

urlpatterns = [
    path('live-score/<int:pk>/', views.live_score_api, name='api_live_score'),
]
