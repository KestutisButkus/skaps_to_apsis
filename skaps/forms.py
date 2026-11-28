from decimal import Decimal
from django import forms

from .models import CustomersGroup, Customer, Period, Prices, Payments, BankAccount, Orders

from django.contrib.auth.forms import UserCreationForm, PasswordResetForm
from django.contrib.auth.models import User


class CustomUserCreationForm(UserCreationForm):
    first_name = forms.CharField(max_length=30, required=True, label="Vardas")
    last_name = forms.CharField(max_length=30, required=True, label="Pavardė")
    email = forms.EmailField(required=True, label="El. paštas")

    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email", "password1", "password2")

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        user.email = self.cleaned_data["email"]
        user.is_active = False  # svarbu: pradžioje neaktyvus
        if commit:
            user.save()
        return user


class CustomersGroupForm(forms.ModelForm):
    customers_group_balance = forms.DecimalField(
        max_digits=20,
        decimal_places=2,
        required=False,
        label="Balansas",
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'})
    )

    class Meta:
        model = CustomersGroup
        fields = [
            'customers_group_name',
            'customers_group_kwh_meter_id',
            'customers_group_meter_type',
            'customers_group_balance',
            'customers_group_email',
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        bal = None
        if self.instance and self.instance.pk:
            bal = self.instance.customers_group_balance
        else:
            bal = self.initial.get("customers_group_balance")

        if bal is not None:
            try:
                d_bal = Decimal(str(bal))
                formatted = format(-d_bal.quantize(Decimal('0.01')), "f")
                self.initial["customers_group_balance"] = formatted
                if "customers_group_balance" in self.fields:
                    self.fields["customers_group_balance"].initial = formatted
            except Exception:
                pass
        else:
            self.initial["customers_group_balance"] = "0.00"
            if "customers_group_balance" in self.fields:
                self.fields["customers_group_balance"].initial = "0.00"

    def clean_customers_group_name(self):
        name = self.cleaned_data['customers_group_name']
        existing = CustomersGroup.objects.filter(customers_group_name__iexact=name)

        if self.instance.pk:
            existing = existing.exclude(pk=self.instance.pk)

        if existing.exists():
            raise forms.ValidationError(f"Grupė „{name}“ jau egzistuoja.")

        return name

    def clean_customers_group_balance(self):
        bal = self.cleaned_data.get("customers_group_balance")
        if bal is None:
            return Decimal('0.00')
        return -bal


class GroupReadingForm(forms.Form):
    previous_kwh_data = forms.DecimalField(
        label="Ankstesnis skaitiklio rodmuo (kWh)",
        required=False,
        disabled=True,  # readonly
    )
    new_kwh_data = forms.DecimalField(
        label="Naujas skaitiklio rodmuo (kWh)",
        required=True,
        min_value=0,
    )

    def __init__(self, *args, **kwargs):
        previous_kwh = kwargs.pop("previous_kwh", None)
        super().__init__(*args, **kwargs)

        if previous_kwh is not None:
            self.fields["previous_kwh_data"].initial = previous_kwh


class CustomerForm(forms.ModelForm):
    customer_balance = forms.DecimalField(
        max_digits=20,
        decimal_places=2,
        required=False,
        label="Balansas",
        widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'})
    )

    class Meta:
        model = Customer
        fields = [
            "customer_name",
            "customer_kwh_meter_id",
            "customer_meter_type",
            "customer_balance",
            "customer_email",
        ]

    def __init__(self, *args, **kwargs):
        # išsaugo tavo papildomą argumentą
        self.customers_group = kwargs.pop("customers_group", None)

        super().__init__(*args, **kwargs)

        # normalizuojame 0E-10, 3E-9 ir pan.
        bal = None
        if self.instance and self.instance.pk:
            bal = self.instance.customer_balance
        else:
            bal = self.initial.get("customer_balance")

        if bal is not None:
            try:
                d_bal = Decimal(str(bal))
                formatted = format(-d_bal.quantize(Decimal('0.01')), "f")
                self.initial["customer_balance"] = formatted
                if "customer_balance" in self.fields:
                    self.fields["customer_balance"].initial = formatted
            except Exception:
                pass
        else:
            self.initial["customer_balance"] = "0.00"
            if "customer_balance" in self.fields:
                self.fields["customer_balance"].initial = "0.00"

    def clean_customer_balance(self):
        bal = self.cleaned_data.get("customer_balance")
        if bal is None:
            return Decimal('0.00')
        return -bal

    def clean(self):
        cleaned_data = super().clean()
        name = cleaned_data.get("customer_name")

        if name and self.customers_group:
            existing = Customer.objects.filter(
                customer_name__iexact=name,
                customers_group=self.customers_group
            )
            if self.instance.pk:
                existing = existing.exclude(pk=self.instance.pk)
            if existing.exists():
                self.add_error('customer_name', f"Klientas „{name}“ jau egzistuoja šioje grupėje.")

        return cleaned_data


class AddPeriodForm(forms.ModelForm):
    class Meta:
        model = Period
        fields = ['year', 'month']
        widgets = {
            'year': forms.HiddenInput(),
            'month': forms.HiddenInput(),
        }


class PeriodSelectionForm(forms.Form):
    year = forms.ChoiceField(label="Metai", choices=[])
    month = forms.ChoiceField(label="Mėnuo", choices=[], required=False)

    def __init__(self, *args, selected_year=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['year'].choices = self.get_year_choices()

        if not selected_year:
            selected_year = self.data.get('year') if self.data else None

        self.fields['month'].choices = self.get_month_choices(selected_year)

    def get_year_choices(self):
        years = Period.objects.values_list('year', flat=True).distinct()
        return [(year, year) for year in sorted(set(years))]

    def get_month_choices(self, year):
        if not year:
            return []
        months = Period.objects.filter(year=year).values_list('month', flat=True).distinct()
        return [(month, month) for month in sorted(set(months))]


class PricesForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        self.customers_group = kwargs.pop('group', None)
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()
        # Period is now handled in the view, so we don't need to validate it here for creation.
        # For editing, the period is fixed.
        return cleaned_data

    class Meta:
        model = Prices
        fields = ['kwh_price', 'price_service', 'price_additional']
        labels = {
            'kwh_price': 'Kaina už kWh',
            'price_service': 'Paslaugų kaina',
            'price_additional': 'Papildoma kaina',
        }
        widgets = {
            'kwh_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.000001'}),
            'price_service': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'price_additional': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        }


class PaymentForm(forms.ModelForm):
    class Meta:
        model = Payments
        fields = ['paid', 'paid_type', 'payment_date']
        widgets = {
            'paid': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'paid_type': forms.Select(attrs={'class': 'form-select'}),
            'payment_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }


class BankAccountForm(forms.ModelForm):
    class Meta:
        model = BankAccount
        fields = ['bank_name', 'account_number', 'account_owner']
        labels = {
            'bank_name': 'Banko pavadinimas',
            'account_number': 'Sąskaitos numeris',
            'account_owner': 'Gavėjas',
        }
        widgets = {
            'bank_name': forms.TextInput(attrs={'class': 'form-control'}),
            'account_number': forms.TextInput(attrs={'class': 'form-control'}),
            'account_owner': forms.TextInput(attrs={'class': 'form-control'}),
        }


class CustomPasswordResetForm(PasswordResetForm):
    username = forms.CharField(label="Prisijungimo vardas")

    def clean(self):
        cleaned_data = super().clean()
        email = cleaned_data.get("email")
        username = cleaned_data.get("username")

        if email and username:
            try:
                User.objects.get(email=email, username=username)
            except User.DoesNotExist:
                raise forms.ValidationError("Tokio vartotojo su šiuo el. paštu ir vardu nėra.")
        return cleaned_data

    def get_users(self, email):
        """Override – grąžina tik tą vartotoją, kuris atitinka email + username"""
        username = self.cleaned_data.get("username")
        return User.objects.filter(email=email, username=username)


class OrderUpdateForm(forms.ModelForm):
    class Meta:
        model = Orders
        fields = [
            'kwh_price', 'price_service', 'price_additional',
            'previous_kwh_data', 'new_kwh_data', 'pay'
        ]
        labels = {
            'kwh_price': 'kWh kaina (€)',
            'price_service': 'Admin mokestis (€)',
            'price_additional': 'Papildomas mokestis/Nuotėkis (€)',
            'previous_kwh_data': 'Rodmenys NUO',
            'new_kwh_data': 'Rodmenys IKI',
            'pay': 'Sumokėta suma (€)',
        }
        widgets = {
            field: forms.NumberInput(attrs={'class': 'form-control'})
            for field in fields
        }