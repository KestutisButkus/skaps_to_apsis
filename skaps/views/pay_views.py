from decimal import Decimal

from django.http import Http404
from django.shortcuts import get_object_or_404, render
from skaps.models import Orders
from skaps.utils.decorators import permission


@permission(Orders)
def pay_view(request, order_id):
    order = get_object_or_404(Orders.objects.select_related("customer", "customers_group"), id=order_id)
    if not request.user.is_superuser:
        if order.customer and order.customer.user_id != request.user.id and (
            not order.customers_group or order.customers_group.created_by_id != request.user.id
        ):
            raise Http404("Sąskaita nerasta.")
        if not order.customer and (
            not order.customers_group or order.customers_group.created_by_id != request.user.id
        ):
            raise Http404("Sąskaita nerasta.")

    amount = max(order.pay or Decimal("0.00"), Decimal("0.00"))
    purpose = f"Sąskaita Nr. {order.invoice_number or '-'}"

    account = order.customers_group.accounts.first() if order.customers_group else None
    if not account:
        return render(request, "pay.html", {
            "banks": [],
            "order": order,
            "missing_account": True,
        })

    banks = [
        {
            "name": "Swedbank",
            "logo_url": "https://logonoid.com/images/swedbank-logo.png",
            "link": "https://www.swedbank.lt/private"
        },
        {
            "name": "SEB",
            "logo_url": "https://assets.stickpng.com/images/5a27d03b52b1cc0d022e6d6d.png",
            "link": "https://e.seb.lt/ib/login"
        },
        {
            "name": "Luminor",
            "logo_url": "https://www.topdarbadevejs.lv/wp-content/uploads/2021/03/luminor_burgundy.png",
            "link": "https://ib.luminor.lt/"
        },
        {
            "name": "Revolut",
            "logo_url": "https://assets.stickpng.com/images/629794c9e01809629f11358a.png",
            "link": "https://www.revolut.com"
        },
    ]

    for bank in banks:
        bank.update({
            "receiver": account.account_owner or order.group_name_snapshot,
            "iban": account.account_number,
            "amount": f"{amount:.2f}",
            "purpose": purpose
        })

    return render(request, "pay.html", {
        "banks": banks,
        "order": order,
        "missing_account": False,
    })

def bank_login_url(name):
    name = name.lower()
    if "swedbank" in name:
        return "https://www.swedbank.lt/privatiems"
    elif "seb" in name:
        return "https://www.seb.lt/privatiems"
    elif "luminor" in name:
        return "https://www.luminor.lt/lt"
    elif "revolut" in name:
        return "https://www.revolut.com"
    return "#"