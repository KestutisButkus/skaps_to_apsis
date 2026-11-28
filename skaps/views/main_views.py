from decimal import Decimal
from django.shortcuts import get_object_or_404, render

from skaps.models import Customer, CustomerData, Prices, CustomersGroup, Payments, Orders


def calculate_order(customer, data, price, group):
    kwh_used = data.customer_new_kwh_data - data.customer_previous_kwh_data
    total_kwh_price = Decimal(kwh_used) * price.kwh_price
    customers_count = group.customers.count() or 1
    customer_service_price = price.price_service/customers_count
    customer_additional_price= price.price_additional/customers_count
    total_price = total_kwh_price + customer_service_price + customer_additional_price

    return {
        'period': data.period,
        'kwh_used': kwh_used,
        'kwh_price': price.kwh_price,
        'price_service': customer_service_price,
        'price_additional': customer_additional_price,
        'total_price': total_price,
        'previous': data.customer_previous_kwh_data,
        'new': data.customer_new_kwh_data,
    }


def main_view(request, group_uuid=None, customer_uuid=None, period_uuid=None):
    if customer_uuid:
        customer = get_object_or_404(Customer, id=customer_uuid)
        raw_data = CustomerData.objects.filter(customer=customer).select_related('period')
        group = customer.customers_group

        # Gauti visas kainas pagal grupę ir laikotarpius
        period_ids = [d.period.id for d in raw_data]
        prices_qs = Prices.objects.filter(
            customers_group=group,
            period__id__in=period_ids
        ).select_related('period')
        prices_map = {p.period.id: p for p in prices_qs}

        from django.db.models import Sum

        payments_sum = Payments.objects.filter(customer=customer).aggregate(
            total=Sum('paid'))['total'] or Decimal('0.00')

        # Sukurti užsakymų sąrašą su skaičiavimais
        orders = []
        for d in raw_data:
            price = prices_map.get(d.period.id)
            if price:
                orders.append(calculate_order(customer, d, price, group))
        first_order = Orders.objects.filter(customer=customer).order_by('created_at').first()
        first_customer_balance = first_order.balance if first_order else Decimal('0.00')
        all_total_price = sum(order['total_price'] for order in orders)
        finish_sum =all_total_price + first_customer_balance - payments_sum

        context = {
            'customer': customer,
            'orders': orders,
            'payments_sum': payments_sum,
            'all_total_price': all_total_price,
            'finish_sum': finish_sum,
            'first_customer_balance': first_customer_balance,
            'view_type': 'customer_detail'
        }

    elif group_uuid:
        group = get_object_or_404(CustomersGroup, id=group_uuid)
        customers = group.customers.all()
        context = {
            'group': group,
            'customers': customers,
            'view_type': 'customers'
        }

    else:
        groups = CustomersGroup.objects.all()
        context = {
            'groups': groups,
            'view_type': 'groups'
        }

    return render(request, 'main_template.html', context)