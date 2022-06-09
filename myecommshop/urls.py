from accounts.views import (about_us, faq, privacy_policy,
                            privacy_policy_mobile_app, terms_and_conditions)
from ajax_select import urls as ajax_select_urls
from catalog.views import page_detail, shop_by_brand, shop_by_vendor
from django.conf import settings
from django.conf.urls import include, url
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path
from django.views.generic import TemplateView
from myecommshop.views import error_404, error_500
from myutils.views import (create_vendoradmin_group, export_products,
                           import_categories, import_country_states,
                           import_hsn_codes, import_inventory, import_products,
                           import_vendor_price, stream_robots_txt,
                           stream_site_map_xml)


from django.contrib.flatpages import views


admin.autodiscover()

# from myecommshop.settings import STATIC_ROOT

# from myecommshop import catalog
# from myutils.import_csv import import_categories, import_products , import_inventory


# router.register(TotalSalesForTodayWidget, 'todays_sales_widget')
# router.register(ThisMonthsSalesWidget, 'this_months_sales_widget')

# Routers provide an easy way of automatically determining the URL conf.
# router = routers.DefaultRouter()
# router.register(r'users', UserViewSet)
# router.register(r'city', CityViewSet)
# router.register(r'state', StateProvinceViewSet)

# schema_view = get_swagger_view(title='API')

urlpatterns = [

    url(r'^ajax_select/', include(ajax_select_urls)),

    # REST APIS
    url(r'^api/', include('myecommshop.apis')),
    url(r'^api-auth/', include('rest_framework.urls', namespace='rest_framework')),

    # url(r'^rest-auth/', include('rest_auth.urls')),
    # url(r'^rest-auth/', include('djoser.urls')),
    url(r'^rest-auth/', include('djoser.urls.authtoken')),

    url(r'^tinymce/', include('tinymce.urls')),

    url(r'^page/(?P<slug>.*)/$', page_detail, name='page_url'),
    # homepage

    url(r'^', include('catalog.urls')),
    url(r'^cart/', include('cart.urls')),
    url(r'^shop_by_brand/', shop_by_brand, name='shop_by_brand'),
    url(r'^shop_by_vendor/', shop_by_vendor, name='shop_by_vendor'),
    url(r'^wishlist/', include('wishlist.urls')),
    url(r'^checkout/', include('checkout.urls')),

    url(r'^accounts/', include('accounts.urls')),
    url(r'^accounts/', include('django.contrib.auth.urls')),
    url(r'^search/', include('search.urls')),
    url(r'^support/', include('support.urls')),
    url(r'^facetednav/', include('facetednav.urls')),

    url(r'^dashboard/', include('dashboard.urls')),
    url(r'^dashboard/', include('mascat.urls')),

    url(r'^import_categories/', import_categories),
    url(r'^import_products/', import_products),
    url(r'^import_hsn_codes/', import_hsn_codes),
    url(r'^import_inventory/', import_inventory),
    url(r'^import_country_states/', import_country_states),
    url(r'^import_vendor_price/', import_vendor_price),

    url(r'^export_products/', export_products),
    # url(r'^export_products_vendor/(?P<vendor_slug>.*)/$', export_products_vendor),

    url(r'^create_vendoradmin_group/', create_vendoradmin_group),

    url(r'^about_us/$', about_us, {}, 'about_us'),
    url(r'^terms_and_conditions/$', terms_and_conditions, {}, 'terms_and_conditions'),
    url(r'^faq/$', faq, {}, 'faq'),
    url(r'^privacy_policy/$', privacy_policy, {}, 'privacy_policy'),
    url(r'^privacy_policy/mobile_app/$', privacy_policy_mobile_app, {}, 'privacy_policy_mobile_appp'),


    # url(r'^your_uploads/', include('multiuploader.urls')),

    url(r'^weblog/', include('zinnia.urls')),
    url(r'^comments/', include('django_comments.urls')),

    url(r'^admin/dashboard/', include('admin_dashboard.urls')),

    url(r'^executive/', include('executive.urls')),

    path('admin/', admin.site.urls),

    url(r'^d/', include('myutils.urls')),

    # url(r'^docs/$', schema_view),
    # url(r'^docs/', include('rest_framework_docs.urls')),

    url(r'^robots.txt$', stream_robots_txt, name="robots_file"),
    url(r'^sitemap.xml$', stream_site_map_xml),


    # url(r'^pages/', include('django.contrib.flatpages.urls')),

    url(r'about-us/', views.flatpage, {'url': '/about-us/'}, name='about-us'),
    url(r'contact-us/', views.flatpage, {'url': '/contact-us/'}, name='contact-us'),
    url(r'privacy-policy/', views.flatpage, {'url': '/privacy-policy/'}, name='privacy-policy'),
    url(r'terms-and-cond/', views.flatpage, {'url': '/terms-and-cond/'}, name='terms-and-cond'),
    url(r'faqs/', views.flatpage, {'url': '/faqs/'}, name='faqs'),
    url(r'^customercredit/', include('customercredit.urls')),



]

urlpatterns = urlpatterns + static(settings.STATIC_URL, document_root=settings.STATIC_ROOT) \
    + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

if settings.DEBUG:
    import debug_toolbar

    urlpatterns = [
        url(r'^__debug__/', include(debug_toolbar.urls)),
    ] + urlpatterns

# Captcha based urls
urlpatterns += [
    url(r'^captcha/', include('captcha.urls')),
]

urlpatterns += [
    url(r'^', TemplateView.as_view(template_name="index.html")),
]

# from myecommshop.views import Handler500, Handler404
# handler500 = Handler500.as_error_view()
# handler404 = Handler404.as_error_view()


handler500 = error_500
handler404 = error_404

if settings.ECOMM_COUNTRY == 'UK':
    admin.site.site_header = "CloudKart360 site administration"
    admin.site.site_title = "CloudKart360 site administration"
    admin.site.index_title = "CloudKart360 site administration"
else:
    admin.site.site_header = "%s Site Administration" %settings.SITE_NAME
    admin.site.site_title = "%s Site Administration" %settings.SITE_NAME
    admin.site.index_title = "%s Site Administration" %settings.SITE_NAME

admin.site.index_template = "admin/custom_index.html"
