from django.shortcuts import render

from skaps.models import Customer, CustomersGroup


def index(request):
    num_customers = Customer.objects.all().count()
    num_customers_group = CustomersGroup.objects.all().count()
    num_visits = request.session.get('num_visits', 1)
    request.session['num_visits'] = num_visits + 1
    context = {'num_customers': num_customers, 'num_customers_group': num_customers_group, 'num_visits': num_visits,}


    return render(request, 'index.html', context=context)