import uuid
from typing import Union, Optional
from decimal import Decimal, ROUND_CEILING

from django.db import transaction
from django.db.models import Sum

from skaps.models import CustomersGroup, CustomersGroupData, Orders, Payments, Period, Prices


@transaction.atomic
def recalculate_group_timeline(
    group_id: Union[uuid.UUID, str],
    from_period: Optional[Period] = None,
) -> None:
    """Cascading chronological recalculation for a group's aggregated meter
    readings, orders and cumulative balance.

    Args:
        group_id: UUID or string representation of the ``CustomersGroup``.
        from_period: ``Period`` instance from which recalculation should start.
                      If ``None`` the whole timeline is recomputed.
    """
    if isinstance(group_id, str):
        group_id = uuid.UUID(group_id)

    # 1. Lock group record
    group = CustomersGroup.objects.select_for_update().get(pk=group_id)

    # 2. Retrieve all group data (CustomersGroupData) in chronological order
    all_readings = list(
        CustomersGroupData.objects.select_for_update()
        .filter(customers_group=group)
        .select_related("period")
        .order_by("period__year", "period__month")
    )

    def period_is_ge(p: Period) -> bool:
        if from_period is None:
            return True
        if p.year > from_period.year:
            return True
        if p.year == from_period.year and p.month >= from_period.month:
            return True
        return False

    # 3. Synchronise previous_kwh for consecutive periods
    last_new_kwh: Optional[int] = None
    for reading in all_readings:
        if period_is_ge(reading.period):
            if last_new_kwh is not None and reading.customers_group_previous_kwh_data != last_new_kwh:
                reading.customers_group_previous_kwh_data = last_new_kwh
                reading.save(update_fields=["customers_group_previous_kwh_data", "updated_at"])
        last_new_kwh = reading.customers_group_new_kwh_data

    readings_by_period = {r.period_id: r for r in all_readings}

    # 4. Retrieve all group orders (Orders without a customer) in chrono order
    all_orders = list(
        Orders.objects.select_for_update()
        .filter(customers_group=group, customer__isnull=True)
        .select_related("period")
        .order_by("period__year", "period__month")
    )

    # Remove orphaned orders where no group data exists for the period
    valid_orders = []
    for order in all_orders:
        if period_is_ge(order.period) and order.period_id not in readings_by_period:
            order.delete()
        else:
            valid_orders.append(order)

    # 5. Fetch all payments linked to the group (Payments without a customer)
    all_payments = list(
        Payments.objects.select_for_update()
        .filter(customers_group=group, customer__isnull=True)
        .order_by("created_at")
    )

    # Ensure an Order exists for every period that has group data
    existing_order_period_ids = {order.period_id for order in valid_orders}
    for period_id, grp_data in readings_by_period.items():
        if period_id not in existing_order_period_ids:
            # Create a new Order for this period (group order, no customer)
            new_order = Orders.objects.create(
                customers_group=group,
                customer=None,
                period=grp_data.period,
                previous_kwh_data=grp_data.customers_group_previous_kwh_data or 0,
                new_kwh_data=grp_data.customers_group_new_kwh_data or 0,
                kwh_difference=max(
                    (grp_data.customers_group_new_kwh_data or 0) - (grp_data.customers_group_previous_kwh_data or 0),
                    0,
                ),
                kwh_price=Decimal("0.00"),
                price_service=Decimal("0.00"),
                price_additional=Decimal("0.00"),
                customers_group_size=group.customers.count() or 1,
            )
            valid_orders.append(new_order)

    # 6. Determine initial base balance before any orders/payments
    if valid_orders:
        first_order = valid_orders[0]
        payments_before = sum(
            (p.paid for p in all_payments if p.created_at < first_order.created_at),
            Decimal("0.00"),
        )
        initial_balance = (first_order.balance if first_order.balance is not None else Decimal("0.00")) + payments_before
    else:
        payments_sum = sum((p.paid for p in all_payments), Decimal("0.00"))
        initial_balance = (group.customers_group_balance or Decimal("0.00")) + payments_sum

    # 7. Re‑calculate each order
    for order in valid_orders:
        if period_is_ge(order.period):
            grp_data = readings_by_period.get(order.period_id)
            if grp_data:
                order.previous_kwh_data = grp_data.customers_group_previous_kwh_data or 0
                order.new_kwh_data = grp_data.customers_group_new_kwh_data or 0
                order.kwh_difference = max(order.new_kwh_data - order.previous_kwh_data, 0)

            # fetch prices for this period
            prices = Prices.objects.filter(customers_group=group, period=order.period).first()
            if prices:
                order.kwh_price = Decimal(str(prices.kwh_price))
                # service / additional fees are not divided by a customer count for groups
                order.price_service = Decimal(str(prices.price_service))
                order.price_additional = Decimal(str(prices.price_additional))
                order.customers_group_size = group.customers.count() or 1

            # calculate total price using ROUND_CEILING
            kwh_diff_dec = Decimal(str(order.kwh_difference))
            total_kwh_price = kwh_diff_dec * order.kwh_price
            exact_total = total_kwh_price + order.price_service + order.price_additional
            order.total_price = exact_total.quantize(Decimal("0.01"), rounding=ROUND_CEILING)
            order.total_kwh_price = total_kwh_price.quantize(Decimal("0.01"), rounding=ROUND_CEILING)

        # compute starting balance for this order
        prior_orders_total = sum(
            (o.total_price or Decimal("0.00") for o in valid_orders if (o.period.year, o.period.month) < (order.period.year, order.period.month)),
            Decimal("0.00"),
        )
        payments_before = sum(
            (p.paid for p in all_payments if p.created_at < order.created_at),
            Decimal("0.00"),
        )
        order.balance = (initial_balance + prior_orders_total - payments_before).quantize(Decimal("0.01"))
        order.pay = (order.balance + order.total_price).quantize(Decimal("0.01"), rounding=ROUND_CEILING)
        order.save()

    # 8. Update final group balance
    total_orders = sum((o.total_price or Decimal("0.00") for o in valid_orders), Decimal("0.00"))
    total_payments = sum((p.paid for p in all_payments), Decimal("0.00"))
    group.customers_group_balance = (initial_balance + total_orders - total_payments).quantize(Decimal("0.01"))
    group.save(update_fields=["customers_group_balance", "updated_at"])
    group.refresh_from_db()

    return None
