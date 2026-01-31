from django.contrib import admin

# Register your models here.

from features.models import CustomUser, BankAccount, Loan, RepaymentHistory, InterestApplicationLog


admin.site.register(CustomUser)
admin.site.register(BankAccount)
admin.site.register(Loan)
admin.site.register(RepaymentHistory)
admin.site.register(InterestApplicationLog)
