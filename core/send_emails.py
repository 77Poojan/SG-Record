from django.core.mail import send_mail


def send_email_view(subject, message, from_email, recipient_list):
    send_mail(subject, message, from_email, recipient_list)
