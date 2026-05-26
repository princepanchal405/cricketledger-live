"""CricLedger - Django Admin Configuration"""
from django.contrib import admin
from .models import Player

@admin.register(Player)
class PlayerAdmin(admin.ModelAdmin):
    list_display = ['name', 'mobile', 'role', 'status', 'total_runs', 'total_wickets', 'total_matches']
    list_filter = ['role', 'status', 'batting_style']
    search_fields = ['name', 'mobile']
    readonly_fields = ['total_matches', 'total_runs', 'total_wickets', 'created_at', 'updated_at']
