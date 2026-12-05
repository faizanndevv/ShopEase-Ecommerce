
import os

from django.conf import settings
from django.core.mail import send_mail


def send_account_activation_email(email, email_token):
    subject = 'Your account needs to be verified'
    email_from = settings.EMAIL_HOST_USER

    site_url = os.getenv(
        'SITE_URL',
        'http://127.0.0.1:8000'
    ).rstrip('/')

    activation_link = (
        f'{site_url}/accounts/activate/{email_token}'
    )

    message = (
        f'Hi, click on the link to activate your account '
        f'{activation_link}'
    )

    return send_mail(
        subject,
        message,
        email_from,
        [email],
        fail_silently=False
    )
