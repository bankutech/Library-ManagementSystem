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

class AdminRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_staff or self.request.user.is_superuser

class SuperuserRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_superuser

class BookCreateView(AdminRequiredMixin, CreateView):
    model = Book
    form_class = BookForm
    template_name = 'library/book_form.html'
    success_url = reverse_lazy('book_list')

class BookUpdateView(AdminRequiredMixin, UpdateView):
    model = Book
    form_class = BookForm
    template_name = 'library/book_form.html'

class BookDeleteView(AdminRequiredMixin, DeleteView):
    model = Book
    template_name = 'library/book_confirm_delete.html'
    success_url = reverse_lazy('book_list')

    def form_valid(self, form):
        success_url = self.get_success_url()
        self.object.is_active = False
        self.object.save()
        return redirect(success_url)

class CsvImportForm(forms.Form):
    csv_file = forms.FileField(label="Select a CSV file")

class BulkImportBooksView(AdminRequiredMixin, FormView):
    template_name = 'library/admin_bulk_import.html'
    form_class = CsvImportForm
    success_url = reverse_lazy('admin_dashboard')
    
    def get(self, request, *args, **kwargs):
        # Clear any stale import data
        if 'bulk_import_data' in request.session:
            del request.session['bulk_import_data']
        return super().get(request, *args, **kwargs)

    def form_valid(self, form):
        csv_file = form.cleaned_data['csv_file']
        
        if not csv_file.name.endswith('.csv'):
            messages.error(self.request, 'This is not a CSV file.')
            return self.form_invalid(form)
            
        try:
            data_set = csv_file.read().decode('UTF-8')
            io_string = io.StringIO(data_set)
            
            parsed_rows = []
            for row in csv.DictReader(io_string):
                title = row.get('title', '').strip()
                author_name = row.get('author', '').strip()
                isbn = row.get('isbn', '').strip().replace('-', '').replace(' ', '')
                pub_date = row.get('publication_date', '').strip()
                category_name = row.get('category_name', '').strip()
                
                if title and author_name and isbn:
                    status = 'Ready'
                    if Book.objects.filter(isbn=isbn).exists():
                        status = 'Duplicate ISBN (Will Skip)'
                        
                    parsed_rows.append({
                        'title': title,
                        'author': author_name,
                        'isbn': isbn,
                        'pub_date': pub_date,
                        'category': category_name,
                        'status': status
                    })
            
            if not parsed_rows:
                messages.error(self.request, 'No valid rows found in the CSV.')
                return self.form_invalid(form)
                
            self.request.session['bulk_import_data'] = parsed_rows
            return render(self.request, self.template_name, {
                'preview_data': parsed_rows,
                'form': form
            })
            
        except Exception as e:
            messages.error(self.request, f'Error parsing CSV: {e}')
            return self.form_invalid(form)

    def post(self, request, *args, **kwargs):
        if 'confirm_import' in request.POST:
            import_data = request.session.get('bulk_import_data', [])
            if not import_data:
                messages.error(request, 'Session expired or no data found. Please upload again.')
                return redirect('admin_bulk_import')
                
            books_created = 0
            for row in import_data:
                if row['status'] == 'Ready' and not Book.objects.filter(isbn=row['isbn']).exists():
                    author, _ = Author.objects.get_or_create(name=row['author'])
                    category = None
                    if row['category']:
                        category, _ = Category.objects.get_or_create(name=row['category'])
                        
                    book = Book(
                        title=row['title'],
                        author=row['author'],
                        author_profile=author,
                        category=category,
                        isbn=row['isbn'],
                    )
                    if row['pub_date']:
                        book.publication_date = row['pub_date']
                    else:
                        book.publication_date = timezone.now().date()
                    book.save()
                    books_created += 1
                    
            del request.session['bulk_import_data']
            messages.success(request, f'{books_created} books successfully imported.')
            return redirect(self.success_url)
            
        return super().post(request, *args, **kwargs)

class OverdueBooksReportView(AdminRequiredMixin, ListView):
    template_name = 'library/admin_overdue_report.html'
    context_object_name = 'overdue_borrows'
    
    def get_queryset(self):
        today = timezone.now().date()
        return BorrowRecord.objects.filter(
            return_date__isnull=True, 
            due_date__lt=today
        ).select_related('book', 'student').order_by('due_date')

class SendWarningEmailView(AdminRequiredMixin, View):
    def post(self, request, pk):
        borrow = get_object_or_404(BorrowRecord, pk=pk)
        
        if borrow.return_date:
            messages.error(request, "This book has already been returned.")
            return redirect('admin_overdue_report')
            
        subject = f"OVERDUE NOTICE: {borrow.book.title}"
        message = f"Dear {borrow.student.username},\n\nYour borrowed book '{borrow.book.title}' was due on {borrow.due_date}. Please return it as soon as possible to avoid further fines.\n\nThank you,\nThe Library"
        
        try:
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [borrow.student.email],
                fail_silently=False,
            )
            messages.success(request, f"Warning email sent to {borrow.student.email}.")
        except Exception as e:
            messages.error(request, f"Failed to send email: {e}")
            
        return redirect('admin_overdue_report')

class InventoryAuditView(AdminRequiredMixin, ListView):
    template_name = 'library/admin_inventory_audit.html'
    context_object_name = 'copies'
    paginate_by = 20
    
    def get_queryset(self):
        from django.db.models import Q
        query = self.request.GET.get('q', '')
        status_filter = self.request.GET.get('status', '')
        
        qs = BookCopy.objects.select_related('book').order_by('-id')
        if query:
            qs = qs.filter(
                Q(inventory_id__icontains=query) | 
                Q(book__title__icontains=query) |
                Q(book__isbn__icontains=query)
            )
        if status_filter:
            qs = qs.filter(status=status_filter)
        return qs
        
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_query'] = self.request.GET.get('q', '')
        context['current_status'] = self.request.GET.get('status', '')
        context['status_choices'] = BookCopy.STATUS_CHOICES
        return context

class MarkCopyStatusView(AdminRequiredMixin, View):
    def post(self, request, pk):
        copy = get_object_or_404(BookCopy, pk=pk)
        new_status = request.POST.get('status')
        if new_status in dict(BookCopy.STATUS_CHOICES):
            copy.status = new_status
            copy.save()
            messages.success(request, f"Copy {copy.inventory_id} marked as {copy.get_status_display()}.")
        else:
            messages.error(request, "Invalid status.")
        # Safe redirect — avoid open redirect via HTTP_REFERER
        return redirect('admin_inventory_audit')

class UserManagementView(AdminRequiredMixin, ListView):
    template_name = 'library/admin_user_management.html'
    context_object_name = 'users_list'
    paginate_by = 20
    
    def get_queryset(self):
        from django.contrib.auth import get_user_model
        return get_user_model().objects.all().order_by('-date_joined')

class UserDeleteView(SuperuserRequiredMixin, DeleteView):
    model = get_user_model()
    success_url = reverse_lazy('admin_user_management')
    
    def get(self, request, *args, **kwargs):
        # Prevent actually showing a template, just process post
        return redirect('admin_user_management')

class UserActivityLogView(AdminRequiredMixin, ListView):
    template_name = 'library/admin_activity_logs.html'
    context_object_name = 'logs'
    paginate_by = 30
    
    def get_queryset(self):
        from library.models import UserActivityLog
        return UserActivityLog.objects.select_related('user').order_by('-timestamp')

class WaiveFineView(AdminRequiredMixin, View):
    def post(self, request, pk):
        borrow = get_object_or_404(BorrowRecord, pk=pk)
        if borrow.fine_amount > 0 and not borrow.fine_paid:
            # fine_amount is a computed @property — zero it out at the source fields
            borrow.lost_fee = 0.00
            borrow.fine_paid = True
            # If overdue, setting fine_paid prevents further accrual on display
            borrow.save()
            messages.success(request, f"Fine waived for {borrow.student.username}.")
        else:
            messages.error(request, "No eligible fine to waive.")
        # Safe redirect — use named URL instead of HTTP_REFERER
        return redirect('admin_dashboard')

class ExportBorrowHistoryCSVView(AdminRequiredMixin, View):
    def get(self, request, *args, **kwargs):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="borrow_history.csv"'
        
        writer = csv.writer(response)
        writer.writerow(['Student', 'Email', 'Book Title', 'ISBN', 'Format', 'Borrow Date', 'Due Date', 'Return Date', 'Fine Amount', 'Fine Paid'])
        
        records = BorrowRecord.objects.select_related('student', 'book').order_by('-borrow_date')
        for record in records:
            writer.writerow([
                record.student.username,
                record.student.email,
                record.book.title,
                record.book.isbn,
                'Digital',
                record.borrow_date,
                record.due_date,
                record.return_date if record.return_date else 'Not Returned',
                record.fine_amount,
                'Yes' if record.fine_paid else 'No'
            ])
            
        return response

class AdminDashboardView(AdminRequiredMixin, TemplateView):
    template_name = 'library/admin_dashboard.html'
    
    def get_context_data(self, **kwargs):
        from django.db.models import Count
        from datetime import timedelta
        context = super().get_context_data(**kwargs)

        # All active borrow records
        active_borrows = BorrowRecord.objects.filter(return_date__isnull=True).select_related('book', 'student')
        today = timezone.now().date()
        overdue_borrows = active_borrows.filter(due_date__lt=today)

        context['active_borrows'] = active_borrows
        context['overdue_borrows'] = overdue_borrows
        context['today'] = today

        # Overview Stats
        User = get_user_model()
        context['total_books'] = Book.objects.filter(is_active=True).count()
        context['active_members'] = User.objects.filter(is_active=True, is_staff=False, is_superuser=False).count()
        context['overdue_count'] = overdue_borrows.count()

        # Most Active Readers Leaderboard
        context['leaderboard'] = User.objects.filter(is_active=True, is_staff=False).annotate(
            total_borrows=Count('borrowrecord')
        ).order_by('-total_borrows')[:5]

        # Borrowing Trends (Last 7 days)
        labels = []
        trend_data = []
        for i in range(6, -1, -1):
            d = today - timedelta(days=i)
            labels.append(d.strftime('%a'))
            count = BorrowRecord.objects.filter(created_at__date=d).count()
            trend_data.append(count)
        context['trend_labels'] = labels
        context['trend_data'] = trend_data

        # Calculate fines (all unpaid fines across the library)
        unpaid_fines_list = [
            r for r in BorrowRecord.objects.select_related('book', 'student').filter(fine_paid=False)
            if r.fine_amount > 0
        ]
        context['unpaid_fines'] = unpaid_fines_list
        context['total_unpaid_fines'] = sum(r.fine_amount for r in unpaid_fines_list)

        return context

class SuspendUserView(AdminRequiredMixin, View):
    def post(self, request, pk):
        User = get_user_model()
        user_to_suspend = get_object_or_404(User, pk=pk)
        
        if user_to_suspend.is_superuser:
            messages.error(request, "Cannot suspend a superuser.")
        else:
            user_to_suspend.is_active = not user_to_suspend.is_active
            user_to_suspend.save()
            status = "restored" if user_to_suspend.is_active else "suspended"
            messages.success(request, f"User {user_to_suspend.username} has been {status}.")
            
        return redirect('admin_user_management')


from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from library.models import Book, BookReview, ReadingGoal, BorrowRecord

@login_required
def export_user_data(request):
    user = request.user
    data = {
        'username': user.username,
        'email': user.email,
        'borrows': list(BorrowRecord.objects.filter(student=user).values('book__title', 'borrow_date', 'return_date')),
        'reviews': list(BookReview.objects.filter(user=user).values('book__title', 'rating', 'comment')),
        'goals': list(ReadingGoal.objects.filter(user=user).values('year', 'target_books')),
    }
    return JsonResponse(data)

def print_barcodes(request, book_id):
    book = get_object_or_404(Book, id=book_id)
    return render(request, 'library/print_barcodes.html', {'book': book, 'barcodes': range(12)})

from django.views.generic import CreateView
from library.models import BookFormat
from django.urls import reverse

class UploadBookFormatView(AdminRequiredMixin, CreateView):
    model = BookFormat
    fields = ['book', 'format_type', 'file']
    template_name = 'library/upload_book_format.html'
    
    def get_initial(self):
        initial = super().get_initial()
        if 'book_id' in self.kwargs:
            initial['book'] = self.kwargs['book_id']
        return initial

    def get_success_url(self):
        return reverse('book_detail', kwargs={'pk': self.object.book.pk})
