"""
CricLedger - Ledger Views
Weekly ledger management, payments, reports
"""
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.utils import timezone
from django.views.decorators.http import require_POST
from datetime import timedelta
import json

from .models import WeeklyLedger, LedgerEntry, PaymentRecord, WeeklyHistory
from apps.players.models import Player


def get_or_create_current_ledger():
    """Get current week's ledger or create it"""
    today = timezone.now().date()
    week_start = today - timedelta(days=today.weekday())  # Monday
    week_end = week_start + timedelta(days=6)  # Sunday
    
    # Close old ledgers
    old_ledgers = WeeklyLedger.objects.filter(
        is_current=True,
        week_end__lt=today
    )
    for old in old_ledgers:
        _archive_and_close_ledger(old)
    
    ledger, created = WeeklyLedger.objects.get_or_create(
        week_start=week_start,
        defaults={
            'week_end': week_end,
            'is_current': True,
        }
    )
    return ledger


def _archive_and_close_ledger(ledger):
    """Archive old ledger and reset"""
    entries = ledger.entries.all()
    snapshot = []
    for e in entries:
        snapshot.append({
            'player': e.player.name,
            'amount_due': float(e.amount_due),
            'amount_paid': float(e.amount_paid),
            'status': e.status,
        })
    
    WeeklyHistory.objects.create(
        week_start=ledger.week_start,
        week_end=ledger.week_end,
        total_collected=ledger.total_collected,
        total_pending=ledger.total_pending,
        data_snapshot={'entries': snapshot},
    )
    
    ledger.is_current = False
    ledger.is_closed = True
    ledger.closed_at = timezone.now()
    ledger.save()


@login_required
def ledger_home(request):
    """Main ledger view"""
    ledger = get_or_create_current_ledger()
    entries = ledger.entries.select_related('player', 'match').order_by('status', 'player__name')
    
    # Stats
    total_due = sum(e.amount_due for e in entries)
    total_paid = sum(e.amount_paid for e in entries)
    pending_count = entries.filter(status='PENDING').count()
    paid_count = entries.filter(status='PAID').count()
    
    context = {
        'ledger': ledger,
        'entries': entries,
        'total_due': total_due,
        'total_paid': total_paid,
        'total_pending': total_due - total_paid,
        'pending_count': pending_count,
        'paid_count': paid_count,
    }
    return render(request, 'ledger/home.html', context)


@login_required
@require_POST
def mark_paid(request, entry_id):
    """Mark a ledger entry as paid"""
    entry = get_object_or_404(LedgerEntry, pk=entry_id)
    
    try:
        data = json.loads(request.body)
    except:
        data = request.POST
    
    amount = float(data.get('amount', entry.amount_due))
    method = data.get('method', 'CASH')
    
    # Record payment
    PaymentRecord.objects.create(
        entry=entry,
        amount=amount,
        payment_method=method,
        recorded_by=request.user.username,
    )
    
    entry.amount_paid += amount
    if entry.amount_paid >= entry.amount_due:
        entry.status = 'PAID'
        entry.paid_at = timezone.now()
    else:
        entry.status = 'PARTIAL'
    entry.save()
    
    entry.ledger.recalculate_totals()
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'success': True,
            'status': entry.status,
            'amount_paid': float(entry.amount_paid),
            'balance': float(entry.balance_due),
        })
    
    messages.success(request, f'Payment recorded for {entry.player.name}')
    return redirect('ledger_home')


@login_required
def ledger_history(request):
    """View ledger history"""
    history = WeeklyHistory.objects.all().order_by('-week_start')
    past_ledgers = WeeklyLedger.objects.filter(is_closed=True).order_by('-week_start')
    
    context = {
        'history': history,
        'past_ledgers': past_ledgers,
    }
    return render(request, 'ledger/history.html', context)


@login_required
def ledger_week_detail(request, pk):
    """View specific week's ledger"""
    ledger = get_object_or_404(WeeklyLedger, pk=pk)
    entries = ledger.entries.select_related('player', 'match').order_by('player__name')
    
    context = {
        'ledger': ledger,
        'entries': entries,
        'total_due': sum(e.amount_due for e in entries),
        'total_paid': sum(e.amount_paid for e in entries),
    }
    return render(request, 'ledger/week_detail.html', context)


@login_required
def player_ledger(request, player_id):
    """View a player's full ledger history"""
    player = get_object_or_404(Player, pk=player_id)
    entries = LedgerEntry.objects.filter(player=player).select_related('ledger', 'match').order_by('-created_at')
    
    total_due = sum(e.amount_due for e in entries)
    total_paid = sum(e.amount_paid for e in entries)
    
    context = {
        'player': player,
        'entries': entries,
        'total_due': total_due,
        'total_paid': total_paid,
        'total_pending': total_due - total_paid,
    }
    return render(request, 'ledger/player_ledger.html', context)


@login_required
@require_POST
def reset_ledger(request):
    """Manually reset ledger to new week"""
    current = WeeklyLedger.objects.filter(is_current=True).first()
    if current:
        _archive_and_close_ledger(current)
        messages.success(request, 'Ledger reset for new week.')
    return redirect('ledger_home')
