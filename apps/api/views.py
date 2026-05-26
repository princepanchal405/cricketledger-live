"""API Views"""
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from apps.matches.models import Match, BattingScorecard, BowlingScorecard, BallByBall


@login_required
def live_score_api(request, pk):
    try:
        match = Match.objects.get(pk=pk)
    except Match.DoesNotExist:
        return JsonResponse({'error': 'Match not found'}, status=404)
    
    innings = match.innings.filter(is_completed=False).first()
    if not innings:
        return JsonResponse({'status': match.status, 'complete': True})
    
    data = {
        'status': match.status,
        'innings': innings.innings_number,
        'runs': innings.total_runs,
        'wickets': innings.total_wickets,
        'overs': innings.overs_display,
        'run_rate': innings.run_rate,
        'target': innings.target,
        'required_run_rate': innings.required_run_rate,
    }
    return JsonResponse(data)
