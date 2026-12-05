from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("register/", views.register, name="register"),
    path("login/", auth_views.LoginView.as_view(), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("complaints/", views.my_complaints, name="my_complaints"),
    path("complaints/new/", views.submit, name="submit"),
    path("complaints/<str:number>/", views.complaint_detail, name="complaint_detail"),
]
