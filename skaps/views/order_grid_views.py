from django.contrib.auth.mixins import UserPassesTestMixin
from django.views.generic import ListView, UpdateView
from django.urls import reverse_lazy

from skaps.forms import OrderUpdateForm
from skaps.models import Orders, Period, CustomersGroup


# Pagrindinis sąrašas (Data Grid)
class OrderDataGridView(UserPassesTestMixin, ListView):
    model = Orders
    template_name = 'data_grid.html'
    context_object_name = 'orders'
    raise_exception = True

    def test_func(self):
        return self.request.user.is_superuser

    def get_queryset(self):
        queryset = Orders.objects.select_related('period', 'customer', 'customers_group').all()

        period_id = self.request.GET.get('period')
        group_id = self.request.GET.get('group')
        search = self.request.GET.get('search')

        if period_id:
            queryset = queryset.filter(period_id=period_id)
        if group_id:
            queryset = queryset.filter(customers_group_id=group_id)
        if search:
            queryset = queryset.filter(customer_name_snapshot__icontains=search)

        return queryset.order_by('-period__year', '-period__month', 'customer_name_snapshot')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['periods'] = Period.objects.order_by('-year', '-month')
        context['groups'] = CustomersGroup.objects.order_by('customers_group_name')
        return context

# Redagavimo langas
class OrderUpdateView(UserPassesTestMixin, UpdateView):
    model = Orders
    form_class = OrderUpdateForm  # Naudojame savo formą su teisingais labels
    template_name = 'sub_templates/order_grid_edit_form.html'
    success_url = reverse_lazy('order_grid')

    def test_func(self):
        return self.request.user.is_superuser

    raise_exception = True

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['irasas'] = self.object
        return context