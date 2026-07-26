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
    author_profile = models.ForeignKey('Author', on_delete=models.SET_NULL, null=True, blank=True, related_name='books')
    isbn = models.CharField(max_length=17, unique=True, validators=[isbn_validator])
    
    publication_date = models.DateField()
    cover_image = models.ImageField(upload_to='covers/', null=True, blank=True)
    
    category = models.ForeignKey('Category', on_delete=models.SET_NULL, null=True, blank=True, related_name='books')
    series = models.ForeignKey('Series', on_delete=models.SET_NULL, null=True, blank=True, related_name='books')
    series_number = models.PositiveIntegerField(null=True, blank=True)
    tags = models.ManyToManyField('Tag', blank=True, related_name='books')
    
    is_active = models.BooleanField(default=True)
    
    # Recommendation Engine
    embedding_vector = models.JSONField(null=True, blank=True, help_text="Mocked vector embedding for recommendation engine")

    def __str__(self):
        return self.title
        
    def get_absolute_url(self):
        return reverse('book_detail', args=[str(self.id)])

