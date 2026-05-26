#!/usr/bin/env python3
"""
CricLedger Setup Script
Run this once to set up the database, admin user, and sample data.
Usage: python setup.py
"""
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'cricledger.settings')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

django.setup()

from django.contrib.auth.models import User
from apps.players.models import Player
from apps.matches.models import Match
from apps.ledger.models import WeeklyLedger
from django.utils import timezone
from datetime import date, timedelta


def create_admin():
    if not User.objects.filter(username='admin').exists():
        User.objects.create_superuser('admin', 'admin@cricledger.com', 'admin123')
        print("✅ Admin user created: admin / admin123")
    else:
        print("ℹ️  Admin user already exists")


def create_sample_players():
    sample_players = [
        {'name': 'Rohit Sharma', 'mobile': '9000000001', 'role': 'BAT', 'batting_style': 'RHB', 'bowling_style': 'ROB'},
        {'name': 'Virat Kohli', 'mobile': '9000000002', 'role': 'BAT', 'batting_style': 'RHB', 'bowling_style': 'RM'},
        {'name': 'MS Dhoni', 'mobile': '9000000003', 'role': 'WK-BAT', 'batting_style': 'RHB', 'bowling_style': 'NA'},
        {'name': 'Jasprit Bumrah', 'mobile': '9000000004', 'role': 'BOWL', 'batting_style': 'RHB', 'bowling_style': 'RF'},
        {'name': 'Hardik Pandya', 'mobile': '9000000005', 'role': 'AR', 'batting_style': 'RHB', 'bowling_style': 'RFM'},
        {'name': 'Ravindra Jadeja', 'mobile': '9000000006', 'role': 'AR', 'batting_style': 'LHB', 'bowling_style': 'LSO'},
        {'name': 'Shubman Gill', 'mobile': '9000000007', 'role': 'BAT', 'batting_style': 'RHB', 'bowling_style': 'NA'},
        {'name': 'Mohammed Shami', 'mobile': '9000000008', 'role': 'BOWL', 'batting_style': 'RHB', 'bowling_style': 'RF'},
        {'name': 'Suryakumar Yadav', 'mobile': '9000000009', 'role': 'BAT', 'batting_style': 'RHB', 'bowling_style': 'RM'},
        {'name': 'KL Rahul', 'mobile': '9000000010', 'role': 'WK-BAT', 'batting_style': 'RHB', 'bowling_style': 'NA'},
        {'name': 'Yuzvendra Chahal', 'mobile': '9000000011', 'role': 'BOWL', 'batting_style': 'RHB', 'bowling_style': 'RLB'},
        {'name': 'Ishan Kishan', 'mobile': '9000000012', 'role': 'WK-BAT', 'batting_style': 'LHB', 'bowling_style': 'NA'},
    ]

    created = 0
    for p in sample_players:
        if not Player.objects.filter(mobile=p['mobile']).exists():
            Player.objects.create(**p)
            created += 1

    print(f"✅ Created {created} sample players")


def create_current_ledger():
    today = timezone.now().date()
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)

    ledger, created = WeeklyLedger.objects.get_or_create(
        week_start=week_start,
        defaults={'week_end': week_end, 'is_current': True}
    )
    if created:
        print(f"✅ Created current week ledger: {ledger.week_label}")
    else:
        print(f"ℹ️  Current week ledger already exists")


if __name__ == '__main__':
    print("\n🏏 CricLedger Setup\n" + "="*40)
    create_admin()
    create_sample_players()
    create_current_ledger()
    print("\n✅ Setup complete!")
    print("\nLogin: http://localhost:8000/login/")
    print("Username: admin")
    print("Password: admin123")
    print("\n⚠️  Change the password after first login!\n")
