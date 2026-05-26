from django.contrib import admin
from .models import Match, MatchPlayer, Innings, BattingScorecard, BowlingScorecard, BallByBall

@admin.register(Match)
class MatchAdmin(admin.ModelAdmin):
    list_display = ['__str__', 'match_date', 'status', 'winner', 'total_overs']
    list_filter = ['status', 'match_date']
    search_fields = ['team_a_name', 'team_b_name', 'location']

@admin.register(Innings)
class InningsAdmin(admin.ModelAdmin):
    list_display = ['match', 'innings_number', 'batting_team', 'total_runs', 'total_wickets', 'overs_display']

admin.site.register(MatchPlayer)
admin.site.register(BattingScorecard)
admin.site.register(BowlingScorecard)
admin.site.register(BallByBall)
