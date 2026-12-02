from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth import login as django_login
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from .serialiser import RegisterUserSerializer,LoginSerializer,ViewMe,ForgotPasswordSerializer,VerifyOtpSerializer,ResetPasswordSerialiser
from rest_framework.authentication import SessionAuthentication

import secrets
from django.core.mail import send_mail
from django.core.cache import cache
from django.conf import settings


User = get_user_model()


def get_token(user):
    refresh = RefreshToken.for_user(user)
    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token)
    }


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterUserSerializer
    permission_classes = [AllowAny]


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = authenticate(
            username=serializer.validated_data['email'],
            password=serializer.validated_data['password']
        )
        if user is None:
            return Response(
                {"detail": "invalid email or password"},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        tokens = get_token(user)

        django_login(request, user)
        request.session["jwt_tokens"] = tokens

        response = Response(
            {"user":ViewMe(user).data},
            status=status.HTTP_200_OK
        )


        response.delete_cookie("access_token", path="/api/")
        response.delete_cookie("refresh_token", path="/api/token/")
        return response

class MeView(generics.RetrieveAPIView):
    authentication_classes = [SessionAuthentication]
    serializer_class = ViewMe
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user

class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self,request):
        serialiser = ForgotPasswordSerializer(data = request.data)
        serialiser.is_valid(raise_exception=True)
        email= serialiser.validated_data['email']

        if not User.objects.filter(email=email).exists():
            return Response({"detail":"no account with this email is associated "},status=status.HTTP_404_NOT_FOUND)

        otp = str(secrets.randbelow(900000)+100000)
        cache.set(f"otp{email}",otp,600)

        send_mail(
            subject="OTP for password change",
            message=f"here is ur otp{otp} for password change \n valid only for 60 years ",
            from_email = settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email]
        )

        return Response({"detail":"otp sent to ur affiliated email address please check it out"})


class VerifyOtpView(APIView):
    permission_classes = [AllowAny]

    def post(self,request):
        serialiser= VerifyOtpSerializer(data =request.data)
        serialiser.is_valid(raise_exception=True)
        otp = serialiser.validated_data['otp']
        email = serialiser.validated_data['email']

        stored_otp = cache.get(f"otp{email}")

        if not stored_otp and  otp != stored_otp:
            return Response({"detail":"the otp is incorrect or expired "},status=status.HTTP_404_NOT_FOUND)

        cache.delete(f"otp:{email}")
        cache.set(f"otp_verified:{email}","True",600)

        return Response({"detail":"otp verified successfully "},status=status.HTTP_200_OK)



class ResetPasswordView(APIView):
    permission_classes = [AllowAny]
    def post(self,request):
        serialiser = ResetPasswordSerialiser(data=request.data)
        serialiser.is_valid(raise_exception=True)
        email = serialiser.validated_data["email"]

        if not cache.get(f"otp_verified:{email}"):
            return Response({"details":"Otp not verified or session expired  retry "},status=status.HTTP_404_NOT_FOUND)

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response({"detail":"user not found "},status=status.HTTP_404_NOT_FOUND)

        user.set_password(serialiser.validated_data["confirm_password"])
        user.save()
        cache.delete(f"otp_verified:{email}")
        return Response({"detail":"password change successfully done "},status=status.HTTP_200_OK)




