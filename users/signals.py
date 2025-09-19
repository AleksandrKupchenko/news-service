from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.mail import send_mail
from django.conf import settings
import pytz
from .models import User, ActivationCode

@receiver(post_save, sender=User)
def send_activation_code(sender, instance, created, **kwargs):
    if created and not instance.is_active:
        # создаём код, если ещё нет
        if not hasattr(instance, 'activation'):
            activation = ActivationCode.generate_for(instance)
        else:
            activation = instance.activation

        # локальное время Алматы для письма
        almaty_tz = pytz.timezone("Asia/Almaty")
        local_expired = activation.expired_at.astimezone(almaty_tz)

        subject = "Активация аккаунта"
        message = f"Ваш код активации: {activation.code}\nСрок действия до: {local_expired.strftime('%Y-%m-%d %H:%M:%S')}"

        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [instance.email],
            fail_silently=False,
        )
