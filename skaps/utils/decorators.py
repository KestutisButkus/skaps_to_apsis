from functools import wraps
from django.http import Http404, HttpResponseForbidden
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.urls.base import reverse


def get_owned_group_or_404(user, group_id):
    from skaps.models import CustomersGroup
    group = get_object_or_404(CustomersGroup, id=group_id)
    if user.is_superuser or group.created_by_id == user.id:
        return group
    raise Http404("Grupė nerasta arba neturite prieigos.")


def get_accessible_customer_or_404(user, customer_id):
    from skaps.models import Customer
    customer = get_object_or_404(Customer.objects.select_related("customers_group"), id=customer_id)
    if user.is_superuser:
        return customer
    if customer.user_id == user.id:
        return customer
    if customer.customers_group and customer.customers_group.created_by_id == user.id:
        return customer
    raise Http404("Klientas nerastas arba neturite prieigos.")


def permission(model_class):
    model_name = model_class._meta.model_name

    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            msg = "Neturite teisių šiam veiksmui atlikti"
            fallback_url = request.META.get("HTTP_REFERER") or reverse("customers_group_list")

            # --- GET ---
            if request.method == "GET" and not request.user.has_perm(f"skaps.view_{model_name}"):
                messages.error(request, msg)
                return redirect(fallback_url)

            # --- POST ---
            if request.method == "POST":
                action = request.POST.get("action")

                # žemėlapis tarp action ir CRUD
                action_map = {
                    None: "add",       # POST be action laikom kaip create
                    "preview": "add",
                    "save": "add",
                    "overwrite": "add",
                    "update": "change",
                    "delete": "delete",
                    "associate": "change",
                    "disassociate": "change",
                }

                perm_type = action_map.get(action)
                if perm_type and not request.user.has_perm(f"skaps.{perm_type}_{model_name}"):
                    messages.error(request, msg)
                    return redirect(fallback_url)

                if action in ["associate", "disassociate"] and not request.user.groups.filter(
                        name__iexact="group_owner").exists() and not request.user.is_superuser:
                    messages.error(request, msg)
                    return redirect(fallback_url)

            return view_func(request, *args, **kwargs)
        return _wrapped_view

    return decorator






def secure_owner(get_object_func=None):
    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            user = request.user

            if user.is_superuser:
                return view_func(request, *args, **kwargs)

            if get_object_func is None:
                if user.groups.filter(name__iexact='Group_owner').exists():
                    return view_func(request, *args, **kwargs)
                return HttpResponseForbidden("Neturite teisės atlikti šio veiksmo.")

            obj = get_object_func(**kwargs)
            if getattr(obj, 'created_by', None) == user:
                return view_func(request, *args, **kwargs)

            return HttpResponseForbidden("Neturite teisės atlikti šio veiksmo.")
        return _wrapped_view
    return decorator

""" Kaip naudoti:
@secure_owner(lambda group_id: CustomersGroup.objects.get(id=group_id))
def group_edit(request, group_id):
    ...
"""


def secure_user(get_object_func):
    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            user = request.user
            obj = get_object_func(**kwargs)

            if user.is_superuser:
                return view_func(request, *args, **kwargs)

            # Jei objektas yra klientas
            if hasattr(obj, 'user') and obj.user == user:
                return view_func(request, *args, **kwargs)

            # Jei vartotojas yra grupės savininkas
            if hasattr(obj, 'customers_group') and getattr(obj.customers_group, 'created_by', None) == user:
                return view_func(request, *args, **kwargs)

            return HttpResponseForbidden("Neturite teisės atlikti šio veiksmo.")
        return _wrapped_view
    return decorator

""" Kaip naudoti:
@secure_user(lambda customer_id: Customer.objects.get(id=customer_id))
def customer_view(request, customer_id):
    ...
"""

""" Šablone:

{% if request.user == customer.user %}
    <!-- Kliento peržiūros turinys -->
{% endif %}

{% if request.user == group.created_by %}
    <!-- Savininko veiksmai: redaguoti, šalinti -->
{% endif %}
"""

def secure_demo_user(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        user = request.user

        # Tik demo vartotojui taikome apribojimą
        if user.is_authenticated and user.username.lower() == "demo":

            # Periodo kūrimas pas jus vyksta GET užklausa su year ir month
            if request.method == "GET":
                year = request.GET.get("year")
                month = request.GET.get("month")

                # Blokuojame tik tada, kai iš tiesų bandoma kurti periodą
                if year and month:
                    return HttpResponseForbidden("Demo vartotojui draudžiama kurti periodus.")

        return view_func(request, *args, **kwargs)

    return wrapper




""" def secure_owner(get_object_func=None):
🔐 Dekoratorius skirtas apsaugoti Django vaizdus (views) nuo neautorizuotos prieigos.

Šis dekoratorius leidžia prieigą tik vartotojams, kurie:
- Yra superuser (administratoriai)
- Priklauso grupei 'Group_owner' (jei objektas nėra pateiktas)
- Yra objekto savininkai (jei objektas turi lauką `created_by`)

✅ Naudojimas be objekto:
Kai vaizdas neturi konkretaus objekto, bet turi būti prieinamas tik grupės savininkui.

@secure_owner()
def group_create(request):
    ...

✅ Naudojimas su objektu:
Kai vaizdas dirba su konkrečiu objektu (pvz. grupe ar klientu), ir reikia patikrinti, ar vartotojas yra to objekto savininkas.

@secure_owner(lambda group_id: CustomersGroup.objects.get(id=group_id))
def group_edit(request, group_id):
    ...

✅ Naudojimas su klientu:
Kai objektas yra klientas, bet savininkas tikrinamas per kliento grupę.

@secure_owner(lambda customer_id: Customer.objects.get(id=customer_id).customers_group)
def customer_edit(request, customer_id):
    ...

⚠️ Pastabos:
- Jei `get_object_func` nėra pateikta, tikrinama tik vartotojo grupė ('Group_owner')
- Jei `get_object_func` pateikta, ji turi grąžinti objektą, kuris turi lauką `created_by`
- Jei vartotojas neatitinka sąlygų, grąžinamas `HttpResponseForbidden`

💡 Naudinga, kai reikia apsaugoti administracines funkcijas nuo paprastų vartotojų.
"""

""" def secure_user(get_object_func):
🔐 Dekoratorius skirtas apsaugoti Django vaizdus (views), leidžiant prieigą tik tam klientui,
kuris susijęs su objektu, arba grupės savininkui, kuris valdo tą klientą.

Šis dekoratorius leidžia prieigą tik vartotojams, kurie:
- Yra superuser (administratoriai)
- Yra klientas, susietas su objektu (`obj.user == request.user`)
- Yra grupės savininkas (`obj.customers_group.created_by == request.user`)

✅ Naudojimas su klientu:
Kai objektas yra `Customer`, ir norima leisti prieigą tik tam klientui arba jo grupės savininkui.

@secure_user(lambda customer_id: Customer.objects.get(id=customer_id))
def customer_view(request, customer_id):
    ...

✅ Naudojimas su grupės objektu per klientą:
Kai objektas yra grupė, bet tikrinama per klientą.

@secure_user(lambda customer_id: Customer.objects.get(id=customer_id).customers_group)
def customer_or_group_data_view(request, group_id, customer_id=None):
    ...

⚠️ Pastabos:
- `get_object_func` turi grąžinti objektą, kuris turi lauką `.user` arba `.customers_group`
- Jei vartotojas neatitinka sąlygų, grąžinamas `HttpResponseForbidden`
- Dekoratorius automatiškai taiko `@login_required`, tad neprisijungę vartotojai nukreipiami į prisijungimo puslapį

💡 Naudinga, kai reikia apsaugoti klientų duomenis nuo kitų vartotojų, bet leisti savininkui matyti viską.
"""