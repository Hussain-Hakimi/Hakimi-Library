from rest_framework import serializers
from .models import Article, ArticleCategory, ArticleMedia, ArticleTag


class ArticleTagSerializer(serializers.ModelSerializer):
    class Meta:
        model = ArticleTag
        fields = ("name", "slug")


class ArticleCategorySerializer(serializers.ModelSerializer):
    article_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = ArticleCategory
        fields = ("id", "name", "name_en", "name_fa", "slug", "description", "description_en", "description_fa", "article_count")


class ArticleListSerializer(serializers.ModelSerializer):
    author = serializers.CharField(source="author.get_full_name", read_only=True)
    category = ArticleCategorySerializer(read_only=True)
    categories = ArticleCategorySerializer(many=True, read_only=True)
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
            "categories",
            "tags",
            "language",
            "status",
            "featured",
            "published_at",
            "updated_at",
        )


class ArticleDetailSerializer(ArticleListSerializer):
    cover_media_id = serializers.SerializerMethodField()

    class Meta(ArticleListSerializer.Meta):
        fields = ArticleListSerializer.Meta.fields + (
            "content",
            "seo_title",
            "seo_description",
            "created_at",
            "cover_media_id",
        )

    def get_cover_media_id(self, article):
        return article.media.filter(
            purpose=ArticleMedia.Purpose.COVER,
            verified=True,
        ).values_list("public_id", flat=True).first()
