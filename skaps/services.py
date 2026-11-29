from decimal import Decimal, ROUND_CEILING
from typing import Optional, Dict, Any
from django.db import transaction
from skaps.models import Customer, CustomerData, CustomersGroup, CustomersGroupData, Orders, InvoiceSequence, Prices, Period
from skaps.recalculation_service import recalculate_customer_timeline

def calculate_order_financials(
    group: CustomersGroup,
    prices: Prices,
    old_kwh: int,
    new_kwh: int,
    customer: Optional[Customer] = None
) -> Dict[str, Any]:
    """
    Calculates order financial values (kWh difference, price, fees, and totals with ROUND_CEILING).
    """
    customers_count = group.customers.count() or 1
    kwh_diff = max(new_kwh - old_kwh, 0)
    
    kwh_diff_decimal = Decimal(str(kwh_diff))
    kwh_price_decimal = Decimal(str(prices.kwh_price))
    count_decimal = Decimal(str(customers_count))

    total_kwh_price = kwh_diff_decimal * kwh_price_decimal

    if customer:
        price_service = Decimal(str(prices.price_service)) / count_decimal
        price_additional = Decimal(str(prices.price_additional)) / count_decimal
        balance = Decimal(str(customer.customer_balance))
    else:
        price_service = Decimal(str(prices.price_service))
        price_additional = Decimal(str(prices.price_additional))
        balance = Decimal(str(group.customers_group_balance))

    exact_total = total_kwh_price + price_service + price_additional
    total_price = exact_total.quantize(Decimal("0.01"), rounding=ROUND_CEILING)
    pay = (total_price + balance).quantize(Decimal("0.01"), rounding=ROUND_CEILING)

    return {
        "customers_count": customers_count,
        "kwh_diff": kwh_diff,
        "total_kwh_price": total_kwh_price,
        "price_service": price_service,
        "price_additional": price_additional,
        "total_price": total_price,
        "balance": balance,
        "pay": pay,
        "kwh_price_decimal": kwh_price_decimal,
    }


@transaction.atomic
def process_order_creation(
    group: CustomersGroup,
    period: Period,
    prices: Prices,
    old_kwh: int,
    new_kwh: int,
    customer: Optional[Customer] = None,
    custom_kwh_price: Optional[Decimal] = None
) -> Orders:
    """
    Safely creates or updates an order and meter readings atomically with locking.
    """
    if custom_kwh_price is not None:
        active_prices = Prices(
            kwh_price=Decimal(str(custom_kwh_price)),
            price_service=prices.price_service,
            price_additional=Decimal("0.00"),
            customers_group=group,
            period=period
        )
    else:
        active_prices = prices

    existing_filter = {"customers_group": group, "period": period}
    if customer:
        existing_filter["customer"] = customer
    else:
        existing_filter["customer__isnull"] = True

    existing_orders = list(Orders.objects.select_for_update().filter(**existing_filter))
    reused_invoice_number = None
    for existing in existing_orders:
        if not reused_invoice_number and existing.invoice_number:
            reused_invoice_number = existing.invoice_number
        existing.delete()

    if customer:
        locked_customer = Customer.objects.select_for_update().get(pk=customer.pk)
        current_balance = locked_customer.customer_balance
        customer_name_snapshot = locked_customer.customer_name
        group_name_snapshot = group.customers_group_name
        CustomerData.objects.update_or_create(
            customer=locked_customer,
            period=period,
            defaults={
                "customer_previous_kwh_data": old_kwh,
                "customer_new_kwh_data": new_kwh,
            },
        )
    else:
        locked_group = CustomersGroup.objects.select_for_update().get(pk=group.pk)
        current_balance = locked_group.customers_group_balance
        customer_name_snapshot = ""
        group_name_snapshot = locked_group.customers_group_name
        CustomersGroupData.objects.update_or_create(
            customers_group=locked_group,
            period=period,
            defaults={
                "customers_group_previous_kwh_data": old_kwh,
                "customers_group_new_kwh_data": new_kwh,
            },
        )

    fin = calculate_order_financials(group, active_prices, old_kwh, new_kwh, customer=locked_customer if customer else None)

    if reused_invoice_number:
        invoice_number = reused_invoice_number
    else:
        seq, _ = InvoiceSequence.objects.select_for_update().get_or_create(group=group)
        if seq.value > 9999:
            from skaps.utils.validators import increment_prefix
            seq.prefix = increment_prefix(seq.prefix)
            seq.value = 1
        invoice_number = f"{seq.prefix}-{seq.value:04d}"
        seq.value += 1
        seq.save()

    order = Orders.objects.create(
        customers_group=group,
        customers_group_size=fin["customers_count"],
        customer=locked_customer if customer else None,
        period=period,
        previous_kwh_data=old_kwh,
        new_kwh_data=new_kwh,
        kwh_difference=fin["kwh_diff"],
        kwh_price=fin["kwh_price_decimal"],
        total_kwh_price=fin["total_kwh_price"],
        price_service=fin["price_service"],
        price_additional=fin["price_additional"],
        total_price=fin["total_price"],
        balance=current_balance,
        pay=fin["pay"],
        customer_name_snapshot=customer_name_snapshot,
        group_name_snapshot=group_name_snapshot,
        invoice_number=invoice_number,
    )

    return order
