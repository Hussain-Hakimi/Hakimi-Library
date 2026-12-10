from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        SUPER_ADMIN = "super_admin", "Super Admin"
        ADMIN = "admin", "Admin"
        EDITOR = "editor", "Editor"
        MODERATOR = "moderator", "Moderator"
        MEMBER = "member", "Member"

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.MEMBER, db_index=True)
    is_suspended = models.BooleanField(default=False)
    can_publish_articles = models.BooleanField(
        default=False,
        help_text="Allow this editor or administrator to publish and unpublish articles.",
    )
    # Google subject is the stable provider identity. Email is deliberately not
    # used as the identity key because email addresses can change or collide.
    google_sub = models.CharField(max_length=255, unique=True, null=True, blank=True, editable=False)

    class Meta:
        indexes = [models.Index(fields=("role", "is_active"), name="account_role_active_idx")]

    @property
    def is_library_staff(self):
        return self.is_superuser or self.role in {self.Role.SUPER_ADMIN, self.Role.ADMIN, self.Role.EDITOR, self.Role.MODERATOR}

    def clean(self):
        if self.is_suspended and self.is_active:
            raise ValidationError("A suspended account must be inactive.")

    def save(self, *args, **kwargs):
        if self.is_suspended:
            self.is_active = False
        super().save(*args, **kwargs)
