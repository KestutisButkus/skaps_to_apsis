import uuid
from typing import Union, Optional
from decimal import Decimal, ROUND_CEILING

# Existing imports retained

from decimal import Decimal, ROUND_CEILING
from typing import Optional, Union
from django.db import transaction
from django.db.models import Sum

from skaps.models import Customer, CustomerData, Orders, Payments, Period, Prices


@transaction.atomic
def recalculate_customer_timeline(
    customer_id: Union[uuid.UUID, str],
    from_period: Optional[Period] = None
) -> None:
    """
    Cascading chronological recalculation of a customer's meter readings,
    invoices (Orders), and cumulative balances starting from a specified period.

    :param customer_id: UUID or string ID of the customer.
    :param from_period: The earliest period to start recalculating from.
                        If None, recalculates the customer's entire timeline.
    """
    if isinstance(customer_id, str):
        customer_id = uuid.UUID(customer_id)

    # 1. Lock customer record
    customer = Customer.objects.select_for_update().get(pk=customer_id)
    group = customer.customers_group

    # 2. Retrieve all CustomerData in chronological order
    all_readings = list(
        CustomerData.objects.select_for_update()
        .filter(customer=customer)
        .select_related("period")
        .order_by("period__year", "period__month")
    )

    def is_period_ge_from(p: Period) -> bool:
        if from_period is None:
            return True
        if p.year > from_period.year:
            return True
        if p.year == from_period.year and p.month >= from_period.month:
            return True
        return False

    # 3. Synchronize consecutive CustomerData readings
    last_new_kwh: Optional[int] = None
    for reading in all_readings:
        if is_period_ge_from(reading.period):
            if last_new_kwh is not None:
                if reading.customer_previous_kwh_data != last_new_kwh:
                    reading.customer_previous_kwh_data = last_new_kwh
                    reading.save(update_fields=["customer_previous_kwh_data", "updated_at"])
        last_new_kwh = reading.customer_new_kwh_data

    readings_by_period = {r.period_id: r for r in all_readings}

    # 4. Retrieve all customer orders in chronological order
    all_orders = list(
        Orders.objects.select_for_update()
        .filter(customer=customer)
        .select_related("period")
        .order_by("period__year", "period__month")
    )

    # Delete orphaned orders in recalculated periods where readings no longer exist
    valid_orders = []
    for order in all_orders:
        if is_period_ge_from(order.period) and order.period_id not in readings_by_period:
            order.delete()
        else:
            valid_orders.append(order)

    # 5. Fetch all customer payments
    all_payments = list(
        Payments.objects.select_for_update()
        .filter(customer=customer)
        .order_by("created_at")
    )

    # 6. Determine customer's initial base balance before any orders/payments
    if valid_orders:
        first_order = valid_orders[0]
        payments_before_first_order = sum(
            (p.paid for p in all_payments if p.created_at < first_order.created_at),
            Decimal("0.00")
        )
        initial_balance = (
            first_order.balance if first_order.balance is not None else Decimal("0.00")
        ) + payments_before_first_order
    else:
        all_payments_sum = sum((p.paid for p in all_payments), Decimal("0.00"))
        initial_balance = (customer.customer_balance or Decimal("0.00")) + all_payments_sum

    # 7. Chronologically recalculate order totals and starting balances
    for order in valid_orders:
        order_period = order.period

        if is_period_ge_from(order_period):
            customer_data = readings_by_period.get(order.period_id)
            if customer_data:
                order.previous_kwh_data = customer_data.customer_previous_kwh_data or 0
                order.new_kwh_data = customer_data.customer_new_kwh_data or 0
                order.kwh_difference = max(order.new_kwh_data - order.previous_kwh_data, 0)

            # Check group prices for the period
            prices = Prices.objects.filter(customers_group=group, period=order_period).first()
            if prices:
                customers_count = group.customers.count() or 1
                count_dec = Decimal(str(customers_count))
                order.kwh_price = Decimal(str(prices.kwh_price))
                order.price_service = (Decimal(str(prices.price_service)) / count_dec)
                order.price_additional = (Decimal(str(prices.price_additional)) / count_dec)
                order.customers_group_size = customers_count

            kwh_diff_dec = Decimal(str(order.kwh_difference))
            kwh_price_dec = Decimal(str(order.kwh_price))
            total_kwh_price = kwh_diff_dec * kwh_price_dec
            service_fee = Decimal(str(order.price_service or "0.00"))
            additional_fee = Decimal(str(order.price_additional or "0.00"))

            exact_total = total_kwh_price + service_fee + additional_fee
            order.total_price = exact_total.quantize(Decimal("0.01"), rounding=ROUND_CEILING)
            order.total_kwh_price = total_kwh_price.quantize(Decimal("0.01"), rounding=ROUND_CEILING)

        # Calculate exact starting balance for this order from initial balance,
        # prior orders' totals, and payments made prior to this order
        prior_orders_total = sum(
            (
                o.total_price or Decimal("0.00")
                for o in valid_orders
                if (o.period.year, o.period.month) < (order_period.year, order_period.month)
            ),
            Decimal("0.00")
        )
        payments_before_order = sum(
            (p.paid for p in all_payments if p.created_at < order.created_at),
            Decimal("0.00")
        )

        order.balance = (initial_balance + prior_orders_total - payments_before_order).quantize(Decimal("0.01"))
        order.pay = (order.balance + order.total_price).quantize(Decimal("0.01"), rounding=ROUND_CEILING)
        order.save()

    # 8. Set final consistent customer balance
    total_orders_sum = sum((o.total_price or Decimal("0.00") for o in valid_orders), Decimal("0.00"))
    total_payments_sum = sum((p.paid for p in all_payments), Decimal("0.00"))
    customer.customer_balance = (initial_balance + total_orders_sum - total_payments_sum).quantize(Decimal("0.01"))
    customer.save(update_fields=["customer_balance", "updated_at"])
    customer.refresh_from_db()
