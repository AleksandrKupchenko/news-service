import os
import requests
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_yasg.utils import swagger_auto_schema

from .models import Article
from .serializers import ArticleSerializer

NEWSAPI_KEY = os.environ.get("NEWSAPI_KEY")


class ArticlesUpdateView(APIView):
    """
    POST /api/articles/update/
    """
    permission_classes = (permissions.IsAdminUser,)
    swagger_tags = ["Articles"]

    @swagger_auto_schema(
        operation_description="Загрузить свежие статьи из NewsAPI и сохранить новые",
        responses={201: "Статьи обновлены", 500: "Ошибка конфигурации ключа"}
    )
    def post(self, request):
        if not NEWSAPI_KEY:
            return Response({"detail": "NEWSAPI_KEY not configured"}, status=500)

        url = "https://newsapi.org/v2/top-headlines"
        params = {"apiKey": NEWSAPI_KEY, "language": "en", "pageSize": 100}

        resp = requests.get(url, params=params, timeout=15)
        resp.raise_for_status()
        articles = resp.json().get("articles", []) or []

        existing_urls = set(
            Article.objects.filter(
                url__in=[it.get("url") for it in articles if it.get("url")]
            ).values_list("url", flat=True)
        )

        objs_to_create = []
        for it in articles:
            article_url = it.get("url")
            if not article_url or article_url in existing_urls:
                continue

            published_raw = it.get("publishedAt")
            published_at = parse_datetime(published_raw) if published_raw else timezone.now()
            if published_at and timezone.is_naive(published_at):
                published_at = timezone.make_aware(published_at)

            objs_to_create.append(
                Article(
                    source_id=(it.get("source") or {}).get("id"),
                    source_name=(it.get("source") or {}).get("name") or "",
                    author=it.get("author"),
                    title=it.get("title") or "",
                    description=it.get("description"),
                    url=article_url,
                    url_to_image=it.get("urlToImage"),
                    published_at=published_at,
                    content=it.get("content"),
                )
            )

        created_objs = Article.objects.bulk_create(objs_to_create)

        return Response(
            {"saved_count": len(created_objs), "skipped": len(articles) - len(objs_to_create)},
            status=201
        )


class ArticlesListView(generics.ListAPIView):
    """
    GET /api/articles/
    """
    serializer_class = ArticleSerializer
    permission_classes = (permissions.AllowAny,)
    queryset = Article.objects.all().order_by("-published_at")
    swagger_tags = ["Articles"]
