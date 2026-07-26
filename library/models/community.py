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

class BookReview(TimeStampedModel):
    book = models.ForeignKey('Book', on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews')
    rating = models.IntegerField(choices=[(i, str(i)) for i in range(1, 6)])
    review_text = models.TextField(blank=True)
    upvotes = models.ManyToManyField(User, related_name='upvoted_reviews', blank=True)
    downvotes = models.ManyToManyField(User, related_name='downvoted_reviews', blank=True)

    class Meta:
        unique_together = ('book', 'user')

    def __str__(self):
        return f"{self.user.username}'s review of {self.book.title} ({self.rating}/5)"

    @property
    def score(self):
        return self.upvotes.count() - self.downvotes.count()

from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver

@receiver(user_logged_in)
def log_user_login(sender, request, user, **kwargs):
    from .users import UserActivityLog
    if request:
        ip_address = request.META.get('REMOTE_ADDR')
        user_agent = request.META.get('HTTP_USER_AGENT', '')[:255]
        UserActivityLog.objects.create(
            user=user,
            action='LOGIN',
            ip_address=ip_address,
            user_agent=user_agent
        )

class ReviewComment(TimeStampedModel):
    review = models.ForeignKey('BookReview', on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField()

    def __str__(self):
        return f"Comment by {self.author.username} on review {self.review.id}"

class BookClub(TimeStampedModel):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='owned_clubs')
    is_private = models.BooleanField(default=False)
    max_members = models.PositiveIntegerField(default=50)

    def __str__(self):
        return self.name

class ClubMember(TimeStampedModel):
    club = models.ForeignKey('BookClub', on_delete=models.CASCADE, related_name='members')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='club_memberships')
    role = models.CharField(max_length=20, default='MEMBER')

    class Meta:
        unique_together = ('club', 'user')

    def __str__(self):
        return f"{self.user.username} in {self.club.name}"

class DiscussionThread(TimeStampedModel):
    club = models.ForeignKey('BookClub', on_delete=models.CASCADE, related_name='threads')
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    content = models.TextField()

    def __str__(self):
        return self.title

class ThreadComment(TimeStampedModel):
    thread = models.ForeignKey('DiscussionThread', on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField()

    def __str__(self):
        return f"Comment by {self.author.username} on {self.thread.title}"

class UserMessage(TimeStampedModel):
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    receiver = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_messages')
    content = models.TextField()
    is_read = models.BooleanField(default=False)

    def __str__(self):
        return f"Message from {self.sender.username} to {self.receiver.username}"

class LibraryEvent(TimeStampedModel):
    title = models.CharField(max_length=200)
    description = models.TextField()
    event_type = models.CharField(max_length=50, blank=True)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    branch = models.ForeignKey('BranchLocation', on_delete=models.SET_NULL, null=True, blank=True)
    capacity = models.PositiveIntegerField(default=50)

    def __str__(self):
        return self.title

class EventRegistration(TimeStampedModel):
    event = models.ForeignKey('LibraryEvent', on_delete=models.CASCADE, related_name='registrations')
    user = models.ForeignKey(User, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('event', 'user')

    def __str__(self):
        return f"{self.user.username} registered for {self.event.title}"

class EventWaitlist(TimeStampedModel):
    event = models.ForeignKey('LibraryEvent', on_delete=models.CASCADE, related_name='waitlist')
    user = models.ForeignKey(User, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('event', 'user')

    def __str__(self):
        return f"{self.user.username} waitlisted for {self.event.title}"

class Poll(TimeStampedModel):
    question = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.question

class PollVote(TimeStampedModel):
    poll = models.ForeignKey('Poll', on_delete=models.CASCADE, related_name='votes')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    option_text = models.CharField(max_length=255)

    class Meta:
        unique_together = ('poll', 'user')

    def __str__(self):
        return f"{self.user.username} voted on {self.poll.question}"

class ReadingList(TimeStampedModel):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reading_lists')
    books = models.ManyToManyField('Book', related_name='reading_lists', blank=True)
    is_public = models.BooleanField(default=True)

    def __str__(self):
        return self.name

class ReadingListCollaborator(TimeStampedModel):
    reading_list = models.ForeignKey('ReadingList', on_delete=models.CASCADE, related_name='collaborators')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    can_edit = models.BooleanField(default=True)

    class Meta:
        unique_together = ('reading_list', 'user')

    def __str__(self):
        return f"{self.user.username} collaborates on {self.reading_list.name}"

class UserFollow(TimeStampedModel):
    follower = models.ForeignKey(User, on_delete=models.CASCADE, related_name='following')
    following = models.ForeignKey(User, on_delete=models.CASCADE, related_name='followers')

    class Meta:
        unique_together = ('follower', 'following')

    def __str__(self):
        return f"{self.follower.username} follows {self.following.username}"

class Notification(TimeStampedModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    link = models.CharField(max_length=255, blank=True, null=True, help_text="Optional URL to redirect to when clicked")

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Notification for {self.user.username}: {self.title}"

class NotificationTemplate(TimeStampedModel):
    name = models.CharField(max_length=100, unique=True)
    subject = models.CharField(max_length=200)
    body = models.TextField()

    def __str__(self):
        return self.name

class WebhookEndpoint(TimeStampedModel):
    url = models.URLField(help_text="The URL to send webhook payloads to")
    secret_key = models.CharField(max_length=64, blank=True, help_text="Used for HMAC signature (optional)")
    events = models.CharField(max_length=255, help_text="Comma-separated list of events (e.g., book_created, user_joined)")
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return f"Webhook to {self.url}"


# --- NEW 50 FEATURES PHASE 1 MODELS ---

