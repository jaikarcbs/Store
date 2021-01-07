from django import forms
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Fieldset, ButtonHolder, Submit, Div, Field
import decimal
from support.models import Query, Conversation
import re
from django.utils.encoding import force_text
from django.utils.text import slugify
from checkout.models import Order,OrderPayment, OrderConversation,VendorDelOpt,VendorPayOpt, \
        OrderPickupRequest,ShippingChargeReconciliation, OrderReturn,Refund, OrderReturnItem, \
        OrderEdit, OrderCancel, Invoice
from .models import SuperAdminDashboardPref, VendorAdminDashboardPref
from catalog.models import Vendor,VendorAdminUser,Category,ProductAttribute,ProductVariationAttribute,ProductCategories,IntraStateTax,InterStateTax,DeliveryOption,VenFreeShpOrdVal,VendorShippingChargesGroup,ShippingChargesSlab,VendorZipCode,FreeShippingOrderValue,VendorProduct,Taxclass,AttributeOption,Brand,HsnCode, ProductStockSummary, StateProvince, Country, District, Product, City, PayableToVendor,Package
from accounts.models import UserProfile
from checkout.forms import get_delivery_options,get_payment_methods
from checkout.models import PaymentGateway, PaymentGatewayParam, CollectionRequest,ServPointZipCode,ServPoint
from django.conf import settings
from django.core.validators import MinValueValidator


class DownloadOrdersForm(forms.Form):

    from_date = forms.DateField(widget=forms.TextInput(attrs={'type': 'date'}), required=False)
    thru_date = forms.DateField(widget=forms.TextInput(attrs={'type': 'date'}), required=False)

    def clean(self):
        cleaned_data = super(DownloadOrdersForm, self).clean()

        from_date = cleaned_data.get('from_date')
        thru_date = cleaned_data.get('thru_date')

        if from_date and thru_date:

            if thru_date <= from_date:
                raise forms.ValidationError("From date should be less than Thru date !")

        return self.cleaned_data


class NewDownloadOrdersForm(forms.Form):
    ORDER_STATUSES = (('all', 'All'),
                    ('1', 'Submitted'),
                    ('2', 'Processed'),
                    ('3', 'Shipped'),
                    ('4', 'Cancelled'),
                    ('5', 'Completed'),
                    )

    from_date = forms.DateField(widget=forms.TextInput(attrs={'type': 'date'}), required=True)
    thru_date = forms.DateField(widget=forms.TextInput(attrs={'type': 'date'}), required=True)
    order_status = forms.ChoiceField(choices=ORDER_STATUSES, required=False)
    detailed_orders = forms.BooleanField(initial=False,required=False)

    def clean(self):
        cleaned_data = super(NewDownloadOrdersForm, self).clean()

        from_date = cleaned_data.get('from_date')
        thru_date = cleaned_data.get('thru_date')

        if from_date and thru_date:

            if thru_date <= from_date:
                raise forms.ValidationError("From date should be less than Thru date !")

        return self.cleaned_data

class OrderValueForm(forms.Form):
    ORDER_STATUSES = (('all', 'All'),
                    ('1', 'Submitted'),
                    ('2', 'Processed'),
                    ('3', 'Shipped'),
                    ('4', 'Cancelled'),
                    ('5', 'Completed'),
                    )
    from_datewise = forms.DateField(widget=forms.TextInput(attrs={'type': 'date'}), required=True)
    thru_datewise = forms.DateField(widget=forms.TextInput(attrs={'type': 'date'}), required=True)
    order_status = forms.ChoiceField(choices=ORDER_STATUSES)

    def clean(self):
        cleaned_data = super(OrderValueForm, self).clean()

        from_date = cleaned_data.get('from_datewise')
        thru_date = cleaned_data.get('thru_datewise')

        if from_date and thru_date:

            if thru_date <= from_date:
                raise forms.ValidationError("From date should be less than Thru date !")

        return self.cleaned_data

class FinanceFromToThruForm(forms.Form):

    from_datewise = forms.DateField(widget=forms.TextInput(attrs={'type': 'date'}), required=True)
    thru_datewise = forms.DateField(widget=forms.TextInput(attrs={'type': 'date'}), required=True)

    def clean(self):
        cleaned_data = super(FinanceFromToThruForm, self).clean()

        from_date = cleaned_data.get('from_datewise')
        thru_date = cleaned_data.get('thru_datewise')

        if from_date and thru_date:

            if thru_date <= from_date:
                raise forms.ValidationError("From date should be less than Thru date !")

        return self.cleaned_data

class ShippingChargeReconciliationsForm(forms.Form):

    from_date = forms.CharField(required=False)
    thru_date = forms.CharField(required=False)
    courier_partner = forms.CharField(max_length=255, required=False)
    amount = forms.CharField(max_length=255, required=False)

    def __init__(self, *args, **kwargs):
        super(ShippingChargeReconciliationsForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False

ReconciliationsFormSet = forms.formset_factory(ShippingChargeReconciliationsForm, extra=0)

    # def clean(self):
    #     cleaned_data = super(ShippingChargeReconciliationsForm, self).clean()

    #     from_date = cleaned_data.get('from_datewise')
    #     thru_date = cleaned_data.get('thru_datewise')

    #     if not from_date:
    #         raise forms.ValidationError("From date is not entered !")
    #     if not thru_date:
    #         raise forms.ValidationError("Thru date is not entered !")

    #     if from_date and thru_date:

    #         if thru_date <= from_date:
    #             raise forms.ValidationError("From date should be less than Thru date !")

    #     return self.cleaned_data


class VendorAdminDaywiseFilterForm(forms.ModelForm):
    # def clean_from_date(self):
    #   print "jhere"
    #   from_date = self.cleaned_data.get('from_date', None)

    #   if not from_date:
    #       raise forms.ValidationError("From date should be a date !")

    daywise_from_date = forms.DateField(widget=forms.TextInput(attrs={'type': 'date'}), required=True)
    daywise_thru_date = forms.DateField(widget=forms.TextInput(attrs={'type': 'date'}), required=True)

    def clean(self):
        cleaned_data = super(VendorAdminDaywiseFilterForm, self).clean()

        from_date = cleaned_data.get('daywise_from_date')
        thru_date = cleaned_data.get('daywise_thru_date')

        if from_date and thru_date:

            if thru_date <= from_date:
                raise forms.ValidationError("From date should be less than Thru date !")

        return self.cleaned_data

    class Meta:
        model = VendorAdminDashboardPref
        fields = ('daywise_from_date', 'daywise_thru_date',)


class VendorAdminMonthwiseFilterForm(forms.ModelForm):
    # def clean_from_date(self):
    #   print "jhere"
    #   from_date = self.cleaned_data.get('from_date', None)

    #   if not from_date:
    #       raise forms.ValidationError("From date should be a date !")

    monthwise_from_date = forms.DateField(widget=forms.TextInput(attrs={'type': 'date'}), required=True)
    monthwise_thru_date = forms.DateField(widget=forms.TextInput(attrs={'type': 'date'}), required=True)

    def clean(self):
        cleaned_data = super(VendorAdminMonthwiseFilterForm, self).clean()

        from_date = cleaned_data.get('monthwise_from_date')
        thru_date = cleaned_data.get('monthwise_thru_date')

        if from_date and thru_date:
            if thru_date <= from_date:
                raise forms.ValidationError("From date should be less than Thru date !")

        return self.cleaned_data

    class Meta:
        model = VendorAdminDashboardPref
        fields = ('monthwise_from_date', 'monthwise_thru_date',)


class SuperAdminDaywiseFilterForm(forms.ModelForm):
    # def clean_from_date(self):
    #   print "jhere"
    #   from_date = self.cleaned_data.get('from_date', None)

    #   if not from_date:
    #       raise forms.ValidationError("From date should be a date !")

    daywise_from_date = forms.DateField(widget=forms.TextInput(attrs={'type': 'date'}), required=True)
    daywise_thru_date = forms.DateField(widget=forms.TextInput(attrs={'type': 'date'}), required=True)

    def clean(self):
        cleaned_data = super(SuperAdminDaywiseFilterForm, self).clean()

        from_date = cleaned_data.get('daywise_from_date')
        thru_date = cleaned_data.get('daywise_thru_date')

        if from_date and thru_date:
            if thru_date <= from_date:
                raise forms.ValidationError("From date should be less than Thru date !")

        return self.cleaned_data

    class Meta:
        model = SuperAdminDashboardPref
        fields = ('daywise_from_date', 'daywise_thru_date',)


class SuperAdminMonthwiseFilterForm(forms.ModelForm):
    # def clean_from_date(self):
    #   print "jhere"
    #   from_date = self.cleaned_data.get('from_date', None)

    #   if not from_date:
    #       raise forms.ValidationError("From date should be a date !")

    monthwise_from_date = forms.DateField(widget=forms.TextInput(attrs={'type': 'date'}), required=True)
    monthwise_thru_date = forms.DateField(widget=forms.TextInput(attrs={'type': 'date'}), required=True)

    def clean(self):
        cleaned_data = super(SuperAdminMonthwiseFilterForm, self).clean()

        from_date = cleaned_data.get('monthwise_from_date')
        thru_date = cleaned_data.get('monthwise_thru_date')

        if from_date and thru_date:
            if thru_date <= from_date:
                raise forms.ValidationError("From date should be less than Thru date !")

        return self.cleaned_data

    class Meta:
        model = SuperAdminDashboardPref
        fields = ('monthwise_from_date', 'monthwise_thru_date',)


# class DateRangeForm(forms.Form):
#     # TODO: Define form fields here
#     from_date = forms.DateField()
#     thru_date = forms.DateField()

#     def clean(self):
#       cleaned_data = super(DateRangeForm , self).clean()

#       from_date  = cleaned_data.get('from_date')
#       thru_date  = cleaned_data.get('thru_date')

#       if thru_date <= from_date:
#           raise forms.ValidationError("From date should be less than Thru date !")

#       return self.cleaned_data
class OrderCourierPartnerUpdateForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = (
            u'id',
            'courier_partner',
        )

        widgets = {
            'id': forms.HiddenInput(),
            'courier_partner': forms.Select(),
        }

    def __init__(self, *args, **kwargs):
        super(OrderCourierPartnerUpdateForm, self).__init__(*args, **kwargs)

        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Div('courier_partner', css_class='col-md-4'),

        )


class OrderStatusUpdateForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = (
            u'id',
            'status',

            'cancel_comments',
            'cancel_title',
            'cancel_reason',
            'cancel_payment_txnid',
        )
        if settings.ECOMM_COUNTRY == "UK":
            widgets = {
                'id': forms.HiddenInput(),
                'status': forms.RadioSelect(),

                'cancel_comments': forms.Textarea(),
            }
        else:
            widgets = {
                'id': forms.HiddenInput(),
                'cancel_title': forms.TextInput(attrs={'placeholder': 'Enter Cancel Title'}),
                
                'cancel_payment_txnid': forms.TextInput(attrs={'placeholder': 'Enter Cancel Payment TXNID'}),

                'cancel_comments': forms.Textarea(attrs={'placeholder': 'Comments here...'}),
            }
                

    def __init__(self, *args, **kwargs):
        super(OrderStatusUpdateForm, self).__init__(*args, **kwargs)

        self.helper = FormHelper()
        self.helper.form_tag = False
        if settings.ECOMM_COUNTRY == "UK":
            self.helper.layout = Layout(
                Div('status', css_class='col-md-2'),
                Div('cancel_title', css_class='col-md-2'),
                Div('cancel_payment_txnid', css_class='col-md-2'),
                Div('cancel_reason', css_class='col-md-2'),
                Div('cancel_comments', css_class='col-md-4'),



            )


    def clean_status(self):

        status = self.cleaned_data['status']
        curr_status = self.instance.status

        if status == curr_status:
            raise forms.ValidationError("No Change in Status !")

        order_status_dict = {}
        order_status_dict[str(Order.SUBMITTED)] = (Order.PROCESSED, Order.CANCELLED)
        order_status_dict[str(Order.PROCESSED)] = (Order.SHIPPED, Order.CANCELLED,)
        order_status_dict[str(Order.SHIPPED)] = (Order.CANCELLED, Order.COMPLETED,)
        order_status_dict[str(Order.CANCELLED)] = ()
        order_status_dict[str(Order.COMPLETED)] = ()

        next_states = order_status_dict.get(str(curr_status), None)

        if not next_states:
            raise forms.ValidationError("Cant Change Order Status, since current status is a Final State !")

        valid_next_state = False

        for state in next_states:
            if state == status:
                valid_next_state = True

        if not valid_next_state:
            raise forms.ValidationError("This is an Invalid State at this point !")

        return status

    def clean(self):

        cleaned_data = super(OrderStatusUpdateForm, self).clean()

        status = self.cleaned_data.get('status', None)
        cancel_reason = self.cleaned_data.get('cancel_reason', None)
        cancel_title = self.cleaned_data.get('cancel_title', None)

        if status == Order.CANCELLED:
            if not cancel_reason:
                self.add_error('cancel_reason', 'Please select a reason for cancelling the order !')
            if not cancel_title:
                self.add_error('cancel_title', 'Please give cancel title !')

        return cleaned_data


class ShipDocUploadForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = (
            u'id',

            'shipment_dispatch_document',
            # 'ship_doc_upload_by',
        )

        widgets = {
            'id': forms.HiddenInput(),

        }


class AirwayBillNoUpdateForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = (
            u'id',
            'comments',
            'airway_bill_no',
            'airway_bill_no_document',
        )
        if not settings.ECOMM_COUNTRY == "UK":
            widgets = {
                'id': forms.HiddenInput(),
                'airway_bill_no':forms.TextInput(attrs={'placeholder': 'Enter Airway Bill No*'}),
                'comments':forms.Textarea(attrs={'placeholder': 'Comments here...'})

            }


class InvoiceDocUploadForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = (
            u'id',

            'invoice_document',
            # 'inv_doc_upload_by',
        )

        widgets = {
            'id': forms.HiddenInput(),

        }

class InvoiceForm(forms.ModelForm):
    class Meta:
        model = Invoice
        fields = ('invoice_number',)

    def __init__(self, *args, **kwargs):
        super(InvoiceForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.fields['invoice_number'].required = True
        self.helper.layout = Layout(
            Div('invoice_number', css_class='col-md-4'),

        )

    # def clean_invoice_number(self):
    #     invoice_number = self.cleaned_data['invoice_number']
    #     order = Order.objects.filter(order)
    #     user_profile = UserProfile.objects.all()
    #     inv_no = ''
    #     inv_no = "%(invdate)s-%(shipping_state)s-%(city_soundex_code)s-%(registered_year_code)s%(nth_customer_in_city)s-%(vendor_id)s-%(curr_invoice_number)s" % \
    #             {'invdate': order.order_date.strftime('%Y%m%d'),
    #             'shipping_state': user_profile.shipping_state_id,
    #             'city_soundex_code': user_profile.city.soundex_code,
    #             'registered_year_code': user_profile.created.year,
    #             'nth_customer_in_city': str(user_profile.nth_customer_in_city).zfill(4),
    #             'vendor_id': str(order.vendor_id),
    #             'curr_invoice_number': str(curr_invoice_number).zfill(3),
    #             }

    #     if invoice_number != inv_no:
    #         raise forms.ValidationError('Please Enter a Valid Invoice Number')

    #     return self.cleaned_data['invoice_number']


class SuperuserCommentUpdateForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = (
            u'id',

            'super_user_comments',
        )

        widgets = {
            'id': forms.HiddenInput(),

        }


class OrderConversationForm(forms.ModelForm):
    class Meta:
        model = OrderConversation
        fields = (
            u'id',
            'message',
            # 'vendor_admin',
            # 'super_user',
        )
        if not settings.ECOMM_COUNTRY == "UK":
            widgets = {
                'message': forms.Textarea(attrs={'placeholder': 'Comments here...'}),

            }

class OrderPickupRequestForm(forms.ModelForm):
    class Meta:
        model = OrderPickupRequest
        fields = (u'id', 'comment',)
        if not settings.ECOMM_COUNTRY == "UK":
            widgets = {
                'comment': forms.Textarea(attrs={'placeholder': 'Comments here...'}),

            }

        # TODO: Define form fields here


class PendingOrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = (
            # 'id' ,'status','comments', 'airway_bill_no',

            u'id',
            # 'created',
            # 'modified',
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
            # 'order_date',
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
            'entry_tax_percent',
            'entry_tax',
            'entry_tax_title',
            'entry_tax_amount',
            'balance_payable_by_payment_method',
            'order_total',
            'comments',
            'airway_bill_no',
        )

        widgets = {
            'id': forms.HiddenInput(),
            'email': forms.HiddenInput(),
            'phone': forms.HiddenInput(),
            'shipping_name': forms.HiddenInput(),
            'shipping_address_1': forms.HiddenInput(),
            'shipping_address_2': forms.HiddenInput(),
            'shipping_city': forms.HiddenInput(),
            'shipping_city_name': forms.HiddenInput(),
            'shipping_state_name': forms.HiddenInput(),
            'shipping_state': forms.HiddenInput(),
            'shipping_country': forms.HiddenInput(),
            'shipping_zip': forms.HiddenInput(),
            'billing_name': forms.HiddenInput(),
            'billing_address_1': forms.HiddenInput(),
            'billing_address_2': forms.HiddenInput(),
            'billing_city': forms.HiddenInput(),
            'billing_city_name': forms.HiddenInput(),
            'billing_state_name': forms.HiddenInput(),
            'billing_state': forms.HiddenInput(),
            'billing_country': forms.HiddenInput(),
            'billing_zip': forms.HiddenInput(),
            # 'order_date': forms.HiddenInput(),
            # 'status': forms.HiddenInput(),
            'ip_address': forms.HiddenInput(),
            'user': forms.HiddenInput(),
            'transaction_id': forms.HiddenInput(),
            'vendor': forms.HiddenInput(),
            'vendor_title': forms.HiddenInput(),
            'vendor_state_id': forms.HiddenInput(),
            'payment_method': forms.HiddenInput(),
            'delivery_instructions': forms.HiddenInput(),
            'cash_on_delivery_percent': forms.HiddenInput(),
            'cash_on_delivery_charges': forms.HiddenInput(),
            'shipping_charges_slab_from_gms': forms.HiddenInput(),
            'shipping_charges_slab_to_gms': forms.HiddenInput(),
            'shipping_charges': forms.HiddenInput(),
            'delivery_option': forms.HiddenInput(),
            'delivery_option_title': forms.HiddenInput(),
            'delivery_option_percent': forms.HiddenInput(),
            'delivery_option_charges': forms.HiddenInput(),
            'avail_credit': forms.HiddenInput(),
            'availed_credit_amount': forms.HiddenInput(),
            'entry_tax_percent': forms.HiddenInput(),
            'entry_tax': forms.HiddenInput(),
            'entry_tax_title': forms.HiddenInput(),
            'entry_tax_amount': forms.HiddenInput(),
            'balance_payable_by_payment_method': forms.HiddenInput(),
            'order_total': forms.HiddenInput(),
            # 'comments': forms.HiddenInput(),
            # 'airway_bill_no' : forms.HiddenInput() ,
        }
        # fields = '__all__'


class OrderFilterForm(forms.Form):
    # TODO: Define form fields here
    SUBMITTED = 1
    PROCESSED = 2
    SHIPPED = 3  # can consider this as complete status or do we need a new status for complete ???
    CANCELLED = 4
    COMPLETED = 5

    order_status = forms.ChoiceField(choices=(
        (SUBMITTED, 'Submitted'),
        (PROCESSED, 'Processed'),
        (SHIPPED, 'Shipped'),
        (CANCELLED, 'Cancelled'),
        (COMPLETED, 'Completed'), ), widget=forms.RadioSelect)


class ConversationForm(forms.ModelForm):
    class Meta:
        model = Conversation
        fields = (
            # 'query',
            # 'vendoradmin',
            # 'customer',
            'body',
        )

        widgets = {'body': forms.Textarea(), }

    def __init__(self, *args, **kwargs):
        super(ConversationForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False


class QueryForm(forms.ModelForm):
    class Meta:
        model = Query
        fields = ('status',)

    def __init__(self, *args, **kwargs):
        super(QueryForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False


class OrderReturnUpdateForm(forms.ModelForm):
    # item_returned = forms.BooleanField(initial=False,required=False)
    # request_item_return = forms.BooleanField(initial=False,required=False)
    # refund_amt = forms.DecimalField(initial=0,min_value=0, required=False,)
    class Meta:
        model = OrderReturn
        fields = (
            # 'vendor',
            # 'customer',
            # 'order',
            # 'comments',
            'return_title',
            'return_comments',
            'status',
            # 'request_item_return',
            # 'item_returned',
        )
        widgets = {'return_comments': forms.Textarea()}

    def __init__(self, *args, **kwargs):
        super(OrderReturnUpdateForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False

        # self.fields['comments'].required = True
        self.fields['return_comments'].required = True
        if settings.ECOMM_COUNTRY == "UK":
            self.fields['return_title'].widget=forms.HiddenInput()
            self.fields['return_title'].label = "Return Title"
            self.fields['return_comments'].label = "Return Comment"
            self.helper = FormHelper()
            self.helper.form_tag = False
            self.helper.layout = Layout(
                Div(
                Div(Field('status'), css_class="col-md-6"),
                Div(Field('return_comments'), css_class="col-md-6"),
                css_class='row'
            ), 
             
            )
        else:
            self.fields['return_title'].required = True
            self.fields['return_title'].label = "Return/Replace Title"
            self.fields['return_comments'].label = "Return/Replace Comment"

        self.fields['status'].required = True

    # def clean_status(self):

    #     status = self.cleaned_data['status']
    #     curr_status = self.instance.status

    #     if status == curr_status:
    #         raise forms.ValidationError("No Change in Status !")

    #     order_status_dict = {}
    #     order_status_dict[str(OrderReturn.SUBMITTED)] = (OrderReturn.APPROVED, OrderReturn.DECLINED)
    #     order_status_dict[str(OrderReturn.APPROVED)] = (OrderReturn.REQUEST_FOR_ITEM, OrderReturn.ITEM_COLLECTED,)
    #     order_status_dict[str(OrderReturn.DECLINED)] = ()
    #     order_status_dict[str(OrderReturn.REQUEST_FOR_ITEM)] = (OrderReturn.ITEM_COLLECTED,)
    #     order_status_dict[str(OrderReturn.ITEM_COLLECTED)] =(OrderReturn.PROCESSED,)
    #     order_status_dict[str(OrderReturn.PROCESSED)] = ()

    #     next_states = order_status_dict.get(str(curr_status), None)

    #     if not next_states:
    #         raise forms.ValidationError("Cant Change Order Return Status, since current status is a Final State !")

    #     valid_next_state = False

    #     for state in next_states:
    #         if state == status:
    #             valid_next_state = True

    #     if not valid_next_state:
    #         raise forms.ValidationError("This is an Invalid State at this point !")

    #     return status

    def clean(self):
        cleaned_data = super(OrderReturnUpdateForm, self).clean()

        status = cleaned_data.get('status')
        # if settings.ECOMM_COUNTRY == "UK":
        #     item_returned = cleaned_data.get('item_returned')
        #     if status == OrderReturn.APPROVED and not item_returned:
        #         # raise forms.ValidationError('Item returned field is required')
        #         self.add_error('item_returned','Item returned field is required')

        return cleaned_data

from django.forms.models import modelformset_factory

class OrderReturnItemForm(forms.ModelForm):
    vendor_product_name = forms.CharField(required=False)
    quantity_to_return = forms.IntegerField(required=False,initial=0,min_value=0)
    order_item_id = forms.DecimalField(required=False)
  
    # def __init__(self, *args, **kwargs):
    #     super(OrderReturnItemForm, self).__init__(*args, **kwargs)
  


    class Meta:
        model = OrderReturnItem
        fields = (
            'vendor_product_name',
            'vendor_product',
            # 'quantity',
            # 'refund_amt',
            'order_item_id',
            'item_returned',
            'request_item_return',

        )


OrderReturnItemUpdateFormSet = modelformset_factory(OrderReturnItem, form=OrderReturnItemForm, extra=1)



from datetime import datetime
class ShippingChargeReconUpdateForm(forms.ModelForm):
    paid_date = forms.DateField(widget=forms.TextInput(attrs={'type': 'date'}), required=True)
    class Meta:
        model = ShippingChargeReconciliation
        fields = (
            'paid_amt',
            'paid_date',
            'payment_txnid',
            'payment_method',
            'status',
        )

    def __init__(self, *args, **kwargs):
        super(ShippingChargeReconUpdateForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False

        self.fields['paid_amt'].required = True
        self.fields['paid_date'].required = True
        self.fields['payment_txnid'].required = False
        self.fields['payment_method'].required = True
        self.fields['status'].required = True

    def clean(self):
        cleaned_data = super(ShippingChargeReconUpdateForm, self).clean()

        payment_method = cleaned_data.get(
            'payment_method')

        payment_txnid = cleaned_data.get(
            'payment_txnid')

        if payment_method == 'credit_or_debit_card' or payment_method == 'net_banking':
            if not payment_txnid:
                self.add_error('payment_txnid', 'This field is required.')
        return cleaned_data



class OrderForm(forms.Form):
    """docstring for OrderForm"""
    # state_choices = [(st.iso_code, st.name) for st in StateProvince.objects.all()]
    # country_choices = [(st.iso_code, st.name) for st in Country.objects.all()]

    state_choices=[]
    country_choices=[]

    email = forms.CharField(max_length=255)
    phone = forms.CharField(max_length=20)

    shipping_name = forms.CharField(max_length=100)
    shipping_address_1 = forms.CharField(max_length=255)
    shipping_address_2 = forms.CharField(max_length=255, required=False)
    shipping_city_name = forms.CharField(max_length=255, required=False)
    shipping_state = forms.ChoiceField(choices=state_choices)
    shipping_country = forms.ChoiceField(choices=country_choices)
    shipping_zip = forms.CharField(max_length=10)

    billing_name = forms.CharField(max_length=100)
    billing_address_1 = forms.CharField(max_length=255)
    billing_address_2 = forms.CharField(max_length=255, required=False)
    billing_city_name = forms.CharField(max_length=255, required=False)
    billing_state = forms.ChoiceField(choices=state_choices)
    billing_country = forms.ChoiceField(choices=country_choices)
    billing_zip = forms.CharField(max_length=10)

    billing_address_same_as_shipping_address = forms.BooleanField()

    comments = forms.CharField(max_length=255, required=False)
    coupon_code = forms.CharField(max_length=20, required=False)

    def __init__(self, *args, **kwargs):
        super(OrderForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        # bring initialization of stte and country queryset here

    # def clean(self):
    #     cleaned_data = super(OrderForm, self).clean()

    #     billing_address_same_as_shipping_address = cleaned_data.get(
    #         'billing_address_same_as_shipping_address')

    #     shipping_name = cleaned_data.get('shipping_name')
    #     shipping_address_1 = cleaned_data.get('shipping_address_1')
    #     shipping_address_2 = cleaned_data.get('shipping_address_2')
    #     shipping_city_name = cleaned_data.get('shipping_city_name')
    #     shipping_state = cleaned_data.get('shipping_state')
    #     shipping_country = cleaned_data.get('shipping_country')
    #     shipping_zip = cleaned_data.get('shipping_zip')

    #     # ensure city belongs to selected stateprovince
    #     # if shipping_city and shipping_state:
    #     #     if shipping_city.state_id != shipping_state.iso_code:
    #     #         self.add_error('shipping_city', 'The city\'s state does not match the state chosen. please select the correct city !')

    #     billing_name = cleaned_data.get('billing_name')
    #     billing_address_1 = cleaned_data.get('billing_address_1')
    #     billing_address_2 = cleaned_data.get('billing_address_2')
    #     billing_city_name = cleaned_data.get('billing_city_name')
    #     billing_state = cleaned_data.get('billing_state')
    #     billing_country = cleaned_data.get('billing_country')
    #     billing_zip = cleaned_data.get('billing_zip')

    #     # ensure city belongs to selected stateprovince
    #     # if billing_city and billing_state:
    #     #     if billing_city.state_id != billing_state.iso_code:
    #     #         self.add_error('billing_city', 'The city''s state does not match the state chosen. please select the correct city !')

    #     if not billing_address_same_as_shipping_address:

    #         if not billing_name:
    #             self.add_error('billing_name', 'This field is required.')
    #         if not billing_address_1:
    #             self.add_error('billing_address_1', 'This field is required.')
    #         if not billing_city_name:
    #             self.add_error('billing_city_name', 'This field is required.')
    #         if not billing_state:
    #             self.add_error('billing_state', 'This field is required.')
    #         if not billing_country:
    #             self.add_error('billing_country', 'This field is required.')
    #         if not billing_zip:
    #             self.add_error('billing_zip', 'This field is required.')
    #     else:
    #         billing_name = shipping_name
    #         billing_address_1 = shipping_address_1
    #         billing_address_2 = shipping_address_2
    #         billing_city_name = shipping_city_name
    #         billing_state = shipping_state
    #         billing_country = shipping_country
    #         billing_zip = shipping_zip

    #         cleaned_data['billing_name'] = shipping_name
    #         cleaned_data['billing_address_1'] = shipping_address_1
    #         cleaned_data['billing_address_2'] = shipping_address_2
    #         cleaned_data['billing_city_name'] = shipping_city_name
    #         cleaned_data['billing_state'] = shipping_state
    #         cleaned_data['billing_country'] = shipping_country
    #         cleaned_data['billing_zip'] = shipping_zip

    #         if not billing_name:
    #             self.add_error('billing_name', 'This field is required.')
    #         if not billing_address_1:
    #             self.add_error('billing_address_1', 'This field is required.')
    #         if not billing_city_name:
    #             self.add_error('billing_city_name', 'This field is required.')
    #         if not billing_state:
    #             self.add_error('billing_state', 'This field is required.')
    #         if not billing_country:
    #             self.add_error('billing_country', 'This field is required.')
    #         if not billing_zip:
    #             self.add_error('billing_zip', 'This field is required.')
    #     return cleaned_data

    # def clean_phone(self):
    #     phone = self.cleaned_data['phone']
    #     stripped_phone = strip_non_numbers(phone)
    #     if len(stripped_phone) < 10:
    #         raise forms.ValidationError(
    #             'Enter a valid phone number with area code.(e.g 555-555-5555)')
    #     return self.cleaned_data['phone']


class OrderItemForm(forms.Form):
    """docstring for OrderItems"""

    vendor_product_name = forms.CharField(max_length=255, required=False)
    vendor_product_id = forms.CharField(max_length=5, required=False)
    quantity = forms.CharField(max_length=2, initial=1, required=False)
    delete_item = forms.BooleanField(initial=False, required=False)

    def __init__(self, *args, **kwargs):
        super(OrderItemForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        order = None


OrderItemFormset = forms.formset_factory(OrderItemForm, extra=0)


def strip_non_numbers(data):
    """ gets rid of all non-number characters """
    non_numbers = re.compile('\D')
    return non_numbers.sub('', data)


# copy these to forms.py***************************
class OrderDataForm(forms.Form):
    # country_qs = Country.objects.all()
    # city_qs = City.objects.all().select_related('state')

    order_id = forms.CharField(max_length=20, required=False)
    email = forms.CharField(max_length=255)
    phone = forms.CharField(max_length=20)
    shipping_name = forms.CharField(max_length=255)
    shipping_address_1 = forms.CharField(max_length=255)
    shipping_state = forms.ModelChoiceField(queryset = None)
    shipping_country = forms.CharField(max_length=50)
    shipping_zip = forms.CharField(max_length=20)
    shipping_address_2 = forms.CharField(max_length=255, required=False)

    # shipping_city = forms.ModelChoiceField(queryset=city_qs, required=False)
    shipping_city_name = forms.CharField(max_length=255, required=False)
    # shipping_state_name = forms.CharField(max_length=255, required=False)
    billing_name = forms.CharField(max_length=255, required=False)
    billing_address_1 = forms.CharField(max_length=255, required=False)
    billing_state = forms.ModelChoiceField(queryset = None, required=False)
    billing_country = forms.CharField(max_length=50, required=False)
    billing_zip = forms.CharField(max_length=255, required=False)
    billing_address_2 = forms.CharField(max_length=255, required=False)
    # billing_city = forms.ModelChoiceField(queryset=city_qs, required=False)
    billing_city_name = forms.CharField(max_length=255, required=False)
    # billing_state_name = forms.CharField(max_length=255, required=False)
    # comments = forms.CharField(widget=forms.Textarea(attrs={'rows':2}), max_length=255, required=False)
    billing_address_same_as_shipping_address = forms.BooleanField(required=False)

    def __init__(self, *args, **kwargs):
        super(OrderDataForm, self).__init__(*args, **kwargs)
        state_qs = StateProvince.objects.all()
        self.fields['order_id'].widget.attrs['readonly'] = True
        self.fields['shipping_state'].queryset = state_qs
        self.fields['billing_state'].queryset = state_qs

        # review: init queryset in init method


class OrderItemDataForm(forms.Form):
    vendor_product_name = forms.CharField(max_length=255, required=False)
    vendor_product_id = forms.CharField(max_length=20, required=False)
    quantity = forms.CharField(max_length=20, initial=1)
    product_title = forms.CharField(max_length=255, required=False)
    vendor_title = forms.CharField(max_length=255, required=False)
    price = forms.CharField(max_length=20, initial=0, required=False)
    weight_in_grams = forms.CharField(max_length=20, initial=0, required=False)
    total_weight_in_grams = forms.CharField(max_length=255, initial=0, required=False)
    disp_quantity = forms.CharField(max_length=20, initial=0, required=False)
    item_total = forms.CharField(max_length=20, initial=0, required=False)  # quantity*price
    discount_percent = forms.CharField(max_length=20, initial=0, required=False)
    discounted_price = forms.CharField(max_length=20, initial=0, required=False)
    tax_amount = forms.CharField(max_length=255, initial=decimal.Decimal(0.0), required=False)
    delete_item = forms.BooleanField(initial=False, required=False)

    def __init__(self, *args, **kwargs):
        super(OrderItemDataForm, self).__init__(*args, **kwargs)
        self.fields['product_title'].widget.attrs['readonly'] = True
        self.fields['vendor_title'].widget.attrs['readonly'] = True
        self.fields['price'].widget.attrs['readonly'] = True
        self.fields['disp_quantity'].widget.attrs['readonly'] = True
        self.fields['weight_in_grams'].widget.attrs['readonly'] = True
        self.fields['total_weight_in_grams'].widget.attrs['readonly'] = True
        self.fields['item_total'].widget.attrs['readonly'] = True
        self.fields['discount_percent'].widget.attrs['readonly'] = True
        self.fields['discounted_price'].widget.attrs['readonly'] = True
        self.fields['tax_amount'].widget.attrs['readonly'] = True


OrderItemDataFormset = forms.formset_factory(OrderItemDataForm, extra=0)



class OrderFinalSummaryForm(forms.Form):
    payment_methods = get_payment_methods()
    vendor_name = forms.CharField(max_length=255, required=False)
    vendor_id = forms.CharField(max_length=20, required=False)
    payment_method = forms.ChoiceField(choices=payment_methods, required=False)
    delivery_option = forms.CharField(max_length=255, required=False)
    shipping_charges = forms.CharField(max_length=20, required=False)
    cash_on_delivery_charges = forms.CharField(max_length=20, required=False)
    availed_credit_amount = forms.CharField(max_length=20, required=False)
    balance_payable_by_payment_method = forms.CharField(max_length=20, required=False)
    coupon_code = forms.CharField(max_length=255, required=False, )
    coupon_discount_amount = forms.CharField(max_length=20, required=False)
    order_total = forms.CharField(max_length=20, required=False)
    comments = forms.CharField(widget=forms.Textarea(attrs={'rows': 4, 'cols': 20}), max_length=255, required=False)
    # comments = forms.CharField(max_length=255, required=False)

    def __init__(self, *args, **kwargs):
        super(OrderFinalSummaryForm, self).__init__(*args, **kwargs)
        self.fields['vendor_name'].widget.attrs['readonly'] = True
        self.fields['vendor_id'].widget.attrs['readonly'] = True
        # self.fields['payment_method'].widget.attrs['readonly']  = True
        self.fields['delivery_option'].widget.attrs['readonly'] = True
        self.fields['shipping_charges'].widget.attrs['readonly'] = True
        self.fields['cash_on_delivery_charges'].widget.attrs['readonly'] = True
        self.fields['availed_credit_amount'].widget.attrs['readonly'] = True
        self.fields['balance_payable_by_payment_method'].widget.attrs['readonly'] = True
        self.fields['coupon_discount_amount'].widget.attrs['readonly'] = True
        self.fields['order_total'].widget.attrs['readonly'] = True


OrderFinalSummaryFormset = forms.formset_factory(OrderFinalSummaryForm, extra=0)


class OrderCancelStatusUpdateForm(forms.ModelForm):
    class Meta:
        model = OrderCancel
        fields = (
            u'id',
            'cancel_status',
        )

        widgets = {
            'id': forms.HiddenInput(),
            'cancel_status': forms.RadioSelect(),
        }

    def __init__(self, *args, **kwargs):
        super(OrderCancelStatusUpdateForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()

        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Div('cancel_status', css_class='col-md-4'),

        )

    def clean_status(self):

        status = self.cleaned_data['cancel_status']
        curr_status = self.instance.status

        if status == curr_status:
            raise forms.ValidationError("No Change in Status !")

        order_status_dict = {}
        order_status_dict[str(OrderCancel.cancel_request)] = (OrderCancel.cancel_request)
        order_status_dict[str(OrderCancel.approved)] = (OrderCancel.approved)


        next_states = order_status_dict.get(str(curr_status), None)

        if not next_states:
            raise forms.ValidationError("Cant Change Order Status, since current status is a Final State !")

        valid_next_state = False

        for state in next_states:
            if state == status:
                valid_next_state = True

        if not valid_next_state:
            raise forms.ValidationError("This is an Invalid State at this point !")

        return status

    # def clean(self):

    #     cleaned_data = super(OrderStatusUpdateForm, self).clean()

    #     status = self.cleaned_data.get('status', None)
    #     cancel_reason = self.cleaned_data.get('cancel_reason', None)

    #     if status == Order.CANCELLED:
    #         if not cancel_reason:
    #             self.add_error('cancel_reason', 'Please select a reason for cancelling the order !')

    #     return cleaned_data

class RefundAdminForm(forms.ModelForm):
    comment = forms.CharField(widget=forms.Textarea(attrs={'rows': 4, 'cols': 20}), max_length=255, required=False)
    cancel_title = forms.CharField(max_length=255, required=False)
    def __init__(self, *args, **kwargs):
        super(RefundAdminForm, self).__init__(*args, **kwargs)
        # self.fields['refund'].required = True
        self.helper = FormHelper()
        self.fields['refund_date'].required = True
        self.fields['payment_txnid'].required = True
        self.fields['refund_amt'].required = True
        self.fields['comment'].required = True
        self.fields['cancel_title'].required = True
        # self.fields['ifsc_code'].required = True
        if self.initial and 'order' in self.initial:
            self.fields['order'].required = self.initial.get('order')


    class Meta:
        model = Refund
        fields = (
            'refund_date',
            'payment_txnid',
            'refund_amt',
        )

class RRefundAdminForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(RRefundAdminForm, self).__init__(*args, **kwargs)
        # self.fields['refund'].required = True
        self.helper = FormHelper()
        self.fields['refund_date'].required = True
        self.fields['payment_txnid'].required = True
        self.fields['refund_amt'].required = True
        # self.fields['ifsc_code'].required = True
        if self.initial and 'order' in self.initial:
            self.fields['order'].required = self.initial.get('order')

    class Meta:
        model = Refund
        fields = (
            'refund_date',
            'payment_txnid',
            'refund_amt',
        )

class CancelAdminForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(CancelAdminForm, self).__init__(*args, **kwargs)
        # self.fields['refund'].required = True
        self.helper = FormHelper()
        self.fields['comment'].required = True
        self.fields['cancel_title'].required = True
        # self.fields['ifsc_code'].required = True
        if self.initial and 'order' in self.initial:
            self.fields['order'].required = self.initial.get('order')


    class Meta:
        model = OrderCancel
        fields = (
            'comment',
            'cancel_title',
        )
from django.core.exceptions import ValidationError
from django.core.exceptions import ObjectDoesNotExist
from django.contrib import messages
from django.contrib.auth.models import User

class CustomerSearchForm(forms.Form):
    customer_name = forms.CharField(required=False)
    customer_id = forms.CharField(required=False)
    customer_email = forms.EmailField(max_length=50,required=True)
    def __init__(self, *args, **kwargs):
        super(CustomerSearchForm, self).__init__(*args, **kwargs)
        # self.fields['customer_name'].widget.attrs['placeholder'] = 'Enter Customer Name'
        self.fields['customer_name'].label = 'Enter Customer Name'
        self.fields['customer_email'].widget.attrs['placeholder'] = 'Enter Customer email'
        # self.fields['customer_email'].label = 'Enter Customer email'
        self.fields['customer_id'].widget= forms.HiddenInput()
        self.fields['customer_name'].widget= forms.HiddenInput()
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
             Div(
                Div(Field('customer_email'), css_class="col-md-6"),
                css_class='row'
            ),  
            
        )
    
    def clean(self):
        cleaned_data = super(CustomerSearchForm, self).clean()
        customer_email = cleaned_data.get('customer_email')
        # customer_name = cleaned_data.get('customer_name')
        # customer_id = cleaned_data.get('customer_id')
        # print(customer_id,customer_email,customer_name,'kdddddddddddddd')
        # # if not customer_email and not customer_name:
        # #     raise forms.ValidationError("Please Enter User Name Or Email Address ") 

        # if customer_name and customer_email:
        #     try:
        #         user_profile = UserProfile.objects.get(user__username=customer_name,email=customer_email)
        #     except UserProfile.DoesNotExist:
        #         raise forms.ValidationError("User Does Not Exist With is this User Name And Email Address") 
        # elif customer_name:
        #     try:
        #         user_profile = UserProfile.objects.get(user__username=customer_name)
        #     except UserProfile.DoesNotExist:
        #         raise forms.ValidationError("Enter Valid User Name")
        if customer_email:
            try:
                user_profile = User.objects.get(email=customer_email)
            except User.DoesNotExist:
                raise forms.ValidationError("User Does Not Exist With is this Email Address")

        return cleaned_data




class StockRangeForm(forms.Form):
    from_range = forms.IntegerField(required=False, initial=0,min_value=0)
    to_range = forms.IntegerField(required=False, initial=0,min_value=0)
    def __init__(self, *args, **kwargs):
        super(StockRangeForm, self).__init__(*args, **kwargs)
        self.fields['from_range'].label = 'From Stock'
        self.fields['to_range'].label = 'To Stcok'
        if self.initial and 'from_range' in self.initial:
            self.fields['from_range'].initial= self.initial.get('from_range')
            self.fields['to_range'].initial= self.initial.get('to_range')


class ProductStockForm(forms.Form):
    vendor_product_id = forms.CharField(required=False)
    product_name = forms.CharField(required=False)
    old_stock = forms.IntegerField(required=False, initial=0,min_value=0)
    new_stock = forms.IntegerField(required=False, initial=0,min_value=0)
    def __init__(self, *args, **kwargs):
        super(ProductStockForm, self).__init__(*args, **kwargs)
        self.fields['vendor_product_id'].widget= forms.HiddenInput()

ProductStockFormset = forms.formset_factory(ProductStockForm, extra=0)


class PaidToVendorForm(forms.ModelForm):
    paid_date = forms.DateField(widget=forms.TextInput(attrs={'type': 'date'}), required=True)
    class Meta:
        model = PayableToVendor
        fields = (
            'paid_amt',
            'paid_date',
            'payment_txnid',
            'payment_method',
            'status',
        )

    def __init__(self, *args, **kwargs):
        super(PaidToVendorForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False

        self.fields['paid_amt'].required = True
        self.fields['paid_date'].required = True
        self.fields['payment_txnid'].required = False
        self.fields['payment_method'].required = True
        self.fields['status'].required = True
        self.fields['paid_amt'].label='Paid Amount'
        self.fields['paid_date'].label='Paid Date'
        self.fields['payment_txnid'].label='Payment Txn ID'
        self.fields['payment_method'].label='Payment Method'
        self.fields['status'].label='Status'

    def clean(self):
        cleaned_data = super(PaidToVendorForm, self).clean()

        payment_method = cleaned_data.get(
            'payment_method')

        payment_txnid = cleaned_data.get(
            'payment_txnid')

        if payment_method == 'credit_or_debit_card' or payment_method == 'net_banking':
            if not payment_txnid:
                self.add_error('payment_txnid', 'This field is required.')
        return cleaned_data


#-----------vendor catalog setup---------

class CategoryForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        self.vendor_slug = kwargs.pop('vendor_slug')
        super(CategoryForm, self).__init__(*args, **kwargs)
        self.fields['name'].required = True
        if self.instance:
            self.fields['parent'].queryset = Category.objects.exclude(id=self.instance.pk).filter(vendor__slug=self.vendor_slug).order_by('name')
        else:
            self.fields['parent'].queryset = Category.objects.filter(vendor__slug=self.vendor_slug).order_by('name')
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
             Div(
                Div(Field('name'), css_class="col-md-6"),
                css_class='row'
            ),  
            Div(
                Div(Field('description'), css_class="col-md-6"),
                css_class='row'
            ), 
            Div(
                Div(Field('is_active'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('meta_keywords'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('meta_description'), css_class="col-md-6"),
                css_class='row'
            ),

            Div(
                Div(Field('commission_percent'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('show_in_main_menu'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('menu_order'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('show_in_faceted_nav'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('parent'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('image'), css_class="col-md-6"),
                css_class='row'
            ),
        )

 
    class Meta:
        model = Category
        fields =('name',
        'description',
        'is_active',
        'meta_keywords',
        'meta_description',
        'commission_percent',
        'show_in_main_menu',
        'menu_order',
        'show_in_faceted_nav',
        'parent',
        'image',)


    def clean(self):
        vendor_slug =self.vendor_slug
        title =self.cleaned_data.get('name')
        slug_str = "%s %s " % (title, self.vendor_slug)
        slug = slugify(force_text(slug_str))
        msg = 'Category {0} Already Exist'.format(title)
        if self.instance.pk:
            try:
                prod = Category.objects.exclude(id=self.instance.pk).get(vendor__slug=vendor_slug,slug=slug)
                raise forms.ValidationError(msg)
            except Category.MultipleObjectsReturned:
                    raise forms.ValidationError(msg)
            except Category.DoesNotExist:
                pass

        else:

            try:
                prod = Category.objects.get(vendor__slug=vendor_slug,slug=slug)
                raise forms.ValidationError(msg)
            except Category.MultipleObjectsReturned:
                raise forms.ValidationError(msg)
            except Category.DoesNotExist:
                pass
            
                
        return self.cleaned_data


class TaxclassForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super(TaxclassForm, self).__init__(*args, **kwargs)
        self.fields['title'].required = True
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
            Div(
                Div(Field('title'), css_class="col-md-6"),

                css_class='row'
            ), 
             Div(
                Div(Field('description'), css_class="col-md-6"),
                css_class='row'
            ), 
            Div(
                Div(Field('tax_percent'), css_class="col-md-6"),
                css_class='row'
            ),        
        )

    class Meta:
        model = Taxclass
        fields =('title',
        'description',
        'tax_percent',
        )




class AttributeoptionForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        self.vendor_slug = kwargs.pop('vendor_slug')
        super(AttributeoptionForm, self).__init__(*args, **kwargs)
        self.fields['title'].required = True
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
            Div(
                Div(Field('title'), css_class="col-md-6"),

                css_class='row'
            ), 
             Div(
                Div(Field('description'), css_class="col-md-6"),
                css_class='row'
            ), 
            Div(
                Div(Field('show_in_right_nav'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(

                Div(Field('show_in_filter'), css_class="col-md-6"),
                css_class='row'
            ),
        )

    class Meta:
        model = AttributeOption
        fields =('title',
        'description',
        'show_in_right_nav',
        'show_in_filter',
        )

    def clean(self):
        vendor_slug =self.vendor_slug
        title =self.cleaned_data.get('title')
        slug_str = "%s %s " % (title, self.vendor_slug)
        slug = slugify(force_text(slug_str))
        msg = 'Attribute Option {0} Already Exist'.format(title)
        if self.instance.pk:
            try:
                prod = AttributeOption.objects.exclude(id=self.instance.pk).get(vendor__slug=vendor_slug,slug=slug)
                raise forms.ValidationError(msg)
            except AttributeOption.MultipleObjectsReturned:
                    raise forms.ValidationError(msg)
            except AttributeOption.DoesNotExist:
                pass

        else:

            try:
                prod = AttributeOption.objects.get(vendor__slug=vendor_slug,slug=slug)
                raise forms.ValidationError(msg)
            except AttributeOption.MultipleObjectsReturned:
                raise forms.ValidationError(msg)
            except AttributeOption.DoesNotExist:
                pass
            
                
        return self.cleaned_data





class BrandForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        self.vendor_slug = kwargs.pop('vendor_slug')
        super(BrandForm, self).__init__(*args, **kwargs)
        self.fields['title'].required = True
        self.fields['categories'].required = False
        self.fields['categories'].queryset = Category.objects.filter(vendor__slug=self.vendor_slug) 

        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
            Div(
                Div(Field('title'), css_class="col-md-6"),

                css_class='row'
            ), 
             Div(
                Div(Field('description'), css_class="col-md-6"),
                css_class='row'
            ), 
            Div(
                Div(Field('categories'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(

                Div(Field('image'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('is_top_brand'), css_class="col-md-6"),
                css_class='row'
            ),
        )

    class Meta:
        model = Brand
        fields =('title',
        'description',
        'categories',
        'image',
        'is_top_brand',
        )

    def clean(self):
        vendor_slug =self.vendor_slug
        title =self.cleaned_data.get('title')
        slug_str = "%s %s " % (title, self.vendor_slug)
        slug = slugify(force_text(slug_str))
        msg = 'Brand {0} Already Exist'.format(title)
        if self.instance.pk:
            try:
                prod = Brand.objects.exclude(id=self.instance.pk).get(vendor__slug=vendor_slug,slug=slug)
                raise forms.ValidationError(msg)
            except Brand.MultipleObjectsReturned:
                    raise forms.ValidationError(msg)
            except Brand.DoesNotExist:
                pass

        else:

            try:
                prod = Brand.objects.get(vendor__slug=vendor_slug,slug=slug)
                raise forms.ValidationError(msg)
            except Brand.MultipleObjectsReturned:
                raise forms.ValidationError(msg)
            except Brand.DoesNotExist:
                pass
            
                
        return self.cleaned_data

class HsnCodeForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super(HsnCodeForm, self).__init__(*args, **kwargs)
        self.fields['title'].required = True
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
            Div(
                Div(Field('title'), css_class="col-md-6"),
                css_class='row'
            ), 
            Div(
                Div(Field('description'), css_class="col-md-6"),

                css_class='row'
            ), 
            Div(
                Div(Field('chapter'), css_class="col-md-3"),
                css_class='row'
            ),
        )

    class Meta:
        model = HsnCode
        fields =('title',
        'description',
        'chapter',
       
        )


class ProductFilterForm(forms.Form):

    def __init__(self, *args, **kwargs):
        super(ProductFilterForm, self).__init__(*args, **kwargs)

        self.fields['title'].label = 'Product Name'
        

        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = False
        self.helper.layout = Layout(
            Div(
                Div('title', css_class="col-md-4"),
                css_class="row")
        )


class ProductForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        self.vendor_slug = kwargs.pop('vendor_slug')
        super(ProductForm, self).__init__(*args, **kwargs)
        self.fields['title'].required = True
        self.fields['weight_in_grams'].required = True
        self.fields['brand_info'].queryset = Brand.objects.filter(vendor__slug=self.vendor_slug) 
        self.fields['base_product'].queryset = Product.objects.filter(vendor__slug=self.vendor_slug) 
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
            Div(
                Div(Field('title'), css_class="col-md-6"),
                css_class='row'
            ),  
            Div(
                Div(Field('description'), css_class="col-md-6"),
                css_class='row'
            ), 
            Div(
                Div(Field('bar_code'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('manufacturer'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('brand_info'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('sku'), css_class="col-md-6"),
                css_class='row'
            ),

            Div(
                Div(Field('is_active'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('is_bestseller'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('is_featured'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('quantity'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('detail_description'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('meta_keywords'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('meta_description'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('image'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('image2'), css_class="col-md-6"),
                css_class='row'
            ), 

              Div(
                Div(Field('image3'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('image4'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('image_caption'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('weight_in_grams'), css_class="col-md-6"),
                css_class='row'
            ),
            #   Div(
            #     Div(Field('technical_sheet_filepath'), css_class="col-md-6"),
            #     css_class='row'
            # ),
            #   Div(
            #     Div(Field('brochure_url'), css_class="col-md-6"),
            #     css_class='row'
            # ),
            #   Div(
            #     Div(Field('directions_for_use_url'), css_class="col-md-6"),
            #     css_class='row'
            # ),
              Div(
                Div(Field('stock_alert_threshold_qty'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('is_base_product'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('cod_not_applicable'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('is_a_product_variant'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('base_product'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('hsn_code'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('reward_points'), css_class="col-md-6"),
                css_class='row'
            ),
        )

    class Meta:
        model = Product
        fields =('title',
        'description',
    'manufacturer',
    'bar_code',
    'brand_info',
    'sku',
    'is_active',
    'is_bestseller',
    'is_featured',
    'quantity',
    'detail_description',
    'meta_keywords',
    'meta_description',
    'image',
    'image2',
    'image3',
    'image4',
    'image_caption',
    'weight_in_grams',
    # 'tax_class',
    # 'intra_state_taxes',
    # 'inter_state_taxes',
    'technical_sheet_filepath',
    'brochure_url',
    'directions_for_use_url',
    'stock_alert_threshold_qty',
    'is_base_product',
    'cod_not_applicable',
    'is_a_product_variant',
    'base_product',
    'hsn_code',
    'reward_points',
    )

    def clean(self):
        is_base_product = self.cleaned_data.get("is_base_product")
        is_a_product_variant = self.cleaned_data.get("is_a_product_variant")
        base_product = self.cleaned_data.get("base_product")
        weight_in_grams = self.cleaned_data.get("weight_in_grams")

        # import pdb; pdb.set_trace()
        if not weight_in_grams:
            raise forms.ValidationError("Please Enter weight_in_grams !" )
            
        if is_base_product == True and is_a_product_variant==True:
            raise forms.ValidationError(
                "A Product cannot be a base product and a variant product at the same time !" )

        if is_a_product_variant == True and not base_product:
            raise forms.ValidationError(
                "Please select a base product !" )

        if is_base_product == True and base_product:
            raise forms.ValidationError(
                "Please de select base product. A base product cannot have a base product !" )

        vendor_slug =self.vendor_slug
        title =self.cleaned_data.get('title')
        slug_str = "%s %s " % (title, self.vendor_slug)
        slug = slugify(force_text(slug_str))
        msg = 'Product {0} Already Exist'.format(title)
        if self.instance.pk:
            try:
                prod = Product.objects.exclude(id=self.instance.pk).get(vendor__slug=vendor_slug,slug=slug)
                raise forms.ValidationError(msg)
            except Product.MultipleObjectsReturned:
                    raise forms.ValidationError(msg)
            except Product.DoesNotExist:
                pass

        else:

            try:
                prod = Product.objects.get(vendor__slug=vendor_slug,slug=slug)
                raise forms.ValidationError(msg)
            except Product.MultipleObjectsReturned:
                raise forms.ValidationError(msg)
            except Product.DoesNotExist:
                pass
            
                
        return self.cleaned_data



class VendorProductForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        self.vendor_slug = kwargs.pop('vendor_slug')
        super(VendorProductForm, self).__init__(*args, **kwargs)
        self.fields['product'].required = True
        self.fields['product'].queryset = Product.objects.all()#filter(vendor__slug=self.vendor_slug) 
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
            
             Div(
                Div(Field('product'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('is_active'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('price_excl_tax'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('price_incl_tax'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('discount_percent'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('sku'), css_class="col-md-6"),
                css_class='row'
            ),    
            Div(
                Div(Field('threshold_qty'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('ranking'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('vendor_page_rank'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('cat_page_rank'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('brand_page_rank'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('home_cat_page_rank'), css_class="col-md-6"),
                css_class='row'
            ),  
            Div(
                Div(Field('home_brand_page_rank'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('visible_to_custom_cat'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('dealer_price'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('cost_price'), css_class="col-md-6"),
                css_class='row'
            ),

        )

    class Meta:
        model = VendorProduct
        fields =(
    'product',
    'is_active',
    'price_excl_tax',
    'price_incl_tax',
    'discount_percent',
    'sku',
    'threshold_qty',
    'ranking',
    'vendor_page_rank',
    'cat_page_rank',
    'brand_page_rank',
    'home_cat_page_rank',
    'home_brand_page_rank',
    'visible_to_custom_cat',
    'dealer_price',
    'cost_price',
    )

    def clean(self):
        product =self.cleaned_data.get('product')
        # slug_str = "%s %s " % (title, self.vendor_slug)
        # slug = slugify(force_text(slug_str))
        msg = 'Store Product {0} Already Exist'.format(product)
        if self.instance.pk:
            try:
                prod = VendorProduct.objects.exclude(id=self.instance.pk).get(vendor__slug=self.vendor_slug,product=product)
                raise forms.ValidationError(msg)
            except VendorProduct.MultipleObjectsReturned:
                    raise forms.ValidationError(msg)
            except VendorProduct.DoesNotExist:
                pass

        else:

            try:
                prod = VendorProduct.objects.get(vendor__slug=self.vendor_slug,product=product)
                raise forms.ValidationError(msg)
            except VendorProduct.MultipleObjectsReturned:
                raise forms.ValidationError(msg)
            except VendorProduct.DoesNotExist:
                pass
            
                
        return self.cleaned_data



class CsvImportForm(forms.Form):
    csv_file = forms.FileField()



class DeliveryOptionForm(forms.ModelForm):
    class Meta:
        model = DeliveryOption
        fields = ('title','description','percent')
    

class VendorDelOptForm(forms.ModelForm):
    
    class Meta:
        model = VendorDelOpt
        fields = ('del_opt','percent',)

def get_payment_method():
    if settings.ECOMM_COUNTRY == "UK":
        choices = OrderPayment.PAYMENT_METHODS[1:2]
    else:
        choices = OrderPayment.PAYMENT_METHODS

    return choices



class VendorPayOptForm(forms.Form):
    payment_method = forms.ChoiceField(choices=get_payment_method(), required=False)
    
    def __init__(self, *args, **kwargs):
        self.vendor_slug = kwargs.pop('vendor_slug')
        self.instance = kwargs.pop('instance')
        super(VendorPayOptForm, self).__init__(*args, **kwargs)
        self.fields['payment_method'].required = True
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
            Div(
                Div('payment_method', css_class="col-md-6"),

                css_class='row'
            ), 
           
        )
    # class Meta:
    #     model = VendorPayOpt
    #     fields = ('pay_opt',)

    def clean(self):
        payment_method =self.cleaned_data.get('payment_method')
        if settings.ECOMM_COUNTRY == "UK":
            msg = 'Store Payment Method Already Exist'
        else:
            msg = 'Vendor Payment Method Already Exist'
        
        
        if payment_method :
            if self.instance and self.instance.pk:
                try:
                    venshp = VendorPayOpt.objects.exclude(id=self.instance.pk).get(vendor__slug=self.vendor_slug,pay_opt=payment_method)
                    raise forms.ValidationError(msg)
                except VendorPayOpt.MultipleObjectsReturned:
                    raise forms.ValidationError(msg)
                except VendorPayOpt.DoesNotExist:
                    pass
            else:
                try:
                    venshp = VendorPayOpt.objects.get(vendor__slug=self.vendor_slug,pay_opt=payment_method)
                    raise forms.ValidationError(msg)
                except VendorPayOpt.MultipleObjectsReturned:
                    raise forms.ValidationError(msg)
                except VendorPayOpt.DoesNotExist:
                    pass
        

        return self.cleaned_data
    
    

class SuperAdminVendorPayOptForm(forms.ModelForm):
    payment_method = forms.ChoiceField(choices=get_payment_method(), required=False)
    
    def __init__(self, *args, **kwargs):
        super(SuperAdminVendorPayOptForm, self).__init__(*args, **kwargs)
        self.fields['payment_method'].required = True
        if settings.ECOMM_COUNTRY =="UK":
            self.fields['vendor'].label='Store'
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
            Div(
                Div('payment_method', css_class="col-md-6"),
                css_class='row'
            ),  
            Div(
                Div('vendor', css_class="col-md-6"),
                css_class='row'
            ),  
            Div(
                Div('is_platform', css_class="col-md-6"),
                css_class='row'
            ), 
        )

    class Meta:
        model = VendorPayOpt
        fields = ('vendor','is_platform',)

    def clean(self):
        payment_method =self.cleaned_data.get('payment_method')
        vendor =self.cleaned_data.get('vendor')
        is_platform =self.cleaned_data.get('is_platform')
        if settings.ECOMM_COUNTRY == "UK":
            msg = 'Store Payment Method Already Exist'
            msg1 = "Please de select is platform or store.Platform level payment can't have a Store !"

        else:
            msg = 'Vendor Payment Method Already Exist'
            msg1 = "Please de select is platform.Its for platform level, Platform level payment cannot have a Vendor !"
        
        if is_platform and vendor:
            raise forms.ValidationError(msg1)

        if payment_method and (is_platform or vendor):
            if self.instance.pk:
                try:
                    if vendor:
                        venshp = VendorPayOpt.objects.exclude(id=self.instance.pk).get(vendor=vendor,pay_opt=payment_method)
                    else:
                        venshp = VendorPayOpt.objects.exclude(id=self.instance.pk).get(pay_opt=payment_method,is_platform=True)
                    raise forms.ValidationError(msg)
                except VendorPayOpt.MultipleObjectsReturned:
                    raise forms.ValidationError(msg)
                except VendorPayOpt.DoesNotExist:
                    pass
            else:
                try:
                    if vendor:
                        venshp = VendorPayOpt.objects.get(vendor=vendor,pay_opt=payment_method)
                    else:
                        venshp = VendorPayOpt.objects.get(pay_opt=payment_method,is_platform=True)
                    raise forms.ValidationError(msg)
                except VendorPayOpt.MultipleObjectsReturned:
                    raise forms.ValidationError(msg)
                except VendorPayOpt.DoesNotExist:
                    pass
        else:
            raise forms.ValidationError("Please Select Any Store or Is_platform")    
        return self.cleaned_data
    

class VenFreeShpOrdValForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super(VenFreeShpOrdValForm, self).__init__(*args, **kwargs)
        # self.fields['product'].required = True
        self.fields['ord_val'].label="Order value"
        
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
            Div(
                Div('start', css_class="col-md-6"),
                Div('end', css_class="col-md-6"),

                css_class='row'
            ), 
            Div(
                Div('active', css_class="col-md-3"),
                Div('ord_val', css_class="col-md-3"),
                css_class='row'
            ),
        )


        for f in self.fields:
            if type(self.fields[f]) is forms.DateTimeField:
                self.fields[f].widget = forms.DateTimeInput(format='%Y-%m-%d  %H:%M')
                self.fields[f].widget.attrs['class'] = 'datetimepicker'
        


    
    class Meta:
        model = VenFreeShpOrdVal
        fields = ('start','end','active','ord_val',)


class FreeShippingOrderValueForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super(FreeShippingOrderValueForm, self).__init__(*args, **kwargs)
        # self.fields['product'].required = True
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
            Div(
                Div('start', css_class="col-md-6"),
                Div('end', css_class="col-md-6"),

                css_class='row'
            ), 
            Div(
                Div('free_shipping_ordervalue', css_class="col-md-3"),
                Div('active', css_class="col-md-3"),
                css_class='row'
            ),
        )


        for f in self.fields:
            if type(self.fields[f]) is forms.DateTimeField:
                self.fields[f].widget = forms.DateTimeInput(format='%Y-%m-%d  %H:%M')
                self.fields[f].widget.attrs['class'] = 'datetimepicker'
        


    
    class Meta:
        model = FreeShippingOrderValue
        fields = ('start','end','active','free_shipping_ordervalue',)


from django.conf import settings
import myutils.postcodes  as postcodes
api  = postcodes.Api(debug_http=True)

        

class VendorZipCodeForm(forms.ModelForm):
    
    if settings.ECOMM_COUNTRY == "UK":
        class Meta:
            model = VendorZipCode
            fields = ('outward_code','radius','delivery_within_days',)
    else:
        class Meta:
            model = VendorZipCode
            fields = ('zipcode','delivery_within_days',)



    def clean(self):
        outward_code =self.cleaned_data.get('outward_code')
        if outward_code:
            # code = outward_code.split(' ')
            data = api.get_outcode(outward_code)
            # postcode = api.is_postcode_valid(outward_code)
            status = data.get('status')
            if status != 200:
                raise forms.ValidationError('Please Enter Valid Outward Code Is ')
            # if not postcode:
            #     raise forms.ValidationError('Please Enter Valid Outward Code Is ')
        return self.cleaned_data

        

class VendorShippingChargesGroupForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        self.vendor_slug = kwargs.pop('vendor_slug')
        super(VendorShippingChargesGroupForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_show_labels = False 
 
    class Meta:
        model = VendorShippingChargesGroup
        fields = ('charges_apply_type','is_active')

    def clean(self):
        charges_apply_type =self.cleaned_data.get('charges_apply_type')
        msg = 'Store Shipping Charges Group Already Exist'
        print(self.instance.pk,'self.instance.pk:')
        if charges_apply_type:
            if self.instance.pk:
                try:
                    venshp = VendorShippingChargesGroup.objects.exclude(id=self.instance.pk).get(vendor__slug=self.vendor_slug,charges_apply_type=charges_apply_type)
                    raise forms.ValidationError(msg)
                except VendorShippingChargesGroup.MultipleObjectsReturned:
                    raise forms.ValidationError(msg)
                except VendorShippingChargesGroup.DoesNotExist:
                    pass
            else:
                try:
                    venshp = VendorShippingChargesGroup.objects.get(vendor__slug=self.vendor_slug,charges_apply_type=charges_apply_type)
                    raise forms.ValidationError(msg)
                except VendorShippingChargesGroup.MultipleObjectsReturned:
                    raise forms.ValidationError(msg)
                except VendorShippingChargesGroup.DoesNotExist:
                    pass
            
        return self.cleaned_data

            
class SuperVendorShippingChargesGroupForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(SuperVendorShippingChargesGroupForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_show_labels = False 

    def clean(self):
        charges_apply_type =self.cleaned_data.get('charges_apply_type')
        vendor =self.cleaned_data.get('vendor')
        msg = '{0} {1} Shipping Charges Group Already Exist'.format(vendor,charges_apply_type)
        if charges_apply_type:
            if self.instance.pk:
                try:
                    if vendor:
                        venshp = VendorShippingChargesGroup.objects.exclude(id=self.instance.pk).get(vendor=vendor,charges_apply_type=charges_apply_type)
                    else:
                        venshp = VendorShippingChargesGroup.objects.exclude(id=self.instance.pk).get(charges_apply_type=charges_apply_type)
                    raise forms.ValidationError(msg)
                except VendorShippingChargesGroup.MultipleObjectsReturned:
                    raise forms.ValidationError(msg)
                except VendorShippingChargesGroup.DoesNotExist:
                    pass
            else:
                try:
                    if vendor:
                        venshp = VendorShippingChargesGroup.objects.exclude(id=self.instance.pk).get(vendor=vendor,charges_apply_type=charges_apply_type)
                    else:
                        venshp = VendorShippingChargesGroup.objects.get(charges_apply_type=charges_apply_type)
                    raise forms.ValidationError(msg)
                except VendorShippingChargesGroup.MultipleObjectsReturned:
                    raise forms.ValidationError(msg)
                except VendorShippingChargesGroup.DoesNotExist:
                    pass
        return self.cleaned_data
 
    class Meta:
        model = VendorShippingChargesGroup
        fields = ('charges_apply_type','vendor','is_active')
            

class ShippingChargesSlabForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(ShippingChargesSlabForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_show_labels = False 
 
    class Meta:
        model = ShippingChargesSlab
        fields = ('shipping_charge_type','from_grams','to_grams','from_price','to_price','amount')
     
 
class ProductAttributeForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(ProductAttributeForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_show_labels = False 
 
    class Meta:
        model = ProductAttribute
        fields = ('attribute','value')
     
 
class ProductVariationAttributeForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(ProductVariationAttributeForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_show_labels = False 
 
    class Meta:
        model = ProductVariationAttribute
        fields = ('attribute',)
     
 
class ProductCategoriesForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(ProductCategoriesForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_show_labels = False 
 
    class Meta:
        model = ProductCategories
        fields = ('category',)
     
 
class IntraStateTaxForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(IntraStateTaxForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_show_labels = False 
 
    class Meta:
        model = IntraStateTax
        fields = ('tax_class',)
     
 
class InterStateTaxForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(InterStateTaxForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_show_labels = False 
 
    class Meta:
        model = InterStateTax
        fields = ('tax_class',)
     

class PaymentGatewayForm(forms.ModelForm):
    payment_method = forms.ChoiceField(choices=get_payment_method(), required=False)

    def __init__(self, *args, **kwargs):
        super(PaymentGatewayForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        if settings.ECOMM_COUNTRY == "UK":
            self.fields['vendor'].label = "Store"

        self.helper.layout = Layout(
            Div(
                Div('environment', css_class="col-md-6"),

                css_class='row'
            ), 
            Div(
                Div('payment_method', css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div('vendor', css_class="col-md-6"),

                css_class='row'
            ),  
            Div(
                Div('is_platform', css_class="col-md-6"),

                css_class='row'
            ), 
            Div(
                Div('is_active', css_class="col-md-3"),
                css_class='row'
            ),
        ) 

    def clean(self):
        vendor =self.cleaned_data.get('vendor')
        is_platform =self.cleaned_data.get('is_platform')
        payment_method =self.cleaned_data.get('payment_method')
        msg = 'Payment Method {0} Already Exist'.format(payment_method)
        if settings.ECOMM_COUNTRY == "UK":
            msg1 = "Please de select is platform or store.Platform level payment can't have a Store !"
        else:
            msg1 = "Please de select is platform or vendor.Its for platform level, Platform level payment can't have a Vendor !"
        
        if is_platform and vendor:
            raise forms.ValidationError(msg1)

        if self.instance.pk:
            try:
                if vendor:
                    env = PaymentGateway.objects.exclude(id=self.instance.pk).get(vendor=vendor,payment_method=payment_method,is_active=True)
                else:
                    env = PaymentGateway.objects.exclude(id=self.instance.pk).get(payment_method=payment_method,is_active=True,is_platform=True)
                raise forms.ValidationError(msg)
            except PaymentGateway.MultipleObjectsReturned:
                    raise forms.ValidationError(msg)
            except PaymentGateway.DoesNotExist:
                pass

        else:

            try:
                if vendor:
                    env = PaymentGateway.objects.get(vendor=vendor,payment_method=payment_method,is_active=True)
                else:
                    env = PaymentGateway.objects.get(payment_method=payment_method,is_active=True,is_platform=True)
                raise forms.ValidationError(msg)
            except PaymentGateway.MultipleObjectsReturned:
                raise forms.ValidationError(msg)
            except PaymentGateway.DoesNotExist:
                pass
            
                
        return self.cleaned_data
 
    class Meta:
        model = PaymentGateway
        fields = ('environment','vendor','is_platform','is_active')


class VendorPaymentGatewayForm(forms.ModelForm):
    payment_method = forms.ChoiceField(choices=get_payment_method(), required=False)

    def __init__(self, *args, **kwargs):
        self.vendor_slug = kwargs.pop('vendor_slug')
        super(VendorPaymentGatewayForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_show_labels = True
        # self.fields['vendor'].label = "Store"
        self.helper.layout = Layout(
            Div(
                Div('environment', css_class="col-md-6"),

                css_class='row'
            ), 
            Div(
                Div('payment_method', css_class="col-md-6"),

                css_class='row'
            ),
            
           
            Div(
                Div('is_active', css_class="col-md-3"),
                css_class='row'
            ),
        ) 
 
    class Meta:
        model = PaymentGateway
        fields = ('environment','is_active')

    def clean(self):
        vendor_slug =self.vendor_slug
        payment_method =self.cleaned_data.get('payment_method')
        msg = 'Payment Method {0} Already Exist'.format(payment_method)
        if self.instance.pk:
            try:
                env = PaymentGateway.objects.exclude(id=self.instance.pk).get(vendor__slug=vendor_slug,payment_method=payment_method,is_active=True)
                raise forms.ValidationError(msg)
            except PaymentGateway.MultipleObjectsReturned:
                    raise forms.ValidationError(msg)
            except PaymentGateway.DoesNotExist:
                pass

        else:

            try:
                env = PaymentGateway.objects.get(vendor__slug=vendor_slug,payment_method=payment_method,is_active=True)
                raise forms.ValidationError(msg)
            except PaymentGateway.MultipleObjectsReturned:
                raise forms.ValidationError(msg)
            except PaymentGateway.DoesNotExist:
                pass
            
                
        return self.cleaned_data


class PaymentGatewayParamForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(PaymentGatewayParamForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_show_labels = False 
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
            Div(
                Div('key', css_class="col-md-6"),
                Div('value', css_class="col-md-6"),

                css_class='row'
            ),
        ) 
 
    class Meta:
        model = PaymentGatewayParam
        fields = ('key','value')

class CollectionRequestForm(forms.ModelForm):

    def __init__(self,*args, **kwargs):
        self.vendor_slug = kwargs.pop('vendor_slug')
        # self.instance = kwargs.pop('instance')
        super(CollectionRequestForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        

        self.helper.layout = Layout(
            Div(
                # Div(Field('vendor'), css_class='col-md-6'),
                Div(Field('collection_date'), css_class='col-md-6'),
                Div(Field('closed_for_lunch'), css_class='col-md-6'),
                css_class = 'row'
            ),
            Div(
                Div(Field('earliest_time'), css_class='col-md-6'),
                Div(Field('latest_time'), css_class='col-md-6'),
                css_class = 'row'
            ),
            Div(
                Div(Field('special_instructions'), css_class='col-md-6'),
                css_class = 'row'
            ),
        )      
    class Meta:
        model = CollectionRequest
        fields = (
            'collection_date',
            'closed_for_lunch',
            'earliest_time',
            'latest_time',
            'special_instructions',
            )
    def clean(self):
        vendor_slug =self.vendor_slug
        collection_date =self.cleaned_data.get('collection_date')
        msg = 'Collection Request for {0} Already Exist'.format(collection_date)
        # if self.instance.pk:
        #     try:
        #         env = CollectionRequest.objects.exclude(id=self.instance.pk).get(vendor__slug=vendor_slug,payment_method=payment_method,is_active=True)
        #         raise forms.ValidationError(msg)
        #     except PaymentGateway.MultipleObjectsReturned:
        #             raise forms.ValidationError(msg)
        #     except PaymentGateway.DoesNotExist:
        #         pass

        # else:

        try:
            env = CollectionRequest.objects.get(vendor__slug=vendor_slug,collection_date=collection_date)
            raise forms.ValidationError(msg)
        except CollectionRequest.MultipleObjectsReturned:
            raise forms.ValidationError(msg)
        except CollectionRequest.DoesNotExist:
            pass
            
                
        return self.cleaned_data




class OrderItemEditForm(forms.Form):
    vendor_product_name = forms.CharField(max_length=255, required=False)
    quantity = forms.CharField(max_length=20, initial=1)
    price = forms.CharField(max_length=20, initial=0, required=False)
    delete_item = forms.BooleanField(initial=False, required=False)
    



OrderItemEditFormset = forms.formset_factory(OrderItemEditForm, extra=0)



class CustomerDataForm(forms.Form):
    staff_name = forms.CharField(max_length=255, required=False)
    name = forms.CharField(max_length=255, required=False)
    phone = forms.CharField(max_length=20, required=False)
    email = forms.CharField(max_length=255, required=False)
    grand_total = forms.DecimalField(initial=0.0,min_value=0, required=False)
    saved_amount = forms.DecimalField(initial=0.0,min_value=0, required=False)
    payment_mode = forms.ChoiceField(choices=[("cash", 'Cash'), ("card", 'Card'),("upi","UPI")], required=False, initial='cash')
    delivery_instructions = forms.CharField(max_length=255, required=False)
    transaction_id = forms.CharField(max_length=255, required=False)

    def __init__(self, *args, **kwargs):
        super(CustomerDataForm, self).__init__(*args, **kwargs)
        self.fields['grand_total'].widget.attrs['readonly'] = True
        self.fields['saved_amount'].widget.attrs['readonly'] = True
        self.fields['payment_mode'].widget = forms.RadioSelect()
        self.fields['delivery_instructions'].widget = forms.Textarea(attrs={'placeholder': 'Enter Delivery Instructions', 'rows':2})
        self.fields['name'].widget = forms.TextInput(attrs={'placeholder': 'Enter Customer name',})
        self.fields['phone'].widget = forms.TextInput(attrs={'placeholder': 'Enter Customer Phone number',})
        self.fields['email'].widget = forms.TextInput(attrs={'placeholder': 'Enter Customer email-id',})
        self.fields['staff_name'].widget = forms.TextInput(attrs={'placeholder': 'Enter Staff name',})
        self.fields['transaction_id'].widget = forms.TextInput(attrs={'placeholder': 'Enter Payment Transaction id',})
        # self.fields['grand_total'].widget.attrs['label'] = ''
        # self.fields['grand_total'].widget.attrs['class'] = 'col-md-2'

    def clean_transaction_id(self):
        payment_mode =self.cleaned_data.get('payment_mode')
        transaction_id =self.cleaned_data.get('transaction_id')
        if payment_mode and payment_mode in ["card", "upi"]:
            if not transaction_id:
                self._errors["transaction_id"] = self.error_class(["This field is required."])
        return transaction_id

       
class PurchaseItemForm(forms.Form):
    bar_code = forms.CharField(max_length=255, required=False)
    vendor_product_name = forms.CharField(max_length=255, required=False)
    vendor_product_id = forms.CharField(max_length=20, required=False)
    price = forms.CharField(max_length=20, required=False)
    quantity = forms.IntegerField(required=False, initial=0,min_value=0)
    disc_percent = forms.DecimalField(required=False, initial=0.0,min_value=0)  
    item_total = forms.DecimalField(required=False, initial=0,min_value=0)  
    item_save = forms.DecimalField(required=False, initial=0.0,min_value=0)  
    # disc_amount = forms.DecimalField(required=False, initial=0.0,min_value=0)  

    def __init__(self, *args, **kwargs):
        super(PurchaseItemForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_show_labels = False 
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.fields['bar_code'].widget = forms.TextInput(attrs={'placeholder': 'Enter Barcode',})
        self.fields['vendor_product_name'].widget = forms.TextInput(attrs={'placeholder': 'Enter Product name',})
        self.fields['bar_code'].label = "Stock No."
        self.fields['vendor_product_name'].label = "Item Name"
        self.fields['price'].label = "Rate"
        self.fields['quantity'].label = "Qty"
        self.fields['disc_percent'].label = "Disc. %"
        self.fields['item_total'].label = "Total with Disc"
        self.fields['price'].widget.attrs['readonly'] = True
        self.fields['disc_percent'].widget.attrs['readonly'] = True
        self.fields['item_total'].widget.attrs['readonly'] = True
        self.fields['vendor_product_id'].widget = forms.HiddenInput()
        self.fields['item_save'].widget = forms.HiddenInput()
        self.fields['item_total'].widget.attrs['class'] = 'item_total'
        self.fields['item_save'].widget.attrs['class'] = 'item_save'


PurchaseItemFormset = forms.formset_factory(PurchaseItemForm, extra=0)

class VendorAdminUserForm(forms.ModelForm):
    """docstring for Vendor"""
    # username = UserField(max_length=30)
    # useremail = forms.EmailField(max_length=50)
    password = forms.CharField(widget=forms.PasswordInput())
    password_confirmation = forms.CharField(widget=forms.PasswordInput())

    class Meta:
        model = User
        fields = ("username", "email","password","password_confirmation")
    def __init__(self, *args, **kwargs):
        super(VendorAdminUserForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_show_labels = False 
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(

            Fieldset('',
                     'username',
                     'email',
                     'password',
                     'password_confirmation'),
            # ButtonHolder(
            #     Submit('submit', 'Submit', )
            # )
        ) 
        

class FranchiseForm(forms.ModelForm):
    """docstring for ClassName"""
    def __init__(self, *args, **kwargs):
        super(FranchiseForm, self).__init__(*args, **kwargs)
        self.fields['title'].required = True
        self.fields['company_type'].required = True
        self.fields['addressline1'].required = True

        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
            Div(
                Div(Field('title'), css_class="col-md-6"),

                css_class='row'
            ),
            
            Div(
                Div(Field('company_type'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('year_established'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('no_of_employees'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('logo'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('landing_page_banner'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('signature_seal'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('punch_line'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('addressline1'), css_class="col-md-6"),

                css_class='row'
            ),
           
            Div(
                Div(Field('addressline2'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('state'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('city'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('city_name'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('county'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('zipcode'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('phone_number'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('fax'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('email'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('contact_person'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('contact_person_email'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('contact_person_phone'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('exact_business_name'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('pan_number'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('tin'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('cst'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('gst_registration_no'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('drug_license_number'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('drug_license_date'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('bank_account_name'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('bank_account_no'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('bank_ifsc_code'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('do_you_sell_online'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('no_of_outlets'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('product_categories_interested_in'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('website'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('status'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('locations'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('brands'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('all_postcode'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('meta_keywords'), css_class="col-md-6"),

                css_class='row'
            ),
            Div(
                Div(Field('meta_description'), css_class="col-md-6"),

                css_class='row'
            ),


        )
    
    class Meta:
        model = Vendor
        fields =('title',
        'company_type',
        'year_established',
        'no_of_employees',
        'logo',
        'landing_page_banner',
        'signature_seal',
        'punch_line',
        'addressline1',
        'addressline2',
        'state',
        'city',
        'city_name',
        'county',
        'zipcode',
        'phone_number',
        'fax',
        'email',
        'contact_person',
        'contact_person_email',
        'contact_person_phone',
        'exact_business_name',
        'pan_number',
        'tin',
        'cst',
        'gst_registration_no',
        'drug_license_number',
        'drug_license_date',
        'bank_account_name',
        'bank_account_no',
        'bank_ifsc_code',
        'do_you_sell_online',
        'no_of_outlets',
        'product_categories_interested_in',
        'website',
        'status',
        'locations',
        'brands',
        'all_postcode',
        'meta_keywords',
        'meta_description'
        )    
    


class ServicePointParamForm(forms.ModelForm):
    def __init__(self,*args, **kwargs):
        super(ServicePointParamForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.form_show_labels = False
        self.helper.layout = Layout(
            Div(

                Div('zipcode', css_class="col-md-6"),

                css_class='row'
            ),

        )
        # self.helper.layout(
        #     Div(
        #         Div(Field('serv_point'), css_class='col-md-6')
        #     ),
        #     Div(
        #         Div(Field('zipcode'), css_class='col-md-6')
        #     ),

        # )

    class Meta:
        model = ServPointZipCode
        fields = ('zipcode',)

class ServicePointForm(forms.ModelForm):
    """docstring for ServiceCodeForm"""
    def __init__(self, *args,**kwargs):
        super(ServicePointForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        if settings.ECOMM_COUNTRY == "UK":
            self.helper.layout = Layout(
                Div(
                    Div('title', css_class="col-md-6"),

                    css_class='row'
                ),
                Div(
                    Div('phone_no', css_class="col-md-6"),

                    css_class='row'
                ),
                Div(
                    Div('address_1', css_class="col-md-6"),

                    css_class='row'
                ),
                Div(
                    Div('address_2', css_class="col-md-6"),

                    css_class='row'
                ),
                Div(
                    Div('state', css_class="col-md-6"),

                    css_class='row'
                ),
                Div(
                    Div('city', css_class="col-md-6"),

                    css_class='row'
                ),
                Div(
                    Div('county', css_class="col-md-6"),

                    css_class='row'
                ),
                Div(
                    Div('country', css_class="col-md-6"),

                    css_class='row'
                ),
                Div(
                    Div('pincode', css_class="col-md-6"),

                    css_class='row'
                ),
                Div(
                    Div('city_name', css_class="col-md-6"),

                    css_class='row'
                ),
                Div(
                    Div('is_active', css_class="col-md-6"),

                    css_class='row'
                ), 
            )
        else:


            self.helper.layout = Layout(
                Div(
                    Div('title', css_class="col-md-6"),

                    css_class='row'
                ),
                Div(
                    Div('phone_no', css_class="col-md-6"),

                    css_class='row'
                ),
                Div(
                    Div('address_1', css_class="col-md-6"),

                    css_class='row'
                ),
                Div(
                    Div('address_2', css_class="col-md-6"),

                    css_class='row'
                ),
                Div(
                    Div('state', css_class="col-md-6"),

                    css_class='row'
                ),
                Div(
                    Div('city', css_class="col-md-6"),

                    css_class='row'
                ),
                Div(
                    Div('country', css_class="col-md-6"),

                    css_class='row'
                ),
                Div(
                    Div('pincode', css_class="col-md-6"),

                    css_class='row'
                ),
                Div(
                    Div('city_name', css_class="col-md-6"),

                    css_class='row'
                ),
                Div(
                    Div('is_active', css_class="col-md-6"),

                    css_class='row'
                ), 
            )

        # self.helper.layout(
        #     Div(
        #         Div(Field('title'), css_class='col-md-6'),
                
        #         css_class='row'

        #     ),
        #     Div(
        #         Div(Field('phone_no'), css_class='col-md-6'),
                
        #         css_class='row'

        #     ),
        #     Div(
        #         Div(Field('address_1'), css_class='col-md-6'),
                
        #         css_class='row'

        #     ),
        #     Div(
        #         Div(Field('address_2'), css_class='col-md-6'),
        #         css_class='row'

        #     ),
        #     Div(
        #         Div(Field('state'), css_class='col-md-6'),
                
        #         css_class='row'

        #     ),
        #     Div(
        #         Div(Field('city'), css_class='col-md-6'),
                
        #         css_class='row'

        #     ),
        #     Div(
        #         Div(Field('county'), css_class='col-md-6'),
                
        #         css_class='row'

        #     ),
        #     Div(
        #         Div(Field('country'), css_class='col-md-6'),
                
        #         css_class='row'

        #     ),
        #     Div(
        #         Div(Field('pincode'), css_class='col-md-6'),
                
        #         css_class='row'

        #     ),
        #     Div(
        #         Div(Field('city_name'), css_class='col-md-6'),
                
        #         css_class='row'

        #     ),
        #     Div(
        #         Div(Field('is_active'), css_class="col-md-6"),
                
        #         css_class='row'
        #     ),

        # )

    class Meta:
        model= ServPoint
        fields = ( 'title','phone_no','address_1','address_2','state','city','county','country','pincode','city_name','is_active')
    
    def clean(self):
        title =self.cleaned_data.get('title')
        msg = '%s Already Exist' % (title)
        if title:
            if self.instance.pk:
                try:
                    consign = ServPoint.objects.exclude(id=self.instance.pk).get(title=title)
                    if consign:
                        raise forms.ValidationError(msg)
                except ServPoint.MultipleObjectsReturned:
                    raise forms.ValidationError(msg)
                except ServPoint.DoesNotExist:
                    pass
            else:
                consign = ServPoint.objects.filter(title=title)
                if consign:
                    raise forms.ValidationError(msg)
        return self.cleaned_data

class AsgnDunzoForm(forms.Form):
    reference_id = forms.CharField(max_length=255, required=True)
    order_qs = Order.objects.filter(status=1,del_api_enum = "dunzo")
    order_list=[(ord.id,"%s-%s" %(ord.id, ord.shipping_name))for ord in order_qs]
    orders_list = forms.MultipleChoiceField(choices=order_list, widget=forms.SelectMultiple, required=False)
    optimised_route = forms.BooleanField(initial=False, required=True)
    schedule_time = forms.IntegerField(required=True)

    CASH_ON_DELIVERY = 1
    DUNZO = 2
    payment_method = forms.ChoiceField(choices=(
        (CASH_ON_DELIVERY,'Cash On Delivery'),
         (DUNZO,'Dunzo credit'),), required=True)


    """docstring for AsgnDunzo"""
    def __init__(self, *args, **kwargs):
        super(AsgnDunzoForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.fields['reference_id'].label = "Reference ID"
        self.fields['orders_list'].label = "Orders List"
        self.fields['optimised_route'].label = "Optimised Route"
        self.fields['schedule_time'].label = "Schedule Time"
        self.fields['payment_method'].label = "Payment Method"
        self.fields['schedule_time'].widget.attrs['placeholder'] = 'Enter timestamp in seconds'
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Div(

                Div('reference_id', css_class="col-md-6"),

                css_class='row'
            ),
            Div(

                Div('orders_list', css_class="col-md-6"),

                css_class='row'
            ),
            Div(

                Div('optimised_route', css_class="col-md-6"),

                css_class='row'
            ),
            Div(

                Div('schedule_time', css_class="col-md-6"),

                css_class='row'
            ),
            Div(

                Div('payment_method', css_class="col-md-6"),

                css_class='row'
            ),
            


        )

# class VendorPackageForm(forms.ModelForm):
#     prod_qs = Product.objects.all()
#     prod_list = [(prod.id,"%s-%s" %(prod.id,prod.title)) for prod in prod_qs]
#     Prod_Ids = forms.MultipleChoiceField(choices=prod_list, widget=forms.SelectMultiple, required=False)

#     """docstring for ClassName"""
#     def __init__(self, *args, **kwargs):
#         super(VendorPackageForm, self).__init__(*args, **kwargs)
#         self.fields['title'].required = True
#         self.helper = FormHelper()
#         self.helper.form_tag = False
#         self.helper.disable_csrf = True
#         self.helper.layout = Layout(
#             Div(
#                 Div(Field('title'), css_class="col-md-6"),

#                 css_class='row'
#             ), 
#              Div(
#                 Div(Field('Prod_Ids'), css_class="col-md-6"),
#                 css_class='row'
#             ), 
#             Div(
#                 Div(Field('discount_percent'), css_class="col-md-6"),
#                 css_class='row'
#             ),
#             Div(
#                 Div(Field('is_active'), css_class="col-md-6"),
#                 css_class='row'
#             ),        
#         )
#     class Meta:
#         model = Package
#         fields = ('title',
#         'prod_ids',
#         'discount_percent',
#         'is_active',
#         )

# class VendorPackageForm(forms.ModelForm):
#          """docstring for ClassName"""
#     def __init__(self, *args, **kwargs):
#         super(VendorPackageForm, self).__init__(*args, **kwargs)
#         self.fields['title'].required = True
#         self.helper = FormHelper()
#         self.helper.form_tag = False
#         self.helper.disable_csrf = True
#         self.helper.layout = Layout(
#             Div(
#                 Div(Field('title'), css_class="col-md-6"),

#                 css_class='row'
#             ), 
#              Div(
#                 Div(Field('prod_Ids'), css_class="col-md-6"),
#                 css_class='row'
#             ), 
#             Div(
#                 Div(Field('discount_percent'), css_class="col-md-6"),
#                 css_class='row'
#             ),
#             Div(
#                 Div(Field('is_active'), css_class="col-md-6"),
#                 css_class='row'
#             ),        
#         )

#     class Meta:
#         model = Taxclass
#         fields =('title',
#         'prod_Ids',
#         'discount_percent',
#         'is_active',
#         )
                



