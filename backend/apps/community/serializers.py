from rest_framework import serializers
from .models import Report, Review
class ReviewSerializer(serializers.ModelSerializer):
    author=serializers.CharField(source="user.username",read_only=True)
    class Meta: model=Review; fields=("id","author","rating","body","status","created_at","updated_at"); read_only_fields=("id","author","status","created_at","updated_at")
class ReportSerializer(serializers.ModelSerializer):
    class Meta: model=Report; fields=("id","review","reason","detail","status","created_at"); read_only_fields=("id","status","created_at")
