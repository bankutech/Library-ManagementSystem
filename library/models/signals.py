from django.contrib.auth import get_user_model
User = get_user_model()
from .users import UserProfile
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

def isbn_validator(value):
    isbn = value.replace("-", "").replace(" ", "")
    
    if len(isbn) == 10:
        if not isbn[:-1].isdigit() or not (isbn[-1].isdigit() or isbn[-1].upper() == 'X'):
            raise ValidationError("Invalid ISBN-10 format.")
            
        total = sum(int(isbn[i]) * (10 - i) for i in range(9))
        total += 10 if isbn[-1].upper() == 'X' else int(isbn[-1])
            
        if total % 11 != 0:
            raise ValidationError("Invalid ISBN-10 checksum.")
            
    elif len(isbn) == 13:
        if not isbn.isdigit():
            raise ValidationError("Invalid ISBN-13 format.")
            
        total = sum(int(isbn[i]) * (1 if i % 2 == 0 else 3) for i in range(12))
        check_digit = 10 - (total % 10)
        if check_digit == 10:
            check_digit = 0
            
        if check_digit != int(isbn[-1]):
            raise ValidationError("Invalid ISBN-13 checksum.")
    else:
        raise ValidationError("ISBN must be exactly 10 or 13 digits long.")

class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        abstract = True

class Category(TimeStampedModel):
    name = models.CharField(max_length=100, unique=True)
    
    class Meta:
        verbose_name_plural = "Categories"
        
    def __str__(self):
        return self.name

class Author(TimeStampedModel):
    name = models.CharField(max_length=255, db_index=True)
    bio = models.TextField(blank=True)
    birth_date = models.DateField(null=True, blank=True)
    
    def __str__(self):
        return self.name

class Series(TimeStampedModel):
    name = models.CharField(max_length=255, unique=True)
    description = models.TextField(blank=True)
    
    class Meta:
        verbose_name_plural = "Series"
        
    def __str__(self):
        return self.name

class Tag(TimeStampedModel):
    name = models.CharField(max_length=50, unique=True)
    
    def __str__(self):
        return self.name

class Book(TimeStampedModel):
    title = models.CharField(max_length=255, db_index=True)
    author = models.CharField(max_length=255, db_index=True, help_text="Legacy author name string")
    author_profile = models.ForeignKey(Author, on_delete=models.SET_NULL, null=True, blank=True, related_name='books')
    isbn = models.CharField(max_length=17, unique=True, validators=[isbn_validator])
    
    publication_date = models.DateField()
    cover_image = models.ImageField(upload_to='covers/', null=True, blank=True)
    
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, related_name='books')
    series = models.ForeignKey(Series, on_delete=models.SET_NULL, null=True, blank=True, related_name='books')
    series_number = models.PositiveIntegerField(null=True, blank=True)
    tags = models.ManyToManyField(Tag, blank=True, related_name='books')
    
    is_active = models.BooleanField(default=True)
    
    # Recommendation Engine
    embedding_vector = models.JSONField(null=True, blank=True, help_text="Mocked vector embedding for recommendation engine")

    def __str__(self):
        return self.title
        
    def get_absolute_url(self):
        return reverse('book_detail', args=[str(self.id)])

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

class BookReview(TimeStampedModel):
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='reviews')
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
    if request:
        ip_address = request.META.get('REMOTE_ADDR')
        user_agent = request.META.get('HTTP_USER_AGENT', '')[:255]
        UserActivityLog.objects.create(
            user=user,
            action='LOGIN',
            ip_address=ip_address,
            user_agent=user_agent
        )

class BranchLocation(TimeStampedModel):
    name = models.CharField(max_length=100, unique=True)
    address = models.TextField(blank=True)
    
    def __str__(self):
        return self.name

class BookFormat(TimeStampedModel):
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='digital_formats')
    format_type = models.CharField(max_length=10, choices=[('PDF', 'PDF'), ('EPUB', 'EPUB'), ('AUDIO', 'Audiobook')])
    file = models.FileField(upload_to='digital_books/')
    
    def __str__(self):
        return f"{self.book.title} ({self.format_type})"

class BookCopy(TimeStampedModel):
    STATUS_CHOICES = [
        ('AVAILABLE', 'Available'),
        ('CHECKED_OUT', 'Checked Out'),
        ('MAINTENANCE', 'Maintenance'),
        ('LOST', 'Lost'),
    ]
    CONDITION_CHOICES = [
        ('NEW', 'New'),
        ('GOOD', 'Good'),
        ('FAIR', 'Fair'),
        ('POOR', 'Poor'),
    ]
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='copies')
    inventory_id = models.CharField(max_length=50, unique=True, blank=True, help_text="Unique barcode or inventory ID for this specific copy.")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='AVAILABLE')
    condition = models.CharField(max_length=20, choices=CONDITION_CHOICES, default='NEW')
    
    branch = models.ForeignKey(BranchLocation, on_delete=models.SET_NULL, null=True, blank=True, related_name='copies')
    aisle = models.CharField(max_length=20, blank=True)
    shelf = models.CharField(max_length=20, blank=True)

    def save(self, *args, **kwargs):
        if not self.inventory_id:
            self.inventory_id = f"LIB-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.book.title} ({self.inventory_id})"

def get_default_due_date():
    return timezone.now().date() + timedelta(days=7)

class BorrowRecord(TimeStampedModel):
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='borrows')
    student = models.ForeignKey(User, on_delete=models.CASCADE)
    borrow_date = models.DateField(auto_now_add=True)
    due_date = models.DateField(default=get_default_due_date)
    return_date = models.DateField(null=True, blank=True)
    fine_paid = models.BooleanField(default=False)
    lost_fee = models.DecimalField(max_digits=6, decimal_places=2, default=0.00)
    renewals = models.PositiveIntegerField(default=0)
    
    @property
    def fine_amount(self):
        end_date = self.return_date if self.return_date else timezone.now().date()
        base_fine = 0.0
        if end_date > self.due_date:
            days_late = (end_date - self.due_date).days
            base_fine = round(days_late * 0.50, 2)
        return float(self.lost_fee) + base_fine

    def __str__(self):
        return f"{self.student.username} borrowed {self.book.title}"

class Reservation(TimeStampedModel):
    STATUS_CHOICES = [
        ('WAITING', 'Waiting'),
        ('READY', 'Ready for Pickup'),
        ('FULFILLED', 'Fulfilled'),
        ('CANCELLED', 'Cancelled'),
    ]
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='reservations')
    student = models.ForeignKey(User, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='WAITING')
    position = models.PositiveIntegerField(default=1) # Position in the queue
    
    class Meta:
        ordering = ['position']
        
    def __str__(self):
        return f"{self.student.username} reserved {self.book.title}"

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
    badge = models.ForeignKey(Badge, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('user', 'badge')

    def __str__(self):
        return f"{self.user.username} earned {self.badge.name}"

class ReadingList(TimeStampedModel):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reading_lists')
    books = models.ManyToManyField(Book, related_name='reading_lists', blank=True)
    is_public = models.BooleanField(default=True)

    def __str__(self):
        return self.name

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

class WebhookEndpoint(TimeStampedModel):
    url = models.URLField(help_text="The URL to send webhook payloads to")
    secret_key = models.CharField(max_length=64, blank=True, help_text="Used for HMAC signature (optional)")
    events = models.CharField(max_length=255, help_text="Comma-separated list of events (e.g., book_created, user_joined)")
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return f"Webhook to {self.url}"


# --- NEW 50 FEATURES PHASE 1 MODELS ---

class BookConditionAudit(TimeStampedModel):
    copy = models.ForeignKey(BookCopy, on_delete=models.CASCADE, related_name='audits')
    auditor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    condition = models.CharField(max_length=20, choices=BookCopy.CONDITION_CHOICES)
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"Audit for {self.copy.inventory_id} - {self.condition}"

class BookTransfer(TimeStampedModel):
    copy = models.ForeignKey(BookCopy, on_delete=models.CASCADE, related_name='transfers')
    from_branch = models.ForeignKey(BranchLocation, on_delete=models.CASCADE, related_name='transfers_out')
    to_branch = models.ForeignKey(BranchLocation, on_delete=models.CASCADE, related_name='transfers_in')
    status = models.CharField(max_length=20, default='PENDING')

    def __str__(self):
        return f"Transfer of {self.copy.inventory_id} to {self.to_branch.name}"

class CuratedCollection(TimeStampedModel):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    books = models.ManyToManyField(Book, related_name='collections')
    curator = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)

    def __str__(self):
        return self.name

class BookClub(TimeStampedModel):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='owned_clubs')
    is_private = models.BooleanField(default=False)
    max_members = models.PositiveIntegerField(default=50)

    def __str__(self):
        return self.name

class ClubMember(TimeStampedModel):
    club = models.ForeignKey(BookClub, on_delete=models.CASCADE, related_name='members')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='club_memberships')
    role = models.CharField(max_length=20, default='MEMBER')

    class Meta:
        unique_together = ('club', 'user')

    def __str__(self):
        return f"{self.user.username} in {self.club.name}"

class DiscussionThread(TimeStampedModel):
    club = models.ForeignKey(BookClub, on_delete=models.CASCADE, related_name='threads')
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    content = models.TextField()

    def __str__(self):
        return self.title

class ThreadComment(TimeStampedModel):
    thread = models.ForeignKey(DiscussionThread, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField()

    def __str__(self):
        return f"Comment by {self.author.username} on {self.thread.title}"

class ReviewComment(TimeStampedModel):
    review = models.ForeignKey(BookReview, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField()

    def __str__(self):
        return f"Comment by {self.author.username} on review {self.review.id}"

class UserMessage(TimeStampedModel):
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    receiver = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_messages')
    content = models.TextField()
    is_read = models.BooleanField(default=False)

    def __str__(self):
        return f"Message from {self.sender.username} to {self.receiver.username}"

class ReadingListCollaborator(TimeStampedModel):
    reading_list = models.ForeignKey(ReadingList, on_delete=models.CASCADE, related_name='collaborators')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    can_edit = models.BooleanField(default=True)

    class Meta:
        unique_together = ('reading_list', 'user')

    def __str__(self):
        return f"{self.user.username} collaborates on {self.reading_list.name}"

class LibraryEvent(TimeStampedModel):
    title = models.CharField(max_length=200)
    description = models.TextField()
    event_type = models.CharField(max_length=50, blank=True)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    branch = models.ForeignKey(BranchLocation, on_delete=models.SET_NULL, null=True, blank=True)
    capacity = models.PositiveIntegerField(default=50)

    def __str__(self):
        return self.title

class EventRegistration(TimeStampedModel):
    event = models.ForeignKey(LibraryEvent, on_delete=models.CASCADE, related_name='registrations')
    user = models.ForeignKey(User, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('event', 'user')

    def __str__(self):
        return f"{self.user.username} registered for {self.event.title}"

class EventWaitlist(TimeStampedModel):
    event = models.ForeignKey(LibraryEvent, on_delete=models.CASCADE, related_name='waitlist')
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
    poll = models.ForeignKey(Poll, on_delete=models.CASCADE, related_name='votes')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    option_text = models.CharField(max_length=255)

    class Meta:
        unique_together = ('poll', 'user')

    def __str__(self):
        return f"{self.user.username} voted on {self.poll.question}"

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
    challenge = models.ForeignKey(ReadingChallenge, on_delete=models.CASCADE, related_name='progress')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    current_value = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = ('challenge', 'user')

    def __str__(self):
        return f"{self.user.username} progress in {self.challenge.name}"

class AvatarTheme(TimeStampedModel):
    name = models.CharField(max_length=100)
    css_class = models.CharField(max_length=100)
    required_books = models.PositiveIntegerField(default=0)

    def __str__(self):
        return self.name

class FinePayment(TimeStampedModel):
    borrow_record = models.ForeignKey(BorrowRecord, on_delete=models.CASCADE, related_name='payments')
    amount = models.DecimalField(max_digits=6, decimal_places=2)
    stripe_payment_intent_id = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=20, default='PENDING')

    def __str__(self):
        return f"Payment of {self.amount} for {self.borrow_record.id}"

class VolunteerShift(TimeStampedModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='volunteer_shifts')
    branch = models.ForeignKey(BranchLocation, on_delete=models.CASCADE)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    role = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.user.username} shift at {self.branch.name}"

class NotificationTemplate(TimeStampedModel):
    name = models.CharField(max_length=100, unique=True)
    subject = models.CharField(max_length=200)
    body = models.TextField()

    def __str__(self):
        return self.name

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
