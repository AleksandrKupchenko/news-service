from django.urls import path
from .views import RegisterView, ActivateView
from .views import ArticlesListView, ArticlesUpdateView

urlpatterns = [
  path("auth/register/", RegisterView.as_view()),
  path("auth/activate/", ActivateView.as_view()),
  path("articles/", ArticlesListView.as_view(), name="articles_list"),
  path("articles/update/", ArticlesUpdateView.as_view(), name="articles_update"),
]

