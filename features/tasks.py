from celery import shared_task
from decimal import Decimal
from django.db import transaction
from .models import BankAccount, InterestApplicationLog


@shared_task(bind=True, max_retries=5)
def apply_interest_to_all_accounts(self, interest_percent):
    try:
        interest_percent = Decimal(interest_percent)

        # print("the interest rate is ", interest_percent)
        
        accounts = BankAccount.objects.select_related("user").filter(
            user__role="customer"
        )

        updated_accounts = []

        with transaction.atomic():
            for account in accounts:
                old_balance = account.balance
                interest = (account.balance * interest_percent) / Decimal("100")
                account.balance += interest
                account.save(update_fields=["balance"])

                InterestApplicationLog.objects.create(
                    account=account,
                    interest_percent=interest_percent,
                    new_balance=account.balance,
                    old_balance = old_balance
                )

                updated_accounts.append({
                    "customer_id": account.user.id,
                    "new_balance": float(account.balance)
                })

        return updated_accounts

    except Exception as exc:
        raise self.retry(exc=exc, countdown=30)
