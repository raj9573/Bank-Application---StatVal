from rest_framework import serializers
from .models import CustomUser, BankAccount, Loan
from django.contrib.auth import authenticate
from rest_framework import serializers
from features.utils.utils import generate_customer_id, generate_account_number
from decimal import Decimal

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

class LoanReadSerializer(serializers.ModelSerializer):
    pending_amount = serializers.SerializerMethodField()

    class Meta:
        model = Loan
        fields = [
            "id",
            "total_amount",
            "amount_paid",
            "status",
            "pending_amount",
            "created_at",
        ]

    def get_pending_amount(self, obj):
        return obj.pending_amount()


# To Retreice The Customer Details
class CustomerSerializer(serializers.ModelSerializer):
    loans = LoanReadSerializer(
        source="bankaccount.loans",
        many=True,
        read_only=True
    )
    class Meta:
        model = CustomUser
        fields = ['customer_id', 'email', 'mobile_number', 'role', 'loans']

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


class LoanSerializer(serializers.ModelSerializer):
    customer_id = serializers.CharField(write_only=True)
    pending_amount = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Loan
        fields = [
            "id", "customer_id", "total_amount", "amount_paid", "status", "pending_amount", "created_at",
        ]
        read_only_fields = ["amount_paid", "status", "created_at"]

    def get_pending_amount(self, obj):
        return obj.pending_amount()

    def validate_customer_id(self, value):
        try:
            user = CustomUser.objects.get(customer_id=value, role="customer")
        except CustomUser.DoesNotExist:
            raise serializers.ValidationError("Invalid customer ID")
        return value

    def create(self, validated_data):
        customer_id = validated_data.pop("customer_id")

        user = CustomUser.objects.get(customer_id=customer_id, role="customer")

        try:
            account = BankAccount.objects.get(user=user)
        except BankAccount.DoesNotExist:
            raise serializers.ValidationError("Bank account not found for this customer")

        loan = Loan.objects.create(
            account=account,
            total_amount=validated_data["total_amount"],
            amount_paid=0,
            status="pending",
        )

        return loan


class LoanRepaymentSerializer(serializers.Serializer):
    loan_id = serializers.IntegerField(required=False)
    customer_id = serializers.CharField(required=False)
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)

    def validate(self, attrs):
        request = self.context["request"]
        user = request.user
        amount = attrs["amount"]

        if amount <= Decimal("0.00"):
            raise serializers.ValidationError("Amount must be greater than zero")

        loan = None

        if user.role == "customer":

            if "customer_id" in attrs:
                raise serializers.ValidationError(
                    "Customer ID is not allowed for customer payments"
                )

            if "loan_id" in attrs:
                try:
                    loan = Loan.objects.get(
                        id=attrs["loan_id"],
                        account__user=user,
                        status="pending"
                    )
                except Loan.DoesNotExist:
                    raise serializers.ValidationError("No active loan found")

            else:
                try:
                    loan = Loan.objects.get(
                        account__user=user,
                        status="pending"
                    )
                except Loan.DoesNotExist:
                    raise serializers.ValidationError("No active loan")

        else:

            if "loan_id" in attrs:
                try:
                    loan = Loan.objects.get(
                        id=attrs["loan_id"],
                        status="pending"
                    )
                except Loan.DoesNotExist:
                    raise serializers.ValidationError("No active loan found")

            elif "customer_id" in attrs:
                try:
                    customer = CustomUser.objects.get(
                        customer_id=attrs["customer_id"],
                        role="customer"
                    )
                except CustomUser.DoesNotExist:
                    raise serializers.ValidationError("Invalid customer_id")

                try:
                    loan = Loan.objects.get(
                        account__user=customer,
                        status="pending"
                    )
                except Loan.DoesNotExist:
                    raise serializers.ValidationError(
                        "No active loan for this customer"
                    )
            else:
                raise serializers.ValidationError(
                    "Either loan_id or customer_id is required"
                )

        if amount > loan.pending_amount():
            raise serializers.ValidationError(
                f"Overpayment not allowed. Pending amount is {loan.pending_amount()}"
            )

        attrs["loan"] = loan
        return attrs
    

