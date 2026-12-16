from django.db.models import Count
from django.shortcuts import get_object_or_404
from django.utils.text import slugify
from django.utils import timezone
from rest_framework.decorators import api_view,permission_classes
from rest_framework.response import Response
from apps.accounts.models import User
from apps.accounts.permissions import IsAdministrator,IsEditorOrAdministrator
from apps.audit.models import AuditLog
from .models import Book,Category
from .serializers import AdminBookSerializer, BookListSerializer,CategorySerializer

def audit(request,action,target,detail=None): AuditLog.objects.create(actor=request.user,action=action,target_type=target.__class__.__name__,target_id=str(target.pk),detail=detail or {})

@api_view(["GET"])
@permission_classes([IsEditorOrAdministrator])
def admin_dashboard(request):
    return Response({"books":Book.objects.count(),"published":Book.objects.filter(is_published=True).count(),"pending_rights":Book.objects.filter(rights_review_status=Book.ReviewStatus.PENDING).count(),"users":User.objects.count()})

@api_view(["GET", "PATCH"])
@permission_classes([IsAdministrator])
def admin_books(request):
    if request.method == "GET":
        books = Book.objects.all().annotate(
            reader_count=Count("reading_history", distinct=True),
            save_count=Count("favorited_by", distinct=True),
            download_count=Count("download_events", distinct=True),
        ).prefetch_related("authors", "categories")
        # Preserve the existing lightweight default response for legacy screens;
        # the dedicated management page explicitly requests the full catalog.
        if request.query_params.get("all") == "true":
            return Response(AdminBookSerializer(books, many=True).data)
        return Response(AdminBookSerializer(books[:100], many=True).data)

    book = get_object_or_404(Book, pk=request.data.get("id"))
    allowed = {"is_published", "is_readable", "is_downloadable"}
    changes = {key: value for key, value in request.data.items() if key in allowed}
    is_super_admin = request.user.is_superuser or request.user.role == User.Role.SUPER_ADMIN
    if changes and not is_super_admin:
        return Response({"detail": "Only a Super Administrator may publish or change reader access."}, status=403)

    if changes.get("is_published") is True and not book.is_published:
        if book.distribution_permission not in {
            Book.DistributionPermission.GRANTED,
            Book.DistributionPermission.NOT_REQUIRED,
        }:
            return Response({"detail": "Distribution permission must be approved before publication."}, status=400)
        book.published_by = request.user
        book.published_at = timezone.now()
    elif changes.get("is_published") is False:
        book.published_by = None
        book.published_at = None

    for key, value in changes.items():
        setattr(book, key, value)
    book.save()
    audit(request, "update_book_publication", book, changes)
    return Response(AdminBookSerializer(book).data)

@api_view(["GET", "POST", "PATCH", "DELETE"])
@permission_classes([IsAdministrator])
def admin_categories(request):
    if request.method == "GET":
        categories = Category.objects.annotate(book_count=Count("books"))
        return Response(CategorySerializer(categories, many=True).data)

    if request.method == "POST":
        name = str(request.data.get("name", "")).strip()
        if not name:
            return Response({"detail": "name is required."}, status=400)
        if not str(request.data.get("name_en", "")).strip() or not str(request.data.get("name_fa", "")).strip():
            return Response({"detail": "English and Persian category names are required."}, status=400)
        category = Category(
            name=name,
            name_en=str(request.data.get("name_en", "")).strip(),
            name_fa=str(request.data.get("name_fa", "")).strip(),
            slug=str(request.data.get("slug", "")).strip() or slugify(name, allow_unicode=True),
            description=str(request.data.get("description", "")),
            description_en=str(request.data.get("description_en", "")),
            description_fa=str(request.data.get("description_fa", "")),
        )
        try:
            category.save()
        except Exception:
            return Response({"detail": "The category name or slug is already in use."}, status=409)
        audit(request, "create_category", category)
        return Response(CategorySerializer(category).data, status=201)

    category = get_object_or_404(Category, pk=request.data.get("id"))
    if request.method == "DELETE":
        # Preserve book-category relationships: require reassignment before deletion.
        if category.books.exists():
            return Response(
                {"detail": "Move the books to another category before deleting this category."},
                status=409,
            )
        audit(request, "delete_category", category)
        category.delete()
        return Response(status=204)

    allowed = {"name", "name_en", "name_fa", "slug", "description", "description_en", "description_fa"}
    changes = {key: value.strip() if isinstance(value, str) else value for key, value in request.data.items() if key in allowed}
    for key, value in changes.items():
        setattr(category, key, value)
    if not category.name_en.strip() or not category.name_fa.strip():
        return Response({"detail": "English and Persian category names are required."}, status=400)
    try:
        category.save()
    except Exception:
        return Response({"detail": "The category could not be saved. Check that its name and slug are unique."}, status=400)
    audit(request, "update_category", category, changes)
    return Response(CategorySerializer(category).data)


@api_view(["GET","PATCH"])
@permission_classes([IsAdministrator])
def admin_users(request):
    if request.method=="GET": return Response([{"id":u.id,"username":u.username,"email":u.email,"role":User.Role.SUPER_ADMIN if u.is_superuser else u.role,"is_active":u.is_active,"is_suspended":u.is_suspended,"can_publish_articles":u.can_publish_articles} for u in User.objects.all()[:100]])
    user=get_object_or_404(User,pk=request.data.get("id")); allowed={"is_suspended","role","can_publish_articles"}; changes={key:value for key,value in request.data.items() if key in allowed}
    if "is_suspended" in changes and not isinstance(changes["is_suspended"], bool):
        return Response({"detail":"is_suspended must be a boolean."},status=400)
    if (user.is_superuser or user.role == User.Role.SUPER_ADMIN) and changes.get("is_suspended") is True:
        return Response({"detail":"Django superuser accounts cannot be suspended through this endpoint."},status=400)
    if "can_publish_articles" in changes and not isinstance(changes["can_publish_articles"], bool):
        return Response({"detail":"can_publish_articles must be a boolean."},status=400)
    if "can_publish_articles" in changes and user.role != User.Role.EDITOR:
        return Response({"detail":"Publishing permission can only be assigned to editors."},status=400)
    if "role" in changes and (user.is_superuser or user.role == User.Role.SUPER_ADMIN):
        return Response({"detail":"Django superuser accounts cannot be demoted through this endpoint."},status=400)
    if "role" in changes and changes["role"] not in User.Role.values:
        return Response({"detail":"Invalid user role."},status=400)
    if "role" in changes and not (request.user.is_superuser or request.user.role==User.Role.SUPER_ADMIN): return Response({"detail":"Only Super Admin may assign roles."},status=403)
    for key,value in changes.items(): setattr(user,key,value)
    if "role" in changes and user.role != User.Role.EDITOR:
        user.can_publish_articles = False
    if "is_suspended" in changes:
        user.is_active = not user.is_suspended
    user.save(); audit(request,"update_user",user,changes); return Response({"id":user.id,"role":User.Role.SUPER_ADMIN if user.is_superuser else user.role,"is_suspended":user.is_suspended,"can_publish_articles":user.can_publish_articles})
