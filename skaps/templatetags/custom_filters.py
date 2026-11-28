from decimal import Decimal
from django import template

register = template.Library()


@register.filter(name='abs')
def absolute(value):
    try:
        return abs(float(value))
    except (ValueError, TypeError):
        return value


@register.filter
def div(value, arg):
    try:
        return value / arg
    except (ValueError, TypeError):
        return None
    except ZeroDivisionError:
        return 0


@register.filter
def add_dec(value, arg):
    try:
        return Decimal(str(value or 0)) + Decimal(str(arg or 0))
    except Exception:
        return Decimal("0.00")


@register.filter
def format_iban(value):
    if not value:
        return ''
    return ' '.join(value[i:i+4] for i in range(0, len(value), 4))


@register.filter(name='add_class')
def add_class(field, css_class):
    return field.as_widget(attrs={"class": css_class})