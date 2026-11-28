from django.db.models.signals import pre_save, post_delete
from django.dispatch import receiver
from .models import Orders, Payments, Customer

@receiver(pre_save, sender=Orders)
def set_order_snapshots(sender, instance, raw, **kwargs):
    # Jei kraunami duomenys per loaddata, nutraukiame vykdymą
    if raw:
        return

    if instance.customer and not instance.customer_name_snapshot:
        instance.customer_name_snapshot = instance.customer.customer_name
    if instance.customers_group and not instance.group_name_snapshot:
        instance.group_name_snapshot = instance.customers_group.customers_group_name

@receiver(pre_save, sender=Payments)
def set_payment_snapshots(sender, instance, raw, **kwargs):
    # Jei kraunami duomenys per loaddata, nutraukiame vykdymą
    if raw:
        return

    if instance.customer and not instance.customer_name_snapshot:
        instance.customer_name_snapshot = instance.customer.customer_name
    if instance.customers_group and not instance.group_name_snapshot:
        instance.group_name_snapshot = instance.customers_group.customers_group_name

@receiver(post_delete, sender=Customer)
def delete_user_when_customer_deleted(sender, instance, **kwargs):
    """
    Kai ištrinamas Customer objektas, ištriname ir jam priskirtą User.
    Pastaba: post_delete neturi 'raw' argumento, nes trynimas nevyksta loaddata metu.
    """
    if instance.user:
        instance.user.delete()