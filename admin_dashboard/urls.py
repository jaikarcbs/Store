from django.conf.urls import include, url

from admin_dashboard.views import shipment_create, shipment_reverse, shipment_cancel, shipments_details, other_services, \
    ecom_shipment_status_update, non_delivery_report_update, fetch_waybill_numbers, shipment_tracking, \
    ecom_serviceable_pincodes, download_order_shipment_manifest, ShipmentLabelPDF
from .widgets import TotalSalesForTodayWidget

urlpatterns = [
    url(r'^todays_sales/$', TotalSalesForTodayWidget.as_view(), name='total_sales_for_today_widget'),
    url(r'^shipment/create/$', shipment_create, {'template_name': 'admin_dashboard/shipment_create.html'},
        name='shipment_create'),
    url(r'^shipment/reverse/$', shipment_reverse, {'template_name': 'admin_dashboard/shipment_reverse.html'},
        name='shipment_reverse'),
    url(r'^shipment/cancel/$', shipment_cancel, {'template_name': 'admin_dashboard/shipment_cancel.html'},
        name='shipment_cancel'),
    url(r'^shipments/details/$', shipments_details, {'template_name': 'admin_dashboard/shipments_details.html'},
        name='shipments_details'),
    url(r'^shipment/other/services/', other_services, {'template_name': 'admin_dashboard/shipment_other_services.html'},
        name='other_services'),
    url(r'^shipment/ndr_data/update/', non_delivery_report_update,
        {'template_name': 'admin_dashboard/non_delivery_report_update.html'}, name='non_delivery_report_update'),
    url(r'^shipment/fetch/waybills/', fetch_waybill_numbers, {'template_name': 'admin_dashboard/fetch_waybills.html'},
        name='fetch_waybill_numbers'),
    url(r'^shipment/tracking/', shipment_tracking, {'template_name': 'admin_dashboard/shipment_tracking.html'},
        name='shipment_tracking'),
    url(r'^shipment/ecom/serviceable/pincodes/', ecom_serviceable_pincodes,
        {'template_name': 'admin_dashboard/ecom_pincode_serviceable.html'}, name='ecom_serviceable_pincodes'),
    url(r'^shipment/order/manifest/download/(?P<pk>.*)/$', download_order_shipment_manifest, {},
        name='download_order_shipment_manifest'),
    url(r'^shipment/label/order/(?P<order_id>[\d]+)$', ShipmentLabelPDF.as_view(), {}, 'shipment_label'),

    url(r'^ecom/shipment/status/update/', ecom_shipment_status_update, {}, name='ecom_shipment_status_update'),
]
