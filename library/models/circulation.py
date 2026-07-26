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

class BranchLocation(TimeStampedModel):
    name = models.CharField(max_length=100, unique=True)
    address = models.TextField(blank=True)
    
    def __str__(self):
        return self.name

class BookFormat(TimeStampedModel):
    book = models.ForeignKey('Book', on_delete=models.CASCADE, related_name='digital_formats')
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
    book = models.ForeignKey('Book', on_delete=models.CASCADE, related_name='copies')
    inventory_id = models.CharField(max_length=50, unique=True, blank=True, help_text="Unique barcode or inventory ID for this specific copy.")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='AVAILABLE')
    condition = models.CharField(max_length=20, choices=CONDITION_CHOICES, default='NEW')
    
    branch = models.ForeignKey('BranchLocation', on_delete=models.SET_NULL, null=True, blank=True, related_name='copies')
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

def get_default_due_date():
    return timezone.now().date() + timedelta(days=7)

class BorrowRecord(TimeStampedModel):
    book = models.ForeignKey('Book', on_delete=models.CASCADE, related_name='borrows')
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

    @property
    def days_overdue(self):
        today = timezone.now().date()
        if self.return_date is None and today > self.due_date:
            return (today - self.due_date).days
        return 0

    def __str__(self):
        return f"{self.student.username} borrowed {self.book.title}"

class Reservation(TimeStampedModel):
    STATUS_CHOICES = [
        ('WAITING', 'Waiting'),
        ('READY', 'Ready for Pickup'),
        ('FULFILLED', 'Fulfilled'),
        ('CANCELLED', 'Cancelled'),
    ]
    book = models.ForeignKey('Book', on_delete=models.CASCADE, related_name='reservations')
    student = models.ForeignKey(User, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='WAITING')
    position = models.PositiveIntegerField(default=1) # Position in the queue
    
    class Meta:
        ordering = ['position']
        
    def __str__(self):
        return f"{self.student.username} reserved {self.book.title}"

class FinePayment(TimeStampedModel):
    borrow_record = models.ForeignKey('BorrowRecord', on_delete=models.CASCADE, related_name='payments')
    amount = models.DecimalField(max_digits=6, decimal_places=2)
    stripe_payment_intent_id = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=20, default='PENDING')

    def __str__(self):
        return f"Payment of {self.amount} for {self.borrow_record.id}"

class BookConditionAudit(TimeStampedModel):
    copy = models.ForeignKey('BookCopy', on_delete=models.CASCADE, related_name='audits')
    auditor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    condition = models.CharField(max_length=20, choices=BookCopy.CONDITION_CHOICES)
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"Audit for {self.copy.inventory_id} - {self.condition}"

class BookTransfer(TimeStampedModel):
    copy = models.ForeignKey('BookCopy', on_delete=models.CASCADE, related_name='transfers')
    from_branch = models.ForeignKey('BranchLocation', on_delete=models.CASCADE, related_name='transfers_out')
    to_branch = models.ForeignKey('BranchLocation', on_delete=models.CASCADE, related_name='transfers_in')
    status = models.CharField(max_length=20, default='PENDING')

    def __str__(self):
        return f"Transfer of {self.copy.inventory_id} to {self.to_branch.name}"

class CuratedCollection(TimeStampedModel):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    books = models.ManyToManyField('Book', related_name='collections')
    curator = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)

    def __str__(self):
        return self.name

