from django.conf.urls import include, url

from . import views

urlpatterns = [
    url(r'^catalog_setup/$', views.dashboard_catalog_setup, {}, 'dashboard_catalog_setup'),
    url(r'^catalog_setup/category/add/$', views.add_category, {}, 'dashboard_catalog_setup_add_category'),
    url(r'^catalog_setup/category/(?P<pk>\d+)/$', views.edit_category, {}, 'dashboard_catalog_setup_edit_category'),
    url(r'^catalog_setup/category/(?P<pk>\d+)/delete/$', views.delete_category, {}, 'dashboard_catalog_setup_delete_category'),

 	url(r'^catalog_setup/taxclass/$', views.dashboard_catalog_setup_taxclass, {}, 'dashboard_catalog_setup_taxclass'),
    url(r'^catalog_setup/taxclass/add/$', views.add_taxclass, {}, 'dashboard_catalog_setup_add_taxclass'),
    url(r'^catalog_setup/taxclass/(?P<pk>\d+)/$', views.edit_taxclass, {}, 'dashboard_catalog_setup_edit_taxclass'),
    url(r'^catalog_setup/taxclass/(?P<pk>\d+)/delete/$', views.delete_taxclass, {}, 'dashboard_catalog_setup_delete_taxclass'),


 	url(r'^catalog_setup/attributeoption/$', views.dashboard_catalog_setup_attributeoption, {}, 'dashboard_catalog_setup_attributeoption'),
    url(r'^catalog_setup/attributeoption/add/$', views.add_attributeoption, {}, 'dashboard_catalog_setup_add_attributeoption'),
    url(r'^catalog_setup/attributeoption/(?P<pk>\d+)/$', views.edit_attributeoption, {}, 'dashboard_catalog_setup_edit_attributeoption'),
    url(r'^catalog_setup/attributeoption/(?P<pk>\d+)/delete/$', views.delete_attributeoption, {}, 'dashboard_catalog_setup_delete_attributeoption'),


 	url(r'^catalog_setup/brand/$', views.dashboard_catalog_setup_brand, {}, 'dashboard_catalog_setup_brand'),
    url(r'^catalog_setup/brand/add/$', views.add_brand, {}, 'dashboard_catalog_setup_add_brand'),
    url(r'^catalog_setup/brand/(?P<pk>\d+)/$', views.edit_brand, {}, 'dashboard_catalog_setup_edit_brand'),
    url(r'^catalog_setup/brand/(?P<pk>\d+)/delete/$', views.delete_brand, {}, 'dashboard_catalog_setup_delete_brand'),

 	url(r'^catalog_setup/hsncode/$', views.dashboard_catalog_setup_hsncode, {}, 'dashboard_catalog_setup_hsncode'),
    url(r'^catalog_setup/hsncode/add/$', views.add_hsncode, {}, 'dashboard_catalog_setup_add_hsncode'),
    url(r'^catalog_setup/hsncode/(?P<pk>\d+)/$', views.edit_hsncode, {}, 'dashboard_catalog_setup_edit_hsncode'),
    url(r'^catalog_setup/hsncode/(?P<pk>\d+)/delete/$', views.delete_hsncode, {}, 'dashboard_catalog_setup_delete_hsncode'),

 	url(r'^catalog_setup/product/$', views.dashboard_catalog_setup_product, {}, 'dashboard_catalog_setup_product'),
    url(r'^catalog_setup/product/add/$', views.add_product, {}, 'dashboard_catalog_setup_add_product'),
    url(r'^catalog_setup/product/(?P<pk>\d+)/$', views.edit_product, {}, 'dashboard_catalog_setup_edit_product'),
    url(r'^catalog_setup/product/(?P<pk>\d+)/delete/$', views.delete_product, {}, 'dashboard_catalog_setup_delete_product'),

    url(r'^catalog_setup/category_template/$', views.super_admin_dashboard_category_download_csvfile, {}, 'super_admin_dashboard_category_download_csvfile'),
    url(r'^catalog_setup/hsncode_template/$', views.super_admin_dashboard_hsncode_download_csvfile, {}, 'super_admin_dashboard_hsncode_download_csvfile'),
    url(r'^catalog_setup/brand_template/$', views.super_admin_dashboard_brand_download_csvfile, {}, 'super_admin_dashboard_brand_download_csvfile'),
    url(r'^catalog_setup/product_template/$', views.super_admin_dashboard_product_download_csvfile, {}, 'super_admin_dashboard_product_download_csvfile'),
]