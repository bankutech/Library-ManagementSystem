from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Book, BorrowRecord
from django.contrib.auth import get_user_model
from .tasks import dispatch_webhook

User = get_user_model()

@receiver(post_save, sender=Book)
def notify_book_created(sender, instance, created, **kwargs):
    if created:
        payload = {
            'event': 'book_created',
            'data': {
                'id': instance.id,
                'title': instance.title,
                'author': instance.author
            }
        }
        dispatch_webhook.delay('book_created', payload)

@receiver(post_save, sender=User)
def notify_user_joined(sender, instance, created, **kwargs):
    if created:
        payload = {
            'event': 'user_joined',
            'data': {
                'id': instance.id,
                'username': instance.username
            }
        }
        dispatch_webhook.delay('user_joined', payload)
