from decimal import Decimal, ROUND_CEILING
from django.db import transaction
from django.db.models import Sum
from django.shortcuts import redirect, get_object_or_404, render
from skaps.models import Customer, CustomerData, CustomersGroup, Orders, Period, Prices
from skaps.utils.decorators import get_owned_group_or_404, permission
from skaps.views.order_views import create_order


def _handle_all_customers_post(request, group, period, prices, old_kwh):
    action = request.POST.get("action")

    if action != "preview":
        return None, None, "Netinkamas veiksmas."

    customer_entries = []
    total_group_diff = Decimal("0")

    for cust in group.customers.all():
        new_kwh_input = (request.POST.get(f"new_kwh_{cust.id}") or "").strip()
        old_kwh_input = (request.POST.get(f"old_kwh_{cust.id}") or "").strip()

        if not new_kwh_input:
            continue

        new_kwh = int(new_kwh_input)
        if old_kwh_input:
            old_kwh_val = int(old_kwh_input)
        else:
            prev_entry = (
                CustomerData.objects.filter(customer=cust)
                .exclude(period__year__gt=period.year)
                .exclude(period__year=period.year, period__month__gte=period.month)
                .order_by("-period__year", "-period__month")
                .first()
            )
            old_kwh_val = prev_entry.customer_new_kwh_data if prev_entry else 0

        if new_kwh < old_kwh_val:
            raise ValueError(
                f"Kliento „{cust.customer_name}“ nauji rodmenys ({new_kwh}) negali būti mažesni už ankstesnius ({old_kwh_val})."
            )

        diff = new_kwh - old_kwh_val
        total_group_diff += Decimal(str(diff))

        customer_entries.append({
            "cust": cust,
            "old_kwh_val": old_kwh_val,
            "new_kwh": new_kwh,
            "diff": diff
        })

    if not customer_entries:
        raise ValueError("Įveskite bent vieno kliento naujus rodmenis.")

    preview_data = []
    customers_count = group.customers.count() or 1
    count_decimal = Decimal(str(customers_count))

    price_service_per_cust = Decimal(str(prices.price_service)) / count_decimal
    price_additional = Decimal(str(prices.price_additional))

    group_total_kwh_price = Orders.objects.filter(
        customers_group=group,
        period=period,
        customer__isnull=True,
    ).aggregate(total=Sum('total_kwh_price'))['total'] or Decimal('0.0')

    group_price = group_total_kwh_price + price_additional

    if total_group_diff > 0:
        customer_kwh_price = (group_price / total_group_diff).quantize(Decimal("0.000001"), rounding=ROUND_CEILING)
    else:
        customer_kwh_price = Decimal("0.000000")

    for entry in customer_entries:
        cust = entry["cust"]
        diff_val = entry["diff"]
        diff_decimal = Decimal(str(diff_val))

        total_kwh_price = diff_decimal * customer_kwh_price
        total_price_unrounded = total_kwh_price + price_service_per_cust

        total_price_rounded = total_price_unrounded.quantize(Decimal("0.01"), rounding=ROUND_CEILING)
        total_kwh_price_adjusted = (total_price_rounded - price_service_per_cust).quantize(Decimal("0.01"))

        preview_data.append({
            "customer_id": str(cust.id),
            "customer_name": cust.customer_name,
            "old_kwh": entry["old_kwh_val"],
            "new_kwh": entry["new_kwh"],
            "diff": diff_val,
            "customer_kwh_price": str(customer_kwh_price),
            "total_kwh_price": str(total_kwh_price_adjusted),
            "total_price": str(total_price_rounded),
            "kwh_meter": cust.customer_kwh_meter_id
        })

    existing_data = CustomerData.objects.filter(period=period, customer__in=group.customers.all()).exists()

    request.session['preview_data'] = preview_data
    request.session['period_id'] = str(period.id)
    request.session['prices_id'] = str(prices.id)
    request.session['existing_data'] = existing_data

    return redirect("all_customers_data_preview", group_id=group.id), None, None


def _handle_post_request(request, group, period, prices, old_kwh=None, customer=None, all_customers=False):
    try:
        return _handle_all_customers_post(request, group, period, prices, old_kwh)
    except (ValueError, TypeError) as e:
        return None, None, f"Klaida: {e}"


def _get_context_data(request, group, customer=None, all_customers=False):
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
        "all_customers": all_customers,
    }

    if not year:
        years = Period.objects.values_list('year', flat=True).distinct().order_by('-year')
        context['years'] = years
    elif not month:
        months = Period.objects.filter(year=year).values_list('month', flat=True).distinct().order_by('month')
        context['months'] = months
    else:
        period = Period.objects.filter(year=year, month=month).first()
        if period:
            prices = Prices.objects.filter(customers_group=group, period=period).first()
            context.update({
                "period": period,
                "prices": prices,
            })
            if prices:
                customers_with_data = []
                for cust in group.customers.order_by('customer_name'):
                    previous_entry = (
                        CustomerData.objects.filter(customer=cust)
                        .exclude(period__year__gt=period.year)
                        .exclude(period__year=period.year, period__month__gte=period.month)
                        .order_by("-period__year", "-period__month")
                        .first()
                    )
                    old_kwh = previous_entry.customer_new_kwh_data if previous_entry else 0
                    customers_with_data.append({"customer": cust, "old_kwh": old_kwh})
                context["customers_with_data"] = customers_with_data

    return context


def _process_customer_data(request, group, customer, period, prices, old_kwh, new_kwh, calculated_kwh_price):
    custom_prices = Prices(
        kwh_price=Decimal(str(calculated_kwh_price)),
        price_service=prices.price_service,
        price_additional=Decimal("0.00"),
        customers_group=group,
        period=period
    )
    create_order(group, period, custom_prices, old_kwh, new_kwh, customer)


@permission(CustomerData)
def all_customers_data_view(request, group_id):
    group = get_owned_group_or_404(request.user, group_id)
    context = _get_context_data(request, group, all_customers=True)

    if context.get("prices") and request.method == "POST":
        response, _, error = _handle_post_request(
            request, group, context["period"], context["prices"],
            None, all_customers=True
        )
        if response:
            return response
        context["error"] = error

    return render(request, "sub_templates/all_customers_add_data.html", context)


@permission(CustomerData)
def all_customers_data_preview_view(request, group_id):
    group = get_owned_group_or_404(request.user, group_id)
    preview_data = request.session.get('preview_data', [])
    period_id = request.session.get('period_id')
    prices_id = request.session.get('prices_id')
    existing_data = request.session.get('existing_data', False)

    if not preview_data or not period_id or not prices_id:
        return redirect("add_all_customers_data", group_id=group.id)

    period = get_object_or_404(Period, id=period_id)
    prices = get_object_or_404(Prices, id=prices_id)

    if request.method == "POST":
        action = request.POST.get("action")

        if action in ["save", "overwrite"]:
            with transaction.atomic():
                if action == "overwrite":
                    CustomerData.objects.filter(period=period, customer__in=group.customers.all()).delete()
                    for existing_order in Orders.objects.filter(period=period, customer__in=group.customers.all()):
                        existing_order.delete()

                for data in preview_data:
                    customer = get_object_or_404(Customer, id=data['customer_id'], customers_group=group)
                    _process_customer_data(
                        request, group, customer, period, prices,
                        data['old_kwh'], data['new_kwh'], data['customer_kwh_price']
                    )

            for key in ['preview_data', 'period_id', 'prices_id', 'existing_data']:
                request.session.pop(key, None)

            return redirect("customers_list", group_id=group.id)

        elif action == "skip":
            for key in ['preview_data', 'period_id', 'prices_id', 'existing_data']:
                request.session.pop(key, None)
            return redirect("customers_list", group_id=group.id)

    context = {
        "group": group,
        "preview_data": preview_data,
        "period": period,
        "prices": prices,
        "existing_data": existing_data,
    }
    return render(request, "sub_templates/all_customers_data_preview.html", context)
