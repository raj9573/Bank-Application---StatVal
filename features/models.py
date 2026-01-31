from django.db import models

# Create your models here.

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin

from features.utils.models import BaseModel

class CustomUserManager(BaseUserManager):
    def create_user(self, email, mobile_number, role, password=None,customer_id=None):
        if not email:
            raise ValueError("Email is required")

        user = self.model(
            email=self.normalize_email(email),
            mobile_number=mobile_number,
            role=role,
            customer_id=customer_id
        )
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, mobile_number, password):
        user = self.create_user(
            email=email,
            mobile_number=mobile_number,
            role='manager',
            password=password
        )
        user.is_staff = True
        user.is_superuser = True
        user.save(using=self._db)
        return user


class CustomUser(AbstractBaseUser, PermissionsMixin):
    ROLE_CHOICES = (
        ('customer', 'Customer'),
        ('employee', 'Employee'),
        ('manager', 'Manager'),
    )

    email = models.EmailField(unique=True)
    mobile_number = models.CharField(max_length=10)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    customer_id = models.CharField(max_length=20,blank=True,null=True,unique=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['mobile_number']

    objects = CustomUserManager()

    def __str__(self):
        return f"{self.email} ({self.role})"



class BankAccount(BaseModel):
    user = models.OneToOneField(
        CustomUser,
        on_delete=models.CASCADE,
        limit_choices_to={'role': 'customer'}
    )
    account_number = models.CharField(max_length=20,blank=True,null=True)
    balance = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Account - {self.user.email}"


class Loan(BaseModel):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('completed', 'Completed'),
    )

    account = models.ForeignKey(
        BankAccount,
        on_delete=models.CASCADE,
        related_name='loans'
    )
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)
    amount_paid = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def pending_amount(self):
        return self.total_amount - self.amount_paid

    def __str__(self):
        return f"Loan {self.id} - {self.account.user.email}"

class InterestApplicationLog(models.Model):
    account = models.ForeignKey(BankAccount, on_delete=models.CASCADE)
    interest_percent = models.DecimalField(max_digits=5, decimal_places=2)
    old_balance = models.DecimalField(max_digits=12, decimal_places=2)
    new_balance = models.DecimalField(max_digits=12, decimal_places=2)

    applied_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Interest applied to {self.account.user.email}"


class RepaymentHistory(BaseModel):
    loan = models.ForeignKey(Loan,on_delete=models.CASCADE)
    amount_paid = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    amount_due = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)

    def __str__(self):

        return str(self.loan.id) + ' - ' + str(self.amount_paid) + ' - ' + str(self.amount_due)  