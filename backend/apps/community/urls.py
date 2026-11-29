from django.urls import path
from . import views
urlpatterns=[path("books/<slug:slug>/reviews/",views.reviews,name="reviews"),path("reviews/<int:pk>/",views.review_detail,name="review-detail"),path("reviews/<int:pk>/report/",views.report_review,name="report-review"),path("moderation/",views.moderation,name="moderation"),path("dashboard/",views.dashboard,name="dashboard")]
