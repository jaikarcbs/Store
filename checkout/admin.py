from dal import autocomplete
from django import forms
from django.contrib import admin
from django.contrib.auth.models import User

from catalog.admin import NonSuperUserSavePermissionDeniedAdminMixin, AdminFormNonSuperUserSavePermissionDeniedMixin, \
    AdminFormWithRequestMixin
from catalog.models import VendorAdminUser, Vendor, VendorProduct
from myutils import admin_customization
from myutils.views import download_invoice_pdf, download_order_pdf, order_export_as_csv_action
from .models import Cash_On_Delivery_Charges, Order, OrderItem, ProductStockIssue, \
    InvoiceSetup, OrderItemTax, PaytmPaymentHistory, PayuMoneyPaymentHistory, CourierPartner, \
    TrackingOrWayBillNumber, Shipment, NonDeliveryReportData, FetchWayBills, \
    ShipmentCancelReason, CourierPartnerZipCode, CourierPartnerUser, OrderReturnPolicy, ShippingChargeReconciliation,VendorProductOrderReturnPolicy
from .models import Invoice, OrderPickupRequest, OrderConversation, OrderReturnReason, OrderReturnItem,OrderReturnItemImage, \
    OrderCancelReason, OrderCancel,OrderCancelItem, Refund,OrderPayment,PaymentGateway,PaymentGatewayParam,\
    SvcCodeDelZoneMap, DelChoiceSvcCodeMap, SvcCodeDelSlotMap, ServiceCode, DelApi, DelApiParam, VendorDelApi, DelApiKeyName, \
    VendorDelApiParam, DelType, DelChoice, DelZone, DelZonePostcode ,VendorSvcCodeChrg, DelSlot, ConsignStatus, ServPointZipCode, ServPoint


class CashOnDeliveryChargesAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        fields = '__all__'
        model = Cash_On_Delivery_Charges

    def clean(self):

        if not self.instance:
            count = Cash_On_Delivery_Charges.objects.all().count()
            if count > 0:
                raise forms.ValidationError(
                    "Cash On Delivery Charges has already been setup !"
                )


class CashOnDeliveryChargesAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin,
                                 admin.ModelAdmin):
    form = CashOnDeliveryChargesAdminForm

    list_display = (u'id', 'created', 'modified', 'charge_percent')
    # list_filter = ('created', 'modified')


admin.site.register(Cash_On_Delivery_Charges, CashOnDeliveryChargesAdmin)


class OrderItemForm(forms.ModelForm):
    class Meta:
        model = OrderItem
        fields = '__all__'
        widgets = {'vendor_product': autocomplete.ModelSelect2(url='vendorproduct-autocomplete'), }


class OrderConversationForm(forms.ModelForm):
    message = forms.CharField(widget=forms.Textarea, label='Message')

    class Meta:
        model = OrderConversation
        fields = '__all__'


class OrderPickupRequestInline(admin.TabularInline):
    """
        Tabular Inline View for OrderPickupRequest
    """
    model = OrderPickupRequest
    # min_num = 3
    max_num = 1
    # extra = 1
    # raw_id_fields = (,)

    readonly_fields = ('vendor_admin', 'comment',)

    def get_queryset(self, request):
        """Limit to current vendor's orders."""
        qs = super(OrderPickupRequestInline, self).get_queryset(request)

        qs = qs.select_related('vendor_admin', )

        return qs


class OrderConversationInline(admin.TabularInline):
    """
        Tabular Inline View for OrderConversation
    """
    form = OrderConversationForm
    model = OrderConversation
    # min_num = 1
    # max_num = 20
    extra = 1

    # raw_id_fields = (,)
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'vendor_admin':
            kwargs["queryset"] = User.objects.filter(is_staff=True)

        if db_field.name == 'super_user':
            kwargs["queryset"] = User.objects.filter(is_superuser=True)

        return super(OrderConversationInline, self).formfield_for_foreignkey(
            db_field, request, **kwargs)

    def get_queryset(self, request):
        """Limit to current vendor's orders."""
        qs = super(OrderConversationInline, self).get_queryset(request)

        qs = qs.select_related('vendor_admin', 'super_user', )

        return qs
        # if request.user.is_superuser or request.user.is_staff:
        #     # It is mine, all mine. Just return everything.
        #     return qs

        # vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
        # return qs.filter(vendor=vendor_admin_user.vendor)


class OrderItemInline(admin.TabularInline):
    form = OrderItemForm

    model = OrderItem
    extra = 0
    list_display = (
        u'id',
        'created',
        'modified',
        'title',
        'vendor_product',
        'quantity',
        'price_excl_tax',
        'discount_percent',
        'discounted_price',
        'order',
        'tax_class',
        'tax_class_title',
        'tax_class_percent',
        'weight_in_grams',
        'tax_amount',
        'item_total',
        'universal_product_sku',
        'vendor_sku',

    )
    list_filter = ('order', 'tax_class')
    # raw_id_fields = ('vendor_product',)

    list_select_related = ('order', 'tax_class', 'vendor_product__product', 'vendor_product__vendor',)

    def get_queryset(self, request):
        """Limit to current vendor's orders."""
        qs = super(OrderItemInline, self).get_queryset(request)

        qs = qs.select_related('tax_class', 'vendor_product__vendor', 'vendor_product__product', )

        if request.user.is_superuser or request.user.is_staff:
            # It is mine, all mine. Just return everything.
            return qs

        vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
        return qs.filter(order__vendor=vendor_admin_user.vendor)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'vendor_product':
            if not (request.user.is_superuser or request.user.is_staff):

                vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
                kwargs["queryset"] = VendorProduct.objects.filter(vendor=vendor_admin_user.vendor) \
                    .select_related('vendor').select_related('product')
            else:
                kwargs["queryset"] = VendorProduct.objects.all() \
                    .select_related('vendor').select_related('product')

        return super(OrderItemInline, self).formfield_for_foreignkey(
            db_field, request, **kwargs)

    # list_display = (
    #     u'id',
    #     'created',
    #     'modified',
    #     'vendor_product',
    #     'quantity',
    #     'price_excl_tax',
    #     'discount_percent',
    #     'order',
    #     'tax_class',
    #     'tax_class_percent',
    #     'weight_in_grams',
    # )
    # list_filter = ('created', 'modified', 'order', 'tax_class')
    # raw_id_fields = ('vendor_product',)

    def get_readonly_fields(self, request, obj=None):
        skips = (
            u'id',
            'created',
            'modified',
            'title',
            'vendor_product',
            'quantity',
            'price_excl_tax',
            'discount_percent',
            'discounted_price',
            'order',
            'tax_class',
            'tax_class_title',
            'tax_class_percent',
            'weight_in_grams',
            'tax_amount',
            'item_total',
        )
        # skips = (u'id', 'created', 'modified', 'title', 'vendor_product', 'quantity', 'price_excl_tax',
        #  'discount_percent', 'order', 'tax_class', 'tax_class_percent', 'weight_in_grams', )
        fields = super(OrderItemInline, self).get_readonly_fields(request, obj)

        if not (request.user.is_superuser or request.user.is_staff):
            return fields + skips
        return fields


class OrderPaymentInline(admin.TabularInline):
    # form = OrderPaymentForm

    model = OrderPayment
    extra = 0
    list_display = (
        u'id',
        'created',
        'modified',
        'order',
        'payment_method',
        'online_pay_type',
        'transaction_id',
        'status',
        'payment_gateway_ref_id',
        'payment_gateway_status',
        'payment_gateway_err_code',
        'payment_gateway_err_description',
        'payment_gateway_tx_ts',
        'payment_gateway_attrs',
       

    )
    list_filter = ('order',)


# TODO: add new fields to fieldsets
class OrderAdmin(admin.ModelAdmin):
    list_select_related = ('shipping_city', 'shipping_state', 'billing_city',
                           'billing_state', 'user', 'vendor', 'delivery_option', 'entry_tax',)

    list_display = (
        u'id',
        'created',
        'modified',
        'email',
        'phone',
        'gst_no',
        'shipping_name',
        'shipping_phone_no',
        'shipping_address_1',
        'shipping_address_2',
        'shipping_city',
        'shipping_city_name',
        'shipping_state_name',
        'shipping_state',
        'shipping_country',
        'shipping_zip',
        'billing_name',
        'billing_phone_no',
        'billing_address_1',
        'billing_address_2',
        'billing_city',
        'billing_city_name',
        'billing_state_name',
        'billing_state',
        'billing_country',
        'billing_zip',
        'order_date',
        'status',
        'ip_address',
        'user',
        'transaction_id',
        'vendor',
        'vendor_title',
        'vendor_state_id',
        'payment_method',
        'delivery_instructions',
        'cash_on_delivery_percent',
        'cash_on_delivery_charges',
        'shipping_charges_slab_from_gms',
        'shipping_charges_slab_to_gms',
        'shipping_charges',
        'delivery_option',
        'delivery_option_title',
        'delivery_option_percent',
        'delivery_option_charges',
        'avail_credit',
        'availed_credit_amount',
        'entry_tax',
        'entry_tax_title',
        'entry_tax_percent',
        'entry_tax_amount',
        'balance_payable_by_payment_method',
        'order_total',
        'comments',
        'airway_bill_no',
        # 'carrier_code',
        # 'service_code',
        # 'package_code',
        'paypal_auth_id',
        'paypal_order_id',
        'paypal_order_url',
        'paypal_refund_url',

        'payment_is_platform_level',
        'is_payment_done',
        'mihpayid',
        'payment_gateway_mode',
        'payment_gateway_status',
        'payment_gateway_type',
        'bank_ref_num',
        'payu_money_id',
        'error_code',
        'error_message',

        'is_paytm_payment_done',
        'paytm_payment_txnid',
        'paytm_payment_banktxnid',
        'paytm_payment_bankname',
        'paytm_payment_respcode',
        'paytm_payment_paymentmode',
        'paytm_payment_gatewayname',
        'paytm_payment_merchant_id',
        'paytm_payment_respmsg',
        'paytm_payment_status',
        'visible_to_vendor',
    )
    list_filter = (
        # 'created',
        # 'modified',
        'order_date',
        # 'user',
        # 'vendor',
        # 'delivery_option',
        'avail_credit',
    )
    # raw_id_fields = ('shipping_city', 'billing_city')

    # list_display = (
    #     u'id',
    #     'created',
    #     'modified',
    #     'email',
    #     'phone',
    #     'shipping_name',
    #     'shipping_address_1',
    #     'shipping_address_2',
    #     'shipping_city',
    #     'shipping_state',
    #     'shipping_country',
    #     'shipping_zip',
    #     'billing_name',
    #     'billing_address_1',
    #     'billing_address_2',
    #     'billing_city',
    #     'billing_state',
    #     'billing_country',
    #     'billing_zip',
    #     'order_date',
    #     'status',
    #     'ip_address',
    #     'user',
    #     'transaction_id',
    #     'vendor',
    #     'payment_method',
    #     'delivery_instructions',
    #     'cash_on_delivery_percent',
    #     'cash_on_delivery_charges',
    #     'shipping_charges_slab_from_gms',
    #     'shipping_charges_slab_to_gms',
    #     'shipping_charges',
    #     'delivery_option',
    #     'delivery_option_percent',
    #     'delivery_option_charges',
    #     'avail_credit',
    #     'availed_credit_amount',
    #     'entry_tax',
    #     'balance_payable_by_payment_method',

    # )
    # list_filter = (
    #     'status',
    #     'created',
    #     'modified',
    #     'shipping_state',
    #     'billing_state',
    #     'order_date',
    #     'user',
    #     'vendor',
    #     'avail_credit',
    # )
    search_fields = (
        'user__username', 'email', 'shipping_name', 'billing_name', 'id', 'transaction_id')
    inlines = [OrderItemInline,OrderPaymentInline, OrderConversationInline, OrderPickupRequestInline, ]

    # fields = (

    #     'email',
    #     'phone',
    #     'shipping_name',
    #     'shipping_address_1',
    #     'shipping_address_2',
    #     'shipping_city',
    #     'shipping_city_name',
    #     'shipping_state_name',
    #     'shipping_state',
    #     'shipping_country',
    #     'shipping_zip',
    #     'billing_name',
    #     'billing_address_1',
    #     'billing_address_2',
    #     'billing_city',
    #     'billing_city_name',
    #     'billing_state_name',
    #     'billing_state',
    #     'billing_country',
    #     'billing_zip',
    #     # 'order_date',
    #     'status',
    #     'ip_address',
    #     #' last_updated',
    #     'user',
    #     'transaction_id',
    #     'vendor',
    #     'vendor_title',
    #     'vendor_state_id',
    #     'payment_method',
    #     'delivery_instructions',
    #     'cash_on_delivery_percent',
    #     'cash_on_delivery_charges',
    #     'shipping_charges_slab_from_gms',
    #     'shipping_charges_slab_to_gms',
    #     'shipping_charges',
    #     'delivery_option',
    #     'delivery_option_title',
    #     'delivery_option_percent',
    #     'delivery_option_charges',
    #     'avail_credit',
    #     'availed_credit_amount',
    #     'entry_tax_percent',
    #     'entry_tax',
    #     'entry_tax_title',
    #     'entry_tax_amount',
    #     'balance_payable_by_payment_method',
    #     'order_total',
    #     'comments',
    #     'airway_bill_no',
    #     'is_payment_done',
    #     #' txnid',
    #     'mihpayid',
    #     'payment_gateway_mode',
    #     'payment_gateway_status',
    #     'payment_gateway_type',
    #     'bank_ref_num',
    #     'payu_money_id',
    #     'error_code',
    #     'error_message',
    #     'coupon_code',
    #     'coupon',
    #     'coupon_discount_percent',
    #     'coupon_discount_amount',
    #     'coupon_discount_type',
    #     'coupon_applicable_total',
    #     'shipment_dispatch_document',
    #     'ship_doc_upload_by',
    #     #' ship_doc_upload_date',
    #     'invoice_document',
    #     'inv_doc_upload_by',
    #     #' inv_doc_upload_date',
    #     'super_user_comments',
    #     )

    fieldsets = (
        ('Basics', {'fields': ('status', 'user', 'email', 'phone', 'gst_no','delivery_date')}),
        ('Vendor', {'fields': ('vendor', 'vendor_title', 'vendor_exact_business_name', 'vendor_state_id','visible_to_vendor')}),
        ('Shipping', {'fields': ('shipping_phone_no','shipping_name', 'shipping_address_1',
                                 'shipping_address_2', 'shipping_city', 'shipping_city_name',
                                 'shipping_state', 'shipping_state_name',
                                 'shipping_zip', 'shipping_country')}),
        ('Billing', {'fields': ('billing_phone_no','billing_name', 'billing_address_1',
                                'billing_address_2', 'billing_city', 'billing_city_name',
                                'billing_state', 'billing_state_name',
                                'billing_zip', 'billing_country')}),
        ('Payment Method', {'fields': ('payment_method',
                                       'balance_payable_by_payment_method',)}),
        ('Delivery Option', {'fields': (
            # 'shipping_charge_type',
            'shipping_charges_slab_from_gms',
            'shipping_charges_slab_to_gms',
            'shipping_charges_slab_from_price',
            'shipping_charges_slab_to_price',
            'shipping_charges',
            'delivery_option',
            'delivery_option_title',
            'delivery_option_percent',
            'delivery_option_charges',
            'delivery_instructions',)}),
        ('Cash On Delivery', {'fields': (
            'cash_on_delivery_percent',
            'cash_on_delivery_charges',)}),

        ('Entry Tax', {'fields': ('entry_tax', 'entry_tax_title', 'entry_tax_percent',
                                  'entry_tax_amount',)}),
        ('Credit', {'fields': (
            'avail_credit',
            'availed_credit_amount',)}),
        ('Order Total', {'fields': ('order_total',)}),

        ('Others', {'fields': (
            'ip_address',
            'transaction_id',
        )}),
        ('Paypal', {'fields': (
                    'paypal_auth_id',
                    'paypal_order_id',
                    'paypal_order_url',
                    'paypal_refund_url',
                    'payment_is_platform_level',
                )}),

        ('PayU Payment Gateway', {'fields': (
            'is_payment_done',
            'mihpayid',
            'payment_gateway_mode',
            'payment_gateway_status',
            'payment_gateway_type',
            'bank_ref_num',
            'payu_money_id',
            'error_code',
            'error_message',
        )
        }),

        ('Paytm Payment Gateway', {'fields': (
            'is_paytm_payment_done',
            'paytm_payment_txnid',
            'paytm_payment_banktxnid',
            'paytm_payment_bankname',
            'paytm_payment_respcode',
            'paytm_payment_paymentmode',
            'paytm_payment_gatewayname',
            'paytm_payment_merchant_id',
            'paytm_payment_respmsg',
            'paytm_payment_status',
        )
        }),

        ('Coupon Details', {'fields': (
            'coupon_code',
            'coupon_discount_type',
            'coupon_discount_percent',
            'coupon_discount_amount',

            'coupon_applicable_total',
        )
        }
        ),
        ('Courier Partner', {'fields': (
            'courier_partner',
            
        )
        }
        ),

        ('Dispatch Related Details', {'fields': (
            'comments',
            'airway_bill_no',
            'airway_bill_no_document',
            'airway_bill_no_doc_upload_by',

            'shipment_dispatch_document',
            'ship_doc_upload_by',
            # 'ship_doc_upload_date',

            'invoice_document',
            'inv_doc_upload_by',
            # 'inv_doc_upload_date',

            'super_user_comments',
        )}),

    )

    readonly_fields = ('transaction_id','ship_doc_upload_by', 'inv_doc_upload_by', 'airway_bill_no_doc_upload_by','paypal_auth_id','paypal_order_id','paypal_order_url','paypal_refund_url','payment_is_platform_level',)

    def get_readonly_fields(self, request, obj=None):
        skips = (u'id',
                 'created',
                 'modified',
                 'email',
                 'phone',
                 'shipping_name',
                 'shipping_address_1',
                 'shipping_address_2',
                 'shipping_city',
                 'shipping_city_name',
                 'shipping_state_name',
                 'shipping_state',
                 'shipping_country',
                 'shipping_zip',
                 'billing_name',
                 'billing_address_1',
                 'billing_address_2',
                 'billing_city',
                 'billing_city_name',
                 'billing_state_name',
                 'billing_state',
                 'billing_country',
                 'billing_zip',
                 'order_date',
                 # 'status',
                 'ip_address',
                 'user',
                 'transaction_id',
                 'vendor',
                 'vendor_title',
                 'vendor_state_id',
                 'payment_method',
                 'delivery_instructions',
                 'cash_on_delivery_percent',
                 'cash_on_delivery_charges',
                 'shipping_charges_slab_from_gms',
                 'shipping_charges_slab_to_gms',
                 'shipping_charges',
                 'delivery_option',
                 'delivery_option_title',
                 'delivery_option_percent',
                 'delivery_option_charges',
                 'avail_credit',
                 'availed_credit_amount',
                 'entry_tax',
                 'entry_tax_title',
                 'entry_tax_percent',
                 'entry_tax_amount',
                 'balance_payable_by_payment_method',
                 'order_total',

                 # 'is_payment_done',
                 'mihpayid',
                 'payment_gateway_mode',
                 'payment_gateway_status',
                 'payment_gateway_type',
                 'bank_ref_num',
                 'payu_money_id',
                 'error_code',
                 'error_message',

                 # Paytm payment *****
                 # 'is_paytm_payment_done',
                 'paytm_payment_txnid',
                 'paytm_payment_banktxnid',
                 'paytm_payment_bankname',
                 'paytm_payment_respcode',
                 'paytm_payment_paymentmode',
                 'paytm_payment_gatewayname',
                 'paytm_payment_merchant_id',
                 'paytm_payment_respmsg',
                 'paytm_payment_status',

                 'shipment_dispatch_document', 'ship_doc_upload_by',
                 # 'ship_doc_upload_date', \
                 'invoice_document', 'inv_doc_upload_by',
                 # 'inv_doc_upload_date',\
                 'super_user_comments',
                 )

        # skips = (u'id', 'created', 'modified', \
        #     'email', 'phone',\
        #     'shipping_name', 'shipping_address_1', 'shipping_address_2', 'shipping_city',\
        #     'shipping_state', 'shipping_country', 'shipping_zip',\
        #     'billing_name', 'billing_address_1', 'billing_address_2', 'billing_city',\
        #     'billing_state', 'billing_country', 'billing_zip',\
        #     'order_date', 'ip_address', 'user', 'transaction_id',\
        #     'vendor', 'payment_method', 'delivery_instructions',\
        #     'cash_on_delivery_percent', 'cash_on_delivery_charges',\
        #     'shipping_charges_slab_from_gms', 'shipping_charges_slab_to_gms', 'shipping_charges',\
        #     'delivery_option', 'delivery_option_percent', 'delivery_option_charges',\
        #     'avail_credit', 'availed_credit_amount', 'entry_tax', 'balance_payable_by_payment_method', )
        fields = super(OrderAdmin, self).get_readonly_fields(request, obj)

        if not (request.user.is_superuser or request.user.is_staff):
            return fields + skips
        return fields

    # change_form_template = 'admin/checkout/custom_change_form.html'
    change_list_template = 'admin/checkout/custom_change_list.html'

    actions = [download_order_pdf('Download selected order details as PDF'),
               order_export_as_csv_action('Export selected objects as CSV file')]

    def get_actions(self, request):
        actions = super(OrderAdmin, self).get_actions(request)

        if not (request.user.is_superuser or request.user.is_staff):
            if 'download_order_pdf' in actions:
                del actions['download_order_pdf']
        return actions

    def get_queryset(self, request):
        """Limit to current vendor's orders."""
        qs = super(OrderAdmin, self).get_queryset(request)

        qs = qs.select_related('user').select_related('vendor').select_related('shipping_city').select_related(
            'shipping_state'). \
            select_related('billing_city').select_related('billing_state'). \
            select_related('delivery_option').select_related('entry_tax'). \
            select_related('coupon').select_related('ship_doc_upload_by'). \
            select_related('inv_doc_upload_by')

        if request.user.is_superuser or request.user.is_staff:
            # It is mine, all mine. Just return everything.
            return qs

        vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
        return qs.filter(vendor=vendor_admin_user.vendor)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'user':
            kwargs["queryset"] = User.objects.filter(is_staff=False)

        if db_field.name == 'ship_doc_upload_by':
            kwargs["queryset"] = User.objects.filter(is_staff=True)

        if db_field.name == 'inv_doc_upload_by':
            kwargs["queryset"] = User.objects.filter(is_staff=True)

        return super(OrderAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)


admin.site.register(Order, OrderAdmin)


# ***********************************
# custom filter in django admin
# https://djangosnippets.org/snippets/2885/
# ***********************************


class ProductStockIssueAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        fields = '__all__'
        model = ProductStockIssue


class ProductStockIssueAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin,
                             admin.ModelAdmin):
    form = ProductStockIssueAdminForm

    list_display = (
        u'id',
        'created',
        'modified',
        'quantity',
        'stock_record',
        'order_line',
        'order',
        'vendor',
    )
    # list_filter = ('created', 'modified',)  # 'vendor')
    raw_id_fields = ('stock_record',)
    readonly_fields = (u'id', 'created', 'modified', 'quantity', 'stock_record', 'order_line', 'order', 'vendor',)

    # list_select_related = ('vendor',)

    def get_queryset(self, request):
        """Limit Pages to those that belong to the request's user."""

        qs = super(ProductStockIssueAdmin, self).get_queryset(request)

        qs = qs.select_related('order').select_related('order_line'). \
            select_related('vendor').select_related('stock_record')
        if request.user.is_superuser or request.user.is_staff:
            # It is mine, all mine. Just return everything.
            return qs

        vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
        return qs.filter(vendor=vendor_admin_user.vendor)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'vendor':
            if not (request.user.is_superuser or request.user.is_staff):
                vendor_admin_user = VendorAdminUser.objects.get(
                    user=request.user)
                kwargs["queryset"] = Vendor.objects.filter(
                    pk=vendor_admin_user.vendor.id)

        return super(ProductStockIssueAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)


admin.site.register(ProductStockIssue, ProductStockIssueAdmin)


class InvoiceAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        model = Invoice
        fields = '__all__'


class InvoiceAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin, admin.ModelAdmin):
    form = InvoiceAdminForm

    list_display = ('id', 'invoice_number', 'order', 'created', 'user', 'vendor')

    list_filter = ('vendor',)

    search_fields = ('user__username', 'vendor__title', 'order__id', 'invoice_number',)

    actions = [download_invoice_pdf('Download selected order invoice as PDF')]

    def get_actions(self, request):
        actions = super(InvoiceAdmin, self).get_actions(request)

        if not (request.user.is_superuser or request.user.is_staff):
            if 'download_invoice_pdf' in actions:
                del actions['download_invoice_pdf']
        return actions


admin.site.register(Invoice, InvoiceAdmin)


class PaytmPaymentHistoryAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        fields = '__all__'
        model = PaytmPaymentHistory


class PaytmPaymentHistoryAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin,
                               admin_customization.ReadOnlyAdmin):
    form = PaytmPaymentHistoryAdminForm

    # fields = ('__all__', )

    list_display = ('id', 'created', 'user', 'transaction_id', 'mid', 'txnamount', 'status')

    raw_id_fields = (u'user', u'orders',)

    readonly_fields = (u'user', u'orders',)

    list_filter = ('status', 'respcode',)

    search_fields = ('user__username', 'transaction_id', 'orders__id',)


admin.site.register(PaytmPaymentHistory, PaytmPaymentHistoryAdmin)


class PayuMoneyPaymentHistoryAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        fields = '__all__'
        model = PayuMoneyPaymentHistory


class PayuMoneyPaymentHistoryAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin,
                                   admin_customization.ReadOnlyAdmin):
    form = PayuMoneyPaymentHistoryAdminForm
    list_display = ('id', 'created', 'user', 'transaction_id', 'payu_money_id', 'amount', 'status')

    raw_id_fields = (u'user', u'orders',)

    readonly_fields = (u'user', u'orders',)

    list_filter = ('status', 'mode', 'error',)

    search_fields = ('user__username', 'transaction_id', 'orders__id',)


admin.site.register(PayuMoneyPaymentHistory, PayuMoneyPaymentHistoryAdmin)


class CourierPartnerAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        model = CourierPartner
        fields = '__all__'


class CourierPartnerAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin,
                          admin_customization.SuperUserAddChangePermissionsOnly):
    form = CourierPartnerAdminForm
    list_display = ('name', 'email', 'phone', 'website')


admin.site.register(CourierPartner, CourierPartnerAdmin)


class TrackingOrWayBillNumberAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        model = TrackingOrWayBillNumber
        fields = '__all__'


class TrackingOrWayBillNumberAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin,
                                   admin_customization.SuperUserAddChangePermissionsOnly):
    form = TrackingOrWayBillNumberAdminForm
    list_display = ('courierpartner', 'tracking_or_waybill_no', 'payment_mode', 'status')
    list_filter = ('status', 'payment_mode', 'courierpartner__name')
    search_fields = ('tracking_or_waybill_no', 'courierpartner', 'payment_mode')


admin.site.register(TrackingOrWayBillNumber, TrackingOrWayBillNumberAdmin)


class ShipmentAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        model = Shipment
        fields = '__all__'


class ShipmentAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin,
                    admin_customization.ReadOnlyAdmin):
    form = ShipmentAdminForm
    list_display = ('trackingorwaybill',
                    'order',
                    'created',
                    'modified',
                    'status',
                    'customer',
                    'created_by'
                    )
    readonly_fields = ('trackingorwaybill', 'order', 'created_by')
    list_filter = ('shipment_type', 'status', 'courierpartner__name')
    search_fields = ('trackingorwaybill__tracking_or_waybill_no', 'order__id', 'order__user__username')

    def customer(self, obj):
        return '%s' % obj.order.user.username

    # customer.allow_tags = True
    # customer.short_description = 'Customer'

    # def get_queryset(self, request):
    #     """Limit Pages to those that belong to the request's user."""
    #
    #     qs = super(ShipmentAdmin, self).get_queryset(request)
    #
    #     qs = qs.select_related('order').select_related('order__vendor')
    #     if request.user.is_superuser or request.user.is_staff:
    #         # It is mine, all mine. Just return everything.
    #         return qs
    #
    #     vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
    #     return qs.filter(order__vendor=vendor_admin_user.vendor)
    #
    # def formfield_for_foreignkey(self, db_field, request, **kwargs):
    #     """Limit choices to only your vendor."""
    #
    #     if db_field.name == 'order':
    #         if not (request.user.is_superuser or request.user.is_staff):
    #             vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
    #             kwargs["queryset"] = Order.objects.filter(
    #                 vendor=vendor_admin_user.vendor, status=Order.SUBMITTED).order_by('-created')
    #         else:
    #             kwargs["queryset"] = Order.objects.filter(status=Order.SUBMITTED).order_by('-created')
    #     if db_field.name == 'trackingorwaybill':
    #         kwargs["queryset"] = TrackingOrWayBillNumber.objects.filter(status=TrackingOrWayBillNumber.UNUSED)
    #     if db_field.name == 'created_by':
    #         kwargs["queryset"] = User.objects.filter(is_active=True, is_staff=True)
    #
    #     return super(ShipmentAdmin, self).formfield_for_foreignkey(
    #         db_field, request, **kwargs)

    # def get_readonly_fields(self, request, obj=None):
    #     if request.user.is_superuser or request.user.is_staff:
    #         return self.readonly_fields
    #     else:
    #         return list(set(
    #             [field.name for field in self.opts.local_fields] +
    #             [field.name for field in self.opts.local_many_to_many]
    #         ))


admin.site.register(Shipment, ShipmentAdmin)


class CourierPartnerUserAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        model = CourierPartnerUser
        fields = '__all__'


class CourierPartnerUserAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin,
                              admin_customization.SuperUserAddChangePermissionsOnly):
    form = CourierPartnerUserAdminForm
    list_display = ('id', 'courierpartner', 'user', 'created', 'modified')


admin.site.register(CourierPartnerUser, CourierPartnerUserAdmin)


class NonDeliveryReportDataAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        model = NonDeliveryReportData
        fields = '__all__'


class NonDeliveryReportDataAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin,
                                 admin_customization.ReadOnlyAdmin):
    form = NonDeliveryReportDataAdminForm
    list_display = ('id', 'created', 'shipment', 'instruction', 'comments', 'status', 'error_message', 'updated_by')
    search_fields = ('shipment__trackingorwaybill__tracking_or_waybill_no', 'shipment__order__id')


admin.site.register(NonDeliveryReportData, NonDeliveryReportDataAdmin)


class FetchWayBillsAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        model = FetchWayBills
        fields = '__all__'


class FetchWayBillsAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin,
                         admin_customization.ReadOnlyAdmin):
    form = FetchWayBillsAdminForm
    list_display = ('id',
                    'created',
                    'courierpartner',
                    'type',
                    'count',
                    'reference_id',
                    'success',
                    'error',
                    'fetched_by'
                    )


admin.site.register(FetchWayBills, FetchWayBillsAdmin)


class ShipmentCancelReasonAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        model = ShipmentCancelReason
        fields = '__all__'


class ShipmentCancelReasonAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin,
                                admin_customization.ReadOnlyAdmin):
    form = ShipmentCancelReasonAdminForm
    list_display = ('shipment',
                    'created',
                    'success',
                    'comments',
                    'cancelled_by'
                    )


admin.site.register(ShipmentCancelReason, ShipmentCancelReasonAdmin)


class CourierPartnerZipCodeAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        model = CourierPartnerZipCode
        fields = '__all__'


class CourierPartnerZipCodeAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin,
                                 admin_customization.SuperUserAddChangePermissionsOnly):
    form = CourierPartnerZipCodeAdminForm
    list_display = ('zipcode',
                    'city',
                    'state',
                    'courierpartner',
                    'city_code',
                    'state_code',
                    'dccode',
                    'route',
                    'date_of_discontinuance',
                    'active',
                    )
    list_filter = ('active',
                   'courierpartner',
                   )
    search_fields = ('zipcode__zipcode', 'route', 'state_code', 'dccode')


class VendorProductOrderReturnPolicyForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        model = VendorProductOrderReturnPolicy
        fields = '__all__'


class VendorProductOrderReturnPolicyAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin,
                                          admin_customization.SuperUserAddChangePermissionsOnly):
    form = VendorProductOrderReturnPolicyForm
    list_display = ('vendor_product',
                    'return_window',)
    search_fields = ('vendor_product_id',)
    raw_id_fields = ('vendor_product',)


admin.site.register(VendorProductOrderReturnPolicy, VendorProductOrderReturnPolicyAdmin)
admin.site.register(CourierPartnerZipCode, CourierPartnerZipCodeAdmin)
admin.site.register(OrderConversation)
admin.site.register(OrderPickupRequest)
admin.site.register(InvoiceSetup)
# admin.site.register(FinancialYear)

admin.site.register(OrderReturnReason)
admin.site.register(OrderCancelReason)

admin.site.register(OrderItemTax)
admin.site.register(OrderCancel)
admin.site.register(OrderCancelItem)
admin.site.register(Refund)
admin.site.register(OrderReturnItem)
admin.site.register(OrderReturnItemImage)
admin.site.register(OrderReturnPolicy)
admin.site.register(ShippingChargeReconciliation)





class OrderPaymentAdmin(admin.ModelAdmin):

    model = OrderPayment
    list_display = (
        u'id',
        'created',
        'modified',
        'order',
        'payment_method',
        'online_pay_type',
        'transaction_id',
        'status',
        'payment_gateway_ref_id',
        'payment_gateway_status',
        'payment_gateway_err_code',
        'payment_gateway_err_description',
        'payment_gateway_tx_ts',
        'payment_gateway_attrs',
       

    )
    list_filter = ('order',)
    search_fields = ('order', 'payment_method', 'status')


admin.site.register(OrderPayment,OrderPaymentAdmin)



class PaymentGatewayParamInline(admin.TabularInline):

    model = PaymentGatewayParam
    extra = 1
    list_display = (
        u'id',
        'created',
        'modified',
        'payment_gateway',
        'key',
        'value',
        
    )
    list_filter = ('payment_gateway','key',)

class PaymentGatewayAdmin(admin.ModelAdmin):

    model = PaymentGateway
    list_display = (
        u'id',
        'created',
        'modified',
        'environment',
        'payment_method',
        'vendor',
        'is_platform',
        'is_active',
    )
    list_filter = ('payment_method',)
    search_fields = ('environment', 'payment_method', 'vendor')
    inlines = [PaymentGatewayParamInline, ]
    
admin.site.register(PaymentGateway,PaymentGatewayAdmin)



class DelZonePostcodeInline(admin.TabularInline):

    model = DelZonePostcode
    extra = 1
    list_display = (
        u'id',
        'created',
        'modified',
        'del_zone',
        'postcode',
        
    )
    list_filter = ('del_zone','postcode',)

class DelZoneAdmin(admin.ModelAdmin):

    model = DelZone
    list_display = (
        u'id',
        'created',
        'modified',
        'title',
       
    )
    list_filter = ('title',)
    search_fields = ('title',)
    inlines = [DelZonePostcodeInline, ]
    
admin.site.register(DelZone,DelZoneAdmin)


class DelSlotAdmin(admin.ModelAdmin):

    model = DelSlot
    list_display = (
        u'id',
        'created',
        'modified',
        'title',
        'code',
        'from_time',
        'till_time',
        'is_weekday',
        'is_sat',
        'is_sunday',
        'max_num_dels',
        'del_api_enum',
    )
    list_filter = ('title','code', 'del_api_enum')
    search_fields = ('title', 'code', 'del_api_enum')
    
admin.site.register(DelSlot,DelSlotAdmin)

class DelTypeAdmin(admin.ModelAdmin):

    model = DelType
    list_display = (
        u'id',
        'created',
        'modified',
        'title',
        'code',
        'del_api_enum',
    )
    list_filter = ('title','code', 'del_api_enum')
    search_fields = ('title', 'code', 'del_api_enum')
    
admin.site.register(DelType,DelTypeAdmin)

class DelChoiceAdmin(admin.ModelAdmin):

    model = DelChoice
    list_display = (
        u'id',
        'created',
        'modified',
        'title',
        'code',
        'del_api_enum',
    )
    list_filter = ('title','code', 'del_api_enum')
    search_fields = ('title', 'code', 'del_api_enum')
    
admin.site.register(DelChoice,DelChoiceAdmin)




class SvcCodeDelZoneMapInline(admin.TabularInline):

    model = SvcCodeDelZoneMap
    extra = 1
    list_display = (
        u'id',
        'created',
        'modified',
        'svc_code',
        'del_zone',
        
    )
    list_filter = ('svc_code','del_zone',)

class DelChoiceSvcCodeMapInline(admin.TabularInline):

    model = DelChoiceSvcCodeMap
    extra = 1
    list_display = (
        u'id',
        'created',
        'modified',
        'del_choice',
        'svc_code',
        'code',
        
    )
    list_filter = ('del_choice','svc_code','code')

class SvcCodeDelSlotMapInline(admin.TabularInline):

    model = SvcCodeDelSlotMap
    extra = 1
    list_display = (
        u'id',
        'created',
        'modified',
        'svc_code',
        'del_slot',
        
    )
    list_filter = ('svc_code','del_slot',)


class ServiceCodeAdmin(admin.ModelAdmin):

    model = ServiceCode
    list_display = (
        u'id',
        'created',
        'modified',
        'title',
        'chrgs',
        'max_wt_in_grams',
        'add_chrgs_per_kg',
        'code',
        'override_max_wt',
        'chrg_type',
        'del_api_enum',
        'disp_ord',
        'is_weekday',
        'is_sat',
        'is_sunday',
        'is_priority_svc',
    )
    list_filter = ('title','del_api_enum','code')
    search_fields = ('title', 'del_api_enum', 'code')
    inlines = [SvcCodeDelZoneMapInline, DelChoiceSvcCodeMapInline, SvcCodeDelSlotMapInline ]
    
admin.site.register(ServiceCode,ServiceCodeAdmin)


class DelApiParamInline(admin.TabularInline):

    model = DelApiParam
    extra = 1
    list_display = (
        u'id',
        'created',
        'modified',
        'del_api',
        'key',
        'value',
        
    )
    list_filter = ('del_api','key',)

class DelApiAdmin(admin.ModelAdmin):

    model = DelApi
    list_display = (
        u'id',
        'created',
        'modified',
        'title',
        'is_active',
        'del_api_enum',
    
    )
    list_filter = ('title','del_api_enum')
    search_fields = ('title', 'del_api_enum')
    inlines = [DelApiParamInline, ]
    
admin.site.register(DelApi,DelApiAdmin)

class VendorDelApiParamInline(admin.TabularInline):

    model = VendorDelApiParam
    extra = 1
    list_display = (
        u'id',
        'created',
        'modified',
        'del_api',
        'key',
        'value',
        
    )
    list_filter = ('del_api','key',)

class VendorDelApiAdmin(admin.ModelAdmin):

    model = VendorDelApi
    list_display = (
        u'id',
        'created',
        'modified',
        'del_api_enum',
        'vendor',
        'is_active',
    )
    list_filter = ('del_api_enum',)
    search_fields = ('del_api_enum', 'vendor')
    inlines = [VendorDelApiParamInline, ]
    
admin.site.register(VendorDelApi,VendorDelApiAdmin)

class DelApiKeyNameAdmin(admin.ModelAdmin):

    model = DelApiKeyName
    list_display = (
        u'id',
        'created',
        'modified',
        'name',
        'del_api_enum',
    )
    list_filter = ('name','del_api_enum')
    search_fields = ('name', 'del_api_enum')
    
admin.site.register(DelApiKeyName,DelApiKeyNameAdmin)

class VendorSvcCodeChrgAdmin(admin.ModelAdmin):

    model = VendorSvcCodeChrg
    list_display = (
        u'id',
        'created',
        'modified',
        'vendor',
        'svc_code',
        'chrgs',
        'add_chrgs_per_kg',
    )
    list_filter = ('vendor','svc_code')
    search_fields = ('vendor', 'svc_code')
    
admin.site.register(VendorSvcCodeChrg,VendorSvcCodeChrgAdmin)

class ConsignStatusAdmin(admin.ModelAdmin):

    model = ConsignStatus
    list_display = (
        u'id',
        'created',
        'modified',
        'title',
        'code',
        'del_api_enum',
        'disp_ord',
        'milestone_type',
    )
    list_filter = ('title','del_api_enum')
    search_fields = ('title', 'del_api_enum')
    
admin.site.register(ConsignStatus,ConsignStatusAdmin)



class ServPointZipCodeInline(admin.TabularInline):

    model = ServPointZipCode
    extra = 1
    list_display = (
        u'id',
        'created',
        'modified',
        'serv_point',
        'zipcode',
        
    )
    list_filter = ('serv_point','zipcode',)

class ServPointAdmin(admin.ModelAdmin):

    model = ServPoint
    list_display = (
        u'id',
        'created',
        'modified',
        'title',
        'description',
        'phone_no',
        'address_1',
        'address_2',
        'state',
        'city',
        'county',
        'country',
        'pincode',
        'city_name',
    )
    list_filter = ('title',)
    search_fields = ('title', 'pincode')
    inlines = [ServPointZipCodeInline, ]
    
admin.site.register(ServPoint,ServPointAdmin)