from django.contrib import admin

# Register your models here.

from features.models import CustomUser, BankAccount, Loan


admin.site.register(CustomUser)
admin.site.register(BankAccount)
admin.site.register(Loan)
