from django.urls import path
from .views import github_login, CallbackView, WelcomeView


urlpatterns = [
    path("github-login", github_login),
    path("callback", CallbackView.as_view(), name="callback"),
    path("welcome", WelcomeView.as_view(), name="welcome"),
]