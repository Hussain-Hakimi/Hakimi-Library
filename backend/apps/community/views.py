from django.db.models import Avg, Count
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from apps.catalog.models import Book
from apps.library.models import Favorite, ReadingHistory
from apps.accounts.permissions import IsModeratorOrAdministrator
from .models import Report, Review
from .serializers import ReportSerializer, ReviewSerializer

@api_view(["GET","POST"])
@permission_classes([AllowAny])
def reviews(request, slug):
    book=get_object_or_404(Book,slug=slug,is_published=True)
    if request.method=="GET":
        qs=Review.objects.filter(book=book,status=Review.Status.APPROVED).select_related("user")
        return Response({"average":qs.aggregate(value=Avg("rating"))["value"],"count":qs.count(),"results":ReviewSerializer(qs,many=True).data})
    if not request.user.is_authenticated: return Response({"detail":"Authentication required."},status=401)
    serializer=ReviewSerializer(data=request.data); serializer.is_valid(raise_exception=True)
    if Review.objects.filter(book=book,user=request.user).exists(): return Response({"detail":"You already reviewed this book."},status=409)
    review=serializer.save(book=book,user=request.user)
    return Response(ReviewSerializer(review).data,status=status.HTTP_201_CREATED)

@api_view(["PATCH","DELETE"])
@permission_classes([IsAuthenticated])
def review_detail(request, pk):
    review=get_object_or_404(Review,pk=pk,user=request.user)
    if request.method=="DELETE": review.delete(); return Response(status=204)
    serializer=ReviewSerializer(review,data=request.data,partial=True); serializer.is_valid(raise_exception=True); serializer.save(status=Review.Status.PENDING); return Response(ReviewSerializer(review).data)

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def report_review(request, pk):
    review=get_object_or_404(Review,pk=pk)
    serializer=ReportSerializer(data={**request.data,"review":review.pk}); serializer.is_valid(raise_exception=True)
    return Response(ReportSerializer(serializer.save(reporter=request.user)).data,status=201)

@api_view(["GET","PATCH"])
@permission_classes([IsModeratorOrAdministrator])
def moderation(request):
    if request.method=="GET": return Response({"reviews":ReviewSerializer(Review.objects.filter(status=Review.Status.PENDING).select_related("user","book"),many=True).data,"reports":ReportSerializer(Report.objects.filter(status=Report.Status.OPEN),many=True).data})
    review=get_object_or_404(Review,pk=request.data.get("review_id")); review.status=request.data.get("status",Review.Status.REJECTED); review.save(update_fields=["status","updated_at"]); return Response(ReviewSerializer(review).data)

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def dashboard(request):
    return Response({"favorites":Favorite.objects.filter(user=request.user).count(),"books_opened":ReadingHistory.objects.filter(user=request.user).count(),"reviews":Review.objects.filter(user=request.user).count(),"recent_reviews":ReviewSerializer(Review.objects.filter(user=request.user).select_related("user")[:5],many=True).data})
