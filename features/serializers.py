from rest_framework import serializers
from .models import CustomUser, BankAccount
from django.contrib.auth import authenticate
from rest_framework import serializers
from features.utils import generate_customer_id, generate_account_number

# Create user
class UserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = CustomUser
        fields = ('email', 'mobile_number', 'role', 'password')

    def validate_role(self, value):
        if value not in ['customer', 'employee']:
            raise serializers.ValidationError(
                "Manager can create only customer or employee"
            )
        return value

    def create(self, validated_data):
        password = validated_data.pop('password')
        role = validated_data.get('role')
        if role == 'customer':
            validated_data['customer_id'] = generate_customer_id()
        user = CustomUser.objects.create_user(
            password=password,
            **validated_data
        )

        # ✅ Auto-create bank account for customers
        if role == 'customer':
            BankAccount.objects.create(
                user=user,
                balance=0.00,
                account_number = generate_account_number()
            )
        return user


# To Retreice The Customer Details
class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = ['customer_id', 'email', 'mobile_number', 'role']

# Login Validation Serializer
class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        user = authenticate(
            email=data['email'],
            password=data['password']
        )

        if not user:
            raise serializers.ValidationError("Invalid email or password")

        if not user.is_active:
            raise serializers.ValidationError("User account is disabled")

        data['user'] = user
        return data
