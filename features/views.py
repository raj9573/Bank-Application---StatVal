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
from features.models import CustomUser
from features.serializers import UserCreateSerializer, LoginSerializer, CustomerSerializer

# JWT Modules
from rest_framework_simplejwt.tokens import RefreshToken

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
    authentication_classes = []  # No token required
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

        # 🔹 CASE 1: CUSTOMER → can see ONLY own data
        if user.role == 'customer':
            serializer = CustomerSerializer(user)
            return Response(serializer.data)

        # 🔹 CASE 2: EMPLOYEE / MANAGER → customer_id REQUIRED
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
