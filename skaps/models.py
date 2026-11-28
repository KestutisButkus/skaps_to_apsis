import uuid
from decimal import Decimal, ROUND_CEILING

from django.contrib.auth.models import User
from django.db import models, transaction
from django.utils import timezone


class UUIDModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    class Meta:
        abstract = True


class TimestampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class BaseModel(UUIDModel, TimestampedModel):
    class Meta:
        abstract = True


class Period(BaseModel):
    year = models.PositiveSmallIntegerField()
    month = models.PositiveSmallIntegerField()
    objects = models.Manager()

    class Meta:
        unique_together = ('year', 'month')
        ordering = ["-year", "-month"]

    def __str__(self):
        return f"{self.year}-{self.month:02d}"


class BankAccount(BaseModel):
    owner = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    bank_name = models.CharField(max_length=50)
    account_number = models.CharField(max_length=50, unique=True)
    account_owner = models.CharField(max_length=100, blank=True, null=True)
    objects = models.Manager()

    def __str__(self):
        return self.account_number


class CustomersGroup(BaseModel):
    TYPE_CHOICES = [
        ('electronic', 'Elektroninis'),
        ('mechanical', 'Mechaninis'),
        ('other', 'Kita'),
    ]
    customers_group_name = models.CharField(max_length=100)
    customers_group_kwh_meter_id = models.CharField(max_length=100)
    customers_group_meter_type = models.CharField(
        max_length=50,
        choices=TYPE_CHOICES,
        default='electronic',  # or 'mechanical', or 'other'
    )
    customers_group_balance = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal('0.00'))
    customers_group_email = models.EmailField(null=True, blank=True)
    accounts = models.ManyToManyField(BankAccount, related_name='customers_groups')
    created_by = models.ForeignKey('auth.User', on_delete=models.SET_NULL, null=True, blank=True)
    objects = models.Manager()

    def __str__(self):
        return self.customers_group_name


class CustomersGroupData(BaseModel):
    customers_group = models.ForeignKey(CustomersGroup, on_delete=models.CASCADE)
    customers_group_previous_kwh_data = models.IntegerField(null=True, blank=True)
    customers_group_new_kwh_data = models.IntegerField(null=True, blank=True)
    period = models.ForeignKey(Period, on_delete=models.CASCADE)
    objects = models.Manager()

    class Meta:
        # Apsaugo nuo dublikatų duomenų bazės lygiu
        unique_together = [("customers_group", "period")]


class Customer(BaseModel):
    TYPE_CHOICES = [
        ('electronic', 'Elektroninis'),
        ('mechanical', 'Mechaninis'),
        ('other', 'Kita'),
    ]
    customer_name = models.CharField(max_length=100)
    customer_kwh_meter_id = models.CharField(max_length=100)
    customer_meter_type = models.CharField(
        max_length=50,
        choices=TYPE_CHOICES,
        default='electronic',  # or 'mechanical', or 'other'
    )
    customer_balance = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal('0.00'))
    customer_email = models.EmailField(null=True, blank=True)
    customers_group = models.ForeignKey(CustomersGroup, on_delete=models.CASCADE, related_name='customers')
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True, related_name="customer_user")
    must_change_password = models.BooleanField(default=True)
    objects = models.Manager()

    def __str__(self):
        return self.customer_name


class CustomerData(BaseModel):
    period = models.ForeignKey(Period, on_delete=models.CASCADE)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE)
    customer_previous_kwh_data = models.IntegerField(null=True, blank=True)
    customer_new_kwh_data = models.IntegerField(null=True, blank=True)
    objects = models.Manager()

    class Meta:
        # Apsaugo nuo dublikatų duomenų bazės lygiu
        unique_together = [("customer", "period")]


class Prices(BaseModel):
    kwh_price = models.DecimalField(max_digits=10, decimal_places=6)
    price_service = models.DecimalField(max_digits=10, decimal_places=2)
    price_additional = models.DecimalField(max_digits=10, decimal_places=2)
    customers_group = models.ForeignKey(CustomersGroup, on_delete=models.CASCADE)
    period = models.ForeignKey(Period, on_delete=models.CASCADE)
    objects = models.Manager()


class Orders(BaseModel):
    customers_group = models.ForeignKey(CustomersGroup, on_delete=models.SET_NULL, null=True, blank=True)
    customers_group_size = models.IntegerField()
    customer = models.ForeignKey(Customer, on_delete=models.SET_NULL, null=True, blank=True)
    period = models.ForeignKey(Period, on_delete=models.CASCADE)
    previous_kwh_data = models.IntegerField()
    new_kwh_data = models.IntegerField()
    kwh_difference = models.IntegerField()
    kwh_price = models.DecimalField(max_digits=20, decimal_places=4)
    total_kwh_price = models.DecimalField(max_digits=20, decimal_places=2)
    price_service = models.DecimalField(max_digits=20, decimal_places=2)
    price_additional = models.DecimalField(max_digits=20, decimal_places=2)
    total_price = models.DecimalField(max_digits=20, decimal_places=2)
    balance = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True)
    pay = models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True)
    customer_name_snapshot = models.CharField(max_length=100)
    group_name_snapshot = models.CharField(max_length=100)
    invoice_number = models.CharField(max_length=30, blank=True, null=True, db_index=True)
    objects = models.Manager()

    def delete(self, *args, **kwargs) -> None:
        invoice_amount = self.total_price or Decimal("0.0")

        with transaction.atomic():
            if self.customer_id and invoice_amount != Decimal("0.0"):
                try:
                    customer = Customer.objects.select_for_update().get(
                        pk=self.customer_id
                    )
                    customer.customer_balance -= invoice_amount
                    customer.save(update_fields=['customer_balance'])
                except Customer.DoesNotExist:
                    pass
            elif self.customers_group_id and invoice_amount != Decimal("0.0"):
                try:
                    group = CustomersGroup.objects.select_for_update().get(
                        pk=self.customers_group_id
                    )
                    group.customers_group_balance -= invoice_amount
                    group.save(update_fields=['customers_group_balance'])
                except CustomersGroup.DoesNotExist:
                    pass

            super().delete(*args, **kwargs)

    def save(self, *args, **kwargs) -> None:
        # Calculate kWh difference and total kWh price
        self.kwh_difference = self.new_kwh_data - self.previous_kwh_data
        self.total_kwh_price = Decimal(self.kwh_difference) * self.kwh_price

        # Exact unrounded total
        service_fee = self.price_service or Decimal("0.00")
        additional_fee = self.price_additional or Decimal("0.00")
        exact_total = self.total_kwh_price + service_fee + additional_fee

        # Round up to cents using ROUND_CEILING
        self.total_price = exact_total.quantize(Decimal("0.01"), rounding=ROUND_CEILING)

        customer_id = getattr(self, "customer_id", None)
        group_id = getattr(self, "customers_group_id", None)

        with transaction.atomic():
            if self._state.adding:
                if self.balance is None:
                    if customer_id:
                        try:
                            customer = Customer.objects.select_for_update().get(pk=customer_id)
                            self.balance = customer.customer_balance
                        except Customer.DoesNotExist:
                            self.balance = Decimal("0.00")
                    elif group_id:
                        try:
                            group = CustomersGroup.objects.select_for_update().get(pk=group_id)
                            self.balance = group.customers_group_balance
                        except CustomersGroup.DoesNotExist:
                            self.balance = Decimal("0.00")
                    else:
                        self.balance = Decimal("0.00")

                if self.pay is None:
                    self.pay = (self.total_price + self.balance).quantize(Decimal("0.01"), rounding=ROUND_CEILING)

                super().save(*args, **kwargs)

                if self.total_price != Decimal("0.0"):
                    if customer_id:
                        try:
                            customer = Customer.objects.select_for_update().get(pk=customer_id)
                            customer.customer_balance += self.total_price
                            customer.save(update_fields=['customer_balance'])
                        except Customer.DoesNotExist:
                            pass
                    elif group_id:
                        try:
                            group = CustomersGroup.objects.select_for_update().get(pk=group_id)
                            group.customers_group_balance += self.total_price
                            group.save(update_fields=['customers_group_balance'])
                        except CustomersGroup.DoesNotExist:
                            pass
            else:
                old_instance = Orders.objects.select_for_update().get(pk=self.pk)
                old_total_price = old_instance.total_price or Decimal("0.0")
                old_customer_id = old_instance.customer_id
                old_group_id = old_instance.customers_group_id

                if self.balance is not None and self.pay is None:
                    self.pay = (self.total_price + self.balance).quantize(Decimal("0.01"), rounding=ROUND_CEILING)

                super().save(*args, **kwargs)

                if old_customer_id == customer_id and old_group_id == group_id:
                    price_diff = self.total_price - old_total_price
                    if price_diff != Decimal("0.0"):
                        if customer_id:
                            try:
                                customer = Customer.objects.select_for_update().get(pk=customer_id)
                                customer.customer_balance += price_diff
                                customer.save(update_fields=['customer_balance'])
                            except Customer.DoesNotExist:
                                pass
                        elif group_id:
                            try:
                                group = CustomersGroup.objects.select_for_update().get(pk=group_id)
                                group.customers_group_balance += price_diff
                                group.save(update_fields=['customers_group_balance'])
                            except CustomersGroup.DoesNotExist:
                                pass
                else:
                    if old_customer_id and old_total_price != Decimal("0.0"):
                        try:
                            old_cust = Customer.objects.select_for_update().get(pk=old_customer_id)
                            old_cust.customer_balance -= old_total_price
                            old_cust.save(update_fields=['customer_balance'])
                        except Customer.DoesNotExist:
                            pass
                    elif old_group_id and old_total_price != Decimal("0.0"):
                        try:
                            old_grp = CustomersGroup.objects.select_for_update().get(pk=old_group_id)
                            old_grp.customers_group_balance -= old_total_price
                            old_grp.save(update_fields=['customers_group_balance'])
                        except CustomersGroup.DoesNotExist:
                            pass

                    if customer_id and self.total_price != Decimal("0.0"):
                        try:
                            customer = Customer.objects.select_for_update().get(pk=customer_id)
                            customer.customer_balance += self.total_price
                            customer.save(update_fields=['customer_balance'])
                        except Customer.DoesNotExist:
                            pass
                    elif group_id and self.total_price != Decimal("0.0"):
                        try:
                            group = CustomersGroup.objects.select_for_update().get(pk=group_id)
                            group.customers_group_balance += self.total_price
                            group.save(update_fields=['customers_group_balance'])
                        except CustomersGroup.DoesNotExist:
                            pass

    class Meta:
        unique_together = [('customers_group', 'invoice_number')]


class Payments(BaseModel):
    PAID_TYPE_CHOICES = [
        ('cash', 'Grynieji'),
        ('transfer', 'Pavedimas'),
        ('other', 'Kita'),
    ]
    payment_date = models.DateField(default=timezone.now)
    paid = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.0'))
    paid_type = models.CharField(
        max_length=20,
        choices=PAID_TYPE_CHOICES,
        default='transfer',  # or 'transfer', or 'other'
    )
    customer = models.ForeignKey(Customer, on_delete=models.SET_NULL, null=True, blank=True)
    customers_group = models.ForeignKey(CustomersGroup, on_delete=models.SET_NULL, null=True, blank=True)
    customer_name_snapshot = models.CharField(max_length=100, null=True, blank=True)
    group_name_snapshot = models.CharField(max_length=100, null=True, blank=True)
    objects = models.Manager()

    def delete(self, *args, **kwargs) -> None:
        paid_amount = self.paid or Decimal("0.00")
        if not isinstance(paid_amount, Decimal):
            paid_amount = Decimal(str(paid_amount))

        with transaction.atomic():
            if self.customer_id and paid_amount != Decimal("0.00"):
                try:
                    customer = Customer.objects.select_for_update().get(pk=self.customer_id)
                    customer.customer_balance += paid_amount
                    customer.save(update_fields=['customer_balance'])
                except Customer.DoesNotExist:
                    pass
            elif self.customers_group_id and paid_amount != Decimal("0.00"):
                try:
                    group = CustomersGroup.objects.select_for_update().get(pk=self.customers_group_id)
                    group.customers_group_balance += paid_amount
                    group.save(update_fields=['customers_group_balance'])
                except CustomersGroup.DoesNotExist:
                    pass

            super().delete(*args, **kwargs)

    def save(self, *args, **kwargs) -> None:
        paid_amount = self.paid or Decimal("0.00")
        if not isinstance(paid_amount, Decimal):
            paid_amount = Decimal(str(paid_amount))
            self.paid = paid_amount

        customer_id = getattr(self, "customer_id", None)
        group_id = getattr(self, "customers_group_id", None)

        with transaction.atomic():
            if self._state.adding:
                super().save(*args, **kwargs)
                if paid_amount != Decimal("0.00"):
                    if customer_id:
                        try:
                            customer = Customer.objects.select_for_update().get(pk=customer_id)
                            customer.customer_balance -= paid_amount
                            customer.save(update_fields=["customer_balance"])
                        except Customer.DoesNotExist:
                            pass
                    elif group_id:
                        try:
                            group = CustomersGroup.objects.select_for_update().get(pk=group_id)
                            group.customers_group_balance -= paid_amount
                            group.save(update_fields=["customers_group_balance"])
                        except CustomersGroup.DoesNotExist:
                            pass
            else:
                old_instance = Payments.objects.select_for_update().get(pk=self.pk)
                old_paid = old_instance.paid or Decimal("0.00")
                old_customer_id = old_instance.customer_id
                old_group_id = old_instance.customers_group_id

                super().save(*args, **kwargs)

                if old_customer_id == customer_id and old_group_id == group_id:
                    paid_diff = paid_amount - old_paid
                    if paid_diff != Decimal("0.00"):
                        if customer_id:
                            try:
                                customer = Customer.objects.select_for_update().get(pk=customer_id)
                                customer.customer_balance -= paid_diff
                                customer.save(update_fields=["customer_balance"])
                            except Customer.DoesNotExist:
                                pass
                        elif group_id:
                            try:
                                group = CustomersGroup.objects.select_for_update().get(pk=group_id)
                                group.customers_group_balance -= paid_diff
                                group.save(update_fields=["customers_group_balance"])
                            except CustomersGroup.DoesNotExist:
                                pass
                else:
                    if old_customer_id and old_paid != Decimal("0.00"):
                        try:
                            old_cust = Customer.objects.select_for_update().get(pk=old_customer_id)
                            old_cust.customer_balance += old_paid
                            old_cust.save(update_fields=["customer_balance"])
                        except Customer.DoesNotExist:
                            pass
                    elif old_group_id and old_paid != Decimal("0.00"):
                        try:
                            old_grp = CustomersGroup.objects.select_for_update().get(pk=old_group_id)
                            old_grp.customers_group_balance += old_paid
                            old_grp.save(update_fields=["customers_group_balance"])
                        except CustomersGroup.DoesNotExist:
                            pass

                    if customer_id and paid_amount != Decimal("0.00"):
                        try:
                            customer = Customer.objects.select_for_update().get(pk=customer_id)
                            customer.customer_balance -= paid_amount
                            customer.save(update_fields=["customer_balance"])
                        except Customer.DoesNotExist:
                            pass
                    elif group_id and paid_amount != Decimal("0.00"):
                        try:
                            group = CustomersGroup.objects.select_for_update().get(pk=group_id)
                            group.customers_group_balance -= paid_amount
                            group.save(update_fields=["customers_group_balance"])
                        except CustomersGroup.DoesNotExist:
                            pass


class InvoiceSequence(models.Model):
    group = models.OneToOneField(CustomersGroup, on_delete=models.CASCADE)
    prefix = models.CharField(max_length=2, default='AA')
    value = models.PositiveIntegerField(default=1)
    objects = models.Manager()

    def __str__(self):
        return f"{self.prefix}-{self.value:04d} ({self.group.customers_group_name})"
