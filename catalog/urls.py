from django.conf.urls import include, url

from catalog.views import zipcode_availability, get_reorder_modal, load_carousel_products
from .catalog_autocomplete_helpers import VendorProductAutocomplete, ProductAutocomplete, UserProfileAutocomplete, \
    UserAutocomplete

from . import views, views_extra, page_design_views

# urlpatterns = patterns('catalog.views',
urlpatterns = [

    # main landing page *************
    url(r'^$', views.index3, {'template_name': 'landing_page3.html'}, 'new_home'),
   
   
    # new urls ********************************
    # url(r'^browse/category/(?P<category_slug>[-\w]+)/$', views.browse_site_category_land, {
    #     'template_name': 'catalog/browse_site_category_land.html'}, 'browse_site_category_catalog_land'),

    # url(r'^browse/category/(?P<category_slug>[-\w]+)/brand/(?P<brand_slug>[-\w]+)/browse/$', views.browse_products, {
    #     'template_name': 'catalog/browse.html'}, 'browse_site_category_brand_catalog'),

    # url(r'^browse/brand/(?P<brand_slug>[-\w]+)/$', views.browse_site_brand_land, {
    #     'template_name': 'catalog/browse_site_brand_land.html'}, 'browse_site_brand_catalog_land'),

    # new urls ********************************

    # vendor agnostic browse layer ****************
    url(r'^browse/$', views.browse_products, {
        'template_name': 'catalog/browse.html'}, 'browse_site_catalog'),
    url(r'^browse/category/(?P<category_slug>[-\w]+)/browse/$', views.browse_products, {
        'template_name': 'catalog/browse.html'}, 'browse_site_category_catalog'),

    url(r'^browse/category/(?P<category_slug>[-\w]+)/brand/(?P<brand_slug>[-\w]+)/$', views.browse_products, {
        'template_name': 'catalog/browse.html'}, 'browse_site_category_brand_catalog'),
    url(r'^browse/brand/(?P<brand_slug>[-\w]+)/browse/$', views.browse_products, {
        'template_name': 'catalog/browse.html'}, 'browse_site_brand_catalog'),

    # url(r'^browse/category/(?P<category_slug>[-\w]+)/$', views.browse_products, {
    #     'template_name': 'catalog/browse.html'}, 'seo_browse_site_catalog_category'),
    # url(r'^browse/brand/(?P<brand_slug>[-\w]+)/$', views.browse_products, {
    #     'template_name': 'catalog/browse.html'}, 'seo_browse_site_catalog_brand'),

    #not used
    url(r'^pref_vendors/$', views.show_site_faceted_nav, {
        'template_name': 'catalog/site_faceted_nav_partial.html'}, 'partial_catalog'),
    url(r'^pref_vendors/category/(?P<category_slug>[-\w]+)/$', views.show_site_faceted_nav, {
        'template_name': 'catalog/site_faceted_nav_partial.html'}, 'partial_category_catalog'),

    url(r'^pref_vendors/brand/(?P<brand_slug>[-\w]+)/$', views.show_site_faceted_nav, {
        'template_name': 'catalog/site_faceted_nav_partial.html'}, 'partial_brand_catalog'),

    url(r'^pref_vendors/category/(?P<category_slug>[-\w]+)/brand/(?P<brand_slug>[-\w]+)/$', views.show_site_faceted_nav,
        {'template_name': 'catalog/site_faceted_nav_partial.html'}, 'partial_category_brand_catalog'),

    # vendor specific browse layer *****************************
    # url(r'^vendor/(?P<vendor_slug>[-\w]+)/$', views.show_vendor_catalog, {}, 'vendor_catalog'),)
   
    #not used
    # url(r'^vendor/(?P<vendor_slug>[-\w]+)/category/(?P<category_slug>[-\w]+)/$', views.show_vendor_catalog,
    #     {}, 'vendor_category_catalog'),
    # url(r'^vendor/(?P<vendor_slug>[-\w]+)/category/(?P<category_slug>[-\w]+)/brand/(?P<brand_slug>[-\w]+)/$',
    #     views.show_vendor_catalog,
    #     {}, 'vendor_category_brand_catalog'),
    # url(r'^vendor/(?P<vendor_slug>[-\w]+)/brand/(?P<brand_slug>[-\w]+)/$', views.show_vendor_catalog,
    #     {}, 'vendor_brand_catalog'),

    # new urls *********************************
    # url(r'^vendor/(?P<vendor_slug>[-\w]+)/browse/$', views.browse_vendor_catalog,
    #     {}, 'browse_vendor_catalog'),
    url(r'^vendor/(?P<vendor_slug>[-\w]+)/browse/category/(?P<category_slug>[-\w]+)/$',
        views.browse_vendor_catalog_category_land,
        {}, 'browse_vendor_category_catalog_land'),
    # url(r'^vendor/(?P<vendor_slug>[-\w]+)/browse/category/(?P<category_slug>[-\w]+)/brand/(?P<brand_slug>[-\w]+)/$',
    #     views.browse_vendor_catalog,
    #     {}, 'browse_vendor_category_brand_catalog'),
    url(r'^vendor/(?P<vendor_slug>[-\w]+)/browse/brand/(?P<brand_slug>[-\w]+)/$',
        views.browse_vendor_catalog_brand_land,
        {}, 'browse_vendor_brand_catalog_land'),

    # # *******************
    url(r'^vendor/(?P<vendor_slug>[-\w]+)/browse/category/(?P<category_slug>[-\w]+)/browse/$',
        views.browse_vendor_catalog,
        {}, 'browse_vendor_category_catalog'),

    # url(r'^vendor/(?P<vendor_slug>[-\w]+)/browse/brand/(?P<brand_slug>[-\w]+)/browse/$', views.browse_vendor_catalog,
    #     {}, 'browse_vendor_brand_catalog'),

    # new urls *********************************

    url(r'^site_partial_products/$', views.fetch_site_paged_products,
        {'template_name': 'catalog/paged_products.html'}, 'site_partial_products'),
    url(r'^site_partial_products/category/(?P<category_slug>[-\w]+)/$', views.fetch_site_paged_products,
        {'template_name': 'catalog/paged_products.html'}, 'site_partial_products_cat'),
    url(r'^site_partial_products/category/(?P<category_slug>[-\w]+)/brand/(?P<brand_slug>[-\w]+)/$',
        views.fetch_site_paged_products,
        {'template_name': 'catalog/paged_products.html'}, 'site_partial_products_cat_brand'),
    url(r'^site_partial_products/brand/(?P<brand_slug>[-\w]+)/$', views.fetch_site_paged_products,
        {'template_name': 'catalog/paged_products.html'}, 'site_partial_products_brand'),

    url(r'^vendor_partial_products/(?P<vendor_slug>[-\w]+)/$', views.fetch_vendor_paged_products,
        {'template_name': 'catalog/paged_products.html'}, 'vendor_partial_products'),

    url(r'^vendor_partial_products/(?P<vendor_slug>[-\w]+)/category/(?P<category_slug>[-\w]+)/$',
        views.fetch_vendor_paged_products,
        {'template_name': 'catalog/paged_products.html'}, 'vendor_partial_products_cat'),
    url(r'^vendor_partial_products/(?P<vendor_slug>[-\w]+)/category/(?P<category_slug>[-\w]+)/brand/(?P<brand_slug>[-\w]+)/$',
        views.fetch_vendor_paged_products,{'template_name': 'catalog/paged_products.html'}, 'vendor_partial_products_cat_brand'),
    url(r'^vendor_partial_products/(?P<vendor_slug>[-\w]+)/brand/(?P<brand_slug>[-\w]+)/$',
        views.fetch_vendor_paged_products,
        {'template_name': 'catalog/paged_products.html'}, 'vendor_partial_products_brand'),

    # url(r'^vendor_partial/(?P<vendor_slug>[-\w]+)/$', views.show_vendor_faceted_nav,
    #     {'template_name': 'catalog/faceted_nav_partial.html'}, 'vendor_partial_catalog'),
    # url(r'^vendor_partial/(?P<vendor_slug>[-\w]+)/category/(?P<category_slug>[-\w]+)/$', views.show_vendor_faceted_nav,
    #     {'template_name': 'catalog/faceted_nav_partial.html'}, 'vendor_partial_category_catalog'),
    # url(r'^vendor_partial/(?P<vendor_slug>[-\w]+)/category/(?P<category_slug>[-\w]+)/brand/(?P<brand_slug>[-\w]+)/$',
    #     views.show_vendor_faceted_nav,
    #     {'template_name': 'catalog/faceted_nav_partial.html'}, 'vendor_partial_category_brand_catalog'),
    # url(r'^vendor_partial/(?P<vendor_slug>[-\w]+)/brand/(?P<brand_slug>[-\w]+)/$', views.show_vendor_faceted_nav,
    #     {'template_name': 'catalog/faceted_nav_partial.html'}, 'vendor_partial_brand_catalog'),

    # ?vendor_slug=<vendor_slug>
    url(r'^product/(?P<product_slug>[-\w]+)/$', views.show_product, {'template_name': 'catalog/product2.html'},
        'catalog_product'),
    # url(r'^vendor/(?P<vendor_slug>[-\w]+)/product/(?P<product_slug>[-\w]+)/$', views.show_product, {'template_name': 'catalog/product2.html'}, 'catalog_product'),)

    # Permanent Redirect 301 from old urls to New urls
    url(r'^vendor/(?P<vendor_slug>[-\w]+)/product/(?P<product_slug>[-\w]+)/$',
        views.product_old_url_to_new_url_redirect_301, ),

    url(r'^review/product/add/$', views.add_review),

    # zipcode validate and availability check
    url(r'^delivery/zipcode/$', zipcode_availability, {}, 'delivery_zipcode'),

    url(r'^reorder/model/$', get_reorder_modal, {'template_name': 'catalog/reorder_modal.html'}, 'get_reorder_modal'),

    # cart related ************
    url(r'^cart/product/add/$', views.add_to_cart),
    url(r'^cart/product/remove/$', views.remove_from_cart),

    # others ****************
    url(r'^image/upload$', views.image_upload),
    url(r'^slugify_names/$', views.slugify_names),

    url(r'^vendorproduct-autocomplete/$', VendorProductAutocomplete.as_view(), {}, 'vendorproduct-autocomplete'),
    url(r'^product-autocomplete/$', ProductAutocomplete.as_view(), {}, 'product-autocomplete'),
    url(r'^cust-autocomplete/$', UserProfileAutocomplete.as_view(), {}, 'cust-autocomplete'),
    url(r'^customer-autocomplete/$', UserAutocomplete.as_view(), {}, 'customer-autocomplete'),

    # url(r'^autocomplete/$', views_extra.autocomplete, {}, 'search_autocomplete'),
    url(r'^buy_now/$', views.buy_product_now,
        {}, 'buy_product_now'),
    url(r'^add_to_cart_thumbnail/$', views.add_to_cart_thumbnail,{}, name='add_to_cart_thumbnail'),


    url(r'^bia/add/product/cart/$', views.bia_add_to_cart, name='bia_add_to_cart'),
    # url(r'^show/vendors/$', views.snowflake_vendors, {'template_name': 'catalog/snowflake_vendors.html'},
    #     name='snowflake_vendors'),

    url(r'^page-config/$', page_design_views.page_config,
        {'template_name': 'catalog/superadmin_dashboard_page_config.html'}, 'page_config'),
    url(r'^home-page-config/$', page_design_views.home_page_config_list,
        {'template_name': 'catalog/homepage_config_object_form.html'}, 'home_page_config_list'),
    url(r'^other-page-config/(?P<page_type_slug>[-\w]+)/$', page_design_views.landing_page_config_list,
        {'template_name': 'catalog/landing_page_config_list.html'}, 'landing_page_config_list'),
    url(r'^other-page-config/(?P<page_type_slug>[-\w]+)/add$', page_design_views.create_landing_page_config,
        {'template_name': 'catalog/landing_page_config_object_form.html'}, 'create_landing_page_config'),
    url(r'^page-chunk/(?P<page_type_slug>[-\w]+)/(?P<page_id>[-\d]+)/$', page_design_views.page_chunk_list,
        {'template_name': 'catalog/page_chunk_list.html'}, 'page_chunk_list'),
    url(r'^page-chunk/(?P<page_type_slug>[-\w]+)/(?P<page_id>[-\d]+)/create/$', page_design_views.create_page_chunk,
        {'template_name': 'catalog/page_chunk_object_form.html'}, 'create_page_chunk'),
    url(r'^page-chunk/(?P<page_type_slug>[-\w]+)/(?P<page_id>[-\d]+)/(?P<pk>[-\d]+)/update/$',
        page_design_views.update_page_chunk, {'template_name': 'catalog/page_chunk_object_form.html'},
        'update_page_chunk'),
    # url(r'^page-chunk/(?P<page_type_slug>[-\w]+)/(?P<page_id>[-\d]+)/(?:(?P<instance_id>[1-9]+)/)?/create/$', page_design_views.create_page_chunk, {'template_name': 'catalog/page_chunk_object_form.html'}, 'create_page_chunk'),
    url(r'^page-chunk/(?P<page_type_slug>[-\w]+)/(?P<page_id>[-\d]+)/(?P<pk>[-\d]+)/detail/$',
        page_design_views.page_chunk_detail, {'template_name': 'catalog/page_chunk_detail.html'}, 'detail_page_chunk'),
    url(r'^page-chunk/(?P<page_type_slug>[-\w]+)/(?P<page_id>[-\d]+)/(?P<pk>[-\d]+)/delete/$',
        page_design_views.page_chunk_delete, {'template_name': 'catalog/page_chunk_delete.html'}, 'delete_page_chunk'),
   
    url(r'^row/(?P<page_type_slug>[-\w]+)/(?P<page_id>[-\d]+)/$', page_design_views.row_list,
        {'template_name': 'catalog/row_list.html'}, 'row_list'),
    url(r'^row/(?P<page_type_slug>[-\w]+)/(?P<page_id>[-\d]+)/create$', page_design_views.create_row,
        {'template_name': 'catalog/create_row_object_form.html'}, 'create_row'),
    url(r'^row/(?P<page_type_slug>[-\w]+)/(?P<page_id>[-\d]+)/(?P<row_id>[-\d]+)/add$',
        page_design_views.create_row_chunks, {'template_name': 'catalog/add_row_chunk_object_form.html'},
        'add_row_chunks'),
    url(r'^row/(?P<page_type_slug>[-\w]+)/(?P<page_id>[-\d]+)/detail/(?P<pk>[-\d]+)/$', page_design_views.row_detail,
        {'template_name': 'catalog/row_detail.html'}, 'detail_row'),
    url(r'^row/(?P<page_type_slug>[-\w]+)/(?P<page_id>[-\d]+)/update/(?P<pk>[-\d]+)/$', page_design_views.update_row,
        {'template_name': 'catalog/create_row_object_form.html'}, 'update_row'),
    url(r'^row/(?P<page_type_slug>[-\w]+)/(?P<page_id>[-\d]+)/(?P<pk>[-\d]+)/delete/$', page_design_views.row_delete,
        {'template_name': 'catalog/page_chunk_delete.html'}, 'delete_row'),
    
    url(r'^row/(?P<page_type_slug>[-\w]+)/(?P<page_id>[-\d]+)/(?P<row_id>[-\d]+)/update/(?P<pk>[-\d]+)/$',
        page_design_views.update_row_chunks, {'template_name': 'catalog/add_row_chunk_object_form.html'},
        'update_row_chunks'),
    url(r'^row/(?P<page_type_slug>[-\w]+)/(?P<page_id>[-\d]+)/(?P<row_id>[-\d]+)/delete/(?P<pk>[-\d]+)/$',
        page_design_views.delete_row_chunks, {'template_name': 'catalog/page_chunk_delete.html'}, 'delete_row_chunks'),

    url(r'^row/(?P<page_type_slug>[-\w]+)/(?P<page_id>[-\d]+)/detail/$', page_design_views.landing_page_config_detail,
        {'template_name': 'catalog/landing_page_detail.html'}, 'landing_page_detail'),
    url(r'^row/(?P<page_type_slug>[-\w]+)/(?P<page_id>[-\d]+)/delete/$', page_design_views.landing_page_config_delete,
        {'template_name': 'catalog/page_chunk_delete.html'}, 'landing_page_delete'),
    
    url(r'^ajax/brand_autocomplete/$', page_design_views.brand_autocomplete, name='ajax_brand_autocomplete'),
    url(r'^ajax/vendor_autocomplete/$', page_design_views.vendor_autocomplete, name='ajax_vendor_autocomplete'),
    url(r'^ajax/categ_autocomplete/$', page_design_views.categ_autocomplete, name='ajax_categ_autocomplete'),

    url(r'^ajax/city_autocomplete/$', views.city_autocomplete, name='ajax_city_autocomplete'),

    url(r'^base-page-config/(?P<page_type_slug>[-\w]+)/$', page_design_views.special_landing_page_config_list,
        {'template_name': 'catalog/special_landing_page_config_list.html'}, 'special_landing_page_config_list'),
    url(r'^base-page-config/(?P<page_type_slug>[-\w]+)/add$', page_design_views.create_special_landing_page_config,
        {'template_name': 'catalog/special_page_config_object_form.html'}, 'create_special_landing_page_config'),
    url(r'^base-page-config/(?P<page_type_slug>[-\w]+)/(?P<pk>[-\d]+)/update/$',
        page_design_views.update_special_landing_page_config,
        {'template_name': 'catalog/special_page_config_object_form.html'}, 'update_special_landing_page_config'),
    url(r'^base-page-config/(?P<page_type_slug>[-\w]+)/(?P<pk>[-\d]+)/delete/$',
        page_design_views.delete_special_landing_page_config, {'template_name': 'catalog/page_chunk_delete.html'},
        'delete_special_landing_page_config'),

    # Solr is fully implemented and for same path different views written solr based
    # make that urls simplify no need vendor or seller segregation
    # TODO need refactor for code
    url(r'^browse/category/(?P<category_slug>[-\w]+)/$', views.browse_category_landing, {
        'template_name': 'catalog/browse_site_category_land.html'}, 'browse_site_category_catalog_land'),

    url(r'^browse/brand/(?P<brand_slug>[-\w]+)/$', views.browse_brand_landing, {
        'template_name': 'catalog/browse_site_brand_land.html'}, 'browse_site_brand_catalog_land'),

    url(r'^vendor/(?P<vendor_slug>[-\w]+)/$', views.browse_vendor_landing, {
        'template_name': 'catalog/vendor2.html'}, 'vendor_catalog'),

    url(r'^search/$', views.search_products, {'template_name': 'search/search.html'}, 'search_products'),
    url(r'^search/(?P<vendor_slug>[-\w]+)/$', views.vendor_page_search_products, {'template_name': 'search/search.html'}, 'vendor_search_products'),
    url(r'^autosuggest/$', views.autocomplete, name='autocomplete_solr'),

    url(r'^ajax/products_carousel/$', load_carousel_products,
        {'template_name': 'catalog/widgets/row_featured_div_products.html'}, 'load_carousel_products'),

    url(r'^dashboard/google-merchant-center-products/search/$', views.superadmin_gmc_product_list,{'template_name': 'catalog/superadmin_dashboard_gmc_product_list.html'}, 'superadmin_gmc_product_list'),
    url(r'^dashboard/google-merchant-center-products/search/gmc-list$', views.gmc_list, name='gmc_list'),
    url(r'^dashboard/google-merchant-center-products/search/gmc-insert$', views.gmc_batch_insert, name='gmc_insert'),
    url(r'^dashboard/google-merchant-center-products/search/gmc_batch_select_product$', views.gmc_batch_select_product, name='gmc_batch_select_product'),
    url(r'^dashboard/google-merchant-center-products/search/superadmin_dashboard_gmcproduct_delete/(?P<id>[-\d]+)$', views.superadmin_dashboard_gmcproduct_delete, name='superadmin_dashboard_gmcproduct_delete'),
    url(r'^dashboard/google-merchant-center-products/search/superadmin_gmc_product_apply_cust_labels', views.superadmin_gmc_product_apply_cust_labels, name='superadmin_gmc_product_apply_cust_labels'),
    url(r'^shop_by_brand/(?P<vendor_slug>[-\w]+)/$', views.vendor_shop_by_brand, name='vendor_shop_by_brand'),

    url(r'^dashboard/basket_list', views.basket_list, name='basket_list'),




    url(r'^ajax/send_notify_vendor_stock/$', views.pro_notify_to_vendor, name='pro_notify_to_vendor'),
    url(r'^ajax/back_to_notified/$', views.back_to_notified, name='back_to_notified'),
    url(r'^ajax/service_zipcode/$', views.service_zipcode, name='service_zipcode'),
    url(r'^shop_by_brand/(?P<letter>[a-zA-Z0-9])/$', views.shop_by_brand_from_letter, name='shop_by_brand_from_letter'),
]
