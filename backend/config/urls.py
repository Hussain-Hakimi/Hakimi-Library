from django.contrib import admin
from django.urls import path
from django.urls import include
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

admin.site.site_header = "BargDanesh Administration"
admin.site.site_title = "BargDanesh Administration"
admin.site.index_title = "Administration"


@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    return Response({"status": "ok", "service": "hakimi-library-api"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health_check, name="health-check"),
    path("api/", include("apps.catalog.urls")),
    path("api/", include("apps.accounts.urls")),
    path("api/", include("apps.library.urls")),
    path("api/", include("apps.community.urls")),
    path("api/", include("apps.ingestion.urls")),
    path("api/", include("apps.articles.urls")),
]
