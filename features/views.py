from django.shortcuts import render

# Create your views here.


# Rest Modules
from rest_framework.views import APIView
from rest_framework import viewsets
from rest_framework.viewsets import ModelViewSet
from rest_framework.response import Response
from rest_framework import status

# Permissions Module
from rest_framework.permissions import IsAuthenticated
from features.permissions import IsManager, IsCustomer, IsEmployee, IsCustomerEmployeeOrManager
from rest_framework.exceptions import PermissionDenied, ValidationError


# DB Table And Serializers
from features.models import CustomUser, Loan, RepaymentHistory
from features.serializers import UserCreateSerializer, LoginSerializer, CustomerSerializer, LoanSerializer, LoanRepaymentSerializer

# JWT Modules
from rest_framework_simplejwt.tokens import RefreshToken

# To Restrict Concurrent DB Calls
from django.db import transaction

from decimal import Decimal


# Customer Creation API 
class UserCreateViewSet(ModelViewSet):
    queryset = CustomUser.objects.all()
    serializer_class = UserCreateSerializer
    permission_classes = [IsAuthenticated, IsManager]


class UserCreateViewSet(ModelViewSet):
    permission_classes = [IsAuthenticated, IsCustomerEmployeeOrManager]

    def get_serializer_class(self):
        if self.action == 'list':
            return CustomerSerializer
        return UserCreateSerializer

    def get_queryset(self):
        user = self.request.user
        request_type = self.request.query_params.get('type')  # customer / employee

        print("the user is ", user, user.role)
        # type is mandatory
        if not request_type:
            raise ValidationError({
                "type": "This query parameter is required (customer / employee)"
            })

        # EMPLOYEE → customers only
        if user.role == 'employee':
            if request_type != 'customer':
                raise PermissionDenied("Employees can access only customers")
            return CustomUser.objects.filter(role='customer')

        # MANAGER → customers OR employees
        if user.role == 'manager':
            if request_type not in ['customer', 'employee']:
                raise ValidationError("Invalid type value")
            return CustomUser.objects.filter(role=request_type)

        return CustomUser.objects.none()
    
# User, Employee And Manager Login API 
class LoginView(APIView):
    authentication_classes = []  
    permission_classes = []

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data['user']
        refresh = RefreshToken.for_user(user)

        return Response({
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "role": user.role,
            "email": user.email,
            "user_id": user.pk
        }, status=status.HTTP_200_OK)



class CustomerDetails(APIView):
    permission_classes = [IsAuthenticated, IsCustomerEmployeeOrManager]

    def get(self, request,customer_id=None):
        user = request.user

        # CASE 1: CUSTOMER → can see ONLY own data
        if user.role == 'customer':
            serializer = CustomerSerializer(user)
            return Response(serializer.data)

        # CASE 2: EMPLOYEE / MANAGER → customer_id REQUIRED
        if not customer_id:
            return Response(
                {"error": "customer_id is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            customer = CustomUser.objects.get(
                customer_id=customer_id,
                role='customer'
            )
        except CustomUser.DoesNotExist:
            return Response(
                {"error": "Customer not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = CustomerSerializer(customer)
        return Response(serializer.data)


class ProvideLoad(viewsets.ModelViewSet):
    queryset = Loan.objects.all()
    serializer_class = LoanSerializer
    permission_classes = [IsAuthenticated,IsManager]


class LoanRepay(APIView):
    permission_classes = [IsAuthenticated, IsCustomerEmployeeOrManager]

    @transaction.atomic
    def post(self, request):
        serializer = LoanRepaymentSerializer(
            data=request.data,
            context={"request": request}
        )
        serializer.is_valid(raise_exception=True)

        loan = serializer.validated_data["loan"]
        amount = serializer.validated_data["amount"]

        loan.amount_paid += amount

        if loan.amount_paid == loan.total_amount:
            loan.status = "completed"

        loan.save(update_fields=["amount_paid", "status"])

        RepaymentHistory.objects.create(
            loan=loan,
            amount_paid=amount,
            amount_due=loan.pending_amount()
        )

        return Response(
            {
                "message": "Repayment successful",
                "loan_id": loan.id,
                "paid_amount": str(amount),
                "total_paid": str(loan.amount_paid),
                "pending_amount": str(loan.pending_amount()),
                "status": loan.status,
            },
            status=status.HTTP_200_OK
        )



class ApplyInterestAPI(APIView):
    permission_classes = [IsAuthenticated, IsManager]

    def post(self, request):
        interest_percent = request.data.get("interest_percent")

        from features.tasks import apply_interest_to_all_accounts
        try:
            interest_percent = Decimal(interest_percent)
            if interest_percent <= 0:
                raise ValueError
        except Exception:
            return Response(
                {"error": "Invalid interest percent"},
                status=400
            )

        # apply_interest_to_all_accounts(str(interest_percent))

        apply_interest_to_all_accounts.delay(str(interest_percent))
        


        return Response(
            {"message": "Interest application started"},
            status=202
        )
