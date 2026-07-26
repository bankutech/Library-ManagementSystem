from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.core.exceptions import ValidationError
from .models import Book, BookCopy, BorrowRecord, Category, isbn_validator
from datetime import date, timedelta
from django.utils import timezone

User = get_user_model()

class LibraryTestCase(TestCase):
    def setUp(self):
        # Create test users
        self.admin = User.objects.create_superuser('admin', 'admin@example.com', 'pass')
        self.student = User.objects.create_user('student', 'student@example.com', 'pass')
        
        # Create categories
        self.cat_scifi = Category.objects.create(name="Science Fiction")
        self.cat_history = Category.objects.create(name="History")
        
        # Create test books (Catalog Entries)
        self.book1 = Book.objects.create(
            title='Test Book 1', author='Author 1', isbn='9780131103627', 
            publication_date=date(2000, 1, 1), category=self.cat_scifi, is_active=True
        )
        self.book2 = Book.objects.create(
            title='Test Book 2', author='Author 2', isbn='0131103628', 
            publication_date=date(2000, 1, 1), category=self.cat_history, is_active=True
        )
        self.book3 = Book.objects.create(
            title='Test Book 3', author='Author 3', isbn='9781491946008', 
            publication_date=date(2000, 1, 1), category=self.cat_scifi, is_active=True
        )
        self.book4 = Book.objects.create(
            title='Test Book 4', author='Author 4', isbn='1491946008', 
            publication_date=date(2000, 1, 1), category=self.cat_history, is_active=True
        )

        # Create Inventory Copies
        self.copy1a = BookCopy.objects.create(book=self.book1, inventory_id="B1-COPY-1", status='AVAILABLE')
        self.copy1b = BookCopy.objects.create(book=self.book1, inventory_id="B1-COPY-2", status='AVAILABLE')
        self.copy2 = BookCopy.objects.create(book=self.book2, inventory_id="B2-COPY-1", status='AVAILABLE')
        self.copy3 = BookCopy.objects.create(book=self.book3, inventory_id="B3-COPY-1", status='AVAILABLE')
        self.copy4 = BookCopy.objects.create(book=self.book4, inventory_id="B4-COPY-1", status='AVAILABLE')

    def test_isbn_validation(self):
        # Valid ISBNs
        try:
            isbn_validator('978-0-13-110362-7') # Valid ISBN-13
            isbn_validator('0-13-110362-8') # Valid ISBN-10
            isbn_validator('080442957X') # Valid ISBN-10 with X
        except ValidationError:
            self.fail("isbn_validator raised ValidationError unexpectedly!")
            
        # Invalid ISBNs
        with self.assertRaises(ValidationError):
            isbn_validator('9780131103628') # Invalid ISBN-13 checksum
        with self.assertRaises(ValidationError):
            isbn_validator('0131103629') # Invalid ISBN-10 checksum
        with self.assertRaises(ValidationError):
            isbn_validator('123') # Too short

    def test_borrow_book_as_student(self):
        self.client.login(username='student', password='pass')
        response = self.client.post(reverse('book_borrow', args=[self.book1.pk]))
        
        # Check redirection
        self.assertRedirects(response, reverse('book_detail', args=[self.book1.pk]))
        
        # Check borrow record was created
        self.assertEqual(BorrowRecord.objects.filter(book=self.book1, student=self.student).count(), 1)

    def test_borrow_limit(self):
        # Borrow 3 books manually
        BorrowRecord.objects.create(book=self.book1, student=self.student)
        self.copy1a.status = 'CHECKED_OUT'
        self.copy1a.save()
        
        BorrowRecord.objects.create(book=self.book2, student=self.student)
        self.copy2.status = 'CHECKED_OUT'
        self.copy2.save()
        
        BorrowRecord.objects.create(book=self.book3, student=self.student)
        self.copy3.status = 'CHECKED_OUT'
        self.copy3.save()
        
        # Attempt to borrow 4th
        self.client.login(username='student', password='pass')
        response = self.client.post(reverse('book_borrow', args=[self.book4.pk]), follow=True)
        
        # Check copy4 is still available
        self.copy4.refresh_from_db()
        self.assertEqual(self.copy4.status, 'AVAILABLE')
        
        # Check error message
        messages = list(response.context['messages'])
        self.assertEqual(len(messages), 1)
        self.assertEqual(str(messages[0]), "You have reached your limit of 3 borrowed books.")

    def test_overdue_block(self):
        # Create an overdue record
        record = BorrowRecord.objects.create(book=self.book1, student=self.student)
        record.due_date = timezone.now().date() - timedelta(days=1)
        record.save()
        
        self.copy1a.status = 'CHECKED_OUT'
        self.copy1a.save()
        
        # Attempt to borrow another book
        self.client.login(username='student', password='pass')
        response = self.client.post(reverse('book_borrow', args=[self.book2.pk]), follow=True)
        
        # Check copy2 is still available
        self.copy2.refresh_from_db()
        self.assertEqual(self.copy2.status, 'AVAILABLE')
        
        # Check error message
        messages = list(response.context['messages'])
        self.assertEqual(len(messages), 1)
        self.assertEqual(str(messages[0]), "You cannot borrow books while you have unpaid fines.")

    def test_soft_delete(self):
        BorrowRecord.objects.create(book=self.book1, student=self.student)
        
        self.client.login(username='admin', password='pass')
        response = self.client.post(reverse('book_delete', args=[self.book1.pk]))
        
        self.assertRedirects(response, reverse('book_list'))
        
        self.book1.refresh_from_db()
        self.assertFalse(self.book1.is_active)
        
        # Ensure borrow record wasn't deleted
        self.assertEqual(BorrowRecord.objects.count(), 1)

    def test_fine_calculation_and_blocking(self):
        # Create an overdue record returned late
        record = BorrowRecord.objects.create(book=self.book1, student=self.student)
        record.due_date = timezone.now().date() - timedelta(days=3) # 3 days late
        record.return_date = timezone.now().date() # returned today
        record.save()
        
        # Fine should be $1.50
        self.assertEqual(record.fine_amount, 1.50)
        self.assertFalse(record.fine_paid)
        
        # Student tries to borrow another book
        self.client.login(username='student', password='pass')
        response = self.client.post(reverse('book_borrow', args=[self.book2.pk]), follow=True)
        
        # Blocked due to unpaid fines
        messages = list(response.context['messages'])
        self.assertEqual(len(messages), 1)
        self.assertEqual(str(messages[0]), "You cannot borrow books while you have unpaid fines.")
        
        # Admin marks fine as paid
        self.client.login(username='admin', password='pass')
        self.client.post(reverse('pay_fine', args=[record.pk]))
        
        # Verify paid
        record.refresh_from_db()
        self.assertTrue(record.fine_paid)
        
        # Student can borrow again
        self.client.login(username='student', password='pass')
        response = self.client.post(reverse('book_borrow', args=[self.book2.pk]), follow=True)
        self.assertEqual(BorrowRecord.objects.filter(book=self.book2, student=self.student).count(), 1)

    def test_stripe_webhook_marks_fine_paid(self):
        import json
        from django.conf import settings
        from unittest.mock import patch
        
        settings.STRIPE_WEBHOOK_SECRET = "whsec_test"
        
        # Create an unpaid returned fine
        record = BorrowRecord.objects.create(book=self.book1, student=self.student)
        record.due_date = timezone.now().date() - timedelta(days=10) # Overdue by 10 days
        record.return_date = timezone.now().date()
        record.save()
        
        self.assertFalse(record.fine_paid)
        self.assertEqual(record.fine_amount, 5.0)
        
        # Mock stripe webhook payload
        payload = {
            "type": "checkout.session.completed",
            "data": {
                "object": {
                    "client_reference_id": str(self.student.id)
                }
            }
        }
        
        with patch('stripe.Webhook.construct_event') as mock_construct:
            mock_construct.return_value = payload
            response = self.client.post(
                reverse('stripe_webhook'), 
                data=json.dumps(payload),
                content_type="application/json",
                HTTP_STRIPE_SIGNATURE="t=123,v1=test"
            )
            
            self.assertEqual(response.status_code, 200)
        
        record.refresh_from_db()
        self.assertTrue(record.fine_paid)

from datetime import timedelta
from django.utils import timezone
from .services import return_book
from .models import ReadingStreak, Reservation, Author, Category, Book, BookCopy, BorrowRecord
from django.contrib.auth.models import User
from django.test import TestCase

class LibraryServicesReturnTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='test_returner', password='pw')
        self.category = Category.objects.create(name='Test Category')
        self.author = Author.objects.create(name='Test Author')
        self.book = Book.objects.create(title='Return Me', category=self.category, author=self.author, isbn='9781234567890', publication_date=timezone.now().date())
        self.copy = BookCopy.objects.create(book=self.book, inventory_id="TEST-COPY-1", status='AVAILABLE')
        self.record = BorrowRecord.objects.create(book=self.book, student=self.user, due_date=timezone.now().date() - timedelta(days=2))

    def test_return_book_updates_streak_fines_and_waitlist(self):
        waitlister = User.objects.create_user(username='waitlister', password='pw')
        Reservation.objects.create(book=self.book, student=waitlister, status='WAITING')
        
        return_book(self.user, self.book.pk)
        
        self.record.refresh_from_db()
        self.assertIsNotNone(self.record.return_date)
        self.assertEqual(self.record.fine_amount, 1.0) # 2 days late = .00
        
        streak = ReadingStreak.objects.get(user=self.user)
        self.assertEqual(streak.current_streak, 1)
        
        reservation = Reservation.objects.get(student=waitlister)
        self.assertEqual(reservation.status, 'READY')

import io
from django.core.files.uploadedfile import SimpleUploadedFile

class BulkImportTestCase(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser('admin2', 'admin2@example.com', 'pass')
        self.client.login(username='admin2', password='pass')
        
    def test_bulk_import_preview(self):
        # Create a valid CSV string
        csv_content = b"title,author,isbn,publication_date,category_name\nTest Book,Test Author,1234567890123,2023-01-01,Fiction"
        csv_file = SimpleUploadedFile("books.csv", csv_content, content_type="text/csv")
        
        # Post the file
        response = self.client.post(reverse('admin_bulk_import'), {'csv_file': csv_file})
        self.assertEqual(response.status_code, 200)
        
        # Verify it went to preview mode
        self.assertIn('preview_data', response.context)
        preview_data = response.context['preview_data']
        self.assertEqual(len(preview_data), 1)
        self.assertEqual(preview_data[0]['isbn'], '1234567890123')
        self.assertEqual(preview_data[0]['status'], 'Ready')
        
        # Verify book is NOT created yet
        self.assertEqual(Book.objects.filter(isbn='1234567890123').count(), 0)
        
        # Confirm import
        session = self.client.session
        session['bulk_import_data'] = preview_data
        session.save()
        
        confirm_response = self.client.post(reverse('admin_bulk_import'), {'confirm_import': '1'})
        self.assertRedirects(confirm_response, reverse('admin_dashboard'))
        
        # Verify book IS created now
        self.assertEqual(Book.objects.filter(isbn='1234567890123').count(), 1)

