from django.urls import path
from . import views

urlpatterns = [
    path("csrf/", views.csrf, name="csrf"),
    path("auth/register/", views.register, name="register"),
    path("auth/login/", views.login_view, name="login"),
    path("auth/google/", views.google_login, name="google-login"),
    path("auth/google/link/", views.link_google, name="google-link"),
    path("auth/logout/", views.logout_view, name="logout"),
    path("auth/profile/", views.profile, name="profile"),
    path("auth/password/change/", views.change_password, name="password-change"),
    path("auth/password/reset/", views.password_reset, name="password-reset"),
]
