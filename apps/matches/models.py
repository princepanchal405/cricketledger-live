"""
CricLedger - Match Models
Complete cricket match tracking with ball-by-ball scoring
"""
from django.db import models
from django.utils import timezone
from apps.players.models import Player


class Match(models.Model):
    """Main match model"""
    
    STATUS_CHOICES = [
        ('UPCOMING', 'Upcoming'),
        ('LIVE', 'Live'),
        ('INNINGS_BREAK', 'Innings Break'),
        ('COMPLETED', 'Completed'),
        ('ABANDONED', 'Abandoned'),
    ]
    
    TOSS_DECISION_CHOICES = [
        ('BAT', 'Bat'),
        ('BOWL', 'Bowl'),
    ]
    
    # Match Setup
    match_date = models.DateField()
    match_time = models.TimeField(null=True, blank=True)
    location = models.CharField(max_length=200)
    total_overs = models.IntegerField(default=10)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='UPCOMING')
    
    # Teams
    team_a_name = models.CharField(max_length=100)
    team_b_name = models.CharField(max_length=100)
    
    # Toss
    toss_winner = models.CharField(max_length=100, blank=True)
    toss_decision = models.CharField(max_length=5, choices=TOSS_DECISION_CHOICES, blank=True)
    
    # Batting order (which team bats first)
    batting_first = models.CharField(max_length=100, blank=True)
    
    # Match Result
    winner = models.CharField(max_length=100, blank=True)
    win_type = models.CharField(max_length=50, blank=True)  # "by X runs" or "by X wickets"
    win_margin = models.IntegerField(default=0)
    man_of_match = models.ForeignKey(Player, null=True, blank=True, on_delete=models.SET_NULL, related_name='mom_matches')
    
    # Meta
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-match_date', '-created_at']
    
    def __str__(self):
        return f"{self.team_a_name} vs {self.team_b_name} - {self.match_date}"
    
    @property
    def team_a_innings(self):
        return self.innings.filter(batting_team=self.team_a_name).first()
    
    @property
    def team_b_innings(self):
        return self.innings.filter(batting_team=self.team_b_name).first()
    
    @property
    def current_innings(self):
        return self.innings.filter(is_completed=False).first()


class MatchPlayer(models.Model):
    """Links players to matches and assigns teams"""
    
    TEAM_CHOICES = [
        ('A', 'Team A'),
        ('B', 'Team B'),
    ]
    
    match = models.ForeignKey(Match, on_delete=models.CASCADE, related_name='match_players')
    player = models.ForeignKey(Player, on_delete=models.CASCADE, related_name='match_appearances')
    team = models.CharField(max_length=1, choices=TEAM_CHOICES)
    is_captain = models.BooleanField(default=False)
    is_wicket_keeper = models.BooleanField(default=False)
    batting_position = models.IntegerField(default=0)
    
    class Meta:
        unique_together = ['match', 'player']
    
    def __str__(self):
        return f"{self.player.name} - {self.match}"


class Innings(models.Model):
    """Tracks each innings in a match"""
    
    match = models.ForeignKey(Match, on_delete=models.CASCADE, related_name='innings')
    innings_number = models.IntegerField()  # 1 or 2
    batting_team = models.CharField(max_length=100)
    bowling_team = models.CharField(max_length=100)
    
    # Score
    total_runs = models.IntegerField(default=0)
    total_wickets = models.IntegerField(default=0)
    total_overs = models.FloatField(default=0.0)  # 4.3 = 4 overs 3 balls
    total_balls = models.IntegerField(default=0)
    
    # Extras
    extras_wides = models.IntegerField(default=0)
    extras_no_balls = models.IntegerField(default=0)
    extras_byes = models.IntegerField(default=0)
    extras_leg_byes = models.IntegerField(default=0)
    
    # Current state (for live innings)
    current_striker = models.ForeignKey(Player, null=True, blank=True, on_delete=models.SET_NULL, related_name='striker_innings')
    current_non_striker = models.ForeignKey(Player, null=True, blank=True, on_delete=models.SET_NULL, related_name='non_striker_innings')
    current_bowler = models.ForeignKey(Player, null=True, blank=True, on_delete=models.SET_NULL, related_name='current_bowling_innings')
    
    is_completed = models.BooleanField(default=False)
    target = models.IntegerField(default=0)  # For 2nd innings
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['match', 'innings_number']
        ordering = ['innings_number']
    
    def __str__(self):
        return f"{self.batting_team} - Innings {self.innings_number}"
    
    @property
    def extras_total(self):
        return self.extras_wides + self.extras_no_balls + self.extras_byes + self.extras_leg_byes
    
    @property
    def overs_display(self):
        """Display overs as X.Y format"""
        full_overs = self.total_balls // 6
        remaining_balls = self.total_balls % 6
        return f"{full_overs}.{remaining_balls}"
    
    @property
    def run_rate(self):
        """Calculate current run rate"""
        overs = self.total_balls / 6
        if overs == 0:
            return 0.0
        return round(self.total_runs / overs, 2)
    
    @property
    def required_run_rate(self):
        """Calculate required run rate for 2nd innings"""
        if self.innings_number != 2 or not self.target:
            return 0.0
        remaining_runs = self.target - self.total_runs
        total_match_balls = self.match.total_overs * 6
        remaining_balls = total_match_balls - self.total_balls
        if remaining_balls <= 0:
            return 999.0
        remaining_overs = remaining_balls / 6
        return round(remaining_runs / remaining_overs, 2)


class BattingScorecard(models.Model):
    """Individual batsman scorecard per innings"""
    
    DISMISSAL_CHOICES = [
        ('NOT_OUT', 'Not Out'),
        ('BOWLED', 'Bowled'),
        ('CAUGHT', 'Caught'),
        ('LBW', 'LBW'),
        ('RUN_OUT', 'Run Out'),
        ('STUMPED', 'Stumped'),
        ('HIT_WICKET', 'Hit Wicket'),
        ('RETIRED', 'Retired'),
    ]
    
    innings = models.ForeignKey(Innings, on_delete=models.CASCADE, related_name='batting_scorecards')
    player = models.ForeignKey(Player, on_delete=models.CASCADE, related_name='batting_performances')
    batting_position = models.IntegerField(default=0)
    
    runs = models.IntegerField(default=0)
    balls_faced = models.IntegerField(default=0)
    fours = models.IntegerField(default=0)
    sixes = models.IntegerField(default=0)
    
    dismissal_type = models.CharField(max_length=15, choices=DISMISSAL_CHOICES, default='NOT_OUT')
    bowler = models.ForeignKey(Player, null=True, blank=True, on_delete=models.SET_NULL, related_name='wickets_taken_batting')
    fielder = models.ForeignKey(Player, null=True, blank=True, on_delete=models.SET_NULL, related_name='fielding_dismissals')
    
    is_currently_batting = models.BooleanField(default=False)
    has_batted = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['batting_position']
    
    def __str__(self):
        return f"{self.player.name}: {self.runs}({self.balls_faced})"
    
    @property
    def strike_rate(self):
        if self.balls_faced == 0:
            return 0.0
        return round((self.runs / self.balls_faced) * 100, 2)
    
    @property
    def dismissal_display(self):
        if self.dismissal_type == 'NOT_OUT':
            return 'not out'
        elif self.dismissal_type == 'BOWLED':
            return f'b {self.bowler.name if self.bowler else ""}'
        elif self.dismissal_type == 'CAUGHT':
            if self.fielder:
                return f'c {self.fielder.name} b {self.bowler.name if self.bowler else ""}'
            return f'c&b {self.bowler.name if self.bowler else ""}'
        elif self.dismissal_type == 'LBW':
            return f'lbw b {self.bowler.name if self.bowler else ""}'
        elif self.dismissal_type == 'RUN_OUT':
            return f'run out ({self.fielder.name if self.fielder else ""})'
        elif self.dismissal_type == 'STUMPED':
            return f'st {self.fielder.name if self.fielder else ""} b {self.bowler.name if self.bowler else ""}'
        return self.get_dismissal_type_display()


class BowlingScorecard(models.Model):
    """Individual bowler scorecard per innings"""
    
    innings = models.ForeignKey(Innings, on_delete=models.CASCADE, related_name='bowling_scorecards')
    player = models.ForeignKey(Player, on_delete=models.CASCADE, related_name='bowling_performances')
    
    overs_bowled = models.IntegerField(default=0)  # Full overs
    balls_in_current_over = models.IntegerField(default=0)  # Balls in incomplete over
    runs_given = models.IntegerField(default=0)
    wickets = models.IntegerField(default=0)
    wides = models.IntegerField(default=0)
    no_balls = models.IntegerField(default=0)
    maidens = models.IntegerField(default=0)
    
    is_current_bowler = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['-wickets', 'runs_given']
    
    def __str__(self):
        return f"{self.player.name}: {self.overs_display}-{self.maidens}-{self.runs_given}-{self.wickets}"
    
    @property
    def overs_display(self):
        return f"{self.overs_bowled}.{self.balls_in_current_over}"
    
    @property
    def total_balls(self):
        return self.overs_bowled * 6 + self.balls_in_current_over
    
    @property
    def economy(self):
        total_overs = self.overs_bowled + (self.balls_in_current_over / 6)
        if total_overs == 0:
            return 0.0
        return round(self.runs_given / total_overs, 2)


class BallByBall(models.Model):
    """Ball-by-ball record for every delivery"""
    
    EXTRA_CHOICES = [
        ('NONE', 'None'),
        ('WIDE', 'Wide'),
        ('NO_BALL', 'No Ball'),
        ('BYE', 'Bye'),
        ('LEG_BYE', 'Leg Bye'),
    ]
    
    WICKET_TYPE_CHOICES = [
        ('NONE', 'No Wicket'),
        ('BOWLED', 'Bowled'),
        ('CAUGHT', 'Caught'),
        ('LBW', 'LBW'),
        ('RUN_OUT', 'Run Out'),
        ('STUMPED', 'Stumped'),
        ('HIT_WICKET', 'Hit Wicket'),
    ]
    
    innings = models.ForeignKey(Innings, on_delete=models.CASCADE, related_name='balls')
    over_number = models.IntegerField()  # 0-indexed
    ball_number = models.IntegerField()  # 1-6
    
    bowler = models.ForeignKey(Player, on_delete=models.CASCADE, related_name='balls_bowled')
    batsman = models.ForeignKey(Player, on_delete=models.CASCADE, related_name='balls_faced_records')
    non_striker = models.ForeignKey(Player, null=True, blank=True, on_delete=models.SET_NULL, related_name='non_striker_balls')
    
    runs_off_bat = models.IntegerField(default=0)
    extra_type = models.CharField(max_length=10, choices=EXTRA_CHOICES, default='NONE')
    extra_runs = models.IntegerField(default=0)
    
    wicket_type = models.CharField(max_length=15, choices=WICKET_TYPE_CHOICES, default='NONE')
    wicket_player = models.ForeignKey(Player, null=True, blank=True, on_delete=models.SET_NULL, related_name='dismissals')
    fielder = models.ForeignKey(Player, null=True, blank=True, on_delete=models.SET_NULL, related_name='ball_fielding')
    
    is_legal_delivery = models.BooleanField(default=True)  # False for wides and no-balls
    
    # Running totals at this point
    runs_after_ball = models.IntegerField(default=0)
    wickets_after_ball = models.IntegerField(default=0)
    
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['over_number', 'ball_number']
    
    def __str__(self):
        return f"Over {self.over_number+1}.{self.ball_number}: {self.runs_off_bat + self.extra_runs} runs"
    
    @property
    def total_runs(self):
        return self.runs_off_bat + self.extra_runs
    
    @property
    def commentary(self):
        """Rich ball-by-ball commentary string."""
        bowler_name  = self.bowler.name  if self.bowler  else '?'
        batsman_name = self.batsman.name if self.batsman else '?'
        desc = f"{bowler_name} to {batsman_name}: "

        if self.wicket_type != 'NONE':
            out_batsman = self.wicket_player.name if self.wicket_player else batsman_name
            wt = self.wicket_type
            fielder = f' ({self.fielder.name})' if self.fielder else ''
            if wt == 'BOWLED':
                desc += f"OUT! {out_batsman} bowled!"
            elif wt == 'CAUGHT':
                desc += f"OUT! {out_batsman} caught{fielder} b {bowler_name}!"
            elif wt == 'LBW':
                desc += f"OUT! {out_batsman} lbw b {bowler_name}!"
            elif wt == 'RUN_OUT':
                desc += f"OUT! {out_batsman} run out{fielder}!"
            elif wt == 'STUMPED':
                desc += f"OUT! {out_batsman} stumped{fielder} b {bowler_name}!"
            elif wt == 'HIT_WICKET':
                desc += f"OUT! {out_batsman} hit wicket b {bowler_name}!"
            else:
                desc += f"OUT! {out_batsman} {wt}!"
        elif self.extra_type == 'WIDE':
            desc += f"Wide — {self.extra_runs} run(s) to batting team"
        elif self.extra_type == 'NO_BALL':
            desc += f"No Ball! {self.runs_off_bat} off the bat (+1 extra)"
        elif self.extra_type == 'BYE':
            desc += f"Bye — {self.extra_runs} run(s)"
        elif self.extra_type == 'LEG_BYE':
            desc += f"Leg bye — {self.extra_runs} run(s)"
        elif self.runs_off_bat == 6:
            desc += "SIX! Maximum!"
        elif self.runs_off_bat == 4:
            desc += "FOUR! Boundary!"
        elif self.runs_off_bat == 0:
            desc += "Dot ball."
        else:
            desc += f"{self.runs_off_bat} run{'s' if self.runs_off_bat != 1 else ''}"

        return desc
