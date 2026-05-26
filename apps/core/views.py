"""
CricLedger - Core Views
Dashboard, Login, Logout
"""
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db.models import Sum, Count, Q
from datetime import timedelta


def index(request):
    """Root redirect"""
    if request.user.is_authenticated:
        return redirect('dashboard')
    return redirect('login')


def login_view(request):
    """Login page"""
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome back, {user.get_full_name() or user.username}!')
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password.')
    
    return render(request, 'core/login.html')


def logout_view(request):
    """Logout"""
    logout(request)
    messages.success(request, 'Logged out successfully.')
    return redirect('login')


@login_required
def dashboard(request):
    """Main dashboard with stats"""
    from apps.players.models import Player
    from apps.matches.models import Match
    from apps.ledger.models import WeeklyLedger, LedgerEntry
    
    # Core stats
    total_players = Player.objects.filter(status='ACTIVE').count()
    total_matches = Match.objects.filter(status='COMPLETED').count()
    live_matches = Match.objects.filter(status='LIVE').count()
    
    # Top performers
    top_scorer = Player.objects.filter(total_runs__gt=0).order_by('-total_runs').first()
    top_wicket_taker = Player.objects.filter(total_wickets__gt=0).order_by('-total_wickets').first()
    
    # Recent matches
    recent_matches = Match.objects.exclude(status='UPCOMING').order_by('-match_date')[:5]
    
    # Live match
    live_match = Match.objects.filter(status='LIVE').first()
    
    # Weekly ledger
    today = timezone.now().date()
    week_start = today - timedelta(days=today.weekday())
    current_ledger = WeeklyLedger.objects.filter(is_current=True).first()
    
    weekly_collected = 0
    weekly_pending = 0
    if current_ledger:
        weekly_collected = current_ledger.total_collected
        weekly_pending = current_ledger.total_pending
    
    # Orange Cap (top run scorer)
    orange_cap = Player.objects.filter(total_runs__gt=0).order_by('-total_runs').first()
    
    # Purple Cap (top wicket taker)
    purple_cap = Player.objects.filter(total_wickets__gt=0).order_by('-total_wickets').first()
    
    # This week matches
    week_matches = Match.objects.filter(
        match_date__gte=week_start,
        match_date__lte=today
    ).count()
    
    quick_actions = [
        ('fas fa-plus-circle',  'var(--accent-green)',  'New Match',    '/matches/create/'),
        ('fas fa-user-plus',    'var(--accent-blue)',   'Add Player',   '/players/add/'),
        ('fas fa-rupee-sign',   'var(--accent-gold)',   'Ledger',       '/ledger/'),
        ('fas fa-trophy',       'var(--accent-orange)', 'Rankings',     '/players/rankings/'),
    ]

    context = {
        'total_players':    total_players,
        'total_matches':    total_matches,
        'live_matches':     live_matches,
        'week_matches':     week_matches,
        'top_scorer':       top_scorer,
        'top_wicket_taker': top_wicket_taker,
        'recent_matches':   recent_matches,
        'live_match':       live_match,
        'weekly_collected': weekly_collected,
        'weekly_pending':   weekly_pending,
        'orange_cap':       orange_cap,
        'purple_cap':       purple_cap,
        'current_ledger':   current_ledger,
        'quick_actions':    quick_actions,
    }
    
    return render(request, 'core/dashboard.html', context)
