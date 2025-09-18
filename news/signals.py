from django.db.models.signals import post_save
from django.dispatch import receiver
from django.core.mail import send_mail
from .models import User, ActivationCode

@receiver(post_save, sender=User)
def create_activation_code(sender, instance, created, **kwargs):
    if created:
        activation = ActivationCode.generate_for(instance)
        send_mail("Activation code",
                  f"Your activation code: {activation.code}",
                  None,
                  [instance.email])
