import logging

from django.conf import settings
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.forms import PasswordResetForm
from django.core.exceptions import ImproperlyConfigured
from django.db import IntegrityError, transaction
from django.middleware.csrf import get_token
from django.utils.text import slugify
from django.views.decorators.csrf import csrf_protect
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.decorators import throttle_classes
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from .models import User
from .serializers import LoginSerializer, PasswordChangeSerializer, RegisterSerializer, UserSerializer
from .throttles import LoginRateThrottle, PasswordResetRateThrottle, RegistrationRateThrottle

logger = logging.getLogger(__name__)


class GoogleSignInUnavailable(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "Google sign-in is not configured yet."
    default_code = "google_sign_in_unavailable"


def verify_google_credential(credential):
    client_id = getattr(settings, "GOOGLE_OAUTH_CLIENT_ID", "")
    if not client_id:
        raise GoogleSignInUnavailable()

    try:
        claims = id_token.verify_oauth2_token(
            credential,
            google_requests.Request(),
            audience=client_id,
        )
    except Exception as exc:
        # Do not expose token contents or provider internals to the browser.
        logger.info("Google ID token verification failed.")
        raise ValidationError({"credential": "Google could not verify this sign-in. Please try again."}) from exc

    if claims.get("email_verified") is not True:
        raise ValidationError({"credential": "A verified Google email address is required."})
    if not claims.get("sub") or not claims.get("email"):
        raise ValidationError({"credential": "Google did not provide the required account identity."})
    return claims


def _new_google_username(email):
    base = slugify(email.split("@", 1)[0])[:120] or "reader"
    candidate = base
    suffix = 1
    while User.objects.filter(username__iexact=candidate).exists():
        ending = "-" + str(suffix)
        candidate = base[:150 - len(ending)] + ending
        suffix += 1
    return candidate


def _google_credential_from_request(request):
    credential = request.data.get("credential")
    if not isinstance(credential, str) or not credential.strip():
        raise ValidationError({"credential": "A Google credential is required."})
    return verify_google_credential(credential)


@api_view(["GET"])
@permission_classes([AllowAny])
def csrf(request):
    return Response({"csrfToken": get_token(request)})


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([RegistrationRateThrottle])
@csrf_protect
def register(request):
    serializer = RegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    user = serializer.save()
    login(request, user)
    return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([LoginRateThrottle])
@csrf_protect
def login_view(request):
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    login(request, serializer.validated_data["user"])
    return Response(UserSerializer(request.user).data)


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([LoginRateThrottle])
@csrf_protect
def google_login(request):
    claims = _google_credential_from_request(request)
    google_sub = claims["sub"]
    email = claims["email"].strip().lower()

    user = User.objects.filter(google_sub=google_sub).first()
    created = False

    if user is None:
        # Never silently attach a Google identity to an existing account based
        # only on a matching email. The owner must sign in and link it explicitly.
        if User.objects.filter(email__iexact=email).exists():
            return Response(
                {
                    "detail": "An account with this email already exists. Sign in using your existing method, then connect Google from your account page.",
                    "code": "google_account_link_required",
                },
                status=status.HTTP_409_CONFLICT,
            )

        try:
            with transaction.atomic():
                user = User.objects.create_user(
                    username=_new_google_username(email),
                    email=email,
                    first_name=claims.get("given_name", "")[:150],
                    last_name=claims.get("family_name", "")[:150],
                )
                user.google_sub = google_sub
                user.save(update_fields=["google_sub"])
                created = True
        except IntegrityError:
            # A concurrent request may have created this provider identity.
            user = User.objects.filter(google_sub=google_sub).first()
            if user is None:
                return Response(
                    {"detail": "Could not create this account safely. Please try again."},
                    status=status.HTTP_409_CONFLICT,
                )

    if not user.is_active or user.is_suspended:
        return Response(
            {"detail": "This account is inactive. Please contact the library administrator."},
            status=status.HTTP_403_FORBIDDEN,
        )

    login(request, user)
    return Response(
        UserSerializer(user).data,
        status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@csrf_protect
def link_google(request):
    claims = _google_credential_from_request(request)
    email = claims["email"].strip().lower()
    user = request.user

    if not user.email or user.email.strip().lower() != email:
        return Response(
            {"detail": "The verified Google email must match the email on your BargDanesh account."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    linked_user = User.objects.filter(google_sub=claims["sub"]).exclude(pk=user.pk).first()
    if linked_user:
        return Response(
            {"detail": "This Google account is already connected to another BargDanesh account."},
            status=status.HTTP_409_CONFLICT,
        )

    if user.google_sub and user.google_sub != claims["sub"]:
        return Response(
            {"detail": "A different Google account is already connected to this profile."},
            status=status.HTTP_409_CONFLICT,
        )

    if not user.google_sub:
        user.google_sub = claims["sub"]
        user.save(update_fields=["google_sub"])

    return Response(UserSerializer(user).data)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout_view(request):
    logout(request)
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["GET", "PATCH"])
@permission_classes([IsAuthenticated])
def profile(request):
    if request.method == "PATCH":
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
    return Response(UserSerializer(request.user).data)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def change_password(request):
    serializer = PasswordChangeSerializer(data=request.data, context={"request": request})
    serializer.is_valid(raise_exception=True)
    request.user.set_password(serializer.validated_data["new_password"])
    request.user.save(update_fields=["password"])
    update_session_auth_hash(request, request.user)
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([PasswordResetRateThrottle])
@csrf_protect
def password_reset(request):
    form = PasswordResetForm({"email": request.data.get("email", "")})
    if form.is_valid():
        form.save(request=request, use_https=request.is_secure())
    return Response({"detail": "If an account exists, reset instructions will be sent."})
