from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .api_views import (
    BookViewSet, AuthorViewSet, CategoryViewSet,
    BookCopyViewSet, BranchLocationViewSet, TagViewSet,
    BorrowRecordViewSet, ReservationViewSet, BookReviewViewSet, ReadingGoalViewSet, BookConditionAuditViewSet, BookTransferViewSet, CuratedCollectionViewSet, BookClubViewSet, ClubMemberViewSet, DiscussionThreadViewSet, ThreadCommentViewSet, ReviewCommentViewSet, UserMessageViewSet, ReadingListCollaboratorViewSet, LibraryEventViewSet, EventRegistrationViewSet, EventWaitlistViewSet, PollViewSet, PollVoteViewSet, ReadingStreakViewSet, ReadingChallengeViewSet, ChallengeProgressViewSet, AvatarThemeViewSet, FinePaymentViewSet, VolunteerShiftViewSet, NotificationTemplateViewSet, LoginHistoryViewSet
)

router = DefaultRouter()
router.register(r'books', BookViewSet)
router.register(r'authors', AuthorViewSet)
router.register(r'categories', CategoryViewSet)
router.register(r'copies', BookCopyViewSet)
router.register(r'branches', BranchLocationViewSet)
router.register(r'tags', TagViewSet)
router.register(r'borrow-records', BorrowRecordViewSet, basename='borrowrecord')
router.register(r'reservations', ReservationViewSet, basename='reservation')
router.register(r'reviews', BookReviewViewSet, basename='bookreview')
router.register(r'goals', ReadingGoalViewSet, basename='readinggoal')


# --- NEW 50 FEATURES PHASE 2 URLS ---
router.register(r'book-condition-audits', BookConditionAuditViewSet, basename='bookconditionaudit')
router.register(r'book-transfers', BookTransferViewSet, basename='booktransfer')
router.register(r'curated-collections', CuratedCollectionViewSet, basename='curatedcollection')
router.register(r'book-clubs', BookClubViewSet, basename='bookclub')
router.register(r'club-members', ClubMemberViewSet, basename='clubmember')
router.register(r'discussion-threads', DiscussionThreadViewSet, basename='discussionthread')
router.register(r'thread-comments', ThreadCommentViewSet, basename='threadcomment')
router.register(r'review-comments', ReviewCommentViewSet, basename='reviewcomment')
router.register(r'user-messages', UserMessageViewSet, basename='usermessage')
router.register(r'reading-list-collaborators', ReadingListCollaboratorViewSet, basename='readinglistcollaborator')
router.register(r'library-events', LibraryEventViewSet, basename='libraryevent')
router.register(r'event-registrations', EventRegistrationViewSet, basename='eventregistration')
router.register(r'event-waitlists', EventWaitlistViewSet, basename='eventwaitlist')
router.register(r'polls', PollViewSet, basename='poll')
router.register(r'poll-votes', PollVoteViewSet, basename='pollvote')
router.register(r'reading-streaks', ReadingStreakViewSet, basename='readingstreak')
router.register(r'reading-challenges', ReadingChallengeViewSet, basename='readingchallenge')
router.register(r'challenge-progresss', ChallengeProgressViewSet, basename='challengeprogress')
router.register(r'avatar-themes', AvatarThemeViewSet, basename='avatartheme')
router.register(r'fine-payments', FinePaymentViewSet, basename='finepayment')
router.register(r'volunteer-shifts', VolunteerShiftViewSet, basename='volunteershift')
router.register(r'notification-templates', NotificationTemplateViewSet, basename='notificationtemplate')
router.register(r'login-historys', LoginHistoryViewSet, basename='loginhistory')

urlpatterns = [
    path('', include(router.urls)),
]
