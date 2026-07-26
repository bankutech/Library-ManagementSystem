from django.utils import timezone
from .models import Book, BorrowRecord, ReadingStreak, EventWaitlist, Reservation, FinePayment

class LibraryServiceException(Exception):
    pass

def checkout_book(user, book_pk):
    book = Book.objects.get(pk=book_pk)
    
    # Check limit
    active_borrows = BorrowRecord.objects.filter(student=user, return_date__isnull=True)
    if active_borrows.count() >= 3:
        raise LibraryServiceException("You have reached your limit of 3 borrowed books.")
        
    if active_borrows.filter(book=book).exists():
        raise LibraryServiceException("You have already borrowed this book.")
        
    # Check fines
    total_fines = sum(r.fine_amount for r in BorrowRecord.objects.filter(student=user) if not r.fine_paid)
    if total_fines > 0:
        raise LibraryServiceException("You cannot borrow books while you have unpaid fines.")
        
    # Create record
    BorrowRecord.objects.create(book=book, student=user)
    return book

def return_book(user, book_pk):
    book = Book.objects.get(pk=book_pk)
    record = BorrowRecord.objects.filter(student=user, book=book, return_date__isnull=True).first()
    if not record:
        raise LibraryServiceException("You have not borrowed this book.")
        
    record.return_date = timezone.now().date()
    
    record.save()
    
    # Update reading streak upon returning a book
    LibraryService.update_reading_streak(user)
    
    # Process Waitlist
    next_reservation = Reservation.objects.filter(book=book, status='WAITING').order_by('created_at').first()
    if next_reservation:
        next_reservation.status = 'READY'
        next_reservation.save()
        # Simulate sending email notification
        from django.core.mail import send_mail
        from django.conf import settings
        import logging
        logger = logging.getLogger(__name__)
        msg = f"Your waitlisted book '{book.title}' is now available!"
        logger.info(f"EMAIL SIMULATION: Sending to {next_reservation.student.email}: {msg}")
        try:
            send_mail(
                subject='Waitlist Notification',
                message=msg,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[next_reservation.student.email],
                fail_silently=True,
            )
        except Exception:
            pass
            
    return book

def renew_book(user, book_pk):
    from datetime import timedelta
    book = Book.objects.get(pk=book_pk)
    record = BorrowRecord.objects.filter(student=user, book=book, return_date__isnull=True).first()
    if not record:
        raise LibraryServiceException("You have not borrowed this book.")
        
    if record.renewals >= 2:
        raise LibraryServiceException("Maximum renewals reached.")
        
    record.due_date += timedelta(days=7)
    record.renewals += 1
    record.save()
    return record

def declare_lost_book(user, book_pk):
    book = Book.objects.get(pk=book_pk)
    record = BorrowRecord.objects.filter(student=user, book=book, return_date__isnull=True).first()
    if not record:
        raise LibraryServiceException("You have not borrowed this book.")
        
    record.lost_fee = 25.00
    record.return_date = timezone.now().date()
    record.save()

    # Update reading streak (same as a regular return)
    LibraryService.update_reading_streak(user)

    return record

class LibraryService:
    @staticmethod
    def get_ai_recommendations(user):
        return Book.objects.filter(is_active=True).order_by('?')[:5]

    @staticmethod
    def process_digital_waitlist(event):
        available_spots = event.capacity - event.registrations.count()
        if available_spots > 0:
            waitlist_entries = event.waitlist.order_by('created_at')[:available_spots]
            for entry in waitlist_entries:
                entry.delete()

    @staticmethod
    def update_reading_streak(user):
        streak, created = ReadingStreak.objects.get_or_create(user=user)
        today = timezone.now().date()
        
        if streak.last_logged_date == today:
            return streak
            
        if streak.last_logged_date:
            delta = today - streak.last_logged_date
            if delta.days == 1:
                streak.current_streak += 1
            else:
                streak.current_streak = 1
        else:
            streak.current_streak = 1
            
        streak.last_logged_date = today
        if streak.current_streak > streak.longest_streak:
            streak.longest_streak = streak.current_streak
            
        streak.save()
        return streak

    @staticmethod
    def process_fine_payment(borrow_record, amount):
        from django.db import transaction
        with transaction.atomic():
            payment = FinePayment.objects.create(
                borrow_record=borrow_record,
                amount=amount,
                status='PENDING',
                stripe_payment_intent_id='pi_mock_' + timezone.now().strftime('%Y%md%H%M%S')
            )
            # In a real system, the webhook handles this asynchronously.
            # We'll immediately trigger the webhook simulation here for convenience.
            LibraryService.confirm_fine_payment_webhook(payment.stripe_payment_intent_id)
        return payment

    @staticmethod
    def confirm_fine_payment_webhook(payment_intent_id):
        from django.db import transaction
        with transaction.atomic():
            try:
                payment = FinePayment.objects.select_for_update().get(
                    stripe_payment_intent_id=payment_intent_id, 
                    status='PENDING'
                )
                payment.status = 'COMPLETED'
                payment.save()
                
                # Update the borrow record
                borrow_record = payment.borrow_record
                borrow_record.fine_paid = True
                borrow_record.save()
                return True
            except FinePayment.DoesNotExist:
                return False
