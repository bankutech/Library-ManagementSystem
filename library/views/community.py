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

class NewFeaturesDashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'library/new_features_dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        from library.models import ReadingStreak
        streak, _ = ReadingStreak.objects.get_or_create(user=self.request.user)
        context['reading_streak'] = streak
        return context

class TogglePinView(LoginRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        url_name = request.POST.get('url_name')
        display_name = request.POST.get('display_name')
        icon_svg = request.POST.get('icon_svg', '')
        
        if not url_name or not display_name:
            return JsonResponse({'status': 'error', 'message': 'Missing data'}, status=400)
            
        pin, created = PinnedNavItem.objects.get_or_create(
            user=request.user,
            url_name=url_name,
            defaults={'display_name': display_name, 'icon_svg': icon_svg}
        )
        
        if not created:
            pin.delete()
            return JsonResponse({'status': 'unpinned'})
        return JsonResponse({'status': 'pinned'})

class CommunityDashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'library/community_dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        from library.models import BookClub, LibraryEvent, Poll, ClubMember, PollVote
        context['book_clubs'] = BookClub.objects.all().order_by('-created_at')[:5]
        # Fixed: LibraryEvent uses start_time, not date
        context['events'] = LibraryEvent.objects.filter(start_time__gte=timezone.now()).order_by('start_time')[:5]
        polls = Poll.objects.filter(is_active=True).order_by('-created_at')[:3]
        context['polls'] = polls
        # Pass user's club memberships and poll votes for UI state
        if self.request.user.is_authenticated:
            context['user_club_ids'] = set(ClubMember.objects.filter(user=self.request.user).values_list('club_id', flat=True))
            context['user_voted_poll_ids'] = set(PollVote.objects.filter(user=self.request.user).values_list('poll_id', flat=True))
        else:
            context['user_club_ids'] = set()
            context['user_voted_poll_ids'] = set()
        return context

class JoinBookClubView(LoginRequiredMixin, View):
    def post(self, request, pk):
        from library.models import BookClub, ClubMember
        club = get_object_or_404(BookClub, pk=pk)
        if club.is_private:
            messages.error(request, "This club is private. Request an invitation.")
        elif ClubMember.objects.filter(club=club, user=request.user).exists():
            messages.info(request, f"You are already a member of '{club.name}'.")
        elif club.members.count() >= club.max_members:
            messages.error(request, f"'{club.name}' is full.")
        else:
            ClubMember.objects.create(club=club, user=request.user)
            messages.success(request, f"Welcome to '{club.name}'!")
        return redirect('community_dashboard')

class VotePollView(LoginRequiredMixin, View):
    def post(self, request, pk):
        from library.models import Poll, PollVote
        poll = get_object_or_404(Poll, pk=pk, is_active=True)
        option_text = request.POST.get('option_text', '').strip()
        if not option_text:
            messages.error(request, "Please select an option.")
            return redirect('community_dashboard')
        if PollVote.objects.filter(poll=poll, user=request.user).exists():
            messages.warning(request, "You have already voted on this poll.")
        else:
            PollVote.objects.create(poll=poll, user=request.user, option_text=option_text)
            messages.success(request, f"Vote recorded: '{option_text}'")
        return redirect('community_dashboard')

