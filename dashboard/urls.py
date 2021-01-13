from django.conf.urls import include, url

from . import views, order_edit_views, views1

from myutils.views import export_products,export_products_vendor

urlpatterns = [
    url(r'^(?P<vendor_slug>[\w-]+)/pending_order_list/$', views.pending_order_list, {'template_name': 'dashboard/pending_order_list.html'}, 'pending_order_list'),
    url(r'^pending_order_list/$', views.pending_order_list, {'template_name': 'dashboard/pending_order_list.html'}, 'pending_order_list_all'),
    url(r'^visible_to_vendor/(?P<order_id>[\d]+)/$', views.visile_to_vendor, {},  'visile_to_vendor'),
    url(r'^visible_to_vendor_slug/(?P<order_id>[\d]+)/(?P<vendor_slug>[\w-]+)/$', views.visile_to_vendor_slug, {},  'visile_to_vendor_slug'),


    url(r'^invoice/pdf/(?P<order_id>[\d]+)$', views.MyPDF.as_view(), {}, 'invoice_pdf'),

    url(r'^order/pdf/(?P<order_id>[\d]+)$', views.MyOrderPDF.as_view(), {}, 'order_pdf'),


    url(r'^(?P<vendor_slug>[\w-]+)/order/(?P<order_id>[\d]+)/order_detail/print/$', views.order_detail_print, {'template_name': 'dashboard/order_detail_print.html'}, 'admin_order_detail_print'),
    url(r'^(?P<vendor_slug>[\w-]+)/order/(?P<order_id>[\d]+)/order_detail/$', views.order_detail, {'template_name': 'dashboard/order_detail.html'}, 'admin_order_detail'),
    url(r'^(?P<vendor_slug>[\w-]+)/order/(?P<order_id>[\d]+)/update_courier_partner/$', views.update_courier_partner, {'template_name': 'dashboard/update_courier_partner.html'}, 'admin_update_courier_partner'),
    
    # url(r'^(?P<vendor_slug>[\w-]+)/order/(?P<order_id>[\d]+)/order_cancel_detail/$', views.order_cancel_detail, {'template_name': 'dashboard/order_cancel_detail.html'}, 'admin_order_cancel_detail'),
    
    url(r'^(?P<vendor_slug>[\w-]+)/order/(?P<order_id>[\d]+)/update_airway_bill_no/$', views.update_airway_bill_no, {'template_name': 'dashboard/update_airway_bill_no.html'}, 'admin_update_airway_bill_no'),
    url(r'^(?P<vendor_slug>[\w-]+)/order/(?P<order_id>[\d]+)/upload_ship_dispatch_doc/$', views.upload_ship_dispatch_doc, {'template_name': 'dashboard/upload_ship_dispatch_doc.html'}, 'admin_upload_ship_dispatch_doc'),
    url(r'^(?P<vendor_slug>[\w-]+)/order/(?P<order_id>[\d]+)/upload_invoice_doc/$', views.upload_invoice_doc, {'template_name': 'dashboard/upload_invoice_doc.html'}, 'admin_upload_invoice_doc'),
    
    url(r'^(?P<vendor_slug>[\w-]+)/order/(?P<order_id>[\d]+)/update_order_status/$', views.update_order_status, {'template_name': 'dashboard/update_order_status.html'}, 'admin_update_order_status'),

    # url(r'^(?P<vendor_slug>[\w-]+)/order/(?P<order_id>[\d]+)/update_order_cancel_status/$', views.update_order_cancel_status, {'template_name': 'dashboard/update_order_cancel_status.html'}, 'admin_update_order_cancel_status'),
    # url(r'^(?P<vendor_slug>[\w-]+)/order/(?P<order_id>[\d]+)/order_cancel_bank_details/$', views.order_cancel_bank_details, {'template_name': 'dashboard/order_cancel_bank_details.html'}, 'admin_order_cancel_bank_details'),
    url(r'^(?P<vendor_slug>[\w-]+)/order/(?P<order_id>[\d]+)/download_invoice/$', views.download_invoice, {'template_name': 'dashboard/download_invoice.html'}, 'admin_download_invoice'),
    url(r'^(?P<vendor_slug>[\w-]+)/order/(?P<order_id>[\d]+)/order_queries/$', views.order_queries, {'template_name': 'dashboard/order_queries.html'}, 'admin_order_queries'),
    url(r'^(?P<vendor_slug>[\w-]+)/order/(?P<order_id>[\d]+)/order_pickup_request/$', views.order_pickup_request, {'template_name': 'dashboard/order_pickup_request.html'}, 'admin_order_pickup_request'),

    url(r'^(?P<vendor_slug>[\w-]+)/order/(?P<order_id>[\d]+)/order_pickup_request_success/$', views.order_pickup_request_success, {'template_name': 'dashboard/order_pickup_request_success.html'}, 'admin_order_pickup_request_success'),

    url(r'^(?P<vendor_slug>[\w-]+)/order/(?P<order_id>[\d]+)/order_query_success/$', views.order_query_success, {'template_name': 'dashboard/order_query_success.html'}, 'admin_order_query_success'),

    url(r'^(?P<vendor_slug>[\w-]+)/query/(?P<query_id>[\d]+)/$', views.add_query, {}, 'admin_order_query_add'),
    url(r'^(?P<vendor_slug>[\w-]+)/return/(?P<return_id>[\d]+)/$', views.edit_order_return, {}, 'admin_order_return_edit'),
    url(r'^(?P<vendor_slug>[\w-]+)/cancel/(?P<cancel_id>[\d]+)/(?P<action>[\w-]+)/$', views.edit_order_cancel, {}, 'admin_order_cancel_edit'),
    url(r'^superadmin_dashboard_return/(?P<return_id>[\d]+)/$', views.super_admin_edit_order_return, {}, 'super_admin_edit_order_return'),


    url(r'^(?P<vendor_slug>[\w-]+)/vendor_dashboard_order/$', views.vendor_dashboard_order, {}, 'vendor_dashboard_order'),
    url(r'^(?P<vendor_slug>[\w-]+)/vendor_dashboard_catalog/$', views.vendor_dashboard_catalog, {}, 'vendor_dashboard_catalog'),
    url(r'^(?P<vendor_slug>[\w-]+)/vendor_dashboard_customer/$', views.vendor_dashboard_customer, {}, 'vendor_dashboard_customer'),
    url(r'^(?P<vendor_slug>[\w-]+)/vendor_dashboard_returns/$', views.vendor_dashboard_returns, {}, 'vendor_dashboard_returns'),
    url(r'^(?P<vendor_slug>[\w-]+)/vendor_dashboard_queries/$', views.vendor_dashboard_queries, {}, 'vendor_dashboard_queries'),
    url(r'^(?P<vendor_slug>[\w-]+)/vendor_dashboard_order_cancel/$', views.vendor_dashboard_order_cancel, {}, 'vendor_dashboard_order_cancel'),

    url(r'^(?P<vendor_slug>[\w-]+)/vendor_dashboard_mng_shipment/$', views.vendor_dashboard_mng_shipment, {}, 'vendor_dashboard_mng_shipment'),
    url(r'^(?P<vendor_slug>[\w-]+)/vendor_dashboard_mng_shipment_shipped/$', views.vendor_dashboard_mng_shipment_shipped, {}, 'vendor_dashboard_mng_shipment_shipped'),
    url(r'^(?P<vendor_slug>[\w-]+)/vendor_dashboard_mng_shipment_cancelled/$', views.vendor_dashboard_mng_shipment_cancelled, {}, 'vendor_dashboard_mng_shipment_cancelled'),
    url(r'^(?P<vendor_slug>[\w-]+)/vendor_dashboard_mng_shipment_onhold/$', views.vendor_dashboard_mng_shipment_onhold, {}, 'vendor_dashboard_mng_shipment_onhold'),
    url(r'^(?P<vendor_slug>[\w-]+)/order/(?P<order_id>[\d]+)/download_shipment_label/$', views.download_shipment_label, {}, 'download_shipment_label'),
    url(r'^(?P<vendor_slug>[\w-]+)/vendor_dashboard_mng_dhl_shipment/$', views.vendor_dashboard_mng_dhl_shipment, {}, 'vendor_dashboard_mng_dhl_shipment'),
    url(r'^(?P<vendor_slug>[\w-]+)/collection_requests/$', views.collection_requests, {}, 'collection_requests'),

     url(r'^dashboard_mng_shipment/$', views.dashboard_mng_shipment, {}, 'dashboard_mng_shipment'),
    url(r'^dashboard_mng_shipment_shipped/$', views.dashboard_mng_shipment_shipped, {}, 'dashboard_mng_shipment_shipped'),
    url(r'^dashboard_mng_shipment_cancelled/$', views.dashboard_mng_shipment_cancelled, {}, 'dashboard_mng_shipment_cancelled'),
    url(r'^dashboard_mng_shipment_onhold/$', views.dashboard_mng_shipment_onhold, {}, 'dashboard_mng_shipment_onhold'),

    url(r'^vendor_dashboard_redirect/$', views.vendor_dashboard_redirect, {}, 'vendor_dashboard_redirect'),

    url(r'^superadmin_dashboard_vendors/$', views.superadmin_dashboard_vendors, {}, 'superadmin_dashboard_vendors'),
    url(r'^superadmin_dashboard_order/$', views.superadmin_dashboard_order, {}, 'superadmin_dashboard_order'),
    url(r'^superadmin_dashboard_customer/$', views.superadmin_dashboard_customer, {}, 'superadmin_dashboard_customer'),
    url(r'^superadmin_dashboard_queries/$', views.superadmin_dashboard_queries, {}, 'superadmin_dashboard_queries'),
    url(r'^superadmin_dashboard_returns/$', views.superadmin_dashboard_returns, {}, 'superadmin_dashboard_returns'),
    url(r'^superadmin_dashboard_catalog/$', views.superadmin_dashboard_catalog, {}, 'superadmin_dashboard_catalog'),
    url(r'^superadmin_dashboard_catalog_download/$', views.superadmin_dashboard_catalog_download, {}, 'superadmin_dashboard_catalog_download'),
    url(r'^superadmin_dashboard_order_cancel/$', views.superadmin_dashboard_order_cancel, {}, 'superadmin_dashboard_order_cancel'),
    url(r'^superadmin_dashboard_finance/$', views.superadmin_dashboard_finance, {}, 'superadmin_dashboard_finance'),
    url(r'^superadmin_dashboard_finance/(?P<v_paid_id>[\d]+)/edit/$', views.update_venodr_paid_data, {}, 'update_venodr_paid_data'),
    url(r'^superadmin_dashboard_finance/(?P<v_paid_id>[\d-]+)/detail/$', views.payable_detail, {}, 'payable_detail'),
    url(r'^shipping_charges_reconciliation/$', views.shipping_charges_reconciliation, {}, 'shipping_charges_reconciliation'),
    url(r'^shipping_charges_reconciliation/(?P<shipping_id>[\d]+)/edit/$', views.edit_shipping_charges_reconciliation, {}, 'edit_shipping_charges_reconciliation'),
    url(r'^courier_order_detail/(?P<courier_id>[\w-]+)/details/$', views.courier_order_detail, {}, 'courier_order_detail'),

# 
    # url(r'^export_products/', export_products, {} , name='export_catalog'),
    url(r'^export_products_vendor/(?P<vendor_slug>.*)/$', export_products_vendor, {}, name='export_catalog'),

    url(r'^order/(?P<order_id>[\d]+)/edit_order/$', order_edit_views.order_edit, {'template_name': 'dashboard/vendor_order_edit.html'}, 'admin_order_edit'),
    # url(r'^order/(?P<order_id>[\d]+)/edit_order/$', views.edit_order, {'template_name': 'dashboard/vendor_order_edit.html'}, 'admin_order_edit'),
    url(r'^ajax/autocomplete/$', order_edit_views.autocomplete, name='ajax_autocomplete'),
    url(r'^ajax/customer_autocomplete/$', views.customer_autocomplete, name='customer_autocomplete'),
    url(r'^ajax/customer_autocomplete_email/$', views.customer_autocomplete_email, name='customer_autocomplete_email'),
    # url(r'^ajax/product_data/$', views.get_vendor_product_related_data, name='ajax_product_data'),
    # url(r'^order_edit_confirm/$', views.order_edit_confirm, {'order', 'vendor_order_list'}, name='order_edit_confirm'),
    url(r'^(?P<vendor_slug>[\w-]+)/updated_orders/$', order_edit_views.updated_order_list, {'template_name': 'dashboard/updated_order_list.html'}, 'updated_order_list'),
    url(r'^(?P<vendor_slug>[\w-]+)/updated_orders/(?P<order_edit_id>[\d-]+)/updated_order_detail/$', order_edit_views.updated_order_detail, {'template_name': 'dashboard/updated_order_detail.html'}, 'updated_order_detail'),
    url(r'^(?P<vendor_slug>[\w-]+)/updated_orders/(?P<order_edit_id>[\d-]+)/(?P<order_id>[\d-]+)/send_mail_updated_order_detail/$', order_edit_views.send_mail_updated_order_detail, {'template_name': 'dashboard/updated_order_detail_mail.html'}, 'send_mail_updated_order_detail'),

    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/$', views.vendor_dashboard_catalog_setup, {}, 'vendor_dashboard_catalog_setup'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/category/add/$', views.add_category, {}, 'vendor_dashboard_catalog_setup_add_category'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/category/(?P<pk>\d+)/$', views.edit_category, {}, 'vendor_dashboard_catalog_setup_edit_category'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/category/(?P<pk>\d+)/delete/$', views.delete_category, {}, 'vendor_dashboard_catalog_setup_delete_category'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/category_template/$', views.vendor_dashboard_category_download_csvfile, {}, 'vendor_dashboard_category_download_csvfile'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/category_data/$', views.vendor_dashboard_category_download_data, {}, 'vendor_dashboard_category_download_data'),


    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/taxclass/$', views.vendor_dashboard_catalog_setup_taxclass, {}, 'vendor_dashboard_catalog_setup_taxclass'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/taxclass/add/$', views.add_taxclass, {}, 'vendor_dashboard_catalog_setup_add_taxclass'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/taxclass/(?P<pk>\d+)/$', views.edit_taxclass, {}, 'vendor_dashboard_catalog_setup_edit_taxclass'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/taxclass/(?P<pk>\d+)/delete/$', views.delete_taxclass, {}, 'vendor_dashboard_catalog_setup_delete_taxclass'),


    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/attributeoption/$', views.vendor_dashboard_catalog_setup_attributeoption, {}, 'vendor_dashboard_catalog_setup_attributeoption'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/attributeoption/add/$', views.add_attributeoption, {}, 'vendor_dashboard_catalog_setup_add_attributeoption'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/attributeoption/(?P<pk>\d+)/$', views.edit_attributeoption, {}, 'vendor_dashboard_catalog_setup_edit_attributeoption'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/attributeoption/(?P<pk>\d+)/delete/$', views.delete_attributeoption, {}, 'vendor_dashboard_catalog_setup_delete_attributeoption'),


    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/brand/$', views.vendor_dashboard_catalog_setup_brand, {}, 'vendor_dashboard_catalog_setup_brand'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/brand/add/$', views.add_brand, {}, 'vendor_dashboard_catalog_setup_add_brand'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/brand/(?P<pk>\d+)/$', views.edit_brand, {}, 'vendor_dashboard_catalog_setup_edit_brand'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/brand/(?P<pk>\d+)/delete/$', views.delete_brand, {}, 'vendor_dashboard_catalog_setup_delete_brand'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/brand_template/$', views.vendor_dashboard_brand_download_csvfile, {}, 'vendor_dashboard_brand_download_csvfile'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/brand_data/$', views.vendor_dashboard_brand_download_data, {}, 'vendor_dashboard_brand_download_data'),

    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/hsncode/$', views.vendor_dashboard_catalog_setup_hsncode, {}, 'vendor_dashboard_catalog_setup_hsncode'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/hsncode/add/$', views.add_hsncode, {}, 'vendor_dashboard_catalog_setup_add_hsncode'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/hsncode/(?P<pk>\d+)/$', views.edit_hsncode, {}, 'vendor_dashboard_catalog_setup_edit_hsncode'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/hsncode/(?P<pk>\d+)/delete/$', views.delete_hsncode, {}, 'vendor_dashboard_catalog_setup_delete_hsncode'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/hsncode_template/$', views.vendor_dashboard_hsncode_download_csvfile, {}, 'vendor_dashboard_hsncode_download_csvfile'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/hsncode_data/$', views.vendor_dashboard_hsncode_download_data, {}, 'vendor_dashboard_hsncode_download_data'),

    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/product/$', views.vendor_dashboard_catalog_setup_product, {}, 'vendor_dashboard_catalog_setup_product'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/product/add/$', views.add_product, {}, 'vendor_dashboard_catalog_setup_add_product'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/product/(?P<pk>\d+)/$', views.edit_product, {}, 'vendor_dashboard_catalog_setup_edit_product'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/product/(?P<pk>\d+)/delete/$', views.delete_product, {}, 'vendor_dashboard_catalog_setup_delete_product'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/product_template/$', views.vendor_dashboard_product_download_csvfile, {}, 'vendor_dashboard_product_download_csvfile'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/product_data/$', views.vendor_dashboard_product_download_data, {}, 'vendor_dashboard_product_download_data'),
   
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/vendor_product/$', views.vendor_dashboard_catalog_setup_vendor_product, {}, 'vendor_dashboard_catalog_setup_vendor_product'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/vendor_product/add/$', views.add_vendor_product, {}, 'vendor_dashboard_catalog_setup_add_vendor_product'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/vendor_product/(?P<pk>\d+)/$', views.edit_vendor_product, {}, 'vendor_dashboard_catalog_setup_edit_vendor_product'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/vendor_product/(?P<pk>\d+)/delete/$', views.delete_vendor_product, {}, 'vendor_dashboard_catalog_setup_delete_vendor_product'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/vendor_price_template/$', views.vendor_dashboard_price_download_csvfile, {}, 'vendor_dashboard_vendor_price_download_template'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/vendor_price_data/$', views.vendor_dashboard_price_download_data, {}, 'vendor_dashboard_vendor_price_download_data'),
    
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/vendor_product_stock/$', views.vendor_dashboard_catalog_setup_vendor_product_stock, {}, 'vendor_dashboard_catalog_setup_vendor_product_stock'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/vendor_stock_template/$', views.vendor_dashboard_stock_download_csvfile, {}, 'vendor_dashboard_vendor_stock_csvfile'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/vendor_stock_data/$', views.vendor_dashboard_stock_download_data, {}, 'vendor_dashboard_stock_download_data'),

    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/clone_data/$', views.clone_catalog_data, {}, 'vendor_dashboard_clone_catalog_data'),
    
    url(r'^super_admin_dashboard_delivery_option/$', views.super_admin_dashboard_delivery_option, {}, 'super_admin_dashboard_delivery_option'),
    url(r'^super_admin_dashboard_delivery_option/add$', views.add_delivery_option, {}, 'super_admin_dashboard_delivery_option_add'),
    url(r'^super_admin_dashboard_delivery_option/(?P<pk>\d+)/$', views.edit_delivery_option, {}, 'super_admin_dashboard_delivery_option_edit'),
    url(r'^super_admin_dashboard_delivery_option/(?P<pk>\d+)/delete/$', views.delete_delivery_option, {}, 'super_admin_dashboard_delivery_option_delete'),
    
    url(r'^super_admin_dashboard_payment_option/$', views.super_admin_dashboard_payment_option, {}, 'super_admin_dashboard_payment_option'),
    url(r'^super_admin_dashboard_payment_option/add$', views.super_admin_dashboard_add_payment_option, {}, 'super_admin_dashboard_add_payment_option'),
    url(r'^super_admin_dashboard_payment_option/(?P<pk>\d+)/$', views.super_admin_dashboard_edit_payment_option, {}, 'super_admin_dashboard_edit_payment_option'),
    url(r'^super_admin_dashboard_payment_option/(?P<pk>\d+)/delete/$', views.super_admin_dashboard_delete_payment_option, {}, 'super_admin_dashboard_delete_payment_option'),
    
    url(r'^(?P<vendor_slug>[\w-]+)/delivery_opt/$', views.vendor_dashboard_delivery_option, {}, 'vendor_dashboard_delivery_option'),
    url(r'^(?P<vendor_slug>[\w-]+)/delivery_opt/add/$', views.add_vendor_delivery_option, {}, 'vendor_dashboard_delivery_option_add'),
    url(r'^(?P<vendor_slug>[\w-]+)/delivery_opt/(?P<pk>\d+)/$', views.edit_vendor_delivery_option, {}, 'vendor_dashboard_delivery_option_edit'),
    url(r'^(?P<vendor_slug>[\w-]+)/delivery_opt/(?P<pk>\d+)/delete/$', views.delete_vendor_delivery_option, {}, 'vendor_dashboard_delivery_option_delete'),
    
    url(r'^(?P<vendor_slug>[\w-]+)/payment_opt/$', views.vendor_dashboard_payment_option, {}, 'vendor_dashboard_payment_option'),
    url(r'^(?P<vendor_slug>[\w-]+)/payment_opt/add/$', views.add_vendor_payment_option, {}, 'vendor_dashboard_payment_option_add'),
    url(r'^(?P<vendor_slug>[\w-]+)/payment_opt/(?P<pk>\d+)/$', views.edit_vendor_payment_option, {}, 'vendor_dashboard_payment_option_edit'),
    url(r'^(?P<vendor_slug>[\w-]+)/payment_opt/(?P<pk>\d+)/delete/$', views.delete_vendor_payment_option, {}, 'vendor_dashboard_payment_option_delete'),
    
    url(r'^super_admin_dashboard_free_shipping_ord_value/$', views.super_admin_dashboard_free_shipping_ord_value, {}, 'super_admin_dashboard_free_shipping_ord_value'),
    url(r'^super_admin_dashboard_free_shipping_ord_value/add$', views.add_free_shipping_ord_value, {}, 'super_admin_dashboard_free_shipping_ord_value_add'),
    url(r'^super_admin_dashboard_free_shipping_ord_value/(?P<pk>\d+)/$', views.edit_free_shipping_ord_value, {}, 'super_admin_dashboard_free_shipping_ord_value_edit'),
    url(r'^super_admin_dashboard_free_shipping_ord_value/(?P<pk>\d+)/delete/$', views.delete_free_shipping_ord_value, {}, 'super_admin_dashboard_free_shipping_ord_value_delete'),
       
    url(r'^(?P<vendor_slug>[\w-]+)/freeshpordval/$', views.vendor_dashboard_freeshpordval, {}, 'vendor_dashboard_freeshpordval'),
    url(r'^(?P<vendor_slug>[\w-]+)/freeshpordval/add/$', views.add_vendor_freeshpordval, {}, 'vendor_dashboard_freeshpordval_add'),
    url(r'^(?P<vendor_slug>[\w-]+)/freeshpordval/(?P<pk>\d+)/$', views.edit_vendor_freeshpordval, {}, 'vendor_dashboard_freeshpordval_edit'),
    url(r'^(?P<vendor_slug>[\w-]+)/freeshpordval/(?P<pk>\d+)/delete/$', views.delete_vendor_freeshpordval, {}, 'vendor_dashboard_freeshpordval_delete'),
    
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/update_index/$', views.vendor_dashboard_update_index, {}, 'vendor_dashboard_update_index'),
      
         
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/zipcode/$', views.vendor_dashboard_zipcodes, {}, 'vendor_dashboard_zipcodes'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/zipcode/add/$', views.add_vendor_zipcodes, {}, 'vendor_dashboard_zipcodes_add'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/zipcode/(?P<pk>\d+)/$', views.edit_vendor_zipcodes, {}, 'vendor_dashboard_zipcodes_edit'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/zipcode/(?P<pk>\d+)/delete/$', views.delete_vendor_zipcodes, {}, 'vendor_dashboard_zipcodes_delete'),
    
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/zipcode/download_csv/$', views.vendor_dashboard_zipcode_download_csvfile, {}, 'vendor_dashboard_zipcodes_csv_template'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/zipcode/download_data/$', views.vendor_dashboard_zipcode_download_data, {}, 'vendor_dashboard_zipcode_download_data'),
    
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/images/upload/$', views.vendor_dashboard_upload_image, {}, 'vendor_dashboard_upload_image'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/images/upload/(?P<pk>\d+)/delete/$', views.delete_vendor_dashboard_upload_image, {}, 'delete_vendor_dashboard_upload_image'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/images/csv/download/$', views.vendor_dashboard_image_csvfile, {}, 'vendor_dashboard_image_csvfile'),
    
    url(r'^catalog_setup/images/upload/$', views.super_admin_dashboard_upload_image, {}, 'super_admin_dashboard_upload_image'),
    url(r'^catalog_setup/images/upload/(?P<pk>\d+)/delete/$', views.delete_super_admin_dashboard_upload_image, {}, 'delete_super_admin_dashboard_upload_image'),
    url(r'^catalog_setup/images/csv/download/$', views.superadmin_dashboard_image_csvfile, {}, 'superadmin_dashboard_image_csvfile'),
    
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/shipping_charges_group/$', views.vendor_dashboard_catalog_setup_shipping_charges, {}, 'vendor_dashboard_catalog_setup_shipping_charges'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/shipping_charges_group/add/$', views.vendor_dashboard_catalog_setup_add_shipping_charges, {}, 'vendor_dashboard_catalog_setup_add_shipping_charges'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/shipping_charges_group/(?P<pk>\d+)/$', views.vendor_dashboard_catalog_setup_edit_shipping_charges, {}, 'vendor_dashboard_catalog_setup_edit_shipping_charges'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/shipping_charges_group/(?P<pk>\d+)/delete/$', views.delete_vendor_dashboard_catalog_setup_shipping_charges, {}, 'delete_vendor_dashboard_catalog_setup_shipping_charges'),
    
       
    url(r'^catalog_setup/shipping_charges_group/$', views.super_admin_catalog_setup_shipping_charges, {}, 'super_admin_catalog_setup_shipping_charges'),
    url(r'^catalog_setup/shipping_charges_group/add/$', views.super_admin_catalog_setup_add_shipping_charges, {}, 'super_admin_catalog_setup_add_shipping_charges'),
    url(r'^catalog_setup/shipping_charges_group/(?P<pk>\d+)/$', views.super_admin_catalog_setup_edit_shipping_charges, {}, 'super_admin_catalog_setup_edit_shipping_charges'),
    url(r'^catalog_setup/shipping_charges_group/(?P<pk>\d+)/delete/$', views.delete_super_admin_catalog_setup_shipping_charges, {}, 'delete_super_admin_catalog_setup_shipping_charges'),
    
    # shared catalog


    url(r'^shared_catalog_setup/$', views1.shared_catalog_setup, {}, 'shared_catalog_setup'),
    url(r'^shared_catalog_setup/category/add/$', views1.add_category, {}, 'shared_catalog_setup_add_category'),
    url(r'^shared_catalog_setup/category/(?P<pk>\d+)/$', views1.edit_category, {}, 'shared_catalog_setup_edit_category'),
    url(r'^shared_catalog_setup/category/(?P<pk>\d+)/delete/$', views1.delete_category, {}, 'shared_catalog_setup_delete_category'),
    # url(r'^shared_catalog_setup/category_template/$', views1.vendor_dashboard_category_download_csvfile, {}, 'vendor_dashboard_category_download_csvfile'),
    url(r'^shared_catalog_setup/category_data/$', views1.super_admin_dashboard_category_download_data, {}, 'super_admin_dashboard_category_download_data'),

    url(r'^shared_catalog_setup/taxclass/$', views1.shared_catalog_setup_taxclass, {}, 'shared_catalog_setup_taxclass'),
    url(r'^shared_catalog_setup/taxclass/add/$', views1.add_taxclass, {}, 'shared_catalog_setup_add_taxclass'),
    url(r'^shared_catalog_setup/taxclass/(?P<pk>\d+)/$', views1.edit_taxclass, {}, 'shared_catalog_setup_edit_taxclass'),
    url(r'^shared_catalog_setup/taxclass/(?P<pk>\d+)/delete/$', views1.delete_taxclass, {}, 'shared_catalog_setup_delete_taxclass'),



    url(r'^shared_catalog_setup/attributeoption/$', views1.shared_catalog_setup_attributeoption, {}, 'shared_catalog_setup_attributeoption'),
    url(r'^shared_catalog_setup/attributeoption/add/$', views1.add_attributeoption, {}, 'shared_catalog_setup_add_attributeoption'),
    url(r'^shared_catalog_setup/attributeoption/(?P<pk>\d+)/$', views1.edit_attributeoption, {}, 'shared_catalog_setup_edit_attributeoption'),
    url(r'^shared_catalog_setup/attributeoption/(?P<pk>\d+)/delete/$', views1.delete_attributeoption, {}, 'shared_catalog_setup_delete_attributeoption'),


    url(r'^shared_catalog_setup/brand/$', views1.shared_catalog_setup_brand, {}, 'shared_catalog_setup_brand'),
    url(r'^shared_catalog_setup/brand/add/$', views1.add_brand, {}, 'shared_catalog_setup_add_brand'),
    url(r'^shared_catalog_setup/brand/(?P<pk>\d+)/$', views1.edit_brand, {}, 'shared_catalog_setup_edit_brand'),
    url(r'^shared_catalog_setup/brand/(?P<pk>\d+)/delete/$', views1.delete_brand, {}, 'shared_catalog_setup_delete_brand'),
     url(r'^shared_catalog_setup/brand_data/$', views1.super_admin_dashboard_brand_download_data, {}, 'super_admin_dashboard_brand_download_data'),

    url(r'^shared_catalog_setup/hsncode/$', views1.shared_catalog_setup_hsncode, {}, 'shared_catalog_setup_hsncode'),
    url(r'^shared_catalog_setup/hsncode/add/$', views1.add_hsncode, {}, 'shared_catalog_setup_add_hsncode'),
    url(r'^shared_catalog_setup/hsncode/(?P<pk>\d+)/$', views1.edit_hsncode, {}, 'shared_catalog_setup_edit_hsncode'),
    url(r'^shared_catalog_setup/hsncode/(?P<pk>\d+)/delete/$', views1.delete_hsncode, {}, 'shared_catalog_setup_delete_hsncode'),
    url(r'^shared_catalog_setup/hsncode_template/$', views1.super_admin_dashboard_hsncode_download_csvfile, {}, 'super_admin_dashboard_hsncode_download_csvfile'),
    url(r'^shared_catalog_setup/hsncode_data/$', views1.super_admin_dashboard_hsncode_download_data, {}, 'super_admin_dashboard_hsncode_download_data'),

    url(r'^shared_catalog_setup/product/$', views1.shared_catalog_setup_product, {}, 'shared_catalog_setup_product'),
    url(r'^shared_catalog_setup/product/add/$', views1.add_product, {}, 'shared_catalog_setup_add_product'),
    url(r'^shared_catalog_setup/product/(?P<pk>\d+)/$', views1.edit_product, {}, 'shared_catalog_setup_edit_product'),
    url(r'^shared_catalog_setup/product/(?P<pk>\d+)/delete/$', views1.delete_product, {}, 'shared_catalog_setup_delete_product'),
    url(r'^shared_catalog_setup/product_template/$', views1.super_admin_dashboard_product_download_data, {}, 'super_admin_dashboard_product_download_data'),




    url(r'^shared_catalog_setup/shipping_charges_group/$', views1.shared_catalog_setup_shipping_charges, {}, 'shared_catalog_setup_shipping_charges'),
    url(r'^shared_catalog_setup/shipping_charges_group/add/$', views1.shared_catalog_setup_add_shipping_charges, {}, 'shared_catalog_setup_add_shipping_charges'),
    url(r'^shared_catalog_setup/shipping_charges_group/(?P<pk>\d+)/$', views1.shared_catalog_setup_edit_shipping_charges, {}, 'shared_catalog_setup_edit_shipping_charges'),
    url(r'^shared_catalog_setup/shipping_charges_group/(?P<pk>\d+)/delete/$', views1.delete_shared_catalog_setup_shipping_charges, {}, 'delete_shared_catalog_setup_shipping_charges'),
 

    url(r'^shared_catalog_setup/images/upload/$', views1.shared_upload_image, {}, 'shared_upload_image'),
    url(r'^shared_catalog_setup/images/upload/(?P<pk>\d+)/delete/$', views1.delete_shared_upload_image, {}, 'delete_shared_upload_image'),

    url(r'^shared_catalog_setup/zipcode/$', views1.shared_catalog_setup_zipcodes, {}, 'shared_catalog_setup_zipcodes'),
    url(r'^shared_catalog_setup/zipcode/add/$', views1.add_zipcodes, {}, 'add_zipcodes'),
    url(r'^shared_catalog_setup/zipcode/(?P<pk>\d+)/$', views1.edit_zipcodes, {}, 'edit_zipcodes'),
    url(r'^shared_catalog_setup/zipcode/(?P<pk>\d+)/delete/$', views1.delete_zipcodes, {}, 'delete_zipcodes'),
    url(r'^shared_catalog_setup/zipcode/download_csv/$', views1.shared_zipcode_download_csvfile, {}, 'shared_zipcode_download_csvfile'),
    url(r'^shared_catalog_setup/zipcode/download_data/$', views1.shared_zipcode_download_data, {}, 'shared_zipcode_download_data'),
    
    url(r'^shared_catalog_setup/update_index/$', views1.shared_update_index, {}, 'shared_update_index'),

    url(r'^catalog_setup/paymentgateway/$', views.super_admin_catalog_setup_paymentgateway, {}, 'super_admin_catalog_setup_paymentgateway'),
    url(r'^catalog_setup/paymentgateway/create/$', views.super_admin_catalog_setup_add_paymentgateway, {}, 'super_admin_catalog_setup_add_paymentgateway'),
    url(r'^catalog_setup/paymentgateway/(?P<pk>\d+)/update/$', views.super_admin_catalog_setup_edit_paymentgateway, {}, 'super_admin_catalog_setup_edit_paymentgateway'),
    url(r'^catalog_setup/paymentgateway/(?P<pk>\d+)/delete/$', views.delete_super_admin_catalog_setup_paymentgateway, {}, 'delete_super_admin_catalog_setup_paymentgateway'),

    url(r'^(?P<vendor_slug>[\w-]+)/paymentgateway/$', views.vendor_dashboard_payment_gateway, {}, 'vendor_dashboard_payment_gateway'),
    url(r'^(?P<vendor_slug>[\w-]+)/paymentgateway/add/$', views.vendor_dashboard_add_paymentgateway, {}, 'vendor_dashboard_add_paymentgateway'),
    url(r'^(?P<vendor_slug>[\w-]+)/paymentgateway/(?P<pk>\d+)/$', views.vendor_dashboard_edit_paymentgateway, {}, 'vendor_dashboard_edit_paymentgateway'),
    url(r'^(?P<vendor_slug>[\w-]+)/paymentgateway/(?P<pk>\d+)/delete/$', views.delete_vendor_dashboard_paymentgateway, {}, 'delete_vendor_dashboard_paymentgateway'),
    
    url(r'^superadmin_dashboard_delivery/$', views1.delivery_api, {}, 'delivery_api'),
    url(r'^superadmin_dashboard_delivery/add/$', views1.add_delivery_api, {}, 'add_delivery_api'),
    url(r'^superadmin_dashboard_delivery/(?P<pk>\d+)/update/$', views1.edit_delivery, {}, 'edit_delivery'),
    url(r'^superadmin_dashboard_delivery/(?P<pk>\d+)/delete/$', views1.delete_delivery, {}, 'delete_delivery'),


    url(r'^superadmin_dashboard_delivery_type/$', views1.delivery_type, {}, 'delivery_type'),
    url(r'^superadmin_dashboard_delivery_type/add/$', views1.add_delivery_type, {}, 'add_delivery_type'),
    url(r'^superadmin_dashboard_delivery_type/(?P<pk>\d+)/update/$', views1.edit_delivery_type, {}, 'edit_delivery_type'),
    url(r'^superadmin_dashboard_delivery_type/(?P<pk>\d+)/delete/$', views1.delete_delivery_type, {}, 'delete_delivery_type'),

    url(r'^superadmin_dashboard_delivery_zone/$', views1.delivery_zone, {}, 'delivery_zone'),
    url(r'^superadmin_dashboard_delivery_zone/add/$', views1.add_delivery_zone, {}, 'add_delivery_zone'),
    url(r'^superadmin_dashboard_delivery_zone/(?P<pk>\d+)/update/$', views1.edit_delivery_zone, {}, 'edit_delivery_zone'),
    url(r'^superadmin_dashboard_delivery_zone/(?P<pk>\d+)/delete/$', views1.delete_delivery_zone, {}, 'delete_delivery_zone'),

    url(r'^superadmin_dashboard_delivery_slot/$', views1.delivery_slot, {}, 'delivery_slot'),
    url(r'^superadmin_dashboard_delivery_slot/add/$', views1.add_delivery_slot, {}, 'add_delivery_slot'),
    url(r'^superadmin_dashboard_delivery_slot/(?P<pk>\d+)/update/$', views1.edit_delivery_slot, {}, 'edit_delivery_slot'),
    url(r'^superadmin_dashboard_delivery_slot/(?P<pk>\d+)/delete/$', views1.delete_delivery_slot, {}, 'delete_delivery_slot'),


    url(r'^superadmin_dashboard_delivery_choice/$', views1.delivery_choice, {}, 'delivery_choice'),
    url(r'^superadmin_dashboard_delivery_choice/add/$', views1.add_delivery_choice, {}, 'add_delivery_choice'),
    url(r'^superadmin_dashboard_delivery_choice/(?P<pk>\d+)/update/$', views1.edit_delivery_choice, {}, 'edit_delivery_choice'),
    url(r'^superadmin_dashboard_delivery_choice/(?P<pk>\d+)/delete/$', views1.delete_delivery_choice, {}, 'delete_delivery_choice'),

    url(r'^superadmin_dashboard_service_code/$', views1.servicecode_list, {}, 'servicecode_list'),

    url(r'^superadmin_dashboard_service_code/add/$', views1.add_servicecode, {}, 'add_servicecode'),
    url(r'^superadmin_dashboard_service_code/(?P<pk>\d+)/update/$', views1.edit_servservicecode, {}, 'edit_servservicecode'),
    url(r'^superadmin_dashboard_service_code/(?P<pk>\d+)/delete/$', views1.delete_servicecode, {}, 'delete_servicecode'),

    url(r'^superadmin_dashboard_consign_status/$', views1.consignstatus_list, {}, 'consignstatus_list'),
    url(r'^superadmin_dashboard_consign_status/add/$', views1.add_consignstatus, {}, 'add_consignstatus'),
    url(r'^superadmin_dashboard_consign_status/(?P<pk>\d+)/update/$', views1.edit_consignstatus, {}, 'edit_consignstatus'),
    url(r'^superadmin_dashboard_consign_status/(?P<pk>\d+)/delete/$', views1.delete_consignstatus, {}, 'delete_consignstatus'),



    url(r'^(?P<vendor_slug>[\w-]+)/vendorsvccodecharg/$', views1.vendor_dashboard_vendorsvccodechrg, {}, 'vendor_dashboard_vendorsvccodechrg'),
    url(r'^(?P<vendor_slug>[\w-]+)/vendorsvccodecharg/add/$', views1.add_vendor_vendorsvccodechrg, {}, 'add_vendor_vendorsvccodechrg'),
    url(r'^(?P<vendor_slug>[\w-]+)/vendorsvccodecharg/(?P<pk>\d+)/$', views1.edit_vendor_vendorsvccodechrg, {}, 'edit_vendor_vendorsvccodechrg'),
    url(r'^(?P<vendor_slug>[\w-]+)/vendorsvccodecharg/(?P<pk>\d+)/delete/$', views1.delete_vendor_vendorsvccodechrg, {}, 'delete_vendor_vendorsvccodechrg'),
    
    url(r'^(?P<vendor_slug>[\w-]+)/vendordelapi/$', views1.vendor_dashboard_vendordelapi, {}, 'vendor_dashboard_vendordelapi'),
    url(r'^(?P<vendor_slug>[\w-]+)/vendordelapi/add/$', views1.vendor_dashboard_add_vendordelapi, {}, 'vendor_dashboard_add_vendordelapi'),
    url(r'^(?P<vendor_slug>[\w-]+)/vendordelapi/(?P<pk>\d+)/$', views1.vendor_dashboard_edit_vendordelapi, {}, 'vendor_dashboard_edit_vendordelapi'),
    url(r'^(?P<vendor_slug>[\w-]+)/vendordelapi/(?P<pk>\d+)/delete/$', views1.delete_vendor_dashboard_vendordelapi, {}, 'delete_vendor_dashboard_vendordelapi'),
    
    url(r'^(?P<vendor_slug>[\w-]+)/dhl_collection_request/$', views.dhl_collection_request, {}, 'dhl_collection_request'),
    url(r'^(?P<vendor_slug>[\w-]+)/dhl_collection_request/add/$', views.add_dhl_collection_request, {}, 'add_dhl_collection_request'),
    url(r'^(?P<vendor_slug>[\w-]+)/dhl_collection_request/(?P<pk>\d+)/$', views.edit_dhl_collection_request, {}, 'edit_dhl_collection_request'),
    url(r'^(?P<vendor_slug>[\w-]+)/dhl_collection_request/(?P<pk>\d+)/delete/$', views.delete_dhl_collection_request, {}, 'delete_dhl_collection_request'),
    


    url(r'^superadmin_dashboard_delapikeyname/$', views1.delapikeyname_list, {}, 'delapikeyname_list'),
    url(r'^superadmin_dashboard_delapikeyname/add/$', views1.add_delapikeyname, {}, 'add_delapikeyname'),
    url(r'^superadmin_dashboard_delapikeyname/(?P<pk>\d+)/update/$', views1.edit_delapikeyname, {}, 'edit_delapikeyname'),
    url(r'^superadmin_dashboard_delapikeyname/(?P<pk>\d+)/delete/$', views1.delete_delapikeynam, {}, 'delete_delapikeynam'),

    # url(r'^order1/(?P<order_id>[\d]+)/edit_order2/$', order_edit_views.order_edit2, {'template_name': 'dashboard/order_edit_partial_form2.html'}, 'admin_order_edit'),
    url(r'^(?P<vendor_slug>[\w-]+)/user_list/$', views1.user_data_list, {}, 'user_data_list'),
    url(r'^(?P<vendor_slug>[\w-]+)/add_user_data/add/$', views1.add_user_data, {}, 'add_user_data'),
    url(r'^(?P<vendor_slug>[\w-]+)/deactivateuser/(?P<pk>\d+)/$', views1.deactivate_user, {}, 'deactivate_user'),
    url(r'^(?P<vendor_slug>[\w-]+)/activateuser/(?P<pk>\d+)/$', views1.activate_user, {}, 'activate_user'),

    url(r'^(?P<vendor_slug>[\w-]+)/store_purchased_orders/$', views1.store_purchased_orders, {}, 'store_purchased_orders'),
    url(r'^(?P<vendor_slug>[\w-]+)/store_purchased_orders/add/$', views1.purchase_create_order, {}, 'purchase_create_order'),
    url(r'^(?P<vendor_slug>[\w-]+)/ajax/vp_autocomplete/$', views1.vp_autocomplete, name='vp_autocomplete'),
    url(r'^(?P<vendor_slug>[\w-]+)/ajax/vp_price/$', views1.get_vp_price, name='get_vp_price'),
    url(r'^(?P<vendor_slug>[\w-]+)/ajax/vp_stock/$', views1.update_vp_stock, name='update_vp_stock'),

    url(r'^(?P<vendor_slug>[\w-]+)/bill_view/(?P<pk>\d+)/$', views1.bill_view, {}, 'bill_view'),
    url(r'^(?P<vendor_slug>[\w-]+)/label_view/(?P<order_id>[\d]+)/$', views.label_pdf, {}, 'label_pdf'),
    url(r'^(?P<vendor_slug>[\w-]+)/label_pdf_view/(?P<order_id>[\d]+)/$', views.label_pdf_view, {}, 'label_pdf_view'),


    url(r'^super_admin_dashboard_franchisee_approval/$', views.superadmin_dashboard_franchisee_approval, {}, 'super_admin_franchisee_approval'),

    url(r'^super_admin_dashboard_franchisee_approval/(?P<pk>\d+)/$', views.edit_franchisee, {}, 'super_admin_edit_franchisee'),


    url(r'^super_admin_dashboard_servpoint/$', views.super_admin_dashboard_servpoint, {}, 'servicepoint_list'),
    url(r'^super_admin_dashboard_servpoint/add/$', views.add_servicepoint, {}, 'add_servicepoint'),
    url(r'^super_admin_dashboard_servpoint/(?P<pk>\d+)/update/$', views.edit_servicepoint, {}, 'edit_servicepoint'),
    url(r'^super_admin_dashboard_servpoint/(?P<pk>\d+)/delete/$', views.delete_servicepoint, {}, 'delete_servicepoint'),

    url(r'^assign_dunzo/$', views.assign_to_dunzo, {'template_name': 'dashboard/assign_to_dunzo_form.html'}, 'assign_dunzo_all'),

    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/package/$', views.vendor_dashboard_catalog_setup_package, {}, 'vendor_dashboard_catalog_setup_package'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/package/add/$', views.add_vendor_package, {}, 'vendor_dashboard_packages_add'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/package/(?P<pk>\d+)/$', views.edit_vendor_package, {}, 'vendor_dashboard_packages_edit'),
    url(r'^(?P<vendor_slug>[\w-]+)/catalog_setup/package/(?P<pk>\d+)/delete/$', views.delete_vendor_package, {}, 'vendor_dashboard_packages_delete'),

    url(r'^super_admin_dashboard_subscribe/$', views.super_admin_dashboard_subscribe, {}, 'subscription_list'),
    url(r'^super_admin_dashboard_subscribe/add/$', views.add_subscription, {}, 'add_subscribe'),
    url(r'^super_admin_dashboard_subscribe/(?P<pk>\d+)/update/$', views.edit_subscription, {}, 'edit_subscribe'),
    url(r'^super_admin_dashboard_subscribe/(?P<pk>\d+)/delete/$', views.delete_subscription, {}, 'delete_subscribe'),

    url(r'^admin_dashboard_ordersummary/$', views.admin_dashboard_ordersummary, {}, 'admin_dashboard_ordersummary'),
    url(r'^ajax/order_summ_service/$', views.order_summ_service, name='order_summ_service'),
    

]



