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

class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    keep_reading_history = models.BooleanField(default=True, help_text="Keep a record of books you've returned.")
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)
    bio = models.TextField(blank=True, default='')
    
    def __str__(self):
        return f"{self.user.username}'s Profile"

from django.db.models.signals import post_save
from django.dispatch import receiver

@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    if hasattr(instance, 'profile'):
        instance.profile.save()

class UserActivityLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='activity_logs')
    action = models.CharField(max_length=50) # e.g., 'login', 'borrow', 'return'
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        indexes = [
            models.Index(fields=['user', 'timestamp']),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.action} at {self.timestamp}"

class LoginHistory(TimeStampedModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='login_history')
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)

    def __str__(self):
        return f"Login for {self.user.username} at {self.created_at}"

class PinnedNavItem(TimeStampedModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='pinned_navs')
    url_name = models.CharField(max_length=100)
    display_name = models.CharField(max_length=100)
    icon_svg = models.TextField(blank=True)
    position = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['position']
        unique_together = ('user', 'url_name')

    def __str__(self):
        return f"{self.user.username} pinned {self.display_name}"

class AvatarTheme(TimeStampedModel):
    name = models.CharField(max_length=100)
    css_class = models.CharField(max_length=100)
    required_books = models.PositiveIntegerField(default=0)

    def __str__(self):
        return self.name

