import secrets
from .API.emails_otp import get_otp_email_html
from celery import shared_task
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.mail import send_mail

User = get_user_model()


@shared_task
def send_password_reset_otp(email):
    user = User.objects.filter(email__iexact=email).first()
    if user is None:
        return

    otp = str(secrets.randbelow(900_000) + 100_000)
    cache.set(f"otp:{user.email}", otp, timeout=600)

    send_mail(
        subject="OTP for password reset",
        message=f"Your password reset code is {otp}. It expires in 10 minutes.",
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        html_message=get_otp_email_html(otp),
        fail_silently=False,
    )

@shared_task
def send_password_changed_email(user_id):
    user = User.objects.filter(pk=user_id).first()
    if user is None:
        return

    send_mail(
        subject="Your password was changed",
        message=(
            "Your account password was changed. "
            "If you didn't do this, contact support."
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )