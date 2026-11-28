from collections import OrderedDict

from django.contrib import messages
from django.contrib.auth.decorators import permission_required
from django.shortcuts import render, redirect, get_object_or_404

from skaps.forms import CustomerForm
from skaps.models import CustomersGroup, CustomersGroupData, Orders, Payments, CustomerData, Customer, Period
from skaps.utils.customer_user import create_customer_user
from skaps.utils.decorators import get_accessible_customer_or_404, get_owned_group_or_404, permission


@permission(Customer)
def customers_list(request, group_id):
    group = get_owned_group_or_404(request.user, group_id)
    group_data = CustomersGroupData.objects.filter(customers_group_id=group_id).order_by('-created_at').first()
    customers = group.customers.order_by('customer_name')  # type: ignore
    group_payments = Payments.objects.filter(customers_group=group, customer__isnull=True).order_by('-payment_date')
    group_orders = Orders.objects.filter(customers_group=group, customer__isnull=True).order_by('-created_at')
    data = get_last_12_periods_kwh_group(group_id)

    return render(request, 'customers.html', {
        'group': group,
        'customers': customers,
        'group_data': group_data,
        'group_payments': group_payments,
        'group_orders': group_orders,
        'data': data,
    })


@permission(Customer)
def create_customer(request, group_id):
    group = get_owned_group_or_404(request.user, group_id)

    if request.method == "POST":
        form = CustomerForm(request.POST, customers_group=group)
        if form.is_valid():
            customer = form.save(commit=False)
            customer.customers_group = group
            customer.save()
            create_customer_user(customer, request)
            messages.success(request, f"Klientas „{customer.customer_name}“ sėkmingai sukurtas.")
            return redirect('customers_list', group_id=group_id)
    else:
        form = CustomerForm(customers_group=group)

    return render(request, 'sub_templates/create_customer.html', {'form': form, 'group': group})


@permission(Customer)
def customer_view(request, customer_id):
    customer = get_accessible_customer_or_404(request.user, customer_id)
    group = customer.customers_group
    customer_data = CustomerData.objects.filter(customer=customer).order_by('-created_at').first()
    customer_payments = Payments.objects.filter(customer=customer).order_by('-payment_date')
    customer_orders = Orders.objects.filter(customer_id=customer.id).order_by('-created_at')
    last_order = customer_orders.first()
    last_balance = -last_order.pay if (last_order and last_order.pay is not None) else None
    data = get_last_12_periods_kwh_customer(customer.id)

    context = {
        'customer': customer,
        'group': group,
        'customer_data': customer_data,
        'customer_payments': customer_payments,
        'customer_orders': customer_orders,
        'last_balance': last_balance,
        'data': data,
    }
    return render(request, 'customer_view.html', context)


@permission(Customer)
def customer_edit(request, customer_id):
    customer = get_accessible_customer_or_404(request.user, customer_id)
    get_owned_group_or_404(request.user, customer.customers_group_id)

    if request.method == "POST":
        form = CustomerForm(request.POST, instance=customer, customers_group=customer.customers_group)
        if form.is_valid():
            form.save()
            messages.success(request, f"Klientas „{customer.customer_name}“ sėkmingai atnaujintas.")
            return redirect('customer_view', customer_id=customer.id)
    else:
        form = CustomerForm(instance=customer, customers_group=customer.customers_group)

    return render(request, 'sub_templates/customer_edit.html', {
        'form': form,
        'customer': customer,
    })


@permission(Customer)
def customer_delete(request, customer_id):
    customer = get_accessible_customer_or_404(request.user, customer_id)
    get_owned_group_or_404(request.user, customer.customers_group_id)
    group_id = customer.customers_group.id

    if request.method == "POST":
        stage = int(request.POST.get("confirm_stage", "1"))

        if stage == 2:
            related = {
                "customer_data": CustomerData.objects.filter(customer=customer).count(),
                "payments": Payments.objects.filter(customer=customer).count(),
                "orders": Orders.objects.filter(customer=customer).count(),
            }
            return render(request, "sub_templates/delete.html", {
                "customer": customer,
                "confirm_stage": 2,
                "related": related,
            })

        elif stage == 3:
            CustomerData.objects.filter(customer=customer).delete()
            Payments.objects.filter(customer=customer).delete()
            for order in Orders.objects.filter(customer=customer):
                order.delete()
            customer.delete()
            messages.success(request, f"Klientas „{customer.customer_name}“ sėkmingai ištrintas.")
            return redirect("customers_list", group_id=group_id)

    return render(request, "sub_templates/delete.html", {
        "customer": customer,
        "confirm_stage": 1,
    })


@permission_required('auth.add_user', raise_exception=True)
def create_customer_account(request, group_id, customer_id):
    group = get_owned_group_or_404(request.user, group_id)
    customer = get_object_or_404(Customer, id=customer_id, customers_group=group)

    # 1. Patikrinam, ar jau turi user
    if customer.user:
        messages.warning(request, f"Klientui {customer.customer_name} jau yra priskirtas vartotojas.")
        return redirect("customers_list", group_id=group_id)

    # 2. Patikrinam, ar turi el. paštą
    if not customer.customer_email:
        messages.error(request, f"Neįmanoma sukurti vartotojo – klientas neturi el. pašto adreso.")
        return redirect("customers_list", group_id=group_id)

    # 3. Bandom kurti user
    try:
        user = create_customer_user(customer, request)

        if user is None:
            messages.error(request, "Nepavyko sukurti vartotojo: klientas neturi el. pašto adreso.")
        else:
            messages.success(
                request,
                f"Klientui {customer.customer_name} sukurtas vartotojas ({user.username}) ir išsiųstas el. laiškas."
            )

    except Exception as e:
        messages.error(request, f"Klaida kuriant vartotoją: {str(e)}")

    return redirect("customers_list", group_id=group_id)


def get_last_12_periods_kwh_group(group_id):
    periods = (
        Period.objects
        .filter(orders__customers_group_id=group_id, orders__customer=None)
        .distinct()
        .order_by('-year', '-month')[:12]
    )

    raw_data = OrderedDict()

    for period in reversed(periods):  # nuo seniausio iki naujausio
        label_year = f"{period.year}"
        label_month = f"{period.month:02d}"
        order = Orders.objects.filter(
            customers_group_id=group_id,
            period=period,
            customer=None
        ).first()
        raw_data[(label_year, label_month)] = order.kwh_difference if order else 0

    max_value = max(raw_data.values()) if raw_data else 1
    max_height = 130

    normalized_group_data = OrderedDict()
    for (year, month), value in raw_data.items():
        height = int((value / max_value) * max_height) if max_value else 5
        normalized_group_data[f"{year}-{month}"] = {
            'value': value,
            'height': height,
            'year': year,
            'month': month
        }

    return normalized_group_data


def get_last_12_periods_kwh_customer(customer_id):
    orders = (
        Orders.objects
        .filter(customer_id=customer_id)
        .order_by('-period__year', '-period__month')[:12]
    )

    raw_data = OrderedDict()
    for order in reversed(list(orders)):
        label_year = f"{order.period.year}"
        label_month = f"{order.period.month:02d}"
        raw_data[(label_year, label_month)] = order.kwh_difference

    max_value = max(raw_data.values()) if raw_data else 1
    max_height = 130

    normalized_customer_data = OrderedDict()
    for (year, month), value in raw_data.items():
        height = int((value / max_value) * max_height) if max_value else 5
        normalized_customer_data[f"{year}-{month}"] = {
            'value': value,
            'height': height,
            'year': year,
            'month': month
        }

    return normalized_customer_data
