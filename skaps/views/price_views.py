# Prices Views
from django.contrib import messages
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render

from skaps.forms import PricesForm
from skaps.models import Prices, Period, CustomersGroupData
from skaps.utils.decorators import get_owned_group_or_404, permission


@permission(Prices)
def prices_create_view(request, group_id):
    group = get_owned_group_or_404(request.user, group_id)
    year = request.GET.get('year')
    month = request.GET.get('month')
    context = {'group': group}

    if not year:
        years_range = Period.objects.values_list("year", flat=True).distinct().order_by("-year")

        years_info = []
        for y in years_range:
            periods = Period.objects.filter(year=y)
            total_periods = periods.count()
            priced_count = Prices.objects.filter(customers_group=group, period__in=periods).count()
            all_priced = (total_periods > 0 and priced_count == total_periods)
            years_info.append((y, all_priced))

        context['years'] = years_info
        return render(request, 'sub_templates/prices_form.html', context)

    context['selected_year'] = year
    if not month:
        existing_periods = Period.objects.filter(year=year)
        months = []
        for p in existing_periods:
            has_prices = Prices.objects.filter(customers_group=group, period=p).exists()
            months.append((p.month, has_prices))
        context['months'] = months
        return render(request, 'sub_templates/prices_form.html', context)

    period = Period.objects.filter(year=year, month=month).first()
    if not period:
        messages.error(request, f"Periodas {year}-{month} nerastas.")
        return redirect('prices_list', group_id=group.id)
    context['period'] = period

    existing_prices = Prices.objects.filter(customers_group=group, period=period).first()
    if existing_prices:
        context['existing_prices'] = existing_prices
        return render(request, 'sub_templates/prices_form.html', context)

    if request.method == 'POST':
        form = PricesForm(request.POST, group=group)
        if form.is_valid():
            price = form.save(commit=False)
            price.customers_group = group
            price.period = period
            price.save()
            return redirect('prices_list', group_id=group.id)
    else:
        form = PricesForm(group=group)

    context['form'] = form
    return render(request, 'sub_templates/prices_form.html', context)


@permission(Prices)
def prices_edit_view(request, pk):
    price = get_object_or_404(Prices, pk=pk)
    group = get_owned_group_or_404(request.user, price.customers_group_id)
    if request.method == 'POST':
        form = PricesForm(request.POST, instance=price)
        if form.is_valid():
            form.save()
            return redirect('prices_list', group_id=group.id)
    else:
        form = PricesForm(instance=price)
    return render(request, 'sub_templates/prices_form_edit.html', {'form': form, 'group': group, 'price': price})


@permission(Prices)
def prices_delete_view(request, pk):
    price = get_object_or_404(Prices, pk=pk)
    group = get_owned_group_or_404(request.user, price.customers_group_id)
    if request.method == 'POST':
        price.delete()
        return redirect('prices_list', group_id=group.id)
    return render(request, 'sub_templates/prices_confirm_delete.html', {'price': price, 'group': group})


@permission(Prices)
def prices_list_view(request, group_id):
    group = get_owned_group_or_404(request.user, group_id)
    prices = Prices.objects.filter(customers_group=group).order_by('period__year', 'period__month')
    return render(request, 'prices_list.html', {'prices': prices, 'group': group})


@permission(Prices)
def fragment_price_info(request):
    period_id = request.GET.get("period")
    group_id = request.GET.get("group_id")

    if not period_id or not group_id:
        return HttpResponseBadRequest("Trūksta period_id arba group_id")

    group = get_owned_group_or_404(request.user, group_id)
    prices = Prices.objects.filter(period_id=period_id, customers_group=group).first()

    return render(request, "sub_templates/price_info.html", {"prices": prices})


@permission(Prices)
def fragment_price_preview(request):
    context = {}
    if request.method == "POST":
        try:
            period_id = request.POST.get("period")
            group_id = request.POST.get("group_id")
            new_kwh = request.POST.get("customers_group_new_kwh_data")

            if not period_id or not group_id or not new_kwh:
                context["error"] = "Trūksta duomenų"
            else:
                new_kwh = int(new_kwh)
                period = get_object_or_404(Period, id=period_id)
                group = get_owned_group_or_404(request.user, group_id)
                prices = Prices.objects.filter(period=period, customers_group=group).first()

                if not prices:
                    context["error"] = "Kainos nerastos"
                else:
                    previous_entry = (
                        CustomersGroupData.objects.filter(customers_group=group)
                        .exclude(period__year__gt=period.year)
                        .exclude(period__year=period.year, period__month__gte=period.month)
                        .order_by('-period__year', '-period__month')
                        .first()
                    )

                    prev_kwh = previous_entry.customers_group_new_kwh_data if previous_entry else 0
                    prev_kwh_date = previous_entry.created_at if previous_entry else None
                    if new_kwh < prev_kwh:
                        context["error"] = f"Nauji rodmenys ({new_kwh}) negali būti mažesni už pradinius ({prev_kwh})."
                    else:
                        kwh_diff = new_kwh - prev_kwh
                        total_kwh_price = kwh_diff * prices.kwh_price
                        price_service = prices.price_service
                        price_additional = prices.price_additional
                        total_price = total_kwh_price + price_service + price_additional

                        context.update({
                            "prev_kwh": prev_kwh,
                            "prev_kwh_date": prev_kwh_date,
                            "new_kwh": new_kwh,
                            "kwh_diff": kwh_diff,
                            "price": prices,
                            "price_service": round(price_service, 2),
                            "price_additional": round(price_additional, 2),
                            "total_kwh_price": round(total_kwh_price, 2),
                            "total_price": round(total_price, 2),
                        })

                context["group"] = group
                context["period"] = period

        except Exception as e:
            context["error"] = str(e)

    else:
        context["error"] = "Naudokite POST metodą"

    return render(request, "sub_templates/customer_or_group_add_data.html", context)
