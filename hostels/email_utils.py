import secrets
import logging
from datetime import timedelta
from django.conf import settings
from django.core.mail import EmailMessage
from django.template.loader import render_to_string
from django.utils import timezone

logger = logging.getLogger(__name__)


def send_email_confirmation(user, request=None):
    from .models import EmailConfirmation
    
    token = secrets.token_urlsafe(32)
    expires_at = timezone.now() + timedelta(hours=24)
    
    EmailConfirmation.objects.create(
        user=user,
        token=token,
        expires_at=expires_at
    )
    
    if request:
        site_url = request.build_absolute_uri('/')
    else:
        site_url = 'http://localhost:8000'
    
    confirmation_url = f"{site_url.rstrip('/')}/confirm-email/{token}/"
    
    subject = "Confirm your email for Hostel"
    message = render_to_string('emails/confirm_email.html', {
        'user': user,
        'confirmation_url': confirmation_url,
        'site_url': site_url,
    })
    
    email = EmailMessage(
        subject=subject,
        body=message,
        from_email='noreply@ehostelfinder.com',
        to=[user.email],
    )
    email.content_subtype = 'html'
    email.send(fail_silently=True)
    
    return token


def send_welcome_email(user):
    subject = "Welcome to Hostel!"
    message = render_to_string('emails/welcome.html', {
        'user': user,
    })
    
    email = EmailMessage(
        subject=subject,
        body=message,
        from_email='noreply@ehostelfinder.com',
        to=[user.email],
    )
    email.content_subtype = 'html'
    email.send(fail_silently=True)


def send_booking_receipt(booking, request=None):
    if request:
        site_url = request.build_absolute_uri('/')
    else:
        site_url = 'http://localhost:8000'

    payment = booking.payments.filter(payment_status='Paid').order_by('-paid_at', '-created_at').first()
    subject = (
        f"Payment Receipt - {booking.booking_reference}"
        if payment else f"Booking Confirmation - {booking.booking_reference}"
    )
    message = render_to_string('emails/booking_receipt.html', {
        'booking': booking,
        'payment': payment,
        'site_url': site_url.rstrip('/'),
    })

    email = EmailMessage(
        subject=subject,
        body=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[booking.customer.email],
    )
    email.content_subtype = 'html'
    try:
        sent_count = email.send(fail_silently=False)
        if sent_count != 1:
            raise RuntimeError(f"Payment receipt was not sent to {booking.customer.email}.")
        return sent_count
    except Exception:
        logger.exception("Could not send booking/payment email to %s", booking.customer.email)
        raise


def send_password_reset_email(user, request):
    from .models import PasswordResetToken
    
    token = secrets.token_urlsafe(32)
    expires_at = timezone.now() + timedelta(hours=1)
    
    PasswordResetToken.objects.create(
        user=user,
        token=token,
        expires_at=expires_at
    )
    
    if request:
        site_url = request.build_absolute_uri('/')
    else:
        site_url = 'http://localhost:8000'
    
    reset_url = f"{site_url.rstrip('/')}/reset-password/{token}/"
    
    subject = "Reset your Hostel password"
    message = render_to_string('emails/password_reset.html', {
        'user': user,
        'reset_url': reset_url,
        'site_url': site_url,
    })
    
    email = EmailMessage(
        subject=subject,
        body=message,
        from_email='noreply@ehostelfinder.com',
        to=[user.email],
    )
    email.content_subtype = 'html'
    email.send(fail_silently=True)
    
    return token