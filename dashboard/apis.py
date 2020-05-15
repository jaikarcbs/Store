from django.conf.urls import url

from dashboard.viewsets import order_summary, vendor_profile, catalog_summary, customer_summary, order_returns_summary, \
    customer_queries, query_conversation, RetrieveQueryView, RetrieveConversationView, update_query, add_conversation, \
    update_return, get_order_return, all_order_list, get_order_detail, order_pickup_request, airway_bill_no, \
    ShipmentDispatchDocument, update_order_status, UploadInvoiceDocument, OrderInvoicePdfDownload, order_conversation, \
    category_product_stock, OrderPdfDownload

urlpatterns = [
    url(r'^get_query/(?P<pk>.*)/$', RetrieveQueryView.as_view(), name='query-detail'),
    url(r'^get_conversation/(?P<pk>.*)/$', RetrieveConversationView.as_view(), name='conversation-detail'),
    url(r'^vendorprofile/$', vendor_profile, name='vendor-profile'),
    url(r'^order_summary/$', order_summary, name='order-summary'),
    url(r'^catalog_summary/$', catalog_summary, name='catalog-summary'),
    url(r'^customer_summary/$', customer_summary, name='customer-summary'),
    url(r'^order_returns_summary/$', order_returns_summary, name='order-returns-summary'),
    url(r'^customer_queries/$', customer_queries, name='customer-queries'),
    url(r'^category_product_stock/$', category_product_stock, name='product-stock'),
    url(r'^query_conversation/(?P<query_id>[\d]+)/$', query_conversation, name='query-conversation'),
    url(r'^update_query/(?P<query_id>[\d]+)/$', update_query, name='update-query'),
    url(r'^add_conversation/(?P<query_id>[\d]+)/$', add_conversation, name='add-conversation'),
    url(r'^get_order_return/(?P<return_id>[\d]+)/$', get_order_return, name='get-order-return'),
    url(r'^update_return/(?P<return_id>[\d]+)/$', update_return, name='update-return'),
    url(r'^order_list/$', all_order_list, name='all-order-list'),
    url(r'^order/(?P<pk>.*)/detail/$', get_order_detail, name='get-order-detail'),
    url(r'^order/(?P<order_id>[\d]+)/pdf/$', OrderPdfDownload.as_view(), name='order-pdf'),
    url(r'^order/(?P<order_id>[\d]+)/pickup_request/$', order_pickup_request, name='order-pickup-request'),
    url(r'^order/(?P<order_id>[\d]+)/airway_bill/$', airway_bill_no, name='airway-bill'),
    url(r'^order/(?P<order_id>[\d]+)/ship_dispatch_doc/$', ShipmentDispatchDocument.as_view(),
        name='shipment-dispatch-doc'),
    url(r'^order/(?P<order_id>[\d]+)/update_status/$', update_order_status, name='update-order-status'),
    url(r'^order/(?P<order_id>[\d]+)/invoice_doc/$', UploadInvoiceDocument.as_view(), name='invoice-doc'),
    url(r'^order/(?P<order_id>[\d]+)/invoice/pdf/$', OrderInvoicePdfDownload.as_view(), name='invoice-pdf'),
    url(r'^order/(?P<order_id>[\d]+)/conversation/$', order_conversation, name='order-conversation'),
]
