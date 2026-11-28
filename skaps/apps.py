from django.apps import AppConfig
from django.db.models.signals import post_migrate


def ensure_default_groups(sender, **kwargs):
    from django.contrib.auth.models import Group, Permission
    from django.contrib.contenttypes.models import ContentType

    owner_group, _ = Group.objects.get_or_create(name="group_owner")
    user_group, _ = Group.objects.get_or_create(name="group_user")

    owner_models = [
        "customersgroup",
        "customersgroupdata",
        "customer",
        "customerdata",
        "period",
        "prices",
        "orders",
        "payments",
        "bankaccount",
    ]
    owner_ct_ids = ContentType.objects.filter(
        app_label="skaps", model__in=owner_models
    ).values_list("id", flat=True)
    owner_perms = Permission.objects.filter(content_type_id__in=owner_ct_ids)
    if owner_perms.exists():
        owner_group.permissions.add(*owner_perms)

    user_models = [
        "customersgroup",
        "customer",
        "customerdata",
        "orders",
        "payments",
        "bankaccount",
    ]
    user_codenames = [f"view_{m}" for m in user_models]
    user_perms = Permission.objects.filter(
        content_type__app_label="skaps", codename__in=user_codenames
    )
    if user_perms.exists():
        user_group.permissions.add(*user_perms)


class SkapsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'skaps'
    def ready(self):
        try:
            import copy
            from django.template.context import BaseContext

            def _py314_base_context_copy(self):
                duplicate = BaseContext()
                duplicate.__class__ = self.__class__
                duplicate.__dict__ = copy.copy(self.__dict__)
                duplicate.dicts = self.dicts[:]
                return duplicate

            BaseContext.__copy__ = _py314_base_context_copy
        except Exception:
            pass
        import skaps.signals  # noqa: F401
        post_migrate.connect(ensure_default_groups, sender=self)