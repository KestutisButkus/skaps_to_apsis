from django.contrib.auth.views import LogoutView, PasswordResetDoneView, PasswordResetConfirmView, \
    PasswordResetCompleteView
from django.urls import path

from .views.all_customers_data_views import all_customers_data_view, all_customers_data_preview_view
from .views.customer_or_group_data_views import customer_or_group_data_view
from .views.customer_views import customers_list, create_customer, customer_view, customer_edit, customer_delete, \
    create_customer_account
from .views.iban_views import bank_account_list_view, bank_account_create_view, bank_account_edit_view, \
    bank_account_delete_view, associate_bank_account_view, disassociate_bank_account_view
from .views.index_views import index
from .views.main_views import main_view
from .views.order_grid_views import OrderUpdateView, OrderDataGridView
from .views.order_views import order_view, group_orders_list_view, orders_list_c, orders_list_g
from .views.pay_views import pay_view
from .views.payment_views import add_payment, payments_list_c, payments_list_g
from .views.period_views import add_period_view, period_list_view, period_delete_view, group_periods_view
from .views.groups_views import group_customers_list, group_create, group_edit, group_delete
from .views.price_views import prices_list_view, prices_create_view, prices_edit_view, prices_delete_view, \
    fragment_price_info, fragment_price_preview
from .views.user_views import CustomerLoginView, CustomerPasswordChangeView, CustomerPasswordChangeDoneView, \
    UserRegisterView, test_email_view, activate, user_profile, CustomPasswordResetView

urlpatterns = [
    # Customers groups URLs
    path('', index, name='index'),
    path('groups/', group_customers_list, name='customers_group_list'),
    path('group/create/', group_create, name='group_create'),
    path('groups/<uuid:group_id>/edit/', group_edit, name='group_edit'),
    path('groups/<uuid:group_id>/delete/', group_delete, name='group_delete'),

    # Customers URLs
    path('groups/<uuid:group_id>/customers/', customers_list, name='customers_list'),
    path('group/<uuid:group_id>/customer/create/', create_customer, name='create_customer'),
    path('customer/<uuid:customer_id>/', customer_view, name='customer_view'),
    path('customer/<uuid:customer_id>/edit/', customer_edit, name='customer_edit'),
    path('customer/<uuid:customer_id>/delete/', customer_delete, name='customer_delete'),

    # Orders, Payments URLs
    path('orders/<uuid:order_id>/', order_view, name='order_view'),
    path('groups/<uuid:group_id>/orders/', group_orders_list_view, name='group_orders_list_empty'),
    path('groups/<uuid:group_id>/orders/<uuid:period_id>/', group_orders_list_view, name='group_orders_list'),
    path("groups/<uuid:group_id>/add-data/", customer_or_group_data_view, name="add_group_data"),
    path("groups/<uuid:group_id>/customers/<uuid:customer_id>/add-data/", customer_or_group_data_view,
         name="add_customer_data"),
    path("groups/<uuid:group_id>/all-customers/add-data/", all_customers_data_view, name="add_all_customers_data"),
     path(
         "groups/<uuid:group_id>/all-customers-data/preview/",
         all_customers_data_preview_view, name="all_customers_data_preview"),
    path('customers/<uuid:customer_id>/payments/add/', add_payment, name='add_payment_customer'),
    path('groups/<uuid:group_id>/payments/add/', add_payment, name='add_payment_group'),
    path("customer/<uuid:customer_id>/payments/", payments_list_c, name="payments_list_c"),
    path("customer/<uuid:customer_id>/orders/", orders_list_c, name="orders_list_c"),
    path("group/<uuid:group_id>/payments/", payments_list_g, name="payments_list_g"),
    path("group/<uuid:group_id>/orders/", orders_list_g, name="orders_list_g"),

    # Period URLs
    path('periods/add/', add_period_view, name='add_period'),
    path('periods/', period_list_view, name='period_list'),
    path('periods/<uuid:pk>/delete/', period_delete_view, name='period_delete'),
    path("periods/group/<uuid:group_id>/", group_periods_view, name="group_periods"),

    # BankAccount URLs
    path('groups/<uuid:group_id>/bank-accounts/', bank_account_list_view, name='bank_account_list'),
    path('groups/<uuid:group_id>/bank-accounts/create/', bank_account_create_view, name='bank_account_create'),
    path('groups/<uuid:group_id>/bank-accounts/<uuid:pk>/edit/', bank_account_edit_view, name='bank_account_edit'),
    path('groups/<uuid:group_id>/bank-accounts/<uuid:pk>/delete/', bank_account_delete_view, name='bank_account_delete'),
    path('groups/<uuid:group_id>/bank-accounts/<uuid:account_id>/associate/', associate_bank_account_view,
         name='associate_bank_account'),
    path('groups/<uuid:group_id>/bank-accounts/<uuid:account_id>/disassociate/', disassociate_bank_account_view,
         name='disassociate_bank_account'),

    # Prices URLs
    path('groups/<uuid:group_id>/prices/', prices_list_view, name='prices_list'),
    path('groups/<uuid:group_id>/prices/create/', prices_create_view, name='prices_create'),
    path('prices/<uuid:pk>/edit/', prices_edit_view, name='prices_edit'),
    path('prices/<uuid:pk>/delete/', prices_delete_view, name='prices_delete'),
    path("fragment/prices/", fragment_price_info, name="fragment_prices"),
    path("fragment/price-preview/", fragment_price_preview, name="fragment_price_preview"),

    # User URLs
    path('login/', CustomerLoginView.as_view(), name='login'),
    path('password-change/', CustomerPasswordChangeView.as_view(), name='password_change'),
    path('password-change/done/', CustomerPasswordChangeDoneView.as_view(), name='password_change_done'),
    path('logout/', LogoutView.as_view(next_page='login'), name='logout'),
    path('register/', UserRegisterView.as_view(), name='register'),
    path('activate/<uidb64>/<token>/', activate, name='activate'),
    path("groups/<uuid:group_id>/customers/<uuid:customer_id>/create_account/", create_customer_account,
         name="create_customer_account"),
    path("profile/", user_profile, name="user_profile"),
    path("password-reset/", CustomPasswordResetView.as_view(), name="password_reset"),
    path(
        "password-reset/done/",
        PasswordResetDoneView.as_view(template_name="registration/password_reset_done.html"),
        name="password_reset_done"
    ),

    path("reset/<uidb64>/<token>/",
         PasswordResetConfirmView.as_view(template_name="registration/password_reset_confirm.html"),
         name="password_reset_confirm"),
    path("reset/done/",
         PasswordResetCompleteView.as_view(template_name="registration/password_reset_complete.html"),
         name="password_reset_complete"),



    # Pay
    path("pay/<uuid:order_id>/", pay_view, name="pay"),

    path('test-email/', test_email_view, name='test_email'),

#     Bandymas excel
    path('excel_groups/', main_view, name='excel_groups'),
    path('excel_groups/<uuid:group_uuid>/customers/', main_view, name='excel_customers'),
    path('excel_customers/<uuid:customer_uuid>/', main_view, name='excel_customer_detail'),


    path('data-grid/', OrderDataGridView.as_view(), name='order_grid'),
    path('edit/<uuid:pk>/', OrderUpdateView.as_view(), name='redaguoti'),
]
