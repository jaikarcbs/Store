from accounts.viewsets import (Edit_delete_user_address,
                               RetrieveOrderReturnView,
                               RetrieveUserProfileView, get_user_address,
                               get_userprofile_address, my_account,
                               order_cancel, order_return,
                               user_profile_register,update_user,
                               ChangePasswordView,user_mobile_update,
                               update_user_email,reward_points_api,
                               help_topic_list,new_user_profile_register,faqs_list,
                               user_list,new_order_cancel,order_return_ck,OrderReturnItemView,
                               order_item_cancel,basket_detail,basket_add,subscription_add,drop_down_list)

from cart.viewsets import (create_cart,add_to_cart_api,get_cart_items,
                           reset_password_request_token, replace_cart_item,move_to_wishlist)

from catalog.viewsets import (CityList, RetrieveBrandView,
                              RetrieveCategoryView, RetrieveCityView,
                              RetrieveProductView, RetrieveStateProvinceView,
                              RetrieveTaxclassView, RetrieveVendorView,
                              StateProvinceList, add_review, auto_complete,vendor_auto_complete,
                              brand_list, buy_now, category_list,
                              get_all_catalog, get_catalog, get_homepage,
                              get_zipcode_info, help_center, landing_page,
                              landing_page_brand_catalog,
                              landing_page_brand_rows, landing_page_catalog,
                              landing_page_catalog_new,
                              landing_page_category_catalog,
                              landing_page_category_rows, landing_page_menu,
                              landing_page_search, landing_page_vendor_catalog,
                              landing_page_vendor_rows, orderthankingyou,
                              product_detail_page, shopbybrand, vendor_catalog,
                              vendor_catalog_search, vendor_list,
                              vendor_list_by_city, vendor_menu,
                              vendor_menu_shop_by_brand,
                              vendor_menu_shop_by_cat, vendor_profile,
                              wish_list,wishlist_detail,get_company_details,get_currency,
                              category_list_by_vendor,brand_list_by_vendor,service_zipcode_api,get_flatpages_data)
from checkout.viewsets import (RetrieveCouponView, RetrieveDeliveryOptionView,
                               RetrieveEntryTaxView, create_order,
                               get_checkout_info, get_delivery_options,
                               get_order, get_payment_methods,
                               update_order_payment_status,get_payment_credential,
                               get_vendor_payment_credential,PaypalButton,paypal_order_create,paypal_order_update,paypal_payment_capture,paypal_order_address,delete_draft_orders,
                               general_checkout_page,PayuMoney)
from django.conf.urls import include, url
from django.contrib import admin
from facetednav.viewsets import (get_facetednav, search_products,vendor_search_products)
from myutils.viewsets import (request_otp, request_resend_otp,
                              request_verify_otp, resest_password_request_otp, reset_password_request_resend_otp)
from rest_framework.authtoken.views import obtain_auth_token

admin.autodiscover()


urlpatterns = [
    # *******
    url(r'^token/$', obtain_auth_token, name='api-token'),
    # url(r'^userprofile/(?P<pk>.*)/vendor/$' , vendor_list_by_profile , name='userprofile-vendor-list'),
    url(r'^userprofile/address/$', get_userprofile_address, name='api-userprofile-address'),
    url(r'^userprofile/$', RetrieveUserProfileView.as_view(), name='userprofile-detail'),

    # url(r'^userprofile/(?P<pk>.*)/$' , RetrieveUserProfileView.as_view() , name='userprofile-detail'),
    url(r'^city_detail/(?P<pk>.*)/$', RetrieveCityView.as_view(), name='city-detail'),
    url(r'^city/$', CityList.as_view(), name='api-city-list'),

    url(r'^landing_page/menu/$', landing_page_menu, name='landing-page-menu'),
    url(r'^landing_page/catalog/search/$', landing_page_search, name='landing-page-search'),
    url(r'^landing_page/catalog/$', landing_page_catalog, name='landing-page-catalog'),
    url(r'^landing_page/$', landing_page, name='landing-page'),


    # url(r'^landing_page/category/(?P<cat_id>.*)/catalog/$' , landing_page_category_catalog , name='landing-page-category-catalog'),
    # url(r'^vendor/(?P<pk>.*)/facetednav/$', get_facetednav_by_vendor, name='api-faceted-nav-vendor'),
    # url(r'^vendor/(?P<pk>.*)/catalog/search/$', vendor_catalog_search, name='vendor-catalog-search'),
    # url(r'^vendor/(?P<pk>.*)/catalog/$', vendor_catalog, name='vendor-catalog'),
    # url(r'^vendor/(?P<pk>.*)/menu/$', vendor_menu, name='vendor-menu'),
    # url(r'^vendor/(?P<pk>.*)/shop_by_cat/$', vendor_menu_shop_by_cat, name='vendor-menu-shop-by-cat'),
    # url(r'^vendor/(?P<pk>.*)/shop_by_brand/$', vendor_menu_shop_by_brand, name='vendor-menu-shop-by-brand'),
    # url(r'^vendor/(?P<pk>.*)/profile/$', vendor_profile, name='vendor-profile'),
    url(r'^vendor_detail/(?P<pk>.*)/$', RetrieveVendorView.as_view(), name='vendor-detail'),

    url(r'^brand_detail/(?P<pk>.*)/$', RetrieveBrandView.as_view(), name='brand-detail'),

    # url(r'^orderreturn/(?P<pk>.*)/$', RetrieveOrderReturnView.as_view(), name='orderreturn-detail'),
    # url(r'^taxclass/(?P<pk>.*)/$', RetrieveTaxclassView.as_view(), name='taxclass-detail'),

    url(r'^category_detail/(?P<pk>.*)/$', RetrieveCategoryView.as_view(), name='category-detail'),
    url(r'^product/(?P<pk>.*)/$', RetrieveProductView.as_view(), name='product-detail'),
    url(r'^vendorproduct/(?P<pk>.*)/add_review/$', add_review, name='api-add-review'),
    # url(r'^vendorproduct/(?P<pk>.*)/$', RetrieveVendorProductView.as_view(), name='vendorproduct-detail'),))

    url(r'^state/$', StateProvinceList.as_view(), name='api-state-list'),
    url(r'^state/(?P<pk>.*)/$', RetrieveStateProvinceView.as_view(), name='stateprovince-detail'),

    # url(r'^user_preferred_vendor/' , UserPreferredVendorList.as_view() , name='api-userpref-vendor-list'),
    # url(r'^vendor_catalog/(?P<vendor_slug>.*)/$' , as_view() , name='api-vendor-catalog'),

    # url(r'^', include(router.urls)),


    url(r'^deliveryoption/(?P<pk>.*)/$', RetrieveDeliveryOptionView.as_view(), name='deliveryoption-detail'),
    url(r'^entrytax/(?P<pk>.*)/$', RetrieveEntryTaxView.as_view(), name='entrytax-detail'),
    url(r'^Coupon/(?P<pk>.*)/$', RetrieveCouponView.as_view(), name='coupon-detail'),

    url(r'^facetednav/$', get_facetednav, name='api-faceted-nav'),
    url(r'^catalog/', get_catalog, name='api-catalog'),
    url(r'^landingpage/catalog/', get_all_catalog, name='api-landingpage-catalog'),

    # msg91 otp request api's
    url(r'^signup/request/otp/$', request_otp, name='api-signup-request-otp'),
    url(r'^signup/retry/otp/$', request_resend_otp, name='api-signup-retry-otp'),
    url(r'^signup/verify/otp/$', request_verify_otp, name='api-signup-verify-otp'),

    url(r'^reset_pass/request/otp/$', resest_password_request_otp, name='api-reset-passwod-request-otp'),
    url(r'^reset_pass/retry/otp/$', reset_password_request_resend_otp, name='api-reset-passwod-retry-otp'),

    url(r'^deliveryoption/$', get_delivery_options, name='api-deliveryoption-list'),
    url(r'^paymentmethod/$', get_payment_methods, name='api-paymentmethod-list'),

    url(r'^zipcode/(?P<zipcode>.*)/$', get_zipcode_info, name='api-zipcode-details'),

    # url(r'^dental_lab/', include('dental_labs.apis')),
    url(r'^dashboard/', include('dashboard.apis')),
    url(r'^admin/dashboard/', include('admin_dashboard.admin_apis')),
    url(r'^executive/', include('executive.apis')),

    # new apis ------------------------------------------
    url(r'^userprofile/myaccount/$', my_account, name='api-myaccount'),
    url(r'^userprofile/register/$', user_profile_register, name='api-register'),

    url(r'^password_reset/$', reset_password_request_token.as_view(), name="reset-password-request"),

    url(r'^offers/', get_homepage, name='api-homepage'),
    url(r'^order_return/(?P<order_id>.*)/$', order_return, name='order_return'),
    url(r'^order_cancel/(?P<order_id>.*)/$', order_cancel, name='api-order_cancel'),
    url(r'^orderthankingyou/', orderthankingyou, name='api-orderthankingyou'),
    url(r'^shopbybrand/', shopbybrand, name='api-shopbybrand'),
    url(r'^autocomplete/$', auto_complete, {}, 'search_autocomplete'),
    url(r'^autocomplete/(?P<vendor_slug>.*)/$', vendor_auto_complete, {}, 'vendor_search_autocomplete'),
    url(r'^vendorproduct/(?P<pk>.*)/$', product_detail_page, name='vendorproduct-detail'),
    url(r'^city/(?P<pk>.*)/vendor/$', vendor_list_by_city, name='city-vendor-list'),
    url(r'^user/address/(?P<address_type>[-\w]+)/$', get_user_address, name='api-user-address'),
    url(r'^user/address/(?P<pk>.*)/update/$', Edit_delete_user_address, name='api-edit-delete-user-address'),
    url(r'^category_list/$', category_list, name='category_list'),
    url(r'^brand_list/$', brand_list, name='brand_list'),
    url(r'^vendor_list/$', vendor_list, name='vendor_list'),
    url(r'^wishlist/$', wish_list, name='wish_list'),
    url(r'^wishlist/(?P<pk>.*)/$', wishlist_detail, name='wishlist_detail'),
    url(r'^category_list/(?P<vendor_slug>.*)/$', category_list_by_vendor, name='category_list_by_vendor'),
    url(r'^brand_list/(?P<vendor_slug>.*)/$', brand_list_by_vendor, name='brand_list_by_vendor'),

    url(r'^cart/$', create_cart, name='api-create-user-cart'),
    url(r'^add/cart/$', add_to_cart_api, name='api-cart-user-cart'),
    url(r'^cart/(?P<cart_id>.*)/$', get_cart_items, name='api-user-cart-list'),
    # url(r'^cart_list/(?P<cart_id>.*)/$', get_cart_list, name='api-user-cart'),
    # url(r'^cart/(?P<cart_id>.*)/apply_coupon/$', apply_coupon_to_cart, name='api-user-cart-apply-coupon'),
    # url(r'^cart/(?P<cart_id>.*)/update/$', update_cart, name='api-user-cart-update'),
    # url(r'^cart/(?P<pk>.*)/$', delete_cartitem, name='api-cart-list'),
    url(r'^buy_now/$', buy_now, name='api-create-user-buy-now'),
    url(r'^replace_cart_item/$', replace_cart_item, name='api-replace-cart-item-qty'),

    url(r'^helpcenter/$', help_center, name='help-center'),
    url(r'^order/(?P<pk>.*)/$', get_order, name='order-detail'),
    url(r'^company/$', get_company_details, name='api-get-company'),

    url(r'^checkout/(?P<cart_id>.*)/$', get_checkout_info, name='api-get-checkout-info'),
    url(r'^gen-checkout/$', general_checkout_page, name='api-gen-checkout-page'),

    # url(r'^checkout/validate_shipping_billing_info/$', validate_shipping_billing_info,name='api-validate-shipping-billing-info'),
    # url(r'^checkout/total/$', get_order_total, name='api-get-order-total'),
    url(r'^order/$', create_order, name='api-create-user-order'),
    url(r'^checkout/update_order_payment_status/(?P<order_id>.*)/$', update_order_payment_status,
        name='api-update-order-payment-status'),
    
    url(r'^category/(?P<pk>.*)/catalog/$', landing_page_category_catalog, name='landing-page-category-catalog'),
    url(r'^vendor/(?P<pk>.*)/catalog/$', landing_page_vendor_catalog, name='landing-page-vendor-catalog'),
    url(r'^brand/(?P<pk>.*)/catalog/$', landing_page_brand_catalog, name='landing-page-brand-catalog'),
    
    url(r'^catalog_new/$', landing_page_catalog_new, name='landing-page-catalog-new'),

    url(r'^category/(?P<pk>.*)/offers/$', landing_page_category_rows, name='landing-page-category-rows'),
    url(r'^vendor/(?P<pk>.*)/offers/$', landing_page_vendor_rows, name='landing-page-vendor-rows'),
    url(r'^brand/(?P<pk>.*)/offers/$', landing_page_brand_rows, name='landing-page-brand-rows'),

    url(r'^search/$', search_products, name='api-search-products'),
    url(r'^search/(?P<vendor_slug>.*)/$', vendor_search_products, name='api-vendor_search_products'),
    url(r'^currency/$', get_currency, name='api-currency-symbol'),
    url(r'^update_user/(?P<pk>.*)/$', update_user, name='update_user'),
    url(r'^changepasswordview/$',  ChangePasswordView.as_view(), name='ChangePasswordView'),
    url(r'^user_mobile_update/(?P<pk>.*)/$',  user_mobile_update, name='user_mobile_update'),
    url(r'^update_user_email/(?P<pk>.*)/$',  update_user_email, name='update_user_email'),
    url(r'^reward_points_api/$',  reward_points_api.as_view(), name='reward_points_api'),
    url(r'^help_topic_list/$',  help_topic_list, name='help_topic_list'),
    url(r'^faqs_list/$',  faqs_list, name='faqs_list-api'),
    url(r'^newuserprofile/register/$', new_user_profile_register, name='api-new-register'),
    url(r'^user_list/$',  user_list, name='user_list'),
    url(r'^new_order_cancel/(?P<order_id>.*)/$', new_order_cancel, name='api-new_order_cancel'),
    url(r'^order_cancel_item/(?P<order_id>.*)/(?P<item_id>.*)/$', order_item_cancel, name='api-order_item_cancel'),
    url(r'^pg_credential/(?P<pg_method>.*)/$', get_payment_credential, name='api-get_payment_credential'),
    url(r'^pg_vendor_credential/(?P<pg_method>.*)/(?P<vendor_id>.*)/$', get_vendor_payment_credential, name='api-get_vendor_payment_credential'),
    url(r'^paypal/order/$', paypal_order_create, name='api-create-paypal-order'),
    url(r'^paypal/button/$', PaypalButton.as_view(), name='api-get_paypal_buttons'),
    url(r'^paypal/order/update/$', paypal_order_update, name='api-update-paypal-order'),
    url(r'^paypal/order/confirm/$', paypal_payment_capture, name='api_paypal_payment_capture'),
    url(r'^paypal/address/$', paypal_order_address, name='api_paypal_order_address'),
    url(r'^order/delete/$', delete_draft_orders, name='api_delete_draft_order'),
    url(r'^payment/payumoney/$', PayuMoney.as_view(), name='api-get_payumoney'),

    url(r'^service_zipcode_api/$', service_zipcode_api, name='service_zipcode-api'),
    url(r'^flatpages/$', get_flatpages_data, name='flatpages-api'),



    url(r'^order_return_new/(?P<order_id>.*)/$', order_return_ck, name='order_return_ck'),
    #url(r'^order_item_return/(?P<order_id>.*)/(?P<item_id>.*)/$', order_item_return_ck, name='order_item_return_ck'),
    url(r'^order_item_return/(?P<order_id>.*)/(?P<item_id>.*)/$', OrderReturnItemView.as_view(), name='api_order_item_return'),

    url(r'^move_to_wishlist/$', move_to_wishlist, name='api-move-to-wishlist'),
    url(r'^basket_detail/$', basket_detail, name='basket_detail'),
    url(r'^basket_add/(?P<package_id>.*)/$', basket_add, name='basket_add'),
    url(r'^subscription_add/$', subscription_add, name='subscription_add'),
    url(r'^drop_down_list/$', drop_down_list, name='drop_down_list'),

    # url(r'^realated_similar_product/(?P<pk>.*)/$', realated_similar_product, name='realated_similar_product'),


    # url(r'^UserProfileChangeAPIView/(?P<username>[\w-]+)/$',  UserProfileChangeAPIView.as_view(), name='UserProfileChangeAPIView'),

    # url(r', name='api-search-products'),
    # url(r'^vendor/(?P<pk>.*)/facetednav/$', get_facetednav_by_vendor, name='api-faceted-nav-vendor'),
    # url(r'^brand/(?P<pk>.*)/facetednav/$', get_facetednav_by_brand, name='api-faceted-nav-brand'),
    # url(r'^category/(?P<pk>.*)/facetednav/$', get_facetednav_by_category, name='api-faceted-nav-category'),




]


# url: '/api/admin/dashboard/auth/login/',
# url: '/api/userprofile/register/',
# url: '/api/password_reset/',
# url: '/api/homepage/',----done
# url: '/api/userprofile/myaccount/',
# url:`/dashboard/invoice/pdf/${orderId}`,-----done
# url: `/api/order/${orderId}/`,
# url: '/api/state/',
# url: `/api/state/${iso}/`,
# url: `/api/vendorproduct/${productId}/`,
# url: '/api/category_list/',
# url: `/api/category/${categoryID}/catalog/`,-----done
# url: '/api/brand_list/',
# url: '/api/shopbybrand/',------done
# url: `/api/brand/${brandID}/catalog/`,
# url: `/api/brand/${brandID}/catalog/`,------done
# url: '/api/user/address/all/',
# url: `/api/user/address/all/`,------repeted
# url: `/api/user/address/${adrId}/update/`,
# url: `/api/user/address/${adrId}/update/`,------repeted
# url: `/api/user/address/${adrId}/update/`,------repeted
# url: `/api/user/address/${adrId}/update/`,------repeted
# url: `/api/user/address/${addressType}/`,
# url: '/api/userprofile/address/',
# url: '/api/cart_list/',
# url: '/api/cart_list/',
# url: `/api/cart/`,
# url: `/api/cart/${cartId}/update/`,
# url: `/api/cart/${pk}/`,
# url: `/api/vendor/${vendorId}/catalog/?page=${page}`,------done
# url: `/api/vendor/${vendorId}/catalog/`,------error
# url: `/api/vendor/${vendorId}/catalog/?page=${page}`,------repeted
# url: `/api/buy_now/`,
# url: `/api/checkout/get_checkout_info/${cartId}/`,
# url: `/api/checkout/get_checkout_info/${cartId}/`,
# url: `/api/checkout/get_order_total/${cartId}/`,
# url: `/api/order/`,
# url: `/api/orderthankingyou/`,------error
# url:`/api/vendor/${id}/facetednav/`,
# url:`/api/brand/${id}/facetednav/`,
# url:`/api/category/${id}/facetednav/`,
# url)=>({
# url:`/api${filter_url}`,
# url)=>({
# url:`${filter_url}`,
# url)=>({
# url:`/api${search_facet_url}`,
# url)=>({
# url:`${search_facet_url}`,
# url: api/update_user/
# url: api/ChangePasswordView
# url: api/user_mobile_update/${id}/
# url: api/update_user_email/${id}/
# url: api/reward_points_api/
# url: api/newuserprofile/register/
# url: api/user_list/
# url: api/new_order_cancel/${id}/