# BankAccount Views
from django.contrib import messages
from django.shortcuts import get_object_or_404, render, redirect

from skaps.forms import BankAccountForm
from skaps.models import BankAccount
from skaps.utils.decorators import get_owned_group_or_404, permission


def _get_owned_account_or_404(user, pk):
    if user.is_superuser:
        return get_object_or_404(BankAccount, pk=pk)
    return get_object_or_404(BankAccount, pk=pk, owner=user)


@permission(BankAccount)
def bank_account_list_view(request, group_id):
    group = get_owned_group_or_404(request.user, group_id)
    user_accounts = BankAccount.objects.all() if request.user.is_superuser else BankAccount.objects.filter(owner=request.user)
    group_accounts = group.accounts.filter(id__in=user_accounts.values_list('id', flat=True))
    other_accounts = user_accounts.exclude(id__in=group_accounts.values_list('id', flat=True))
    return render(request, 'bank_account_list.html', {
        'group': group,
        'group_accounts': group_accounts,
        'other_accounts': other_accounts,
    })


@permission(BankAccount)
def bank_account_create_view(request, group_id):
    group = get_owned_group_or_404(request.user, group_id)
    if request.method == 'POST':
        form = BankAccountForm(request.POST)
        if form.is_valid():
            account = form.save(commit=False)
            account.owner = request.user
            account.save()
            return redirect('bank_account_list', group_id=group_id)
    else:
        form = BankAccountForm()
    return render(request, 'sub_templates/bank_account_form.html', {'form': form, 'group': group})


@permission(BankAccount)
def bank_account_edit_view(request, group_id, pk):
    group = get_owned_group_or_404(request.user, group_id)
    account = _get_owned_account_or_404(request.user, pk)

    if request.method == "POST":
        form = BankAccountForm(request.POST, instance=account)
        if form.is_valid():
            form.save()
            messages.success(request, "Banko sąskaita sėkmingai atnaujinta.")
            return redirect("bank_account_list", group_id=group.id)
    else:
        form = BankAccountForm(instance=account)

    return render(request, "sub_templates/bank_account_form.html", {
        "form": form,
        "account": account,
        "group_id": group.id,
    })


@permission(BankAccount)
def bank_account_delete_view(request, group_id, pk):
    group = get_owned_group_or_404(request.user, group_id)
    account = _get_owned_account_or_404(request.user, pk)

    related_groups = account.customers_groups.exclude(id=group.id)
    if related_groups.exists():
        messages.error(
            request,
            "Negalima ištrinti sąskaitos, nes ji dar susieta su kitomis grupėmis."
        )
        return redirect("bank_account_list", group_id=group.id)

    if request.method == "POST":
        account.delete()
        messages.success(request, "Banko sąskaita sėkmingai ištrinta.")
        return redirect("bank_account_list", group_id=group.id)

    return render(request, "sub_templates/bank_account_confirm_delete.html", {
        "account": account,
        "group_id": group.id,
    })


@permission(BankAccount)
def associate_bank_account_view(request, group_id, account_id):
    group = get_owned_group_or_404(request.user, group_id)
    account = _get_owned_account_or_404(request.user, account_id)
    group.accounts.add(account)
    return redirect('bank_account_list', group_id=group.id)


@permission(BankAccount)
def disassociate_bank_account_view(request, group_id, account_id):
    group = get_owned_group_or_404(request.user, group_id)
    account = _get_owned_account_or_404(request.user, account_id)
    group.accounts.remove(account)
    return redirect('bank_account_list', group_id=group.id)

