from django.urls import path
from . import views

urlpatterns = [
    path('', views.BookListView.as_view(), name='book_list'),
    path('api/books/autocomplete/', views.BookAutocompleteView.as_view(), name='book_autocomplete'),
    path('book/add/', views.BookCreateView.as_view(), name='book_create'),
    path('book/<int:pk>/', views.BookDetailView.as_view(), name='book_detail'),
    path('book/<int:pk>/edit/', views.BookUpdateView.as_view(), name='book_update'),
    path('book/<int:pk>/delete/', views.BookDeleteView.as_view(), name='book_delete'),
    path('book/<int:pk>/borrow/', views.BorrowBookView.as_view(), name='book_borrow'),
    path('book/<int:pk>/return/', views.ReturnBookView.as_view(), name='book_return'),
    path('book/<int:pk>/read/', views.ReadBookView.as_view(), name='read_book'),
    path('book/<int:pk>/renew/', views.RenewBookView.as_view(), name='book_renew'),
    path('record/<int:pk>/lost/', views.DeclareLostBookView.as_view(), name='book_lost'),
    path('record/<int:pk>/declare-lost/', views.DeclareLostBookView.as_view(), name='book_declare_lost'),
    path('book/<int:pk>/waitlist/', views.JoinWaitlistView.as_view(), name='book_waitlist'),
    path('book/<int:pk>/review/', views.BookReviewCreateView.as_view(), name='book_review'),
    path('review/<int:pk>/vote/<str:vote_type>/', views.ReviewVoteView.as_view(), name='review_vote'),
    
    path('lists/', views.ReadingListListView.as_view(), name='reading_list_list'),
    path('lists/create/', views.ReadingListCreateView.as_view(), name='reading_list_create'),
    path('lists/<int:pk>/', views.ReadingListDetailView.as_view(), name='reading_list_detail'),
    path('lists/<int:pk>/add/<int:book_id>/', views.ReadingListAddBookView.as_view(), name='reading_list_add_book'),
    
    path('my-books/', views.MyBooksListView.as_view(), name='my_books'),
    path('my-books/privacy/', views.TogglePrivacyView.as_view(), name='privacy_toggle'),
    path('profile/edit/', views.UserProfileUpdateView.as_view(), name='profile_edit'),
    path('user/<int:pk>/', views.UserProfileView.as_view(), name='user_profile'),
    path('user/<int:user_id>/follow/', views.FollowUserView.as_view(), name='follow_user'),
    path('user/<int:user_id>/unfollow/', views.UnfollowUserView.as_view(), name='unfollow_user'),
    
    path('notifications/', views.NotificationListView.as_view(), name='notifications'),
    path('notifications/<int:pk>/read/', views.MarkNotificationReadView.as_view(), name='mark_notification_read'),
    
    path('gdpr-export/', views.export_user_data, name='gdpr_export'),
    path('book/<int:book_id>/barcodes/', views.print_barcodes, name='print_barcodes'),
    path('admin-dashboard/', views.AdminDashboardView.as_view(), name='admin_dashboard'),
    path('admin-dashboard/users/', views.UserManagementView.as_view(), name='admin_user_management'),
    path('admin-dashboard/users/<int:pk>/delete/', views.UserDeleteView.as_view(), name='user_delete'),
    path('admin-dashboard/users/<int:pk>/suspend/', views.SuspendUserView.as_view(), name='suspend_user'),
    path('admin-dashboard/activity-logs/', views.UserActivityLogView.as_view(), name='admin_activity_logs'),
    path('admin-dashboard/bulk-import/', views.BulkImportBooksView.as_view(), name='admin_bulk_import'),
    path('admin-dashboard/overdue/', views.OverdueBooksReportView.as_view(), name='admin_overdue_report'),
    path('admin-dashboard/overdue/<int:pk>/send-warning/', views.SendWarningEmailView.as_view(), name='send_warning_email'),
    path('admin-dashboard/inventory/', views.InventoryAuditView.as_view(), name='admin_inventory_audit'),
    path('admin-dashboard/book/<int:book_id>/upload-format/', views.UploadBookFormatView.as_view(), name='upload_book_format'),
    path('admin-dashboard/inventory/<int:pk>/mark/', views.MarkCopyStatusView.as_view(), name='mark_copy_status'),
    path('admin-dashboard/fine/<int:pk>/pay/', views.PayFineView.as_view(), name='pay_fine'),
    path('admin-dashboard/fine/<int:pk>/waive/', views.WaiveFineView.as_view(), name='waive_fine'),
    path('admin-dashboard/export/csv/', views.ExportBorrowHistoryCSVView.as_view(), name='admin_export_csv'),
    
    # New V3 routes
    path('signup/', views.SignUpView.as_view(), name='signup'),
    
    # Stripe routes
    path('checkout/', views.CreateStripeCheckoutSessionView.as_view(), name='stripe_checkout'),
    path('checkout/success/', views.StripeCheckoutSuccessView.as_view(), name='stripe_success'),
    path('checkout/cancel/', views.StripeCheckoutCancelView.as_view(), name='stripe_cancel'),
    path('stripe/webhook/', views.StripeWebhookView.as_view(), name='stripe_webhook'),
    path('new-features/', views.NewFeaturesDashboardView.as_view(), name='new_features_dashboard'),
    path('nav/pin/toggle/', views.TogglePinView.as_view(), name='toggle_pin'),
    path('community/', views.CommunityDashboardView.as_view(), name='community_dashboard'),
    path('community/club/<int:pk>/join/', views.JoinBookClubView.as_view(), name='join_book_club'),
    path('community/poll/<int:pk>/vote/', views.VotePollView.as_view(), name='vote_poll'),
]
