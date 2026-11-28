from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages

from skaps.forms import CustomersGroupForm
from skaps.models import CustomersGroup, CustomerData, CustomersGroupData, Prices
from skaps.utils.decorators import get_owned_group_or_404, permission


@permission(CustomersGroup)
def group_customers_list(request):
    user = request.user
    if user.is_superuser:
        groups = CustomersGroup.objects.order_by('created_at')
    else:
        groups = CustomersGroup.objects.filter(created_by=user).order_by('created_at')
    return render(request, 'customers_group_list.html', {'groups': groups})


@permission(CustomersGroup)
def group_create(request):
    if not request.user.is_superuser and not request.user.groups.filter(name__iexact='Group_owner').exists():
        messages.error(request, "Neturite teisės atlikti šio veiksmo.")
        return redirect('customers_group_list')
    if request.method == "POST":
        form = CustomersGroupForm(request.POST)
        if form.is_valid():
            group = form.save(commit=False)
            group.created_by = request.user
            group.save()
            return redirect('customers_group_list')
    else:
        form = CustomersGroupForm()
    return render(request, 'sub_templates/customers_group_create.html', {'form': form})


@permission(CustomersGroup)
def group_edit(request, group_id):
    group = get_owned_group_or_404(request.user, group_id)

    if request.method == "POST":
        form = CustomersGroupForm(request.POST, instance=group)
        if form.is_valid():
            form.save()
            messages.success(request, "Grupė sėkmingai atnaujinta.")
            return redirect('customers_list', group_id=group_id)
    else:
        form = CustomersGroupForm(instance=group)

    return render(request, 'sub_templates/customers_group_edit.html', {
        'form': form,
        'group': group
    })


@permission(CustomersGroup)
def group_delete(request, group_id):
    group = get_owned_group_or_404(request.user, group_id)

    if request.method == "POST":
        stage = int(request.POST.get("confirm_stage", "1"))
        customers = group.customers.all()

        if stage == 2:
            related = {
                "customers": customers.count(),
                "customer_data": CustomerData.objects.filter(customer__in=customers).count(),
                "customers_group_data": CustomersGroupData.objects.filter(customers_group=group).count(),
                "prices": Prices.objects.filter(customers_group=group).count(),
            }
            return render(request, "sub_templates/delete.html", {
                "group": group,
                "confirm_stage": 2,
                "related": related,
            })

        elif stage == 3:
            CustomerData.objects.filter(customer__in=customers).delete()
            CustomersGroupData.objects.filter(customers_group=group).delete()
            Prices.objects.filter(customers_group=group).delete()
            customers.delete()
            group.delete()
            messages.success(request, "Objektas sėkmingai pašalintas.")
            return redirect("customers_group_list")

    return render(request, "sub_templates/delete.html", {
        "group": group,
        "confirm_stage": 1,
    })