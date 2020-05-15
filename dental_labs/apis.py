from django.conf.urls import url

from dental_labs.views import form_access
from dental_labs.viewsets import get_labs_list, get_orders_list, lab_details, order_details, \
    validate_shipping_billing_info, create_order, get_chat_history, create_message, update_message, create_lab_rating, \
    update_lab_review, get_filters

urlpatterns = [
    url(r'^get_labs_list/$', get_labs_list, name='labs-list'),
    url(r'^get_orders_list/$', get_orders_list, name='lab-order-list'),
    url(r'^lab_details/(?P<pk>.*)/profile/$', lab_details, name='lab-details'),
    url(r'^order_details/(?P<pk>.*)/$', order_details, name='lab-order-details'),
    url(r'^validate_shipping_billing_info/$', validate_shipping_billing_info, name='validate-shipping-billing-info'),
    url(r'^create_order/$', create_order, name='create-order'),
    url(r'^chat_history/(?P<pk>.*)/$', get_chat_history, name='chat-history'),
    url(r'^create_message/$', create_message, name='create-message'),
    url(r'^update_message/(?P<pk>.*)/$', update_message, name='update-message'),
    url(r'^create_lab_rating/$', create_lab_rating, name='create-lab-rating'),
    url(r'^update_lab_review/(?P<pk>.*)/$', update_lab_review, name='update-lab-review'),
    url(r'^get_filters/$', get_filters, name='get-filters'),

    url(r'^form_access/$', form_access, name='form-access')
]
