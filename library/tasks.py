from celery import shared_task
from django.utils import timezone
from datetime import timedelta
import logging

logger = logging.getLogger(__name__)

@shared_task
def process_waitlist(book_id):
    """
    Checks if there is a waiting user for the given book.
    If so, and a copy is available, it notifies the user.
    """
    from .models import Reservation, BookCopy, Notification
    
    waitlists = Reservation.objects.filter(book_id=book_id, status='WAITING').order_by('position')
    
    if waitlists.exists():
        available_copy = BookCopy.objects.filter(book_id=book_id, status='AVAILABLE').first()
        
        if available_copy:
            waitlist_entry = waitlists.first()
            waitlist_entry.status = 'READY'
            waitlist_entry.save()
            
            # Send in-app notification
            Notification.objects.create(
                user=waitlist_entry.student,
                title="Waitlisted Book Available!",
                message=f"The book '{waitlist_entry.book.title}' is now available to borrow.",
                link=f"/book/{book_id}/"
            )
            
            # Here we would also send an email
            logger.info(f"Notified {waitlist_entry.student.email} that {waitlist_entry.book.title} is available.")
            return f"Waitlist {waitlist_entry.id} notified."
            
    return "No waiting reservations or no available copies."

@shared_task
def check_due_dates():
    from library.models import BorrowRecord, Notification
    now = timezone.now()
    due_soon_date = now + timedelta(days=2)
    
    due_soon_records = BorrowRecord.objects.filter(return_date__isnull=True, due_date=due_soon_date.date())
    for record in due_soon_records:
        Notification.objects.get_or_create(
            user=record.student,
            title="Book Due Soon",
            message=f"Your borrowed book '{record.book.title}' is due on {record.due_date.strftime('%Y-%m-%d')}.",
            link="/my-books/"
        )
    
    overdue_records = BorrowRecord.objects.filter(return_date__isnull=True, due_date__lt=now.date())
    for record in overdue_records:
        Notification.objects.get_or_create(
            user=record.student,
            title="Book Overdue!",
            message=f"Your borrowed book '{record.book.title}' is overdue! Please return it immediately.",
            link="/my-books/"
        )
    
    return f"Checked due soon and overdue records."

@shared_task
def dispatch_webhook(event_name, payload):
    """
    Sends a JSON payload to all active webhook endpoints subscribed to the given event.
    """
    import urllib.request
    import json
    import hmac
    import hashlib
    from library.models import WebhookEndpoint
    
    endpoints = WebhookEndpoint.objects.filter(is_active=True)
    payload_bytes = json.dumps(payload).encode('utf-8')
    
    for endpoint in endpoints:
        if event_name in endpoint.events.split(','):
            req = urllib.request.Request(endpoint.url, data=payload_bytes, method='POST')
            req.add_header('Content-Type', 'application/json')
            req.add_header('User-Agent', 'LibrarySys-Webhook/1.0')
            
            if endpoint.secret_key:
                signature = hmac.new(
                    endpoint.secret_key.encode('utf-8'),
                    payload_bytes,
                    hashlib.sha256
                ).hexdigest()
                req.add_header('X-LibrarySys-Signature', f"sha256={signature}")
                
            try:
                urllib.request.urlopen(req, timeout=10)
                logger.info(f"Webhook {event_name} delivered to {endpoint.url}")
            except Exception as e:
                logger.error(f"Webhook {event_name} failed for {endpoint.url}: {e}")
                
    return "Webhooks dispatched."
