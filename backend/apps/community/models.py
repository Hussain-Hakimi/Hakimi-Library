from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from apps.catalog.models import Book

class Review(models.Model):
    class Status(models.TextChoices): PENDING="pending", "Pending"; APPROVED="approved", "Approved"; REJECTED="rejected", "Rejected"
    user=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name="reviews")
    book=models.ForeignKey(Book,on_delete=models.CASCADE,related_name="reviews")
    rating=models.PositiveSmallIntegerField(validators=[MinValueValidator(1),MaxValueValidator(5)])
    body=models.TextField(max_length=3000)
    status=models.CharField(max_length=12,choices=Status.choices,default=Status.PENDING,db_index=True)
    created_at=models.DateTimeField(auto_now_add=True); updated_at=models.DateTimeField(auto_now=True)
    class Meta:
        constraints=[models.UniqueConstraint(fields=("user","book"),name="unique_user_book_review")]
        ordering=("-created_at",)

class Report(models.Model):
    class Status(models.TextChoices): OPEN="open", "Open"; RESOLVED="resolved", "Resolved"; DISMISSED="dismissed", "Dismissed"
    reporter=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name="reports")
    review=models.ForeignKey(Review,on_delete=models.CASCADE,related_name="reports")
    reason=models.CharField(max_length=80)
    detail=models.TextField(blank=True,max_length=1000)
    status=models.CharField(max_length=12,choices=Status.choices,default=Status.OPEN,db_index=True)
    created_at=models.DateTimeField(auto_now_add=True); resolved_at=models.DateTimeField(null=True,blank=True)
    class Meta: ordering=("-created_at",)
