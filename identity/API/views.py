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


def get_otp_email_html(otp):
    return f"""
    <!DOCTYPE html>
    <html>
    <body style="margin:0;padding:0;background:#f4f4f4;font-family:Arial,sans-serif;">
      <table width="100%" cellpadding="0" cellspacing="0">
        <tr>
          <td align="center" style="padding:40px 0;">
            <table width="500" cellpadding="0" cellspacing="0" style="background:#ffffff;border-radius:8px;overflow:hidden;">

              <!-- Header -->
              <tr>
                <td style="background:#1a1a2e;padding:30px;text-align:center;">
                  <h1 style="color:#ffffff;margin:0;font-size:24px;">Express Auth</h1>
                </td>
              </tr>

              <!-- Body -->
              <tr>
                <td style="padding:40px 30px;">
                  <p style="color:#333;font-size:16px;">Hello,</p>
                  <p style="color:#333;font-size:16px;">Your OTP for password reset is:</p>

                  <!-- OTP Box -->
                  <div style="text-align:center;margin:30px 0;">
                    <span style="background:#f0f0f0;padding:15px 40px;font-size:32px;font-weight:bold;letter-spacing:8px;border-radius:6px;color:#1a1a2e;">
                      {otp}
                    </span>
                  </div>

                  <p style="color:#666;font-size:14px;">This OTP is valid for <strong>10 minutes</strong>.</p>
                  <p style="color:#666;font-size:14px;">If you did not request this, please ignore this email.</p>
                </td>
              </tr>

              <!-- Footer -->
              <tr>
                <td style="background:#f9f9f9;padding:20px;text-align:center;border-top:1px solid #eee;">
                  <p style="color:#999;font-size:12px;margin:0;">© 2026 Express Auth. All rights reserved.</p>
                </td>
              </tr>

            </table>
          </td>
        </tr>
      </table>
    </body>
    </html>
    """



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
        cache.set(f"otp:{email}",otp,600)

        send_mail(
            subject="OTP for password change",
            message="",
            from_email = settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            html_message=get_otp_email_html(otp),
            fail_silently=False,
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




