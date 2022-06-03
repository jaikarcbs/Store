import decimal
from datetime import datetime

from accounts.models import UserProfile
from catalog.models import (Category, City, DeliveryOption, EntryTax, HsnCode,
                            Product, ProductStockRecord, ProductStockSummary,
                            StateProvince, Taxclass, Vendor, VendorProduct,
                            ZipCode)
from coupon.models import Coupon
from dateutil.relativedelta import relativedelta
from django.contrib.auth.models import User
from django.core.exceptions import ObjectDoesNotExist
from django.db import models
from django.db.models import F
from django.utils.safestring import mark_safe
from django_extensions.db.models import TimeStampedModel, TitleDescriptionModel, TitleSlugDescriptionModel
from myecommshop import apps_models
from myecommshop.request_for_model import current_request
from myutils.decimal_utils import round_decimal
from django.conf import settings

# tomm., if we are supporting a new del api, it needs to get into this list ***
if settings.ECOMM_COUNTRY == "UK":
    DEL_API_ENUM = (('dhl_uk', 'DHL Parcel UK'), ('self', 'Self Delivery'))
else:
    DEL_API_ENUM = (('dunzo', 'Dunzo'), ('self', 'Self Delivery'))

# tomm., if we are supporting a new payment gateway api, it needs to get into this list ***
PG_API_ENUM = (('payumoney', 'Pay U Money'), ('paypal', 'Paypal'))

class OrderCancelReason(TitleDescriptionModel):
    """predefined cancel reassons setup by platform

    [description]

    Extends:
        TitleDescriptionModel
    """

    class Meta:
        verbose_name = "OrderCancelReason"
        verbose_name_plural = "OrderCancelReasons"

    def __str__(self):
        return self.title


class NoStockError(Exception):
    """out of stock exception class

    [description]

    Extends:
        Exception
    """

    def __init__(self, value):
        self.value = value

    def __str__(self):
        return repr(self.value)


class Cash_On_Delivery_Charges(TimeStampedModel):
    """cod charges at platform level

    -- at any point of time, there should only be one record
    -- [TODO] this charge percent needs to be customized at vendor level

    Extends:
        TimeStampedModel

    Variables:
        charge_percent {[type]} -- [description]
    """

    charge_percent = models.DecimalField(max_digits=5, decimal_places=2)


class BaseOrderInfo(TimeStampedModel):
    """canonical attributes for a order -- base class

    [description]

    Extends:
        TimeStampedModel

    Variables:
        email {[type]} -- [description]
        phone {[type]} -- [description]
        gst_no {[type]} -- [description]
        shipping_name {[type]} -- [description]
        shipping_phone_no {[type]} -- [description]
        shipping_address_1 {[type]} -- [description]
        shipping_address_2 {[type]} -- [description]
        shipping_city {[type]} -- [description]
        shipping_city_name {[type]} -- [description]
        shipping_state_name {[type]} -- [description]
        shipping_state {[type]} -- [description]
        shipping_county {[type]} -- [description]
        shipping_country {[type]} -- [description]
        shipping_zip {[type]} -- [description]
        billing_name {[type]} -- [description]
        billing_phone_no {[type]} -- [description]
        billing_address_1 {[type]} -- [description]
        billing_address_2 {[type]} -- [description]
        billing_city {[type]} -- [description]
        billing_city_name {[type]} -- [description]
        billing_state_name {[type]} -- [description]
        billing_state {[type]} -- [description]
        billing_county {[type]} -- [description]
        billing_country {[type]} -- [description]
        billing_zip {[type]} -- [description]
    """

    class Meta:
        abstract = True

    # contact info
    email = models.EmailField(max_length=255)
    phone = models.CharField(max_length=20)
    gst_no = models.CharField(max_length=50, blank=True, null=True)

    # shipping information
    shipping_name = models.CharField(max_length=100)
    shipping_phone_no = models.CharField(max_length=20, blank=True, null=True)
    shipping_address_1 = models.CharField(max_length=255)
    shipping_address_2 = models.CharField(
        max_length=255, blank=True, null=True)

    shipping_city = models.ForeignKey(
        City,
        related_name='+',
        blank=True,
        null=True,
        on_delete=models.PROTECT)
    shipping_city_name = models.CharField(
        max_length=255, blank=True, null=True)

    shipping_state_name = models.CharField(
        max_length=255, blank=True, null=True)
    shipping_state = models.ForeignKey(
        StateProvince,
        related_name='+',
        max_length=3,
        to_field="iso_code",
        on_delete=models.PROTECT,
        blank=True,
        null=True)

    shipping_county = models.CharField(max_length=100, blank=True, null=True)
    shipping_country = models.CharField(max_length=50)
    shipping_zip = models.CharField(max_length=10)

    # billing information
    billing_name = models.CharField(max_length=100)
    billing_phone_no = models.CharField(max_length=20, blank=True, null=True)
    billing_address_1 = models.CharField(max_length=255)
    billing_address_2 = models.CharField(max_length=255, blank=True)

    billing_city = models.ForeignKey(
        City,
        related_name='+',
        blank=True,
        null=True,
        on_delete=models.PROTECT)
    billing_city_name = models.CharField(max_length=255, blank=True, null=True)

    billing_state_name = models.CharField(
        max_length=255, blank=True, null=True)
    billing_state = models.ForeignKey(
        StateProvince,
        related_name='+',
        max_length=3,
        to_field="iso_code",
        on_delete=models.PROTECT,
        blank=True,
        null=True)

    billing_county = models.CharField(max_length=100, blank=True, null=True)
    billing_country = models.CharField(max_length=50)
    billing_zip = models.CharField(max_length=10)


def getOrderDocumentsPath(instance, filename):
    # file will be uploaded to MEDIA_ROOT/user_<id>/<filename>
    return 'orders/order_{0}/{1}'.format(instance.id, filename)


class ConsignStatus(TimeStampedModel, TitleDescriptionModel):
    """ consign statuses for a particular delivery api

    [description]

    Extends:
        TimeStampedModel
        TitleDescriptionModel

    Variables:
        code {[type]} -- [description]
        del_api_enum {[type]} -- [description]
        disp_ord {[type]} -- [description]
        milestone_type {[type]} -- [description]
    """

    code = models.CharField(max_length=50)
    del_api_enum = models.CharField(choices=DEL_API_ENUM, max_length=50)
    disp_ord = models.PositiveSmallIntegerField(default=0)
    milestone_type = models.CharField(
        choices=(('st', 'Start'), ('end', 'End'), ('opt', 'Optional')),
        max_length=10,
        blank=True,
        null=True)

    class Meta:
        verbose_name = "ConsignStatus"
        verbose_name_plural = "ConsignStatuss"

    def __str__(self):
        return self.title


class Order(BaseOrderInfo):
    """order details

    [description]

    Extends:
        BaseOrderInfo

    Variables:
        SUBMITTED {number} -- [description]
        PROCESSED {number} -- [description]
        SHIPPED {[type]} -- [description]
        CANCELLED {number} -- [description]
        COMPLETED {number} -- [description]
        DRAFT {number} -- [description]
        ORDER_STATUSES {tuple} -- [description]
        NET_BANKING_PAYMENT {str} -- [description]
        CREDIT_DEBIT_CARD_PAYMENT {str} -- [description]
        CASH_ON_DELIVERY {str} -- [description]
        PAYTM_WALLET {str} -- [description]
        PAYPAL_CHECKOUT {str} -- [description]
        PAYPAL_CREDIT_DEBIT_CARD {str} -- [description]
        PAYMENT_METHODS {tuple} -- [description]
        AWAITING_COLLECTION {number} -- [description]
        COLLECTED {number} -- [description]
        AT_DELIVERY_LOCATION {number} -- [description]
        OUT_FOR_DELIVERY {number} -- [description]
        DELIVERED {number} -- [description]
        PART_DELIVERED {number} -- [description]
        DELIVERY_ATTEMPTED {number} -- [description]
        DELAYED {number} -- [description]
        PLEASE_CALL {number} -- [description]
        AWAITING_DELIVERY {number} -- [description]
        CONSIGN_STATUSES {tuple} -- [description]
        DELIVERY_TYPES {tuple} -- [description]
        order_date {[type]} -- [description]
        delivery_date {[type]} -- [description]
        status {[type]} -- [description]
        ip_address {[type]} -- [description]
        user {[type]} -- [description]
        transaction_id {[type]} -- [description]
        vendor {[type]} -- [description]
        vendor_title {[type]} -- [description]
        vendor_exact_business_name {[type]} -- [description]
        vendor_state_id {[type]} -- [description]
        vendor_addressline1 {[type]} -- [description]
        vendor_addressline2 {[type]} -- [description]
        vendor_city {[type]} -- [description]
        vendor_zipcode {[type]} -- [description]
        vendor_tin {[type]} -- [description]
        vendor_tan {[type]} -- [description]
        vendor_cst {[type]} -- [description]
        vendor_gst_registration_no {[type]} -- [description]
        payment_method {[type]} -- [description]
        delivery_instructions {[type]} -- [description]
        cash_on_delivery_percent {[type]} -- [description]
        cash_on_delivery_charges {[type]} -- [description]
        shipping_chrg_type {[type]} -- [description]
        shipping_charges_slab_from_gms {[type]} -- [description]
        shipping_charges_slab_to_gms {[type]} -- [description]
        shipping_charges_slab_from_price {[type]} -- [description]
        shipping_charges_slab_to_price {[type]} -- [description]
        shipping_charges {[type]} -- [description]
        delivery_option {[type]} -- [description]
        delivery_option_title {[type]} -- [description]
        delivery_option_percent {[type]} -- [description]
        delivery_option_charges {[type]} -- [description]
        avail_credit {[type]} -- [description]
        availed_credit_amount {[type]} -- [description]
        entry_tax_percent {[type]} -- [description]
        entry_tax {[type]} -- [description]
        entry_tax_title {[type]} -- [description]
        entry_tax_amount {[type]} -- [description]
        balance_payable_by_payment_method {[type]} -- [description]
        order_total {[type]} -- [description]
        comments {[type]} -- [description]
        airway_bill_no {[type]} -- [description]
        is_payment_done {bool} -- [description]
        mihpayid {[type]} -- [description]
        payment_gateway_mode {[type]} -- [description]
        payment_gateway_status {[type]} -- [description]
        payment_gateway_type {[type]} -- [description]
        bank_ref_num {[type]} -- [description]
        payu_money_id {[type]} -- [description]
        error_code {[type]} -- [description]
        error_message {[type]} -- [description]
        is_paytm_payment_done {bool} -- [description]
        paytm_payment_txnid {[type]} -- [description]
        paytm_payment_banktxnid {[type]} -- [description]
        paytm_payment_bankname {[type]} -- [description]
        paytm_payment_respcode {[type]} -- [description]
        paytm_payment_paymentmode {[type]} -- [description]
        paytm_payment_gatewayname {[type]} -- [description]
        paytm_payment_merchant_id {[type]} -- [description]
        paytm_payment_respmsg {[type]} -- [description]
        paytm_payment_status {[type]} -- [description]
        coupon_code {[type]} -- [description]
        coupon {[type]} -- [description]
        coupon_discount_percent {[type]} -- [description]
        coupon_discount_amount {[type]} -- [description]
        coupon_discount_type {[type]} -- [description]
        coupon_applicable_total {[type]} -- [description]
        airway_bill_no_document {[type]} -- [description]
        airway_bill_no_doc_upload_by {[type]} -- [description]
        shipment_dispatch_document {[type]} -- [description]
        ship_doc_upload_by {[type]} -- [description]
        invoice_document {[type]} -- [description]
        inv_doc_upload_by {[type]} -- [description]
        courier_partner {[type]} -- [description]
        super_user_comments {[type]} -- [description]
        cancel_reason {[type]} -- [description]
        cancel_comments {[type]} -- [description]
        cancel_payment_txnid {[type]} -- [description]
        cancel_title {[type]} -- [description]
        order_edit_comments {[type]} -- [description]
        redeem_reward_points {[type]} -- [description]
        redeemed_reward_points {[type]} -- [description]
        visible_to_vendor {[type]} -- [description]
        carrier_code {[type]} -- [description]
        svc_code {[type]} -- [description]
        package_code {[type]} -- [description]
        paypal_auth_id {[type]} -- [description]
        paypal_order_id {[type]} -- [description]
        paypal_order_url {[type]} -- [description]
        used_buy_now_option {[type]} -- [description]
        consgn_status {[type]} -- [description]
        del_status {[type]} -- [description]
        delivery_choice {[type]} -- [description]
        svc_code {[type]} -- [description]
        del_api_enum {[type]} -- [description]
        exp_del_dt {[type]} -- [description]
        del_slot {[type]} -- [description]
        paypal_refund_url {[type]} -- [description]
        paypal_refund_total {[type]} -- [description]
    """

    # order status *********
    SUBMITTED = 1
    PROCESSED = 2
    SHIPPED = 3  # can consider this as complete status or do we need a new status for complete ???
    CANCELLED = 4
    COMPLETED = 5
    DRAFT = 6
    ORDER_STATUSES = (
        (DRAFT, 'Draft'),
        (SUBMITTED, 'Submitted'),
        (PROCESSED, 'Processed'),
        (SHIPPED, 'Shipped'),
        (CANCELLED, 'Cancelled'),
        (COMPLETED, 'Completed'), )

    # payment opts *********
    NET_BANKING_PAYMENT = 'net_banking'
    CREDIT_DEBIT_CARD_PAYMENT = 'credit_or_debit_card'
    CASH_ON_DELIVERY = 'cod'
    STORE_CREDIT = 'store_credit'
    PAYTM_WALLET = 'paytm_wallet'
    PAYPAL_CHECKOUT = 'paypal_checkout'
    PAYPAL_CREDIT_DEBIT_CARD = 'paypal_debit_or_credit'


    PAYMENT_METHODS = (
        (NET_BANKING_PAYMENT, 'Net Banking'),
        (CREDIT_DEBIT_CARD_PAYMENT, 'Credit / Debit Card'),
        (CASH_ON_DELIVERY, 'Cash on Delivery'),
        (PAYPAL_CHECKOUT, 'Paypal Checkout'),
        (STORE_CREDIT, 'Customer Credit'),
        (PAYPAL_CREDIT_DEBIT_CARD, 'Paypal Credit / Debit Card'), )

    # (PAYTM_WALLET, 'Paytm Wallet'), )

    # commenting out this section --- this needs to be moved out to a lookup table -- consgn status model
    # AWAITING_COLLECTION = 1
    # COLLECTED = 2
    # AT_DELIVERY_LOCATION = 3
    # OUT_FOR_DELIVERY = 4
    # DELIVERED = 5
    # PART_DELIVERED = 6
    # DELIVERY_ATTEMPTED = 7
    # DELAYED = 8
    # PLEASE_CALL = 9
    # AWAITING_DELIVERY = 10

    # CONSIGN_STATUSES = ((AWAITING_COLLECTION, 'Awaiting Collection'),
    #                     (COLLECTED, 'Collected'),
    #                     (AT_DELIVERY_LOCATION, 'At Delivery Location'),
    #                     (OUT_FOR_DELIVERY, 'Out For Delivery'),
    #                     (DELIVERED, 'Delivered'),
    #                     (PART_DELIVERED, 'Part Delivered'),
    #                     (DELIVERY_ATTEMPTED, 'Delivery Attempted'),
    #                     (DELAYED, 'Delayed'),
    #                     (PLEASE_CALL, 'Please Call'),
    #                     (AWAITING_DELIVERY, 'Awaiting Delivery'),
    #                     )

    # DELIVERY_TYPES = (("DT01", "Signed for by consignee"),
    #                   ("DT02", "Secure Location – In the Porch"),
    #                   ("DT03", "Secure Location – Behind The Gate"),
    #                   ("DT04", "Secure Location – In the shed"),
    #                   ("DT05", "Secure Location – In the garage"),
    #                   ("DT06", "Secure Location – With porter/caretaker"),
    #                   ("DT07", "Secure Location – In conservatory"),
    #                   ("DT08", "Secure Location – In greenhouse"),
    #                   ("DT09", "Other Secure Location"),
    #                   ("DT10", "Left with neighbour"),
    #                   ("DT11", "Recipient Specified Delivery"),
    #                   )

    order_date = models.DateTimeField(auto_now_add=True)
    delivery_date = models.DateTimeField(blank=True)
    status = models.IntegerField(choices=ORDER_STATUSES, default=SUBMITTED)
    ip_address = models.GenericIPAddressField()

    # last_updated = models.DateTimeField(auto_now=True)
    user = models.ForeignKey(
        User, null=True, related_name='+', on_delete=models.SET_NULL)
    transaction_id = models.CharField(max_length=50)

    # vendor related info ******************
    vendor = models.ForeignKey(
        Vendor, blank=True, null=True, on_delete=models.CASCADE)
    vendor_title = models.CharField(max_length=255, blank=True, null=True)
    vendor_exact_business_name = models.CharField(
        max_length=255, blank=True, null=True)
    vendor_state_id = models.CharField(max_length=2, blank=True, null=True)

    vendor_addressline1 = models.CharField(
        max_length=100, blank=True, null=True)
    vendor_addressline2 = models.CharField(
        max_length=100, blank=True, null=True)
    # vendor_state = models.ForeignKey(StateProvince, help_text="Used to determine Inter state Tax.", max_length=20, to_field="iso_code", blank=True, null=True)

    vendor_city = models.ForeignKey(
        City, blank=True, null=True, on_delete=models.PROTECT)

    vendor_zipcode = models.CharField(max_length=100, blank=True, null=True)

    vendor_tin = models.CharField(
        verbose_name='VAT / TIN', max_length=30, blank=True, null=True)
    vendor_tan = models.CharField(max_length=30, blank=True, null=True)
    vendor_cst = models.CharField(
        verbose_name='CST', max_length=50, blank=True, null=True)

    vendor_gst_registration_no = models.CharField(
        verbose_name='GST Registration No.',
        max_length=50,
        blank=True,
        null=True)
    # ************************************************

    payment_method = models.CharField(
        choices=PAYMENT_METHODS, max_length=50, blank=True, null=True)

    delivery_instructions = models.TextField(blank=True, null=True)
    # copy of cash on delivery charges **********************
    # 999.99
    cash_on_delivery_percent = models.DecimalField(
        max_digits=5, decimal_places=2, default=0.0, blank=True, null=True)
    # 99999.99
    cash_on_delivery_charges = models.DecimalField(
        max_digits=7, decimal_places=2, default=0.0, blank=True, null=True)
    # ****************************

    # copy of shipping slab and charges ****************

    shipping_chrg_type = models.CharField(max_length=20, blank=True, null=True)

    shipping_charges_slab_from_gms = models.IntegerField(
        default=0, blank=True, null=True)
    shipping_charges_slab_to_gms = models.IntegerField(
        default=0, blank=True, null=True)
    shipping_charges_slab_from_price = models.IntegerField(
        default=0, blank=True, null=True)
    shipping_charges_slab_to_price = models.IntegerField(
        default=0, blank=True, null=True)

    # 99999.99
    shipping_charges = models.DecimalField(
        max_digits=7, decimal_places=2, blank=True, null=True, default=0.0)
    # *********************************************

    # *********************************
    # delivery will be either
    # standard delivery  - normal shipping charges
    # or one of the other faster delivery options
    # since this is a faster delivery
    # it will be a percentage on standard delivery
    # *************************************
    delivery_option = models.ForeignKey(
        DeliveryOption, blank=True, null=True, on_delete=models.PROTECT)


    delivery_option_title = models.CharField(
        max_length=255, blank=True, null=True)
    delivery_option_percent = models.DecimalField(
        max_digits=5, decimal_places=2, default=0.0, blank=True)
    delivery_option_charges = models.DecimalField(
        default=0.0, max_digits=7, decimal_places=2, blank=True)

    avail_credit = models.BooleanField(default=False)
    availed_credit_amount = models.DecimalField(
        max_digits=9, decimal_places=2, default=0.0, blank=True, null=True)

    # this section is obsolete --- entry tax ----****************
    entry_tax_percent = models.DecimalField(
        max_digits=5, decimal_places=2, default=0.0, blank=True)
    entry_tax = models.ForeignKey(
        EntryTax, blank=True, null=True, on_delete=models.PROTECT)

    entry_tax_title = models.CharField(max_length=255, blank=True, null=True)
    entry_tax_amount = models.DecimalField(
        max_digits=9, decimal_places=2, default=0.0, blank=True, null=True)
    # --- entry tax ----****************

    balance_payable_by_payment_method = models.DecimalField(
        max_digits=9, decimal_places=2, default=0.00, blank=True, null=True)
    order_total = models.DecimalField(
        max_digits=9, decimal_places=2, default=0.0, blank=True)

    comments = models.TextField(blank=True, null=True)
    airway_bill_no = models.CharField(max_length=100, blank=True, null=True)

    payment_is_platform_level = models.BooleanField(default=False)
    # payment gateway related attributes ***************************
    is_payment_done = models.BooleanField(default=False)

    # txnid = models.CharField( max_length=255, blank=True, null=True)
    mihpayid = models.CharField(max_length=255, blank=True, null=True)
    # CC/DC/NB
    payment_gateway_mode = models.CharField(
        max_length=10, blank=True, null=True)
    # success/failure
    payment_gateway_status = models.CharField(
        max_length=30, blank=True, null=True)
    # **********
    payment_gateway_type = models.CharField(
        max_length=30, blank=True, null=True)
    bank_ref_num = models.CharField(max_length=50, blank=True, null=True)

    payu_money_id = models.CharField(max_length=50, blank=True, null=True)

    error_code = models.CharField(max_length=10, blank=True, null=True)
    error_message = models.CharField(max_length=255, blank=True, null=True)

    # Paytm payment gateway related info
    is_paytm_payment_done = models.BooleanField(default=False)
    paytm_payment_txnid = models.CharField(
        max_length=50, blank=True, null=True)
    paytm_payment_banktxnid = models.CharField(
        max_length=50, null=True, blank=True)
    paytm_payment_bankname = models.CharField(
        max_length=80, null=True, blank=True)
    paytm_payment_respcode = models.CharField(
        max_length=32, blank=True, null=True)
    paytm_payment_paymentmode = models.CharField(
        max_length=16, null=True, blank=True)
    paytm_payment_gatewayname = models.CharField(
        max_length=32, null=True, blank=True)
    paytm_payment_merchant_id = models.CharField(
        max_length=50, blank=True, null=True)
    paytm_payment_respmsg = models.TextField(
        max_length=250, blank=True, null=True)
    paytm_payment_status = models.CharField(
        max_length=32, blank=True, null=True)
    # ********************************************************

    # coupon code releated**************
    coupon_code = models.CharField(max_length=255, blank=True, null=True)
    coupon = models.ForeignKey(
        Coupon, blank=True, null=True, on_delete=models.PROTECT)

    coupon_discount_percent = models.DecimalField(
        max_digits=5, decimal_places=2, default=0.0)
    coupon_discount_amount = models.DecimalField(
        max_digits=9, decimal_places=2, default=0.0)
    coupon_discount_type = models.CharField(
        max_length=20, blank=True, null=True)
    coupon_applicable_total = models.DecimalField(
        max_digits=9, decimal_places=2, default=0.0)

    # admin related *********

    airway_bill_no_document = models.FileField(
        max_length=1024,
        blank=True,
        null=True,
        upload_to=getOrderDocumentsPath)
    airway_bill_no_doc_upload_by = models.ForeignKey(
        User,
        blank=True,
        null=True,
        related_name='+',
        on_delete=models.SET_NULL)

    shipment_dispatch_document = models.FileField(
        max_length=1024,
        blank=True,
        null=True,
        upload_to=getOrderDocumentsPath)
    ship_doc_upload_by = models.ForeignKey(
        User,
        blank=True,
        null=True,
        related_name='+',
        on_delete=models.SET_NULL)
    # ship_doc_upload_date = models.DateTimeField(blank=True,null=True)

    invoice_document = models.FileField(
        max_length=1024,
        blank=True,
        null=True,
        upload_to=getOrderDocumentsPath)
    inv_doc_upload_by = models.ForeignKey(
        User,
        blank=True,
        null=True,
        related_name='+',
        on_delete=models.SET_NULL)
    # inv_doc_upload_date = models.DateTimeField(blank=True,null=True)
    courier_partner = models.ForeignKey(
        "CourierPartner", blank=True, null=True, on_delete=models.PROTECT)
    super_user_comments = models.TextField(blank=True, null=True)

    cancel_reason = models.ForeignKey(
        OrderCancelReason,
        related_name='+',
        blank=True,
        null=True,
        on_delete=models.PROTECT)

    cancel_comments = models.CharField(max_length=1024, blank=True, null=True)
    cancel_payment_txnid = models.CharField(
        max_length=255, blank=True, null=True)
    cancel_title = models.CharField(max_length=255, blank=True, null=True)

    order_edit_comments = models.CharField(
        max_length=255, blank=True, null=True)

    redeem_reward_points = models.BooleanField(default=False)
    redeemed_reward_points = models.DecimalField(
        max_digits=9, decimal_places=2, default=0, blank=True, null=True)
    visible_to_vendor = models.BooleanField(default=False)

    # carrier_code = models.CharField(max_length=255, blank=True, null=True)
    # svc_code = models.CharField(max_length=255, blank=True, null=True)
    # package_code = models.CharField(max_length=255, blank=True, null=True)
    paypal_auth_id = models.CharField(max_length=255, blank=True, null=True)
    paypal_order_id = models.CharField(max_length=255, blank=True, null=True)
    paypal_order_url = models.CharField(max_length=255, blank=True, null=True)
    used_buy_now_option = models.BooleanField(default=False)

    # delivery api *******
    del_api_enum = models.CharField(choices=DEL_API_ENUM, max_length=50)
    # consign status --- latest values here --- history of consign statuses is also maintained to show tracking info
    cnsgn_status = models.ForeignKey(ConsignStatus,related_name='+', blank=True, null=True, on_delete=models.SET_NULL)
    cnsgn_status_dt = models.DateTimeField(blank=True,null=True)
    # delivery type
    del_type = models.ForeignKey('DelType',related_name='+', blank=True, null=True, on_delete=models.SET_NULL)
    del_type_dt = models.DateTimeField(blank=True,null=True)
    # del choices ***
    # Deliver to neighbour if no answer at doorstep
    # Deliver to doorstep only
    # Leave safe if no answer at doorstep
    del_choice = models.ForeignKey('DelChoice',related_name='+', blank=True, null=True, on_delete=models.SET_NULL)
    svc_code = models.ForeignKey('ServiceCode',related_name='+', blank=True, null=True, on_delete=models.SET_NULL)
    exp_del_dt = models.DateTimeField(blank=True, null=True)
    del_slot = models.ForeignKey('DelSlot', related_name='+', on_delete=models.CASCADE, blank=True, null=True)

    # paypal refund related ***
    paypal_refund_url = models.CharField(max_length=255, blank=True, null=True)
    paypal_refund_total = models.DecimalField(max_digits=9, decimal_places=2, default=0.0, blank=True)
    old_return_total = models.DecimalField(max_digits=9, decimal_places=2, default=0.0, blank=True)
    is_order_returned = models.BooleanField(default=False)

    # pg related fields ***
    NET_BANKING_PAYMENT = 'net_banking'
    # CREDIT_DEBIT_CARD_PAYMENT = 'credit_or_debit_card'
    CREDIT_CARD_PAYMENT = 'credit_card'
    DEBIT_CARD_PAYMENT = 'debit_card'
    UPI = 'upi'
    # CASH_ON_DELIVERY = 'cod'
    STORE_CREDIT = 'store_credit'
    # PAYTM_WALLET = 'paytm_wallet'
    # PAYTM = 'paytm'
    # PAYUMONEY = 'payumoney'
    # PAYPAL = 'paypal'
    # PAYPAL_CREDIT_DEBIT_CARD = 'paypal_debit_or_credit'
    # # set of possible payment methods
    # PAYMENT_METHODS = (
    #     (CASH_ON_DELIVERY, 'Cash on Delivery'),
    #     (PAYPAL, 'Paypal'),
    #     (PAYUMONEY, 'Payumoney'),
    #     # (PAYTM, 'Paytm'),
    # )
    PAYMENT_TYPES = (
        # (STORE_CREDIT, 'Customer Credit'),
        (NET_BANKING_PAYMENT, 'Net Banking'),
        (CREDIT_CARD_PAYMENT, 'Credit Card'),
        (DEBIT_CARD_PAYMENT, 'Debit Card'),
        (UPI, 'Upi'), )

    online_pay_type = models.CharField(
        choices=PAYMENT_TYPES, max_length=50, null=True, blank=True)

    pg_api_enum = models.CharField(choices=PG_API_ENUM, max_length=20, blank=True,null=True)
    # pg_txn_id = models.CharField(max_length=255, blank=True,null=True)
    pg_status = models.CharField(max_length=30, blank=True, null=True)
    pg_ref_id = models.CharField(max_length=255, blank=True, null=True)
    pg_err_code = models.CharField(max_length=255, blank=True, null=True)
    pg_err_desc = models.TextField(blank=True, null=True)
    # what is this fld?
    # pg_tx_ts = models.CharField(max_length=255, blank=True, null=True)
    # pg_attrs = models.TextField(blank=True, null=True)

    # boolean variable for on store purchase order
    on_store_purchase = models.BooleanField(default=False)

    # boolean variable for service point shippinh
    ship_to_serv_point = models.BooleanField(default=False)
    ship_serv_point = models.ForeignKey("ServPoint", related_name='+', on_delete=models.CASCADE, blank=True, null=True)


    def save(self, *args, **kwargs):

        if self.payment_method == "cod":
            pass
        else:
            self.cash_on_delivery_charges = 0
            self.cash_on_delivery_percent = 0

        if self.id is not None:
            if self.status == Order.CANCELLED:
                com_order_qs = self.order_commissions.all()

                for co in com_order_qs:
                    CommissionAgainstOrder = apps_models.get_model(
                        'executive', 'commissionagainstorder')
                    co.status = CommissionAgainstOrder.CANCELLED
                    co.save()

            if self.status == Order.COMPLETED:
                com_order_qs = self.order_commissions.all()

                for co in com_order_qs:
                    CommissionAgainstOrder = apps_models.get_model(
                        'executive', 'commissionagainstorder')
                    co.status = CommissionAgainstOrder.COMPLETED
                    co.save()

                # request = current_request()
                # if request is not None:
                #     invoice = Invoice.create_from_order(self, request.user)
        if not self.delivery_date:
            self.delivery_date = datetime.now() + relativedelta(
                days=7, hour=0, minute=0, second=0, microsecond=0)

        super(Order, self).save(*args, **kwargs)

    def __str__(self):
        return 'Order #' + str(self.id)

    def get_total(self):
        """
        total inclusive of tax
        """

        return round_decimal(
            self.get_total_excl_tax() + self.get_total_tax_amount() +
            self.shipping_charges + self.cash_on_delivery_charges)

    # @property
    # def order_items(self):
    #     if not getattr(self, '_order_items', None):
    #         self._order_items = OrderItem.objects.filter(order=self)
    #     return self._order_items

    def get_total_excl_tax(self):
        """
        total exclusive of tax
        """
        total_excl_tax = decimal.Decimal('0.00')
        # order_items = OrderItem.objects.filter(order=self)

        for item in self.order_items.all():
            total_excl_tax += item.get_item_total_excl_tax()

        return round_decimal(total_excl_tax)

    def get_total_tax_amount(self):
        """
        total tax amount
        """
        total_tax_amount = decimal.Decimal('0.00')
        # order_items = OrderItem.objects.filter(order=self)

        for item in self.order_items.all():
            total_tax_amount += item.get_tax_amount()

        return round_decimal(total_tax_amount)

    def get_total_weight(self):
        """
        total weight_in_grams
        """
        total_weight_in_grams = decimal.Decimal('0.00')
        # order_items = OrderItem.objects.filter(order=self)

        for item in self.order_items.all():
            total_weight_in_grams += item.get_total_weight_in_grams()

        return round_decimal(total_weight_in_grams)

    #@models.permalink
    def get_absolute_url(self):
        return ('order_details_partial', (), {'order_id': self.id})

    def get_consignment_number(self):
        consignments = self.order_consign_number.all()
        if consignments:
            return consignments[0].consignment_number
        else:
            return None


class OrderItem(TimeStampedModel):
    # keep a copy of product title so we dont have to query product table while
    # showing order items in admin
    # downside is  that product title copy could become stale
    title = models.CharField(max_length=255, blank=True, null=True)


    vendor_product = models.ForeignKey(
        VendorProduct, blank=True, null=True, on_delete=models.CASCADE)

    quantity = models.IntegerField(default=1)

    # keep a copy of price_excl_tax, discount_percent
    price_excl_tax = models.DecimalField(
        max_digits=9, decimal_places=2, default=0)
    discount_percent = models.DecimalField(
        max_digits=9, decimal_places=2, default=0)
    discounted_price = models.DecimalField(
        max_digits=9, decimal_places=2, default=0)

    order = models.ForeignKey(
        Order, related_name='order_items', on_delete=models.CASCADE)

    # keep a copy of the tax class and percentage
    tax_class = models.ForeignKey(
        Taxclass, blank=True, null=True, on_delete=models.PROTECT)
    tax_class_title = models.CharField(max_length=255, blank=True, null=True)
    tax_class_percent = models.DecimalField(
        max_digits=5, decimal_places=2, blank=True, null=True, default=0)

    price = models.DecimalField(max_digits=9, decimal_places=2, default=0)
    weight_in_grams = models.IntegerField(default=0)
    total_weight_in_grams = models.IntegerField(default=0)

    tax_amount = models.DecimalField(max_digits=9, decimal_places=2, default=0)
    item_total = models.DecimalField(max_digits=9, decimal_places=2, default=0)

    universal_product_sku = models.CharField(
        max_length=50, blank=True, null=True)
    vendor_sku = models.CharField(max_length=50, blank=True, null=True)

    hsn_code = models.ForeignKey(
        HsnCode, blank=True, null=True, on_delete=models.PROTECT)

    hsn_code_title = models.CharField(max_length=50, blank=True, null=True)
    reward_points = models.DecimalField(
        max_digits=9, decimal_places=2, default=0, blank=True, null=True)


    def get_product_slug(self):
        return self.vendor_product.product.slug

    def get_total_weight_in_grams(self):
        return round_decimal(
            decimal.Decimal(self.weight_in_grams) * self.quantity)

    def get_item_total_excl_tax(self):
        discounted_price = round_decimal(self.price_excl_tax - (
            self.price_excl_tax * self.discount_percent / decimal.Decimal(100))
                                         )

        return round_decimal(self.quantity * discounted_price)

    def get_tax_amount(self):
        discounted_price = round_decimal(self.price_excl_tax - (
            self.price_excl_tax * self.discount_percent / decimal.Decimal(100))
                                         )

        return round_decimal(self.quantity * discounted_price *
                             self.tax_class_percent / decimal.Decimal(100))

    def get_item_total(self):
        return round_decimal(self.get_item_total_excl_tax() +
                             self.get_tax_amount())

    def get_title(self):
        return self.vendor_product.product.title

    def get_sku(self):
        return self.vendor_product.product.sku

    def __str__(self):
        return "%s" % (self.id)
        # return self.vendor_product.product.title + ' (' +
        # self.vendor_product.product.sku + ')'

    def get_absolute_url(self):
        return self.vendor_product.product.get_absolute_url()

    def save(self, *args, **kwargs):

        # first save order line
        super(OrderItem, self).save(*args, **kwargs)

        # then reduce stock
        issue_quantity = 0
        partial_issue_quantity = 0
        if not self.order.status == 5:
            try:
                stockSummary = ProductStockSummary.objects.get(
                    vendor_product=self.vendor_product)

                if stockSummary.quantity >= self.quantity:
                    issue_quantity = self.quantity

                    # reduce stock from stock records
                    # create stock issue records
                    stock_records = ProductStockRecord.objects.filter(
                        vendor_product=self.vendor_product,
                        quantity__gt=models.F('allocated_quantity')).order_by(
                            'created')
                    for stock_record in stock_records:
                        # issue qty  can be provisioned in single stock record
                        if (stock_record.quantity -
                                stock_record.allocated_quantity
                            ) >= issue_quantity:

                            affected_rows = ProductStockRecord.objects.filter(
                                id=stock_record.id,
                                quantity__gte=F('allocated_quantity')
                                + issue_quantity).update(
                                    allocated_quantity=F('allocated_quantity')
                                    + issue_quantity)

                            if affected_rows == 0:
                                raise NoStockError(
                                    self.vendor_product.product.title)

                            ProductStockIssue.objects.create(
                                vendor_id=self.order.vendor_id,
                                quantity=issue_quantity,
                                stock_record=stock_record,
                                order=self.order,
                                order_line=self)
                            issue_quantity = 0
                            break
                        else:
                            # there is a scenario where even though there is stock  present, we might get a nostock error
                            # we can try placing the order again and see if it goes
                            # thru
                            partial_issue_quantity = stock_record.quantity - \
                                stock_record.allocated_quantity

                            affected_rows = ProductStockRecord.objects.filter(
                                id=stock_record.id,
                                quantity__gte=F('allocated_quantity') +
                                partial_issue_quantity).update(
                                    allocated_quantity=F('allocated_quantity')
                                    + partial_issue_quantity)

                            if affected_rows == 0:
                                raise NoStockError(
                                    self.vendor_product.product.title)

                            ProductStockIssue.objects.create(
                                vendor_id=self.order.vendor_id,
                                quantity=partial_issue_quantity,
                                stock_record=stock_record,
                                order=self.order,
                                order_line=self)
                            issue_quantity -= partial_issue_quantity
                            if issue_quantity == 0:
                                break
                    if issue_quantity > 0:
                        raise NoStockError(self.vendor_product.product.title)

                    # reduce stock from stocksummary
                    affected_rows = ProductStockSummary.objects.filter(
                        id=stockSummary.id,
                        quantity__gte=self.quantity).update(
                            quantity=F('quantity') - self.quantity)

                    if affected_rows == 0:
                        raise NoStockError(self.vendor_product.product.title)

                else:
                    raise NoStockError(self.vendor_product.product.title)

            except ObjectDoesNotExist:
                raise NoStockError(self.vendor_product.product.title)
        else:
            pass


class OrderItemTax(TimeStampedModel):
    order_item = models.ForeignKey(
        OrderItem, related_name='order_item_taxes', on_delete=models.CASCADE)


    tax_class = models.ForeignKey(
        Taxclass, related_name='+', on_delete=models.PROTECT)


    tax_class_title = models.CharField(max_length=100)
    tax_class_percent = models.DecimalField(
        max_digits=9, decimal_places=2, default=0.0)
    tax_amount = models.DecimalField(
        max_digits=9, decimal_places=2, default=0.0)

    class Meta:
        verbose_name = "OrderItemTax"
        verbose_name_plural = "OrderItemTaxs"

    # def __str__(self):
    #     pass


class ProductStockIssue(TimeStampedModel):
    quantity = models.PositiveSmallIntegerField()

    stock_record = models.ForeignKey(
        ProductStockRecord, on_delete=models.CASCADE)

    order_line = models.ForeignKey(OrderItem, on_delete=models.CASCADE)
    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE)

    def edit_stock_record(self):
        return mark_safe(u'<a href="%s">%s</a>' % (self.stock_record.get_url(),
                                                   self.stock_record))


# class FinancialYear(TimeStampedModel):
#     # TODO: Define fields here

#     from_date = models.DateField()
#     thru_date = models.DateField()

#     class Meta:
#         verbose_name = "FinancialYear"
#         verbose_name_plural = "FinancialYears"

#     def __str__(self):
# return "%s - %s" % ( self.from_date.strftime('%Y%m%d') ,
# self.thru_date.strftime('%Y%m%d'))

# def save(self):
#     pass

# #@models.permalink
# def get_absolute_url(self):
#     return ('')

# TODO: Define custom methods here


class InvoiceSetup(TimeStampedModel):
    # one time update for existing orders ****
    last_invoice_number = models.PositiveIntegerField(default=0)


    vendor = models.OneToOneField(
        Vendor,
        related_name='+',
        blank=True,
        null=True,
        unique=True,
        on_delete=models.CASCADE)


    class Meta:
        verbose_name = "InvoiceSetup"
        verbose_name_plural = "InvoiceSetups"

    def __str__(self):
        return str(self.id)


class InvoiceSetupException(Exception):
    def __init__(self, message):
        self.message = message

    def __str__(self):
        return repr(self.message)


class Invoice(TimeStampedModel):
    order = models.ForeignKey(Order, on_delete=models.CASCADE)

    # soundex code for bangalore/bengaluru is B524
    # so then invoice number becomes ( have introduced more hypens )
    # 20160922-KA-B524-A0011-01

    # ------------------------------
    # 20160922-BNA0011-01

    # For customer number - I have taken this example with following format

    # BN - two digits for Bangalore -location
    # A- for customers purchased/registered in 2016
    # 0011- 11th customer registered in Blore
    # link on soundex
    # --------------------
    # http://www.highprogrammer.com/alan/numbers/soundex.html

    invoice_number = models.CharField(max_length=250, blank=True, null=True)

    vendor_tin = models.CharField(
        verbose_name='VAT / TIN', max_length=50, blank=True, null=True)
    vendor_cst = models.CharField(
        verbose_name='CST', max_length=50, blank=True, null=True)

    vendor_addressline1 = models.CharField(
        max_length=100, blank=True, null=True)
    vendor_addressline2 = models.CharField(
        max_length=100, blank=True, null=True)
    vendor_state = models.CharField(max_length=50, blank=True, null=True)
    vendor_city = models.CharField(max_length=50, blank=True, null=True)
    vendor_zipcode = models.CharField(max_length=20, blank=True, null=True)

    vendor_gst_registration_no = models.CharField(
        verbose_name='GST Registration No.',
        max_length=50,
        blank=True,
        null=True)

    # contact info
    email = models.EmailField(max_length=50, blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    gst_no = models.CharField(max_length=50, blank=True, null=True)
    # shipping information
    shipping_name = models.CharField(max_length=100, blank=True, null=True)
    shipping_address_1 = models.CharField(
        max_length=255, blank=True, null=True)
    shipping_address_2 = models.CharField(
        max_length=255, blank=True, null=True)

    shipping_city = models.ForeignKey(
        City,
        related_name='+',
        blank=True,
        null=True,
        on_delete=models.PROTECT)
    shipping_city_name = models.CharField(
        max_length=255, blank=True, null=True)

    shipping_state_name = models.CharField(
        max_length=255, blank=True, null=True)
    shipping_state = models.ForeignKey(
        StateProvince,
        related_name='+',
        max_length=3,
        to_field="iso_code",
        blank=True,
        null=True,
        on_delete=models.PROTECT)

    shipping_county = models.CharField(max_length=100, blank=True, null=True)

    shipping_country = models.CharField(max_length=50, blank=True, null=True)
    shipping_zip = models.CharField(max_length=10, blank=True, null=True)

    # billing information
    billing_name = models.CharField(max_length=100, blank=True, null=True)
    billing_address_1 = models.CharField(max_length=255, blank=True, null=True)
    billing_address_2 = models.CharField(max_length=255, blank=True, null=True)

    billing_city = models.ForeignKey(
        City,
        related_name='+',
        blank=True,
        null=True,
        on_delete=models.PROTECT)
    billing_city_name = models.CharField(max_length=255, blank=True, null=True)

    billing_state_name = models.CharField(
        max_length=255, blank=True, null=True)
    billing_state = models.ForeignKey(
        StateProvince,
        related_name='+',
        max_length=3,
        to_field="iso_code",
        blank=True,
        null=True,
        on_delete=models.PROTECT)

    billing_county = models.CharField(max_length=100, blank=True, null=True)
    billing_country = models.CharField(max_length=50, blank=True, null=True)
    billing_zip = models.CharField(max_length=10, blank=True, null=True)

    # order info
    order_date = models.DateTimeField(blank=True, null=True)

    user = models.ForeignKey(
        User,
        null=True,
        related_name='+',
        blank=True,
        on_delete=models.SET_NULL)

    vendor = models.ForeignKey(
        Vendor, blank=True, null=True, on_delete=models.CASCADE)
    vendor_title = models.CharField(max_length=255, blank=True, null=True)
    vendor_exact_business_name = models.CharField(
        max_length=255, blank=True, null=True)
    vendor_state_id = models.CharField(max_length=5, blank=True, null=True)

    payment_method = models.CharField(
        choices=Order.PAYMENT_METHODS, max_length=50, blank=True, null=True)

    # copy of cash on delivery charges **********************
    # 999.99
    cash_on_delivery_percent = models.DecimalField(
        max_digits=5, decimal_places=2, default=0.0, blank=True, null=True)
    # 99999.99
    cash_on_delivery_charges = models.DecimalField(
        max_digits=7, decimal_places=2, default=0.0, blank=True, null=True)
    # ****************************

    # copy of shipping slab and charges ****************
    shipping_charges_slab_from_gms = models.IntegerField(
        default=0, blank=True, null=True)
    shipping_charges_slab_to_gms = models.IntegerField(
        default=0, blank=True, null=True)

    # 99999.99
    shipping_charges = models.DecimalField(
        max_digits=7, decimal_places=2, blank=True, null=True, default=0.0)
    # *********************************************

    # *********************************
    # delivery will be either
    # standard delivery  - normal shipping charges
    # or one of the other faster delivery options
    # since this is a faster delivery
    # it will be a percentage on standard delivery
    # *************************************

    delivery_option = models.ForeignKey(
        DeliveryOption, blank=True, null=True, on_delete=models.PROTECT)
    delivery_option_title = models.CharField(
        max_length=255, blank=True, null=True)
    delivery_option_percent = models.DecimalField(
        max_digits=5, decimal_places=2, default=0.0, blank=True)
    delivery_option_charges = models.DecimalField(
        default=0.0, max_digits=7, decimal_places=2, blank=True)


    avail_credit = models.BooleanField(default=False)
    availed_credit_amount = models.DecimalField(
        max_digits=9, decimal_places=2, default=0.0, blank=True, null=True)


    entry_tax_percent = models.DecimalField(
        max_digits=5, decimal_places=2, default=0.0, blank=True)
    entry_tax = models.ForeignKey(
        EntryTax, blank=True, null=True, on_delete=models.PROTECT)

    entry_tax_title = models.CharField(max_length=255, blank=True, null=True)
    entry_tax_amount = models.DecimalField(
        max_digits=9, decimal_places=2, default=0.0, blank=True, null=True)

    balance_payable_by_payment_method = models.DecimalField(
        max_digits=9, decimal_places=2, default=0.00, blank=True, null=True)
    order_total = models.DecimalField(
        max_digits=9, decimal_places=2, default=0.0, blank=True)

    # coupon code releated**************
    coupon_code = models.CharField(max_length=255, blank=True, null=True)
    coupon = models.ForeignKey(
        Coupon, blank=True, null=True, on_delete=models.PROTECT)
    coupon_discount_percent = models.DecimalField(
        max_digits=5, decimal_places=2, default=0.0)
    coupon_discount_amount = models.DecimalField(
        max_digits=9, decimal_places=2, default=0.0)
    coupon_discount_type = models.CharField(
        max_length=20, blank=True, null=True)
    coupon_applicable_total = models.DecimalField(
        max_digits=9, decimal_places=2, default=0.0)

    @classmethod
    def create_from_order(cls, order, user, invoice_number):

        # check if invoice exists for this order
        # if not create new invoice
        # else update invoice based on latest order details...

        invoice_from_db = None

        try:
            invoice_from_db = Invoice.objects.get(order_id=order.id)
        except Invoice.DoesNotExist:
            #
            pass
        else:
            pass
        finally:
            pass

        if invoice_from_db:
            return invoice_from_db

        invoice = Invoice()
        invoice.order = order

        # queries:
        # we have generate invoices for existing orders right ??
        # nth customer in city - which city shd i consider
        # city soundex code - ??
        # current financial year setup required ??
        # reqistered year code - start from which year ??
        # have to update existing customer data ??

        # soundex code for bangalore/bengaluru is B524
        # so then invoice number becomes ( have introduced more hypens )
        # 20160922-KA-B524-A0011-1-01
        # date-state-citycode-{reg year}{nth cust in city}-vendor id-inv number

        # ------------------------------
        # 20160922-BNA0011-01

        # For customer number - I have taken this example with following format

        # BN - two digits for Bangalore -location
        # A- for customers purchased/registered in 2016
        # 0011- 11th customer registered in Blore
        # link on soundex
        # --------------------
        # http://www.highprogrammer.com/alan/numbers/soundex.html

        inv_no = ""

        # print user
        # user_profile = UserProfile.objects.get(user=order.user)

        curr_invoice_number = None

        try:
            inv_setup = InvoiceSetup.objects.get(vendor=order.vendor)
            curr_invoice_number = inv_setup.last_invoice_number + 1

            affected_rows = InvoiceSetup.objects.filter(
                vendor=order.vendor,
                last_invoice_number=inv_setup.last_invoice_number).update(
                    last_invoice_number=F('last_invoice_number') + 1)

            if affected_rows == 0:
                raise Exception(
                    "Invoice Number has already been updated. please try again !"
                )

        except InvoiceSetup.DoesNotExist:
            InvoiceSetup.objects.create(
                vendor=order.vendor, last_invoice_number=1)
            curr_invoice_number = 1

        # inv_setup_qs = InvoiceSetup.objects.filter(financial_year__from_date__lte=django.utils.timezone.now().date(), \
        # financial_year__thru_date__gte =django.utils.timezone.now().date())

        # if inv_setup_qs:
        #     curr_invoice_number = inv_setup_qs[0].last_invoice_number + 1
        #     updatestatus=InvoiceSetup.objects.filter(financial_year__from_date__lte=django.utils.timezone.now().date(), \
        #                     financial_year__thru_date__gte =django.utils.timezone.now().date(), last_invoice_number = inv_setup_qs[0].last_invoice_number)\
        #                     .update(last_invoice_number= F('last_invoice_number') + 1)
        #     #print "updatestatus", updatestatus
        # else:
        #     raise InvoiceSetupException("")
        #     # raise error
        #     # this is the first invoice
        #     # do we have to reset it to 0 for next financial year??
        #     # InvoiceSetup.objects.create(curr_invoice_number=1)
        #     # curr_invoice_number =1

        # print user_profile.__dict__
        inv_no = "%(invoice_number)s" % \
            {'invoice_number': invoice_number, }
        # print(inv_no,'inv_no')
        # inv_no = "%(invdate)s-%(shipping_state)s-%(city_soundex_code)s-%(registered_year_code)s%(nth_customer_in_city)s-%(vendor_id)s-%(curr_invoice_number)s" % \
        #          {'invdate': order.order_date.strftime('%Y%m%d'),
        #           'shipping_state': user_profile.shipping_state_id,
        #           'city_soundex_code': user_profile.city.soundex_code,
        #           'registered_year_code': user_profile.created.year,
        #           'nth_customer_in_city': str(user_profile.nth_customer_in_city).zfill(4),
        #           'vendor_id': str(order.vendor_id),
        #           'curr_invoice_number': str(curr_invoice_number).zfill(3),
        #           }

        invoice.invoice_number = inv_no

        invoice.vendor_tin = order.vendor.tin
        invoice.vendor_cst = order.vendor.cst

        invoice.vendor_addressline1 = order.vendor.addressline1
        invoice.vendor_addressline2 = order.vendor.addressline2
        invoice.vendor_state = order.vendor.state
        invoice.vendor_city = order.vendor.city
        invoice.vendor_zipcode = order.vendor.zipcode

        invoice.vendor_gst_registration_no = order.vendor.gst_registration_no

        # contact info
        invoice.email = order.email
        invoice.phone = order.phone
        invoice.gst_no = order.gst_no

        # shipping information
        invoice.shipping_name = order.shipping_name
        invoice.shipping_address_1 = order.shipping_address_1
        invoice.shipping_address_2 = order.shipping_address_2

        invoice.shipping_city = order.shipping_city
        invoice.shipping_city_name = order.shipping_city_name

        invoice.shipping_state_name = order.shipping_state_name
        invoice.shipping_state = order.shipping_state

        invoice.shipping_country = order.shipping_country
        invoice.shipping_zip = order.shipping_zip

        # billing information
        invoice.billing_name = order.billing_name
        invoice.billing_address_1 = order.billing_address_1
        invoice.billing_address_2 = order.billing_address_2

        invoice.billing_city = order.billing_city
        invoice.billing_city_name = order.billing_city_name

        invoice.billing_state_name = order.billing_state_name
        invoice.billing_state = order.billing_state

        invoice.billing_country = order.billing_country
        invoice.billing_zip = order.billing_zip

        # order info
        invoice.order_date = order.order_date

        invoice.user = order.user

        invoice.vendor = order.vendor
        invoice.vendor_title = order.vendor_title
        invoice.vendor_exact_business_name = order.vendor_exact_business_name
        invoice.vendor_state_id = order.vendor_state_id

        invoice.payment_method = order.payment_method

        # copy of cash on delivery charges **********************
        # 999.99
        invoice.cash_on_delivery_percent = order.cash_on_delivery_percent
        # 99999.99
        invoice.cash_on_delivery_charges = order.cash_on_delivery_charges
        # ****************************

        # copy of shipping slab and charges ****************
        invoice.shipping_charges_slab_from_gms = order.shipping_charges_slab_from_gms
        invoice.shipping_charges_slab_to_gms = order.shipping_charges_slab_to_gms

        # 99999.99
        invoice.shipping_charges = order.shipping_charges
        # *********************************************

        # *********************************
        # delivery will be either
        # standard delivery  - normal shipping charges
        # or one of the other faster delivery options
        # since this is a faster delivery
        # it will be a percentage on standard delivery
        # *************************************
        invoice.delivery_option = order.delivery_option
        invoice.delivery_option_title = order.delivery_option_title
        invoice.delivery_option_percent = order.delivery_option_percent
        invoice.delivery_option_charges = order.delivery_option_charges

        invoice.avail_credit = order.avail_credit
        invoice.availed_credit_amount = order.availed_credit_amount

        invoice.entry_tax_percent = order.entry_tax_percent
        invoice.entry_tax = order.entry_tax
        invoice.entry_tax_title = order.entry_tax_title
        invoice.entry_tax_amount = order.entry_tax_amount

        invoice.balance_payable_by_payment_method = order.balance_payable_by_payment_method
        invoice.order_total = order.order_total

        # coupon code releated**************
        invoice.coupon_code = order.coupon_code
        invoice.coupon = order.coupon
        invoice.coupon_discount_percent = order.coupon_discount_percent
        invoice.coupon_discount_amount = order.coupon_discount_amount
        invoice.coupon_discount_type = order.coupon_discount_type
        invoice.coupon_applicable_total = order.coupon_applicable_total

        invoice.save()

        # print order.order_items.all()

        for item in order.order_items.all():

            line_item = InvoiceLineItem()

            line_item.title = item.title

            line_item.vendor_product = item.vendor_product
            line_item.quantity = item.quantity

            # keep a copy of price_excl_tax, discount_percent
            line_item.price_excl_tax = item.price_excl_tax
            line_item.discount_percent = item.discount_percent
            line_item.discounted_price = item.discounted_price

            line_item.invoice = invoice

            # keep a copy of the tax class and percentage
            if item.tax_class:
                line_item.tax_class = item.tax_class
                line_item.tax_class_title = item.tax_class_title
                line_item.tax_class_percent = item.tax_class_percent
            else:
                line_item.tax_class = None
                line_item.tax_class_title = None
                line_item.tax_class_percent = decimal.Decimal(0)

            line_item.tax_amount = item.tax_amount

            line_item.price = item.price
            line_item.weight_in_grams = item.weight_in_grams
            line_item.total_weight_in_grams = item.total_weight_in_grams

            line_item.item_total = item.item_total

            line_item.universal_product_sku = item.universal_product_sku
            line_item.vendor_sku = item.vendor_sku

            line_item.save()

            # invoice.line_items.add(line_item, bulk=False)
            for item_tax in item.order_item_taxes.all():
                InvoiceLineItemTax.objects.create(
                    invoice_line_item=line_item,
                    tax_class=item_tax.tax_class,
                    tax_class_title=item_tax.tax_class_title,
                    tax_class_percent=item_tax.tax_class_percent,
                    tax_amount=item_tax.tax_amount)

        return invoice

    class Meta:
        verbose_name = "Invoice"
        verbose_name_plural = "Invoices"

    def __str__(self):
        return "Invoice -%s For Order# %s" % (self.invoice_number,
                                              self.order_id)


class InvoiceLineItem(TimeStampedModel):
    # keep a copy of product title so we dont have to query product table while
    # showing order items in admin
    # downside is  that product title copy could become stale
    title = models.CharField(max_length=255, blank=True, null=True)


    vendor_product = models.ForeignKey(
        VendorProduct, blank=True, null=True, on_delete=models.CASCADE)

    quantity = models.IntegerField(default=1)

    # keep a copy of price_excl_tax, discount_percent
    price_excl_tax = models.DecimalField(
        max_digits=9, decimal_places=2, default=0)
    discount_percent = models.DecimalField(
        max_digits=9, decimal_places=2, default=0)
    discounted_price = models.DecimalField(
        max_digits=9, decimal_places=2, default=0)

    invoice = models.ForeignKey(
        Invoice, related_name='line_items', on_delete=models.CASCADE)

    # keep a copy of the tax class and percentage
    tax_class = models.ForeignKey(
        Taxclass, blank=True, null=True, on_delete=models.PROTECT)
    tax_class_title = models.CharField(max_length=255, blank=True, null=True)
    tax_class_percent = models.DecimalField(
        max_digits=5, decimal_places=2, blank=True, null=True, default=0)

    price = models.DecimalField(max_digits=9, decimal_places=2, default=0)
    weight_in_grams = models.IntegerField(default=0)
    total_weight_in_grams = models.IntegerField(default=0)

    tax_amount = models.DecimalField(max_digits=9, decimal_places=2, default=0)
    item_total = models.DecimalField(max_digits=9, decimal_places=2, default=0)

    universal_product_sku = models.CharField(
        max_length=50, blank=True, null=True)
    vendor_sku = models.CharField(max_length=50, blank=True, null=True)

    class Meta:
        verbose_name = "InvoiceLineItem"
        verbose_name_plural = "InvoiceLineItems"

    def __str__(self):
        return str(self.id)


class InvoiceLineItemTax(TimeStampedModel):
    invoice_line_item = models.ForeignKey(
        InvoiceLineItem,
        related_name='order_item_taxes',
        on_delete=models.CASCADE)

    tax_class = models.ForeignKey(
        Taxclass, related_name='+', on_delete=models.PROTECT)

    tax_class_title = models.CharField(max_length=100)
    tax_class_percent = models.DecimalField(
        max_digits=9, decimal_places=2, default=0.0)
    tax_amount = models.DecimalField(
        max_digits=9, decimal_places=2, default=0.0)

    class Meta:
        verbose_name = "InvoiceLineItemTax"
        verbose_name_plural = "InvoiceLineItemTaxs"

    # def __str__(self):
    #     pass


class OrderPickupRequest(TimeStampedModel):
    order = models.ForeignKey(Order, on_delete=models.CASCADE)


    vendor_admin = models.ForeignKey(
        User, on_delete=models.SET_NULL, blank=True, null=True)

    comment = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name = "OrderPickupRequest"
        verbose_name_plural = "OrderPickupRequests"

    def __str__(self):
        return str(self.id)


class OrderConversation(TimeStampedModel):
    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    message = models.CharField(max_length=1024)

    vendor_admin = models.ForeignKey(
        User,
        blank=True,
        null=True,
        related_name='+',
        on_delete=models.SET_NULL)
    super_user = models.ForeignKey(
        User,
        blank=True,
        null=True,
        related_name='+',
        on_delete=models.SET_NULL)

    class Meta:
        verbose_name = "OrderConversation"
        verbose_name_plural = "OrderConversations"

    def __str__(self):
        return self.message


class OrderReturnReason(TitleDescriptionModel):
    class Meta:
        verbose_name = "OrderReturnReason"
        verbose_name_plural = "OrderReturnReasons"

    def __str__(self):
        return self.title


class OrderReturn(TimeStampedModel):
    """
    what is the return policy?

    how do we record damaged goods
    how do we refund amount

    when a orderreturn  is approved, entry should be logged in returnproductstockrecord
    have to override save to accomplish this
    """
    SUBMITTED = 1
    APPROVED = 2
    DECLINED = 3
    REQUEST_FOR_ITEM = 4
    ITEM_COLLECTED = 5
    PROCESSED = 6
    ORDER_RETURN_STATUSES = (
        (SUBMITTED, 'Submitted'),
        (APPROVED, 'Approved'),
        (DECLINED, 'Declined'), 
        (REQUEST_FOR_ITEM, 'Request For return'),
        (ITEM_COLLECTED, 'Item Collected'),
        (PROCESSED, 'Process'), )

    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE)

    customer = models.ForeignKey(
        User, on_delete=models.SET_NULL, blank=True, null=True)
    order = models.ForeignKey(
        Order, related_name='order_return', on_delete=models.CASCADE)


    comments = models.CharField(max_length=255, blank=True, null=True)
    return_title = models.CharField(max_length=255, blank=True, null=True)
    return_comments = models.CharField(max_length=255, blank=True, null=True)


    reason = models.ForeignKey(
        OrderReturnReason,
        related_name='+',
        blank=True,
        null=True,
        on_delete=models.PROTECT)


    # only seen by  vendoradmin in admin app
    # once he approves, record should be posted into returnproductstockrecord
    status = models.PositiveSmallIntegerField(
        choices=ORDER_RETURN_STATUSES, blank=True, null=True)


    refund = models.OneToOneField(
        'Refund',
        related_name='+',
        blank=True,
        null=True,
        on_delete=models.PROTECT)

    refund_amt_total = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    class Meta:
        verbose_name = "Return"
        verbose_name_plural = "Returns"

    #@models.permalink
    def get_absolute_url(self):
        return ('return_detail_partial', (), {'order_return_id': self.id})

    def __str__(self):
        return "customer-%s raising a return for order-%s" % (self.customer,
                                                              self.order)


ORDER_RETURN_ITEM_OPTIONS = (('return', 'Return Item'), ('replace',
                                                         'Replace Item'))


class OrderReturnItem(TimeStampedModel):
    """
    once a product has been returned ,
    vendoradmin has to add a stockrecord entry to add it back to the stock.

    should order return status be on orderreturn or orderreturnitem

    """

    order_return = models.ForeignKey(
        OrderReturn,
        null=True,
        related_name="returned_items",
        on_delete=models.CASCADE)
    order = models.ForeignKey(Order, null=True, on_delete=models.CASCADE)

    order_line = models.ForeignKey(
        OrderItem, null=True, on_delete=models.CASCADE)
    vendor_product = models.ForeignKey(
        VendorProduct, blank=True, null=True, on_delete=models.CASCADE)

    quantity = models.PositiveSmallIntegerField(null=True)
    stock_record = models.ForeignKey(
        ProductStockRecord, null=True, on_delete=models.CASCADE)

    return_opt = models.CharField(
        choices=ORDER_RETURN_ITEM_OPTIONS,
        max_length=50,
        blank=True,
        null=True)

    REFUND_OPTIONS = (
        ('bank_transfer', 'Bank Transfer'),
        ('cust_credit', 'Customer Credit'), )
    refund_opt = models.CharField(
        choices=REFUND_OPTIONS, max_length=50, blank=True, null=True)

    item_returned = models.BooleanField(default=False)
    request_item_return = models.BooleanField(default=False)
    is_refunded = models.BooleanField(default=False)
    refund_amt = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    capture_detail = models.TextField(blank=True, null=True)


    class Meta:
        verbose_name = "ReturnItem"
        verbose_name_plural = "ReturnItems"

    def __str__(self):
        return "returning product-%s quantity-%s" % (
            self.vendor_product.product, self.quantity)


def get_picture_upload_path(instance, filename):
    return "orderreturnitem/images/%s" % (filename)


class OrderReturnItemImage(models.Model):
    order_return_item = models.ForeignKey(OrderReturnItem,related_name="returned_items_images",on_delete=models.CASCADE)
    image = models.ImageField(max_length=1024,upload_to=get_picture_upload_path,null=True,blank=True)


    def __str__(self):
        return "returning order-%s order line -%s product-%s" % (self.order_return_item.order,self.order_return_item.order_line,
            self.order_return_item.vendor_product.product)


class ReturnProductStockRecord(TimeStampedModel):
    order_return = models.ForeignKey(OrderReturn, on_delete=models.CASCADE)

    order_return_item = models.ForeignKey(
        OrderReturnItem, on_delete=models.CASCADE)
    order = models.ForeignKey(Order, null=True, on_delete=models.CASCADE)
    vendor_product = models.ForeignKey(
        VendorProduct, blank=True, null=True, on_delete=models.CASCADE)

    quantity = models.IntegerField(blank=True, null=True, default=0)
    moved_to_main_stock = models.BooleanField(default=False)

    class Meta:
        verbose_name = "ReturnProductStockRecord"
        verbose_name_plural = "ReturnProductStockRecords"

    def __str__(self):
        return "returned product-%s quantity-%s" % (
            self.vendor_product.product, self.quantity)


class PaytmPaymentHistory(TimeStampedModel):

    user = models.ForeignKey(
        User,
        related_name='paytm_payments',
        on_delete=models.SET_NULL,
        blank=True,
        null=True)

    orders = models.ManyToManyField(Order, related_name="paytm_orders")
    transaction_id = models.CharField(max_length=64)
    # txndate = models.DateTimeField(auto_now_add=True)
    txnid = models.CharField(max_length=50)
    banktxnid = models.CharField(max_length=50, null=True, blank=True)
    bankname = models.CharField(max_length=80, null=True, blank=True)
    respcode = models.CharField(max_length=16)
    paymentmode = models.CharField(max_length=16, null=True, blank=True)
    currency = models.CharField(max_length=8, null=True, blank=True)
    gatewayname = models.CharField(max_length=32, null=True, blank=True)
    mid = models.CharField(max_length=64)
    respmsg = models.TextField(max_length=250)
    txnamount = models.FloatField(default=0)
    status = models.CharField(max_length=32)

    class Meta:
        verbose_name_plural = "Paytm Payment History"

    def __str__(self):
        return self.transaction_id

    def __str__(self):
        return '%s' % self.transaction_id


class PayuMoneyPaymentHistory(TimeStampedModel):

    user = models.ForeignKey(
        User,
        related_name='payumoney_payments',
        blank=True,
        null=True,
        on_delete=models.SET_NULL)

    orders = models.ManyToManyField(Order, related_name="payumoney_orders")
    transaction_id = models.CharField(max_length=64)
    amount = models.FloatField(default=0)
    mode = models.CharField(max_length=32, null=True, blank=True)
    pg_type = models.CharField(max_length=32, null=True, blank=True)
    bank_ref_num = models.CharField(max_length=64, null=True, blank=True)
    bankcode = models.CharField(max_length=32, null=True, blank=True)
    payu_money_id = models.CharField(max_length=64, null=True, blank=True)
    mihpayid = models.CharField(max_length=32, null=True, blank=True)
    error = models.CharField(max_length=32, null=True, blank=True)
    error_message = models.TextField(max_length=250, null=True, blank=True)
    status = models.CharField(max_length=32, null=True, blank=True)
    unmapped_status = models.CharField(max_length=32, null=True, blank=True)

    class Meta:
        verbose_name_plural = "PayU Money Payment History"

    def __str__(self):
        return self.transaction_id

    def __str__(self):
        return '%s' % self.transaction_id


class CourierPartner(TimeStampedModel):
    # !!!!!
    # these are courier partners based on below labels, apis will be identified.
    # if you try to change be careful find all usages and make change, its mandatory.
    # suggestion don't change.
    # TODO if new courier need to add into below API_NAMES list.
    # !!!!!

    ECOMEXPRESS = 'ecomexpress'
    BLUEDART = 'bluedart'
    DTDC = 'dtdc'
    INDIAPOST = 'indiapost'
    STORE = 'example-store'
    VENDOR = 'vendor'
    OFFLINE = 'offline'

    API_NAMES = ((ECOMEXPRESS, 'Ecom Express'), (BLUEDART, 'Blue Dart'),
                 (DTDC, 'DTDC'), (INDIAPOST, 'India Post'), (STORE, 'Store'),
                 (VENDOR, 'Vendor'), (OFFLINE, 'Offline'))

    name = models.CharField(max_length=80, unique=True)
    api_name = models.CharField(choices=API_NAMES, max_length=32, unique=True)
    website = models.URLField(max_length=120)
    email = models.EmailField(max_length=80)
    phone = models.CharField(max_length=20)
    account_no = models.CharField(max_length=50, blank=True, null=True)
    bank = models.CharField(max_length=255, blank=True, null=True)
    branch_name = models.CharField(max_length=255, blank=True, null=True)
    ifsc_code = models.CharField(max_length=50, blank=True, null=True)

    class Meta:
        verbose_name_plural = 'CourierPartners'

    def __str__(self):
        return '%s' % self.name


class CourierPartnerUser(TimeStampedModel):
    courierpartner = models.ForeignKey(
        CourierPartner, on_delete=models.CASCADE)
    user = models.ForeignKey(
        User,
        related_name="+",
        on_delete=models.SET_NULL,
        blank=True,
        null=True)


    class Meta:
        verbose_name_plural = "CourierPartnerUsers"

    def __str__(self):
        return "%s - %s" % (self.user, self.courierpartner)

    def __str__(self):
        return "%s - %s" % (self.user, self.courierpartner)


class TrackingOrWayBillNumber(TimeStampedModel):
    PRE_PAID = "PPD"
    COD = "COD"
    REVERSE = "REV"
    PAYMENT_MODES = ((PRE_PAID, 'Pre-Paid'), (COD, 'COD'), (REVERSE,
                                                            'Reverse'))
    UNUSED = 0
    USED = 1
    STATUSES = ((UNUSED, 'Unused'), (USED, 'Used'))


    courierpartner = models.ForeignKey(
        CourierPartner,
        related_name='tracking_waybill_numbers',
        on_delete=models.CASCADE)

    tracking_or_waybill_no = models.CharField(max_length=32)
    payment_mode = models.CharField(choices=PAYMENT_MODES, max_length=8)
    status = models.PositiveSmallIntegerField(choices=STATUSES)

    class Meta:
        verbose_name_plural = 'TrackingOrWayBillNumbers'
        unique_together = ('courierpartner', 'tracking_or_waybill_no')

    def __str__(self):
        return '%s - %s - %s' % (self.tracking_or_waybill_no,
                                 self.get_payment_mode_display(),
                                 self.courierpartner.name)

    def __str__(self):
        return '%s - %s - %s' % (self.tracking_or_waybill_no,
                                 self.get_payment_mode_display(),
                                 self.courierpartner.name)


class Shipment(TimeStampedModel):
    FORWARD = 1
    REVERSE = 2
    SHIPMENT_TYPES = (
        (FORWARD, 'Forward'),
        (REVERSE, 'Reverse'), )

    PICKUP_REGISTERED = 0
    IN_PROGRESS = 1
    PICKUP_DONE = 2
    PICKUP_NOT_DONE = 3
    PICKUP_CANCELLED = 4
    IN_TRANSIT = 5
    NDR = 6
    DELIVERED = 7
    IN_RTO = 8
    RTO_DELIVERED = 9
    CANCELLED = 10

    FORWARD_STATUS_CODES = 1
    REVERSE_STATUS_CODES = 2

    STATUS_CODES = {
        FORWARD_STATUS_CODES: {
            PICKUP_REGISTERED: [
                '001',
                '013',
            ],
            IN_PROGRESS: [
                '1210', '1220', '1230', '0011', '1310', '1320', '1350', '1360',
                '1370', '1380', '1390', '1340', '1400', '1410', '014'
            ],
            PICKUP_DONE: ['002', '127', '124', '1260'],
            PICKUP_NOT_DONE: [
                '310',
            ],
            PICKUP_CANCELLED: [
                '1330',
            ],
            IN_TRANSIT: [
                '003', '004', '005', '006', '100', '203', '205', '303', '305',
                '306', '304', '305', '306', '307', '308', '309', '1224'
            ],
            NDR: [
                '200', '201', '202', '206', '207', '208', '209', '210', '212',
                '213', '214', '215', '216', '217', '221', '222', '223', '224',
                '225', '226', '227', '228', '229', '231', '233', '331', '332',
                '333', '666', '888', '218', '219', '220', '1225'
            ],
            DELIVERED: ['999', '204'],
            IN_RTO: ['777', '77', '80', '82', '83'],
            RTO_DELIVERED: [
                '999',
            ]
        },
        REVERSE_STATUS_CODES: {
            PICKUP_REGISTERED: [
                '001',
                '013',
            ],
            IN_PROGRESS: ['014', '1224'],
            PICKUP_DONE: ['400', '0011', '450', '002'],
            PICKUP_NOT_DONE: [
                '401', '402', '403', '404', '405', '406', '407', '408', '409',
                '410', '411', '412', '413', '414', '415', '416', '417', '418',
                '419', '421', '422', '424', '425', '426', '427', '1225'
            ],
            PICKUP_CANCELLED: [
                '015',
            ],
            IN_TRANSIT: [
                '003', '004', '005', '007', '008', '009', '010', '011', '006',
                '100', '203', '205', '206', '207', '303', '305', '306'
            ],
            NDR: ['200', '201', '202', '421', '555'],
            DELIVERED: ['999', '204']
        }
    }

    SHIPMENT_STATUSES = (
        (PICKUP_REGISTERED, 'Pickup Registered'),
        (IN_PROGRESS, 'In-Progress'),
        (PICKUP_DONE, 'Pickup Done'),
        (PICKUP_NOT_DONE, 'Pickup Not Done'),
        (PICKUP_CANCELLED, 'Pickup Cancelled'),
        (IN_TRANSIT, 'In-Transit'),
        (NDR, 'NDR/NonDelivered'),
        (DELIVERED, 'Delivered'),
        (IN_RTO, 'In RTO'),
        (RTO_DELIVERED, 'RTO Delivered'),
        (CANCELLED, 'Cancelled'), )

    shipment_type = models.PositiveSmallIntegerField(choices=SHIPMENT_TYPES)

    status = models.PositiveSmallIntegerField(
        choices=SHIPMENT_STATUSES, default=PICKUP_REGISTERED)
    courierpartner = models.ForeignKey(
        CourierPartner, related_name='shipments', on_delete=models.CASCADE)
    trackingorwaybill = models.ForeignKey(
        TrackingOrWayBillNumber, on_delete=models.CASCADE)
    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    created_by = models.ForeignKey(
        User,
        blank=True,
        null=True,
        related_name='+',
        on_delete=models.SET_NULL)


    class Meta:
        verbose_name_plural = "Shipments"
        unique_together = ('trackingorwaybill', 'order', 'shipment_type')

    def __str__(self):
        return '%s - %s - %s' % (self.trackingorwaybill, self.order,
                                 self.get_status_display())


class NonDeliveryReportData(TimeStampedModel):
    RAD = 'RAD'
    RTO = 'RTO'
    INSTRUCTIONS = (
        (RAD, RAD),
        (RTO, RTO), )
    shipment = models.ForeignKey(
        Shipment, related_name='ndr_data', on_delete=models.CASCADE)
    comments = models.CharField(max_length=256, blank=True, null=True)
    instruction = models.CharField(
        choices=INSTRUCTIONS, max_length=80, blank=True, null=True)
    status = models.NullBooleanField(blank=True, null=True)
    error_message = models.CharField(max_length=128, blank=True, null=True)
    updated_by = models.ForeignKey(
        User,
        blank=True,
        null=True,
        related_name='+',
        on_delete=models.SET_NULL)

    class Meta:
        verbose_name_plural = 'NonDeliveryReportData'

    def __str__(self):
        return '%s' % self.id

    def __str__(self):
        return '%s' % self.id


class FetchWayBills(TimeStampedModel):
    PPD = 'PPD'
    COD = 'COD'
    REV = 'REV'
    WAYBILLS_TYPES = (
        (PPD, PPD),
        (COD, COD),
        (REV, REV), )


    courierpartner = models.ForeignKey(
        CourierPartner, on_delete=models.CASCADE)

    type = models.CharField(choices=WAYBILLS_TYPES, max_length=16)
    count = models.PositiveIntegerField(default=0)
    reference_id = models.CharField(max_length=40, blank=True, null=True)
    success = models.CharField(max_length=16, blank=True, null=True)
    error = models.CharField(max_length=256, blank=True, null=True)
    awb = models.TextField(blank=True, null=True)
    fetched_by = models.ForeignKey(
        User,
        blank=True,
        null=True,
        related_name='+',
        on_delete=models.SET_NULL)

    class Meta:
        verbose_name = 'FetchWayBill'
        verbose_name_plural = 'FetchWayBills'

    def __str__(self):
        return '%s' % self.id

    def __str__(self):
        return '%s' % self.id


class ShipmentCancelReason(TimeStampedModel):
    shipment = models.ForeignKey(Shipment, on_delete=models.CASCADE)
    success = models.NullBooleanField(blank=True, null=True)
    reason = models.CharField(max_length=80, blank=True, null=True)
    comments = models.CharField(max_length=256, blank=True, null=True)
    cancelled_by = models.ForeignKey(
        User,
        blank=True,
        null=True,
        related_name='+',
        on_delete=models.SET_NULL)

    class Meta:
        verbose_name = 'ShipmentCancelReason'
        verbose_name_plural = 'ShipmentCancelReasons'

    def __str__(self):
        return '%s - %s' % (self.shipment, self.reason)

    def __str__(self):
        return '%s - %s' % (self.shipment, self.reason)


class CourierPartnerZipCode(models.Model):
    ENABLED = True
    DISABLED = False

    BOOLEAN_CHOICES = ((ENABLED, 'Enabled'), (DISABLED, 'Disabled'))

    courierpartner = models.ForeignKey(
        CourierPartner, related_name='zipcodes', on_delete=models.CASCADE)
    zipcode = models.ForeignKey(
        ZipCode,
        related_name='courierpartners',
        blank=True,
        null=True,
        on_delete=models.CASCADE)

    pincode = models.CharField(max_length=12, blank=True, null=True)
    active = models.BooleanField(
        choices=BOOLEAN_CHOICES, default=ENABLED, blank=True)
    route = models.CharField(max_length=16, blank=True, null=True)
    date_of_discontinuance = models.CharField(
        max_length=16, blank=True, null=True)
    city = models.CharField(max_length=128, blank=True, null=True)
    city_code = models.CharField(max_length=16, blank=True, null=True)
    state = models.CharField(max_length=128, blank=True, null=True)
    county = models.CharField(max_length=128, blank=True, null=True)
    state_code = models.CharField(max_length=16, blank=True, null=True)
    dccode = models.CharField(max_length=16, blank=True, null=True)

    class Meta:
        verbose_name_plural = "CourierPartnerZipCodes"
        ordering = [
            'courierpartner',
        ]
        unique_together = ('courierpartner', 'zipcode')

    def __str__(self):
        return "%s" % self.zipcode

    def __str__(self):
        return "%s" % self.zipcode


class OrderEdit(TimeStampedModel):
    """docstring for OrderEdit"""

    order = models.ForeignKey(
        Order, related_name='+', on_delete=models.CASCADE)

    # order_item  = models.ForeignKey(OrderItem, related_name='order_edit_items')
    # updated_quantity = models.IntegerField(default=1)
    # new_vendor = models.ForeignKey(Vendor, blank=True, null=True, on_delete=models.CASCADE)
    # extra_cost =models.DecimalField(max_digits=7, decimal_places=2, default=0.0, blank=True, null=True)

    # comments = models.TextField(blank=True, null=True)
    # coupon_code = models.ForeignKey(Coupon,related_name='+', blank=True, null=True)

    original_order_value = models.DecimalField(
        max_digits=15, decimal_places=2, default=0)
    new_order_value = models.DecimalField(
        max_digits=15, decimal_places=2, default=0)
    diff_amount = models.DecimalField(
        max_digits=15, decimal_places=2, default=0)


class OrderEditDetail(TimeStampedModel):

    order_edit = models.ForeignKey(
        OrderEdit, related_name='+', on_delete=models.CASCADE)
    order = models.ForeignKey(
        Order, related_name='+', on_delete=models.CASCADE)
    order_value = models.DecimalField(
        max_digits=15, decimal_places=2, default=0)
    comments = models.TextField(blank=True, null=True)
    coupon_code = models.ForeignKey(
        Coupon,
        related_name='+',
        blank=True,
        null=True,
        on_delete=models.SET_NULL)


    class Meta:
        verbose_name = "OrderEditDetail"
        verbose_name_plural = "OrderEditDetails"


class OrderCancel(TimeStampedModel):
    INITIATED = 'initiated'
    PROCESSED = 'processed'
    CANCELLED = 'cancelled'

    CANCEL_STATUSES = (
        (INITIATED, 'Initiated'),
        (PROCESSED, 'Processed'),
        (CANCELLED, 'Cancelled'), )
    REFUND_OPTIONS = (
        ('bank_transfer', 'Bank Transfer'),
        ('cust_credit', 'Customer Credit'), )
    refund_opt = models.CharField(
        choices=REFUND_OPTIONS, max_length=20, blank=True, null=True)
    order = models.ForeignKey(
        Order, related_name='+', on_delete=models.CASCADE)

    reason = models.TextField(blank=True, null=True)
    comment = models.TextField(blank=True, null=True)
    cancel_title = models.CharField(max_length=255, blank=True, null=True)
    # order cancel status
    cancel_date = models.DateField()
    cancel_status = models.CharField(
        choices=CANCEL_STATUSES, max_length=25, default=INITIATED)

    def __str__(self):
        return "%s" % self.order


class OrderCancelItem(TimeStampedModel):



    order = models.ForeignKey(Order, related_name='+',on_delete=models.CASCADE)
    vendor_product = models.ForeignKey(VendorProduct,related_name='+', blank=True, null=True,on_delete=models.CASCADE)
    quantity = models.PositiveSmallIntegerField(null=True,blank=True)

    # order cancel status
    cancel_status = models.CharField(
        choices=OrderCancel.CANCEL_STATUSES,
        max_length=25,
        default=OrderCancel.INITIATED)
    refund_opt = models.CharField(
        choices=OrderCancel.REFUND_OPTIONS,
        max_length=20,
        blank=True,
        null=True)
    reason = models.TextField(blank=True, null=True)
    comment = models.TextField(blank=True, null=True)
    cancel_date = models.DateField()

    class Meta:
        verbose_name = "OrderCancelItem"
        verbose_name_plural = "OrderCancelItems"

    def __str__(self):
        return "Order# %s product-%s quantity-%s" % (self.order.id,self.vendor_product.product, self.quantity)


class Refund(TimeStampedModel):
    order_cancel = models.OneToOneField(
        OrderCancel,
        related_name='+',
        blank=True,
        null=True,
        on_delete=models.CASCADE)
    order_cancel_item = models.OneToOneField(
        OrderCancelItem,
        related_name='+',
        blank=True,
        null=True,
        on_delete=models.CASCADE)
    order_return = models.OneToOneField(
        OrderReturn,
        related_name='+',
        blank=True,
        null=True,
        on_delete=models.CASCADE)
    account_no = models.CharField(max_length=50, blank=True, null=True)
    bank = models.CharField(max_length=255, blank=True, null=True)
    branch_name = models.CharField(max_length=255, blank=True, null=True)
    ifsc_code = models.CharField(max_length=50, blank=True, null=True)

    refund_date = models.DateField(blank=True, null=True)
    payment_txnid = models.CharField(max_length=255, blank=True, null=True)
    refund_amt = models.DecimalField(
        max_digits=15, decimal_places=2, default=0, blank=True, null=True)
    refund_response = models.TextField(blank=True, null=True)


class OrderReturnPolicy(models.Model):
    """order return policy at plaform level

    [description]

    Extends:
        models.Model

    Variables:
        return_window {[type]} -- [description]
        policy_details {[type]} -- [description]
    """
    return_window = models.PositiveSmallIntegerField(blank=True, null=True)
    policy_details = models.TextField(null=True, blank=True)


class VendorProductOrderReturnPolicy(models.Model):
    vendor_product = models.OneToOneField(
        VendorProduct, primary_key=True, on_delete=models.CASCADE)

    return_window = models.PositiveSmallIntegerField(blank=True, null=True)
    policy_details = models.TextField(null=True, blank=True)

    def __str__(self):
        return "%s" % self.vendor_product_id


class UserRewardPoint(TimeStampedModel):
    user = models.ForeignKey(
        User, null=True, related_name='+', on_delete=models.SET_NULL)
    order = models.ForeignKey(
        Order, related_name='+', on_delete=models.CASCADE)
    earned_reward_points = models.DecimalField(
        max_digits=9, decimal_places=2, default=0, blank=True, null=True)


    class Meta:
        verbose_name = "User Reward Point"
        verbose_name_plural = "User Reward Points"


class ShippingChargeReconciliation(TimeStampedModel):

    NET_BANKING_PAYMENT = 'net_banking'
    CREDIT_DEBIT_CARD_PAYMENT = 'credit_or_debit_card'
    CASH_ON_DELIVERY = 'cod'
    CHEQUE = 'cheque'

    SUBMITTED = 1
    COMPLETED = 2

    SHIPPING_CHARGE_STATUSES = ((SUBMITTED, 'Submitted'), (COMPLETED,
                                                           'Completed'))

    PAYMENT_METHODS = (
        (NET_BANKING_PAYMENT, 'Net Banking'),
        (CREDIT_DEBIT_CARD_PAYMENT, 'Credit / Debit Card'),
        (CASH_ON_DELIVERY, 'Cash on Delivery'),
        (CHEQUE, 'Cheque'), )
    courierpartner = models.ForeignKey(
        CourierPartner, on_delete=models.CASCADE)

    from_date = models.DateField()
    thru_date = models.DateField()
    amount = models.CharField(max_length=32, null=True, blank=True)
    paid_amt = models.CharField(max_length=255, blank=True, null=True)
    paid_date = models.DateField(blank=True, null=True)
    payment_txnid = models.CharField(max_length=255, blank=True, null=True)
    payment_method = models.CharField(
        choices=PAYMENT_METHODS, max_length=20, blank=True, null=True)
    status = models.PositiveSmallIntegerField(
        choices=SHIPPING_CHARGE_STATUSES, blank=True, null=True)

    class Meta:
        verbose_name_plural = "Shipping Charge Reconciliation"

    def __str__(self):
        return '%s' % self.courierpartner


class VendorDelOpt(TimeStampedModel):
    vendor = models.ForeignKey(
        Vendor, related_name='+', on_delete=models.CASCADE)
    del_opt = models.ForeignKey(
        DeliveryOption, related_name='+', on_delete=models.PROTECT)


    # percent can be customized for each vendor

    percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    class Meta:
        verbose_name = "VendorDelOpt"
        verbose_name_plural = "VendorDelOpts"


class OrderPayment(TimeStampedModel):
    """docstring for OrderPayment"""
    NET_BANKING_PAYMENT = 'net_banking'
    CREDIT_DEBIT_CARD_PAYMENT = 'credit_or_debit_card'
    CREDIT_CARD_PAYMENT = 'credit_card'
    DEBIT_CARD_PAYMENT = 'debit_card'
    UPI = 'upi'
    CASH_ON_DELIVERY = 'cod'
    STORE_CREDIT = 'store_credit'
    PAYTM_WALLET = 'paytm_wallet'
    PAYTM = 'paytm'
    PAYUMONEY = 'payumoney'
    PAYPAL = 'paypal'
    PAYPAL_CREDIT_DEBIT_CARD = 'paypal_debit_or_credit'

    # set of possible payment methods
    PAYMENT_METHODS = (
        (CASH_ON_DELIVERY, 'Cash on Delivery'),
        (PAYPAL, 'Paypal'),
        (PAYUMONEY, 'Payumoney'),
        (STORE_CREDIT, 'Customer Credit'),
        # (PAYTM, 'Paytm'),
    )

    # online pay type
    PAYMENT_TYPES = (
        (NET_BANKING_PAYMENT, 'Net Banking'),
        (CREDIT_CARD_PAYMENT, 'Credit Card'),
        (DEBIT_CARD_PAYMENT, 'Debit Card'),
        (UPI, 'Upi'), )
    order = models.ForeignKey(
        Order, related_name='order_payments', on_delete=models.CASCADE)
    payment_method = models.CharField(choices=PAYMENT_METHODS, max_length=50)
    online_pay_type = models.CharField(
        choices=PAYMENT_TYPES, max_length=50, null=True, blank=True)
    transaction_id = models.CharField(max_length=255)
    status = models.CharField(max_length=30, blank=True, null=True)
    payment_gateway_ref_id = models.CharField(
        max_length=255, blank=True, null=True)
    payment_gateway_status = models.CharField(
        max_length=30, blank=True, null=True)
    payment_gateway_err_code = models.CharField(
        max_length=255, blank=True, null=True)
    payment_gateway_err_description = models.TextField(blank=True, null=True)
    payment_gateway_tx_ts = models.CharField(
        max_length=255, blank=True, null=True)

    payment_gateway_attrs = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name = "OrderPayment"
        verbose_name_plural = "OrderPayments"

    def __str__(self):
        return "%s-%s" % (self.order, self.payment_method)


class VendorPayOpt(TimeStampedModel):
    vendor = models.ForeignKey(
        Vendor,
        related_name='+',
        on_delete=models.CASCADE,
        blank=True,
        null=True)
    pay_opt = models.CharField(
        choices=OrderPayment.PAYMENT_METHODS, max_length=50)

    is_platform = models.BooleanField(default=False)

    class Meta:
        verbose_name = "VendorPayOpt"
        verbose_name_plural = "VendorPayOpts"

    def __str__(self):
        if self.vendor:
            return "%s-%s" % (self.pay_opt, self.vendor)
        else:
            return "%s" % (self.pay_opt)


class PaymentGateway(TimeStampedModel):
    """docstring for PaymentGateway"""

    ENV_TYPES = (('production', 'Production'), ('test', 'Test'))
    environment = models.CharField(choices=ENV_TYPES, max_length=50)

    payment_method = models.CharField(
        choices=OrderPayment.PAYMENT_METHODS, max_length=50)
    vendor = models.ForeignKey(
        Vendor,
        related_name='+',
        on_delete=models.CASCADE,
        blank=True,
        null=True)

    is_platform = models.BooleanField(default=False)
    is_active = models.BooleanField(default=False)

    class Meta:
        verbose_name = "PaymentGateway"
        verbose_name_plural = "PaymentGateways"

    def __str__(self):
        if self.vendor:

            return "%s-%s-%s" % (self.environment, self.payment_method,
                                 self.vendor)

        else:
            return "%s-%s" % (self.environment, self.payment_method)


class PaymentGatewayParam(TimeStampedModel):
    """docstring for PaymentGatewayParam"""
    payment_gateway = models.ForeignKey(
        PaymentGateway, related_name='+', on_delete=models.CASCADE)

    key = models.CharField(max_length=255, blank=True, null=True)
    value = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        verbose_name = "PaymentGatewayParam"
        verbose_name_plural = "PaymentGatewayParams"


    def __str__(self):
        return "%s-%s" % (self.payment_gateway, self.key)


# payment gateway related models ****

class PG(TimeStampedModel , TitleDescriptionModel):
    """payment gateway

    [description]

    Extends:
        TimeStampedModel
        TitleDescriptionModel

    Variables:
        pg_api_enum {[type]} -- [description]
        code {[type]} -- [description]
    """

    pg_api_enum = models.CharField(choices=PG_API_ENUM, max_length=20)


    class Meta:
        verbose_name = "PG"
        verbose_name_plural = "PGs"

    def __str__(self):
        return self.title

class PGParam(TimeStampedModel):
    """payment gateway params at platform level

    prod/test payment gateway urls etc.

    Extends:
        TimeStampedModel

    Variables:
        pg {[type]} -- [description]
        key {[type]} -- [description]
        val {[type]} -- [description]
    """

    pg = models.ForeignKey(PG, related_name='+', on_delete=models.CASCADE)
    key = models.CharField( max_length=50)
    val = models.CharField( max_length=255)

    class Meta:
        verbose_name = "PGParam"
        verbose_name_plural = "PGParams"

    def __str__(self):
        return "%s-%s" % (self.key, self.val)


class VendorPG(TimeStampedModel , TitleDescriptionModel):
    """override payment gateway params at vendor level

    [description]

    Extends:
        TimeStampedModel
        TitleDescriptionModel

    Variables:
        pg_api_enum {[type]} -- [description]
        code {[type]} -- [description]
    """

    pg_api_enum = models.CharField(choices=PG_API_ENUM, max_length=20)
    vendor = models.ForeignKey(Vendor, related_name='+', on_delete=models.CASCADE)


    class Meta:
        verbose_name = "PG"
        verbose_name_plural = "PGs"

    def __str__(self):
        return self.title

class VendorPGParam(TimeStampedModel):
    """payment gateway params at vendor level

    vendor payment gateway account details etc.

    Extends:
        TimeStampedModel

    Variables:
        pg {[type]} -- [description]
        key {[type]} -- [description]
        val {[type]} -- [description]
    """

    vendor_pg = models.ForeignKey(VendorPG, related_name='+', on_delete=models.CASCADE)
    key = models.CharField( max_length=50)
    val = models.CharField( max_length=255)

    class Meta:
        verbose_name = "PGParam"
        verbose_name_plural = "PGParams"

    def __str__(self):
        return "%s-%s" % (self.key, self.val)


class OrdPGParam(TimeStampedModel):
    """order payment gateway params and their values

    [description]

    Extends:
        TimeStampedModel

    Variables:
        order {[type]} -- [description]
        key {[type]} -- [description]
        val {[type]} -- [description]
    """
    order = models.ForeignKey(
        Order, related_name='ord_pg_params', on_delete=models.CASCADE)

    key = models.CharField( max_length=50)
    val = models.CharField( max_length=255)


    class Meta:
        verbose_name = "OrdPGParam"
        verbose_name_plural = "OrdPGParams"

    def __str__(self):
        return "%s-%s" % (self.key,self.val)


# delivery api related models *****

class DelApi(TimeStampedModel, TitleDescriptionModel):
    """delivery api

    [description]

    Extends:
        TimeStampedModel
        TitleDescriptionModel

    Variables:
        is_active {bool} -- [description]
        del_api_enum {[type]} -- [description]
    """
    is_active = models.BooleanField(default=True)
    del_api_enum = models.CharField(choices=DEL_API_ENUM, max_length=20)

    class Meta:
        verbose_name = "DelApi"
        verbose_name_plural = "DelApis"

    def __str__(self):
        return self.title

class DelApiParam(TimeStampedModel):
    """delivery api params at platform level

    for recording k-v pairs like delivery api live, test url etc.

    Extends:
        TimeStampedModel

    Variables:
        del_api {[type]} -- [description]
        key {[type]} -- [description]
        val {[type]} -- [description]
    """

    del_api = models.ForeignKey(DelApi,related_name='+', on_delete=models.CASCADE)
    key = models.ForeignKey("DelApiKeyName",related_name='+', on_delete=models.CASCADE)

    # key = models.CharField( max_length=50)
    val = models.CharField( max_length=255)

    class Meta:
        verbose_name = "DelApiParam"
        verbose_name_plural = "DelApiParams"

class VendorDelApi(TimeStampedModel):
    """vendor delivery api

    [description]

    Extends:
        TimeStampedModel

    Variables:
        vendor {[type]} -- [description]
        is_active {bool} -- [description]
        del_api_enum {[type]} -- [description]
    """

    vendor = models.ForeignKey(Vendor, related_name='+', on_delete=models.CASCADE)
    is_active = models.BooleanField(default=True)
    del_api_enum = models.CharField(choices=DEL_API_ENUM, max_length=20)


    class Meta:
        verbose_name = "VendorDelApi"
        verbose_name_plural = "VendorDelApis"

class DelApiKeyName(TimeStampedModel):
    """delivery api keys list

    [description]

    Extends:
        TimeStampedModel

    Variables:
        del_api_enum {[type]} -- [description]
        name {[type]} -- [description]
    """
    del_api_enum = models.CharField(choices=DEL_API_ENUM, max_length=20)
    name = models.CharField( max_length=50)
    class Meta:
        verbose_name = "DelApiKeyName"
        verbose_name_plural = "DelApiKeyNames"

    def __str__(self):
        return self.name

class PGApiKeyName(TimeStampedModel):
    """payment gateway keys list

    [description]

    Extends:
        TimeStampedModel

    Variables:
        pg_api_enum {[type]} -- [description]
        name {[type]} -- [description]
    """

    pg_api_enum = models.CharField(choices=PG_API_ENUM, max_length=20)
    name = models.CharField( max_length=50)
    class Meta:
        verbose_name = "PGApiKeyName"
        verbose_name_plural = "PGApiKeyNames"

    def __str__(self):
        return self.name


class VendorDelApiParam(TimeStampedModel):
    """del api params at vendor level

    for recording k-v pairs like vendor account details etc.

    Extends:
        TimeStampedModel

    Variables:
        del_api {[type]} -- [description]
        key {[type]} -- [description]
        val {[type]} -- [description]
    """

    vendor_del_api = models.ForeignKey(VendorDelApi,related_name='+', on_delete=models.CASCADE)
    key = models.ForeignKey("DelApiKeyName",related_name='+', on_delete=models.CASCADE)
    # key = models.CharField( max_length=50)
    val = models.CharField( max_length=255)

    class Meta:
        verbose_name = "DelApiParam"
        verbose_name_plural = "DelApiParams"


class OrdCnsgnStatus(models.Model):
    """order tracking statuses -- history is maintained here

    [description]

    Extends:
        models.Model

    Variables:
        order {[type]} -- [description]
        del_api_enum {[type]} -- [description]
        status {[type]} -- [description]
        status_dt {[type]} -- [description]
    """

    # AWAITING_COLLECTION = 1
    # COLLECTED = 2
    # AT_DELIVERY_LOCATION = 3
    # OUT_FOR_DELIVERY = 4
    # DELIVERED = 5
    # PART_DELIVERED = 6
    # DELIVERY_ATTEMPTED = 7
    # DELAYED = 8
    # PLEASE_CALL = 9
    # AWAITING_DELIVERY = 10

    # CONSIGN_STATUSES = (
    #     (AWAITING_COLLECTION, 'Awaiting Collection'),
    #     (COLLECTED, 'Collected'),
    #     (AT_DELIVERY_LOCATION, 'At Delivery Location'),
    #     (OUT_FOR_DELIVERY, 'Out For Delivery'),
    #     (DELIVERED, 'Delivered'),
    #     (PART_DELIVERED, 'Part Delivered'),
    #     (DELIVERY_ATTEMPTED, 'Delivery Attempted'),
    #     (DELAYED, 'Delayed'),
    #     (PLEASE_CALL, 'Please Call'),
    #     (AWAITING_DELIVERY, 'Awaiting Delivery'), )

    # STATUS_TYPES = (("START", "Start"), ("END", "End"))

    order = models.ForeignKey(
        Order, related_name='order_consigns', on_delete=models.CASCADE)

    del_api_enum = models.CharField(choices=DEL_API_ENUM, max_length=50)

    status = models.ForeignKey(ConsignStatus,related_name='+', on_delete=models.SET_NULL, blank=True,null=True)
    status_dt = models.DateTimeField()

    # date = models.DateTimeField(blank=True)
    # value = models.IntegerField(
    #     choices=CONSIGN_STATUSES, blank=True, null=True)
    # status_type = models.CharField(
    #     choices=STATUS_TYPES, max_length=10, blank=True, null=True)

    class Meta:
        verbose_name = "OrdCnsgnStatus"
        verbose_name_plural = "OrdCnsgnStatuss"


class DelType(TimeStampedModel, TitleDescriptionModel):
    """delivery confirmation type on delivery to customer for a particular delivery api

    [description]

    Extends:
        TimeStampedModel
        TitleDescriptionModel

    Variables:
        code {[type]} -- [description]
        del_api_enum {[type]} -- [description]
    """

    code = models.CharField(max_length=20)
    del_api_enum = models.CharField(choices=DEL_API_ENUM, max_length=50)

    # DELIVERY_TYPES = (("DT01", "Signed for by consignee"),
    #                   ("DT02", "Secure Location – In the Porch"),
    #                   ("DT03", "Secure Location – Behind The Gate"),
    #                   ("DT04", "Secure Location – In the shed"),
    #                   ("DT05", "Secure Location – In the garage"),
    #                   ("DT06", "Secure Location – With porter/caretaker"),
    #                   ("DT07", "Secure Location – In conservatory"),
    #                   ("DT08", "Secure Location – In greenhouse"),
    #                   ("DT09", "Other Secure Location"),
    #                   ("DT10", "Left with neighbour"),
    #                   ("DT11", "Recipient Specified Delivery"),
    #                   )

    # order = models.ForeignKey(Order, related_name='+',
    #                           on_delete=models.CASCADE)
    # del_api_enum = models.ForeignKey(VendorDeliveryApi, related_name='+', on_delete=models.CASCADE)
    # date = models.DateTimeField(blank=True)
    # value = models.CharField(choices=DELIVERY_TYPES,
    #                          max_length=20, blank=True, null=True)

    class Meta:
        verbose_name = "DelType"
        verbose_name_plural = "DelTypes"

    def __str__(self):
        return "%s-%s" %(self.del_api_enum, self.title)


class DelChoice(TitleDescriptionModel, TimeStampedModel):
    """delivery choices

    [description]

    Extends:
        TitleDescriptionModel
        TimeStampedModel

    Variables:
        code {[type]} -- [description]
        del_api {[type]} -- [description]
    """
    code = models.CharField(max_length=20, blank=True, null=True)
    del_api_enum = models.CharField(choices=DEL_API_ENUM, max_length=50)

    class Meta:
        verbose_name = "DelChoice"
        verbose_name_plural = "DelChoices"

    def __str__(self):
        return "%s-%s" %(self.del_api_enum, self.title)


class ServiceCode(TimeStampedModel, TitleDescriptionModel):
    """service codes -- delivery options

    [description]

    Extends:
        TimeStampedModel
        TitleDescriptionModel

    Variables:
        PRICE {str} -- [description]
        WEIGHT {str} -- [description]
        PRICE_WEIGHT {str} -- [description]
        chrg_typeS {tuple} -- [description]
        ) {[type]} -- [description]
        chrgs {[type]} -- [description]
        max_wt_in_grams {[type]} -- [description]
        add_chrgs_per_kg {[type]} -- [description]
        code {[type]} -- [description]
        override_max_wt {[type]} -- [description]
        chrg_type {[type]} -- [description]
        del_api {[type]} -- [description]
        disp_ord {[type]} -- [description]
        is_weekday {bool} -- [description]
        is_sat {bool} -- [description]
        is_sunday {bool} -- [description]
        is_priority_svc {bool} -- [description]
    """

    PRICE = 'price'
    WEIGHT = 'wt'
    PRICE_WEIGHT = 'price_wt'
    chrg_typeS = ((PRICE, 'Price'), (WEIGHT, 'Weight'), (PRICE_WEIGHT, 'Both'))

    chrgs = models.DecimalField(
        max_digits=9, decimal_places=2, default=0.0, blank=True, null=True)
    max_wt_in_grams = models.DecimalField(
        max_digits=9, decimal_places=2, default=0.0, blank=True, null=True)
    add_chrgs_per_kg = models.DecimalField(
        max_digits=9, decimal_places=2, default=0.0, blank=True, null=True)
    code = models.CharField(max_length=20, blank=True, null=True)
    override_max_wt = models.DecimalField(
        max_digits=9, decimal_places=2, default=0.0, blank=True, null=True)
    chrg_type = models.CharField(choices=chrg_typeS, max_length=20)
    del_api_enum = models.CharField(choices=DEL_API_ENUM, max_length=50)
    disp_ord = models.IntegerField(default=0, blank=True, null=True)
    is_weekday = models.BooleanField(default=False)
    is_sat = models.BooleanField(default=False)
    is_sunday = models.BooleanField(default=False)
    is_priority_svc = models.BooleanField(default=False)

    class Meta:
        verbose_name = "ServiceCode"
        verbose_name_plural = "ServiceCodes"

    def __str__(self):
        return "%s-%s" %(self.del_api_enum, self.title)


class SvcCodeDelZoneMap(TimeStampedModel):
    """delzones for a service code

    [description]

    Extends:
        TimeStampedModel

    Variables:
        svc_code {[type]} -- [description]
        del_zone {[type]} -- [description]
    """
    svc_code = models.ForeignKey(ServiceCode, on_delete=models.CASCADE)
    del_zone = models.ForeignKey('DelZone', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "SvcCodeDelZoneMap"
        verbose_name_plural = "SvcCodeDelZoneMaps"


class DelZone(TimeStampedModel, TitleDescriptionModel):
    """delivery zone

    [description]

    Extends:
        TimeStampedModel
        TitleDescriptionModel

    """

    class Meta:
        verbose_name = "DelZone"
        verbose_name_plural = "DelZones"

    def __str__(self):
        return  self.title


class DelZonePostcode(TimeStampedModel):
    """postcodes of a delivery zone

    [description]

    Extends:
        TimeStampedModel

    Variables:
        del_zone {[type]} -- [description]
        postcode {[type]} -- [description]
    """

    del_zone = models.ForeignKey(DelZone, on_delete=models.CASCADE)
    postcode = models.CharField(max_length=20)

    class Meta:
        verbose_name = "DelZonePostcode"
        verbose_name_plural = "DelZonePostcodes"


class VendorSvcCodeChrg(TimeStampedModel):
    """[summary]

    [description]

    Extends:
        TimeStampedModel

    Variables:
        vendor {[type]} -- [description]
        svc_code {[type]} -- [description]
        charge {[type]} -- [description]
        add_chrgs_per_kg {[type]} -- [description]
    """

    vendor = models.ForeignKey(
        Vendor, related_name='+', on_delete=models.CASCADE)
    svc_code = models.ForeignKey(
        ServiceCode, related_name='+', on_delete=models.CASCADE)
    chrgs = models.DecimalField(
        max_digits=9, decimal_places=2, default=0.0, blank=True, null=True)
    add_chrgs_per_kg = models.DecimalField(
        max_digits=9, decimal_places=2, default=0.0, blank=True, null=True)

    class Meta:
        verbose_name = "VendorSvcCodeChrg"
        verbose_name_plural = "VendorSvcCodeChrgs"


class DelChoiceSvcCodeMap(TimeStampedModel):
    """del choice -- service code mappings

    this model is specific to dhl-parcel-uk

    Extends:
        TimeStampedModel

    Variables:
        del_choice {[type]} -- [description]
        svc_code {[type]} -- [description]
        code {[type]} -- [description]
    """
    del_choice = models.ForeignKey(
        DelChoice, related_name='+', on_delete=models.CASCADE)
    svc_code = models.ForeignKey(
        ServiceCode, related_name='+', on_delete=models.CASCADE)
    code = models.CharField(max_length=20, blank=True, null=True)

    class Meta:
        verbose_name = "DelChoiceSvcCodeMap"
        verbose_name_plural = "DelChoiceSvcCodeMaps"


class DelSlot(TimeStampedModel, TitleDescriptionModel):
    """delivery slots -- for a particular delivery api

    [description]

    Extends:
        TimeStampedModel
        TitleDescriptionModel

    Variables:
        code {[type]} -- [description]
        from_time {[type]} -- [description]
        till_time {[type]} -- [description]
        is_weekday {bool} -- [description]
        is_sat {bool} -- [description]
        is_sunday {bool} -- [description]
        max_num_dels {[type]} -- [description]
        del_api_enum {[type]} -- [description]
    """
    code = models.CharField(max_length=20, blank=True, null=True)
    from_time = models.TimeField(blank=True, null=True)
    till_time = models.TimeField(blank=True, null=True)
    is_weekday = models.BooleanField(default=False)
    is_sat = models.BooleanField(default=False)
    is_sunday = models.BooleanField(default=False)

    max_num_dels = models.IntegerField(default=0, blank=True, null=True)

    del_api_enum = models.CharField(choices=DEL_API_ENUM, max_length=20)

    class Meta:
        verbose_name = "DelSlot"
        verbose_name_plural = "DelSlots"

    def __str__(self):
        return "%s-%s" %(self.del_api_enum, self.title)


class SvcCodeDelSlotMap(TimeStampedModel):
    """servicecode -- delivery slot mappings

    [description]

    Extends:
        TimeStampedModel

    Variables:
        svc_code {[type]} -- [description]
        del_slot {[type]} -- [description]
    """

    svc_code = models.ForeignKey(
        ServiceCode, related_name='+', on_delete=models.CASCADE)
    del_slot = models.ForeignKey(
        DelSlot, related_name='+', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "SvcCodeDelSlotMap"
        verbose_name_plural = "SvcCodeDelSlotMaps"

# extra models
class CollectionRequest(TimeStampedModel):
    """
    Description: Model Description
    """
    vendor = models.ForeignKey(Vendor, related_name='+', on_delete=models.CASCADE)
    collection_date  = models.DateField(blank=True, null=True)
    closed_for_lunch  = models.BooleanField(default=False)
    earliest_time   = models.TimeField(blank=True, null=True)
    latest_time   = models.TimeField(blank=True, null=True)
    special_instructions = models.CharField(max_length=255)
    collection_job_number = models.CharField(max_length=255)
    booking_message = models.CharField(max_length=255)



    class Meta:
        verbose_name = "CollectionRequest"
        verbose_name_plural = "CollectionRequests"


class Consignment(TimeStampedModel):
    """
    Description: Model Description
    """
    collection_req = models.ForeignKey(CollectionRequest, related_name='+', on_delete=models.CASCADE)
    consignment_number = models.CharField(max_length=255, blank=True, null=True)
    service_key = models.CharField(max_length=5, blank=True, null=True)
    pre_del_notification = models.CharField(max_length=255, blank=True, null=True)
    order = models.ForeignKey(Order, related_name='order_consign_number', on_delete=models.CASCADE)
    identifier_type = models.CharField(max_length=255, blank=True, null=True)
    identifier_value = models.CharField(max_length=255, blank=True, null=True)
    label_file = models.FileField(upload_to='dhl_api/label',blank=True,null=True)
    label_base64 = models.CharField(max_length=1024, blank=True, null=True)

    # # sending with consignment request
    items = models.IntegerField(blank=True,null=True)
    total_weight = models.DecimalField(max_digits=5, decimal_places=2)
    customer_reference = models.CharField(max_length=20, blank=True, null=True)
    alternative_reference = models.CharField(max_length=20, blank=True, null=True)
    extended_cover_units =  models.PositiveSmallIntegerField(default=0)
    exchange_on_delivery = models.BooleanField(default=False)
    bookin = models.BooleanField(default=False)
    in_box_return = models.BooleanField(default=False)
    label_format = models.CharField(max_length=25, default="PDF200dpi6x4")

    class Meta:
        verbose_name = "Consignment"
        verbose_name_plural = "Consignments"

class DelAddress(TimeStampedModel):
    """
    Description: Model Description
    """

    consignment = models.ForeignKey(Consignment, related_name='+', on_delete=models.CASCADE)
    business_name = models.CharField(max_length=35, blank=True, null=True)
    address1 = models.CharField(max_length=35, blank=True, null=True)
    address2 = models.CharField(max_length=35, blank=True, null=True)
    address3 = models.CharField(max_length=35, blank=True, null=True)
    postal_town = models.CharField(max_length=35, blank=True, null=True)
    county = models.CharField(max_length=35, blank=True, null=True)
    postcode = models.CharField(max_length=15, blank=True, null=True)
    country_code = models.CharField(max_length=20, blank=True, null=True)
    address_type = models.CharField(max_length=50, blank=True, null=True)


    class Meta:
        verbose_name = "DelAddress"
        verbose_name_plural = "DelAddresses"

class DelContactInfo(TimeStampedModel):
    """
    Description: Model Description
    """
    PHONE = 'phone'
    EMAIL = 'email'
    NONE = 'none'
    pre_del_note_types = ((PHONE, 'Phone'), (EMAIL, 'Email'), (NONE, 'None'))

    DELIVERY = 'delivery_address'
    RECIPIENT = 'recipient_address'
    contact_types = ((DELIVERY, 'Delivery Address'), (RECIPIENT, 'Recipient Address'))

    MOBILE = 'mobile'
    LANDLINE = 'phone'
    contact_number_types = ((MOBILE, 'Mobile'), (LANDLINE, 'Landline'))

    contact_type = models.CharField(choices=contact_types, max_length=20)
    contact_number_type = models.CharField(choices=contact_number_types, max_length=20, blank=True, null=True)
    local_contact_name = models.CharField(max_length=35, blank=True, null=True)
    local_contact_number = models.CharField(max_length=35, blank=True, null=True)
    local_contact_email = models.CharField(max_length=60, blank=True, null=True)
    pre_delivery_notification_type = models.CharField(choices=pre_del_note_types, max_length=20, blank=True, null=True)
    special_instructions = models.CharField(max_length=60, blank=True, null=True)
    secure_location = models.CharField(max_length=60, blank=True, null=True)



    class Meta:
        verbose_name = "DelContactInfo"
        verbose_name_plural = "DelContactInfos"


class DhlAuthToken(TimeStampedModel):
    """
    Description: Model Description
    # update authtoken each time in single record
    """
    vendor = models.ForeignKey(Vendor, related_name='+', on_delete=models.CASCADE)
    auth_token = models.CharField(max_length=255)
    account_no = models.CharField(max_length=255)
    is_valid = models.BooleanField(default=True)


    class Meta:
        pass
# parcels


class StoreOrder(TimeStampedModel):
    """docstring for OrderGenUser"""
    order = models.ForeignKey(Order, related_name='order_creators', on_delete=models.CASCADE)
    staff_name = models.CharField(max_length=128, blank=True, null=True)
    user = models.ForeignKey(User, null=True, related_name='+', on_delete=models.SET_NULL)
    payment_modes = (("cash", 'Cash'), ("card", 'Card'),("upi","UPI"))
    txn_id = models.CharField(max_length=255,blank=True, null=True)
    payment_mode = models.CharField(choices=payment_modes, max_length=20, blank=True, null=True)

class StockUpdateUser(TimeStampedModel):
    """docstring for StockUpdateUser"""
    old_quantity = models.IntegerField(blank=True, null=True, default=0)
    up_quantity = models.IntegerField(blank=True, null=True, default=0)
    productstocksummary = models.ForeignKey(ProductStockSummary, related_name='+', on_delete=models.CASCADE)
    user = models.ForeignKey(User, null=True, related_name='+', on_delete=models.SET_NULL)

        
"""
there are service points which covers some pincodes from there user can
pickup or they can use dunzo from there. it might be virtual shop or 
some other shop from where one can take and go
"""
class ServPoint(TitleSlugDescriptionModel,TimeStampedModel):
    """
    Description: Model Description
    """
    phone_no = models.CharField(max_length=20)
    address_1 = models.CharField(max_length=255, blank=True, null=True)
    address_2 = models.CharField(max_length=255, blank=True, null=True)
    state = models.ForeignKey(StateProvince, related_name='+', max_length=3, to_field="iso_code", blank=True, null=True, on_delete=models.PROTECT)
    city = models.CharField(max_length=255, blank=True, null=True, verbose_name='City')
    county = models.CharField(max_length=100, blank=True, null=True)
    country = models.CharField(max_length=50, blank=True, null=True)
    pincode = models.CharField(max_length=10, blank=True, null=True)
    city_name = models.CharField(max_length=100, blank=True, null=True)
    is_active = models.BooleanField(default=False)


    class Meta:
        verbose_name = "Service Point"
        verbose_name_plural = "Service Points"

    def __str__(self):
        return self.title


class ServPointZipCode(TimeStampedModel):
    """
    Description: Model Description
    one service point can have serve multiple zipcode
    """
    serv_point = models.ForeignKey(ServPoint, related_name='servpoint_pincodes', on_delete=models.CASCADE, blank=True, null=True)
    zipcode = models.ForeignKey(ZipCode, related_name='+', blank=True, null=True, on_delete=models.CASCADE)

    class Meta:
        verbose_name = "Service Point ZipCode"
        verbose_name_plural = "Service Point ZipCodes"

    


class CustomerServPoint(TimeStampedModel):
    """
    Description: Model Description
    one user will connected to one or multiple service points
    """
    servpoint_zipcode = models.ForeignKey(ServPointZipCode, related_name='customer_servpoints', on_delete=models.CASCADE, blank=True, null=True)
    user = models.ForeignKey(User, related_name='+', on_delete=models.CASCADE, null=True, blank=True)

    class Meta:
        verbose_name = "Customer Service Point"
        verbose_name_plural = "Customer Service Points"


# have masters screen for above two screens and customer will select the screen while checkout
# service availabilty also can include ServPointZipCode
# manage service point deliveries





