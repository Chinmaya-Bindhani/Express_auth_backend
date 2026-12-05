from django.urls import  path
from . views import  MeView,RegisterView,LoginView,ForgotPasswordView,VerifyOtpView,ResetPasswordView,health_check
from rest_framework_simplejwt.views import TokenRefreshView
urlpatterns = [
    path("register/", RegisterView.as_view()),
    path("login/", LoginView.as_view()),
    path("token/refresh/", TokenRefreshView.as_view()),
    path("me/",MeView.as_view(),name='per_user_details'),
    path('forgot-password/', ForgotPasswordView.as_view()),
    path('verify-otp/', VerifyOtpView.as_view()),
    path('reset-password/', ResetPasswordView.as_view()),
    path('healt-check/', health_check,name="health-check"),

]
