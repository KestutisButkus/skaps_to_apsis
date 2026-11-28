from decimal import Decimal, ROUND_CEILING
from django.shortcuts import render, redirect, get_object_or_404
from skaps.models import Customer, CustomerData, Prices, Period, CustomersGroupData
from skaps.utils.decorators import get_owned_group_or_404, permission
from skaps.views.order_views import create_order


def _process_customer_data(request, group, customer, period, prices, old_kwh, new_kwh, redirect_to_list=False):
    create_order(group, period, prices, old_kwh, new_kwh, customer)
    if redirect_to_list:
        return None
    return redirect("customer_view", customer.id)


def _process_group_data(request, group, period, prices, old_kwh, new_kwh):
    create_order(group, period, prices, old_kwh, new_kwh)
    return redirect("customers_list", group.id)


def _handle_single_customer_or_group_post(request, group, period, prices, old_kwh, customer=None):
    action = request.POST.get("action")
    old_kwh_input = (request.POST.get("old_kwh") or "").strip()
    new_kwh_input = (request.POST.get("new_kwh") or "").strip()

    if not new_kwh_input:
        raise ValueError("Nauji rodmenys turi būti įvesti.")
    new_kwh = int(new_kwh_input)

    if old_kwh_input:
        old_kwh = int(old_kwh_input)
    elif old_kwh is None:
        raise ValueError("Pradiniai rodmenys turi būti įvesti.")

    if new_kwh < old_kwh:
        raise ValueError(f"Nauji rodmenys ({new_kwh}) negali būti mažesni už pradinius ({old_kwh}).")

    diff = new_kwh - old_kwh
    service_price = prices.price_service
    additional = prices.price_additional

    if customer:
        count = Decimal(str(group.customers.count() or 1))
        service_price = Decimal(str(service_price)) / count
        additional = Decimal(str(additional)) / count

    total_kwh_price = Decimal(diff) * prices.kwh_price
    total_price = total_kwh_price + service_price + additional

    preview_data = {
        "old_kwh": old_kwh,
        "new_kwh": new_kwh,
        "diff": diff,
        "service_price": Decimal(str(service_price)).quantize(Decimal("0.01"), rounding=ROUND_CEILING),
        "additional": Decimal(str(additional)).quantize(Decimal("0.01"), rounding=ROUND_CEILING),
        "total_kwh_price": total_kwh_price.quantize(Decimal("0.01"), rounding=ROUND_CEILING),
        "total_price": total_price.quantize(Decimal("0.01"), rounding=ROUND_CEILING),
    }

    if action == "save":
        if customer:
            return _process_customer_data(request, group, customer, period, prices, old_kwh, new_kwh), None, None
        else:
            return _process_group_data(request, group, period, prices, old_kwh, new_kwh), None, None

    return None, preview_data, None


def _handle_post_request(request, group, period, prices, old_kwh, customer=None):
    try:
        return _handle_single_customer_or_group_post(request, group, period, prices, old_kwh, customer)
    except (ValueError, TypeError) as e:
        return None, None, f"Klaida: {e}"


def _get_context_data(request, group, customer=None):
    year = request.GET.get('year')
    month = request.GET.get('month')

    context = {
        "group": group,
        "customer": customer,
        "period": None,
        "prices": None,
        "years": None,
        "months": None,
        "selected_year": year,
    }

    if not year:
        context['years'] = Period.objects.values_list('year', flat=True).distinct().order_by('-year')
    elif not month:
        context['months'] = Period.objects.filter(year=year).values_list('month', flat=True).distinct().order_by('month')
    else:
        period = Period.objects.filter(year=year, month=month).first()
        if period:
            prices = Prices.objects.filter(customers_group=group, period=period).first()
            context.update({"period": period, "prices": prices})
            if prices:
                if customer:
                    model = CustomerData
                    filter_kwargs = {'customer': customer}
                    kwh_field = 'customer_new_kwh_data'
                else:
                    model = CustomersGroupData
                    filter_kwargs = {'customers_group': group}
                    kwh_field = 'customers_group_new_kwh_data'

                previous_entry = (
                    model.objects.filter(**filter_kwargs)
                    .exclude(period__year__gt=period.year)
                    .exclude(period__year=period.year, period__month__gte=period.month)
                    .order_by("-period__year", "-period__month")
                    .first()
                )
                context["previous_entry"] = previous_entry
                context["old_kwh"] = getattr(previous_entry, kwh_field) if previous_entry else None

    return context


@permission(CustomerData)
def customer_or_group_data_view(request, group_id, customer_id=None):
    group = get_owned_group_or_404(request.user, group_id)
    customer = get_object_or_404(Customer, id=customer_id, customers_group=group) if customer_id else None
    context = _get_context_data(request, group, customer)
    if context.get("prices") and request.method == "POST":
        response, preview_data, error = _handle_post_request(
            request, group, context["period"], context["prices"],
            context.get("old_kwh"), customer
        )
        if response:
            return response
        context["preview_data"] = preview_data
        context["error"] = error

    return render(request, "sub_templates/customer_or_group_add_data.html", context)