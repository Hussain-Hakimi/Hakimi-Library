from rest_framework.permissions import BasePermission
from .models import User


class HasLibraryRole(BasePermission):
    allowed_roles: set[str] = set()

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_active and not request.user.is_suspended and (request.user.is_superuser or request.user.role in self.allowed_roles))


class IsAdministrator(HasLibraryRole):
    allowed_roles = {User.Role.SUPER_ADMIN, User.Role.ADMIN}


class IsEditorOrAdministrator(HasLibraryRole):
    allowed_roles = {User.Role.SUPER_ADMIN, User.Role.ADMIN, User.Role.EDITOR}


class IsModeratorOrAdministrator(HasLibraryRole):
    allowed_roles = {User.Role.SUPER_ADMIN, User.Role.ADMIN, User.Role.MODERATOR}


class CanPublishArticles(HasLibraryRole):
    allowed_roles = {
        User.Role.SUPER_ADMIN,
        User.Role.ADMIN,
        User.Role.EDITOR,
    }

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        if request.user.is_superuser or request.user.role in {User.Role.SUPER_ADMIN, User.Role.ADMIN}:
            return True
        return bool(request.user.can_publish_articles)


class IsSuperAdministrator(HasLibraryRole):
    """Only a Super Admin (or Django superuser) may approve rights or publish books."""
    allowed_roles = {User.Role.SUPER_ADMIN}
