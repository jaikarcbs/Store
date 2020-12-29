import base64
import csv
import decimal
import json
import logging
import os
import urllib
from datetime import datetime
from http.client import HTTPConnection
from os import path

import barcode
from accounts.models import (CustomerCategoryRewardPoint,
                             CustomerCategoryRewardPointPercentage,
                             RewardPointPercentage, UserProfile)
from barcode.writer import ImageWriter
from catalog.models import City, StateProvince, ZipCode
from catalog.views import get_product_reward_points
from checkout.forms import (EcomPincodeServiceableFilterForm,
                            FetchWayBillsForm, ForwardShipmentForm,
                            MultiSellerInfoForm, NonDeliveryReportDataForm,
                            ReverseShipmentValidateForm, ShipmentCancelForm,
                            ShipmentCreateForm, ShipmentManifestFilterForm,
                            ShipmentReverseForm, ShipmentTrackingForm,
                            SingleItemInfoForm)
from checkout.models import (CourierPartner, CourierPartnerUser,
                             CourierPartnerZipCode, FetchWayBills,
                             NonDeliveryReportData, Order, OrderItem,
                             OrderReturn, OrderReturnItem, Shipment,
                             ShipmentCancelReason, TrackingOrWayBillNumber)
from company.models import CompanyProfile
from dashboard.views import allow_admin_users_only, update_reward_points
from dateutil.relativedelta import relativedelta
from django.contrib import messages
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Prefetch
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.template.defaultfilters import default_if_none
from django.utils import timezone
from django.utils.encoding import smart_str
from django.views.decorators.csrf import csrf_exempt
from myecommshop import settings
from myecommshop.settings import SITE_URL, SITE_NAME
from myutils.decimal_utils import round_decimal
from myutils.msg91 import send_sms_response_for_shipment_status
from myutils.xmltojson import xml_to_json
from wkhtmltopdf.views import PDFTemplateView

logger = logging.getLogger(__name__)


def shipment_create(request, template_name='admin_dashboard/shipment_create.html'):
    allow_admin_users_only(request)
    shipment_forms = []
    child_forms = []
    if request.method == 'POST':

        shipment_create_form = ShipmentCreateForm(request.POST, req_obj={'request': request})
        if shipment_create_form.is_valid():

            courierpartner = shipment_create_form.cleaned_data['courierpartner']
            payment_mode = shipment_create_form.cleaned_data['payment_mode']
            trackingorwaybill = shipment_create_form.cleaned_data['trackingorwaybill']
            order = shipment_create_form.cleaned_data['order']

            trackingorwaybills = TrackingOrWayBillNumber.objects.filter(id=trackingorwaybill,
                                                                        status=TrackingOrWayBillNumber.UNUSED)
            orders = Order.objects.filter(id=order)

            exist_shipments = Shipment.objects.filter(trackingorwaybill__in=trackingorwaybills,
                                                      order__in=orders).distinct()

            if len(exist_shipments) == 0:
                form_data_check = False
                for order in orders:
                    order_items = OrderItem.objects.filter(order=order)
                    if len(order_items) == 1:
                        if request.POST.get('%s-ORDER_NUMBER' % order.id) is not None and \
                                request.POST.get('%s-ORDER_NUMBER' % order.id) != "":
                            for order_item in order_items:
                                child_forms.append(SingleItemInfoForm(request.POST))
                            shipment_forms.append(
                                (ForwardShipmentForm(request.POST, prefix="%s" % order.id), child_forms))
                        else:
                            form_data_check = True
                    if len(order_items) > 1:
                        if request.POST.get('%s-ORDER_NUMBER' % order.id) is not None and \
                                request.POST.get('%s-ORDER_NUMBER' % order.id) != "":
                            for order_item in order_items:
                                child_forms.append(MultiSellerInfoForm(request.POST, prefix="%s" % order_item.id))
                            shipment_forms.append(
                                (ForwardShipmentForm(request.POST, prefix="%s" % order.id), child_forms))
                        else:
                            form_data_check = True

                if form_data_check:
                    shipment_forms = []
                    child_forms = []
                    company_profile = CompanyProfile.objects.first()
                    for track, order in zip(trackingorwaybills, orders):
                        order_items = OrderItem.objects.filter(order=order)

                        item_description = ""
                        order_weight = 0

                        if order_items.count() == 1:
                            additional_info = {}
                            weight = 0
                            for order_item in order_items:
                                product = order_item.vendor_product.product
                                vendor_product = order_item.vendor_product
                                vendor = order.vendor

                                gst_tax_rate_cgstn = decimal.Decimal('0.0')
                                gst_tax_rate_sgstn = decimal.Decimal('0.0')
                                gst_tax_rate_igstn = decimal.Decimal('0.0')
                                gst_tax_total = decimal.Decimal('0.0')
                                gst_tax_cgstn = decimal.Decimal('0.0')
                                gst_tax_sgstn = decimal.Decimal('0.0')
                                gst_tax_igstn = decimal.Decimal('0.0')
                                tax_class_title = ""

                                # discount_price = vendor_product.price_excl_tax - (vendor_product.price_excl_tax *
                                #                                                   vendor_product.discount_percent /
                                #                                                   decimal.Decimal(100))

                                if order.shipping_state.iso_code == order.vendor_state_id:

                                    vendor_product.set_intra_state_tax_strategy(True)
                                    splits=vendor_product.get_tax_split(order_item.quantity)
                                    cnt= 1
                                    for tax_class, tax_amt in splits:
                                        assert len(splits) == 2
                                        if cnt == 1:
                                            gst_tax_rate_cgstn = tax_class.tax_percent
                                            gst_tax_cgstn = tax_amt
                                        else:
                                            gst_tax_rate_sgstn = tax_class.tax_percent
                                            gst_tax_sgstn = tax_amt
                                        cnt+=1
                                    gst_tax_total = vendor_product.get_tax_amount(order_item.quantity)
                                    # tax_classes = product.intra_state_taxes.all()
                                    # for tax_class in tax_classes:
                                    #     gst_tax_rate_cgstn = tax_class.tax_percent
                                    #     gst_tax_rate_sgstn = tax_class.tax_percent
                                    #     gst_tax_cgstn = round_decimal(
                                    #         order_item.quantity * discount_price * tax_class.get_tax_percent() /
                                    #         decimal.Decimal(100))
                                    #     gst_tax_sgstn = round_decimal(
                                    #         order_item.quantity * discount_price * tax_class.get_tax_percent() /
                                    #         decimal.Decimal(100))
                                    #     gst_tax_total = gst_tax_cgstn + gst_tax_sgstn
                                    #     break
                                    tax_class_title = default_if_none(order.shipping_state_name, "State") + " GST"
                                else:
                                    vendor_product.set_intra_state_tax_strategy(False)
                                    splits=vendor_product.get_tax_split(order_item.quantity)
                                    for tax_class, tax_amt in splits:
                                        assert len(splits) == 1
                                        gst_tax_rate_igstn = tax_class.tax_percent
                                        gst_tax_igstn = tax_amt
                                    gst_tax_total = vendor_product.get_tax_amount(order_item.quantity)

                                    # tax_classes = product.inter_state_taxes.all()
                                    # for tax_class in tax_classes:
                                    #     gst_tax_rate_igstn = tax_class.tax_percent
                                    #     gst_tax_igstn = round_decimal(
                                    #         order_item.quantity * discount_price * tax_class.get_tax_percent() /
                                    #         decimal.Decimal(100))
                                    #     gst_tax_total = gst_tax_igstn
                                    #     break
                                    tax_class_title = "IGSTN"

                                additional_info = {
                                    "SELLER_TIN": order.vendor_tin,
                                    "INVOICE_NUMBER": order.id,
                                    "INVOICE_DATE": order.created.strftime("%d%b%Y").upper(),
                                    "ESUGAM_NUMBER": "",
                                    "ITEM_CATEGORY": product.categories.first().name,
                                    "PACKING_TYPE": "Box",
                                    "PICKUP_TYPE": "SL",
                                    "RETURN_TYPE": "SL",
                                    "PICKUP_LOCATION_CODE": "Seller",
                                    "SELLER_GSTIN": order.vendor_gst_registration_no,
                                    "GST_HSN": product.hsn_code.title if product.hsn_code else "",
                                    "GST_ERN": "",
                                    "GST_TAX_NAME": tax_class_title,
                                    "GST_TAX_BASE": round(float(order.get_total_excl_tax()), 2),
                                    "DISCOUNT": float(0.0),
                                    "GST_TAX_RATE_CGSTN": float(gst_tax_rate_cgstn),
                                    "GST_TAX_RATE_SGSTN": float(gst_tax_rate_sgstn),
                                    "GST_TAX_RATE_IGSTN": float(gst_tax_rate_igstn),
                                    "GST_TAX_TOTAL": float(order_item.tax_amount),
                                    "GST_TAX_CGSTN": float(gst_tax_cgstn),
                                    "GST_TAX_SGSTN": float(gst_tax_sgstn),
                                    "GST_TAX_IGSTN": float(gst_tax_igstn)
                                }
                                item_description += order_item.title
                                weight += order_item.total_weight_in_grams

                            child_forms.append(SingleItemInfoForm(initial=additional_info))

                            order_weight = round(weight / 1000.0, 1)

                        elif order_items.count() > 1:
                            multi_seller_info = {}
                            weight = 0
                            for order_item in order_items:
                                product = order_item.vendor_product.product
                                vendor_product = order_item.vendor_product
                                vendor = order.vendor

                                gst_tax_rate_cgstn = decimal.Decimal('0.0')
                                gst_tax_rate_sgstn = decimal.Decimal('0.0')
                                gst_tax_rate_igstn = decimal.Decimal('0.0')
                                gst_tax_total = decimal.Decimal('0.0')
                                gst_tax_cgstn = decimal.Decimal('0.0')
                                gst_tax_sgstn = decimal.Decimal('0.0')
                                gst_tax_igstn = decimal.Decimal('0.0')
                                tax_class_title = ""


                                if order.shipping_state.iso_code == order.vendor_state_id:

                                    vendor_product.set_intra_state_tax_strategy(True)
                                    splits=vendor_product.get_tax_split(order_item.quantity)
                                    cnt= 1
                                    for tax_class, tax_amt in splits:
                                        assert len(splits) == 2
                                        if cnt == 1:
                                            gst_tax_rate_cgstn = tax_class.tax_percent
                                            gst_tax_cgstn = tax_amt
                                        else:
                                            gst_tax_rate_sgstn = tax_class.tax_percent
                                            gst_tax_sgstn = tax_amt
                                        cnt+=1
                                    gst_tax_total = vendor_product.get_tax_amount(order_item.quantity)
                                    tax_class_title = default_if_none(order.shipping_state_name, "State") + " GST"
                                else:
                                    vendor_product.set_intra_state_tax_strategy(False)
                                    splits=vendor_product.get_tax_split(order_item.quantity)
                                    for tax_class, tax_amt in splits:
                                        assert len(splits) == 1
                                        gst_tax_rate_igstn = tax_class.tax_percent
                                        gst_tax_igstn = tax_amt
                                    gst_tax_total = vendor_product.get_tax_amount(order_item.quantity)

                                    tax_class_title = "IGSTN"
                                # discount_price = vendor_product.price_excl_tax - (vendor_product.price_excl_tax *
                                #                                                   vendor_product.discount_percent /
                                #                                                   decimal.Decimal(100))

                                # if order.shipping_state.iso_code == order.vendor_state_id:
                                #     tax_classes = product.intra_state_taxes.all()
                                #     for tax_class in tax_classes:
                                #         gst_tax_rate_cgstn = tax_class.tax_percent
                                #         gst_tax_rate_sgstn = tax_class.tax_percent
                                #         gst_tax_cgstn = round_decimal(
                                #             order_item.quantity * discount_price * tax_class.get_tax_percent() /
                                #             decimal.Decimal(100))
                                #         gst_tax_sgstn = round_decimal(
                                #             order_item.quantity * discount_price * tax_class.get_tax_percent() /
                                #             decimal.Decimal(100))
                                #         gst_tax_total = gst_tax_cgstn + gst_tax_sgstn
                                #         break
                                #     tax_class_title = default_if_none(order.shipping_state_name, "State") + " GST"
                                # else:
                                #     tax_classes = product.inter_state_taxes.all()
                                #     for tax_class in tax_classes:
                                #         gst_tax_rate_igstn = tax_class.tax_percent
                                #         gst_tax_igstn = round_decimal(
                                #             order_item.quantity * discount_price * tax_class.get_tax_percent() /
                                #             decimal.Decimal(100))
                                #         gst_tax_total = gst_tax_igstn
                                #         break
                                #     tax_class_title = "IGSTN"

                                multi_seller_info = {
                                    "ITEM_DESCRIPTION": order_item.title,
                                    "ITEM_VALUE": order_item.item_total,
                                    "SELLER_TIN": order.vendor_tin,
                                    "INVOICE_NUMBER": order.id,
                                    "INVOICE_DATE": order.created.strftime("%d%b%Y").upper(),
                                    "ESUGAM_NUMBER": "",
                                    "ITEM_CATEGORY": product.categories.first().name,
                                    "SELLER_NAME": vendor.title,
                                    "SELLER_ADDRESS": (vendor.addressline1 + vendor.addressline2
                                                       + " " + vendor.city.name),
                                    "SELLER_STATE": vendor.state.name,
                                    "SELLER_PINCODE": vendor.zipcode,
                                    "SELLER_GSTIN": order.vendor_gst_registration_no,
                                    "GST_HSN": product.hsn_code.title if product.hsn_code else "",
                                    "GST_ERN": "",
                                    "GST_TAX_NAME": tax_class_title,
                                    "GST_TAX_BASE": round(float(order_item.item_total + order.shipping_charges), 2),
                                    "DISCOUNT": float(0.0),
                                    "GST_TAX_RATE_CGSTN": float(gst_tax_rate_cgstn),
                                    "GST_TAX_RATE_SGSTN": float(gst_tax_rate_sgstn),
                                    "GST_TAX_RATE_IGSTN": float(gst_tax_rate_igstn),
                                    "GST_TAX_TOTAL": float(order_item.tax_amount),
                                    "GST_TAX_CGSTN": float(gst_tax_cgstn),
                                    "GST_TAX_SGSTN": float(gst_tax_sgstn),
                                    "GST_TAX_IGSTN": float(gst_tax_igstn)
                                }
                                item_description += order_item.title
                                weight += order_item.total_weight_in_grams

                                child_forms.append(MultiSellerInfoForm(initial=multi_seller_info, prefix=order_item.id))

                            order_weight = round(weight / 1000.0, 1)

                        json_data = {
                            "AWB_NUMBER": track.tracking_or_waybill_no,
                            "ORDER_NUMBER": order.id,
                            "PRODUCT": track.payment_mode,
                            "CONSIGNEE": order.shipping_name,
                            "CONSIGNEE_ADDRESS1": order.shipping_address_1,
                            "CONSIGNEE_ADDRESS2": default_if_none(order.shipping_address_2, ""),
                            "CONSIGNEE_ADDRESS3": "",
                            "DESTINATION_CITY": order.shipping_city_name,
                            "PINCODE": order.shipping_zip,
                            "STATE": order.shipping_state_name,
                            "MOBILE": order.phone,
                            "TELEPHONE": order.phone,
                            "ITEM_DESCRIPTION": item_description,
                            "PIECES": 1,
                            "COLLECTABLE_VALUE": round(float(order.balance_payable_by_payment_method), 2)
                            if track.payment_mode == TrackingOrWayBillNumber.COD else "0",
                            "DECLARED_VALUE": round(float(order.order_total), 2),
                            "ACTUAL_WEIGHT": order_weight,
                            "VOLUMETRIC_WEIGHT": 0,
                            "LENGTH": 0,
                            "BREADTH": 10,
                            "HEIGHT": 10,
                            "PICKUP_NAME": default_if_none(order.vendor_exact_business_name, order.vendor_title),
                            "PICKUP_ADDRESS_LINE1": order.vendor_addressline1 + " " + default_if_none(
                                order.vendor_addressline2, ""),
                            "PICKUP_ADDRESS_LINE2": order.vendor_city.name + " " + order.vendor_state_id,
                            "PICKUP_PINCODE": order.vendor_zipcode,
                            "PICKUP_PHONE": order.vendor.phone_number,
                            "PICKUP_MOBILE": order.vendor.contact_person_phone,
                            "RETURN_NAME": company_profile.title,
                            "RETURN_ADDRESS_LINE1": company_profile.address_1,
                            "RETURN_ADDRESS_LINE2": company_profile.address_2,
                            "RETURN_PINCODE": company_profile.zip,
                            "RETURN_PHONE": company_profile.phone_2,
                            "RETURN_MOBILE": company_profile.phone_1,
                            "ADDONSERVICE": "",
                            "DG_SHIPMENT": "False",
                        }
                        shipment_forms.append(
                            (ForwardShipmentForm(initial=json_data, prefix='%s' % order.id), child_forms))
                else:
                    json_input = []

                    if all(form.is_valid() for form, child_forms in shipment_forms) \
                            and all(form.is_valid() for form in child_forms):
                        for form, child_forms in shipment_forms:
                            cleaned_data = form.cleaned_data
                            additional_info = {}
                            if len(child_forms) == 1:
                                for child_form in child_forms:
                                    child_cleaned_data = child_form.cleaned_data
                                    additional_info = {
                                        "SELLER_TIN": child_cleaned_data.get("SELLER_TIN"),
                                        "INVOICE_NUMBER": child_cleaned_data.get("INVOICE_NUMBER"),
                                        "INVOICE_DATE": child_cleaned_data.get("INVOICE_DATE"),
                                        "ESUGAM_NUMBER": child_cleaned_data.get("ESUGAM_NUMBER"),
                                        "ITEM_CATEGORY": child_cleaned_data.get("ITEM_CATEGORY"),
                                        "PACKING_TYPE": child_cleaned_data.get("PACKING_TYPE"),
                                        "PICKUP_TYPE": child_cleaned_data.get("PICKUP_TYPE"),
                                        "RETURN_TYPE": child_cleaned_data.get("RETURN_TYPE"),
                                        "PICKUP_LOCATION_CODE": child_cleaned_data.get("PICKUP_LOCATION_CODE"),
                                        "SELLER_GSTIN": child_cleaned_data.get("SELLER_GSTIN"),
                                        "GST_HSN": child_cleaned_data.get("GST_HSN"),
                                        "GST_ERN": child_cleaned_data.get("GST_ERN"),
                                        "GST_TAX_NAME": child_cleaned_data.get("GST_TAX_NAME"),
                                        "GST_TAX_BASE": child_cleaned_data.get("GST_TAX_BASE"),
                                        "DISCOUNT": child_cleaned_data.get("DISCOUNT"),
                                        "GST_TAX_RATE_CGSTN": child_cleaned_data.get("GST_TAX_RATE_CGSTN"),
                                        "GST_TAX_RATE_SGSTN": child_cleaned_data.get("GST_TAX_RATE_SGSTN"),
                                        "GST_TAX_RATE_IGSTN": child_cleaned_data.get("GST_TAX_RATE_IGSTN"),
                                        "GST_TAX_TOTAL": child_cleaned_data.get("GST_TAX_TOTAL"),
                                        "GST_TAX_CGSTN": child_cleaned_data.get("GST_TAX_CGSTN"),
                                        "GST_TAX_SGSTN": child_cleaned_data.get("GST_TAX_SGSTN"),
                                        "GST_TAX_IGSTN": child_cleaned_data.get("GST_TAX_IGSTN")
                                    }
                                    break
                            if len(child_forms) > 1:
                                multi_seller_info = []
                                for child_form in child_forms:
                                    child_cleaned_data = child_form.cleaned_data
                                    multi_seller_info.append({
                                        "ITEM_DESCRIPTION": child_cleaned_data.get(""),
                                        "ITEM_VALUE": child_cleaned_data.get(""),
                                        "SELLER_TIN": child_cleaned_data.get(""),
                                        "INVOICE_NUMBER": child_cleaned_data.get(""),
                                        "INVOICE_DATE": child_cleaned_data.get(""),
                                        "ESUGAM_NUMBER": "",
                                        "ITEM_CATEGORY": child_cleaned_data.get(""),
                                        "SELLER_NAME": child_cleaned_data.get(""),
                                        "SELLER_ADDRESS": child_cleaned_data.get(""),
                                        "SELLER_STATE": child_cleaned_data.get(""),
                                        "SELLER_PINCODE": child_cleaned_data.get(""),
                                        "SELLER_GSTIN": child_cleaned_data.get(""),
                                        "GST_HSN": child_cleaned_data.get(""),
                                        "GST_ERN": child_cleaned_data.get(""),
                                        "GST_TAX_NAME": child_cleaned_data.get(""),
                                        "GST_TAX_BASE": child_cleaned_data.get(""),
                                        "DISCOUNT": child_cleaned_data.get(""),
                                        "GST_TAX_RATE_CGSTN": child_cleaned_data.get(""),
                                        "GST_TAX_RATE_SGSTN": child_cleaned_data.get(""),
                                        "GST_TAX_RATE_IGSTN": child_cleaned_data.get(""),
                                        "GST_TAX_TOTAL": child_cleaned_data.get(""),
                                        "GST_TAX_CGSTN": child_cleaned_data.get(""),
                                        "GST_TAX_SGSTN": child_cleaned_data.get(""),
                                        "GST_TAX_IGSTN": child_cleaned_data.get("")
                                    })
                                additional_info = {
                                    "MULTI_SELLER_INFORMATION": multi_seller_info
                                }
                            json_input.append({
                                "AWB_NUMBER": cleaned_data.get("AWB_NUMBER"),
                                "ORDER_NUMBER": cleaned_data.get("ORDER_NUMBER"),
                                "PRODUCT": cleaned_data.get("PRODUCT"),
                                "CONSIGNEE": cleaned_data.get("CONSIGNEE"),
                                "CONSIGNEE_ADDRESS1": cleaned_data.get("CONSIGNEE_ADDRESS1"),
                                "CONSIGNEE_ADDRESS2": cleaned_data.get("CONSIGNEE_ADDRESS2"),
                                "CONSIGNEE_ADDRESS3": cleaned_data.get("CONSIGNEE_ADDRESS3"),
                                "DESTINATION_CITY": cleaned_data.get("DESTINATION_CITY"),
                                "PINCODE": cleaned_data.get("PINCODE"),
                                "STATE": cleaned_data.get("STATE"),
                                "MOBILE": cleaned_data.get("MOBILE"),
                                "TELEPHONE": cleaned_data.get("TELEPHONE"),
                                "ITEM_DESCRIPTION": cleaned_data.get("ITEM_DESCRIPTION"),
                                "PIECES": cleaned_data.get("PIECES"),
                                "COLLECTABLE_VALUE": cleaned_data.get("COLLECTABLE_VALUE"),
                                "DECLARED_VALUE": cleaned_data.get("DECLARED_VALUE"),
                                "ACTUAL_WEIGHT": cleaned_data.get("ACTUAL_WEIGHT"),
                                "VOLUMETRIC_WEIGHT": cleaned_data.get("VOLUMETRIC_WEIGHT"),
                                "LENGTH": cleaned_data.get("LENGTH"),
                                "BREADTH": cleaned_data.get("BREADTH"),
                                "HEIGHT": cleaned_data.get("HEIGHT"),
                                "PICKUP_NAME": cleaned_data.get("PICKUP_NAME"),
                                "PICKUP_ADDRESS_LINE1": cleaned_data.get("PICKUP_ADDRESS_LINE1"),
                                "PICKUP_ADDRESS_LINE2": cleaned_data.get("PICKUP_ADDRESS_LINE2"),
                                "PICKUP_PINCODE": cleaned_data.get("PICKUP_PINCODE"),
                                "PICKUP_PHONE": cleaned_data.get("PICKUP_PHONE"),
                                "PICKUP_MOBILE": cleaned_data.get("PICKUP_MOBILE"),
                                "RETURN_NAME": cleaned_data.get("RETURN_NAME"),
                                "RETURN_ADDRESS_LINE1": cleaned_data.get("RETURN_ADDRESS_LINE1"),
                                "RETURN_ADDRESS_LINE2": cleaned_data.get("RETURN_ADDRESS_LINE2"),
                                "RETURN_PINCODE": cleaned_data.get("RETURN_PINCODE"),
                                "RETURN_PHONE": cleaned_data.get("RETURN_PHONE"),
                                "RETURN_MOBILE": cleaned_data.get("RETURN_MOBILE"),
                                "ADDONSERVICE": cleaned_data.get("ADDONSERVICE"),
                                "DG_SHIPMENT": cleaned_data.get("DG_SHIPMENT"),
                                "ADDITIONAL_INFORMATION": additional_info
                            })
                        if len(json_input) > 0:
                            username = settings.ECOMEXPRESS_ID
                            password = settings.ECOMEXPRESS_KEY
                            conn = HTTPConnection("api.ecomexpress.in")
                            json_dump = json.dumps(json_input)
                            params = urllib.urlencode(
                                {"username": username, "password": password, "json_input": json_dump})
                            headers = {"Content-type": "application/x-www-form-urlencoded", "Accept": "text/plain"}
                            conn.request("POST", "/apiv3/manifest_awb/", body=params, headers=headers)
                            response = conn.getresponse()

                            data = response.read()
                            json_resp = None
                            try:
                                json_resp = json.loads(data)
                                if json_resp:
                                    if json_resp['shipments'][0]["success"]:
                                        messages.success(request, 'Shipment Updated Successfully. Result: %s' %
                                                         json_resp['shipments'][0]["reason"])

                                        shipment_forms = []
                                        child_forms = []
                                        shipment_create_form = ShipmentCreateForm()

                                        shipment = Shipment()

                                        trackingorwaybill = trackingorwaybills.first()
                                        order = orders.first()

                                        shipment.status = Shipment.PICKUP_REGISTERED
                                        shipment.courierpartner = trackingorwaybill.courierpartner
                                        shipment.trackingorwaybill = trackingorwaybill
                                        shipment.order = order
                                        shipment.created_by = request.user

                                        if payment_mode != TrackingOrWayBillNumber.REVERSE:
                                            shipment.shipment_type = Shipment.FORWARD

                                        shipment.save()

                                        trackingorwaybill.status = TrackingOrWayBillNumber.USED
                                        trackingorwaybill.save()

                                        order.airway_bill_no = trackingorwaybill.tracking_or_waybill_no
                                        order.status = Order.PROCESSED
                                        order.save()

                                    else:
                                        messages.error(request, 'Shipment Updated failure. Result: %s' %
                                                       json_resp['shipments'][0]["reason"])
                            except:
                                messages.error(request, 'Shipment Updated failure. Result: %s' % str(data))

            else:
                for es in exist_shipments:
                    shipment_create_form.add_error('', 'trackingorwaybill %s and order %s has already'
                                                       ' registered shipment' % (es.trackingorwaybill, es.order))
    else:
        shipment_create_form = ShipmentCreateForm()

    return render(request, template_name, locals())


def shipment_reverse(request, template_name='admin_dashboard/shipment_reverse.html'):
    allow_admin_users_only(request)
    rev_shipment_validate_form = None
    if request.method == 'POST':

        shipment_reverse_form = ShipmentReverseForm(request.POST, req_obj={'request': request})
        if shipment_reverse_form.is_valid():

            courierpartner = shipment_reverse_form.cleaned_data['courierpartner']
            payment_mode = shipment_reverse_form.cleaned_data['payment_mode']
            trackingorwaybill = shipment_reverse_form.cleaned_data['trackingorwaybill']
            order = shipment_reverse_form.cleaned_data['order']
            trackingorwaybill = TrackingOrWayBillNumber.objects.get(id=trackingorwaybill, payment_mode=payment_mode)
            order = Order.objects.get(id=order)
            return_order = OrderReturn.objects.get(order=order)
            if order and trackingorwaybill and return_order:
                try:
                    if trackingorwaybill and order:
                        Shipment.objects.get(trackingorwaybill=trackingorwaybill, order=order).distinct()
                        shipment_reverse_form.add_error('', 'Order %s and Tracking no %s already assigned shipment.')
                except Shipment.DoesNotExist:
                    username = settings.ECOMEXPRESS_ID
                    password = settings.ECOMEXPRESS_KEY

                    form_data_check = False
                    if request.POST.get('ORDER_NUMBER') is None or request.POST.get('ORDER_NUMBER') == "":
                        form_data_check = True

                    json_input = None

                    if form_data_check:
                        company_profile = CompanyProfile.objects.first()
                        order_items_ids = OrderReturnItem.objects.select_related('order_return', 'order') \
                            .filter(order_return=return_order, order=order).values('order_line__id')
                        order_items = OrderItem.objects.select_related('order').filter(id__in=order_items_ids,
                                                                                       order=order)

                        item_description = ""
                        weight = 0

                        if order_items.count() > 0:
                            order_item = order_items.first()
                            vendor_product = order_item.vendor_product
                            product = vendor_product.product
                            vendor = order.vendor

                            gst_tax_rate_cgstn = decimal.Decimal('0.0')
                            gst_tax_rate_sgstn = decimal.Decimal('0.0')
                            gst_tax_rate_igstn = decimal.Decimal('0.0')
                            gst_tax_total = decimal.Decimal('0.0')
                            gst_tax_cgstn = decimal.Decimal('0.0')
                            gst_tax_sgstn = decimal.Decimal('0.0')
                            gst_tax_igstn = decimal.Decimal('0.0')
                            tax_class_title = ""


                            if order.shipping_state.iso_code == order.vendor_state_id:

                                vendor_product.set_intra_state_tax_strategy(True)
                                splits=vendor_product.get_tax_split(order_item.quantity)
                                cnt= 1
                                for tax_class, tax_amt in splits:
                                    assert len(splits) == 2
                                    if cnt == 1:
                                        gst_tax_rate_cgstn = tax_class.tax_percent
                                        gst_tax_cgstn = tax_amt
                                    else:
                                        gst_tax_rate_sgstn = tax_class.tax_percent
                                        gst_tax_sgstn = tax_amt
                                    cnt+=1
                                gst_tax_total = vendor_product.get_tax_amount(order_item.quantity)
                                tax_class_title = default_if_none(order.shipping_state_name, "State") + " GST"
                            else:
                                vendor_product.set_intra_state_tax_strategy(False)
                                splits=vendor_product.get_tax_split(order_item.quantity)
                                for tax_class, tax_amt in splits:
                                    assert len(splits) == 1
                                    gst_tax_rate_igstn = tax_class.tax_percent
                                    gst_tax_igstn = tax_amt
                                gst_tax_total = vendor_product.get_tax_amount(order_item.quantity)
                                tax_class_title = "IGSTN"
                            # discount_price = vendor_product.price_excl_tax - (vendor_product.price_excl_tax *
                            #                                                   vendor_product.discount_percent /
                            #                                                   decimal.Decimal(100))

                            # if order.shipping_state.iso_code == order.vendor_state_id:
                            #     tax_classes = product.intra_state_taxes.all()
                            #     for tax_class in tax_classes:
                            #         gst_tax_rate_cgstn = tax_class.tax_percent
                            #         gst_tax_rate_sgstn = tax_class.tax_percent
                            #         gst_tax_cgstn = round_decimal(
                            #             order_item.quantity * discount_price * tax_class.get_tax_percent() /
                            #             decimal.Decimal(100))
                            #         gst_tax_sgstn = round_decimal(
                            #             order_item.quantity * discount_price * tax_class.get_tax_percent() /
                            #             decimal.Decimal(100))
                            #         gst_tax_total = gst_tax_cgstn + gst_tax_sgstn
                            #         break
                            #     tax_class_title = default_if_none(order.shipping_state_name, "State") + " GST"
                            # else:
                            #     tax_classes = product.inter_state_taxes.all()
                            #     for tax_class in tax_classes:
                            #         gst_tax_rate_igstn = tax_class.tax_percent
                            #         gst_tax_igstn = round_decimal(
                            #             order_item.quantity * discount_price * tax_class.get_tax_percent() /
                            #             decimal.Decimal(100))
                            #         gst_tax_total = gst_tax_igstn
                            #         break
                            #     tax_class_title = "IGSTN"

                            for order_item in order_items:
                                item_description += order_item.title + " "
                                weight += order_item.total_weight_in_grams

                            order_weight = round(weight / 1000.0, 1)

                            json_data = {
                                "AWB_NUMBER": trackingorwaybill.tracking_or_waybill_no,
                                "ORDER_NUMBER": order.id,
                                "PRODUCT": trackingorwaybill.payment_mode,
                                "REVPICKUP_NAME": order.shipping_name,
                                "REVPICKUP_ADDRESS1": order.shipping_address_1,
                                "REVPICKUP_ADDRESS2": default_if_none(order.shipping_address_2, ""),
                                "REVPICKUP_ADDRESS3": "",
                                "REVPICKUP_CITY": order.shipping_city_name,
                                "REVPICKUP_PINCODE": order.shipping_zip,
                                "REVPICKUP_STATE": order.shipping_state_name,
                                "REVPICKUP_MOBILE": order.phone,
                                "REVPICKUP_TELEPHONE": order.phone,
                                "PIECES": 1,
                                "COLLECTABLE_VALUE": 0,
                                "DECLARED_VALUE": order.order_total,
                                "ACTUAL_WEIGHT": order_weight,
                                "VOLUMETRIC_WEIGHT": 0,
                                "LENGTH": 0,
                                "BREADTH": 10,
                                "HEIGHT": 10,
                                "VENDOR_ID": "",
                                "DROP_NAME": company_profile.title,
                                "DROP_ADDRESS_LINE1": company_profile.address_1,
                                "DROP_ADDRESS_LINE2": default_if_none(company_profile.address_2, ""),
                                "DROP_PINCODE": company_profile.zip,
                                "DROP_MOBILE": company_profile.phone_1,
                                "DROP_PHONE": company_profile.phone_2,
                                "ITEM_DESCRIPTION": item_description,
                                "EXTRA_INFORMATION": "",
                                "DG_SHIPMENT": "False",
                                "SELLER_TIN": order.vendor_tin,
                                "INVOICE_NUMBER": order.id,
                                "INVOICE_DATE": order.created.strftime("%d-%b-%Y").upper(),
                                "ESUGAM_NUMBER": "",
                                "ITEM_CATEGORY": "",
                                "ITEM_VALUE": order.get_total(),
                                "PACKING_TYPE": "",
                                "PICKUP_TYPE": "RH",
                                "RETURN_TYPE": "RH",
                                "PICKUP_LOCATION_CODE": "WH",
                                "SELLER_GSTIN": order.vendor_gst_registration_no,
                                "GST_HSN": product.hsn_code.title if product.hsn_code else "",
                                "GST_ERN": "",
                                "GST_TAX_NAME": tax_class_title,
                                "GST_TAX_BASE": round(float(order.get_total_excl_tax()), 2),
                                "GST_TAX_RATE_CGSTN": gst_tax_rate_cgstn,
                                "GST_TAX_RATE_SGSTN": gst_tax_rate_sgstn,
                                "GST_TAX_RATE_IGSTN": gst_tax_rate_igstn,
                                "GST_TAX_TOTAL": gst_tax_total,
                                "GST_TAX_CGSTN": gst_tax_cgstn,
                                "GST_TAX_SGSTN": gst_tax_sgstn,
                                "GST_TAX_IGSTN": gst_tax_igstn,
                                "DISCOUNT": 0
                            }
                            rev_shipment_validate_form = ReverseShipmentValidateForm(initial=json_data)

                    else:
                        rev_shipment_validate_form = ReverseShipmentValidateForm(request.POST)
                        if rev_shipment_validate_form.is_valid():
                            cleaned_data = rev_shipment_validate_form.cleaned_data

                            json_input = {
                                "ECOMEXPRESS-OBJECTS": {
                                    "SHIPMENT": {
                                        "AWB_NUMBER": cleaned_data.get("AWB_NUMBER"),
                                        "ORDER_NUMBER": cleaned_data.get("ORDER_NUMBER"),
                                        "PRODUCT": cleaned_data.get("PRODUCT"),
                                        "REVPICKUP_NAME": cleaned_data.get("REVPICKUP_NAME"),
                                        "REVPICKUP_ADDRESS1": cleaned_data.get("REVPICKUP_ADDRESS1"),
                                        "REVPICKUP_ADDRESS2": cleaned_data.get("REVPICKUP_ADDRESS2"),
                                        "REVPICKUP_ADDRESS3": cleaned_data.get("REVPICKUP_ADDRESS3"),
                                        "REVPICKUP_CITY": cleaned_data.get("REVPICKUP_CITY"),
                                        "REVPICKUP_PINCODE": cleaned_data.get("REVPICKUP_PINCODE"),
                                        "REVPICKUP_STATE": cleaned_data.get("REVPICKUP_STATE"),
                                        "REVPICKUP_MOBILE": cleaned_data.get("REVPICKUP_TELEPHONE"),
                                        "REVPICKUP_TELEPHONE": cleaned_data.get(""),
                                        "PIECES": cleaned_data.get("PIECES"),
                                        "COLLECTABLE_VALUE": cleaned_data.get("COLLECTABLE_VALUE"),
                                        "DECLARED_VALUE": cleaned_data.get("DECLARED_VALUE"),
                                        "ACTUAL_WEIGHT": cleaned_data.get("ACTUAL_WEIGHT"),
                                        "VOLUMETRIC_WEIGHT": cleaned_data.get("VOLUMETRIC_WEIGHT"),
                                        "LENGTH": cleaned_data.get("LENGTH"),
                                        "BREADTH": cleaned_data.get("BREADTH"),
                                        "HEIGHT": cleaned_data.get("HEIGHT"),
                                        "VENDOR_ID": cleaned_data.get("VENDOR_ID"),
                                        "DROP_NAME": cleaned_data.get("DROP_NAME"),
                                        "DROP_ADDRESS_LINE1": cleaned_data.get("DROP_ADDRESS_LINE1"),
                                        "DROP_ADDRESS_LINE2": cleaned_data.get("DROP_ADDRESS_LINE2"),
                                        "DROP_PINCODE": cleaned_data.get("DROP_PINCODE"),
                                        "DROP_MOBILE": cleaned_data.get("DROP_MOBILE"),
                                        "ITEM_DESCRIPTION": cleaned_data.get("ITEM_DESCRIPTION"),
                                        "DROP_PHONE": cleaned_data.get("DROP_PHONE"),
                                        "EXTRA_INFORMATION": cleaned_data.get("EXTRA_INFORMATION"),
                                        "DG_SHIPMENT": cleaned_data.get("DG_SHIPMENT"),
                                        "ADDITIONAL_INFORMATION": {
                                            "SELLER_TIN": cleaned_data.get("SELLER_TIN"),
                                            "INVOICE_NUMBER": cleaned_data.get("INVOICE_NUMBER"),
                                            "INVOICE_DATE": cleaned_data.get("INVOICE_DATE"),
                                            "ESUGAM_NUMBER": cleaned_data.get("ESUGAM_NUMBER"),
                                            "ITEM_CATEGORY": cleaned_data.get("ITEM_CATEGORY"),
                                            "ITEM_VALUE": cleaned_data.get("ITEM_VALUE"),
                                            "PACKING_TYPE": cleaned_data.get("PACKING_TYPE"),
                                            "PICKUP_TYPE": cleaned_data.get("PICKUP_TYPE"),
                                            "RETURN_TYPE": cleaned_data.get("RETURN_TYPE"),
                                            "PICKUP_LOCATION_CODE": cleaned_data.get("PICKUP_LOCATION_CODE"),
                                            "SELLER_GSTIN": cleaned_data.get("SELLER_GSTIN"),
                                            "GST_HSN": cleaned_data.get("GST_HSN"),
                                            "GST_ERN": cleaned_data.get("GST_ERN"),
                                            "GST_TAX_NAME": cleaned_data.get("GST_TAX_NAME"),
                                            "GST_TAX_BASE": cleaned_data.get("GST_TAX_BASE"),
                                            "GST_TAX_RATE_CGSTN": cleaned_data.get("GST_TAX_RATE_CGSTN"),
                                            "GST_TAX_RATE_SGSTN": cleaned_data.get("GST_TAX_RATE_SGSTN"),
                                            "GST_TAX_RATE_IGSTN": cleaned_data.get("GST_TAX_RATE_IGSTN"),
                                            "GST_TAX_TOTAL": cleaned_data.get("GST_TAX_TOTAL"),
                                            "GST_TAX_CGSTN": cleaned_data.get("GST_TAX_CGSTN"),
                                            "GST_TAX_SGSTN": cleaned_data.get("GST_TAX_SGSTN"),
                                            "GST_TAX_IGSTN": cleaned_data.get("GST_TAX_IGSTN"),
                                            "DISCOUNT": cleaned_data.get("DISCOUNT")
                                        }
                                    }
                                }
                            }
                            if json_input:
                                conn = HTTPConnection("api.ecomexpress.in")
                                json_dump = json.dumps(json_input)
                                params = urllib.urlencode(
                                    {"username": username, "password": password, "json_input": json_dump})
                                headers = {"Content-type": "application/x-www-form-urlencoded", "Accept": "text/plain"}
                                conn.request("POST", "/apiv2/manifest_awb_rev_v2/", body=params, headers=headers)
                                response = conn.getresponse()

                                data = response.read()
                                json_resp = None
                                try:
                                    json_resp = json.loads(data)
                                    if json_resp:
                                        resp_obj = json_resp['RESPONSE-OBJECTS']

                                        if resp_obj['AIRWAYBILL-OBJECTS']["AIRWAYBILL"]['success']:
                                            messages.success(request,
                                                             'Reverse Shipment Updated Successfully. Result: %s' %
                                                             resp_obj['RESPONSE-COMMENT'])

                                            rev_shipment_validate_form = None
                                            shipment_reverse_form = ShipmentReverseForm()

                                            shipment = Shipment()

                                            shipment.status = Shipment.PICKUP_REGISTERED
                                            shipment.courierpartner = trackingorwaybill.courierpartner
                                            shipment.trackingorwaybill = trackingorwaybill
                                            shipment.order = order
                                            shipment.created_by = request.user

                                            if payment_mode == TrackingOrWayBillNumber.REVERSE:
                                                shipment.shipment_type = Shipment.REVERSE
                                            else:
                                                shipment.shipment_type = Shipment.FORWARD

                                            shipment.save()

                                            trackingorwaybill.status = TrackingOrWayBillNumber.USED
                                            trackingorwaybill.save()

                                            # TODO add field to OrderReturn Model
                                            # return_order.airway_bill_no = trackingorwaybill.tracking_or_waybill_no
                                            return_order.status = OrderReturn.APPROVED
                                            return_order.save()
                                        else:
                                            messages.error(request, 'Reverse shipment Updated failure. Result: %s' %
                                                           resp_obj['RESPONSE-COMMENT'])
                                except:
                                    messages.error(request, 'Reverse Shipment Updated failure. Result: %s' % str(data))

    else:
        shipment_reverse_form = ShipmentReverseForm()

    return render(request, template_name, locals())


def shipment_cancel(request, template_name='admin_dashboard/shipment_cancel.html'):
    allow_admin_users_only(request)

    if request.POST:
        shipment_cancel_form = ShipmentCancelForm(request.POST)
        if shipment_cancel_form.is_valid():
            shipment = shipment_cancel_form.cleaned_data['shipment']
            try:
                ShipmentCancelReason.objects.get(shipment=shipment, success=True)
                shipment_cancel_form.add_error('', 'This Shipment already Cancelled.')
            except ShipmentCancelReason.DoesNotExist:

                username = settings.ECOMEXPRESS_ID
                password = settings.ECOMEXPRESS_KEY

                tracking_waybill_no = shipment.trackingorwaybill.tracking_or_waybill_no

                if tracking_waybill_no:
                    conn = HTTPConnection("api.ecomexpress.in")
                    params = urllib.urlencode(
                        {"username": username, "password": password, "awbs": tracking_waybill_no})
                    headers = {"Content-type": "application/x-www-form-urlencoded", "Accept": "text/plain"}
                    conn.request("POST", "/apiv2/cancel_awb/", body=params, headers=headers)
                    response = conn.getresponse()

                    data = response.read()
                    json_resp = None
                    try:
                        json_resp = json.loads(data)
                        if json_resp:
                            for resp in json_resp:
                                shipment_cancel_reason = ShipmentCancelReason()
                                shipment_cancel_reason.shipment = shipment
                                shipment_cancel_reason.success = resp.get('success')
                                shipment_cancel_reason.reason = resp.get('reason')
                                shipment_cancel_reason.comments = shipment_cancel_form.cleaned_data.get('comments')
                                shipment_cancel_reason.cancelled_by = request.user
                                shipment_cancel_reason.save()
                                if resp.get('success'):
                                    messages.success(request, 'Shipment cancelled Successfully.')

                                    shipment.status = Shipment.CANCELLED
                                    shipment.save()
                                else:
                                    messages.error(request, '%s' % resp.get('reason'))
                    except:
                        messages.error(request, 'Shipment Cancel failure. Result: %s' % str(data))

    else:
        shipment_cancel_form = ShipmentCancelForm()

    return render(request, template_name, locals())


def shipments_details(request, template_name='admin_dashboard/shipments_details.html'):
    allow_admin_users_only(request)

    today = timezone.now()
    # this_month_start = TODAY + relativedelta(months=-1)

    from_date = today
    to_date = today

    if request.POST:
        shipment_manifest_filter_form = ShipmentManifestFilterForm(request.POST)
        if shipment_manifest_filter_form.is_valid():
            from_date = shipment_manifest_filter_form.cleaned_data['from_date']
            to_date = shipment_manifest_filter_form.cleaned_data['to_date']
    else:
        shipment_manifest_filter_form = ShipmentManifestFilterForm()

    from_date = from_date + relativedelta(hour=0, minute=0)
    to_date = to_date + relativedelta(hour=23, minute=59)

    order_ids = Shipment.objects.select_related('courierpartner', 'created_by').prefetch_related(
        Prefetch('created_by', queryset=User.objects.filter(is_staff=True, is_superuser=True))
    ).filter(created__gte=from_date, created__lte=to_date, shipment_type=Shipment.FORWARD).values('order__id', )

    state_qs = StateProvince.objects.select_related('country').all()
    orders = Order.objects.select_related('vendor', 'user', 'entry_tax', 'coupon', 'shipping_state', 'billing_state') \
        .prefetch_related(
        Prefetch('vendor_city', queryset=City.objects.select_related('state').all()),
        Prefetch('shipping_state', queryset=state_qs), Prefetch('billing_state', queryset=state_qs),
        Prefetch('user', queryset=User.objects.filter(is_active=True, is_staff=False, is_superuser=False))) \
        .filter(id__in=order_ids, status__in=[Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.COMPLETED])
    # filter by one month
    # .filter(order_date__gte=this_month_start + relativedelta(hour=0, minute=0),
    #         order_date__lte=TODAY + relativedelta(hour=23, minute=59),
    #         status__in=[Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.COMPLETED])
    # paginator
    # paginator = Paginator(order_qs, 25)  # Show 25 iyems per page
    #
    # page = request.GET.get('page')
    # if page == None:
    #     page = 1
    # orders = paginator.page(page)
    return render(request, template_name, locals())


def other_services(request, template_name='admin_dashboard/shipment_other_services.html'):
    allow_admin_users_only(request)

    return render(request, template_name, locals())


@csrf_exempt
def ecom_shipment_status_update(request):
    if request.POST:
        try:
            if 'json_input' in request.POST:
                payload = request.POST.get('json_input')
                json_input = None
                try:
                    json_input = json.loads(payload)
                except ValueError as e:
                    logger.exception("%s \n--- request obj ---%s" % (e.message, request))
                    json_response = {'awb': "",
                                     'status': False,
                                     'reason': 'ValueError. json_input: There is no payload here...!',
                                     'status_update_number': ""}
            else:
                json_input = request.POST

            if isinstance(json_input, dict):
                awb = json_input.get('awb')
                date_time = json_input.get('datetime')
                status = json_input.get('status')
                reason_code = json_input.get('reason_code')
                reason_code_number = json_input.get('reason_code_number')
                location = json_input.get('location')
                employee = json_input.get('Employee')
                status_update_number = json_input.get('status_update_number')
                order_number = json_input.get('order_number')
                city = json_input.get('city')
                ref_awb = json_input.get('ref_awb')

                username = request.POST.get('username')
                password = request.POST.get('password')
                user = authenticate(username=username, password=password)

                ecomexpress_user = None
                try:
                    ecomexpress_user = CourierPartnerUser.objects.get(user=user)
                except CourierPartnerUser.DoesNotExist:
                    pass

                if not ecomexpress_user:
                    json_response = {'awb': awb,
                                     'status': False,
                                     'reason': 'username or password is not valid.',
                                     'status_update_number': status_update_number}
                elif not awb or awb == '':
                    json_response = {'awb': awb,
                                     'status': False,
                                     'reason': 'awb number does not exist.',
                                     'status_update_number': status_update_number}
                elif not order_number or order_number == '':
                    json_response = {'awb': awb,
                                     'status': False,
                                     'reason': 'order_number does not exist.',
                                     'status_update_number': status_update_number}
                elif not reason_code or reason_code == '':
                    json_response = {'awb': awb,
                                     'status': False,
                                     'reason': 'reason_code does not exist.',
                                     'status_update_number': status_update_number}
                elif not reason_code_number or reason_code_number == '':
                    json_response = {'awb': awb,
                                     'status': False,
                                     'reason': 'reason_code_number does not exist.',
                                     'status_update_number': status_update_number}
                elif not employee or employee == '':
                    json_response = {'awb': awb,
                                     'status': False,
                                     'reason': 'Employee name does not exist.',
                                     'status_update_number': status_update_number}
                elif not status_update_number or status_update_number == '':
                    json_response = {'awb': awb,
                                     'status': False,
                                     'reason': 'status_update_number does not exist.',
                                     'status_update_number': status_update_number}
                else:
                    json_response = {'awb': awb,
                                     'status': True,
                                     'status_update_number': status_update_number}

                    shipment = None
                    try:
                        shipment = Shipment.objects.get(trackingorwaybill__tracking_or_waybill_no=awb,
                                                        order__id=order_number)
                    except Shipment.DoesNotExist:
                        json_response = {'awb': awb,
                                         'status': False,
                                         'reason': 'awb and order_number not matching.',
                                         'status_update_number': status_update_number}
                        pass

                    # for key, status_codes in Shipment.STATUS_CODES.items():
                    #     print Shipment.STATUS_CODES[key]
                    #     for k, codes in status_codes.items():
                    #         print status_codes[k]

                    if shipment and ecomexpress_user:
                        if shipment.shipment_type == Shipment.FORWARD:
                            forward_shipment_codes = Shipment.STATUS_CODES[Shipment.FORWARD_STATUS_CODES]

                            for k, codes in forward_shipment_codes.items():
                                if reason_code_number in codes:
                                    order = shipment.order
                                    if shipment.status == Shipment.IN_RTO and k == Shipment.DELIVERED:
                                        shipment.status = Shipment.RTO_DELIVERED

                                        order.status = Order.CANCELLED
                                    else:
                                        shipment.status = k

                                        if k == Shipment.PICKUP_DONE:
                                            order.status = Order.SHIPPED
                                        if k == Shipment.DELIVERED:
                                            order.status = Order.COMPLETED
                                            order.delivery_date = datetime.now()
                                            update_reward_points(order)


                                        send_sms_response_for_shipment_status(shipment, reason_code_number)

                                    order.save()
                                    break

                        if shipment.shipment_type == Shipment.REVERSE:
                            reverse_shipment_codes = Shipment.STATUS_CODES[Shipment.REVERSE_STATUS_CODES]

                            for k, codes in reverse_shipment_codes.items():
                                if reason_code_number in codes:
                                    shipment.status = k
                                    send_sms_response_for_shipment_status(shipment, reason_code_number)
                                    break

                        shipment.save()

                if not json_response.get('status'):
                    logger.exception("error while shipment status update pushing, awb %s, reason %s." %
                                     (json_response.get('awb', ''), json_response.get('reason')))

                return JsonResponse(json_response)
            else:
                json_response = {'awb': "",
                                 'status': False,
                                 'reason': 'json_input: There is no payload here...!',
                                 'status_update_number': ""}

            return JsonResponse(json_response)
        except Exception as e:
            logger.exception("%s \n--- request obj ---%s" % (e.message, request))
            return JsonResponse("%s" % e.message, safe=False)

    else:
        json_response = {'awb': '',
                         'status': False,
                         'reason': 'GET not allowed here',
                         'status_update_number': ''}
        logger.exception("error while shipment status update pushing, GET only allowed.")
        return JsonResponse(json_response)


def non_delivery_report_update(request, template_name='admin_dashboard/non_delivery_report_update.html'):
    allow_admin_users_only(request)

    if request.POST:
        non_delivery_report_data_form = NonDeliveryReportDataForm(request.POST)
        if non_delivery_report_data_form.is_valid():
            cleaned_data = non_delivery_report_data_form.cleaned_data
            shipment = cleaned_data['shipment']
            try:
                NonDeliveryReportData.objects.get(shipment=shipment, status=True)
                non_delivery_report_data_form.add_error('', 'This Shipment NDR Data already updated.')
            except NonDeliveryReportData.DoesNotExist:

                username = settings.ECOMEXPRESS_ID
                password = settings.ECOMEXPRESS_KEY

                tracking_waybill_no = shipment.trackingorwaybill.tracking_or_waybill_no

                if tracking_waybill_no:

                    json_input = [{"awb": tracking_waybill_no,
                                   "comments": cleaned_data.get("comments"),
                                   "instruction": cleaned_data.get("instruction")}]

                    json_dump = json.dumps(json_input)
                    conn = HTTPConnection("api.ecomexpress.in")
                    params = urllib.urlencode(
                        {"username": username, "password": password, "json_input": json_dump})
                    headers = {"Content-type": "application/x-www-form-urlencoded", "Accept": "text/plain"}
                    conn.request("POST", "/apiv2/ndr_resolutions/", body=params, headers=headers)
                    response = conn.getresponse()

                    data = response.read()
                    json_resp = None
                    try:
                        json_resp = json.loads(data)
                        if json_resp:
                            for resp in json_resp:
                                error = resp.get('error')
                                error_message = ""
                                for e in error:
                                    error_message += e + ", "
                                non_delivery_report_data = NonDeliveryReportData()
                                non_delivery_report_data.shipment = shipment
                                non_delivery_report_data.comments = cleaned_data.get('comments')
                                non_delivery_report_data.instruction = cleaned_data.get('instruction')
                                non_delivery_report_data.status = resp.get('status')
                                non_delivery_report_data.error_message = error_message
                                non_delivery_report_data.updated_by = request.user
                                non_delivery_report_data.save()
                                if resp.get('status'):
                                    messages.success(request, 'Shipment NDR Data updated Successfully.')
                                else:
                                    messages.error(request,
                                                   'Shipment NDR Data update failure. Results: %s' % error_message)
                    except:
                        messages.error(request, 'Shipment Cancel failure. Result: %s' % str(data))

    else:

        non_delivery_report_data_form = NonDeliveryReportDataForm()

    return render(request, template_name, locals())


def fetch_waybill_numbers(request, template_name='admin_dashboard/fetch_waybills.html'):
    allow_admin_users_only(request)

    if request.POST:
        fetch_waybills_form = FetchWayBillsForm(request.POST)
        if fetch_waybills_form.is_valid():
            cleaned_data = fetch_waybills_form.cleaned_data
            courierpartner = cleaned_data.get("courierpartner")
            waybill_type = cleaned_data.get("type")
            count = cleaned_data.get("count")

            if courierpartner.api_name == CourierPartner.ECOMEXPRESS:
                username = settings.ECOMEXPRESS_ID
                password = settings.ECOMEXPRESS_KEY

                conn = HTTPConnection("api.ecomexpress.in")
                params = urllib.urlencode(
                    {"username": username, "password": password, "count": count, "type": waybill_type})
                headers = {"Content-type": "application/x-www-form-urlencoded", "Accept": "text/plain"}
                conn.request("POST", "/apiv2/fetch_awb/", body=params, headers=headers)
                response = conn.getresponse()

                data = response.read()
                json_resp = None
                try:
                    json_resp = json.loads(data)
                    if json_resp:
                        awbs = json_resp.get("awb")
                        fetch_waybill = FetchWayBills()

                        fetch_waybill.courierpartner = courierpartner
                        fetch_waybill.count = count
                        fetch_waybill.type = waybill_type
                        fetch_waybill.success = json_resp.get("success")
                        fetch_waybill.awb = awbs
                        fetch_waybill.reference_id = json_resp.get("reference_id")
                        fetch_waybill.error = json_resp.get("error")
                        fetch_waybill.fetched_by = request.user

                        fetch_waybill.save()

                        if str(json_resp.get("success")).lower() == "yes":
                            for awb in awbs:
                                TrackingOrWayBillNumber.objects.create(
                                    courierpartner=courierpartner, payment_mode=waybill_type,
                                    tracking_or_waybill_no=awb,
                                    status=TrackingOrWayBillNumber.UNUSED)

                            messages.success(request, "Ecomexpress AWB number generated successfully. Ref id %s"
                                             % json_resp.get("reference_id"))
                        else:
                            errors = json_resp.get("error")
                            error_msg = ""
                            for e in errors:
                                error_msg += e + " "
                            messages.error(request, "Unsuccessful, %s" % error_msg)
                except:
                    messages.error(request, 'Unsuccessful. Result: %s' % str(data))

            else:
                messages.error(request, "Api's does not implemented.")

    else:

        fetch_waybills_form = FetchWayBillsForm()

    return render(request, template_name, locals())


def shipment_tracking(request, template_name='admin_dashboard/shipment_tracking.html'):
    allow_admin_users_only(request)

    result_list = []
    if request.POST:
        shipment_tracking_form = ShipmentTrackingForm(request.POST)
        if shipment_tracking_form.is_valid():
            cleaned_data = shipment_tracking_form.cleaned_data
            tracking_or_waybill_no = cleaned_data.get("tracking_or_waybill_no")
            tracking_or_waybill_nos = cleaned_data.get("tracking_or_waybill_nos")

            awb_nos = ""
            if tracking_or_waybill_no:
                for awb in tracking_or_waybill_no:
                    if len(awb_nos) > 0:
                        awb_nos += "," + awb
                    else:
                        awb_nos = awb
            else:
                awb_nos = tracking_or_waybill_nos

            if len(awb_nos) > 0:
                username = settings.ECOMEXPRESS_ID
                password = settings.ECOMEXPRESS_KEY

                conn = HTTPConnection("plapi.ecomexpress.in")
                params = urllib.urlencode(
                    {"username": username, "password": password, "awb": awb_nos})
                headers = {"Content-type": "application/x-www-form-urlencoded", "Accept": "text/plain"}
                conn.request("POST", "/track_me/api/mawbd/", body=params, headers=headers)
                response = conn.getresponse()

                data = response.read()
                try:
                    json_data = json.loads(xml_to_json(data))

                    ecomexpress_objects = json_data.get('ecomexpress-objects', None)
                    object = ecomexpress_objects.get('object', None)
                    ecom_objects = ecomexpress_objects.get('ecomexpress-objects', None)
                    if object:
                        objects = object.get('object', None)
                        if objects and len(objects) > 0:
                            shipment_info = {}
                            scans = []
                            for obj in objects:
                                if isinstance(obj['field'], list):
                                    field = obj['field']
                                    for o in field:
                                        sobjs = o.get('object')
                                        sobj_info = {}
                                        for sobj in sobjs:
                                            sobj_info.update({sobj.get('name', None): sobj.get('field')})
                                        scans.append(sobj_info)
                                else:
                                    shipment_info.update({obj.get('name', None): obj.get('field')})
                            result_list.append((shipment_info, scans))
                    if ecom_objects:
                        for ecom_obj in ecom_objects:
                            if ecom_obj:
                                objects = ecom_obj.get('object', None)
                                if objects and len(objects) > 0:
                                    shipment_info = {}
                                    scans = []
                                    for obj in objects:
                                        if isinstance(obj['field'], list):
                                            field = obj['field']
                                            for o in field:
                                                sobjs = o.get('object')
                                                sobj_info = {}
                                                for sobj in sobjs:
                                                    sobj_info.update({sobj.get('name', None): sobj.get('field')})
                                                scans.append(sobj_info)
                                        else:
                                            shipment_info.update({obj.get('name', None): obj.get('field')})
                                    result_list.append((shipment_info, scans))
                    # json_resp = json.loads(xml_to_json(data))
                except Exception as e:
                    messages.error(request, "Something went wrong... %s" % e.message)

    else:

        shipment_tracking_form = ShipmentTrackingForm()

    return render(request, template_name, locals())


def ecom_serviceable_pincodes(request, template_name='admin_dashboard/ecom_pincode_serviceable.html'):
    allow_admin_users_only(request)

    if request.POST:
        ecom_pincode_serviceable_filter_form = EcomPincodeServiceableFilterForm(request.POST)
        if ecom_pincode_serviceable_filter_form.is_valid():
            courierpartner = get_object_or_404(CourierPartner, api_name=CourierPartner.ECOMEXPRESS)

            cleaned_data = ecom_pincode_serviceable_filter_form.cleaned_data
            date = cleaned_data.get('date')
            state = cleaned_data.get('state')
            download_as_csv_only = cleaned_data.get('download_as_csv_only')
            if date:
                date = date.strftime('%Y-%m-%d')

            username = settings.ECOMEXPRESS_ID
            password = settings.ECOMEXPRESS_KEY

            conn = HTTPConnection("api.ecomexpress.in")

            parms = ""
            if date and state:
                params = urllib.urlencode({"username": username, "password": password, "date": date, "state": state})
                filename = str(state) + str(date)
            if date:
                params = urllib.urlencode({"username": username, "password": password, "date": date})
                filename = str(date)
            elif state:
                params = urllib.urlencode({"username": username, "password": password, "state": state})
                filename = str(state)
            else:
                params = urllib.urlencode({"username": username, "password": password})
                filename = "AllPinCodes"

            headers = {"Content-type": "application/x-www-form-urlencoded", "Accept": "text/plain"}
            conn.request("POST", "/apiv2/pincodes/", body=params, headers=headers)
            response = conn.getresponse()

            data = response.read()
            json_resp = None
            try:
                json_resp = json.loads(data)
                if json_resp:
                    if download_as_csv_only:
                        if len(json_resp) > 0:
                            return download_ecom_pincodes_to_csv_data(request, json_array=json_resp, filename=filename)
                    else:
                        if len(json_resp) > 0:
                            updated = 0
                            no_change = 0
                            created = 0
                            notexists = 0
                            extra_in_ecom = []

                            zipcode_qs = ZipCode.objects.all()
                            zipcode_dict = dict([(zipcode.zipcode, zipcode) for zipcode in zipcode_qs])

                            cp_zipcode_qs = CourierPartnerZipCode.objects.prefetch_related("zipcode", "courierpartner") \
                                .select_related('courierpartner').filter(courierpartner=courierpartner)
                            cp_zipcode_dict = dict([(cpz.zipcode, cpz) for cpz in cp_zipcode_qs])

                            for zc in json_resp:

                                pincode = str(zc.get("pincode"))
                                active = zc.get("active")
                                dccode = zc.get("dccode")
                                route = zc.get("route")
                                city_code = zc.get("city_code")
                                state_code = zc.get("state_code")
                                city = zc.get("city")
                                state = zc.get("state")
                                date_of_discontinuance = zc.get("date_of_discontinuance")

                                if pincode in zipcode_dict:
                                    zipcode = zipcode_dict[pincode]
                                    if zipcode in cp_zipcode_dict:
                                        cpz = cp_zipcode_dict[zipcode]

                                        update_fields = []
                                        is_changed_data = False

                                        if cpz.active != active:
                                            cpz.active = active
                                            update_fields.append('active')
                                            is_changed_data = True

                                        if cpz.dccode != dccode:
                                            cpz.dccode = dccode
                                            update_fields.append('dccode')
                                            is_changed_data = True

                                        if cpz.route != route:
                                            cpz.route = route
                                            update_fields.append('route')
                                            is_changed_data = True

                                        if cpz.city_code != city_code:
                                            cpz.city_code = city_code
                                            update_fields.append('city_code')
                                            is_changed_data = True

                                        if cpz.state_code != state_code:
                                            cpz.state_code = state_code
                                            update_fields.append('state_code')
                                            is_changed_data = True

                                        if cpz.city != city:
                                            cpz.city = city
                                            update_fields.append('city')
                                            is_changed_data = True

                                        if cpz.state != state:
                                            cpz.state = state
                                            update_fields.append('state')
                                            is_changed_data = True

                                        if cpz.date_of_discontinuance != date_of_discontinuance:
                                            cpz.date_of_discontinuance = date_of_discontinuance
                                            update_fields.append('date_of_discontinuance')
                                            is_changed_data = True

                                        if is_changed_data:
                                            cpz.save(update_fields=update_fields)
                                            updated += 1
                                        else:
                                            no_change += 1
                                    else:
                                        CourierPartnerZipCode.objects.create(
                                            courierpartner=courierpartner, zipcode=zipcode, route=zc.get("route"),
                                            pincode=pincode, active=zc.get("active"),
                                            date_of_discontinuance=zc.get("date_of_discontinuance"),
                                            state_code=zc.get("state_code"), city_code=zc.get("city_code"),
                                            state=zc.get("state"), city=zc.get("city"),
                                            dccode=zc.get("dccode")
                                        )
                                        created += 1
                                else:
                                    CourierPartnerZipCode.objects.create(
                                        courierpartner=courierpartner, route=zc.get("route"),
                                        pincode=pincode, active=zc.get("active"),
                                        date_of_discontinuance=zc.get("date_of_discontinuance"),
                                        state_code=zc.get("state_code"), city_code=zc.get("city_code"),
                                        state=zc.get("state"), city=zc.get("city"),
                                        dccode=zc.get("dccode")
                                    )
                                    created += 1
                                    extra_in_ecom.append(pincode)
                                    notexists += 1
                            messages.info(request, "%s code(s) extra in ecomexpress.\n%s"
                                          % (notexists, str(json.dumps(extra_in_ecom))))

                            messages.success(request, "Ecomexpress %s pincodes added. \n%s pincodes updated. "
                                                      "\n%s pincodes no change. Of %s pincodes Successfully."
                                             % (created, updated, no_change, len(json_resp)))
                        else:
                            messages.error(request, "No pincode updated")
            except:
                messages.error(request, 'Unsuccessful. Result: %s' % str(data))

    else:

        ecom_pincode_serviceable_filter_form = EcomPincodeServiceableFilterForm()

    return render(request, template_name, locals())


def download_ecom_pincodes_to_csv_data(request, json_array, filename):
    # response content type
    response = HttpResponse(content_type='text/csv')
    # decide the file name
    response['Content-Disposition'] = 'attachment; filename="%s_pincodes.csv"' % filename

    writer = csv.writer(response, csv.excel)
    response.write(u'\ufeff'.encode('utf8'))

    # write the headers
    writer.writerow([
        smart_str(u"pincode"),
        smart_str(u"city"),
        smart_str(u"state"),
        smart_str(u"active"),
        smart_str(u"route"),
        smart_str(u"city_code"),
        smart_str(u"state_code"),
        smart_str(u"dccode"),
        smart_str(u"date_of_discontinuance"),
    ])

    for zc in json_array:
        pincode = zc.get("pincode")
        city = zc.get("city")
        state = zc.get("state")
        active = zc.get("active")
        route = zc.get("route")
        city_code = zc.get("city_code")
        state_code = zc.get("state_code")
        dccode = zc.get("dccode")
        date_of_discontinuance = zc.get("date_of_discontinuance")

        writer.writerow([
            smart_str(pincode),
            smart_str(city),
            smart_str(state),
            smart_str(active),
            smart_str(route),
            smart_str(city_code),
            smart_str(state_code),
            smart_str(dccode),
            smart_str(date_of_discontinuance),
        ])
    return response


def download_order_shipment_manifest(request, pk):
    allow_admin_users_only(request)
    order_id = pk
    # response content type
    response = HttpResponse(content_type='text/csv')
    # decide the file name
    response['Content-Disposition'] = 'attachment; filename="order_#%s_manifest.csv"' % order_id

    writer = csv.writer(response, csv.excel)
    response.write(u'\ufeff'.encode('utf8'))

    # write the headers

    writer.writerow([smart_str("Example Store Pickup Manifest"), ])
    writer.writerow([
        smart_str(u"Sl No"),
        smart_str(u"Courier Name"),
        smart_str(u"AWB"),
        smart_str(u"Order No"),
        smart_str(u"Vendor Name"),
        smart_str(u"Pickup Address"),
        smart_str(u"Order Through"),
        smart_str(u"Customer Name"),
        smart_str(u"Destination Address"),
        smart_str(u"Signature"),
    ])

    try:
        order = Order.objects.get(id=order_id)
        shipment = Shipment.objects.get(order=order)
        if order:
            writer.writerow([
                smart_str("1"),
                smart_str(shipment.courierpartner.name),
                smart_str(shipment.trackingorwaybill.tracking_or_waybill_no),
                smart_str(order.id),
                smart_str(default_if_none(order.vendor_exact_business_name, order.vendor_title)),
                smart_str(default_if_none(order.vendor_exact_business_name, order.vendor_title) + " "
                          + order.vendor_addressline1 + " " + default_if_none(order.vendor_addressline2, "") + " " +
                          default_if_none(order.vendor_city.name, "") + default_if_none(order.vendor.state.name, "") +
                          " - " + order.vendor_zipcode + " Ph : " + default_if_none(order.vendor.phone_number, "")
                          + ", " + default_if_none(order.vendor.contact_person_phone, "")),
                smart_str(SITE_NAME),
                smart_str(order.user.username),
                smart_str(order.shipping_name + " " + order.shipping_address_1 + " " +
                          default_if_none(order.shipping_address_2, "") + " " +
                          default_if_none(order.shipping_city_name, "") +
                          default_if_none(order.shipping_state_name, "") + " - " +
                          order.shipping_zip + " Ph : " + order.phone),
                smart_str(""),
            ])
    except Order.DoesNotExist:
        writer.writerow([
            smart_str("No Order found")
        ])
    except Shipment.DoesNotExist:
        writer.writerow([
            smart_str("No Shipment found")
        ])

    return response


class ShipmentLabelPDF(PDFTemplateView):
    template_name = 'admin_dashboard/shipping_label.html'
    cmd_options = {
        'margin-top': 3,
    }

    def get_filename(self):
        order_id = self.kwargs.get('order_id', None)
        return "shipment_label_for_order#%s.pdf" % str(order_id)

    def get_context_data(self, **kwargs):
        allow_admin_users_only(self.request)
        context = super(ShipmentLabelPDF, self).get_context_data(**kwargs)
        try:
            order = Order.objects.get(id=kwargs['order_id'])
            order_items = OrderItem.objects.filter(order=order)
            shipment = Shipment.objects.get(order=order)
            courierpartner_pincode = CourierPartnerZipCode.objects.filter(zipcode__zipcode=order.shipping_zip).first()
            company_profile = CompanyProfile.objects.first()
        except Exception as e:
            return context

        payment_mode = TrackingOrWayBillNumber.COD

        qty = 0
        weight = 0

        for oi in order_items:
            qty += oi.quantity
            weight += oi.total_weight_in_grams

        order_weight = round(weight / 1000.0, 1)

        barcode_writer = ImageWriter()
        ean = barcode.codex.Code128(u'%s' % shipment.trackingorwaybill.tracking_or_waybill_no, writer=barcode_writer)
        barcode_img = ean.save(settings.MEDIA_ROOT + 'barcode_temp/barcode', options={
            'module_width': 0.6, 'module_height': 12.0, 'quiet_zone': 6.5, 'font_size': 20, 'text_distance': 5.0,
            'background': 'white', 'foreground': 'black', 'write_text': True, 'text': ''})

        # file = open(settings.STATIC_ROOT + '/' + name + '.json', 'w')
        # file.write(json)
        # file.close()

        with open(barcode_img, "rb") as image_file:
            encoded_string = base64.b64encode(image_file.read())
            # print encoded_string

        if path.exists(barcode_img):
            os.remove(barcode_img)

        context['order'] = order
        context['shipment'] = shipment
        context['barcode_img'] = encoded_string
        context['qty'] = qty
        context['order_weight'] = order_weight
        context['company_profile'] = company_profile
        context['payment_mode'] = payment_mode
        context['courierpartner_pincode'] = courierpartner_pincode
        context['site_url'] = SITE_URL

        return context
