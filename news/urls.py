from django.urls import path
from .views import ArticlesListView, ArticlesUpdateView

app_name = "news"

urlpatterns = [
    path("", ArticlesListView.as_view(), name="articles_list"),
    path("update/", ArticlesUpdateView.as_view(), name="articles_update"),
]


