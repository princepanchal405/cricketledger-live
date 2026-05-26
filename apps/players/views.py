"""
CricLedger - Player Views
CRUD operations for players
"""
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from .models import Player


@login_required
def player_list(request):
    """List all players with search"""
    query = request.GET.get('q', '')
    role = request.GET.get('role', '')
    
    players = Player.objects.all()
    
    if query:
        players = players.filter(
            Q(name__icontains=query) | Q(mobile__icontains=query)
        )
    
    if role:
        players = players.filter(role=role)
    
    players = players.order_by('-total_runs')
    
    context = {
        'players': players,
        'query': query,
        'selected_role': role,
        'role_choices': Player.ROLE_CHOICES,
    }
    return render(request, 'players/list.html', context)


@login_required
def player_add(request):
    """Add a new player"""
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        mobile = request.POST.get('mobile', '').strip()
        role = request.POST.get('role', 'BAT')
        batting_style = request.POST.get('batting_style', 'RHB')
        bowling_style = request.POST.get('bowling_style', 'NA')
        photo = request.FILES.get('photo')
        
        if not name or not mobile:
            messages.error(request, 'Name and mobile number are required.')
            return render(request, 'players/form.html', {
                'action': 'Add',
                'post_data': request.POST,
                'role_choices': Player.ROLE_CHOICES,
                'batting_style_choices': Player.BATTING_STYLE_CHOICES,
                'bowling_style_choices': Player.BOWLING_STYLE_CHOICES,
            })
        
        if Player.objects.filter(mobile=mobile).exists():
            messages.error(request, 'A player with this mobile number already exists.')
            return render(request, 'players/form.html', {
                'action': 'Add',
                'post_data': request.POST,
                'role_choices': Player.ROLE_CHOICES,
                'batting_style_choices': Player.BATTING_STYLE_CHOICES,
                'bowling_style_choices': Player.BOWLING_STYLE_CHOICES,
            })
        
        player = Player(
            name=name,
            mobile=mobile,
            role=role,
            batting_style=batting_style,
            bowling_style=bowling_style,
        )
        if photo:
            player.photo = photo
        player.save()
        
        messages.success(request, f'Player {name} added successfully!')
        return redirect('player_list')
    
    context = {
        'action': 'Add',
        'post_data': {},
        'role_choices': Player.ROLE_CHOICES,
        'batting_style_choices': Player.BATTING_STYLE_CHOICES,
        'bowling_style_choices': Player.BOWLING_STYLE_CHOICES,
    }
    return render(request, 'players/form.html', context)


@login_required
def player_edit(request, pk):
    """Edit existing player"""
    player = get_object_or_404(Player, pk=pk)
    
    if request.method == 'POST':
        player.name = request.POST.get('name', player.name).strip()
        player.mobile = request.POST.get('mobile', player.mobile).strip()
        player.role = request.POST.get('role', player.role)
        player.batting_style = request.POST.get('batting_style', player.batting_style)
        player.bowling_style = request.POST.get('bowling_style', player.bowling_style)
        player.status = request.POST.get('status', player.status)
        
        if request.FILES.get('photo'):
            player.photo = request.FILES['photo']
        
        # Check mobile uniqueness
        if Player.objects.filter(mobile=player.mobile).exclude(pk=pk).exists():
            messages.error(request, 'Another player already has this mobile number.')
            return render(request, 'players/form.html', {'action': 'Edit', 'player': player})
        
        player.save()
        messages.success(request, f'Player {player.name} updated successfully!')
        return redirect('player_profile', pk=pk)
    
    context = {
        'action': 'Edit',
        'player': player,
        'role_choices': Player.ROLE_CHOICES,
        'batting_style_choices': Player.BATTING_STYLE_CHOICES,
        'bowling_style_choices': Player.BOWLING_STYLE_CHOICES,
        'status_choices': Player.STATUS_CHOICES,
    }
    return render(request, 'players/form.html', context)


@login_required
def player_delete(request, pk):
    """Delete a player"""
    player = get_object_or_404(Player, pk=pk)
    if request.method == 'POST':
        name = player.name
        player.delete()
        messages.success(request, f'Player {name} deleted.')
        return redirect('player_list')
    return render(request, 'players/confirm_delete.html', {'player': player})


@login_required
def player_profile(request, pk):
    """Player profile page with stats"""
    player = get_object_or_404(Player, pk=pk)
    
    # Recent matches
    from apps.matches.models import BattingScorecard, BowlingScorecard
    recent_batting = BattingScorecard.objects.filter(
        player=player
    ).select_related('innings__match').order_by('-innings__match__match_date')[:10]
    
    recent_bowling = BowlingScorecard.objects.filter(
        player=player
    ).select_related('innings__match').order_by('-innings__match__match_date')[:10]
    
    # Ledger summary
    from apps.ledger.models import LedgerEntry
    total_due = sum(e.amount_due for e in LedgerEntry.objects.filter(player=player))
    total_paid = sum(e.amount_paid for e in LedgerEntry.objects.filter(player=player))
    
    context = {
        'player': player,
        'recent_batting': recent_batting,
        'recent_bowling': recent_bowling,
        'total_due': total_due,
        'total_paid': total_paid,
        'total_pending': total_due - total_paid,
    }
    return render(request, 'players/profile.html', context)


@login_required
def player_rankings(request):
    """Player rankings page"""
    top_batsmen = Player.objects.filter(total_runs__gt=0).order_by('-total_runs')[:10]
    top_bowlers = Player.objects.filter(total_wickets__gt=0).order_by('-total_wickets')[:10]
    most_matches = Player.objects.filter(total_matches__gt=0).order_by('-total_matches')[:10]
    
    context = {
        'top_batsmen': top_batsmen,
        'top_bowlers': top_bowlers,
        'most_matches': most_matches,
    }
    return render(request, 'players/rankings.html', context)
