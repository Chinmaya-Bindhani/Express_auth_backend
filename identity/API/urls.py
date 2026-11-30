from django.urls import  path
from . views import  MeView,RegisterView,LoginView
from rest_framework_simplejwt.views import TokenRefreshView
urlpatterns = [
    path("register/", RegisterView.as_view()),
    path("login/", LoginView.as_view()),
    path("token/refresh/", TokenRefreshView.as_view()),
    path("me/",MeView.as_view(),name='per_user_details'),
]
