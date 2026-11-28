from collections import defaultdict
import datetime
from typing import Any

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.shortcuts import render, redirect, get_object_or_404

from skaps.forms import AddPeriodForm
from skaps.models import Period, CustomersGroup
from skaps.utils.decorators import permission


# ---------------------------------------------------------
# 1. PERIODO KŪRIMAS
# ---------------------------------------------------------
@permission(Period)
def add_period_view(request):
    # Leidimų tikrinimas
    if not request.user.has_perm('skaps.add_period'):
        messages.error(request, "Neturite leidimo pridėti periodą.")
        return redirect('period_list')

    selected_year = request.GET.get("year")

    # Bendra konteksto bazė
    context: dict[str, Any] = {
        "hide_navigation": True
    }

    # ------------------------------------------
    # POST — formos siuntimas
    # ------------------------------------------
    if request.method == "POST":
        form = AddPeriodForm(request.POST)
        if form.is_valid():
            year = form.cleaned_data["year"]
            month = form.cleaned_data["month"]

            if Period.objects.filter(year=year, month=month).exists():
                messages.error(request, f"Klaida! {year}-{month:02} jau egzistuoja.")
                return redirect("period_list")

            form.save()
            messages.success(request, f"Periodas {year}-{month:02} sukurtas.")
            return redirect("period_list")

    # ------------------------------------------
    # GET — rodom metų sąrašą
    # ------------------------------------------
    if not selected_year:
        current_year = datetime.date.today().year
        years_range = range(current_year - 1, current_year + 4)

        year_counts = Period.objects.values("year").annotate(count=Count("id"))
        counts_map = {item["year"]: item["count"] for item in year_counts}

        context["years"] = [
            {
                "year": y,
                "count": counts_map.get(y, 0),
                "is_full": counts_map.get(y, 0) >= 12,
            }
            for y in years_range
        ]

        return render(request, "sub_templates/add_period.html", context)

    # ------------------------------------------
    # GET — rodom pasirinkto metų mėnesius
    # ------------------------------------------
    selected_year = int(selected_year)
    existing_months = set(
        Period.objects.filter(year=selected_year)
        .values_list("month", flat=True)
    )

    months = [(m, m in existing_months) for m in range(1, 13)]

    context.update({
        "selected_year": selected_year,
        "months": months,
    })

    return render(request, "sub_templates/add_period.html", context)


# ---------------------------------------------------------
# 2. PERIODŲ SĄRAŠAS
# ---------------------------------------------------------
@permission(Period)
def period_list_view(request):
    if not request.user.has_perm('skaps.view_period'):
        messages.error(request, "Neturite leidimo peržiūrėti periodų sąrašo.")
        return redirect('customers_group_list')

    periods = (
        Period.objects.annotate(
            group_count=Count('prices__customers_group', distinct=True)
        )
        .order_by('-year', '-month')
    )

    return render(request, 'period_list.html', {
        'periods': periods,
        "hide_navigation": True,
    })


# ---------------------------------------------------------
# 3. PERIODŲ TRYNIMAS
# ---------------------------------------------------------
@login_required
def period_delete_view(request, pk):
    period = get_object_or_404(Period, pk=pk)

    if not request.user.has_perm('skaps.delete_period'):
        messages.error(request, "Neturite leidimo trinti periodus.")
        return redirect('period_list')

    if request.method == 'POST':
        period.delete()
        messages.success(request, f"Periodas {period.year}-{period.month:02} ištrintas.")
        return redirect('period_list')

    return render(request, 'sub_templates/period_confirm_delete.html', {
        'period': period,
        "hide_navigation": True,
    })


# ---------------------------------------------------------
# 4. VIENOS GRUPĖS PERIODAI
# ---------------------------------------------------------
@login_required
def group_periods_view(request, group_id):
    group = get_object_or_404(CustomersGroup, id=group_id)

    if not request.user.has_perm('skaps.view_period'):
        messages.error(request, "Neturite leidimo peržiūrėti šios grupės periodų.")
        return redirect('customers_group_list')

    periods = (
        Period.objects
        .filter(prices__customers_group=group)
        .distinct()
        .order_by('year', 'month')
    )

    periods_by_year = defaultdict(list)
    for p in periods:
        periods_by_year[p.year].append(p.month)

    return render(request, 'period_list.html', {
        'group': group,
        'periods_by_year': dict(periods_by_year),
        'months_range': range(1, 13),
        "hide_navigation": True,
    })
