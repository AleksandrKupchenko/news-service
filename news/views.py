from django.shortcuts import render
from rest_framework.permissions import AllowAny
from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
import os
from datetime import timedelta
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.core.cache import cache
from django.db import transaction, IntegrityError
import requests

from rest_framework import permissions, status, generics
from rest_framework.views import APIView
from rest_framework.response import Response

from .models import User, ActivationCode
from .serializers import RegisterSerializer, ActivationSerializer

from .models import Article
from .serializers import ArticleSerializer

NEWSAPI_KEY = os.environ.get("NEWSAPI_KEY")
CACHE_KEY_UPDATE = "articles_update_result"

class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

class ActivateView(APIView):
    permission_classes = [AllowAny] 
    def post(self, request):
        s = ActivationSerializer(data=request.data); s.is_valid(raise_exception=True)
        email = s.validated_data["email"]; code = s.validated_data["code"]
        try:
            user = User.objects.get(email=email)
            if user.activation.code != code:
                return Response({"detail":"Invalid code"}, status=400)
            user.is_active = True; user.save()
            user.activation.delete()
            return Response({"detail":"Activated"})
        except User.DoesNotExist:
            return Response({"detail":"User not found"}, status=404)

class ArticlesUpdateView(APIView):
    """
    POST /api/articles/update/
    - подтягивает top-headlines из NewsAPI
    - сохраняет только новые статьи по url
    - кладёт итоговый result в кэш на 30 минут (чтобы не перегружать NewsAPI)
    """
    # По умолчанию — только админы. Поменяйте на IsAuthenticated при необходимости.
    permission_classes = (permissions.IsAdminUser,)

    def post(self, request):
        if not NEWSAPI_KEY:
            return Response({"detail": "NEWSAPI_KEY not configured"}, status=500)

        # 1) смотрим кэш — если есть, возвращаем
        cached = cache.get(CACHE_KEY_UPDATE)
        if cached is not None:
            return Response({"detail": "cached", "result": cached})

        # 2) делаем запрос к NewsAPI
        url = "https://newsapi.org/v2/top-headlines"
        params = {"apiKey": NEWSAPI_KEY, "language": "en", "pageSize": 100}
        try:
            resp = requests.get(url, params=params, timeout=15)
            resp.raise_for_status()
        except requests.RequestException as e:
            return Response({"detail": "newsapi request failed", "error": str(e)}, status=502)

        payload = resp.json()
        articles = payload.get("articles", []) or []

        saved_urls = []
        skipped = 0

        # 3) Сохраняем новые статьи в транзакции, пропуская дубликаты
        with transaction.atomic():
            for it in articles:
                article_url = it.get("url")
                if not article_url:
                    skipped += 1
                    continue

                # уже есть — пропускаем
                if Article.objects.filter(url=article_url).exists():
                    skipped += 1
                    continue

                # парсим publishedAt
                published_raw = it.get("publishedAt")
                published_at = parse_datetime(published_raw) if published_raw else None
                if not published_at:
                    published_at = timezone.now()

                try:
                    article = Article.objects.create(
                        source_id = (it.get("source") or {}).get("id"),
                        source_name = (it.get("source") or {}).get("name") or "",
                        author = it.get("author"),
                        title = it.get("title") or "",
                        description = it.get("description"),
                        url = article_url,
                        url_to_image = it.get("urlToImage"),
                        published_at = published_at,
                        content = it.get("content"),
                    )
                except IntegrityError:
                    # на случай гонки или уникальности — помечаем как пропуск
                    skipped += 1
                    continue

                saved_urls.append(article.url)

        result = {"saved_count": len(saved_urls), "skipped": skipped, "saved_urls": saved_urls[:50]}

        # 4) записываем итого в кэш на 30 минут
        cache.set(CACHE_KEY_UPDATE, result, 60 * 30)

        # опционально: инвалидация кэша списка статей (если используете общий ключ)
        # cache.delete_pattern("articles_list:*")  # требует django-redis .delete_pattern

        return Response(result, status=status.HTTP_201_CREATED)


class ArticlesListView(generics.ListAPIView):
    """
    GET /api/articles/
    Фильтры:
      ?fresh=true            -> последние 24 часа
      ?title_contains=строка -> фильтр по заголовку (case-insensitive)
    Результат кэшируется 10 минут — ключ зависит от полного path (включая query params)
    """
    serializer_class = ArticleSerializer
    permission_classes = (permissions.AllowAny,)

    def get_queryset(self):
        qs = Article.objects.all().order_by("-published_at")
        fresh = self.request.query_params.get("fresh")
        title_contains = self.request.query_params.get("title_contains")
        if fresh and fresh.lower() == "true":
            since = timezone.now() - timedelta(days=1)
            qs = qs.filter(published_at__gte=since)
        if title_contains:
            qs = qs.filter(title__icontains=title_contains)
        return qs

    def list(self, request, *args, **kwargs):
        # ключ зависит от пути + query string, чтобы кэш отличался для разных фильтров
        cache_key = "articles_list:" + request.get_full_path()
        cached = cache.get(cache_key)
        if cached is not None:
            return Response(cached)

        # если нет в кэше — вычисляем и записываем
        resp = super().list(request, *args, **kwargs)
        cache.set(cache_key, resp.data, 60 * 10)  # 10 минут
        return resp