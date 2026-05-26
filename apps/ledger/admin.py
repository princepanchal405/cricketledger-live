from django.contrib import admin
from .models import WeeklyLedger, LedgerEntry, PaymentRecord, WeeklyHistory

@admin.register(WeeklyLedger)
class WeeklyLedgerAdmin(admin.ModelAdmin):
    list_display = ['week_label', 'is_current', 'is_closed', 'total_collected', 'total_pending']
    list_filter = ['is_current', 'is_closed']

@admin.register(LedgerEntry)
class LedgerEntryAdmin(admin.ModelAdmin):
    list_display = ['player', 'ledger', 'amount_due', 'amount_paid', 'status']
    list_filter = ['status', 'ledger']
    search_fields = ['player__name']

admin.site.register(PaymentRecord)
admin.site.register(WeeklyHistory)
