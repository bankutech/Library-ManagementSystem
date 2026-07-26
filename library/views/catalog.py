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
from .admin import AdminRequiredMixin
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.http import JsonResponse

class BookListView(ListView):
    model = Book
    template_name = 'library/book_list.html'
    context_object_name = 'books'
    paginate_by = 9

    def get_queryset(self):
        from django.db.models import Count, Q
        queryset = super().get_queryset().filter(is_active=True)
        queryset = queryset.annotate(
            available_copies=Count('copies', filter=Q(copies__status='AVAILABLE')),
            total_borrows=Count('borrows')
        )
        
        query = self.request.GET.get('q')
        category_id = self.request.GET.get('category')
        author_id = self.request.GET.get('author')
        year = self.request.GET.get('year')
        tag = self.request.GET.get('tag')
        sort = self.request.GET.get('sort', 'az')
        
        if query:
            # Advanced multi-field word search
            words = [w for w in query.split() if len(w) > 1] # ignore single chars
            if not words:
                words = [query]
                
            for word in words:
                queryset = queryset.filter(
                    Q(title__icontains=word) | 
                    Q(author__icontains=word) |
                    Q(author_profile__name__icontains=word) |
                    Q(tags__name__icontains=word) |
                    Q(isbn__icontains=word)
                )
            queryset = queryset.distinct()
        if category_id:
            queryset = queryset.filter(category_id=category_id)
        if author_id:
            queryset = queryset.filter(author_profile_id=author_id)
        if year:
            queryset = queryset.filter(publication_date__year=year)
        if tag:
            queryset = queryset.filter(tags__name__iexact=tag)
            
        if sort == 'newest':
            queryset = queryset.order_by('-created_at')
        elif sort == 'popular':
            queryset = queryset.order_by('-total_borrows', 'title')
        else: # az
            queryset = queryset.order_by('title')
            
        return queryset

    def get_context_data(self, **kwargs):
        from library.models import Category, Author, Tag
        context = super().get_context_data(**kwargs)
        context['search_query'] = self.request.GET.get('q', '')
        context['categories'] = Category.objects.all().order_by('name')
        context['authors'] = Author.objects.all().order_by('name')
        context['tags'] = Tag.objects.all().order_by('name')
        context['current_category'] = self.request.GET.get('category', '')
        context['current_author'] = self.request.GET.get('author', '')
        context['current_year'] = self.request.GET.get('year', '')
        context['current_tag'] = self.request.GET.get('tag', '')
        context['current_sort'] = self.request.GET.get('sort', 'az')
        
        # Build years list (just extracting distinct years from books)
        from django.db.models.functions import ExtractYear
        years = Book.objects.filter(is_active=True).annotate(year=ExtractYear('publication_date')).values_list('year', flat=True).distinct().order_by('-year')
        context['years'] = [y for y in years if y is not None]
        
        # Only show trending and new arrivals if no search/filter is active and we are on page 1
        is_filtered = any([context['search_query'], context['current_category'], context['current_author'], context['current_year'], context['current_tag']])
        page = self.request.GET.get('page', '1')
        
        if not is_filtered and page == '1':
            from django.db.models import Count
            base_qs = Book.objects.filter(is_active=True)
            context['new_arrivals'] = base_qs.order_by('-created_at')[:4]
            context['trending_books'] = base_qs.annotate(total_borrows=Count('borrows')).order_by('-total_borrows', 'title')[:4]
            
        return context

class BookDetailView(DetailView):
    model = Book
    template_name = 'library/book_detail.html'
    context_object_name = 'book'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Pass the number of available physical copies
        available_copies = self.object.copies.filter(status='AVAILABLE').count()
        context['available_copies'] = available_copies
        
        if self.request.user.is_authenticated:
            context['user_reading_lists'] = self.request.user.reading_lists.all()
        
        # Similar Books Recommendation Engine (by category and author)
        similar_books = Book.objects.filter(is_active=True).exclude(id=self.object.id)
        from django.db.models import Count, Q
        
        # Score books based on matching category, author, or tags
        similar_query = Q()
        if self.object.category_id:
            similar_query |= Q(category_id=self.object.category_id)
        if self.object.author_profile_id:
            similar_query |= Q(author_profile_id=self.object.author_profile_id)
        
        # Add basic tag matching if they share tags
        tag_ids = self.object.tags.values_list('id', flat=True)
        if tag_ids:
            similar_query |= Q(tags__in=tag_ids)
            
        if similar_query:
            recommended = similar_books.filter(similar_query).annotate(
                match_count=Count('id'),
                total_borrows=Count('borrows')
            ).order_by('-match_count', '-total_borrows').distinct()[:4]
        else:
            recommended = Book.objects.none()
            
        context['similar_books'] = recommended
        return context

class BorrowBookView(LoginRequiredMixin, View):
    def post(self, request, pk):
        from library.services import checkout_book, LibraryServiceException
        
        try:
            book = checkout_book(request.user, pk)
            messages.success(request, f"You have successfully borrowed '{book.title}'.")
        except LibraryServiceException as e:
            messages.error(request, str(e))
            
        return redirect('book_detail', pk=pk)

class ReturnBookView(LoginRequiredMixin, View):
    def post(self, request, pk):
        from library.services import return_book, LibraryServiceException
        
        try:
            book = return_book(request.user, pk)
            messages.success(request, f"'{book.title}' has been successfully returned.")
        except LibraryServiceException as e:
            messages.error(request, str(e))
            
        if request.user.is_staff or request.user.is_superuser:
            next_url = request.POST.get('next', 'book_detail')
            if next_url == 'admin_dashboard':
                return redirect('admin_dashboard')
            return redirect('book_detail', pk=pk)
            
        return redirect('my_books')

class RenewBookView(LoginRequiredMixin, View):
    def post(self, request, pk):
        from library.services import renew_book, LibraryServiceException
        
        try:
            borrow_record = renew_book(request.user, pk)
            messages.success(request, f"Successfully renewed '{borrow_record.book.title}'. New due date is {borrow_record.due_date}.")
        except LibraryServiceException as e:
            messages.error(request, str(e))
            
        return redirect('my_books')

class ReadBookView(LoginRequiredMixin, View):
    def get(self, request, pk):
        book = get_object_or_404(Book, pk=pk)
        record = BorrowRecord.objects.filter(student=request.user, book=book, return_date__isnull=True).first()
        if not record:
            messages.error(request, "You must borrow this book before reading it.")
            return redirect('book_detail', pk=pk)
            
        digital_format = book.digital_formats.first()
        
        return render(request, 'library/digital_reader.html', {
            'book': book,
            'digital_format': digital_format
        })

class DeclareLostBookView(LoginRequiredMixin, View):
    def post(self, request, pk):
        from library.services import declare_lost_book, LibraryServiceException
        
        try:
            borrow_record = declare_lost_book(request.user, pk)
            messages.success(request, f"You have declared '{borrow_record.book.title}' as lost. A $25.00 replacement fee has been added to your account.")
        except LibraryServiceException as e:
            messages.error(request, str(e))
            
        return redirect('my_books')

class JoinWaitlistView(LoginRequiredMixin, View):
    def post(self, request, pk):
        book = get_object_or_404(Book, pk=pk)
        from library.models import Reservation
        
        # Check if they already have a waitlist or borrowed copy
        if Reservation.objects.filter(book=book, student=request.user, status__in=['WAITING', 'READY']).exists():
            messages.error(request, "You are already on the waitlist for this book.")
        elif BorrowRecord.objects.filter(book=book, student=request.user, return_date__isnull=True).exists():
            messages.error(request, "You have already borrowed a copy of this book.")
        else:
            position = Reservation.objects.filter(book=book, status='WAITING').count() + 1
            Reservation.objects.create(book=book, student=request.user, position=position)
            messages.success(request, f"You have joined the waitlist for '{book.title}'. You are #{position} in line.")
            
        return redirect('book_detail', pk=pk)

class BookAutocompleteView(View):
    def get(self, request, *args, **kwargs):
        query = request.GET.get('q', '')
        if len(query) < 2:
            return JsonResponse({'results': []})
            
        from django.db.models import Q
        books = Book.objects.filter(
            Q(title__icontains=query) | Q(author__icontains=query),
            is_active=True
        ).values('id', 'title', 'author')[:10]
        
        results = [
            {'id': b['id'], 'text': f"{b['title']} by {b['author']}"}
            for b in books
        ]
        return JsonResponse({'results': results})

class MyBooksListView(LoginRequiredMixin, ListView):
    model = BorrowRecord
    template_name = 'library/my_books.html'
    context_object_name = 'borrow_records'
    
    def get_queryset(self):
        return BorrowRecord.objects.select_related('book').filter(
            student=self.request.user, 
            return_date__isnull=True
        ).order_by('due_date')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        profile = getattr(self.request.user, 'profile', None)
        keep_history = profile.keep_reading_history if profile else True
        context['keep_history'] = keep_history
        
        if keep_history:
            reading_history = BorrowRecord.objects.select_related('book').filter(
                student=self.request.user, 
                return_date__isnull=False
            ).order_by('-return_date')
            context['reading_history'] = reading_history
        else:
            context['reading_history'] = None
        
        # Calculate total unpaid fines and breakdown
        all_records = BorrowRecord.objects.filter(student=self.request.user)
        total_base_fines = 0.0
        total_lost_fees = 0.0
        for r in all_records:
            if not r.fine_paid:
                fine_amt = r.fine_amount
                if fine_amt > 0:
                    lost = float(r.lost_fee)
                    base = fine_amt - lost
                    total_lost_fees += lost
                    total_base_fines += base

        context['total_fines'] = total_base_fines + total_lost_fees
        context['total_base_fines'] = total_base_fines
        context['total_lost_fees'] = total_lost_fees
        
        return context

class PayFineView(AdminRequiredMixin, View):
    def post(self, request, pk):
        record = get_object_or_404(BorrowRecord, pk=pk)
        if record.fine_amount > 0 and not record.fine_paid:
            record.fine_paid = True
            record.save()
            messages.success(request, f"Fine of ${record.fine_amount} paid successfully.")
        return redirect('admin_dashboard')

class BookReviewCreateView(LoginRequiredMixin, View):
    def post(self, request, pk):
        book = get_object_or_404(Book, pk=pk)
        rating = request.POST.get('rating')
        review_text = request.POST.get('review_text', '')
        
        try:
            rating = int(rating)
            if rating < 1 or rating > 5:
                raise ValueError
        except (ValueError, TypeError):
            messages.error(request, "Invalid rating.")
            return redirect('book_detail', pk=book.id)
            
        review, created = BookReview.objects.update_or_create(
            book=book,
            user=request.user,
            defaults={'rating': rating, 'review_text': review_text}
        )
        messages.success(request, "Review saved successfully.")
        return redirect('book_detail', pk=book.id)

class ReviewVoteView(LoginRequiredMixin, View):
    def post(self, request, pk, vote_type):
        review = get_object_or_404(BookReview, pk=pk)
        if vote_type == 'up':
            if request.user in review.upvotes.all():
                review.upvotes.remove(request.user)
            else:
                review.upvotes.add(request.user)
                review.downvotes.remove(request.user)
        elif vote_type == 'down':
            if request.user in review.downvotes.all():
                review.downvotes.remove(request.user)
            else:
                review.downvotes.add(request.user)
                review.upvotes.remove(request.user)
        return redirect('book_detail', pk=review.book.id)

class ReadingListListView(ListView):
    model = ReadingList
    template_name = 'library/reading_list_list.html'
    context_object_name = 'reading_lists'
    
    def get_queryset(self):
        return ReadingList.objects.filter(is_public=True).order_by('-created_at')

class ReadingListDetailView(DetailView):
    model = ReadingList
    template_name = 'library/reading_list_detail.html'
    context_object_name = 'reading_list'

    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        # Enforce privacy: only owner or admins can view private lists
        if not obj.is_public:
            if not self.request.user.is_authenticated or (obj.user != self.request.user and not self.request.user.is_staff):
                from django.core.exceptions import PermissionDenied
                raise PermissionDenied
        return obj

class ReadingListCreateView(LoginRequiredMixin, CreateView):
    model = ReadingList
    fields = ['name', 'description', 'is_public']
    template_name = 'library/reading_list_form.html'
    success_url = reverse_lazy('my_books')

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)

class ReadingListAddBookView(LoginRequiredMixin, View):
    def post(self, request, pk, book_id):
        reading_list = get_object_or_404(ReadingList, pk=pk, user=request.user)
        book = get_object_or_404(Book, pk=book_id)
        reading_list.books.add(book)
        messages.success(request, f"'{book.title}' added to {reading_list.name}.")
        return redirect('book_detail', pk=book.id)

class CreateStripeCheckoutSessionView(LoginRequiredMixin, View):
    def post(self, request):
        if not settings.STRIPE_SECRET_KEY:
            messages.error(request, "Stripe is not configured.")
            return redirect('my_books')
            
        unpaid_records = BorrowRecord.objects.filter(student=request.user, return_date__isnull=False, fine_paid=False)
        total_fines = sum(r.fine_amount for r in unpaid_records)
        
        if total_fines <= 0:
            messages.error(request, "You have no unpaid fines.")
            return redirect('my_books')
            
        try:
            checkout_session = stripe.checkout.Session.create(
                payment_method_types=['card'],
                line_items=[{
                    'price_data': {
                        'currency': 'usd',
                        'product_data': {
                            'name': 'Library Late Fines',
                        },
                        'unit_amount': int(total_fines * 100), # cents
                    },
                    'quantity': 1,
                }],
                mode='payment',
                success_url=request.build_absolute_uri(reverse_lazy('stripe_success')),
                cancel_url=request.build_absolute_uri(reverse_lazy('stripe_cancel')),
                client_reference_id=str(request.user.id)
            )
            return redirect(checkout_session.url)
        except Exception as e:
            messages.error(request, str(e))
            return redirect('my_books')

class StripeCheckoutSuccessView(LoginRequiredMixin, View):
    def get(self, request):
        # We also use the webhook to be safe, but we can do a quick check here.
        messages.success(request, "Payment successful! Your fines have been cleared.")
        return redirect('my_books')

class StripeCheckoutCancelView(LoginRequiredMixin, View):
    def get(self, request):
        messages.error(request, "Payment cancelled.")
        return redirect('my_books')

class StripeWebhookView(View):
    def post(self, request):
        payload = request.body
        sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
        event = None

        try:
            if settings.STRIPE_WEBHOOK_SECRET:
                event = stripe.Webhook.construct_event(
                    payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
                )
            else:
                return HttpResponse("Missing STRIPE_WEBHOOK_SECRET configuration", status=400)
        except ValueError as e:
            return HttpResponse(status=400)
        except stripe.error.SignatureVerificationError as e:
            return HttpResponse(status=400)

        if event['type'] == 'checkout.session.completed':
            session = event['data']['object']
            user_id = getattr(session, 'client_reference_id', None)
            if not user_id and isinstance(session, dict):
                user_id = session.get('client_reference_id')
            
            if user_id:
                # Mark all unpaid returned fines as paid for this user
                with transaction.atomic():
                    unpaid_records = BorrowRecord.objects.select_for_update().filter(
                        student_id=user_id, 
                        return_date__isnull=False, 
                        fine_paid=False
                    )
                    
                    for record in unpaid_records:
                        if record.fine_amount > 0:
                            record.fine_paid = True
                            record.save()

        return HttpResponse(status=200)

