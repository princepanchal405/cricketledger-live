"""
Management command: python manage.py reset_weekly_ledger
Closes current week ledger and starts a new one.
Schedule this to run every Monday at midnight.
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from apps.ledger.models import WeeklyLedger, WeeklyHistory


class Command(BaseCommand):
    help = 'Reset weekly ledger - archives current week and starts fresh'

    def handle(self, *args, **options):
        today = timezone.now().date()
        self.stdout.write(f'Running weekly ledger reset on {today}...')

        current_ledgers = WeeklyLedger.objects.filter(is_current=True)

        for ledger in current_ledgers:
            entries = ledger.entries.all()
            snapshot = []
            for e in entries:
                snapshot.append({
                    'player': e.player.name,
                    'player_id': e.player_id,
                    'amount_due': float(e.amount_due),
                    'amount_paid': float(e.amount_paid),
                    'status': e.status,
                    'reason': e.reason,
                })

            WeeklyHistory.objects.create(
                week_start=ledger.week_start,
                week_end=ledger.week_end,
                total_collected=ledger.total_collected,
                total_pending=ledger.total_pending,
                data_snapshot={'entries': snapshot, 'entry_count': len(snapshot)},
            )

            ledger.is_current = False
            ledger.is_closed = True
            ledger.closed_at = timezone.now()
            ledger.save()
            self.stdout.write(f'  Archived: {ledger.week_label}')

        # Create new week
        week_start = today - timedelta(days=today.weekday())
        week_end = week_start + timedelta(days=6)

        new_ledger, created = WeeklyLedger.objects.get_or_create(
            week_start=week_start,
            defaults={'week_end': week_end, 'is_current': True}
        )

        if created:
            self.stdout.write(self.style.SUCCESS(f'New ledger created: {new_ledger.week_label}'))
        else:
            self.stdout.write(f'Ledger for this week already exists: {new_ledger.week_label}')

        self.stdout.write(self.style.SUCCESS('Weekly ledger reset complete!'))
