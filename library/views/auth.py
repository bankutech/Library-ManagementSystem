from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, View, TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q
from django.db import transaction
from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse
from library.models import Book, BorrowRecord, ReadingList, Badge, UserBadge, UserFollow, Notification, PinnedNavItem, BookReview, ReadingGoal, BookCopy, Category, Author, Tag, BookClub, LibraryEvent, Poll, UserProfile
from library.forms import BookForm
import csv
import io
from django.contrib import messages
from django.shortcuts import redirect
from django.views.generic import FormView
from django import forms
from django.core.mail import send_mail
from django.conf import settings
from django.http import HttpResponse
import stripe
from django.conf import settings
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.http import JsonResponse

class SignUpView(CreateView):
    form_class = UserCreationForm
    success_url = reverse_lazy('login')
    template_name = 'registration/signup.html'

from library.forms import UserAndProfileForm

class UserProfileUpdateView(LoginRequiredMixin, UpdateView):
    model = get_user_model()
    form_class = UserAndProfileForm
    template_name = 'library/profile_edit.html'
    success_url = reverse_lazy('my_books')
    
    def get_object(self, queryset=None):
        return self.request.user

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        for field in form.fields.values():
            field.widget.attrs.update({'class': 'input-field'})
        return form
        
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        from django import forms
        class ProfileForm(forms.ModelForm):
            target_books = forms.IntegerField(
                min_value=1, 
                initial=20, 
                label="Reading Goal (Books per Year)",
                widget=forms.NumberInput(attrs={'class': 'input-field'})
            )
            class Meta:
                from library.models import UserProfile
                model = UserProfile
                fields = ['bio', 'avatar', 'keep_reading_history']
                widgets = {
                    'bio': forms.Textarea(attrs={'rows': 3, 'class': 'input-field', 'placeholder': 'Tell others about yourself...'}),
                    'avatar': forms.FileInput(attrs={'class': 'input-field', 'style': 'background: var(--bg-app); border: none;'}),
                }
        
        goal, _ = ReadingGoal.objects.get_or_create(user=self.request.user, defaults={'year': timezone.now().year, 'target_books': 20})
        from library.models import UserProfile
        profile, _ = UserProfile.objects.get_or_create(user=self.request.user)

        if self.request.POST:
            context['profile_form'] = ProfileForm(self.request.POST, self.request.FILES, instance=profile)
        else:
            context['profile_form'] = ProfileForm(instance=profile, initial={'target_books': goal.target_books})
        return context

    def form_valid(self, form):
        context = self.get_context_data()
        profile_form = context['profile_form']
        if profile_form.is_valid():
            profile_form.save()
            goal, _ = ReadingGoal.objects.get_or_create(user=self.request.user, defaults={'year': timezone.now().year, 'target_books': 20})
            goal.target_books = profile_form.cleaned_data['target_books']
            goal.save()
            messages.success(self.request, "Profile updated successfully.")
            return super().form_valid(form)
        else:
            return self.render_to_response(self.get_context_data(form=form))

class TogglePrivacyView(LoginRequiredMixin, View):
    def post(self, request):
        from library.models import UserProfile
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        profile.keep_reading_history = not profile.keep_reading_history
        profile.save()
        messages.success(request, f"Reading history is now {'enabled' if profile.keep_reading_history else 'disabled'}.")
        return redirect('my_books')

class FollowUserView(LoginRequiredMixin, View):
    def post(self, request, user_id):
        from django.contrib.auth import get_user_model
        User = get_user_model()
        user_to_follow = get_object_or_404(User, pk=user_id)
        if request.user != user_to_follow:
            from library.models import UserFollow
            UserFollow.objects.get_or_create(follower=request.user, following=user_to_follow)
            messages.success(request, f"You are now following {user_to_follow.username}.")
        return redirect('user_profile', pk=user_id)

class UnfollowUserView(LoginRequiredMixin, View):
    def post(self, request, user_id):
        from django.contrib.auth import get_user_model
        User = get_user_model()
        user_to_unfollow = get_object_or_404(User, pk=user_id)
        from library.models import UserFollow
        UserFollow.objects.filter(follower=request.user, following=user_to_unfollow).delete()
        messages.success(request, f"You have unfollowed {user_to_unfollow.username}.")
        return redirect('user_profile', pk=user_id)

class NotificationListView(LoginRequiredMixin, ListView):
    model = Notification
    template_name = 'library/notification_list.html'
    context_object_name = 'notifications'
    
    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user)

class MarkNotificationReadView(LoginRequiredMixin, View):
    def post(self, request, pk):
        notif = get_object_or_404(Notification, pk=pk, user=request.user)
        notif.is_read = True
        notif.save()
        
        # If they came from the dropdown, maybe redirect back to referrer
        referer = request.META.get('HTTP_REFERER')
        if referer:
            return redirect(referer)
        return redirect('notifications')

class UserProfileView(DetailView):
    model = get_user_model()
    template_name = 'library/user_profile.html'
    context_object_name = 'profile_user'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        from library.models import UserFollow, UserBadge, ReadingStreak
        context['followers_count'] = UserFollow.objects.filter(following=self.object).count()
        context['following_count'] = UserFollow.objects.filter(follower=self.object).count()
        if self.request.user.is_authenticated:
            context['is_following'] = UserFollow.objects.filter(follower=self.request.user, following=self.object).exists()
            
        context['user_badges'] = UserBadge.objects.filter(user=self.object)
        streak = ReadingStreak.objects.filter(user=self.object).first()
        context['reading_streak'] = streak
        return context

