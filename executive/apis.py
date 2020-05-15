from django.conf.urls import url

from executive.viewsets import executive_register, RetrieveExecutiveView, RetrieveExecutiveCustomersView, \
    ExecutiveLastPaymentView, RetrieveExecutivePaymentsView, executive_payment_confirm_update, ExecutiveResourceView, \
    ExecutiveOfferBannerView, user_fnamelname_update, user_email_update, executive_bank_details_update, \
    executive_address_update, CustomerOrdersHistoryView, CollectedOffers, NonCollectedOffers, PaymentDetailsView, \
    CollectCommissionOfferView

urlpatterns = [
    url(r'^register/$', executive_register, name='api-executive-register'),
    url(r'^profile/$', RetrieveExecutiveView.as_view(), name='api-executive'),
    url(r'^profile/fnamelname/update/$', user_fnamelname_update, name='api-executive-fnamelname-update'),
    url(r'^profile/email/update/$', user_email_update, name='api-executive-email-update'),
    url(r'^profile/bank/details/update/$', executive_bank_details_update, name='api-executive-bank-details-update'),
    url(r'^profile/address/update/$', executive_address_update, name='api-executive-bank-address-update'),
    url(r'^customers/$', RetrieveExecutiveCustomersView.as_view(), name='api-executive-customers'),
    url(r'^last/payment/$', ExecutiveLastPaymentView.as_view(), name='api-executive-last-payment'),
    url(r'^payments/$', RetrieveExecutivePaymentsView.as_view(), name='api-executive-payments'),
    url(r'^payment/(?P<pk>.*)/update/$', executive_payment_confirm_update, name='api-executive-payment-update'),
    url(r'^resources/$', ExecutiveResourceView.as_view(), name='api-executive-resources'),
    url(r'^offer/banners/$', ExecutiveOfferBannerView.as_view(), name='api-executive-offer-banners'),
    url(r'^customer/orders/$', CustomerOrdersHistoryView.as_view(), name='api-executive-customer-orders'),
    url(r'^collected/offers/$', CollectedOffers.as_view(), name='api-executive-collected-offers'),
    url(r'^offers/$', NonCollectedOffers.as_view(), name='api-executive-offers'),
    url(r'^payment/(?P<pk>.*)/details/$', PaymentDetailsView.as_view(), name='api-executive-payment-details'),
    url(r'^collect/offer/$', CollectCommissionOfferView.as_view(), name='api-executive-collect-offer'),
]
