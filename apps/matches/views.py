"""
CricLedger - Match Views  (Final Production Version)
=====================================================
Covers: match creation, player assignment, innings setup,
live ball-by-ball scoring (AJAX), innings break, 2nd innings,
match result, and full scorecard.

Scoring rules implemented
--------------------------
- Wide  : not a legal delivery (total_balls NOT incremented)
          1 extra run added; no ball-faced for batsman
- No Ball: not a legal delivery (total_balls NOT incremented)
           1 extra run added; 1 ball faced by batsman; runs off bat credited
- Bye / Leg-Bye : legal delivery; runs credited to innings but NOT to batsman
- Bowled/Caught/LBW/Stumped/Hit-Wicket : wicket credited to bowler
- Run Out : wicket NOT credited to bowler
- Strike rotation : on odd runs off bat (or odd bye/leg-bye runs) after a
                    legal delivery when no wicket falls
- End-of-over    : at the end of every legal 6-ball over, non-striker
                   becomes striker (rotation for the new over)
                   This is handled INSIDE add_ball so change_bowler
                   does NOT rotate strike again.
- Maiden         : over in which bowler concedes 0 runs (bat + extras)
- All-out        : wickets == (squad_size - 1), capped at 10
- Target chased  : 2nd innings team passes or equals target
"""
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.db import transaction
from django.db.models import Sum
import json
import datetime

from .models import Match, MatchPlayer, Innings, BattingScorecard, BowlingScorecard, BallByBall
from apps.players.models import Player


# ─────────────────────────────────────────────────────────────────────────────
# MATCH LIST / CREATE
# ─────────────────────────────────────────────────────────────────────────────

@login_required
def match_list(request):
    status_filter = request.GET.get('status', '')
    matches = Match.objects.all()
    if status_filter:
        matches = matches.filter(status=status_filter)
    return render(request, 'matches/list.html', {
        'matches': matches,
        'status_filter': status_filter,
        'status_choices': Match.STATUS_CHOICES,
    })


@login_required
def match_create(request):
    if request.method == 'POST':
        try:
            toss_winner   = request.POST.get('toss_winner', '')
            toss_decision = request.POST.get('toss_decision', 'BAT')
            team_a        = request.POST['team_a_name']
            team_b        = request.POST['team_b_name']

            if toss_winner and toss_decision == 'BAT':
                batting_first = toss_winner
            elif toss_winner:
                batting_first = team_b if toss_winner == team_a else team_a
            else:
                batting_first = team_a

            match = Match.objects.create(
                match_date    = request.POST['match_date'],
                location      = request.POST['location'],
                total_overs   = int(request.POST['total_overs']),
                team_a_name   = team_a,
                team_b_name   = team_b,
                toss_winner   = toss_winner,
                toss_decision = toss_decision,
                batting_first = batting_first,
            )
            messages.success(request, 'Match created! Now assign players.')
            return redirect('match_assign_players', pk=match.pk)
        except Exception as e:
            messages.error(request, f'Error: {e}')

    return render(request, 'matches/create.html', {
        'over_choices': [5, 6, 7, 8, 10, 12, 15, 20],
    })


# ─────────────────────────────────────────────────────────────────────────────
# PLAYER ASSIGNMENT
# ─────────────────────────────────────────────────────────────────────────────

@login_required
def match_assign_players(request, pk):
    match       = get_object_or_404(Match, pk=pk)
    all_players = Player.objects.filter(status='ACTIVE').order_by('name')

    if request.method == 'POST':
        team_a_players = request.POST.getlist('team_a_players')
        team_b_players = request.POST.getlist('team_b_players')

        if len(team_a_players) < 2 or len(team_b_players) < 2:
            messages.error(request, 'Each team needs at least 2 players.')
            return render(request, 'matches/assign_players.html',
                          {'match': match, 'all_players': all_players})

        captain_a = request.POST.get('captain_a')
        captain_b = request.POST.get('captain_b')
        wk_a      = request.POST.get('wk_a')
        wk_b      = request.POST.get('wk_b')

        with transaction.atomic():
            MatchPlayer.objects.filter(match=match).delete()
            for pos, pid in enumerate(team_a_players, 1):
                MatchPlayer.objects.create(
                    match=match, player_id=pid, team='A',
                    is_captain=(str(pid) == str(captain_a)),
                    is_wicket_keeper=(str(pid) == str(wk_a)),
                    batting_position=pos,
                )
            for pos, pid in enumerate(team_b_players, 1):
                MatchPlayer.objects.create(
                    match=match, player_id=pid, team='B',
                    is_captain=(str(pid) == str(captain_b)),
                    is_wicket_keeper=(str(pid) == str(wk_b)),
                    batting_position=pos,
                )
            match.status = 'LIVE'
            match.save()

        messages.success(request, 'Players assigned!')
        return redirect('match_setup_innings', pk=pk)

    return render(request, 'matches/assign_players.html',
                  {'match': match, 'all_players': all_players})


# ─────────────────────────────────────────────────────────────────────────────
# INNINGS SETUP  (openers + first bowler)
# ─────────────────────────────────────────────────────────────────────────────

@login_required
def match_setup_innings(request, pk):
    match    = get_object_or_404(Match, pk=pk)
    bat_name = match.batting_first
    bat_key  = 'A' if bat_name == match.team_a_name else 'B'
    bowl_key = 'B' if bat_key == 'A' else 'A'
    bowl_name = match.team_b_name if bat_key == 'A' else match.team_a_name

    batting_players = MatchPlayer.objects.filter(match=match, team=bat_key ).select_related('player')
    bowling_players = MatchPlayer.objects.filter(match=match, team=bowl_key).select_related('player')

    if request.method == 'POST':
        opener1_id = request.POST.get('opener1')
        opener2_id = request.POST.get('opener2')
        bowler_id  = request.POST.get('first_bowler')

        if not opener1_id or not opener2_id or not bowler_id:
            messages.error(request, 'Select both openers and first bowler.')
        elif opener1_id == opener2_id:
            messages.error(request, 'Opener 1 and Opener 2 must be different.')
        else:
            with transaction.atomic():
                inn = Innings.objects.create(
                    match=match, innings_number=1,
                    batting_team=bat_name, bowling_team=bowl_name,
                    current_striker_id=opener1_id,
                    current_non_striker_id=opener2_id,
                    current_bowler_id=bowler_id,
                )
                for i, mp in enumerate(batting_players.order_by('batting_position'), 1):
                    BattingScorecard.objects.create(
                        innings=inn, player=mp.player, batting_position=i,
                        is_currently_batting=str(mp.player_id) in [opener1_id, opener2_id],
                        has_batted=str(mp.player_id) in [opener1_id, opener2_id],
                    )
                BowlingScorecard.objects.create(
                    innings=inn, player_id=bowler_id, is_current_bowler=True)
            return redirect('match_live_score', pk=pk)

    return render(request, 'matches/setup_innings.html', {
        'match': match, 'batting_players': batting_players,
        'bowling_players': bowling_players, 'innings_number': 1,
    })


# ─────────────────────────────────────────────────────────────────────────────
# LIVE SCORE  (page render)
# ─────────────────────────────────────────────────────────────────────────────

@login_required
def match_live_score(request, pk):
    match = get_object_or_404(Match, pk=pk)

    if match.status not in ['LIVE', 'INNINGS_BREAK']:
        return redirect('match_scorecard', pk=pk)

    current_innings = match.innings.filter(is_completed=False).first()

    if not current_innings:
        if match.status == 'INNINGS_BREAK':
            return redirect('innings_break', pk=pk)
        if match.innings.filter(innings_number=1).exists():
            return redirect('match_scorecard', pk=pk)
        return redirect('match_setup_innings', pk=pk)

    # Current batsman scorecards
    striker_card = BattingScorecard.objects.filter(
        innings=current_innings, player=current_innings.current_striker).first()
    non_striker_card = BattingScorecard.objects.filter(
        innings=current_innings, player=current_innings.current_non_striker).first()
    bowler_card = BowlingScorecard.objects.filter(
        innings=current_innings, player=current_innings.current_bowler).first()

    # Balls bowled in the current (incomplete) over
    cur_over_num      = current_innings.total_balls // 6
    current_over_balls = BallByBall.objects.filter(
        innings=current_innings, over_number=cur_over_num).order_by('ball_number')

    # Team keys
    bat_key  = 'A' if current_innings.batting_team == match.team_a_name else 'B'
    bowl_key = 'B' if bat_key == 'A' else 'A'

    bowling_team_players = MatchPlayer.objects.filter(
        match=match, team=bowl_key).select_related('player')

    # Available next batsmen: not out, not at crease, not yet batted
    at_crease = [x for x in [
        current_innings.current_striker_id,
        current_innings.current_non_striker_id] if x]
    available_batsmen = BattingScorecard.objects.filter(
        innings=current_innings,
        dismissal_type='NOT_OUT',
        is_currently_batting=False,
        has_batted=False,
    ).exclude(player_id__in=at_crease).select_related('player')

    # Recent commentary (latest first)
    recent_balls = BallByBall.objects.filter(
        innings=current_innings).order_by('-over_number', '-ball_number')[:10]

    # Chase stats
    max_balls       = match.total_overs * 6
    balls_remaining = max(max_balls - current_innings.total_balls, 0)
    need_runs       = max(current_innings.target - current_innings.total_runs, 0) if current_innings.target else 0

    # Fall of wickets
    fow_list = _get_fall_of_wickets(current_innings)

    return render(request, 'matches/live_score.html', {
        'match': match,
        'innings': current_innings,
        'striker_card': striker_card,
        'non_striker_card': non_striker_card,
        'bowler_card': bowler_card,
        'current_over_balls': current_over_balls,
        'bowling_team_players': bowling_team_players,
        'available_batsmen': available_batsmen,
        'recent_balls': recent_balls,
        'balls_remaining': balls_remaining,
        'need_runs': need_runs,
        'fow_list': fow_list,
    })


def _get_fall_of_wickets(innings):
    """Return list of (wicket_number, score, batsman) for display."""
    dismissed = BattingScorecard.objects.filter(
        innings=innings
    ).exclude(dismissal_type='NOT_OUT').select_related('player').order_by('batting_position')
    result = []
    for i, card in enumerate(dismissed, 1):
        result.append({
            'number': i,
            'batsman': card.player.name,
            'runs': card.runs,
            'dismissal': card.dismissal_display,
        })
    return result


# ─────────────────────────────────────────────────────────────────────────────
# ADD BALL  (core scoring engine — AJAX POST)
# ─────────────────────────────────────────────────────────────────────────────

@login_required
@require_POST
def add_ball(request, pk):
    """
    Add a single delivery to the active innings.
    Returns JSON with updated score, over display, run rates, flags.
    """
    match = get_object_or_404(Match, pk=pk)

    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, Exception):
        return JsonResponse({'error': 'Invalid JSON'}, status=400)

    innings = match.innings.filter(is_completed=False).first()
    if not innings:
        return JsonResponse({'error': 'No active innings'}, status=400)

    # ── Parse inputs ──────────────────────────────────────────────────────────
    runs_off_bat  = max(0, int(data.get('runs',        0)))
    extra_type    = data.get('extra_type',  'NONE')
    extra_runs    = max(0, int(data.get('extra_runs',  0)))
    wicket_type   = data.get('wicket_type', 'NONE')
    fielder_id    = data.get('fielder_id')  or None

    # Enforce minimum extra runs
    if extra_type == 'WIDE'    and extra_runs == 0: extra_runs = 1
    if extra_type == 'NO_BALL' and extra_runs == 0: extra_runs = 1

    # Legal delivery = counted toward overs (wide & no-ball are NOT legal)
    is_legal = extra_type not in ['WIDE', 'NO_BALL']

    # Current over/ball position (before incrementing)
    over_number  = innings.total_balls // 6
    ball_in_over = (innings.total_balls % 6) + 1

    with transaction.atomic():
        # ─ 1. Persist BallByBall record ──────────────────────────────────────
        ball = BallByBall(
            innings=innings,
            over_number=over_number,
            ball_number=ball_in_over,
            bowler=innings.current_bowler,
            batsman=innings.current_striker,
            non_striker=innings.current_non_striker,
            runs_off_bat=runs_off_bat,
            extra_type=extra_type,
            extra_runs=extra_runs,
            wicket_type=wicket_type,
            is_legal_delivery=is_legal,
        )
        if wicket_type != 'NONE':
            ball.wicket_player = innings.current_striker
        if fielder_id:
            ball.fielder_id = int(fielder_id)

        # ─ 2. Update innings totals ───────────────────────────────────────────
        innings.total_runs += runs_off_bat + extra_runs
        if is_legal:
            innings.total_balls += 1

        # Extras breakdown
        if   extra_type == 'WIDE'    : innings.extras_wides    += extra_runs
        elif extra_type == 'NO_BALL' : innings.extras_no_balls += 1
        elif extra_type == 'BYE'     : innings.extras_byes     += extra_runs
        elif extra_type == 'LEG_BYE' : innings.extras_leg_byes += extra_runs

        # ─ 3. Batting scorecard ───────────────────────────────────────────────
        striker_card = BattingScorecard.objects.select_for_update().filter(
            innings=innings, player=innings.current_striker).first()

        if striker_card:
            # Runs credited: not on bye/leg-bye/wide
            if extra_type not in ['BYE', 'LEG_BYE', 'WIDE']:
                striker_card.runs += runs_off_bat
            # Balls faced: legal delivery OR no-ball
            if is_legal or extra_type == 'NO_BALL':
                striker_card.balls_faced += 1
            # Boundaries
            if runs_off_bat == 4 and extra_type not in ['BYE', 'LEG_BYE', 'WIDE']:
                striker_card.fours += 1
            elif runs_off_bat == 6 and extra_type not in ['BYE', 'LEG_BYE', 'WIDE']:
                striker_card.sixes += 1
            # Dismissal
            if wicket_type != 'NONE':
                innings.total_wickets       += 1
                striker_card.dismissal_type  = wicket_type
                striker_card.is_currently_batting = False
                if wicket_type in ['BOWLED', 'CAUGHT', 'LBW', 'STUMPED', 'HIT_WICKET']:
                    striker_card.bowler = innings.current_bowler
                if fielder_id:
                    striker_card.fielder_id = int(fielder_id)
            striker_card.save()

        # ─ 4. Bowling scorecard ───────────────────────────────────────────────
        bowler_card = BowlingScorecard.objects.select_for_update().filter(
            innings=innings, player=innings.current_bowler).first()

        if bowler_card:
            # Runs charged to bowler (not byes/leg-byes)
            if extra_type not in ['BYE', 'LEG_BYE']:
                bowler_card.runs_given += runs_off_bat + extra_runs
            if extra_type == 'WIDE'   : bowler_card.wides    += 1
            if extra_type == 'NO_BALL': bowler_card.no_balls += 1
            # Wicket (not run-out)
            if wicket_type not in ['NONE', 'RUN_OUT']:
                bowler_card.wickets += 1
            # Ball count + over completion
            if is_legal:
                bowler_card.balls_in_current_over += 1
                if bowler_card.balls_in_current_over == 6:
                    bowler_card.overs_bowled += 1
                    bowler_card.balls_in_current_over = 0
                    # Maiden: 0 runs in this over (bat+extras from all balls of this over)
                    over_agg = BallByBall.objects.filter(
                        innings=innings,
                        over_number=over_number,
                    ).aggregate(
                        bat=Sum('runs_off_bat'),
                        ext=Sum('extra_runs'),
                    )
                    if (over_agg['bat'] or 0) + (over_agg['ext'] or 0) == 0:
                        bowler_card.maidens += 1
            bowler_card.save()

        # ─ 5. Strike rotation ─────────────────────────────────────────────────
        # Rotate on odd runs (bat or bye/leg-bye) on legal deliveries, no wicket
        if wicket_type == 'NONE' and extra_type != 'WIDE':
            rotation_runs = runs_off_bat if extra_type not in ['BYE', 'LEG_BYE'] else extra_runs
            if rotation_runs % 2 == 1:
                innings.current_striker, innings.current_non_striker = (
                    innings.current_non_striker, innings.current_striker)

        # ─ 6. End-of-over: rotate so non-striker faces next over ─────────────
        over_just_finished = (
            is_legal
            and innings.total_balls > 0
            and innings.total_balls % 6 == 0
        )
        if over_just_finished and wicket_type == 'NONE':
            # No wicket: rotate so non-striker becomes striker for next over
            innings.current_striker, innings.current_non_striker = (
                innings.current_non_striker, innings.current_striker)
        # If wicket falls on last ball of over, new batsman will come as striker
        # and change_bowler will NOT rotate again.

        # ─ 7. Save ball with running totals ───────────────────────────────────
        ball.runs_after_ball    = innings.total_runs
        ball.wickets_after_ball = innings.total_wickets
        ball.save()
        innings.save()

        # ─ 8. Check innings completion ────────────────────────────────────────
        max_balls   = match.total_overs * 6
        bat_key     = 'A' if innings.batting_team == match.team_a_name else 'B'
        squad_size  = MatchPlayer.objects.filter(match=match, team=bat_key).count()
        max_wickets = min(squad_size - 1, 10)
        all_out     = innings.total_wickets >= max_wickets
        overs_done  = innings.total_balls >= max_balls
        target_chased = (
            innings.innings_number == 2
            and innings.target > 0
            and innings.total_runs >= innings.target
        )
        innings_over = all_out or overs_done or target_chased

        # Build response
        max_b       = match.total_overs * 6
        need_runs   = max(innings.target - innings.total_runs, 0) if innings.target else 0
        balls_left  = max(max_b - innings.total_balls, 0)

        response = {
            'success':           True,
            'runs_after':        innings.total_runs,
            'wickets_after':     innings.total_wickets,
            'overs':             innings.overs_display,
            'run_rate':          innings.run_rate,
            'required_run_rate': innings.required_run_rate,
            'need_runs':         need_runs,
            'balls_remaining':   balls_left,
            'innings_over':      innings_over,
            'over_complete':     over_just_finished and not innings_over,
            'wicket':            wicket_type != 'NONE',
            'commentary':        ball.commentary,
            'target_chased':     target_chased,
            'all_out':           all_out,
        }

        if innings_over:
            _handle_innings_complete(match, innings)
            if innings.innings_number == 1:
                response['redirect'] = f'/matches/{pk}/innings-break/'
            else:
                response['redirect'] = f'/matches/{pk}/scorecard/'

        return JsonResponse(response)


# ─────────────────────────────────────────────────────────────────────────────
# CHANGE BOWLER
# ─────────────────────────────────────────────────────────────────────────────

@login_required
@require_POST
def change_bowler(request, pk):
    """Set new bowler for the next over. Called after over completes."""
    match = get_object_or_404(Match, pk=pk)
    innings = match.innings.filter(is_completed=False).first()
    if not innings:
        return JsonResponse({'error': 'No active innings'}, status=400)

    try:
        data = json.loads(request.body)
    except Exception:
        data = {}

    new_bowler_id = data.get('bowler_id')
    if not new_bowler_id:
        return JsonResponse({'error': 'No bowler selected'}, status=400)

    with transaction.atomic():
        # Deactivate previous current bowler flag
        BowlingScorecard.objects.filter(
            innings=innings, is_current_bowler=True).update(is_current_bowler=False)

        # Get or create scorecard for new bowler
        bowl_card, _ = BowlingScorecard.objects.get_or_create(
            innings=innings, player_id=new_bowler_id,
            defaults={'is_current_bowler': True}
        )
        bowl_card.is_current_bowler = True
        bowl_card.save()

        # Update innings current bowler
        # NOTE: strike rotation was already done in add_ball at end of over.
        innings.current_bowler_id = new_bowler_id
        innings.save()

    # Return updated bowling team list for UI refresh
    bowl_key = 'B' if innings.batting_team == match.team_a_name else 'A'
    bps = list(MatchPlayer.objects.filter(match=match, team=bowl_key)
               .select_related('player').values('player__id', 'player__name'))

    return JsonResponse({
        'success': True,
        'new_bowler_name': bowl_card.player.name,
        'bowling_players': [
            {'id': p['player__id'], 'name': p['player__name']}
            for p in bps if str(p['player__id']) != str(new_bowler_id)
        ],
    })


# ─────────────────────────────────────────────────────────────────────────────
# NEW BATSMAN
# ─────────────────────────────────────────────────────────────────────────────

@login_required
@require_POST
def new_batsman(request, pk):
    """Bring in next batsman after a wicket falls."""
    match = get_object_or_404(Match, pk=pk)
    innings = match.innings.filter(is_completed=False).first()
    if not innings:
        return JsonResponse({'error': 'No active innings'}, status=400)

    try:
        data = json.loads(request.body)
    except Exception:
        data = {}

    batsman_id = data.get('batsman_id')
    if not batsman_id:
        return JsonResponse({'error': 'No batsman selected'}, status=400)

    bat_card = get_object_or_404(
        BattingScorecard, innings=innings, player_id=batsman_id)
    bat_card.is_currently_batting = True
    bat_card.has_batted           = True
    bat_card.save()

    innings.current_striker_id = batsman_id
    innings.save()

    # Return remaining available batsmen (for UI dropdown refresh)
    at_crease = [x for x in [innings.current_striker_id, innings.current_non_striker_id] if x]
    remaining = list(
        BattingScorecard.objects.filter(
            innings=innings,
            dismissal_type='NOT_OUT',
            is_currently_batting=False,
            has_batted=False,
        ).exclude(player_id__in=at_crease)
        .select_related('player')
        .values('player__id', 'player__name')
    )

    return JsonResponse({
        'success':           True,
        'batsman':           bat_card.player.name,
        'batsman_id':        bat_card.player.id,
        'remaining_batsmen': [{'id': r['player__id'], 'name': r['player__name']} for r in remaining],
    })


# ─────────────────────────────────────────────────────────────────────────────
# INNINGS BREAK  (page + 2nd innings setup form)
# ─────────────────────────────────────────────────────────────────────────────

@login_required
def innings_break(request, pk):
    match   = get_object_or_404(Match, pk=pk)
    inn1    = get_object_or_404(Innings, match=match, innings_number=1)

    bat_name  = match.team_b_name if inn1.batting_team == match.team_a_name else match.team_a_name
    bowl_name = inn1.batting_team
    bat_key   = 'B' if bat_name == match.team_b_name else 'A'
    bowl_key  = 'A' if bat_key == 'B' else 'B'

    batting_players = MatchPlayer.objects.filter(match=match, team=bat_key ).select_related('player')
    bowling_players = MatchPlayer.objects.filter(match=match, team=bowl_key).select_related('player')

    return render(request, 'matches/innings_break.html', {
        'match':           match,
        'innings1':        inn1,
        'batting_team':    bat_name,
        'bowling_team':    bowl_name,
        'target':          inn1.total_runs + 1,
        'batting_players': batting_players,
        'bowling_players': bowling_players,
    })


@login_required
@require_POST
def start_second_innings(request, pk):
    match = get_object_or_404(Match, pk=pk)
    if match.status != 'INNINGS_BREAK':
        return redirect('match_live_score', pk=pk)

    inn1       = get_object_or_404(Innings, match=match, innings_number=1)
    bat_name   = match.team_b_name if inn1.batting_team == match.team_a_name else match.team_a_name
    bowl_name  = inn1.batting_team
    bat_key    = 'B' if bat_name == match.team_b_name else 'A'

    opener1_id = request.POST.get('opener1')
    opener2_id = request.POST.get('opener2')
    bowler_id  = request.POST.get('first_bowler')

    if not opener1_id or not opener2_id or not bowler_id:
        messages.error(request, 'Please select openers and bowler.')
        return redirect('innings_break', pk=pk)
    if opener1_id == opener2_id:
        messages.error(request, 'Opener 1 and Opener 2 must be different.')
        return redirect('innings_break', pk=pk)

    with transaction.atomic():
        target = inn1.total_runs + 1
        inn2   = Innings.objects.create(
            match=match, innings_number=2,
            batting_team=bat_name, bowling_team=bowl_name,
            current_striker_id=opener1_id,
            current_non_striker_id=opener2_id,
            current_bowler_id=bowler_id,
            target=target,
        )
        bat_players = MatchPlayer.objects.filter(match=match, team=bat_key)
        for i, mp in enumerate(bat_players.order_by('batting_position'), 1):
            BattingScorecard.objects.create(
                innings=inn2, player=mp.player, batting_position=i,
                is_currently_batting=str(mp.player_id) in [opener1_id, opener2_id],
                has_batted=str(mp.player_id) in [opener1_id, opener2_id],
            )
        BowlingScorecard.objects.create(innings=inn2, player_id=bowler_id, is_current_bowler=True)
        match.status = 'LIVE'
        match.save()

    return redirect('match_live_score', pk=pk)


# ─────────────────────────────────────────────────────────────────────────────
# SCORECARD
# ─────────────────────────────────────────────────────────────────────────────

@login_required
def match_scorecard(request, pk):
    match       = get_object_or_404(Match, pk=pk)
    innings_list = match.innings.all().prefetch_related(
        'batting_scorecards__player',
        'batting_scorecards__bowler',
        'batting_scorecards__fielder',
        'bowling_scorecards__player',
        'balls',
    )

    # Fall of wickets per innings
    fow = {}
    for inn in innings_list:
        fow[inn.innings_number] = _get_fall_of_wickets(inn)

    # Man of match candidates (top run scorer + top wicket taker)
    mom_candidates = Player.objects.filter(
        batting_performances__innings__match=match
    ).distinct() | Player.objects.filter(
        bowling_performances__innings__match=match
    ).distinct()

    return render(request, 'matches/scorecard.html', {
        'match':        match,
        'innings_list': innings_list,
        'fow':          fow,
        'mom_candidates': mom_candidates,
    })


@login_required
@require_POST
def set_man_of_match(request, pk):
    """Set Man of the Match from scorecard page."""
    match = get_object_or_404(Match, pk=pk)
    mom_id = request.POST.get('man_of_match')
    if mom_id:
        match.man_of_match_id = int(mom_id)
        match.save()
        messages.success(request, 'Man of the Match set!')
    return redirect('match_scorecard', pk=pk)


# ─────────────────────────────────────────────────────────────────────────────
# LIVE SCORE API  (AJAX polling)
# ─────────────────────────────────────────────────────────────────────────────

@login_required
def get_live_score(request, pk):
    match   = get_object_or_404(Match, pk=pk)
    innings = match.innings.filter(is_completed=False).first()

    if not innings:
        return JsonResponse({'status': match.status, 'complete': True})

    striker      = innings.current_striker
    non_striker  = innings.current_non_striker
    bowler       = innings.current_bowler

    sc  = BattingScorecard.objects.filter(innings=innings, player=striker).first()
    nsc = BattingScorecard.objects.filter(innings=innings, player=non_striker).first()
    bc  = BowlingScorecard.objects.filter(innings=innings, player=bowler).first()

    def sr(r, b): return round((r / b) * 100, 1) if b else 0.0

    max_b      = match.total_overs * 6
    need_runs  = max(innings.target - innings.total_runs, 0) if innings.target else 0
    balls_left = max(max_b - innings.total_balls, 0)

    cur_over = innings.total_balls // 6
    over_balls_qs = BallByBall.objects.filter(
        innings=innings, over_number=cur_over).order_by('ball_number')
    over_balls = [
        {'runs_off_bat': b.runs_off_bat, 'extra_type': b.extra_type, 'wicket_type': b.wicket_type}
        for b in over_balls_qs
    ]

    return JsonResponse({
        'status':            match.status,
        'innings_number':    innings.innings_number,
        'runs':              innings.total_runs,
        'wickets':           innings.total_wickets,
        'overs':             innings.overs_display,
        'run_rate':          innings.run_rate,
        'required_run_rate': innings.required_run_rate,
        'target':            innings.target,
        'need_runs':         need_runs,
        'balls_remaining':   balls_left,
        'over_balls':        over_balls,
        'striker': {
            'name': striker.name,
            'runs': sc.runs if sc else 0,
            'balls': sc.balls_faced if sc else 0,
            'fours': sc.fours if sc else 0,
            'sixes': sc.sixes if sc else 0,
            'sr': sr(sc.runs, sc.balls_faced) if sc else 0.0,
        } if striker else {},
        'non_striker': {
            'name': non_striker.name,
            'runs': nsc.runs if nsc else 0,
            'balls': nsc.balls_faced if nsc else 0,
            'sr': sr(nsc.runs, nsc.balls_faced) if nsc else 0.0,
        } if non_striker else {},
        'bowler': {
            'name': bowler.name,
            'overs': bc.overs_display if bc else '0.0',
            'maidens': bc.maidens if bc else 0,
            'runs': bc.runs_given if bc else 0,
            'wickets': bc.wickets if bc else 0,
            'economy': bc.economy if bc else 0.0,
        } if bowler else {},
    })


# ─────────────────────────────────────────────────────────────────────────────
# PRIVATE HELPERS
# ─────────────────────────────────────────────────────────────────────────────

def _handle_innings_complete(match, innings):
    innings.is_completed = True
    innings.save()
    if innings.innings_number == 1:
        match.status = 'INNINGS_BREAK'
    else:
        _calculate_match_result(match)
        return
    match.save()


def _calculate_match_result(match):
    inn1 = match.innings.get(innings_number=1)
    inn2 = match.innings.get(innings_number=2)

    team2_key  = 'B' if inn2.batting_team == match.team_b_name else 'A'
    squad_size = MatchPlayer.objects.filter(match=match, team=team2_key).count()
    max_wkts   = min(squad_size - 1, 10)

    if inn2.total_runs > inn1.total_runs:
        wkts_left      = max(max_wkts - inn2.total_wickets, 0)
        match.winner   = inn2.batting_team
        match.win_type = f'by {wkts_left} wicket{"s" if wkts_left != 1 else ""}'
        match.win_margin = wkts_left
    elif inn1.total_runs > inn2.total_runs:
        run_diff       = inn1.total_runs - inn2.total_runs
        match.winner   = inn1.batting_team
        match.win_type = f'by {run_diff} run{"s" if run_diff != 1 else ""}'
        match.win_margin = run_diff
    else:
        match.winner   = 'Tie'
        match.win_type = 'Match tied'
        match.win_margin = 0

    match.status = 'COMPLETED'
    match.save()
    _update_player_stats(match)
    _create_ledger_entries(match)


def _update_player_stats(match):
    for mp in match.match_players.select_related('player').all():
        p = mp.player
        p.total_matches += 1
        for bc in BattingScorecard.objects.filter(innings__match=match, player=p, has_batted=True):
            p.total_runs        += bc.runs
            p.total_balls_faced += bc.balls_faced
            p.total_fours       += bc.fours
            p.total_sixes       += bc.sixes
            if bc.runs > p.highest_score:
                p.highest_score = bc.runs
        for wc in BowlingScorecard.objects.filter(innings__match=match, player=p):
            p.total_wickets    += wc.wickets
            p.total_runs_given += wc.runs_given
            overs = wc.overs_bowled + wc.balls_in_current_over / 6
            p.total_overs_bowled = round(p.total_overs_bowled + overs, 1)
            if (wc.wickets > p.best_bowling_wickets) or (
                wc.wickets == p.best_bowling_wickets
                and wc.wickets > 0
                and wc.runs_given < p.best_bowling_runs
            ):
                p.best_bowling_wickets = wc.wickets
                p.best_bowling_runs    = wc.runs_given
        p.save()


def _create_ledger_entries(match):
    from apps.ledger.models import WeeklyLedger, LedgerEntry
    from django.conf import settings

    if not match.winner or match.winner == 'Tie':
        return

    today      = timezone.now().date()
    week_start = today - datetime.timedelta(days=today.weekday())
    week_end   = week_start + datetime.timedelta(days=6)

    ledger, _ = WeeklyLedger.objects.get_or_create(
        week_start=week_start,
        defaults={'week_end': week_end, 'is_current': True},
    )

    losing     = match.team_a_name if match.winner == match.team_b_name else match.team_b_name
    lose_key   = 'A' if losing == match.team_a_name else 'B'
    amount     = getattr(settings, 'WEEKLY_LOSS_AMOUNT', 10)

    for mp in MatchPlayer.objects.filter(match=match, team=lose_key).select_related('player'):
        LedgerEntry.objects.create(
            ledger=ledger, player=mp.player, match=match,
            amount_due=amount,
            reason=f'Lost vs {match.winner} on {match.match_date.strftime("%d %b")}',
        )
    ledger.recalculate_totals()
