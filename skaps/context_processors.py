from skaps.models import Customer


def theme_list(request):
    return {
        'themes': [
            'default', 'cyborg', 'cosmo', 'pulse', 'sketchy', 'slate', 'quartz', 'superhero', 'vapor', 'yeti',
            'zephyr', 'materia', 'cerulean', 'united', 'darkly', 'flatly', 'spacelab', 'simplex'
        ]
    }


def user_roles(request):
    user = request.user
    roles = {
        "is_superuser": False,
        "is_group_owner": False,
        "is_group_user": False,
        "is_demo": False,
    }

    if user.is_authenticated:
        roles["is_superuser"] = user.is_superuser
        roles["is_group_owner"] = user.groups.filter(name__iexact="group_owner").exists()
        roles["is_group_user"] = user.groups.filter(name__iexact="group_user").exists() or getattr(user, "customer_user", None)
        roles["is_demo"] = user.groups.filter(name__iexact="demo").exists()

    return roles

'''Naudojimas šablone:
{% if is_superuser %}
    <a href="{% url 'admin:index' %}">Administravimas</a>
{% elif is_group_owner %}
    <a href="{% url 'customers_group_list' %}">Mano grupės</a>
{% elif is_group_user %}
    <a href="{% url 'customer_view' customer_id=user.customer_user.id %}">Mano paskyra</a>
{% elif is_demo %}
    <a href="{% url 'customers_group_list' %}">Demo grupės</a>
{% endif %}
'''