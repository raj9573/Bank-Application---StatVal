from features.models import CustomUser, BankAccount

def generate_customer_id():
    last_customer = (
        CustomUser.objects
        .filter(role='customer', customer_id__startswith='CUST')
        .order_by('-created_at')
        .first()
    )

    if not last_customer or not last_customer.customer_id:
        return 'CUST001'

    last_number = int(last_customer.customer_id.replace('CUST', ''))
    new_number = last_number + 1

    return f"CUST{str(new_number).zfill(3)}"

def generate_account_number():
    last_account = (
        BankAccount.objects
        .filter(account_number__startswith='ACC')
        .order_by('-created_at')
        .first()
    )

    if not last_account or not last_account.account_number:
        return 'ACC000001'

    last_number = int(last_account.account_number.replace('ACC', ''))
    new_number = last_number + 1

    return f"ACC{str(new_number).zfill(6)}"


