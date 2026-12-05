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
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Password Reset Code</title></head>
<body style="margin:0;min-height:100vh;display:grid;place-items:center;padding:16px;box-sizing:border-box;background:linear-gradient(135deg,#dfe6f5,#fff 45%,#f4f4f6);font-family:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;color:#1a1a1a">
<main style="width:100%;max-width:370px;background:#fff;border:1px solid #e3e3e3;border-radius:20px;padding:clamp(18px,5vw,26px);box-sizing:border-box;box-shadow:0 8px 30px rgba(0,0,0,.06)">
  <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap">
    <div style="display:flex;align-items:center;gap:12px;font-weight:600;font-size:17px"><div style="width:40px;height:40px;border-radius:10px;background:#1a1a1a;color:#fff;display:grid;place-items:center;font-family:Georgia,serif;font-size:18px">E</div>Express Bank</div>
    <div style="display:flex;align-items:center;gap:5px;font-size:12px;padding:6px 10px;border-radius:999px;white-space:nowrap;background:#eef0ee;color:#555"><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>Password reset</div>
  </div>
  <h1 style="font-size:20px;font-weight:600;margin:24px 0 18px">Your password reset code</h1>
  <div style="display:flex;gap:clamp(4px,1.6vw,8px)">
    <span style="flex:1;aspect-ratio:1/1.12;max-width:56px;display:grid;place-items:center;border:1px solid #dcdcdc;border-radius:12px;font-size:clamp(20px,6vw,26px);font-weight:600">8</span><span style="flex:1;aspect-ratio:1/1.12;max-width:56px;display:grid;place-items:center;border:1px solid #dcdcdc;border-radius:12px;font-size:clamp(20px,6vw,26px);font-weight:600">4</span><span style="flex:1;aspect-ratio:1/1.12;max-width:56px;display:grid;place-items:center;border:1px solid #dcdcdc;border-radius:12px;font-size:clamp(20px,6vw,26px);font-weight:600">5</span><span style="flex:1;aspect-ratio:1/1.12;max-width:56px;display:grid;place-items:center;border:1px solid #dcdcdc;border-radius:12px;font-size:clamp(20px,6vw,26px);font-weight:600">3</span><span style="flex:1;aspect-ratio:1/1.12;max-width:56px;display:grid;place-items:center;border:1px solid #dcdcdc;border-radius:12px;font-size:clamp(20px,6vw,26px);font-weight:600">4</span><span style="flex:1;aspect-ratio:1/1.12;max-width:56px;display:grid;place-items:center;border:1px solid #dcdcdc;border-radius:12px;font-size:clamp(20px,6vw,26px);font-weight:600">5</span>
  </div>
  <button onclick="navigator.clipboard?.writeText('845345');this.lastChild.textContent=' Copied!'" style="width:100%;margin-top:18px;display:flex;align-items:center;justify-content:center;gap:8px;padding:15px;border:0;border-radius:12px;background:#1a1a1a;color:#fff;font-family:inherit;font-size:16px;font-weight:600;cursor:pointer"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg> Copy code</button>
  <hr style="border:0;border-top:1px solid #e3e3e3;margin:22px 0 16px">
  <p style="font-size:14px;line-height:1.5;color:#555;margin:0">Ignore this message if you didn't request a password reset. Your account remains secure.</p>
  <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-top:18px;font-size:13px;color:#555">
    <span>© 2026 Express Bank</span>
    <div style="display:flex;align-items:center;gap:5px;font-size:12px;padding:6px 10px;border-radius:999px;white-space:nowrap;background:#fde9e1;color:#b5532b"><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/></svg>Valid for 10 minutes</div>
  </div>
</main>
</body></html>"""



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




