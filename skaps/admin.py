from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from django.utils.safestring import mark_safe

from .models import CustomersGroup, Customer, InvoiceSequence
from .models import Period, BankAccount, CustomersGroupData, CustomerData, Prices, Orders, \
    Payments
from .forms import CustomersGroupForm, CustomerForm


class CustomerInline(admin.TabularInline):
    model = Customer
    extra = 0
    fields = ('customer_name', 'customer_email', 'customer_balance')
    readonly_fields = fields  # jei nori tik peržiūros režimo


@admin.register(CustomersGroup)
class CustomersGroupAdmin(admin.ModelAdmin):
    form = CustomersGroupForm
    list_display = (
        'id',
        'customers_group_name',
        'customers_group_balance',
        'created_by',
        'created_at',
    )
    filter_horizontal = ('accounts',)
    inlines = [CustomerInline]
    search_fields = ('customers_group_name',)


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    form = CustomerForm
    list_display = (
        'id',
        'customer_name',
        'customer_kwh_meter_id',
        'customer_meter_type',
        'customer_balance',
        'customer_email',
        'customers_group'
    )
    search_fields = ('customer_name', 'customer_email')


@admin.register(Period)
class PeriodAdmin(admin.ModelAdmin):
    list_display = ('id', 'year', 'month')


@admin.register(BankAccount)
class BankAccountAdmin(admin.ModelAdmin):
    list_display = ('id', 'account_number', 'bank_name', 'owner')


@admin.register(CustomersGroupData)
class CustomersGroupDataAdmin(admin.ModelAdmin):
    list_display = ('id', 'customers_group', 'customers_group_previous_kwh_data', 'customers_group_new_kwh_data',
                    'period', 'created_at')


@admin.register(CustomerData)
class CustomerDataAdmin(admin.ModelAdmin):
    list_display = ('id', 'period', 'customer', 'customer_previous_kwh_data', 'customer_new_kwh_data')

    search_fields = ("customer__customer_name",)

    list_filter = ("period", "customer__customers_group")


@admin.register(Prices)
class PricesAdmin(admin.ModelAdmin):
    list_display = ('id', 'kwh_price', 'price_service', 'price_additional', 'customers_group', 'period', 'created_at')




@admin.register(Orders)
class OrdersAdmin(admin.ModelAdmin):
    # Sąraše standartinius laukus pakeičiame trumpesniais metodais
    list_display = (
        "short_id",
        "invoice_short",
        "customers_group",
        "group_size_short",  # Vietoje customers_group_size
        "customer",
        "period",
        "prev_kwh_short",  # Vietoje previous_kwh_data
        "new_kwh_short",  # Vietoje new_kwh_data
        "total_price",
        "created_at",
        "updated_at",
        "cust_snapshot_short",  # Vietoje customer_name_snapshot
        "grp_snapshot_short",  # Vietoje group_name_snapshot
    )

    list_filter = ("created_at", "customers_group", "period")
    search_fields = (
        "invoice_number",
        "customer_name_snapshot",
        "group_name_snapshot",
    )
    readonly_fields = (
        "customer_name_snapshot",
        "group_name_snapshot",
        "kwh_difference",
        "total_kwh_price",
        "total_price",
    )
    ordering = ("-created_at",)

    # --- ID trumpinimas ---
    @admin.display(description="ID", ordering="id")
    def short_id(self, obj: Orders) -> str:
        full_uuid = str(obj.id)
        return mark_safe(f'<span title="{full_uuid}">{full_uuid[:4]}...</span>')

    # --- Stulpelių pavadinimų trumpinimai ---
    @admin.display(description="invoice.nr", ordering="invoice_number")
    def invoice_short(self, obj: Orders) -> int:
        return obj.invoice_number

    @admin.display(description="size", ordering="customers_group_size")
    def group_size_short(self, obj: Orders) -> int:
        return obj.customers_group_size

    @admin.display(description="old kWh", ordering="previous_kwh_data")
    def prev_kwh_short(self, obj: Orders) -> int:
        return obj.previous_kwh_data

    @admin.display(description="new kWh", ordering="new_kwh_data")
    def new_kwh_short(self, obj: Orders) -> int:
        return obj.new_kwh_data

    @admin.display(
        description="fix.customer", ordering="customer_name_snapshot"
    )
    def cust_snapshot_short(self, obj: Orders) -> str:
        return obj.customer_name_snapshot

    @admin.display(description="fix.group", ordering="group_name_snapshot")
    def grp_snapshot_short(self, obj: Orders) -> str:
        return obj.group_name_snapshot

    actions = ["delete_selected_custom"]

    # Saugus trynimas per ciklą
    @admin.action(description="Ištrinti pasirinktas sąskaitas")
    def delete_selected_custom(self, request, queryset):
        for obj in queryset:
            obj.delete()

    # Pašaliname standartinį Django trynimą iš meniu
    def get_actions(self, request):
        actions = super().get_actions(request)
        if "delete_selected" in actions:
            del actions["delete_selected"]
        return actions



@admin.register(Payments)
class PaymentsAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'paid',
        'paid_type',
        'customers_group',
        'customer',
        'created_at',
        'updated_at',
        'customer_name_snapshot',
        'group_name_snapshot',
    )

    list_filter = ('paid_type', 'created_at', 'customers_group', 'customer')
    search_fields = ('customers_group__customers_group_name', 'customer__customer_name')

    actions = ["delete_selected_custom"]

    # Safe deletion triggering model delete logic
    @admin.action(description="Ištrinti pasirinktus mokėjimus")
    def delete_selected_custom(self, request, queryset):
        for obj in queryset:
            obj.delete()

    def get_actions(self, request):
        actions = super().get_actions(request)
        if "delete_selected" in actions:
            del actions["delete_selected"]
        return actions
    readonly_fields = ('customer_name_snapshot', 'group_name_snapshot')
    ordering = ('-created_at',)


class CustomersGroupInline(admin.TabularInline):
    model = CustomersGroup
    fk_name = "created_by"
    extra = 0

class CustomUserAdmin(BaseUserAdmin):
    inlines = [CustomersGroupInline]

    def user_group(self, obj):
        if obj.is_superuser:
            return "Superuser"
        groups = obj.groups.values_list('name', flat=True)
        if "group_owner" in groups:
            return "Owner"
        elif "group_user" in groups:
            return "User"
        return "-"
    user_group.short_description = "Grupė"
    list_display = BaseUserAdmin.list_display + ('user_group',)


try:
    admin.site.unregister(User)
except admin.sites.NotRegistered:
    pass
admin.site.register(User, CustomUserAdmin)


@admin.register(InvoiceSequence)
class InvoiceSequenceAdmin(admin.ModelAdmin):
    list_display = ('id', 'group', 'prefix', 'value')
    search_fields = ('prefix', 'group__customers_group_name')