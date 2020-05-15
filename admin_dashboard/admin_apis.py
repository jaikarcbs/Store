from django.conf.urls import url, include
from rest_framework import routers

from admin_dashboard.checkout_viewsets import OrderViewSet, get_order, product_vendors, LoginAPI, UserAPI, \
    order_edit_or_update, admin_dashboard_validate_coupon_code

router = routers.DefaultRouter()
router.register('orders', OrderViewSet, 'orders')

urlpatterns = [
    url('^', include(router.urls)),
    url(r'^order/(?P<pk>.*)/$', get_order, name='get-single-order'),
    url(r'^update/order/(?P<pk>.*)/$', order_edit_or_update, name='order-update'),
    url(r'^coupon/validate/$', admin_dashboard_validate_coupon_code, name='order-coupon-validate'),
    url(r'^vendor/product/(?P<pk>.*)/vendors/$', product_vendors, name='product-vendors-list'),
    url(r'^auth/login/$', LoginAPI.as_view(), name='login-api-admin'),
    url(r'^auth/user/$', UserAPI.as_view(), name='get-user-api'),
]
