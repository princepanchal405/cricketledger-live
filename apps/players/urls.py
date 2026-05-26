"""Players URLs"""
from django.urls import path
from . import views

urlpatterns = [
    path('', views.player_list, name='player_list'),
    path('add/', views.player_add, name='player_add'),
    path('<int:pk>/', views.player_profile, name='player_profile'),
    path('<int:pk>/edit/', views.player_edit, name='player_edit'),
    path('<int:pk>/delete/', views.player_delete, name='player_delete'),
    path('rankings/', views.player_rankings, name='player_rankings'),
]
