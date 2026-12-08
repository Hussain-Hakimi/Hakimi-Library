from django.db.models import Count
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from apps.accounts.models import User
from apps.accounts.permissions import IsAdministrator, IsEditorOrAdministrator
from apps.audit.models import AuditLog
from .models import Book, Category
from .serializers import BookListSerializer, CategorySerializer


def audit(request, action, target, detail=None):
    AuditLog.objects.create(
        actor=request.user,
        action=action,
        target_type=target.__class__.__name__,
        target_id=str(target.pk),
        detail=detail or {},
    )


@api_view(["GET"])
@permission_classes([IsEditorOrAdministrator])
def admin_dashboard(request):
    return Response({
        "books": Book.objects.count(),
        "published": Book.objects.filter(is_published=True).count(),
        "pending_rights": Book.objects.filter(rights_review_status=Book.ReviewStatus.PENDING).count(),
        "users": User.objects.count(),
    })


@api_view(["GET", "PATCH"])
@permission_classes([IsEditorOrAdministrator])
def admin_books(request):
    if request.method == "GET":
        return Response(BookListSerializer(
            Book.objects.all().prefetch_related("authors", "categories")[:100],
            many=True,
        ).data)
    book = get_object_or_404(Book, pk=request.data.get("id"))
    allowed = {"is_published", "is_readable", "is_downloadable", "rights_review_status"}
    changes = {key: value for key, value in request.data.items() if key in allowed}
    for key, value in changes.items():
        setattr(book, key, value)
    book.save()
    audit(request, "update_book", book, changes)
    return Response(BookListSerializer(book).data)


@api_view(["GET", "POST", "PATCH", "DELETE"])
@permission_classes([IsEditorOrAdministrator])
def admin_categories(request):
    if request.method == "POST":
        category = Category.objects.create(
            name=request.data.get("name", "").strip(),
            name_fa=request.data.get("name_fa", "").strip(),
            name_en=request.data.get("name_en", "").strip(),
            description=request.data.get("description", "").strip(),
        )
        audit(request, "create_category", category)
        return Response(CategorySerializer(category).data, status=201)

    if request.method == "GET":
        categories = Category.objects.annotate(book_count=Count("books"))
        return Response(CategorySerializer(categories, many=True).data)

    category = get_object_or_404(Category, slug=request.data.get("slug") or request.query_params.get("slug"))
    if request.method == "DELETE":
        if category.books.exists():
            return Response(
                {"detail": "This category is assigned to books. Reassign those books before deleting it."},
                status=409,
            )
        audit(request, "delete_category", category)
        category.delete()
        return Response(status=204)

    allowed = {"name", "name_fa", "name_en", "description"}
    changes = {}
    for key in allowed:
        if key in request.data:
            value = request.data[key]
            if not isinstance(value, str):
                return Response({"detail": f"{key} must be text."}, status=400)
            changes[key] = value.strip()
    if "name" in changes and not changes["name"]:
        return Response({"detail": "The canonical category name is required."}, status=400)
    for key, value in changes.items():
        setattr(category, key, value)
    category.save()
    audit(request, "update_category", category, changes)
    category.book_count = category.books.count()
    return Response(CategorySerializer(category).data)


@api_view(["GET", "PATCH"])
@permission_classes([IsAdministrator])
def admin_users(request):
    if request.method == "GET":
        return Response([
            {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "role": User.Role.SUPER_ADMIN if user.is_superuser else user.role,
                "is_active": user.is_active,
                "is_suspended": user.is_suspended,
                "can_publish_articles": user.can_publish_articles,
            }
            for user in User.objects.all()[:100]
        ])

    user = get_object_or_404(User, pk=request.data.get("id"))
    allowed = {"is_suspended", "role", "can_publish_articles"}
    changes = {key: value for key, value in request.data.items() if key in allowed}

    if "is_suspended" in changes and not isinstance(changes["is_suspended"], bool):
        return Response({"detail": "is_suspended must be a boolean."}, status=400)
    if "can_publish_articles" in changes and not isinstance(changes["can_publish_articles"], bool):
        return Response({"detail": "can_publish_articles must be a boolean."}, status=400)
    if "can_publish_articles" in changes and user.role != User.Role.EDITOR:
        return Response({"detail": "Publishing permission can only be assigned to editors."}, status=400)
    if "role" in changes and changes["role"] not in User.Role.values:
        return Response({"detail": "Invalid user role."}, status=400)
    if "role" in changes and not (
        request.user.is_superuser or request.user.role == User.Role.SUPER_ADMIN
    ):
        return Response({"detail": "Only Super Admin may assign roles."}, status=403)
    if user.is_superuser and "role" in changes and changes["role"] != User.Role.SUPER_ADMIN:
        return Response({"detail": "A Django superuser must remain a Super Admin."}, status=400)

    for key, value in changes.items():
        setattr(user, key, value)
    if "role" in changes and user.role != User.Role.EDITOR:
        user.can_publish_articles = False
    if "is_suspended" in changes:
        user.is_active = not user.is_suspended
    user.save()
    audit(request, "update_user", user, changes)
    return Response({
        "id": user.id,
        "role": User.Role.SUPER_ADMIN if user.is_superuser else user.role,
        "is_suspended": user.is_suspended,
        "can_publish_articles": user.can_publish_articles,
    })
