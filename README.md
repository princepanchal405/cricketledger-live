<<<<<<< HEAD
# 🏏 CricLedger

**A complete Cricket Scoring & Weekly Ledger Management Web Application**

---

## 📋 Features

### Authentication
- Secure Django login/logout
- Session-based authentication
- Admin panel access

### Dashboard
- Total players, matches, weekly stats
- Orange Cap (top run scorer) & Purple Cap (top wicket taker)
- Live match widget with auto-refresh
- Recent matches list
- Weekly ledger summary
- Quick action buttons

### Player Management
- Add/Edit/Delete players with photo upload
- Roles: Batsman, Bowler, All-Rounder, Wicket Keeper
- Career statistics (runs, wickets, average, SR, economy)
- Player profile page with match history
- Search & filter by role
- Player rankings leaderboard

### Match Management
- Create match with teams, overs, location, toss
- Assign players to teams, select captain & wicket-keeper
- Setup opening batsmen and first bowler

### Live Scoring (Ball-by-Ball)
- Select runs (0-6) per delivery
- Extras: Wide, No Ball, Bye, Leg Bye
- Wicket types: Bowled, Caught, LBW, Run Out, Stumped, Hit Wicket
- Fielder selection for catches/run outs
- Real-time scorecard update (AJAX, no page refresh)
- Current over ball-by-ball display
- Live commentary feed
- Required Run Rate for 2nd innings
- Auto innings switch with target display
- Change bowler between overs
- Select new batsman after wicket

### Scorecard
- Professional batting & bowling scorecard
- Dismissal details (b/c/lbw/run out etc.)
- Extras breakdown
- Match result banner
- Man of the Match display

### Weekly Ledger System
- Automatically creates ₹10 entry for each losing team player after match
- Mark payments as Paid / Partial
- Payment methods: Cash, UPI, Online
- Progress bar showing collection status
- Weekly history with archive on reset
- Player-wise ledger history
- Manual week reset

### Auto Career Stats
- All player statistics update automatically on match completion
- Batting: runs, balls, 4s, 6s, highest score, strike rate, average
- Bowling: wickets, overs, economy, best figures
- Fielding: catches, stumpings

---

## 🚀 Setup Instructions

### 1. Prerequisites
```
Python 3.10+
pip
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

**requirements.txt contents:**
```
Django>=4.2
Pillow>=10.0
whitenoise>=6.0
reportlab>=4.0
```

### 3. Database Setup
```bash
python manage.py makemigrations players
python manage.py makemigrations matches
python manage.py makemigrations ledger
python manage.py makemigrations core
python manage.py migrate
```

### 4. Run Setup Script (creates admin + sample data)
```bash
python setup.py
```

This creates:
- Admin user: `admin` / `admin123`
- 12 sample players
- Current week ledger

### 5. (Optional) Load Sample Players Fixture
```bash
python manage.py loaddata fixtures/sample_players.json
```

### 6. Run the Development Server
```bash
python manage.py runserver
```

Visit: **http://localhost:8000**

Login: `admin` / `admin123`

---

## 📂 Project Structure

```
cricledger/
├── manage.py
├── setup.py                    # One-time setup script
├── requirements.txt
├── fixtures/
│   └── sample_players.json
├── cricledger/                 # Django project settings
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── apps/
│   ├── core/                   # Login, Dashboard
│   │   ├── models.py
│   │   └── views.py
│   ├── players/                # Player CRUD
│   │   ├── models.py
│   │   ├── views.py
│   │   └── urls.py
│   ├── matches/                # Match management & live scoring
│   │   ├── models.py
│   │   ├── views.py
│   │   └── urls.py
│   ├── ledger/                 # Weekly payment ledger
│   │   ├── models.py
│   │   ├── views.py
│   │   ├── urls.py
│   │   └── management/
│   │       └── commands/
│   │           └── reset_weekly_ledger.py
│   └── api/                    # JSON API endpoints
│       ├── views.py
│       └── urls.py
├── templates/
│   ├── base.html               # Dark glassmorphism layout
│   ├── core/
│   │   ├── login.html
│   │   └── dashboard.html
│   ├── players/
│   │   ├── list.html
│   │   ├── form.html
│   │   ├── profile.html
│   │   ├── rankings.html
│   │   └── confirm_delete.html
│   ├── matches/
│   │   ├── list.html
│   │   ├── create.html
│   │   ├── assign_players.html
│   │   ├── setup_innings.html
│   │   ├── live_score.html
│   │   ├── innings_break.html
│   │   └── scorecard.html
│   └── ledger/
│       ├── home.html
│       ├── history.html
│       ├── week_detail.html
│       └── player_ledger.html
├── static/
│   ├── css/
│   │   └── cricledger.css
│   └── js/
│       └── cricledger.js
└── media/
    └── players/               # Uploaded player photos
```

---

## 🗄️ Database Models

### Player
- name, mobile, photo, role, batting_style, bowling_style, status
- Career stats: total_matches, total_runs, total_wickets, highest_score, etc.

### Match
- match_date, location, total_overs, team_a_name, team_b_name
- toss_winner, toss_decision, batting_first
- status (UPCOMING/LIVE/INNINGS_BREAK/COMPLETED)
- winner, win_type, win_margin, man_of_match

### MatchPlayer
- Links players to matches with team assignment (A/B)
- is_captain, is_wicket_keeper, batting_position

### Innings
- batting_team, bowling_team, innings_number
- total_runs, total_wickets, total_balls
- extras (wides, no_balls, byes, leg_byes)
- current_striker, current_non_striker, current_bowler (FKs)
- target (for 2nd innings)

### BattingScorecard
- Per-batsman stats per innings
- runs, balls_faced, fours, sixes
- dismissal_type, bowler, fielder

### BowlingScorecard
- Per-bowler stats per innings
- overs_bowled, balls_in_current_over, runs_given, wickets
- wides, no_balls, maidens

### BallByBall
- Every single delivery recorded
- bowler, batsman, non_striker
- runs_off_bat, extra_type, extra_runs
- wicket_type, fielder
- Running totals: runs_after_ball, wickets_after_ball

### WeeklyLedger
- week_start (Monday), week_end (Sunday)
- is_current, is_closed
- total_collected, total_pending

### LedgerEntry
- player + match + ledger FK
- amount_due (₹10 default), amount_paid
- status (PENDING/PARTIAL/PAID)
- reason (auto-generated)

### PaymentRecord
- Records individual payment transactions with method

### WeeklyHistory
- Archived snapshot of closed weeks

---

## ⚙️ Configuration

### settings.py key settings:
```python
WEEKLY_LOSS_AMOUNT = 10   # ₹10 per player per match loss
TIME_ZONE = 'Asia/Kolkata'
MEDIA_ROOT = BASE_DIR / 'media'
```

### Weekly Auto-Reset (cron job):
```bash
# Add to crontab for every Monday at midnight
0 0 * * 1 cd /path/to/cricledger && python manage.py reset_weekly_ledger
```

---

## 🎮 How To Score a Match

1. **Create Match** → fill in teams, overs, toss details
2. **Assign Players** → drag players to Team A / Team B, set captain & WK
3. **Setup Innings** → choose opening batsmen and first bowler
4. **Live Score Page** → tap runs (0/1/2/3/4/6) for each ball
5. **Extras** → tap Wide/No Ball/Bye/Leg Bye when needed
6. **Wicket** → toggle wicket mode, select dismissal type & fielder
7. **After Wicket** → select incoming batsman from modal
8. **End of Over** → optionally change bowler using the sidebar panel
9. **Innings Ends** → automatically redirects to innings break setup
10. **2nd Innings** → set openers & bowler, scoring continues
11. **Match Complete** → result calculated, ledger entries created automatically

---

## 💰 Ledger Workflow

1. Match completes → losing team players get ₹10 entry automatically
2. Go to **Weekly Ledger** to see all dues
3. Click **Mark Paid** → enter amount & payment method
4. Progress bar shows collection percentage
5. Every Monday → click **Reset Week** (or cron runs automatically)
6. Old week archived → view in **Ledger History**
7. Check individual player dues in their profile or player ledger page

---

## 🔑 Admin Panel

Access at: `http://localhost:8000/admin/`

Manage:
- Players (with filters by role, status)
- Matches (with status filters)
- Innings and BallByBall records
- Weekly Ledger entries and payments

---

## 🎨 Design

- **Dark theme** cricket aesthetic
- **Glassmorphism** cards with blur effects
- **Rajdhani** font for headings, **Exo 2** for body text
- **JetBrains Mono** for scores and stats
- Responsive — works on mobile and desktop
- Live score updates via AJAX polling (no page refresh)
- Toast notifications for all actions
- Smooth animations and transitions

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python Django 4.x |
| Database | SQLite (dev) / PostgreSQL (prod) |
| Frontend | HTML5 + Tailwind CSS CDN |
| Fonts | Google Fonts |
| Icons | Font Awesome 6 |
| Live Updates | JavaScript AJAX fetch |
| File Storage | Django FileField + Pillow |
| Auth | Django built-in auth |
| Static Files | WhiteNoise |

---

## 📈 Scaling to Production

```python
# settings.py changes for production:
DEBUG = False
ALLOWED_HOSTS = ['yourdomain.com']

# Use PostgreSQL:
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'cricledger_db',
        'USER': 'your_db_user',
        'PASSWORD': 'your_password',
        'HOST': 'localhost',
    }
}

# Use environment variables for secrets:
SECRET_KEY = os.environ['DJANGO_SECRET_KEY']
```

---

*CricLedger v1.0 — Built for cricket groups who love keeping score and splitting losses fairly! 🏏*
=======
# cricketledger-live
>>>>>>> 376370923b0b343dedf547fe5c5fc9b2642da984
