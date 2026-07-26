from django import forms
from .models import Book

class BookForm(forms.ModelForm):
    class Meta:
        model = Book
        fields = ['title', 'author', 'isbn', 'publication_date', 'category', 'cover_image', 'tags', 'series', 'author_profile']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'input-field'}),
            'author': forms.TextInput(attrs={'class': 'input-field'}),
            'isbn': forms.TextInput(attrs={'class': 'input-field'}),
            'publication_date': forms.DateInput(attrs={'type': 'date', 'class': 'input-field'}),
            'category': forms.Select(attrs={'class': 'input-field'}),
            'cover_image': forms.FileInput(attrs={'class': 'input-field'}),
            'tags': forms.SelectMultiple(attrs={'class': 'input-field'}),
            'series': forms.TextInput(attrs={'class': 'input-field'}),
            'author_profile': forms.Select(attrs={'class': 'input-field'}),
        }

from django.contrib.auth import get_user_model
User = get_user_model()

class UserAndProfileForm(forms.ModelForm):
    bio = forms.CharField(widget=forms.Textarea(attrs={'class': 'input-field', 'rows': 4}), required=False)

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'input-field'}),
            'last_name': forms.TextInput(attrs={'class': 'input-field'}),
            'email': forms.EmailInput(attrs={'class': 'input-field'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and hasattr(self.instance, 'profile'):
            self.fields['bio'].initial = self.instance.profile.bio

    def save(self, commit=True):
        user = super().save(commit=commit)
        if hasattr(user, 'profile'):
            user.profile.bio = self.cleaned_data.get('bio', '')
            if commit:
                user.profile.save()
        return user
