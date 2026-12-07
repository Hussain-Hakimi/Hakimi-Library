from rest_framework import serializers
from .models import Article, ArticleCategory, ArticleTag


class ArticleTagSerializer(serializers.ModelSerializer):
    class Meta:
        model = ArticleTag
        fields = ("name", "slug")


class ArticleCategorySerializer(serializers.ModelSerializer):
    article_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = ArticleCategory
        fields = ("name", "slug", "description", "article_count")


class ArticleListSerializer(serializers.ModelSerializer):
    author = serializers.CharField(source="author.get_full_name", read_only=True)
    category = ArticleCategorySerializer(read_only=True)
    tags = ArticleTagSerializer(many=True, read_only=True)

    class Meta:
        model = Article
        fields = (
            "id",
            "title",
            "slug",
            "excerpt",
            "cover_image_url",
            "author",
            "category",
            "tags",
            "language",
            "status",
            "featured",
            "published_at",
            "updated_at",
        )


class ArticleDetailSerializer(ArticleListSerializer):
    class Meta(ArticleListSerializer.Meta):
        fields = ArticleListSerializer.Meta.fields + (
            "content",
            "seo_title",
            "seo_description",
            "created_at",
        )
