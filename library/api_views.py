from rest_framework import viewsets, permissions, exceptions
from django.db.models import Q
from .models import (
    Book, Author, Category, BookCopy, BranchLocation, Tag,
    BorrowRecord, Reservation, BookReview, ReadingGoal, BookConditionAudit, BookTransfer, CuratedCollection, BookClub, ClubMember, DiscussionThread, ThreadComment, ReviewComment, UserMessage, ReadingListCollaborator, LibraryEvent, EventRegistration, EventWaitlist, Poll, PollVote, ReadingStreak, ReadingChallenge, ChallengeProgress, AvatarTheme, FinePayment, VolunteerShift, NotificationTemplate, LoginHistory
)
from .serializers import (
    BookSerializer, AuthorSerializer, CategorySerializer, 
    BookCopySerializer, BranchLocationSerializer, TagSerializer,
    BorrowRecordSerializer, ReservationSerializer, BookReviewSerializer, ReadingGoalSerializer, BookConditionAuditSerializer, BookTransferSerializer, CuratedCollectionSerializer, BookClubSerializer, ClubMemberSerializer, DiscussionThreadSerializer, ThreadCommentSerializer, ReviewCommentSerializer, UserMessageSerializer, ReadingListCollaboratorSerializer, LibraryEventSerializer, EventRegistrationSerializer, EventWaitlistSerializer, PollSerializer, PollVoteSerializer, ReadingStreakSerializer, ReadingChallengeSerializer, ChallengeProgressSerializer, AvatarThemeSerializer, FinePaymentSerializer, VolunteerShiftSerializer, NotificationTemplateSerializer, LoginHistorySerializer
)

class BookViewSet(viewsets.ModelViewSet):
    queryset = Book.objects.filter(is_active=True).prefetch_related('author_profile', 'category', 'tags', 'copies')
    serializer_class = BookSerializer
    search_fields = ['title', 'author', 'isbn']
    filterset_fields = ['category', 'author_profile', 'series']

    def get_permissions(self):
        """Read-only for all authenticated users; writes require admin."""
        if self.action in ('list', 'retrieve'):
            return [permissions.IsAuthenticatedOrReadOnly()]
        return [permissions.IsAdminUser()]

class AuthorViewSet(viewsets.ModelViewSet):
    queryset = Author.objects.all()
    serializer_class = AuthorSerializer

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [permissions.IsAuthenticatedOrReadOnly()]
        return [permissions.IsAdminUser()]

class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [permissions.IsAuthenticatedOrReadOnly()]
        return [permissions.IsAdminUser()]

class BookCopyViewSet(viewsets.ModelViewSet):
    queryset = BookCopy.objects.all()
    serializer_class = BookCopySerializer
    filterset_fields = ['status', 'condition', 'branch', 'book']

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [permissions.IsAuthenticatedOrReadOnly()]
        return [permissions.IsAdminUser()]

class BranchLocationViewSet(viewsets.ModelViewSet):
    queryset = BranchLocation.objects.all()
    serializer_class = BranchLocationSerializer

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [permissions.IsAuthenticatedOrReadOnly()]
        return [permissions.IsAdminUser()]

class TagViewSet(viewsets.ModelViewSet):
    queryset = Tag.objects.all()
    serializer_class = TagSerializer

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [permissions.IsAuthenticatedOrReadOnly()]
        return [permissions.IsAdminUser()]

class BorrowRecordViewSet(viewsets.ModelViewSet):
    serializer_class = BorrowRecordSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        if self.request.user.is_staff:
            return BorrowRecord.objects.all()
        return BorrowRecord.objects.filter(student=self.request.user)
        
    def perform_create(self, serializer):
        serializer.save(student=self.request.user)

class ReservationViewSet(viewsets.ModelViewSet):
    serializer_class = ReservationSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        if self.request.user.is_staff:
            return Reservation.objects.all()
        return Reservation.objects.filter(student=self.request.user)
        
    def perform_create(self, serializer):
        serializer.save(student=self.request.user)

class BookReviewViewSet(viewsets.ModelViewSet):
    serializer_class = BookReviewSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    queryset = BookReview.objects.all()
        
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class ReadingGoalViewSet(viewsets.ModelViewSet):
    serializer_class = ReadingGoalSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        if self.request.user.is_staff:
            return ReadingGoal.objects.all()
        return ReadingGoal.objects.filter(user=self.request.user)
        
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


# --- NEW 50 FEATURES PHASE 2 VIEWS ---

class BookConditionAuditViewSet(viewsets.ModelViewSet):
    serializer_class = BookConditionAuditSerializer
    permission_classes = [permissions.IsAdminUser]
    queryset = BookConditionAudit.objects.all()

class BookTransferViewSet(viewsets.ModelViewSet):
    serializer_class = BookTransferSerializer
    permission_classes = [permissions.IsAdminUser]
    queryset = BookTransfer.objects.all()

class CuratedCollectionViewSet(viewsets.ModelViewSet):
    serializer_class = CuratedCollectionSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    queryset = CuratedCollection.objects.all()
    
    def perform_create(self, serializer):
        serializer.save(curator=self.request.user)

class BookClubViewSet(viewsets.ModelViewSet):
    serializer_class = BookClubSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    
    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return BookClub.objects.filter(is_private=False)
        if user.is_staff:
            return BookClub.objects.all()
        # Public clubs + Private clubs the user is a member of
        return BookClub.objects.filter(Q(is_private=False) | Q(members__user=user)).distinct()

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

class ClubMemberViewSet(viewsets.ModelViewSet):
    serializer_class = ClubMemberSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = ClubMember.objects.all()

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class DiscussionThreadViewSet(viewsets.ModelViewSet):
    serializer_class = DiscussionThreadSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = DiscussionThread.objects.all()

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

class ThreadCommentViewSet(viewsets.ModelViewSet):
    serializer_class = ThreadCommentSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = ThreadComment.objects.all()

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

class ReviewCommentViewSet(viewsets.ModelViewSet):
    serializer_class = ReviewCommentSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = ReviewComment.objects.all()

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

class UserMessageViewSet(viewsets.ModelViewSet):
    serializer_class = UserMessageSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return UserMessage.objects.all()
        return UserMessage.objects.filter(Q(sender=user) | Q(receiver=user))

    def perform_create(self, serializer):
        serializer.save(sender=self.request.user)

class ReadingListCollaboratorViewSet(viewsets.ModelViewSet):
    serializer_class = ReadingListCollaboratorSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = ReadingListCollaborator.objects.all()

class LibraryEventViewSet(viewsets.ModelViewSet):
    serializer_class = LibraryEventSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    queryset = LibraryEvent.objects.all()

class EventRegistrationViewSet(viewsets.ModelViewSet):
    serializer_class = EventRegistrationSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        if self.request.user.is_staff:
            return EventRegistration.objects.all()
        return EventRegistration.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class EventWaitlistViewSet(viewsets.ModelViewSet):
    serializer_class = EventWaitlistSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        if self.request.user.is_staff:
            return EventWaitlist.objects.all()
        return EventWaitlist.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class PollViewSet(viewsets.ModelViewSet):
    serializer_class = PollSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    queryset = Poll.objects.all()

class PollVoteViewSet(viewsets.ModelViewSet):
    serializer_class = PollVoteSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        if self.request.user.is_staff:
            return PollVote.objects.all()
        return PollVote.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class ReadingStreakViewSet(viewsets.ModelViewSet):
    serializer_class = ReadingStreakSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        if self.request.user.is_staff:
            return ReadingStreak.objects.all()
        return ReadingStreak.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class ReadingChallengeViewSet(viewsets.ModelViewSet):
    serializer_class = ReadingChallengeSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    queryset = ReadingChallenge.objects.all()

class ChallengeProgressViewSet(viewsets.ModelViewSet):
    serializer_class = ChallengeProgressSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        if self.request.user.is_staff:
            return ChallengeProgress.objects.all()
        return ChallengeProgress.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class AvatarThemeViewSet(viewsets.ModelViewSet):
    serializer_class = AvatarThemeSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    queryset = AvatarTheme.objects.all()

class FinePaymentViewSet(viewsets.ModelViewSet):
    serializer_class = FinePaymentSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        if self.request.user.is_staff:
            return FinePayment.objects.all()
        return FinePayment.objects.filter(borrow_record__student=self.request.user)

class VolunteerShiftViewSet(viewsets.ModelViewSet):
    serializer_class = VolunteerShiftSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        if self.request.user.is_staff:
            return VolunteerShift.objects.all()
        return VolunteerShift.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class NotificationTemplateViewSet(viewsets.ModelViewSet):
    serializer_class = NotificationTemplateSerializer
    permission_classes = [permissions.IsAdminUser]
    queryset = NotificationTemplate.objects.all()

class LoginHistoryViewSet(viewsets.ModelViewSet):
    serializer_class = LoginHistorySerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        if self.request.user.is_staff:
            return LoginHistory.objects.all()
        return LoginHistory.objects.filter(user=self.request.user)
