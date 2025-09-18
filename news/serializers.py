from rest_framework import serializers
from .models import User
from .models import Article

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    class Meta:
        model = User
        fields = ("email","password","full_name")
    def create(self, validated):
        pwd = validated.pop("password")
        user = User.objects.create_user(**validated)
        user.set_password(pwd)
        user.save()
        return user

class ActivationSerializer(serializers.Serializer):
    email = serializers.EmailField()
    code = serializers.CharField()

class ArticleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Article
        fields = "__all__"
