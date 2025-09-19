import secrets
from datetime import timedelta
import pytz
from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone

class User(AbstractUser):
    is_active = models.BooleanField(default=False)
    email = models.EmailField(unique=True, max_length=100)

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.is_active = True
        super().save(*args, **kwargs)


class ActivationCode(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='activation')
    code = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expired_at = models.DateTimeField(null=True, blank=True)

    @classmethod
    def generate_for(cls, user, lifetime_minutes=60):
        # Проверяем, есть ли уже код
        obj, created = cls.objects.get_or_create(user=user)
        if created or obj.expired_at is None:
            # Генерируем новый код
            obj.code = secrets.token_urlsafe(24)
            almaty_tz = pytz.timezone("Asia/Almaty")
            obj.expired_at = timezone.now().astimezone(almaty_tz) + timedelta(minutes=lifetime_minutes)
            obj.save()
        return obj

    def is_valid(self):
        almaty_tz = pytz.timezone("Asia/Almaty")
        now = timezone.now().astimezone(almaty_tz)
        return self.expired_at is None or self.expired_at > now
