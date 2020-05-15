from checkout.models import Order, Invoice, OrderItemTax, InvoiceLineItemTax
from django.db import transaction


def update_order():

    with transaction.atomic():
        os = Order.objects.all()

        for o in os:
            o.vendor_addressline1 = o.vendor.addressline1
            o.vendor_addressline2 = o.vendor.addressline2
            o.vendor_city = o.vendor.city
            o.vendor_zipcode = o.vendor.zipcode
            o.vendor_tin = o.vendor.tin
            o.vendor_tan = o.vendor.tan
            o.vendor_cst = o.vendor.cst
            # o.vendor_gst_registration_no = o.vendor.gst_registration_no

            o.save()
            for item in o.order_items.all():
                if item.tax_class:

                    OrderItemTax.objects.create(order_item=item, tax_class=item.tax_class, tax_class_title=item.tax_class_title, tax_class_percent=item.tax_class_percent, tax_amount=item.tax_amount)


def update_invoice():

    with transaction.atomic():
        os = Invoice.objects.all()

        for o in os:
            # o.vendor_addressline1 = o.vendor.addressline1
            # o.vendor_addressline2 = o.vendor.addressline2
            # o.vendor_city = o.vendor.city
            # o.vendor_zipcode = o.vendor.zipcode
            # o.vendor_tin = o.vendor.tin
            # o.vendor_tan = o.vendor.tan
            # o.vendor_cst = o.vendor.cst
            # # o.vendor_gst_registration_no = o.vendor.gst_registration_no

            # o.save()
            for item in o.line_items.all():
                if item.tax_class:

                    InvoiceLineItemTax.objects.create(invoice_line_item=item, tax_class=item.tax_class, tax_class_title=item.tax_class_title, tax_class_percent=item.tax_class_percent, tax_amount=item.tax_amount)


def run():

    try:
        update_order()
    except Exception as e:
        print (e)

    # try:
    #     update_invoice()
    # except Exception as e:
    #     print e
