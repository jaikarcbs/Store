from django.conf.urls import include, url
from .views import get_cart
from . import views


# urlpatterns = patterns('cart.views',
urlpatterns = [
    url(r'^$', views.show_cart, {'template_name': 'cart/cart.html'}, 'show_cart'),
    # url(r'^(?P<cart_id>.*)/$', views.show_cart_custom, {'template_name': 'cart/cart_custom.html'}, 'show_cart_custom'),
    url(r'^get/$', views.get_cart),
    url(r'^validate_coupon_code/$', views.validate_coupon_code, {}, 'validate_coupon_code'),
    url(r'^validate_del_opt/$', views.validate_del_opt, {}, 'validate_del_opt'),
    url(r'^payal_place_order/$', views.payal_place_order, {}, 'payal_place_order'),
    url(r'^paypal_payment_success/$', views.paypal_payment_success, {}, 'paypal_payment_success'),
]
