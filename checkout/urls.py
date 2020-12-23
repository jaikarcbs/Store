from django.conf.urls import url

from checkout.views import paytm_payment_gateway_response

# from .forms import CheckoutAddressForm,  CheckoutShippingChargesForm, \
#     CheckoutPaymentForm, CheckoutConfirmationForm
# from .views import CheckoutWizard, FORMS, show_checkout_wizard , get_shipping_charges, \
#     get_cash_on_delivery_charges

# from .views import payment_gateway_complete, payment_gateway_failure, payment_gateway_cancel


from . import views

# urlpatterns = patterns('checkout.views',
urlpatterns = [

    url(r'^$', views.show_onepage_checkout, {}, 'checkout'),

    url(r'^address_info_validate/$', views.address_info_validate, {}, 'address_info_validate'),
    # url(r'^shipping_charges_validate/$', views.shipping_charges_validate, {}, 'shipping_charges_validate'),
    url(r'^payment_method_validate/$', views.payment_method_validate, {}, 'payment_method_validate'),
    url(r'^coupon_info_validate/$', views.coupon_info_validate, {}, 'coupon_info_validate'),
    url(r'^shipping_billing/new/$', views.shipping_billing_addr_new, {}, 'shipping_billing_addr_new'),
    url(r'^ship_to_service_point/$', views.ship_to_service_point, {}, 'ship_to_service_point'),
    url(r'^shipping_billing/change/$', views.shipping_billing_addr_change, {}, 'shipping_billing_addr_change'),

    url(r'^2/$', views.show_checkout_wizard, {}, 'checkout2'),
    url(r'^get_shipping_charges/$', views.get_shipping_charges, {},
        'get_shipping_charges'),
    # url(r'^get_customer_credit/$', views.get_customer_credit, { }, \
    # 	'get_customer_credit'),
    url(r'^get_cash_on_delivery_charges/$', views.get_cash_on_delivery_charges, {},
        'get_cash_on_delivery_charges'),
    # url(r'^$', CheckoutWizard.as_view(FORMS), {
    #     }, 'checkout'),
    # url(r'^$', 'show_checkout', {
    #     'template_name': 'checkout/checkout.html', 	 }, 'checkout'),
    url(r'^receipt/$', views.receipt, {
        'template_name': 'checkout/receipt.html', }, 'checkout_receipt'),
    
    url(r'^payment_gateway/complete$', views.payment_gateway_complete, {
        'template_name': 'checkout/payment_gateway_complete.html', }, 'payment_gateway_complete'),
    url(r'^payment_gateway/failure$', views.payment_gateway_failure, {
        'template_name': 'checkout/payment_gateway_failure.html', }, 'payment_gateway_failure'),
    url(r'^payment_gateway/cancel$', views.payment_gateway_cancel, {
        'template_name': 'checkout/payment_gateway_cancel.html', }, 'payment_gateway_cancel'),

    url(r'^paytm_payment_gateway/response/$', paytm_payment_gateway_response, name='paytm_payment_gateway_response'),
    
    url(r'^paypal_payment_gateway_response/$', views.paypal_payment_gateway_response, name='paypal_payment_gateway_response'),
    url(r'^paypal_payment_gateway_success/$', views.paypal_payment_gateway_success, name='paypal_payment_gateway_success'),
    url(r'^paypal_payment_gateway_cancel/$', views.paypal_payment_gateway_cancel, name='paypal_payment_gateway_cancel'),
    url(r'^paypal_payment_gateway_failure/$', views.paypal_payment_gateway_failure, name='paypal_payment_gateway_failure'),
    url(r'^paypal_confirmation/$', views.paypal_confirmation, name='paypal_confirmation'),
    url(r'^paypal-transaction-complete/$', views.paypal_payment_complete, name='paypal_payment_complete'),
    url(r'^address/(?P<address_id>[-\w]+)/delete/$', views.checkout_address_delete, {}, 'checkout_address_delete'),
    url(r'^validate_postcode/$', views.validate_postcode, {}, 'validate_postcode'),
    url(r'^address/(?P<address_id>[-\w]+)/(?P<transaction_id>[-\w]+)/update/$', views.checkout_address_update, {}, 'checkout_address_update'),
    url(r'^address/add/(?P<transaction_id>[-\w]+)/$', views.checkout_address_add, {}, 'checkout_address_add'),
    url(r'^order/(?P<order_id>[-\w]+)/delete/$', views.checkout_order_delete, {}, 'checkout_order_delete'),
    url(r'^paypal/order/response/$', views.api_paypal_payment_response, {}, 'api_paypal_payment_response'),

]
