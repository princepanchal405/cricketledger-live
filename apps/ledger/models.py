"""
CricLedger - Weekly Ledger Models
Tracks weekly payments and player dues
"""
from django.db import models
from django.utils import timezone
from apps.players.models import Player
from apps.matches.models import Match


class WeeklyLedger(models.Model):
    """Weekly ledger tracking period"""
    
    week_start = models.DateField()  # Monday
    week_end = models.DateField()    # Sunday
    is_current = models.BooleanField(default=True)
    is_closed = models.BooleanField(default=False)
    
    total_collected = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_pending = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-week_start']
    
    def __str__(self):
        return f"Week: {self.week_start} to {self.week_end}"
    
    @property
    def week_label(self):
        return f"{self.week_start.strftime('%d %b')} - {self.week_end.strftime('%d %b %Y')}"
    
    def recalculate_totals(self):
        """Recalculate totals from entries"""
        entries = self.entries.all()
        self.total_collected = sum(e.amount_paid for e in entries)
        self.total_pending = sum(e.amount_due - e.amount_paid for e in entries)
        self.save()


class LedgerEntry(models.Model):
    """Individual player entry in weekly ledger"""
    
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PARTIAL', 'Partial'),
        ('PAID', 'Paid'),
    ]
    
    ledger = models.ForeignKey(WeeklyLedger, on_delete=models.CASCADE, related_name='entries')
    player = models.ForeignKey(Player, on_delete=models.CASCADE, related_name='ledger_entries')
    match = models.ForeignKey(Match, on_delete=models.CASCADE, related_name='ledger_entries', null=True, blank=True)
    
    amount_due = models.DecimalField(max_digits=8, decimal_places=2, default=10)
    amount_paid = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    
    reason = models.CharField(max_length=200, default='Lost match penalty')  # e.g., "Lost vs Team B on 15 Jan"
    
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.player.name}: ₹{self.amount_due} ({self.status})"
    
    @property
    def balance_due(self):
        return self.amount_due - self.amount_paid
    
    def mark_paid(self):
        """Mark this entry as paid"""
        self.amount_paid = self.amount_due
        self.status = 'PAID'
        self.paid_at = timezone.now()
        self.save()
        self.ledger.recalculate_totals()


class PaymentRecord(models.Model):
    """Records individual payment transactions"""
    
    PAYMENT_METHOD_CHOICES = [
        ('CASH', 'Cash'),
        ('UPI', 'UPI'),
        ('ONLINE', 'Online Transfer'),
    ]
    
    entry = models.ForeignKey(LedgerEntry, on_delete=models.CASCADE, related_name='payments')
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    payment_method = models.CharField(max_length=10, choices=PAYMENT_METHOD_CHOICES, default='CASH')
    notes = models.TextField(blank=True)
    recorded_by = models.CharField(max_length=100, default='Admin')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"₹{self.amount} - {self.entry.player.name}"


class WeeklyHistory(models.Model):
    """Archived weekly ledger data"""
    
    week_start = models.DateField()
    week_end = models.DateField()
    total_matches = models.IntegerField(default=0)
    total_collected = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_pending = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    # JSON snapshot of week data
    data_snapshot = models.JSONField(default=dict)
    
    archived_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-week_start']
    
    def __str__(self):
        return f"History: {self.week_start} to {self.week_end}"
