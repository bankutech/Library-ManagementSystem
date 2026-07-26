from rest_framework import serializers
from .models import (
    Book, Author, Category, BookCopy, BranchLocation, Tag,
    BorrowRecord, Reservation, BookReview, ReadingGoal, BookConditionAudit, BookTransfer, CuratedCollection, BookClub, ClubMember, DiscussionThread, ThreadComment, ReviewComment, UserMessage, ReadingListCollaborator, LibraryEvent, EventRegistration, EventWaitlist, Poll, PollVote, ReadingStreak, ReadingChallenge, ChallengeProgress, AvatarTheme, FinePayment, VolunteerShift, NotificationTemplate, LoginHistory
)

class AuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Author
        fields = '__all__'

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = '__all__'

class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = '__all__'

class BranchLocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = BranchLocation
        fields = '__all__'

class BookCopySerializer(serializers.ModelSerializer):
    branch = BranchLocationSerializer(read_only=True)
    
    class Meta:
        model = BookCopy
        fields = ['id', 'inventory_id', 'status', 'condition', 'branch', 'aisle', 'shelf']

class BookSerializer(serializers.ModelSerializer):
    author_profile = AuthorSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    copies = BookCopySerializer(many=True, read_only=True)
    
    class Meta:
        model = Book
        fields = ['id', 'title', 'author', 'author_profile', 'isbn', 'category', 'publication_date', 'created_at', 'is_active', 'series', 'series_number', 'tags', 'copies']

class BorrowRecordSerializer(serializers.ModelSerializer):
    fine_amount = serializers.ReadOnlyField()
    
    class Meta:
        model = BorrowRecord
        fields = '__all__'
        read_only_fields = ('borrow_date', 'fine_amount')

class ReservationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Reservation
        fields = '__all__'
        read_only_fields = ('status', 'position')

class BookReviewSerializer(serializers.ModelSerializer):
    score = serializers.ReadOnlyField()
    
    class Meta:
        model = BookReview
        fields = '__all__'
        read_only_fields = ('upvotes', 'downvotes', 'score')

class ReadingGoalSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReadingGoal
        fields = '__all__'


# --- NEW 50 FEATURES PHASE 2 SERIALIZERS ---

class BookConditionAuditSerializer(serializers.ModelSerializer):
    class Meta:
        model = BookConditionAudit
        fields = '__all__'

class BookTransferSerializer(serializers.ModelSerializer):
    class Meta:
        model = BookTransfer
        fields = '__all__'

class CuratedCollectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = CuratedCollection
        fields = '__all__'

class BookClubSerializer(serializers.ModelSerializer):
    class Meta:
        model = BookClub
        fields = '__all__'

class ClubMemberSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClubMember
        fields = '__all__'

class DiscussionThreadSerializer(serializers.ModelSerializer):
    class Meta:
        model = DiscussionThread
        fields = '__all__'

class ThreadCommentSerializer(serializers.ModelSerializer):
    class Meta:
        model = ThreadComment
        fields = '__all__'

class ReviewCommentSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReviewComment
        fields = '__all__'

class UserMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserMessage
        fields = '__all__'

class ReadingListCollaboratorSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReadingListCollaborator
        fields = '__all__'

class LibraryEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = LibraryEvent
        fields = '__all__'

class EventRegistrationSerializer(serializers.ModelSerializer):
    class Meta:
        model = EventRegistration
        fields = '__all__'

class EventWaitlistSerializer(serializers.ModelSerializer):
    class Meta:
        model = EventWaitlist
        fields = '__all__'

class PollSerializer(serializers.ModelSerializer):
    class Meta:
        model = Poll
        fields = '__all__'

class PollVoteSerializer(serializers.ModelSerializer):
    class Meta:
        model = PollVote
        fields = '__all__'

class ReadingStreakSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReadingStreak
        fields = '__all__'

class ReadingChallengeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReadingChallenge
        fields = '__all__'

class ChallengeProgressSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChallengeProgress
        fields = '__all__'

class AvatarThemeSerializer(serializers.ModelSerializer):
    class Meta:
        model = AvatarTheme
        fields = '__all__'

class FinePaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = FinePayment
        fields = '__all__'

class VolunteerShiftSerializer(serializers.ModelSerializer):
    class Meta:
        model = VolunteerShift
        fields = '__all__'

class NotificationTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationTemplate
        fields = '__all__'

class LoginHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = LoginHistory
        fields = '__all__'
