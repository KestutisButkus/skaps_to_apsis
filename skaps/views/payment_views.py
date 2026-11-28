from django.core.paginator import Paginator
from django.db import transaction
from django.shortcuts import redirect, render

from skaps.forms import PaymentForm
from skaps.models import Customer, CustomersGroup, Payments
from skaps.utils.decorators import get_accessible_customer_or_404, get_owned_group_or_404, permission


@permission(Payments)
def add_payment(request, customer_id=None, group_id=None):
    customer = None
    group = None
    if customer_id:
        customer = get_accessible_customer_or_404(request.user, customer_id)
        get_owned_group_or_404(request.user, customer.customers_group_id)
        group = customer.customers_group
    elif group_id:
        group = get_owned_group_or_404(request.user, group_id)

    if request.method == 'POST':
        form = PaymentForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                payment = form.save(commit=False)
                if customer:
                    locked_customer = Customer.objects.select_for_update().get(pk=customer.pk)
                    payment.customer = locked_customer
                    payment.customer_name_snapshot = locked_customer.customer_name
                    if locked_customer.customers_group:
                        payment.customers_group = locked_customer.customers_group
                        payment.group_name_snapshot = locked_customer.customers_group.customers_group_name
                    payment.save()
                    locked_customer.customer_balance -= payment.paid
                    locked_customer.save(update_fields=['customer_balance'])
                elif group:
                    locked_group = CustomersGroup.objects.select_for_update().get(pk=group.pk)
                    payment.customers_group = locked_group
                    payment.group_name_snapshot = locked_group.customers_group_name
                    payment.save()
                    locked_group.customers_group_balance -= payment.paid
                    locked_group.save(update_fields=['customers_group_balance'])

            if customer:
                return redirect('customer_view', customer_id=customer.id)
            elif group:
                return redirect('customers_list', group_id=group.id)
    else:
        form = PaymentForm()

    context = {
        'form': form,
        'customer': customer,
        'group': group,
    }
    return render(request, 'sub_templates/add_payment.html', context)


@permission(Payments)
def payments_list_c(request, customer_id):
    customer = get_accessible_customer_or_404(request.user, customer_id)
    all_payments = Payments.objects.filter(customer=customer).order_by('-payment_date')
    page_number = request.GET.get("page_payments", 1)
    paginator = Paginator(all_payments, 12)
    customer_payments = paginator.get_page(page_number)

    return render(request, "sub_templates/payments_list_c.html", {
        "customer": customer,
        "customer_payments": customer_payments,
    })


@permission(Payments)
def payments_list_g(request, group_id):
    group = get_owned_group_or_404(request.user, group_id)
    all_payments = Payments.objects.filter(customers_group=group, customer__isnull=True).order_by('-payment_date')
    page_number = request.GET.get("page_payments", 1)
    paginator = Paginator(all_payments, 12)
    customer_payments = paginator.get_page(page_number)

    return render(request, "sub_templates/payments_list_g.html", {
        "group": group,
        "group_payments": customer_payments,
    })
