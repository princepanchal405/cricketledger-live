"""
CricLedger - Player Models
Stores all player information and statistics
"""
from django.db import models
from django.utils import timezone


class Player(models.Model):
    """Main player model with personal info and career stats"""
    
    ROLE_CHOICES = [
        ('BAT', 'Batsman'),
        ('BOWL', 'Bowler'),
        ('AR', 'All-Rounder'),
        ('WK', 'Wicket Keeper'),
        ('WK-BAT', 'Wicket Keeper Batsman'),
    ]
    
    BATTING_STYLE_CHOICES = [
        ('RHB', 'Right Hand Bat'),
        ('LHB', 'Left Hand Bat'),
    ]
    
    BOWLING_STYLE_CHOICES = [
        ('RF', 'Right Arm Fast'),
        ('RFM', 'Right Arm Fast Medium'),
        ('RM', 'Right Arm Medium'),
        ('ROB', 'Right Arm Off Break'),
        ('RLB', 'Right Arm Leg Break'),
        ('LF', 'Left Arm Fast'),
        ('LFM', 'Left Arm Fast Medium'),
        ('LM', 'Left Arm Medium'),
        ('LSO', 'Left Arm Slow Orthodox'),
        ('NA', 'Does Not Bowl'),
    ]
    
    STATUS_CHOICES = [
        ('ACTIVE', 'Active'),
        ('INACTIVE', 'Inactive'),
    ]
    
    # Personal Info
    name = models.CharField(max_length=100)
    mobile = models.CharField(max_length=15, unique=True)
    photo = models.ImageField(upload_to='players/', null=True, blank=True)
    
    # Cricket Info
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='BAT')
    batting_style = models.CharField(max_length=5, choices=BATTING_STYLE_CHOICES, default='RHB')
    bowling_style = models.CharField(max_length=5, choices=BOWLING_STYLE_CHOICES, default='NA')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='ACTIVE')
    
    # Career Statistics (auto-updated)
    total_matches = models.IntegerField(default=0)
    total_runs = models.IntegerField(default=0)
    total_balls_faced = models.IntegerField(default=0)
    total_fours = models.IntegerField(default=0)
    total_sixes = models.IntegerField(default=0)
    highest_score = models.IntegerField(default=0)
    total_wickets = models.IntegerField(default=0)
    total_overs_bowled = models.FloatField(default=0.0)
    total_runs_given = models.IntegerField(default=0)
    best_bowling_wickets = models.IntegerField(default=0)
    best_bowling_runs = models.IntegerField(default=999)
    total_catches = models.IntegerField(default=0)
    total_stumpings = models.IntegerField(default=0)
    
    # Meta
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-total_runs']
    
    def __str__(self):
        return self.name
    
    @property
    def batting_average(self):
        """Calculate batting average"""
        if self.total_matches == 0:
            return 0.0
        return round(self.total_runs / max(self.total_matches, 1), 2)
    
    @property
    def strike_rate(self):
        """Calculate batting strike rate"""
        if self.total_balls_faced == 0:
            return 0.0
        return round((self.total_runs / self.total_balls_faced) * 100, 2)
    
    @property
    def bowling_average(self):
        """Calculate bowling average"""
        if self.total_wickets == 0:
            return 0.0
        return round(self.total_runs_given / self.total_wickets, 2)
    
    @property
    def economy_rate(self):
        """Calculate bowling economy rate"""
        if self.total_overs_bowled == 0:
            return 0.0
        return round(self.total_runs_given / self.total_overs_bowled, 2)
    
    @property
    def photo_url(self):
        if self.photo:
            return self.photo.url
        return '/static/images/default_player.png'
