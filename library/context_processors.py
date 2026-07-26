from .models import Notification, PinnedNavItem

def notifications_processor(request):
    if request.user.is_authenticated:
        unread_notifications = request.user.notifications.filter(is_read=False)
        return {
            'unread_notifications_count': unread_notifications.count(),
            'unread_notifications': unread_notifications[:5] # Top 5 for dropdown
        }
    return {}

def pinned_nav_processor(request):
    if request.user.is_authenticated:
        pinned = request.user.pinned_navs.all()
        pinned_urls = [p.url_name for p in pinned]
        return {
            'pinned_nav_items': pinned,
            'pinned_url_names': pinned_urls,
        }
    return {}
