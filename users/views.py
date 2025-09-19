import pytz
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.generics import GenericAPIView

from .models import User, ActivationCode
from .serializers import RegisterSerializer, ActivationSerializer


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save(is_active=False)

        # Генерация активационного кода
        activation = ActivationCode.generate_for(user)

        # Ответ с данными
        return Response({
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "is_active": user.is_active,
            },
            "activation": {
                "code": activation.code,
                "expired_at": activation.expired_at,  
            }
        }, status=status.HTTP_201_CREATED)


class ActivateView(GenericAPIView):
    serializer_class = ActivationSerializer
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data['email']
        code = serializer.validated_data['code']

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response({'detail': 'User not found'}, status=status.HTTP_404_NOT_FOUND)

        if not hasattr(user, 'activation'):
            return Response({'detail': 'Activation code not found'}, status=status.HTTP_400_BAD_REQUEST)

        activation = user.activation

        if activation.code != code:
            return Response({'detail': 'Invalid code'}, status=status.HTTP_400_BAD_REQUEST)

        if not activation.is_valid():
            activation.delete()
            return Response({'detail': 'Code expired'}, status=status.HTTP_400_BAD_REQUEST)

        user.is_active = True
        user.save()
        activation.delete()

        return Response({'detail': 'Activated'}, status=status.HTTP_200_OK)
