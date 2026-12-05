from rest_framework import  serializers
from django.contrib.auth import get_user_model

User = get_user_model()

class RegisterUserSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=100)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    confirm_password=serializers.CharField(write_only=True)

    def validate_email(self, attrs):
        if User.objects.filter(email=attrs).exists():
            raise serializers.ValidationError("This email is already associated with us ")
        return attrs
    def validate(self, attrs):
        if attrs['password'] != attrs['confirm_password']:
            raise serializers.ValidationError('2 passwords are not matching with each other ')
        return attrs

    def create(self, validated_data):
        validated_data.pop("confirm_password")
        return User.objects.create_user(**validated_data)

class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password =serializers.CharField(write_only=True)

class ViewMe(serializers.ModelSerializer):
    class Meta:
        model =User
        fields =['id','email','username','first_name','Surname']


# FORGOT/RESET/RESAVE PASSWORD SERIALIZERS

class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()

class VerifyOtpSerializer(serializers.Serializer):
    otp = serializers.CharField(max_length=6)
    email = serializers.EmailField()

class ResetPasswordSerialiser(serializers.Serializer):
    email = serializers.EmailField()
    password=serializers.CharField(write_only=True)
    confirm_password=serializers.CharField(write_only=True)
    refresh_token = serializers.CharField(write_only=True)

    def validate(self, attrs):
        if attrs["password"] != attrs["confirm_password"]:
            raise serializers.ValidationError("password and confirm password aren't matching ")
        return attrs
