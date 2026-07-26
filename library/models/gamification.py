from django.db import models
from django.conf import settings
from django.urls import reverse
from django.core.validators import RegexValidator
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from datetime import timedelta
from django.utils import timezone
import uuid

User = get_user_model()
isbn_validator = RegexValidator(regex=r'^(?:ISBN(?:-1[03])?:? )?(?=[0-9X]{10}$|(?=(?:[0-9]+[- ]){3})[- 0-9X]{13}$|97[89][0-9]{10}$|(?=(?:[0-9]+[- ]){4})[- 0-9]{17}$)(?:97[89][- ]?)?[0-9]{1,5}[- ]?[0-9]+[- ]?[0-9]+[- ]?[0-9X]$', message="Invalid ISBN format")
from .core import TimeStampedModel

class ReadingGoal(TimeStampedModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reading_goals')
    target_books = models.PositiveIntegerField(default=20)
    year = models.PositiveIntegerField(default=timezone.now().year)

    class Meta:
        unique_together = ('user', 'year')  # One goal per user per year

    def __str__(self):
        return f"{self.user.username}'s goal: {self.target_books} books in {self.year}"

class Badge(TimeStampedModel):
    name = models.CharField(max_length=100)
    description = models.TextField()
    icon = models.CharField(max_length=50, help_text="CSS class or emoji for the badge icon")
    
    def __str__(self):
        return self.name

class UserBadge(TimeStampedModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='badges')
    badge = models.ForeignKey('Badge', on_delete=models.CASCADE)

    class Meta:
        unique_together = ('user', 'badge')

    def __str__(self):
        return f"{self.user.username} earned {self.badge.name}"

class ReadingStreak(TimeStampedModel):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='reading_streak')
    current_streak = models.PositiveIntegerField(default=0)
    longest_streak = models.PositiveIntegerField(default=0)
    last_logged_date = models.DateField(null=True, blank=True)

    def __str__(self):
        return f"{self.user.username}'s Streak: {self.current_streak}"

class ReadingChallenge(TimeStampedModel):
    name = models.CharField(max_length=200)
    description = models.TextField()
    target_value = models.PositiveIntegerField()
    start_date = models.DateField()
    end_date = models.DateField()

    def __str__(self):
        return self.name

class ChallengeProgress(TimeStampedModel):
    challenge = models.ForeignKey('ReadingChallenge', on_delete=models.CASCADE, related_name='progress')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    current_value = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = ('challenge', 'user')

    def __str__(self):
        return f"{self.user.username} progress in {self.challenge.name}"

class VolunteerShift(TimeStampedModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='volunteer_shifts')
    branch = models.ForeignKey('BranchLocation', on_delete=models.CASCADE)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    role = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.user.username} shift at {self.branch.name}"

