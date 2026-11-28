import calendar
import datetime

from django.core.paginator import Paginator
from django.db import transaction
from django.db.models.aggregates import Sum
from django.http import Http404
from django.shortcuts import get_object_or_404, render

from skaps.models import Orders, CustomersGroup, Period, Customer, InvoiceSequence, Prices, Payments, CustomerData, \
    CustomersGroupData
from skaps.utils.decorators import get_accessible_customer_or_404, get_owned_group_or_404, permission
from skaps.views.customer_views import get_last_12_periods_kwh_customer, get_last_12_periods_kwh_group


@permission(Orders)
def order_view(request, order_id):
    order = get_object_or_404(Orders.objects.select_related("customer", "customers_group", "period"), id=order_id)
    if not request.user.is_superuser:
        if order.customer and order.customer.user_id != request.user.id and (
            not order.customers_group or order.customers_group.created_by_id != request.user.id
        ):
            raise Http404("Sąskaita nerasta.")
        if not order.customer and (
            not order.customers_group or order.customers_group.created_by_id != request.user.id
        ):
            raise Http404("Sąskaita nerasta.")

    due_date = get_due_date(order.period)

    customer = order.customer
    group = order.customers_group

    if customer:
        latest_payment = Payments.objects.filter(
            customer=order.customer
        ).order_by('-payment_date').first()
    else:
        latest_payment = Payments.objects.filter(
            customers_group=order.customers_group,
            customer__isnull=True
        ).order_by('-payment_date').first()

    if customer:
        data = get_last_12_periods_kwh_customer(customer.id)
    else:
        data = get_last_12_periods_kwh_group(group.id)

    return render(request, 'order.html', {
        'order': order,
        'due_date': due_date,
        'customer': customer,
        'group': group,
        'data': data,
        'latest_payment': latest_payment,
    })


def create_order(group, period, prices, old_kwh, new_kwh, customer=None, custom_kwh_price=None):
    from skaps.services import process_order_creation
    return process_order_creation(group, period, prices, old_kwh, new_kwh, customer, custom_kwh_price)


@permission(Orders)
def group_orders_list_view(request, group_id, period_id=None):
    group = get_owned_group_or_404(request.user, group_id)

    periods = (
        Period.objects.filter(orders__customers_group=group)
        .distinct()
        .order_by("year", "month")
    )

    period = None
    orders = []
    customers_group_order = None
    period_prices = None
    total_price_sum = 0
    has_orders = False
    due_date = None

    if period_id:
        period = get_object_or_404(Period, id=period_id)
        period_prices = Prices.objects.filter(customers_group=group, period=period).first()
        orders = (
            Orders.objects.filter(customers_group=group, period=period, customer__isnull=False)
            .select_related("customer")
            .order_by("customer_name_snapshot")
        )
        customers_group_order = Orders.objects.filter(
            customers_group=group, period=period, customer__isnull=True
        ).first()
        total_price_sum = orders.aggregate(total=Sum("total_price"))["total"] or 0
        has_orders = orders.exists()
        due_date = get_due_date(period)

    return render(
        request,
        "sub_templates/order_all.html",
        {
            "group": group,
            "periods": periods,
            "period": period,
            "period_prices": period_prices,
            "orders": orders,
            "total_price_sum": total_price_sum,
            "customers_group_order": customers_group_order,
            "has_orders": has_orders,
            "due_date": due_date,
        },
    )


@permission(Orders)
def orders_list_c(request, customer_id):
    customer = get_accessible_customer_or_404(request.user, customer_id)
    all_orders = Orders.objects.filter(customer=customer).order_by("-period__year", "-period__month")
    page_number = request.GET.get("page_orders", 1)
    paginator = Paginator(all_orders, 12)
    customer_orders = paginator.get_page(page_number)

    return render(request, "sub_templates/orders_list_c.html", {
        "customer": customer,
        "customer_orders": customer_orders,
    })


@permission(Orders)
def orders_list_g(request, group_id):
    group = get_owned_group_or_404(request.user, group_id)
    all_orders = Orders.objects.filter(customers_group=group, customer__isnull=True).order_by("-period__year", "-period__month")
    page_number = request.GET.get("page_orders", 1)
    paginator = Paginator(all_orders, 12)
    customer_orders = paginator.get_page(page_number)

    return render(request, "sub_templates/orders_list_g.html", {
        "group": group,
        "group_orders": customer_orders,
    })


def get_due_date(period):
    year = int(period.year)
    month = int(period.month)

    if month == 12:
        year += 1
        month = 1
    else:
        month += 1

    last_day = calendar.monthrange(year, month)[1]
    return datetime.date(year, month, last_day)


def increment_prefix(prefix):
    # Pvz. 'AA' → 'AB', 'AZ' → 'BA', 'ZZ' → klaida
    first, second = prefix
    if second == 'Z':
        if first == 'Z':
            raise ValueError("Prefix limit reached: 'ZZ'")
        first = chr(ord(first) + 1)
        second = 'A'
    else:
        second = chr(ord(second) + 1)
    return first + second

