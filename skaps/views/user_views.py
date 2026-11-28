from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import User, Group
from django.contrib.auth.views import LoginView, PasswordChangeView, PasswordChangeDoneView, PasswordResetView
from django.contrib.sites.shortcuts import get_current_site
from django.core.mail import EmailMessage
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.urls import reverse_lazy
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.views import generic


from skaps.forms import CustomUserCreationForm, CustomPasswordResetForm
from skaps.models import Customer, CustomersGroup
from skaps.utils.tokens import account_activation_token


class UserRegisterView(generic.CreateView):
    form_class = CustomUserCreationForm
    template_name = 'registration/register.html'
    success_url = reverse_lazy('login')

    def form_valid(self, form):
        user = form.save()

        # Siunčiam patvirtinimo laišką
        current_site = get_current_site(self.request)
        mail_subject = 'Aktyvuokite savo paskyrą'
        message = render_to_string('registration/activation_email.html', {
            'user': user,
            'domain': current_site.domain,
            'uid': urlsafe_base64_encode(force_bytes(user.pk)),
            'token': account_activation_token.make_token(user),
        })
        email = EmailMessage(
            subject=mail_subject,
            body=message,
            from_email=f"SkAps NoReply <{settings.DEFAULT_FROM_EMAIL}>",
            to=[user.email.strip().lower()],
        )
        email.content_subtype = "html"
        email.send(fail_silently=False)

        return render(self.request, "registration/check_email.html")


def activate(request, uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is not None and account_activation_token.check_token(user, token):
        user.is_active = True
        user.save()

        # priskiriam prie group_owner
        group, _ = Group.objects.get_or_create(name="group_owner")
        user.groups.add(group)

        return render(request, 'registration/activation_success.html')
    else:
        return render(request, 'registration/activation_invalid.html')


class CustomerLoginView(LoginView):
    template_name = 'registration/login.html'

    def form_valid(self, form):
        super().form_valid(form)
        user = self.request.user

        # Tikrinam, ar vartotojas yra klientas
        try:
            customer = Customer.objects.get(user=user)
            if customer.must_change_password:
                return redirect('password_change')
            return redirect('customer_view', customer_id=customer.id)
        except Customer.DoesNotExist:
            pass

        # Tikrinam, ar vartotojas yra grupių savininkas arba superuser
        if user.is_superuser or user.groups.filter(name__iexact="group_owner").exists() or CustomersGroup.objects.filter(created_by=user).exists():
            return redirect('customers_group_list')

        # Jei neatpažintas — saugiai į pagrindinį
        return redirect('index')

class CustomerPasswordChangeView(LoginRequiredMixin, PasswordChangeView):
    template_name = 'registration/password_change_form.html'
    success_url = reverse_lazy('password_change_done')

    def form_valid(self, form):
        response = super().form_valid(form)
        try:
            customer = Customer.objects.get(user=self.request.user)
            customer.must_change_password = False
            customer.save()
        except Customer.DoesNotExist:
            pass
        return response

    def form_invalid(self, form):
        for field, errors in form.errors.items():
            for error in errors:
                label = form.fields[field].label if field in form.fields else field
                messages.error(self.request, f"{label}: {error}")
        for error in form.non_field_errors():
            messages.error(self.request, error)
        return super().form_invalid(form)



class CustomerPasswordChangeDoneView(LoginRequiredMixin, PasswordChangeDoneView):
    template_name = 'registration/password_change_done.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['customer'] = Customer.objects.filter(user=self.request.user).first()
        return context

class CustomPasswordResetView(PasswordResetView):
    form_class = CustomPasswordResetForm
    template_name = "registration/password_reset_form.html"
    success_url = reverse_lazy("password_reset_done")


@login_required
def user_profile(request):
    customer = getattr(request.user, "customer_user", None)  # OneToOneField reverse accessor
    groups = CustomersGroup.objects.filter(created_by=request.user)

    is_group_user = request.user.groups.filter(name="group_user").exists()

    return render(request, "registration/user_profile.html", {
        "user_obj": request.user,
        "customer": customer,
        "groups": groups,
        "is_group_user": is_group_user,
    })


def test_email_view(request):
    email = EmailMessage(
        subject='Testas iš Django',
        body='Tai automatinis laiškas. Prašome neatsakyti.',
        from_email='NoReply <exxpress@gmail.com>',
        to=['exxpress@gmail.com'],
        headers={'Reply-To': 'noreply@nowhere.com'}
    )
    email.send()
    return HttpResponse("Bandomasis Laiškas išsiųstas! ")
