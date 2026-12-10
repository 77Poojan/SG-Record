import secrets, stripe

from django.conf import settings
from django.db.models import Q
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics, status
from rest_framework.filters import SearchFilter
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import (
    AdminAccessPermission,
    IsAuthenticated,
    IsLoggedInUserOrAdminOrCreatedBy,
)
from core.send_emails import send_email_view

from .models import OTPUser, Role, Song, User
from .pagination import DetailPagination
from .serializers.payment_serializers import PaymentIntentSerializer
from .serializers.role_serializers import RoleCreateSerializer, RoleListSerializer
from .serializers.song_serializers import SongListSerializer
from .serializers.user_serializers import (
    ArtistUserListSerializer,
    ChangePasswordSerializer,
    OTPSerializer,
    OTPUserSerializer,
    PasswordResetSerializer,
    ResendEmailSerializer,
    UserCreateSerializer,
    UserListSerializer,
    UserUpdateSerializer,
)
from .tasks.user_password_token_reset import reset_user_password_token_fields

stripe.api_key = settings.STRIPE_SECRET_KEY


class RoleCreateView(generics.CreateAPIView):
    """Create a role. Requires administrator permissions."""

    permission_classes = (AdminAccessPermission,)
    serializer_class = RoleCreateSerializer
    queryset = Role.objects.all()

    def post(self, request, *args, **kwargs):
        """Create a role and associate it with the requesting administrator."""
        request.data["created_by"] = request.user.id
        return super().create(request, *args, **kwargs)


class RoleListView(generics.ListAPIView):
    """List roles with optional filtering and name search."""

    permission_classes = (AdminAccessPermission,)
    filter_backends = [SearchFilter, DjangoFilterBackend]
    filterset_fields = [
        "id",
        "uuid",
        "root_user",
        "created_by",
        "updated_by",
    ]
    search_fields = [
        "name",
    ]
    serializer_class = RoleListSerializer
    queryset = Role.objects.all()

    def get_queryset(self):
        objects = super().get_queryset()
        return objects


class UserRegisterView(generics.CreateAPIView):
    """Register a user account."""

    permission_classes = (AllowAny,)
    serializer_class = UserCreateSerializer
    queryset = User.objects.all()

    def post(self, request, *args, **kwargs):
        """Create a user account; authenticated creators are recorded."""
        if request.user.is_authenticated:
            request.data["created_by"] = request.user.id
        return super().create(request, *args, **kwargs)


class UserLogoutView(APIView):
    """Deactivate the authenticated user account."""

    def get(self, request, *args, **kwargs):
        """Deactivate the requesting user and return a confirmation."""
        user = request.user
        user.is_active = False
        user.save()
        return Response(
            {"detail": f"User {user} logged out!"}, status=status.HTTP_200_OK
        )


class ChangePasswordView(APIView):
    """Change the authenticated user's password."""

    permission_classes = (IsAuthenticated,)
    serializer_class = ChangePasswordSerializer

    def post(self, request):
        """Update the password when the request targets the authenticated user."""
        serializer = self.serializer_class(data=request.data)

        if serializer.is_valid():
            user_obj = serializer.validated_data["user"]
            if request.user == user_obj:
                request.user.set_password(serializer.validated_data["password1"])
                request.user.save()
                return Response(
                    {"detail": "Password has been changed successfully!"},
                    status=status.HTTP_200_OK,
                )
            else:
                return Response(
                    {"detail": f"Requesting user must be {user_obj.email}"},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ForgotPasswordView(APIView):
    """Send password-reset instructions without disclosing account existence."""

    serializer_class = ResendEmailSerializer
    permission_classes = (AllowAny,)

    def post(self, request):
        """Send a reset code when the submitted account exists."""
        serializer = self.serializer_class(data=request.data)

        if serializer.is_valid():
            user = serializer.validated_data["user"]
            if user is None:
                return Response(
                    {
                        "detail": "If an account exists, reset instructions will be sent."
                    },
                    status=status.HTTP_200_OK,
                )

            secret_code = 100000 + secrets.randbelow(900000)
            user.password_reset_token = secret_code
            user.password_reset_token_time = timezone.now()

            subject = "SG Records Password Reset"
            message = f"Reset Code: {secret_code} which expires after {settings.PASSWORD_RESET_TOKEN_EXPIRE_TIME} minute(s)."
            from_email = settings.DEFAULT_FROM_EMAIL
            recipient_list = [user.email]

            send_email_view(subject, message, from_email, recipient_list)
            reset_user_password_token_fields.apply_async(
                args=(user.id,),
                countdown=settings.PASSWORD_RESET_TOKEN_EXPIRE_TIME * 60,
            )

            user.save()

            return Response(
                {"detail": "If an account exists, reset instructions will be sent."},
                status=status.HTTP_200_OK,
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class PasswordResetView(APIView):
    """Reset an account password using a valid reset code."""

    serializer_class = PasswordResetSerializer
    permission_classes = (AllowAny,)

    def post(self, request):
        """Validate reset details and set the new password."""
        serializer = self.serializer_class(data=request.data)

        if serializer.is_valid(raise_exception=True):
            user = serializer.validated_data["user"]
            user_type = serializer.validated_data["user_type"]
            if user:
                user.set_password(serializer.validated_data["password"])
                user.password_reset_token = None
                user.password_reset_token_time = None
                user.save()
                return Response(
                    {"detail": "Password has been reset!"}, status=status.HTTP_200_OK
                )
            else:
                return Response(
                    {
                        "email": f"There is no {user_type.lower().capitalize()} account associated with this email and user type."
                    },
                    status=status.HTTP_200_OK,
                )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UserListView(generics.ListAPIView):
    """List users with optional filters and email or user-type search."""

    permission_classes = (AdminAccessPermission,)
    filter_backends = [SearchFilter, DjangoFilterBackend]
    filterset_fields = ["user_type", "email_verified", "is_active"]
    search_fields = ["email", "user_type"]
    serializer_class = UserListSerializer
    queryset = User.objects.all()


class UserDetailView(generics.RetrieveUpdateAPIView):
    """Retrieve or update a user, subject to ownership permissions."""

    lookup_field = "uuid"
    permission_classes = (IsLoggedInUserOrAdminOrCreatedBy,)
    queryset = User.objects.all()

    def get_serializer_class(self):
        """Use the update serializer for write requests."""
        if self.request.method in ["PUT", "PATCH", "DELETE"]:
            return UserUpdateSerializer
        else:
            return UserListSerializer

    def put(self, request, *args, **kwargs):
        """Replace the user details and record the updating user."""
        request.data["updated_by"] = request.user.id
        return super().update(request, *args, **kwargs)

    def patch(self, request, *args, **kwargs):
        """Partially update the user details and record the updater."""
        request.data["updated_by"] = request.user.id
        return super().partial_update(request, *args, **kwargs)


class ArtistUserList(generics.ListAPIView):
    """List artist accounts with optional filters and email search."""

    permission_classes = (IsLoggedInUserOrAdminOrCreatedBy,)
    filter_backends = [SearchFilter, DjangoFilterBackend]
    filterset_fields = ["user_type", "email_verified", "is_active"]
    search_fields = ["email"]
    serializer_class = ArtistUserListSerializer
    queryset = User.objects.all()

    def list(self, request, *args, **kwargs):
        """Return artist records with a count and serialized data."""
        queryset = self.filter_queryset(self.get_queryset())
        serializer = self.get_serializer(queryset, many=True)

        customized_data = {
            "count": len(serializer.data),
            "data": serializer.data,
        }

        return Response(customized_data, status=status.HTTP_200_OK)


class ArtistSongList(generics.ListAPIView):
    """List an artist's songs with optional rating and pagination filters."""

    permission_classes = (IsLoggedInUserOrAdminOrCreatedBy,)
    serializer_class = SongListSerializer
    queryset = Song.objects.all()
    pagination_class = DetailPagination

    def process_data(self, request, serializer):
        """Validate song-list filters and return a paginated result."""
        serializer.is_valid(raise_exception=True)
        artist = serializer.validated_data.get("artist")
        song_rating = serializer.validated_data.get("song_rating")
        filters = Q(created_by=artist)

        if song_rating is not None:
            filters &= Q(song_rating=song_rating)

        limit = serializer.validated_data.get("limit")
        offset = serializer.validated_data.get("offset", 0)
        if limit is None or limit <= 0:
            limit = self.pagination_class.default_limit
        limit = min(limit, self.pagination_class.max_limit)

        result = Song.objects.filter(filters).values().order_by("-created_at")
        if offset < 0:
            paginate_result = result
        else:
            paginate_result = result[offset : limit + offset]

        result_serializer = SongListSerializer(data=list(paginate_result), many=True)
        result_serializer.is_valid(raise_exception=True)
        return Response(
            {"total_count": result.count(), "data": result_serializer.data},
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        """Filter songs using values supplied in the request body."""
        serializer = SongListSerializer(data=request.data)
        return self.process_data(request, serializer)

    def get(self, request):
        """Filter songs using query parameters."""
        serializer = self.serializer_class(data=request.query_params)
        return self.process_data(request, serializer)


class CreatePaymentIntentView(APIView):
    """Create a Stripe PaymentIntent and return its client secret."""

    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        """Create a payment intent after validating amount and currency."""
        serializer = PaymentIntentSerializer(data=request.data)
        if serializer.is_valid():
            try:
                # Create a PaymentIntent
                intent = stripe.PaymentIntent.create(
                    amount=serializer.validated_data["amount"],
                    currency=serializer.validated_data["currency"],
                    payment_method_types=["card"],
                )
                return Response(
                    {"client_secret": intent.client_secret}, status=status.HTTP_200_OK
                )
            except stripe.error.StripeError as e:
                return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class OTPUserCreateView(generics.CreateAPIView):
    """Register a user who will verify their account with an email OTP."""

    permission_classes = (AllowAny,)
    serializer_class = OTPUserSerializer
    queryset = OTPUser.objects.all()

    def post(self, request, *args, **kwargs):
        """Create an OTP user and initialize their verification state."""
        request.data["username"] = request.data["email"] + request.data["phone_number"]
        request.data["otp_verified"] = False
        return super().create(request, *args, **kwargs)


class OTPVerifyView(APIView):
    """Verify an OTP and mark its associated user as verified."""

    permission_classes = (AllowAny,)
    serializer_class = OTPSerializer
    queryset = OTPUser.objects.all()

    def post(self, request, *args, **kwargs):
        """Verify the supplied OTP code."""
        otp_code = request.data.get("otp_code")  # Retrieve OTP from the request data

        # Check if OTP is provided in the request
        if otp_code:
            # Check if OTP exists for any user
            user_with_otp = OTPUser.objects.filter(otp=otp_code).first()

            if user_with_otp:
                # OTP exists, update the OTP verification status
                user_with_otp.otp_verified = True
                user_with_otp.save()  # Save the updated OTP status

                # Optionally return the user serializer data or any success message
                serializer = OTPUserSerializer(user_with_otp)
                return Response(
                    {"message": "OTP verified successfully.", "user": serializer.data},
                    status=status.HTTP_200_OK,
                )
            else:
                # OTP does not exist, return error response
                return Response(
                    {"error": "Invalid OTP code."}, status=status.HTTP_400_BAD_REQUEST
                )
        else:
            # OTP is missing in the request
            return Response(
                {"error": "OTP code is required."}, status=status.HTTP_400_BAD_REQUEST
            )
