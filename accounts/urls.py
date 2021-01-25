import django
from django.conf.urls import include, url
from myecommshop import settings
from accounts.forms import EmailValidationOnForgotPassword



from . import cust_cart_views, views
from .admin import StaffUsersNotAllowedAuthenticationForm
from .views import (ajax_login, ajax_logout, ajax_mobile_validate,
                    ajax_reset_password, ajax_signup,
                    get_pincode_location_info, register_confirm,
                    register_success, resent_otp, subscribe_for_news_letter,
                    vendor_register_confirm,productsubscribe,delete_subscription,subscription_active_deactive,
                    subscription_list,add_subscription,edit_subscription_,add_basket_subscription,skip_subscription,save_subscription,buy_once)

from django.contrib.auth import views as auth_views
# urlpatterns = patterns('accounts.views',
urlpatterns = [
url(r'^password_reset/$',auth_views.PasswordResetView.as_view(form_class=EmailValidationOnForgotPassword), name='password_reset',),
    # url(r'^vendor/get/$', views.get_preferred_vendors),
    # url(r'^username_change/$', views.username_change, {'template_name': 'registration/username_change.html', }, 'username_change'),

    # old login and register deprecated
    # url(r'^login/$', django.contrib.auth.views.login, {'template_name': 'registration/login.html', }, 'login'),
    # url(r'^register/$', views.register2, {}, 'register'),

    # url(r'^register/$', views.register, {     'template_name': 'registration/register.html',  }, 'register'),
    url(r'^register_vendor/$', views.register_vendor, {'template_name': 'registration/register_vendor.html', }, 'register_vendor'),

    url(r'^register_vendor_success/$', views.register_vendor_success, {'template_name': 'registration/register_vendor_success.html', }, 'register_vendor_success'),

    # deprecated this link and old my account
    # url(r'^my_account/$', views.my_account, {'template_name': 'registration/my_account.html'}, 'your_account'),
    url(r'^order_details/(?P<order_id>[-\w]+)/$', views.order_details, {'template_name': 'registration/order_details.html'}, 'order_details'),
    url(r'^order_details_partial/(?P<order_id>[-\w]+)/$', views.order_details_partial, {'template_name': 'registration/order_details_partial.html'}, 'order_details_partial'),
    url(r'^order_return_details_partial/(?P<order_id>[-\w]+)/$', views.order_return_details_partial, {'template_name': 'registration/order_return_details_partial.html'}, 'order_return_details_partial'),
    url(r'^order_cancel_partial/(?P<order_id>[-\w]+)/$', views.order_cancel_partial, {'template_name': 'registration/order_cancel_partial.html'}, 'order_cancel_partial'),
    url(r'^order_product_review/(?P<vpId>[-\w]+)/$', views.order_product_review, {'template_name': 'registration/order_product_review.html'}, 'order_product_review'),
    url(r'^order_info/$', views.order_info, {'template_name': 'registration/order_info.html'}, 'order_info'),
    url(r'^order_info_partial/$', views.order_info_partial, {'template_name': 'registration/order_info_partial.html'}, 'order_info_partial'),
    url(r'^order_return/(?P<order_id>[-\w]+)/$', views.order_return, {'template_name': 'registration/order_return_partial2.html'}, 'order_return'),
    url(r'^order_return_new/(?P<order_id>[-\w]+)/$', views.order_return_new, {'template_name': 'registration/order_return_partial2.html'}, 'order_return_new'),
    # url(r'^return_detail/(?P<order_return_id>[-\w]+)/$', views.return_detail, {'template_name': 'registration/return_detail.html'}, 'return_detail'),
    url(r'^return_detail/(?P<order_return_id>[-\w]+)/$', views.return_detail, {'template_name': 'registration/return_detail_partial.html'}, 'return_detail_partial'),
    url(r'^register_success/', views.register_success, {}, 'register_success'),
    url(r'^confirm/(?P<activation_key>\w+)/', views.register_confirm, {}, 'register_confirm'),

    url(r'^vendor_admin_confirm/(?P<activation_key>\w+)/', views.vendor_register_confirm, {}, 'vendor_register_confirm'),

    url(r'^user_profile_validate/$', views.user_profile_validate, {}, 'user_profile_validate'),
    url(r'^pref_vendors_validate/$', views.pref_vendors_validate, {}, 'pref_vendors_validate'),
    url(r'^user_create_validate/$', views.user_create_validate, {}, 'user_create_validate'),

    url(r'^vendor_validate/$', views.vendor_validate, {}, 'vendor_validate'),
    url(r'^vendoradmin_validate/$', views.vendoradmin_validate, {}, 'vendoradmin_validate'),
    url(r'^order_list_partial/$', views.order_list_partial, {'template_name': 'registration/order_list_partial.html'}, 'order_list_partial'),

    # url(r'^order_return_partial/(?P<order_id>[-\w]+)/$', views.order_return_partial, {'template_name': 'registration/order_return_partial.html'}, 'order_return_partial'),

    # example-store new your account
    url(r'^your_account/$', views.your_account, {'template_name': 'accounts/your_account.html'}, 'your_account'),
    url(r'^your_orders/$', views.your_orders, {'template_name': 'accounts/your_orders.html'}, 'your_orders'),
    url(r'^reward_points/$', views.reward_points, {'template_name': 'accounts/reward_points.html'}, 'reward_points'),
    url(r'^your_orders_cencel/$', views.your_orders_cencel, {'template_name': 'accounts/your_orders_cencel.html'}, 'your_orders_cencel'),
    url(r'^cnepp/$', views.login_security, {'template_name': 'accounts/login_security.html'}, 'login_security'),
    url(r'^addresses/$', views.addresses, {'template_name': 'accounts/addresses.html'}, 'your_addresses'),
    url(r'^address/new/$', views.new_address, {'template_name': 'checkout/new_address.html'}, 'new_address'),
    url(r'^address/(?P<address_id>[-\w]+)/delete/$', views.address_delete, {}, 'your_address_delete'),
    url(r'^address/(?P<address_id>[-\w]+)/update/$', views.address_update, {'template_name': 'accounts/addresses_update.html'}, 'your_address_update'),
    url(r'^address/(?P<address_id>[-\w]+)/(?P<address_type>[-\w]+)/default_set/$', views.address_default_set, {}, 'address_default_set'),

    url(r'^credits/usage/$', views.credits_usage, {'template_name': 'accounts/credits_usage.html'}, 'credits_usage'),
    url(r'^wishlist/$', views.wishlist, {'template_name': 'accounts/wishlist.html'}, 'wishlist'),
    url(r'^track/package/progress/$', views.track_package_progress, {'template_name': 'accounts/trackpackage.html'},
        'track_package_progress'),
    url(r'^order_details/$', views.account_order_details, {'template_name': 'accounts/order_details.html'},
        'account_order_details'),
    url(r'^order_tracking/$', views.order_tracking, {'template_name': 'accounts/order_tracking.html'},
        'order_tracking'),
    url(r'^order/summary/print.html/$', views.printable_order_summary,
        {'template_name': 'accounts/printable_order_summary.html'}, 'printable_order_summary'),
    url(r'^order/download/(?P<order_id>[\d]+)/invoice.pdf/$', views.render_pdf_view, name='render_pdf_view'),

    url(r'^update_mobile_username/$', views.mobile_update_as_username_info,
        {'template_name': 'accounts/update_mobile_username.html'}, 'update_mobile_username'),

    url(r'^custom_cart/(?P<user_profile>\d+)/cart_option_1/(?P<cust_cart_id>\d+)/$', cust_cart_views.build_cart_option_1, {'template_name': 'accounts/cust_cart_form.html' }, 'build_cart_option_1'),
    url(r'^custom_cart/(?P<user_profile>\d+)/edit_cart_option_1/(?P<cust_cart_id>\d+)/$', cust_cart_views.edit_cart_option_1, {'template_name': 'accounts/cust_cart_form.html' }, 'edit_cart_option_1'),
    url(r'^custom_cart/(?P<user_profile>\d+)/cart_option_2/(?P<cust_cart_id>\d+)/$', cust_cart_views.build_cart_option_2, {'template_name': 'accounts/cust_cart_form.html' }, 'build_cart_option_2'),
    url(r'^custom_cart/(?P<user_profile>\d+)/edit_cart_option_2/(?P<cust_cart_id>\d+)/$', cust_cart_views.edit_cart_option_2, {'template_name': 'accounts/cust_cart_form.html' }, 'edit_cart_option_2'),
    url(r'^custom_cart/$', cust_cart_views.view_custom_cart, {'template_name': 'accounts/superadmin_dashboard_custom_cart_list.html'}, 'custom_cart_view'),
    url(r'^cart_ajax_autocomplete/$', cust_cart_views.autocomplete, {}, 'cart_ajax_autocomplete'),

# cart_ajax_autocomplete EN8PC4



    url(r'^custom_cart_opt1/$',views.custom_cart_opt1, name='custom_cart_opt1'),
    url(r'^custom_cart_opt1/add/$',views.custom_cart_opt1_add, name='custom_cart_opt1_add'),
    url(r'^custom_cart_opt1/(?P<edit_id>[-\w]+)/edit$',views.custom_cart_opt1_edit, name='custom_cart_opt1_edit'),
    url(r'^custom_cart_opt1/(?P<delete_id>[-\w]+)/delete$',views.custom_cart_opt1_delete, name='custom_cart_opt1_delete'),

    # url(r'^order_return_partial/(?P<order_id>[-\w]+)/$', views.order_return_partial, {'template_name': 'registration/order_return_partial.html'}, 'order_return_partial'),

    url(r'^custom_cart_opt2/$',views.custom_cart_opt2, name='custom_cart_opt2'),
    url(r'^custom_cart_opt2/add/$',views.custom_cart_opt2_add, name='custom_cart_opt2_add'),
    url(r'^custom_cart_opt2/(?P<edit_id>[-\w]+)/edit/$',views.custom_cart_opt2_edit, name='custom_cart_opt2_edit'),
    url(r'^custom_cart_opt2/(?P<delete_id>[-\w]+)/delete/$',views.custom_cart_opt2_delete, name='custom_cart_opt2_delete'),
    
    url(r'order_return_amount/$', views.order_return_amount, {}, 'order_return_amount'),

    url(r'^order_item_cancel_partial/(?P<order_id>[-\w]+)/(?P<item_id>[-\w]+)/$', views.order_item_cancel_partial, {'template_name': 'accounts/order_item_cancel_partial.html'}, 'order_item_cancel_partial'),

    url(r'^productsubscribe/$', views.productsubscribe,{'template_name':'accounts/productsubscribe.html'},'productsubscribe'),
    url(r'^delete_subscription/(?P<pk>[-\d]+)/delete/$', views.delete_subscription,name='delete_subscription'),
    url(r'^subscription_active_deactive/(?P<pk>[-\d]+)/(?P<value>[-\w]+)/subscribe/$', views.subscription_active_deactive,name='subscription_active_deactive'),





    url(r'^subscription_list/$',views.subscription_list, name='subscription_list'),
    url(r'^add_subscription/(?P<package_id>[-\d]+)/add/$',views.add_subscription, name='add_subscription'),
    url(r'^subscription/(?P<pk>[-\d]+)/edit$',edit_subscription_, name='edit_subscription_'),
    url(r'^subscription/(?P<pk>[-\d]+)/skip$',skip_subscription, name='skip_subscription'),
    # (?# url(r'^custom_cart_opt1/(?P<delete_id>[-\w]+)/delete$',views.custom_cart_opt1_delete, name='custom_cart_opt1_delete'),)

    url(r'^save_subscription/$',views.save_subscription, name='save_subscription'),
    url(r'^buy_once/$',views.buy_once, name='buy_once'),


    url(r'^add_basket_subscription/(?P<package_id>[-\d]+)/add$',views.add_basket_subscription, name='add_basket_subscription'),
    # basket landing page
    url(r'^basket_landing_page/$',views.basket_landing_page, name='basket_landing_page'),
]
# urlpatterns += patterns('django.contrib.auth.views',
#   url(r'^login/$', 'login', {'template_name': 'registration/login.html',   }, 'login'),
# )
urlpatterns += [
    url(r'^login/$', ajax_login, {'template_name': 'accounts/login.html'}, 'login'),
    url(r'^register/$', ajax_signup, {'template_name': 'accounts/register.html'}, 'register'),
    url(r'^reset_password/$', ajax_reset_password, {'template_name': 'accounts/reset_password.html'}, 'reset_password'),

    url(r'ajaxlogout/$', ajax_logout, {}, 'ajax_logout'),

    url(r'ajaxresendotp/$', resent_otp, {}, 'ajax_resent_otp'),
    url(r'ajaxmobilevalidate/$', ajax_mobile_validate, {}, 'ajax_mobile_validate'),
    url(r'ajax/pincode_location_info/$', get_pincode_location_info, {}, 'pincode_location_info'),
    url(r'ajax/subscribe_for_news_letter/$', subscribe_for_news_letter, {}, 'subscribe_for_news_letter'),
]
