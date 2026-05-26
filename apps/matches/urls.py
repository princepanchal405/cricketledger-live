"""Matches URLs"""
from django.urls import path
from . import views

urlpatterns = [
    path('', views.match_list, name='match_list'),
    path('create/', views.match_create, name='match_create'),
    path('<int:pk>/assign/', views.match_assign_players, name='match_assign_players'),
    path('<int:pk>/setup/', views.match_setup_innings, name='match_setup_innings'),
    path('<int:pk>/live/', views.match_live_score, name='match_live_score'),
    path('<int:pk>/add-ball/', views.add_ball, name='add_ball'),
    path('<int:pk>/change-bowler/', views.change_bowler, name='change_bowler'),
    path('<int:pk>/new-batsman/', views.new_batsman, name='new_batsman'),
    path('<int:pk>/innings-break/', views.innings_break, name='innings_break'),
    path('<int:pk>/start-2nd-innings/', views.start_second_innings, name='start_second_innings'),
    path('<int:pk>/scorecard/', views.match_scorecard, name='match_scorecard'),
    path('<int:pk>/score-api/', views.get_live_score, name='get_live_score'),
    path('<int:pk>/set-mom/', views.set_man_of_match, name='set_man_of_match'),
]
