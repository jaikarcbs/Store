# -*- coding: utf-8 -*-
import decimal
import logging
import re
import hashlib
from django.template import RequestContext, loader
from accounts.models import UserAddress,UserProfile
from cart import cart2
from cart.models import CartItem
from cart.viewsets import CartItemSerializer, CouponSerializer
from catalog.models import DeliveryOption, EntryTax, StateProvince, Vendor,VendorZipCode
from catalog.templatetags import catalog_filters
# from checkout.viewsets import strip_non_numbers
from coupon.forms import CouponForm
from coupon.models import Coupon, CouponUser
from django.contrib.auth.models import User
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils.html import strip_tags
from myutils.msg91 import send_sms_response_for_orders
from myutils.rest_utils import DefaultsMixin
import uuid

from rest_framework import generics, routers, serializers, status, viewsets
from rest_framework.authentication import (BasicAuthentication,
                                           SessionAuthentication,
                                           TokenAuthentication)
from rest_framework.decorators import (api_view, authentication_classes,
                                       permission_classes)
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.http import (HttpResponse, HttpResponseBadRequest,
                         HttpResponseRedirect, JsonResponse)
import uuid
from rest_framework.views import APIView

from . import checkout2
from .models import (Cash_On_Delivery_Charges, NoStockError, Order, OrderItem,OrderPayment, 
                     OrderItemTax, PayuMoneyPaymentHistory, ServiceCode, DelChoiceSvcCodeMap, SvcCodeDelSlotMap,ServPoint)

from objdict import ObjDict
from accounts import profile
from django.forms.models import model_to_dict
from django.conf import settings
from checkout import forms as checkout
# from accounts.viewsets import UserAddressSerializer
from rest_framework.renderers import JSONRenderer,TemplateHTMLRenderer
import collections
from datetime import datetime, timedelta
from myutils.decimal_utils import round_decimal
from checkout.views import validate_address,get_checkout_vendors,save_address_to_user
import requests
logger = logging.getLogger(__name__)

# create order
from accounts.views import get_order_item_return_avail_quantity

class OrderItemTaxSerializer(serializers.ModelSerializer):

    class Meta:
        model = OrderItemTax
        fields = ('tax_class_title', 'tax_class_percent', 'tax_amount', )


class OrderItemSerializer(serializers.ModelSerializer):

    # vendor_product = VendorProductSerializer()

    vendor_product = serializers.HyperlinkedRelatedField(
        view_name='vendorproduct-detail', read_only=True)
    order = serializers.HyperlinkedRelatedField(
        view_name='order-detail', read_only=True)
    tax_class = serializers.HyperlinkedRelatedField(
        view_name='taxclass-detail', read_only=True)

    order_item_taxes = OrderItemTaxSerializer(many=True)
    product_image_url = serializers.SerializerMethodField()
    product_slug = serializers.SerializerMethodField()
    vendor_id = serializers.SerializerMethodField()
    vendor_product_id = serializers.SerializerMethodField()
    item_returned = serializers.SerializerMethodField()
    vendor_title = serializers.SerializerMethodField()
    vendor_slug = serializers.SerializerMethodField()


    def get_product_image_url(self,obj):
        if obj.vendor_product.product.image :
            return obj.vendor_product.product.image.url
        else:
            return None
    
    def get_product_slug(self,obj):
       return obj.vendor_product.product.slug
  
    def get_vendor_title(self,obj):
       return obj.vendor_product.vendor.title
    
    def get_vendor_slug(self,obj):
       return obj.vendor_product.vendor.slug

    def get_vendor_id(self,obj):
       return obj.vendor_product.vendor.id

    def get_vendor_product_id(self,obj):
       return obj.vendor_product.id


    def get_item_returned(self,obj):
        remaining_qt, item_returned = get_order_item_return_avail_quantity(obj.order,obj)
        return item_returned



    class Meta:
        model = OrderItem
        fields = (
            u'id',
            'created',
            'modified',
            'title',
            'vendor_product',
            'vendor_product_id',
            'product_slug',
            'vendor_id',
            'vendor_title',
            'vendor_slug',
            'product_image_url',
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

            'order_item_taxes',
            'item_returned',
        )

        read_only_fields = (
            u'id',
            'created',
            'modified',
            'title',
            # 'vendor_product',
            # 'quantity',
            # 'price_excl_tax',
            'discount_percent',
            'discounted_price',
            # 'order',
            'tax_class',
            # 'tax_class_title',
            # 'tax_class_percent',
            'weight_in_grams',
            'tax_amount',
            'item_total',
            # 'universal_product_sku',
            # 'vendor_sku',

        )

# class OrderItemSerializer2(serializers.ModelSerializer):

#     # vendor_product = VendorProductSerializer()

#     # vendor_product = serializers.HyperlinkedRelatedField(view_name='vendorproduct-detail' , read_only=True)
#     # order = serializers.HyperlinkedRelatedField(view_name='order-detail' , read_only=True)
#     # tax_class = serializers.HyperlinkedRelatedField(view_name='taxclass-detail' , read_only=True)

#     class Meta:
#         model = OrderItem
#         fields = (
#             u'id',
#             'created',
#             'modified',
#             'title',
#             'vendor_product',
#             'quantity',
#             'price_excl_tax',
#             'discount_percent',
#             'discounted_price',
#             # 'order',
#             'tax_class',
#             'tax_class_title',
#             'tax_class_percent',
#             'weight_in_grams',
#             'tax_amount',
#             'item_total',
#             'universal_product_sku',
#             'vendor_sku',
#             )

#         read_only_fields = (
#             u'id',
#             'created',
#             'modified',
#             'title',
#             # 'vendor_product',
#             # 'quantity',
#             # 'price_excl_tax',
#             'discount_percent',
#             'discounted_price',
#             # 'order',
#             'tax_class',
#             # 'tax_class_title',
#             # 'tax_class_percent',
#             'weight_in_grams',
#             'tax_amount',
#             'item_total',
#             # 'universal_product_sku',
#             # 'vendor_sku',

#             )


class DeliveryOptionSerializer(serializers.HyperlinkedModelSerializer):

    """
    serializer for DeliveryOption
    """
    class Meta:
        model = DeliveryOption
        fields = ('url', 'id', 'title', 'description', 'percent', )


class RetrieveDeliveryOptionView(generics.RetrieveAPIView):

    """
    get DeliveryOption detail
    """
    queryset = DeliveryOption.objects.all()
    serializer_class = DeliveryOptionSerializer


class EntryTaxSerializer(serializers.HyperlinkedModelSerializer):

    """
    serializer for EntryTax
    """
    class Meta:
        model = EntryTax
        fields = ('url', 'id', 'title', 'slug', 'description',
                  'tax_percent', 'state_province', )


class RetrieveEntryTaxView(generics.RetrieveAPIView):

    """
    get EntryTax detail
    """
    queryset = EntryTax.objects.all()
    serializer_class = EntryTaxSerializer


class CouponDetailSerializer(serializers.HyperlinkedModelSerializer):

    """
    serializer for Coupon
    """
    class Meta:
        model = Coupon
        fields = ('url',
                  'id',
                  'coupon_code',
                  'description',
                  'min_order_amount',
                  'number_of_usages',
                  'discount_type',
                  'discount_percent',
                  'discount_amount',
                  # 'created_by',
                  'applicable_vendors',

                  'categories',
                  'products',
                  )


class RetrieveCouponView(generics.RetrieveAPIView):

    """
    get Coupon detail
    """
    queryset = Coupon.objects.all()
    serializer_class = CouponDetailSerializer



class OrderSerializer(serializers.ModelSerializer):

    # vendor_product = VendorProductSerializer()

    shipping_city = serializers.HyperlinkedRelatedField(
        view_name='city-detail', read_only=True)
    billing_city = serializers.HyperlinkedRelatedField(
        view_name='city-detail', read_only=True)
    shipping_state = serializers.HyperlinkedRelatedField(
        view_name='stateprovince-detail', read_only=True)
    billing_state = serializers.HyperlinkedRelatedField(
        view_name='stateprovince-detail', read_only=True)

    vendor = serializers.HyperlinkedRelatedField(
        view_name='vendor-detail', read_only=True)
    vendor_state_id = serializers.HyperlinkedRelatedField(
        view_name='stateprovince-detail', read_only=True)

    delivery_option = serializers.HyperlinkedRelatedField(
        view_name='deliveryoption-detail', read_only=True)
    # entry_tax = serializers.HyperlinkedRelatedField(
    #     view_name='entrytax-detail', read_only=True)
    coupon = serializers.HyperlinkedRelatedField(
        view_name='coupon-detail', read_only=True)

    vendor_city = serializers.HyperlinkedRelatedField(
        view_name='city-detail', read_only=True)

    order_items = OrderItemSerializer(many=True)
    status_title = serializers.SerializerMethodField()
    is_servicable_order = serializers.SerializerMethodField()
    payment_method_title = serializers.SerializerMethodField()

    # def create(self, validated_data):
    #   print validated_data

    #   order_items = validated_data.pop('order_items')
    #   order =Order(**validated_data)
    #   order.save()

    #   for item in order_items:
    #       o_item=OrderItem(**item )
    #       o_item.save()

    #   return order


    def get_status_title(self,obj):
        status = ""
        if obj.status == 1:
            status = "SUBMITTED" 
        if obj.status == 2:
            status = "PROCESSED"
        if obj.status == 3:
            status = "SHIPPED"  
        if obj.status == 4:
            status = "CANCELLED"
        if obj.status == 5:
            status = "COMPLETED"
        if obj.status == 6:
            status = "DRAFT"

        return status

    def get_payment_method_title(self,obj):
        payment_method_title = None
        payment_method = Order.PAYMENT_METHODS
        for payment in payment_method:
            if obj.payment_method == payment[0]:
                payment_method_title = payment[1]

        return payment_method_title

    def get_is_servicable_order(self,obj):
        is_servicable_order = False
        if settings.ECOMM_COUNTRY == "UK" and obj.shipping_zip and obj.vendor:
            if obj.vendor.all_postcode:
                is_servicable_order = True
            else:
                postcodes_split = str(obj.shipping_zip).split(" ")
                outcode = postcodes_split[0]
                serviceable= VendorZipCode.objects.filter(outward_code=outcode,vendor__id=obj.vendor.id)
                if serviceable:
                    is_servicable_order = True
        else:
            pass

        return is_servicable_order


    class Meta:
        model = Order
        fields = (
            u'id',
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
            'shipping_phone_no',
            'billing_name',
            'billing_address_1',
            'billing_address_2',
            'billing_city',
            'billing_city_name',
            'billing_state_name',
            'billing_state',
            'billing_country',
            'billing_zip',
            'billing_phone_no',
            'order_date',
            'status',
            'status_title',
            'ip_address',
            'user',
            'transaction_id',

            'vendor',
            'vendor_title',
            'vendor_state_id',

            'vendor_addressline1',
            'vendor_addressline2',
            'vendor_city',
            'vendor_zipcode',
            'vendor_tin',
            'vendor_tan',
            'vendor_cst',
            'vendor_gst_registration_no',

            'payment_method',
            'payment_method_title',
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
            # 'entry_tax',
            # 'entry_tax_title',
            # 'entry_tax_percent',
            # 'entry_tax_amount',
            'balance_payable_by_payment_method',
            'order_total',
            'comments',
            'airway_bill_no',

            'is_payment_done',
            'mihpayid',
            'payment_gateway_mode',
            'payment_gateway_status',
            'payment_gateway_type',
            'bank_ref_num',
            'payu_money_id',
            'error_code',
            'error_message',

            'coupon_code',
            'coupon',
            'coupon_discount_percent',
            'coupon_discount_amount',
            'coupon_discount_type',
            'coupon_applicable_total',
            'paypal_auth_id',
            'paypal_order_id',
            'paypal_order_url',
            'used_buy_now_option',
            'del_api_enum',
            'cnsgn_status',
            'cnsgn_status_dt',
            'del_type',
            'del_type_dt',
            'del_choice',
            'svc_code',
            'exp_del_dt',
            'del_slot',
            'paypal_refund_url',

            'order_items',
            'delivery_date',
            # 'invoice_document',

            'is_order_returned',
            'is_servicable_order',
        )

        read_only_fields = (
            u'id',
            'created',
            'modified',
            # 'email',
            # 'phone',
            # 'shipping_name',
            # 'shipping_address_1',
            # 'shipping_address_2',
            # 'shipping_city',
            # 'shipping_city_name',
            # 'shipping_state_name',
            # 'shipping_state',
            # 'shipping_country',
            # 'shipping_zip',
            # 'billing_name',
            # 'billing_address_1',
            # 'billing_address_2',
            # 'billing_city',
            # 'billing_city_name',
            # 'billing_state_name',
            # 'billing_state',
            # 'billing_country',
            # 'billing_zip',
            # 'order_date',
            'status',
            'ip_address',
            'user',
            'transaction_id',
            # 'vendor',
            'vendor_title',
            'vendor_state_id',

            'vendor_addressline1',
            'vendor_addressline2',
            'vendor_city',
            'vendor_zipcode',
            'vendor_tin',
            'vendor_tan',
            'vendor_cst',
            'vendor_gst_registration_no',

            # 'payment_method',
            # 'delivery_instructions',
            'cash_on_delivery_percent',
            'cash_on_delivery_charges',
            'shipping_charges_slab_from_gms',
            'shipping_charges_slab_to_gms',
            'shipping_charges',
            # 'delivery_option',
            'delivery_option_title',
            'delivery_option_percent',
            'delivery_option_charges',
            # 'avail_credit',
            # 'availed_credit_amount',
            # 'entry_tax',
            # 'entry_tax_title',
            # 'entry_tax_percent',
            # 'entry_tax_amount',
            'balance_payable_by_payment_method',
            'order_total',
            # 'comments',
            # 'airway_bill_no',

            # 'is_payment_done',
            # 'mihpayid',
            # 'payment_gateway_mode',
            # 'payment_gateway_status',
            # 'payment_gateway_type',
            # 'bank_ref_num',
            # 'payu_money_id',
            # 'error_code',
            # 'error_message',

            # 'coupon_code',
            'coupon',
            'coupon_discount_percent',
            'coupon_discount_amount',
            'coupon_discount_type',
            'coupon_applicable_total',

        )



    def to_representation(self, instance):
        representation = super(OrderSerializer, self).to_representation(instance)
        representation['order_date'] = instance.order_date.strftime("%a %d %B %Y").upper()
        if instance.delivery_date:
            representation['delivery_date'] = instance.delivery_date.strftime("%a %d %B %Y").upper()
        if instance.exp_del_dt:
            representation['exp_del_dt'] = instance.exp_del_dt.strftime("%a %d %B %Y").upper()
        return representation



def strip_non_numbers(data):
    """ gets rid of all non-number characters """
    non_numbers = re.compile('\D')
    return non_numbers.sub('', data)


def get_delivery_options():
    # options = DeliveryOption.objects.all()
    options = []

    choices = [(-1, 'Standard Delivery'), ]
    for opt in options:
        choices.append((opt.id, opt.title))
    return choices


class OrderResponse(object):

    """docstring for OrderResponse"""

    def __init__(self, response, errors, order_placed):
        super(OrderResponse, self).__init__()
        self.response = response
        # self.transaction_id = transaction_id
        self.errors = errors
        self.order_placed = order_placed

    def get_response(self):
        return self.response 
    
    def get_response_order(self):
        order = None
        for resp in self.response:
            order = resp.get('order')

        return order 

    def get_tx_id(self):
        transaction_id = None
        for resp in self.response:
            transaction_id = resp.get('transaction_id')

        return transaction_id 

    def get_payment_method(self):
        payment_method = None
        for resp in self.response:
            payment_method = resp.get('payment_method')

        return payment_method


class CreateOrderSerializer(serializers.Serializer):

    # vendor_product = VendorProductSerializer()

    # shipping_city = serializers.HyperlinkedRelatedField(view_name='city-detail' , read_only=True)
    # billing_city = serializers.HyperlinkedRelatedField(view_name='city-detail' , read_only=True)
    # shipping_state = serializers.HyperlinkedRelatedField(view_name='stateprovince-detail' , read_only=True)
    # billing_state = serializers.HyperlinkedRelatedField(view_name='stateprovince-detail' , read_only=True)

    # vendor = serializers.HyperlinkedRelatedField(view_name='vendor-detail' , read_only=True)
    # vendor_state_id = serializers.HyperlinkedRelatedField(view_name='stateprovince-detail' , read_only=True)

    # delivery_option = serializers.HyperlinkedRelatedField(view_name='deliveryoption-detail' , read_only=True)
    # entry_tax = serializers.HyperlinkedRelatedField(view_name='entrytax-detail' , read_only=True)
    # coupon = serializers.HyperlinkedRelatedField(view_name='coupon-detail' , read_only=True)

    email = serializers.EmailField(max_length=50, required=True)
    phone = serializers.CharField(max_length=10, required=True)
    gst_no = serializers.CharField(max_length=50, required=False,allow_null=True,allow_blank=True)

    # shipping information
    shipping_name = serializers.CharField(max_length=50, required=False)
    shipping_address_1 = serializers.CharField(max_length=50, required=False)
    shipping_address_2 = serializers.CharField(max_length=50,allow_blank=True,allow_null=True, required=False)

    shipping_city_name = serializers.CharField(max_length=255, required=False)
    shipping_state = serializers.PrimaryKeyRelatedField(required=False, queryset=StateProvince.objects.all())

    shipping_country = serializers.CharField(max_length=50, required=False, allow_blank=True)
    shipping_zip = serializers.CharField(max_length=10, required=False)

    # billing information
    billing_name = serializers.CharField(max_length=50, required=True)
    billing_address_1 = serializers.CharField(max_length=50, required=True)
    billing_address_2 = serializers.CharField(max_length=50,allow_blank=True,allow_null=True, required=False)

    billing_city_name = serializers.CharField(max_length=255, required=True)

    billing_state = serializers.PrimaryKeyRelatedField(queryset=StateProvince.objects.all(),
                                                       required=True)

    billing_country = serializers.CharField(
        max_length=50, required=True, allow_blank=True)
    billing_zip = serializers.CharField(max_length=10, required=True)

    shipping_charges = serializers.DecimalField(
        max_digits=9, decimal_places=2, required=True)
    delivery_instructions = serializers.CharField(
        max_length=1024, required=True, allow_blank=True)
    delivery_option = serializers.ChoiceField(
        choices=get_delivery_options(), required=True, allow_blank=True)

    # delivery_option =serializers.PrimaryKeyRelatedField(queryset=StateProvince.objects.all(),
    #                                                    required=True)
    # delivery_choice =serializers.PrimaryKeyRelatedField(queryset=StateProvince.objects.all(),
    #                                                    required=True)
    # delivery_slot =serializers.PrimaryKeyRelatedField(queryset=StateProvince.objects.all(),
    #                                                    required=True)

    delivery_option =serializers.IntegerField(required=True,)
    delivery_choice =serializers.CharField(required=False,allow_blank=True,allow_null=True)
    delivery_slot =serializers.CharField(required=False,allow_null=True,allow_blank=True)

    payment_method = serializers.ChoiceField(
        choices=Order.PAYMENT_METHODS, required=True, allow_blank=True)

    order_total = serializers.DecimalField(
        max_digits=9, decimal_places=2, required=True)

    cash_on_delivery_charges = serializers.DecimalField(
        max_digits=9, decimal_places=2, required=True)

    # can_avail_credit = serializers.BooleanField(required=True)
    avail_credit = serializers.BooleanField(required=True)

    availed_credit_amount = serializers.DecimalField(
        max_digits=9, decimal_places=2, required=True)

    balance_payable_by_payment_method = serializers.DecimalField(max_digits=9, decimal_places=2,
                                                                 required=True)

    coupon_code = serializers.CharField(
        max_length=255, allow_blank=True, required=True)

    cart_id = serializers.CharField(max_length=255, required=True)
    serv_point = serializers.PrimaryKeyRelatedField(queryset=ServPoint.objects.filter(is_active=True),
                                                       required=False)
    # order_items = OrderItemSerializer2(many=True)

    def __init__(self, *args, **kwargs):
        super(CreateOrderSerializer, self).__init__(*args, **kwargs)

    def validate_phone(self, value):
        """
        Check that the blog post is about Django.
        """
        stripped_phone = strip_non_numbers(value)
        if len(stripped_phone) < 10:
            raise serializers.ValidationError(
                'Enter a valid phone number with area code.(e.g 555-555-5555)')

        return value

    def validate(self, data):
        """
        check whether credit can be availed and still payment option needs to be selected
        or payment option selection is not required
        """

        # can_avail_credit = data.get("can_avail_credit")

        # **************************************
        cart_id = data.get("cart_id")
        request = self.context.get('request')

        servpoint_instance = data.get('serv_point',None)
        if servpoint_instance:
            try:
                user = request.user
                userprofile_ins = UserProfile.objects.get(user__username=user)
                # servpoint_instance = ServPoint.objects.get(id=serv_id.id)
                shipping_addr_dict = model_to_dict(servpoint_instance)
                shipping_addr_dict.pop('id')
                shipping_addr_dict.pop('title')
                shipping_addr_dict.pop('description')
                shipping_addr_dict.pop('is_active')
                shipping_addr_dict['name'] = servpoint_instance.title
                shipping_addr_dict['state'] = servpoint_instance.state
                initial_shipping_data_dict = {}
                initial_shipping_data_dict['shipping_name'] = servpoint_instance.title
                initial_shipping_data_dict['shipping_phone_no'] = servpoint_instance.phone_no
                initial_shipping_data_dict['shipping_address_1'] = servpoint_instance.address_1
                initial_shipping_data_dict['shipping_address_2'] = servpoint_instance.address_2
                initial_shipping_data_dict['shipping_city_name'] = servpoint_instance.city
                initial_shipping_data_dict['shipping_state'] = servpoint_instance.state
                initial_shipping_data_dict['shipping_county'] = servpoint_instance.county
                initial_shipping_data_dict['shipping_country'] = servpoint_instance.country
                initial_shipping_data_dict['shipping_zip'] = servpoint_instance.pincode
                initial_shipping_data_dict['billing_address_same_as_shipping_address'] = False
                # UserAddress.objects.get(userprofile_insro)
                data.update(initial_shipping_data_dict)
                try:
                    shipping_addr_instance = UserAddress.objects.get(user_name=userprofile_ins, address_type="shipping_information", name=shipping_addr_dict['name'])
                    if shipping_addr_instance:
                        shipping_addr = UserAddress.objects.filter(user_name=userprofile_ins, address_type="shipping_information",name=shipping_addr_dict['name']).update(**shipping_addr_dict)
                except UserAddress.DoesNotExist:
                    shipping_addr = UserAddress.objects.create(user_name=userprofile_ins, address_type="shipping_information", **shipping_addr_dict)
                except Exception as e:
                    pass
            except ServPoint.DoesNotExist:
                raise serializers.ValidationError({'error':"ServPoint Does Not Exist"})
        else:
            if not data.get('shipping_name'):
                raise serializers.ValidationError({'shipping_name':"shipping_name This Field is required"})
            
            if not data.get('shipping_address_1'):
                raise serializers.ValidationError({'shipping_address_1':"shipping_address_1 This Field is required"})
                        
            if not data.get('shipping_city_name'):
                raise serializers.ValidationError({'shipping_city_name':"shipping_city_name This Field is required"})
                        
            if not data.get('shipping_state'):
                raise serializers.ValidationError({'shipping_state':"shipping_state This Field is required"})
                        
            if not data.get('shipping_country'):
                raise serializers.ValidationError({'shipping_country':"shipping_country This Field is required"})
                                  
            if not data.get('shipping_zip'):
                raise serializers.ValidationError({'shipping_zip':"shipping_zip This Field is required"})
                        

        # cart_id is required *****
        vendor_qs = Vendor.objects.filter(status='approved')
        vendor_dict = dict([(str(v.id), v) for v in vendor_qs])

        self.cart_items = cart2.get_cart_items_by_cartid(cart_id)
        if not self.cart_items:
            raise serializers.ValidationError({'error':"Invalid Cart ID."})

        # cart cannot be  empty***************

        self.vendor_carts = cart2.group_cart_by_vendor(
            self.cart_items, vendor_dict)

        coupon_code = data.get('coupon_code', '')
        if coupon_code:

            coupon_form = CouponForm({'coupon_code': coupon_code, }, user=request.user,
                                     request=request, vendor_carts=self.vendor_carts)
            if coupon_form.is_valid():
                pass
            else:
                # print coupon_form.errors
                for error in coupon_form.errors:
                    raise serializers.ValidationError(
                        "%s:%s" % (error, strip_tags(coupon_form.errors[error])))

        # *********************************

        payment_method = data.get("payment_method")
        balance_payable_by_payment_method = data.get(
            "balance_payable_by_payment_method")

        # if can_avail_credit and can_avail_credit==True:
        avail_credit = data.get("avail_credit")

        if avail_credit == True:

            if balance_payable_by_payment_method > 0:
                if not payment_method:
                    raise serializers.ValidationError(
                        'Please select a Payment Method')
        else:
            if not payment_method:
                raise serializers.ValidationError(
                    'Please select a Payment Method')

        # else:
        #     if not payment_method:
                # raise serializers.ValidationError('Please select a Payment Method')
        return data

    def create(self, validated_data):
        request = self.context.get('request')
        response = None
        checkout_errors = []
        form_dict = {}
        form_dict.update(validated_data)

        # ***************************************************************
        # update delivery option to None if standard delivery*****
        # opt = None
        # if 'delivery_option' in form_dict:
        #     opt = form_dict.get('delivery_option', None)
        #     if opt and str(opt) == '-1':
        #         form_dict['delivery_option'] = None

        # ***************************************

        # back up state and city and put stateisocode and cityid in its place *
        if "billing_state" in form_dict:
            state_province = form_dict["billing_state"]
            if isinstance(state_province, StateProvince):
                form_dict["billing_state"] = state_province.iso_code
                form_dict["billing_state_back"] = state_province
        if "shipping_state" in form_dict:
            state_province = form_dict["shipping_state"]
            if isinstance(state_province, StateProvince):
                form_dict["shipping_state"] = state_province.iso_code
                form_dict["shipping_state_back"] = state_province

        order_placed = False
        try:
            response = checkout2.process_order_api(request, form_dict)
            order_placed = True
        except checkout2.NotEnoughCreditError as e1:
            logger.exception("error while processing order.")
            msg = "Unable to place order. %s."%(e1)
            checkout_errors.append(msg)
            raise serializers.ValidationError({'error':msg})
            # return render(request, 'checkout/error.html', locals())

        except NoStockError as e2:
            logger.exception("error while processing order.")
            msg = "Unable to place order. Product -%s does not have sufficient stock." % (e2,)
            checkout_errors.append(msg)
            raise serializers.ValidationError({'error':msg})
            # return render(request, 'checkout/error.html', locals())

        except Exception as e3:
            logger.exception("error while processing order.")
            msg = "Unexpected Error Occured. Unable to place order. %s."%(e3)
            checkout_errors.append(msg)
            raise serializers.ValidationError({'error':msg})
            # return render(request, 'checkout/error.html', locals())
        else:
            pass
        finally:
            pass

        # raise Exception("testing")

        cart_id = form_dict.get("cart_id")
        CartItem.objects.filter(cart_id=cart_id).delete()
        return OrderResponse(response=response, order_placed=order_placed, errors=checkout_errors)



@api_view(['POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,BasicAuthentication,SessionAuthentication))
def create_order(request):
    """
    create order

request-
POST /api/order/ HTTP/1.1
Host: 127.0.0.1:8000
Authorization: Token ac24c576c7ed06eff5e04699928ea4520b5cda2c
Content-Type: application/json
Cache-Control: no-cache
Postman-Token: dbe754be-7282-e3a2-2479-ab09e1db3580

{  
"email": "mallu@gmail.com",
  "phone": "1234567890",
  "gst_no": null,
  "shipping_name": "k",
  "shipping_address_1": "#8,2nd main,1st cross",
  "shipping_address_2": "jayanagar, asasd,",
  "shipping_city_name": "bangalore",
  "shipping_state": "KA",
  "shipping_country": "India",
  "shipping_zip": "560029",
  "billing_name": "k",
  "billing_address_1": "#8,2nd main,1st cross",
  "billing_address_2": "jayanagar, jayanagarasd,",
  "billing_city_name": "bangalore",
  "billing_state": "KA",
  "billing_country": "India",
  "billing_zip": "560029" ,

  "delivery_instructions" : "",

"delivery_option": -1,
"shipping_charges": 0,
"balance_payable_by_payment_method": 0,
"payment_method": "cod",
"availed_credit_amount": 0,

"cash_on_delivery_charges": 0,
"order_total": 0,
"avail_credit": false,

"coupon_code" : "",
"delivery_option":10,
"delivery_slot":24,
"payment_method":"net_banking",
"avail_credit":"False", 
"redeem_reward_points":"False",

"cart_id": "LO)@RJx@szI)SBfRokyNV4dlbKgLItL^NXPu38s3PT$!XLE(T)"

}

response-
{
    "orders": [
        {
            "order": {
                "id": 145,
                "created": "2017-02-18T07:39:32.420817Z",
                "modified": "2017-02-18T07:39:32.420930Z",
                "email": "hemanthkumarc@gmail.com",
                "phone": "1234567890",
                "shipping_name": "k",
                "shipping_address_1": "#8,2nd main,1st cross",
                "shipping_address_2": "balajinagar, s.g.palya,",
                "shipping_city": null,
                "shipping_city_name": "bangalore",
                "shipping_state_name": "Karnataka",
                "shipping_state": "http://127.0.0.1:8000/api/state/KA/",
                "shipping_country": "India",
                "shipping_zip": "560029",
                "billing_name": "k",
                "billing_address_1": "#8,2nd main,1st cross",
                "billing_address_2": "balajinagar, s.g.palya,",
                "billing_city": null,
                "billing_city_name": "bangalore",
                "billing_state_name": "Karnataka",
                "billing_state": "http://127.0.0.1:8000/api/state/KA/",
                "billing_country": "India",
                "billing_zip": "560029",
                "order_date": "2017-02-18T07:39:32.421198Z",
                "status": 1,
                "ip_address": "127.0.0.1",
                "user": 4,
                "transaction_id": "63352b74-f5ad-11e6-b816-645a047a3e6b",
                "vendor": "http://127.0.0.1:8000/api/vendor/2/",
                "vendor_title": "v2",
                "vendor_state_id": "http://127.0.0.1:8000/api/state/KA/",
                "payment_method": "cod",
                "delivery_instructions": "",
                "cash_on_delivery_percent": "5.00",
                "cash_on_delivery_charges": "50.00",
                "shipping_charges_slab_from_gms": 101,
                "shipping_charges_slab_to_gms": 1000,
                "shipping_charges": "200.00",
                "delivery_option": null,
                "delivery_option_title": null,
                "delivery_option_percent": "0.00",
                "delivery_option_charges": "0.00",
                "avail_credit": false,
                "availed_credit_amount": "0.00",
                "entry_tax": null,
                "entry_tax_title": null,
                "entry_tax_percent": "0.00",
                "entry_tax_amount": "0.00",
                "balance_payable_by_payment_method": "570.00",
                "order_total": "570.00",
                "comments": null,
                "airway_bill_no": null,
                "is_payment_done": false,
                "mihpayid": null,
                "payment_gateway_mode": null,
                "payment_gateway_status": null,
                "payment_gateway_type": null,
                "bank_ref_num": null,
                "payu_money_id": null,
                "error_code": null,
                "error_message": null,
                "coupon_code": null,
                "coupon": null,
                "coupon_discount_percent": "0.00",
                "coupon_discount_amount": "0.00",
                "coupon_discount_type": null,
                "coupon_applicable_total": "0.00",
                "order_items": [
                    {
                        "id": 147,
                        "created": "2017-02-18T07:39:32.486626Z",
                        "modified": "2017-02-18T07:39:32.486890Z",
                        "title": "product 6",
                        "vendor_product": "http://127.0.0.1:8000/api/vendorproduct/203/",
                        "quantity": 1,
                        "price_excl_tax": "400.00",
                        "discount_percent": "20.00",
                        "discounted_price": "320.00",
                        "order": "http://127.0.0.1:8000/api/order/145/",
                        "tax_class": null,
                        "tax_class_title": null,
                        "tax_class_percent": "0.00",
                        "weight_in_grams": 200,
                        "tax_amount": "0.00",
                        "item_total": "320.00",
                        "universal_product_sku": "",
                        "vendor_sku": null
                    }
                ]
            }
        }
    ]
}
    """
  
    serializer = CreateOrderSerializer(data=request.data, context={'request': request, })

    try:
        instance = None
        if serializer.is_valid(raise_exception=True):
            with transaction.atomic():
                instance = serializer.save()

            orders = []
            payment_method = instance.get_payment_method()
            transaction_id = instance.get_tx_id()
            for o in instance.get_response():

                order = get_object_or_404(Order, pk=o.get('order_number', ''))

                serializer = OrderSerializer(order, context={'request': request, })
                payment_method = order.payment_method
                transaction_id = order.transaction_id
                # if order.payment_method == 'cod':
                orders.append({'order': serializer.data, })

            message = None
            is_payment_done = False
            print(payment_method,'payment_method')
            print(transaction_id,'transaction_id')
            if payment_method == 'cod':
                send_sms_response_for_orders(request, "success", [instance.get_response_order()])
                checkout2.send_order_notification(request, instance.get_response())
                message = "Thank you! Your Order has been placed successfully."
                is_payment_done = True
            else:
                message = "Thank you! Your Order has been placed successfully. Waiting For payment"
                is_payment_done = False

            return Response({'orders': orders,'is_payment_done':is_payment_done,'payment_method':payment_method,'message':message,'transaction_id':transaction_id, 'errors': instance.errors, 'order_placed': instance.order_placed}, status=status.HTTP_201_CREATED)
    except Exception as e:
        import traceback
        traceback.print_exc()
        logger.exception("unexpected error!")
        raise e
        # print serializer.errors

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
def get_order(request, pk):
    try:
        order = get_object_or_404(Order, pk=pk)
        serializer = OrderSerializer(order, context={'request': request, })
        return Response(serializer.data)
    except Exception as e:
        import traceback
        traceback.print_exc()
        logger.exception("unexpected error!")
        raise e


class ValidateShippingBillingInfoSerializer(serializers.ModelSerializer):

    """docstring for ValidateShippingBillingInfoSerializer

    {

        "email": "hemanthkumarc@gmail.com",
        "phone": "1234567890",

        "shipping_name": "k",
        "shipping_address_1": "#8, 2nd main, 1st cross,balaji nagar, s.g.palya",
        "shipping_address_2": "",
        "shipping_city_name": "bangalore",
        "shipping_state": "KA",
        "shipping_country": "India",
        "shipping_zip": "560029",

        "billing_name": "k",
        "billing_address_1": "#8, 2nd main, 1st cross,balaji nagar, s.g.palya",
        "billing_address_2": "",
        "billing_city_name": "bangalore",
        "billing_state": "KA",
        "billing_country": "India",
        "billing_zip": "560029" ,

        "billing_info_same_as_shipping_info" : false

    }

    """

    billing_info_same_as_shipping_info = serializers.BooleanField(
        default=False)

    class Meta:
        model = Order

        fields = (
            'email',
            'phone',

            'shipping_name',
            'shipping_address_1',
            'shipping_address_2',
            'shipping_city_name',
            'shipping_state',
            'shipping_country',
            'shipping_zip',

            'billing_name',
            'billing_address_1',
            'billing_address_2',
            'billing_city_name',
            'billing_state',
            'billing_country',
            'billing_zip',

            'billing_info_same_as_shipping_info'

        )

    def __init__(self, *args, **kwargs):

        self.fields['email'].required = True
        self.fields['phone'].required = True

        self.fields['shipping_name'].required = True
        self.fields['shipping_address_1'].required = True
        self.fields['shipping_address_2'].required = False
        self.fields['shipping_city_name'].required = True
        self.fields['shipping_state'].required = True
        self.fields['shipping_country'].required = True
        self.fields['shipping_zip'].required = True

        self.fields['shipping_country'].allow_blank = True

        # print self.fields['billing_info_same_as_shipping_info']

        context = kwargs.get('context', None)

        assert context
        request = context.get('request', None)

        assert request

        if request.data.get('billing_info_same_as_shipping_info', False):

            self.fields['billing_name'].required = True
            self.fields['billing_address_1'].required = False
            self.fields['billing_address_2'].required = False
            self.fields['billing_city_name'].required = False
            self.fields['billing_state'].required = False
            self.fields['billing_country'].required = False
            self.fields['billing_zip'].required = False

            self.fields['billing_country'].allow_blank = True
        else:
            self.fields['billing_name'].required = True
            self.fields['billing_address_1'].required = True
            self.fields['billing_address_2'].required = False
            self.fields['billing_city_name'].required = True
            self.fields['billing_state'].required = True
            self.fields['billing_country'].required = True
            self.fields['billing_zip'].required = True

            self.fields['billing_country'].allow_blank = True

        super(ValidateShippingBillingInfoSerializer,
              self).__init__(*args, **kwargs)

    def validate_email(self, value):
        # print self.__dict__

        # check for email format
        if not value:
            raise serializers.ValidationError('This field may not be blank.')

        return value

    # def clean_phone(self):
    #     phone = self.cleaned_data['phone']
    #     stripped_phone = strip_non_numbers(phone)
    #     if len(stripped_phone) < 10:
    #         raise forms.ValidationError('Enter a valid phone number with area code.(e.g 555-555-5555)')
    #     return self.cleaned_data['phone']

    def validate_phone(self, value):

        # check for phone format
        if not value:
            raise serializers.ValidationError('This field may not be blank.')

        stripped_phone = strip_non_numbers(value)
        if len(stripped_phone) < 10:
            raise serializers.ValidationError(
                'Enter a valid phone number with area code.(e.g 555-555-5555)')

        return value

    def validate_shipping_name(self, value):

        if not value:
            raise serializers.ValidationError('This field may not be blank.')

        return value

    def validate_shipping_address_1(self, value):

        if not value:
            raise serializers.ValidationError('This field may not be blank.')

        return value

    # def validate_shipping_address_2(self, value):

    #     if not value:
    #         raise serializers.ValidationError('This field may not be blank.')

    #     return value

    def validate_shipping_city_name(self, value):

        if not value:
            raise serializers.ValidationError('This field may not be blank.')

        return value

    def validate_shipping_state(self, value):

        if not value:
            raise serializers.ValidationError('This field may not be blank.')

        return value

    # def validate_shipping_country(self, value):

    #     if not value:
    #         raise serializers.ValidationError('This field may not be blank.')

    #     return value

    def validate_shipping_zip(self, value):

        if not value:
            raise serializers.ValidationError('This field may not be blank.')

        return value

    def validate_billing_name(self, value):

        if not value:
            raise serializers.ValidationError('This field may not be blank.')

        return value

    def validate_billing_address_1(self, value):

        billing_info_same_as_shipping_info = self.initial_data.get(
            'billing_info_same_as_shipping_info')
        if not billing_info_same_as_shipping_info:

            if not value:
                raise serializers.ValidationError(
                    'This field may not be blank.')

        return value

    # def validate_billing_address_2(self, value):

    #     if not value:
    #         raise serializers.ValidationError('This field may not be blank.')

    #     return value

    def validate_billing_city_name(self, value):
        billing_info_same_as_shipping_info = self.initial_data.get(
            'billing_info_same_as_shipping_info')

        if not billing_info_same_as_shipping_info:

            if not value:
                raise serializers.ValidationError(
                    'This field may not be blank.')

        return value

    def validate_billing_state(self, value):

        billing_info_same_as_shipping_info = self.initial_data.get(
            'billing_info_same_as_shipping_info')

        if not billing_info_same_as_shipping_info:

            if not value:
                raise serializers.ValidationError(
                    'This field may not be blank.')

        return value

    # def validate_billing_country(self, value):
    #     billing_info_same_as_shipping_info = self.initial_data.get('billing_info_same_as_shipping_info')

    #     if not billing_info_same_as_shipping_info:

    #         if not value:
    #             raise serializers.ValidationError('This field may not be blank.')

    #     return value

    def validate_billing_zip(self, value):
        billing_info_same_as_shipping_info = self.initial_data.get(
            'billing_info_same_as_shipping_info')

        if not billing_info_same_as_shipping_info:

            if not value:
                raise serializers.ValidationError(
                    'This field may not be blank.')

        return value


@api_view(['POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def validate_shipping_billing_info(request):
    """
    /api/checkout/validate_shipping_billing_info/
    """

    serializer = ValidateShippingBillingInfoSerializer(
        data=request.data, context={'request': request, })
    if serializer.is_valid(raise_exception=True):
        # serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class RetrieveShippingChargesSerializer(serializers.Serializer):
    """docstring for RetrieveShippingChargesSerializer"""

    cart_id = serializers.CharField(required=True)

    delivery_option = serializers.IntegerField(required=False)

    shipping_state = serializers.CharField(required=True)

    # coupon_code=serializers.CharField(required=False)

    # def __init__(self, arg):
    #     super(RetrieveShippingChargesSerializer, self).__init__()
    #     self.arg = arg

    def validate_cart_id(self, value):
        # check if cart exists *****

        if not value:
            raise serializers.ValidationError('This field may not be blank.')

        qs = CartItem.objects.filter(cart_id=value)
        if not qs:
            raise serializers.ValidationError('This cart_id is invalid.')

        return value

    def validate_delivery_option(self, value):

        if value:
            # standard delivery ***
            if value == -1:
                return value

            try:
                get_object_or_404(DeliveryOption, pk=value)
            except DeliveryOption.DoesNotExist:
                raise serializers.ValidationError(
                    'This delivery option does not exist.')
            else:
                pass
            finally:
                pass

        return value

    def validate_shipping_state(self, value):

        if not value:
            raise serializers.ValidationError('This field may not be blank.')

        try:
            get_object_or_404(StateProvince, iso_code=value.upper())
        except StateProvince.DoesNotExist:
            raise serializers.ValidationError(
                'This stateprovince does not exist.')
        else:
            pass
        finally:
            pass

        return value

    # def validate_coupon_code(self, value):
    #     if value:
    #         try:
    #             get_object_or_404(Coupon, coupon_code = value.upper())
    #         except Coupon.DoesNotExist:
    #             raise serializers.ValidationError('This coupon is invalid.')
    #         else:
    #             pass
    #         finally:
    #             pass

    def create(self, validated_data):

        shipping_charges = decimal.Decimal(0)

        cart_id = validated_data.get('cart_id', None)
        delivery_option = validated_data.get('delivery_option',  None)

        if delivery_option == -1:
            delivery_option = None

        coupon_code = validated_data.get('coupon_code',  None)
        shipping_state = validated_data.get('shipping_state',  None)

        carts = cart2.get_carts_for_checkout(self.context.get('request', None), delivery_option_id=delivery_option,
                                             cart_id=cart_id, coupon_code=coupon_code, shipping_state=shipping_state)

        data = {}
        data['shipping_charges'] = str(carts.total_shipping_charges)

        return data


class ValidateOrderInfoSerializer(serializers.Serializer):
    """docstring for ValidateOrderInfoSerializer"""

    cart_id = serializers.CharField(required=True)

    delivery_option = serializers.IntegerField(required=False)

    delivery_choice = serializers.IntegerField(required=False)

    delivery_slot = serializers.IntegerField(required=False)

    shipping_state = serializers.CharField(required=True)
    # shipping_address = serializers.CharField(required=False,allow_blank=True,allow_null=True)

    coupon_code = serializers.CharField(required=False)

    payment_method = serializers.CharField(required=True)


    # def __init__(self, arg):
    #     super(RetrieveShippingChargesSerializer, self).__init__()
    #     self.arg = arg

    def validate_cart_id(self, value):
        # check if cart exists *****

        if not value:
            raise serializers.ValidationError('This field may not be blank.')

        qs = CartItem.objects.filter(cart_id=value)
        if not qs:
            raise serializers.ValidationError('This cart_id is invalid.')

        return value

    def validate_delivery_option(self, value):

        if value:

            try:
                get_object_or_404(ServiceCode, pk=value)
            except ServiceCode.DoesNotExist:
                raise serializers.ValidationError(
                    'This delivery option does not exist.')

        return value

    def validate_delivery_choice(self, value):

        if value:

            try:
                get_object_or_404(DelChoiceSvcCodeMap, pk=value)
            except DelChoiceSvcCodeMap.DoesNotExist:
                raise serializers.ValidationError(
                    'This delivery choice does not exist.')

        return value

    def validate_delivery_slot(self, value):

        if value:
                try:
                    get_object_or_404(SvcCodeDelSlotMap, pk=value)
                except SvcCodeDelSlotMap.DoesNotExist:
                    raise serializers.ValidationError(
                        'This delivery slot does not exist.')

        return value

    def validate_shipping_state(self, value):

        if value:
            try:
                get_object_or_404(StateProvince, iso_code=value.upper())
            except StateProvince.DoesNotExist:
                raise serializers.ValidationError(
                    'This stateprovince does not exist.')

        return value

    # def validate_coupon_code(self, value):
    #     if value:
    #         try:
    #             get_object_or_404(Coupon, coupon_code = value.upper())
    #         except Coupon.DoesNotExist:
    #             raise serializers.ValidationError('This coupon is invalid.')
    #         else:
    #             pass
    #         finally:
    #             pass

    # validate payment method *********
  
    def create(self, validated_data):
        shipping_charges = decimal.Decimal(0)

        cart_id = validated_data.get('cart_id', None)
        del_option = validated_data.get('delivery_option',  None)
        del_choice = validated_data.get('delivery_choice',  None)
        del_slot = validated_data.get('delivery_slot',  None)

        delivery_option = None
        delivery_args = {
                    'svc_code_id':del_option,
                    'del_choice_id':del_choice,
                    'del_slot_id':del_slot,
                }

        # if delivery_option == -1 or delivery_option == -2:
        # delivery_option = None

        coupon_code = validated_data.get('coupon_code',  None)
        shipping_state = validated_data.get('shipping_state',  None)
        payment_method = validated_data.get('payment_method',  None)
        # credit functionality is not supported in mobile app **********
        avail_credit = False

        if settings.ECOMM_COUNTRY == "UK":
            carts = cart2.get_carts_for_checkout(self.context.get('request', None), delivery_option_id=delivery_option,
                                             cart_id=cart_id, coupon_code=coupon_code, shipping_state=None, payment_method=payment_method,
                                             avail_credit=avail_credit, delivery_args=delivery_args)
        else:
            carts = cart2.get_carts_for_checkout(self.context.get('request', None), delivery_option_id=delivery_option,
                                                         cart_id=cart_id, coupon_code=coupon_code, shipping_state=shipping_state, payment_method=payment_method,
                                                         avail_credit=avail_credit, delivery_args=delivery_args)

        data = {}
        del_option
        del_choice
        del_slot
        data['delivery_option_id']=del_option
        data['delivery_choice_id']=del_choice
        data['delivery_slot_id']=del_slot
        data['shipping_charges'] = str(carts.total_shipping_charges)
        # data['availed_credit_amount'] = str(carts.total_availed_credit_amount)
        data['cash_on_delivery_charges'] = str(
            carts.total_cash_on_delivery_charges)
        data['coupon_discount_amount'] = str(
            carts.total_coupon_discount_amount)

        data['balance_payable_by_payment_method'] = str(
            carts.total_balance_payable)
        data['total'] = str(carts.total)

        tax_amount = decimal.Decimal(0)
        for cart in carts.vendor_carts:
            for cart_item in cart.cart_items:
                tax_amount += cart_item.get_tax_amount()

        data['tax_amount'] = str(tax_amount)
        total_save_amount = 0
        # print("came here")
        cart_item_qs = carts.cart_items
        for cart_item in cart_item_qs:
            if cart_item.vendor_product.discount_percent > 0:
                total_save_amount += (cart_item.vendor_product.price_incl_tax - cart_item.vendor_product.get_discounted_price_incl_tax())*cart_item.quantity
        # return total_save_amount
        data['total_save_amount'] = total_save_amount


        # print(data)
        # tax_amount_splits = cart_item.get_tax_amount_split()
        # tmp = []
        # tmp_dict = {}
        # for tax_class, tax_amount in tax_amount_splits:
        #     tmp.append( {'tax_class_title' : tax_class.title , 'tax_percent' : str(tax_class.tax_percent) , 'tax_amount': str(tax_amount)})
        # data['tax_amount_split'] = tmp

        # total(self):
        # total_cash_on_delivery_charges(self):
        # total_shipping_charges(self):
        # total_coupon_discount_amount(self):
        # total_availed_credit_amount(self):
        # total_balance_payable(self):
        # can_avail_credit(self):

        return data


class UserAddressSerializer(serializers.ModelSerializer):
    state_title = serializers.SerializerMethodField()

    class Meta:
        model = UserAddress
        fields = (
            'id',
            'user_name',
            'address_type',
            'name',
            'phone_no',
            'address_1',
            'address_2',
            'state',
            'state_title',
            'city',
            'country',
            'pincode',
            'set_default_address',
        )

    def get_state_title(self, obj):
        if obj.state:
            return obj.state.name

    def validate_address_type(self, value):

        if not value:
            raise serializers.ValidationError('This field may not be blank.')

        return value

    def validate_state(self, value):

        if not value:
            raise serializers.ValidationError('This field may not be blank.')

        return value

    def validate_city(self, value):

        if not value:
            raise serializers.ValidationError('This field may not be blank.')

        return value

    def validate_country(self, value):

        if not value:
            raise serializers.ValidationError('This field may not be blank.')

        return value

    def validate_pincode(self, value):

        if not value:
            raise serializers.ValidationError('This field may not be blank.')

        return value

    def validate_name(self, value):

        if not value:
            raise serializers.ValidationError('This field may not be blank.')

        return value

    def validate_phone_no(self, value):

        if not value:
            raise serializers.ValidationError('This field may not be blank.')

        stripped_phone = strip_non_numbers(value)
        if len(stripped_phone) < 10:
            raise serializers.ValidationError(
                'Enter a valid phone number with area code.(e.g 555-555-5555)')
        if len(stripped_phone) > 10:
            raise serializers.ValidationError(
                'Enter a valid phone number with area code.(e.g 555-555-5555)')

        return value

    def validate_address_1(self, value):

        if not value:
            raise serializers.ValidationError('This field may not be blank.')

        return value

    def create(self, validated_data):
        set_default_address = validated_data.get('set_default_address')
        user_name = validated_data.get('user_name')
        address_type = validated_data.get('address_type')
        if set_default_address:
            useraddress_update = UserAddress.objects.filter(
                    user_name=user_name, set_default_address=True, address_type=address_type).update(set_default_address=False)
                
            # validated_data['set_default_address'] = set_default_address
            # print(validated_data,'kddddddddd--------------')
            useraddress = UserAddress.objects.create(**validated_data)
        else:
            useraddress = UserAddress.objects.create(**validated_data)

        return useraddress

    def update(self, instance, validated_data):
        set_default_address = validated_data.get('set_default_address')
        user_name = validated_data.get('user_name')
        address_type = validated_data.get('address_type')
        if set_default_address:
            try:
                user_address_ins = UserAddress.objects.get(
                    user_name=user_name, set_default_address=True, address_type=address_type)
                user_address_ins.set_default_address = False
                user_address_ins.save()
            except Exception as e:
                pass
            validated_data['set_default_address'] = set_default_address
            address = UserAddress.objects.filter(id=instance.id).update(**validated_data)
        else:
            address = UserAddress.objects.filter(id=instance.id).update(**validated_data)

        return instance




class NewUserAddressSerializer(serializers.ModelSerializer):

    class Meta:
        model = UserAddress
        fields = (
            'id',
            'user_name',
            'address_type',
            'name',
            'phone_no',
            'address_1',
            'address_2',
            'city',
            'country',
            'pincode',
            'set_default_address',
        )



    def validate_address_type(self, value):
        if settings.ECOMM_COUNTRY == "UK":

            if not value:
                raise serializers.ValidationError('This field may not be blank.')

        return value

    def validate_city(self, value):
        if settings.ECOMM_COUNTRY == "UK":

            if not value:
                raise serializers.ValidationError('This field may not be blank.')

        return value

    def validate_country(self, value):
        if settings.ECOMM_COUNTRY == "UK":

            if not value:
                raise serializers.ValidationError('This field may not be blank.')

        return value

    def validate_pincode(self, value):
        if settings.ECOMM_COUNTRY == "UK":
            if not value:
                raise serializers.ValidationError('This field may not be blank.')

        return value

    def validate_name(self, value):

        if not value:
            raise serializers.ValidationError('This field may not be blank.')

        return value

    def validate_phone_no(self, value):

        if not value:
            raise serializers.ValidationError('This field may not be blank.')

        stripped_phone = strip_non_numbers(value)
        if len(stripped_phone) < 10:
            raise serializers.ValidationError(
                'Enter a valid phone number with area code.(e.g 555-555-5555)')
        if len(stripped_phone) > 10:
            raise serializers.ValidationError(
                'Enter a valid phone number with area code.(e.g 555-555-5555)')

        return value

    def validate_address_1(self, value):

        if not value:
            raise serializers.ValidationError('This field may not be blank.')

        return value

    def create(self, validated_data):
        # print(validated_data,'kddddddddd')
        set_default_address = validated_data.get('set_default_address')
        user_name = validated_data.get('user_name')
        address_type = validated_data.get('address_type')
        if set_default_address:
            useraddress_update = UserAddress.objects.filter(
                    user_name=user_name, set_default_address=True, address_type=address_type).update(set_default_address=False)
                
            # validated_data['set_default_address'] = set_default_address
            # address = UserAddress.objects.filter(id=instance.id).update(**validated_data)
            useraddress = UserAddress.objects.create(**validated_data)
        else:
            useraddress = UserAddress.objects.create(**validated_data)
            
        return useraddress
       

    def update(self, instance, validated_data):
        set_default_address = validated_data.get('set_default_address')
        user_name = validated_data.get('user_name')
        address_type = validated_data.get('address_type')
        if set_default_address:
            try:
                user_address_ins = UserAddress.objects.get(
                    user_name=user_name, set_default_address=True, address_type=address_type)
                user_address_ins.set_default_address = False
                user_address_ins.save()
            except Exception as e:
                pass
            validated_data['set_default_address'] = set_default_address
            address = UserAddress.objects.filter(id=instance.id).update(**validated_data)
        else:
            address = UserAddress.objects.filter(id=instance.id).update(**validated_data)

        return instance



class ServPointSerializer(serializers.ModelSerializer):
    """docstring for ServPointSerializer"""
    class Meta:
        model = ServPoint
        fields = '__all__'




@api_view(['GET', 'POST'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,BasicAuthentication,SessionAuthentication))
def get_checkout_info(request,cart_id):
    """input ---if coupon
    {
    "shipping_state":"KA",
    "payment_method":"cod",
    "delivery_option":1,
    "coupon_code":"YLKF0Q",
    "delivery_choice":2
     }

    if not coupon code---
    
    {
    "shipping_state":"KA",
    "payment_method":"cod",
    "delivery_option":1,
    "delivery_choice":2
     }

    """
   
    try:
        user = request.user
       
        try:
            cart_items = CartItem.objects.filter(cart_id=cart_id)
           
        except Exception as e:
            return Response({"error":"Cart item does not exist."})

        # user_profile = UserProfile.objects.get(user=user)
        payment_methods = checkout.get_payment_methods()
        # if cart:
        #     cart_id = cart.first().cart_id

        payment_list = []
        for payment in payment_methods:
            data = ObjDict()
            data.name = payment[1]
            data.value = payment[0]
            payment_list.append(data)
        choices = []
        if settings.USE_SVC_CODE:
            del_options = ServiceCode.objects.all().order_by('disp_ord')

            serv_point = ServPoint.objects.filter(is_active=True)
            serv_point_list = ServPointSerializer(serv_point,many=True)
            # del_options=[]
            
            svc_del_slot_dict = collections.defaultdict(list)
            svc_del_slot_qs = SvcCodeDelSlotMap.objects.all()
            for svc_del_slot in svc_del_slot_qs:
                svc_del_slot_dict[svc_del_slot.svc_code_id].append(svc_del_slot)

            svc_del_choice_dict = collections.defaultdict(list)
            svc_del_choice_qs = DelChoiceSvcCodeMap.objects.all()
            for svc_del_choice in svc_del_choice_qs:
                svc_del_choice_dict[svc_del_choice.svc_code_id].append(svc_del_choice)

            # for opt in options:
            #     del_options.append((opt.id, opt.title))

            # options = checkout.get_delivery_options()
            for del_opt in del_options:
                data = ObjDict()
                data.id = del_opt.id
                data.name = del_opt.title
                data.del_choices = []
                data.del_slots = []
                if del_opt.id in svc_del_choice_dict.keys():
                    svc_del_choices = svc_del_choice_dict[del_opt.id]
                    for svc_del_choice in svc_del_choices:
                        choice_data = ObjDict()
                        choice_data.id = svc_del_choice.id
                        choice_data.name = svc_del_choice.del_choice.title
                        data.del_choices.append(choice_data)
                if del_opt.id in svc_del_slot_dict.keys():
                    servicecode_instance = del_opt
                    svc_del_slots = svc_del_slot_dict[del_opt.id]
                    today_date = datetime.today()
                    current_time = today_date.time()
                    current_time_plus_two = today_date + timedelta(hours=2)
                    today_weekday = today_date.weekday()
                    if servicecode_instance.is_sat:
                        if today_weekday == 5:
                            next_date = today_date + timedelta(days=2)
                        else:
                            next_date = today_date + timedelta(days=1)

                    elif servicecode_instance.is_sunday:

                        if today_weekday == 4:
                            next_date = today_date + timedelta(days=2)
                        else:
                            next_date = today_date + timedelta(days=1)
                    else:
                        if today_weekday == 4:
                            next_date = today_date + timedelta(days=3)
                        elif today_weekday == 5:
                            next_date = today_date + timedelta(days=2)
                        else:
                            next_date = today_date + timedelta(days=1)
                    del_slots_options =[]
                    for svc_del_slot in svc_del_slots:
                        if current_time_plus_two.time() < svc_del_slot.del_slot.from_time:
                            del_slots_options.append(svc_del_slot)
                    del_slot_choices = []
                    for del_slot_opt in del_slots_options:
                        curr_date_slot = "%s - %s" %(del_slot_opt.del_slot.title, str(today_date.date()))
                        # 1 means today
                        curr_date_slot_id = "1-%s" %(del_slot_opt.id)
                        del_slot_choices.append((curr_date_slot_id, curr_date_slot))

                    for svc_del_slot in svc_del_slots:
                        # 2 means tomorrow
                        next_date_slot_id = "2-%s" %(svc_del_slot.id)

                        next_date_slot = "%s - %s" %(svc_del_slot.del_slot.title, str(next_date.date()) )
                        del_slot_choices.append((next_date_slot_id, next_date_slot))
                    for del_slot_choice in del_slot_choices:
                        slot_data = ObjDict()
                        slot_data.id = del_slot_choice[0]
                        slot_data.name = del_slot_choice[1]
                        data.del_slots.append(slot_data)
                choices.append(data)
        else:
            del_options = DeliveryOption.objects.all()
            for del_opt in del_options:

                data = ObjDict()
                data.id = del_opt.id
                data.name = del_opt.title
                choices.append(data)

        state_qs = StateProvince.objects.all()
        state_list = [{"iso_code":state.iso_code,"name":state.name} for state in state_qs]

        vendor_qs = Vendor.objects.filter(status='approved')
        vendor_dict = {str(v.id): v for v in vendor_qs}
        cart_items = cart2.get_cart_items_by_cartid(cart_id)
        # cart_items= CartItem.objects.prefetch_related('vendor_product__vendor').select_related('vendor_product__product').filter(cart_id= cart_id)
        serializer = CartItemSerializer(cart_items, many=True, context={'request': request, })
        vendor_carts = cart2.group_cart_by_vendor(cart_items, vendor_dict)
        
        if request.method == "GET":
            if request.user.is_authenticated:
                user_addressess = UserAddress.objects.filter(user_name__user=user).order_by('-address_type')
            else:
                user_addressess = []
            serializer_addr = UserAddressSerializer(user_addressess, many=True, context={'request': request, })
            # no credit *******
            avail_credit = False
            carts = cart2.get_carts_for_checkout(request, delivery_option_id=None, cart_id=cart_id, coupon_code=None, shipping_state=None, payment_method=None, avail_credit=avail_credit)

            tax_amount = decimal.Decimal(0)
            for cart in carts.vendor_carts:
                for cart_item in cart.cart_items:
                    tax_amount += cart_item.get_tax_amount()

            cart_info = {}

            cart_total = decimal.Decimal(0)
            coupon_discount = decimal.Decimal(0)
            shipping_charges = decimal.Decimal(0)
            subtotal = decimal.Decimal(0)

            for v_cart in vendor_carts:
                subtotal += v_cart.subtotal
                cart_total += v_cart.total
                coupon_discount += v_cart.coupon_discount_amount
                shipping_charges += v_cart.shipping_charges

            cart_info["phone"] = None
            cart_info["email"] = None
            cart_info['gst_no'] = None
            if request.user.is_authenticated:
                user_profile = profile.retrieve(request)
                user_profile = model_to_dict(user_profile)
                cart_info["phone"] = user_profile['phone']
                cart_info["email"] = user_profile['email']
                cart_info['gst_no'] = user_profile['gst_no']
            cart_info["cart_id"] = cart_id
            cart_info["total_tax"] = tax_amount
            cart_info['subtotal'] = subtotal
            cart_info['coupon_discount'] = coupon_discount
            cart_info['shipping_charges'] = shipping_charges
            cart_info['cart_total'] = cart_total
            cart_info["address"] = serializer_addr.data
            cart_info["cart_items"] = serializer.data
            cart_info["state_qs"] = state_list
            cart_info["payment_methods"] = payment_list
            cart_info["delivery_options"] = choices
            if settings.USE_SVC_CODE:
                cart_info["serv_point_list"] = serv_point_list.data

            return Response(cart_info)

        if request.method =="POST":
            data_dict = request.data.copy()
            data_dict.update({'cart_id': cart_id})
            coupon_code = request.data.get('coupon_code',None)
            if coupon_code:
                coupon_serializer = CouponSerializer(
                    data={'coupon_code': coupon_code, }, user=user, request=request, vendor_carts=vendor_carts)
                if coupon_serializer.is_valid(raise_exception=True):
                    try:
                        coupon = Coupon.objects.get(coupon_code=coupon_code)
                        vendor_carts = cart2.group_cart_by_vendor(cart_items, vendor_dict, coupon)
                    except Coupon.DoesNotExist:
                        # print "coupon_code does not exist-%s" % coupon_code
                        pass
                else:
                    return Response(coupon_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

            serializer = ValidateOrderInfoSerializer(data=data_dict, context={'request': request, })
            if serializer.is_valid(raise_exception=True):
                data = serializer.save()
                return Response(data, status=status.HTTP_201_CREATED)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        import traceback
        traceback.print_exc()
        logger.exception("unexpected error!")
        raise e


# @api_view(['POST'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
# def get_order_total(request):
#     """
#     /api/checkout/get_order_total/<cart_id>/
#     """
#     # {
#     # "shipping_state":"KA",
#     # "payment_method":"cod",
#     # "coupon_code":"6X7H6E"
#     #  }
#     # def get_cash_on_delivery_charges(request):

#     #     postdata = request.POST.copy()
#     #     delivery_option= postdata.get('delivery_option', None)
#     #     shipping_state= postdata.get('shipping_state', None)
#     #     payment_method= postdata.get('payment_method', None)
#     #     avail_credit= postdata.get('avail_credit', None)
#     #     coupon_code= postdata.get('coupon_code', None)

#     #     if avail_credit and avail_credit == "on" :
#     #         avail_credit = True
#     #     else:
#     #         avail_credit =False

#     #     # print delivery_option
#     #     carts = cart2.get_carts_for_checkout(request, shipping_state=shipping_state, \
#     #         delivery_option_id=delivery_option, avail_credit =avail_credit, payment_method=payment_method, \
#     #         coupon_code = coupon_code)

#     #     data = {}
#     #     # data['shipping_charges'] = str(carts.total_shipping_charges)
#     #     data['availed_credit_amount'] = str(carts.total_availed_credit_amount)
#     #     data['balance_payable_by_payment_method'] = str(carts.total_balance_payable)
#     #     data['cash_on_delivery_charges'] = str(carts.total_cash_on_delivery_charges)

#     #     data['total'] = str(carts.total)
#     #     data['success'] = True
#     #     response = simplejson.dumps(data)

#     #     return HttpResponse(response)

#     user = request.user
#     cart=CartItem.objects.filter(user=user)
#     cart_id = None
#     if cart:
#         cart_id = cart.first().cart_id
#     data_dict = request.data.copy()
#     data_dict.update({'cart_id': cart_id})

#     coupon_code = request.data.get('coupon_code', None)
#     if coupon_code:
#         vendor_qs = Vendor.objects.filter(status='approved')
#         vendor_dict = dict([(str(v.id), v) for v in vendor_qs])

#         cart_items = cart2.get_cart_items_by_cartid(cart_id)
#         vendor_carts = cart2.group_cart_by_vendor(cart_items, vendor_dict)
#         # cart_total = cart2.get_vendor_carts_total(vendor_carts)

#         serializer = CouponSerializer(
#             data={'coupon_code': coupon_code, }, user=request.user, request=request, vendor_carts=vendor_carts)

#         if not serializer.is_valid(raise_exception=True):
#             return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

#     serializer = ValidateOrderInfoSerializer(
#         data=data_dict, context={'request': request, })
#     if serializer.is_valid(raise_exception=True):
#         data = serializer.save()
#         return Response(data, status=status.HTTP_201_CREATED)
#     return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UpdateOrderPaymentStatusSerializer(serializers.Serializer):
    """docstring for UpdateOrderPaymentStatusSerializer"""
    # def __init__(self, arg):
    #     super(UpdateOrderPaymentStatusSerializer, self).__init__()
    #     self.arg = arg

    order_id = serializers.IntegerField(required=True)

    mode = serializers.CharField(required=True, allow_blank=True)
    pg_type = serializers.CharField(required=True, allow_blank=True)
    bank_ref_num = serializers.CharField(required=True, allow_blank=True)
    status = serializers.CharField(required=True)
    payumoneyid = serializers.CharField(required=True, allow_blank=True)
    mihpayid = serializers.CharField(required=True, allow_blank=True)
    error = serializers.CharField(required=True, allow_blank=True)
    error_message = serializers.CharField(required=True, allow_blank=True)

    txnid = serializers.CharField(required=True)

    # Variable    | Description
    # mode        | 'CC' for credit-card / ‘DC’ for Debit Card / 'NB' for net-banking     | String value. Limit 2 characters.
    # Status      | success/failure     | String value. Limit 7 characters
    # key     | Merchant key provided by PayUmoney     | Alphanumeric string value. Limit 5-9 characters
    # txnid       | Merchant transaction id     | String value. Limit 30 characters
    # error    | If transaction failed, then reason of failure | String value. Limit 4 characters
    # PG_TYPE    | Payment Gateway type used in the transaction. | String value. Limit 10 characters.
    # bank_ref_num    | Reference number for the payment gateway | String value. Limit 20 characters.
    # payumoneyId    | Unique payment ID. To be used as the reference number
    # and for mapping with the transaction id at your end. | String value.
    # Incremental value. Generally 8-9 characters

    def validate_order_id(self, value):

        try:
            get_object_or_404(Order, pk=value)
        except Exception as e:
            raise serializers.ValidationError("This order_id is invalid.")

        return value

    def validate_txnid(self, value):

        qs = Order.objects.filter(transaction_id=value)
        if not qs:
            raise serializers.ValidationError("This txnid is invalid.")

        return value

    def validate_status(self, value):

        if value not in ['success', 'failure']:
            raise serializers.ValidationError("This status is invalid.")

        return value

    def validate_mode(self, value):

        if value:
            if value not in ['CC', 'DC', 'NB']:
                raise serializers.ValidationError("This mode is invalid.")

        return value

    def create(self, validated_data):
        request = self.context.get('request')

        # **************
        # update things of  interest from the response into the order ********
        # mode
        # pg_type
        # bank_ref_num
        # status
        # payumoneyid
        # mihpayid
        # error
        # error_Message
        #

        # transaction_id = None

        # get validated data ***********
        transaction_id = validated_data.get("txnid", None)

        mode = validated_data.get("mode", None)
        pg_type = validated_data.get("pg_type", None)
        bank_ref_num = validated_data.get("bank_ref_num", None)
        status = validated_data.get("status", None)
        payu_money_id = validated_data.get("payumoneyid", None)
        mihpayid = validated_data.get("mihpayid", None)
        error = validated_data.get("error", None)
        error_message = validated_data.get("error_message", None)

        order_id = validated_data.get("order_id", None)

        # update order *********
        checkout_order_list = []

        order = get_object_or_404(Order, pk=order_id)

        order.mihpayid = mihpayid
        order.payment_gateway_mode = mode
        order.payment_gateway_status = status
        order.payment_gateway_type = pg_type
        order.bank_ref_num = bank_ref_num
        order.payu_money_id = payu_money_id
        order.error_code = error
        order.error_message = error_message

        # create record of payment history
        if transaction_id:
            try:
                payu_instance = PayuMoneyPaymentHistory.objects.get(
                    transaction_id=transaction_id)
                if payu_instance:
                    payu_instance.orders.add(order)
                    payu_instance.save()
            except PayuMoneyPaymentHistory.DoesNotExist:
                # fields : bankcode, unmapped_status
                payu_instance = PayuMoneyPaymentHistory.objects.create(user=request.user, status=status, transaction_id=transaction_id, pg_type=pg_type, amount=order.balance_payable_by_payment_method, error=error, mode=mode,  mihpayid=mihpayid, payu_money_id=payu_money_id, error_message=error_message, bank_ref_num=bank_ref_num)
                payu_instance.orders.add(order)
                payu_instance.save()

        orders = [order]

        if status == "success" and error.lower() == "e000":
            order.is_payment_done = True

            # send out order notification ***********
            checkout_order_list.append({'order_number': order.id, })
            checkout2.send_order_notification(request, checkout_order_list)

            send_sms_response_for_orders(request, "success", orders)

        else:
            # need to log here
            order.status = Order.CANCELLED
            order.is_payment_done = False

            send_sms_response_for_orders(request, "failure", orders)
            send_sms_response_for_orders(request, "cancel", orders)

        order.save()

        return {'message': 'Order# %s Updated' % order_id}


@api_view(['POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def update_order_payment_status(request, order_id):
    """
    """

    # payumoney related fields update **********

    # "is_payment_done": false,
    # "mihpayid": null,
    # "payment_gateway_mode": null,
    # "payment_gateway_status": null,
    # "payment_gateway_type": null,
    # "bank_ref_num": null,
    # "payu_money_id": null,
    # "error_code": null,
    # "error_message": null,

    # when order is  placed, it will be in draft status
    # and once payment succeeds , status is updated to 'submitted'
    # else if payment fails, order status is updated to 'cancelled'

    # "status" = 1

    serializer = UpdateOrderPaymentStatusSerializer(
        data=request.data, context={'request': request, })
    if serializer.is_valid(raise_exception=True):
        data = serializer.save()
        return Response(data, status=status.HTTP_201_CREATED)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class DeliveryOptionInfoSerializer(serializers.Serializer):

    """
    serializer for DeliveryOption
    """
    id = serializers.IntegerField()
    title = serializers.CharField()


class DeliveryOptionInfo(object):
    """docstring for DeliveryOptionInfo"""

    def __init__(self, id, title):
        super(DeliveryOptionInfo, self).__init__()
        self.id = id
        self.title = title


@api_view(['GET'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def get_delivery_options(request):
    try:
        options = DeliveryOption.objects.all()

        choices = [DeliveryOptionInfo(id=-1, title="Standard Delivery"),DeliveryOptionInfo(id=-2, title="Click and Collect"),]
        for opt in options:
            choices.append(DeliveryOptionInfo(id=opt.id, title=opt.title))
        serializer = DeliveryOptionInfoSerializer(choices, many=True)
        return Response(serializer.data)
    except Exception as e:
        import traceback
        traceback.print_exc()
        logger.exception("unexpected error!")
        raise e


class PaymentMethodInfoSerializer(serializers.Serializer):
    id = serializers.CharField()
    title = serializers.CharField()


class PaymentMethodInfo(object):
    """docstring for PaymentMethodInfo"""

    def __init__(self, id, title):
        super(PaymentMethodInfo, self).__init__()
        self.id = id
        self.title = title


@api_view(['GET'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def get_payment_methods(request):
    try:
        methods = []
        for id, title in Order.PAYMENT_METHODS:
            methods.append(PaymentMethodInfo(id, title))

        serializer = PaymentMethodInfoSerializer(methods, many=True)
        return Response(serializer.data)
    except Exception as e:
        import traceback
        traceback.print_exc()
        logger.exception("unexpected error!")
        raise e


from checkout.models import OrderPayment,PaymentGateway,PaymentGatewayParam
from checkout.views import get_payment_gateway_credential
import json

def get_pg_credential(request,pg_method,vendor_id=None):
    if vendor_id:
        credentials= get_payment_gateway_credential(request,pg_method,vendor_id)
    else:
        credentials= get_payment_gateway_credential(request,pg_method)

    client_id =credentials.get('client_id',None)
    currency =credentials.get('currency',None)
    if client_id and currency:
        sdk= "https://www.paypal.com/sdk/js?client-id={0}&currency={1}&intent=authorize&commit=false".format(client_id,currency)
        credentials.update({"sdk_url":sdk})

    return credentials

@api_view(['GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
def get_payment_credential(request,pg_method):
    # pg_method = OrderPayment.PAYPAL

    try:
        credentials= get_pg_credential(request,pg_method)
        return Response(credentials)
    except Exception as e:
        import traceback
        traceback.print_exc()
        logger.exception("unexpected error!")
        raise e

@api_view(['GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
def get_vendor_payment_credential(request,pg_method,vendor_id):
    
    try:
        credentials= get_pg_credential(request,pg_method,vendor_id)
        return Response(credentials)
    except Exception as e:
        import traceback
        traceback.print_exc()
        logger.exception("unexpected error!")
        raise e



class CheckoutInfoSerializer(serializers.Serializer):

    email = serializers.EmailField(max_length=50, required=True)
    phone = serializers.CharField(max_length=20, required=True)
    gst_no = serializers.CharField(max_length=50, required=True)

    def validate_email(self, value):
        # print self.__dict__

        # check for email format
        if not value:
            raise serializers.ValidationError('This field may not be blank.')

        return value

    # def clean_phone(self):
    #     phone = self.cleaned_data['phone']
    #     stripped_phone = strip_non_numbers(phone)
    #     if len(stripped_phone) < 10:
    #         raise forms.ValidationError('Enter a valid phone number with area code.(e.g 555-555-5555)')
    #     return self.cleaned_data['phone']

    def validate_phone(self, value):

        # check for phone format
        if not value:
            raise serializers.ValidationError('This field may not be blank.')

        stripped_phone = strip_non_numbers(value)
        if len(stripped_phone) < 10:
            raise serializers.ValidationError(
                'Enter a valid phone number with area code.(e.g 555-555-5555)')

        return value

@api_view(['GET', 'POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,BasicAuthentication,SessionAuthentication))
def general_checkout_page(request):
    '''
    input json :
    {
    "phone": "9741883078",
    "email": "ashu@gmail.com",
    "gst_no": null,
    "shipping_address":{
            "id": 1,
            "action":"edit",
            "user_name": 1,
            "address_type": "shipping_information",
            "name": "asdea",
            "phone_no": "9741883078",
            "address_1": "asd",
            "address_2": null,
            "state": "KA",
            "state_title": "Karnataka",
            "city": "bengaluru",
            "country": "india",
            "pincode": "560029",
            "set_default_address": true
        },
       
    "billing_address":{
            "id": 2,
            "user_name": 1,
            "address_type": "billing_information",
            "name": "asdea",
            "phone_no": "9741883078",
            "address_1": "asd",
            "address_2": "",
            "state": "KA",
            "state_title": "Karnataka",
            "city": "bengaluru",
            "country": "india",
            "pincode": "560029",
            "set_default_address": true
        },    
    "delivery_option":10,
    "delivery_slot":24,
    "payment_method":"net_banking",
    "avail_credit":"False", 
    "redeem_reward_points":"False",
    "balance_payable_by_payment_method":1100
    }
    '''
    try:
        user = request.user
        # cart=CartItem.objects.filter(user=user)
        cart_id = None
        try:
            cart_items = CartItem.objects.filter(user=user)
            if cart_items:
                cart_id = cart_items.first().cart_id
        except Exception as e:
            return Response({"error":"Cart id does not exist."})

            # pass
            # raise e
        # print(cart_id,"afsdf")
        # cart = cart2.get_cart_items(request, cart_id)

        # user_profile = UserProfile.objects.get(user=user)
        payment_methods = checkout.get_payment_methods()
        # print(cart,"asdsf")
        # if cart:
        #     cart_id = cart.first().cart_id

        payment_list = []
        for payment in payment_methods:
            data = ObjDict()
            data.name = payment[1]
            data.value = payment[0]
            payment_list.append(data)
        choices = []
        del_options = ServiceCode.objects.all().order_by('disp_ord')
        # del_options=[]
        
        svc_del_slot_dict = collections.defaultdict(list)
        svc_del_slot_qs = SvcCodeDelSlotMap.objects.all()
        for svc_del_slot in svc_del_slot_qs:
            svc_del_slot_dict[svc_del_slot.svc_code_id].append(svc_del_slot)

        svc_del_choice_dict = collections.defaultdict(list)
        svc_del_choice_qs = DelChoiceSvcCodeMap.objects.all()
        for svc_del_choice in svc_del_choice_qs:
            svc_del_choice_dict[svc_del_choice.svc_code_id].append(svc_del_choice)

        # for opt in options:
        #     del_options.append((opt.id, opt.title))

        # options = checkout.get_delivery_options()
        for del_opt in del_options:
            data = ObjDict()
            data.id = del_opt.id
            data.name = del_opt.title
            data.del_choices = []
            data.del_slots = []
            if del_opt.id in svc_del_choice_dict.keys():
                svc_del_choices = svc_del_choice_dict[del_opt.id]
                for svc_del_choice in svc_del_choices:
                    choice_data = ObjDict()
                    choice_data.id = svc_del_choice.id
                    choice_data.name = svc_del_choice.del_choice.title
                    data.del_choices.append(choice_data)
            if del_opt.id in svc_del_slot_dict.keys():
                servicecode_instance = del_opt
                svc_del_slots = svc_del_slot_dict[del_opt.id]
                today_date = datetime.today()
                current_time = today_date.time()
                current_time_plus_two = today_date + timedelta(hours=2)
                today_weekday = today_date.weekday()
                if servicecode_instance.is_sat:
                    if today_weekday == 5:
                        next_date = today_date + timedelta(days=2)
                    else:
                        next_date = today_date + timedelta(days=1)

                elif servicecode_instance.is_sunday:

                    if today_weekday == 4:
                        next_date = today_date + timedelta(days=2)
                    else:
                        next_date = today_date + timedelta(days=1)
                else:
                    if today_weekday == 4:
                        next_date = today_date + timedelta(days=3)
                    elif today_weekday == 5:
                        next_date = today_date + timedelta(days=2)
                    else:
                        next_date = today_date + timedelta(days=1)
                del_slots_options =[]
                for svc_del_slot in svc_del_slots:
                    if current_time_plus_two.time() < svc_del_slot.del_slot.from_time:
                        del_slots_options.append(svc_del_slot)
                del_slot_choices = []
                for del_slot_opt in del_slots_options:
                    curr_date_slot = "%s - %s" %(del_slot_opt.del_slot.title, str(today_date.date()))
                    # 1 means today
                    curr_date_slot_id = "1-%s" %(del_slot_opt.id)
                    del_slot_choices.append((curr_date_slot_id, curr_date_slot))

                for svc_del_slot in svc_del_slots:
                    # 2 means tomorrow
                    next_date_slot_id = "2-%s" %(svc_del_slot.id)

                    next_date_slot = "%s - %s" %(svc_del_slot.del_slot.title, str(next_date.date()) )
                    del_slot_choices.append((next_date_slot_id, next_date_slot))
                for del_slot_choice in del_slot_choices:
                    slot_data = ObjDict()
                    slot_data.id = del_slot_choice[0]
                    slot_data.name = del_slot_choice[1]
                    data.del_slots.append(slot_data)
            choices.append(data)

        state_qs = StateProvince.objects.all()
        state_list = [{"iso_code":state.iso_code,"name":state.name} for state in state_qs]

        vendor_qs = Vendor.objects.filter(status='approved')
        vendor_dict = {str(v.id): v for v in vendor_qs}
        cart_items = cart2.get_cart_items_by_cartid(cart_id)
        # cart_items= CartItem.objects.prefetch_related('vendor_product__vendor').select_related('vendor_product__product').filter(cart_id= cart_id)
        serializer = CartItemSerializer(cart_items, many=True, context={'request': request, })
        vendor_carts = cart2.group_cart_by_vendor(cart_items, vendor_dict)
        
        if request.method == "GET":
            if request.user.is_authenticated:
                user_addressess = UserAddress.objects.filter(user_name__user=user).order_by('-address_type')
            else:
                user_addressess = []
            serializer_addr = UserAddressSerializer(user_addressess, many=True, context={'request': request, })
            # no credit *******
            avail_credit = False
            carts = cart2.get_carts_for_checkout(request, delivery_option_id=None, cart_id=cart_id, coupon_code=None, shipping_state=None, payment_method=None, avail_credit=avail_credit)

            tax_amount = decimal.Decimal(0)
            for cart in carts.vendor_carts:
                for cart_item in cart.cart_items:
                    tax_amount += cart_item.get_tax_amount()

            cart_info = {}

            cart_total = decimal.Decimal(0)
            coupon_discount = decimal.Decimal(0)
            shipping_charges = decimal.Decimal(0)
            subtotal = decimal.Decimal(0)

            for v_cart in vendor_carts:
                subtotal += v_cart.subtotal
                cart_total += v_cart.total
                coupon_discount += v_cart.coupon_discount_amount
                shipping_charges += v_cart.shipping_charges

            cart_info["phone"] = None
            cart_info["email"] = None
            cart_info['gst_no'] = None
            if request.user.is_authenticated:
                user_profile = profile.retrieve(request)
                user_profile = model_to_dict(user_profile)
                cart_info["phone"] = user_profile['phone']
                cart_info["email"] = user_profile['email']
                cart_info['gst_no'] = user_profile['gst_no']
            cart_info["cart_id"] = cart_id
            cart_info["total_tax"] = tax_amount
            cart_info['subtotal'] = subtotal
            cart_info['coupon_discount'] = coupon_discount
            cart_info['shipping_charges'] = shipping_charges
            cart_info['cart_total'] = cart_total
            cart_info["address"] = serializer_addr.data
            cart_info["cart_items"] = serializer.data
            cart_info["state_qs"] = state_list
            cart_info["payment_methods"] = payment_list
            cart_info["delivery_options"] = choices

            return Response(cart_info)
        else:
            data_dict = request.data.copy()
            cart_id = data_dict.get('cart_id')

            checkout_info_dict = request.data.get('checkout_info', None)
            # print(shipping_address_dict,"shipping_address_dict")
            if checkout_info_dict:
                checkout_info = CheckoutInfoSerializer(data=checkout_info_dict, context={'request': request, })
                if checkout_info.is_valid():
                    pass
                else:
                    return Response(shipping_address.errors, status=status.HTTP_400_BAD_REQUEST) 


            # shipping_address_dict = request.data.get('shipping_address', None)
            # if shipping_address_dict:
            #     # if shipping_address.is_valid():
            #     if 'action' in shipping_address_dict.keys():
            #         if shipping_address_dict.get("action", None) == "new":
            #             shipping_address_ser = UserAddressSerializer(data=shipping_address_dict, context={'request': request, })
            #             if shipping_address_ser.is_valid():
            #                 shipping_address_ser.save()
            #                 print(shipping_address_ser.data,"new")
            #             else:
            #                 return Response(shipping_address_ser.errors, status=status.HTTP_400_BAD_REQUEST) 
            #             # create data
            #         if shipping_address_dict.get("action", None) == "edit":
            #             ship_id = shipping_address_dict.get("id")
            #             s_addr = UserAddress.objects.get(id=ship_id)
            #             shipping_address_ser = UserAddressSerializer(s_addr, data=shipping_address_dict)
            #             if shipping_address_ser.is_valid():
            #                 shipping_address_ser.save()
            #             else:
            #                 return Response(shipping_address_ser.errors, status=status.HTTP_400_BAD_REQUEST) 
            #                 # print(shipping_address_ser.data,"edit")
            #             # u_addr = UserAddress.objects.get(id=ship_id)
            #             # print(u_addr.__dict__,"u_addr")
            #                 # UserAddress.objects.filter(id=ship_id).update(shipping_address_dict)
            #             # update data

            # billing_address_dict = request.data.get('billing_address', None)
            # if billing_address_dict:
            #     # if billing_address.is_valid():
            #     if 'action' in billing_address_dict.keys():
            #         if billing_address_dict.get("action", None) == "new":
            #             billing_address_ser = UserAddressSerializer(data=billing_address_dict, context={'request': request, })
            #             if billing_address_ser.is_valid():
            #                 billing_address_ser.save()
            #                 print(billing_address_ser.data,"new")
            #             else:
            #                 return Response(billing_address_ser.errors, status=status.HTTP_400_BAD_REQUEST) 
            #             # create data
            #         if billing_address_dict.get("action", None) == "edit":
            #             bill_id = billing_address_dict.get("id")
            #             b_addr = UserAddress.objects.get(id=bill_id)
            #             billing_address_ser = UserAddressSerializer(b_addr, data=billing_address_dict)
            #             if billing_address_ser.is_valid():
            #                 billing_address_ser.save()
            #             else:
            #                 return Response(billing_address_ser.errors, status=status.HTTP_400_BAD_REQUEST) 
            #                 # print(billing_address_ser.data,"edit")
            #             # u_addr = UserAddress.objects.get(id=ship_id)
            #             # print(u_addr.__dict__,"u_addr")
            #                 # UserAddress.objects.filter(id=ship_id).update(billing_address_dict)
            #             # update data

                  

            
            # data_dict.update({'cart_id': cart_id})
            ord_data_dict = {'cart_id': cart_id, }
            # ord_data_dict.update({'cart_id': cart_id})

            if "coupon_code" in data_dict.keys():
                coupon_code = data_dict.get("coupon_code")
                ord_data_dict.update({"coupon_code":coupon_code})

            if "delivery_choice" in data_dict.keys():
                delivery_choice = data_dict.get("delivery_choice")
                ord_data_dict.update({"delivery_choice":delivery_choice})

            if "delivery_slot" in data_dict.keys():
                delivery_slot = data_dict.get("delivery_slot")
                ord_data_dict.update({"delivery_slot":delivery_slot})

            ord_data_dict.update({
                "shipping_state":data_dict.get('shipping_state', None),
                "payment_method":data_dict.get('payment_method', None),
                "delivery_option":data_dict.get('delivery_option', None),
                })
            # print(ord_data_dict,"ord_data_dict")
            coupon_code = request.data.get('coupon_code',None)
            if coupon_code:
                coupon_serializer = CouponSerializer(
                    data={'coupon_code': coupon_code, }, user=user, request=request, vendor_carts=vendor_carts)
                if coupon_serializer.is_valid(raise_exception=True):
                    try:
                        coupon = Coupon.objects.get(coupon_code=coupon_code)
                        vendor_carts = cart2.group_cart_by_vendor(cart_items, vendor_dict, coupon)
                    except Coupon.DoesNotExist:
                        # print "coupon_code does not exist-%s" % coupon_code
                        pass
                else:
                    return Response(coupon_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

            serializer = ValidateOrderInfoSerializer(data=ord_data_dict, context={'request': request, })
            if serializer.is_valid(raise_exception=True):
                data = serializer.save()
                response = None
                checkout_errors = []


                ship_data = data_dict.get('shipping_address', None)
                bill_data = data_dict.get('billing_address', None)
                data_form_dict = {}
                data_form_dict['delivery_option']=data_dict.get('delivery_option', None)


                data_form_dict['shipping_state']=ship_data.get('state', None)
                data_form_dict['shipping_name']=ship_data.get('name', None)
                data_form_dict['shipping_phone_no']=ship_data.get('phone_no', None)
                data_form_dict['shipping_address_1']=ship_data.get('address_1', None)
                data_form_dict['shipping_address_2']=ship_data.get('address_2', None)
                data_form_dict['shipping_zip']=ship_data.get('pincode', None)
                data_form_dict['shipping_country']=ship_data.get('country', None)
                data_form_dict['shipping_city_name']=ship_data.get('city', None)
                data_form_dict['billing_name']=bill_data.get('name', None)
                data_form_dict['billing_phone_no']=bill_data.get('phone_no', None)
                data_form_dict['billing_address_1']=bill_data.get('address_1', None)
                data_form_dict['billing_address_2']=bill_data.get('address_2', None)
                data_form_dict['billing_zip']=bill_data.get('pincode', None)
                data_form_dict['billing_state']=bill_data.get('state', None)
                data_form_dict['billing_country']=bill_data.get('country', None)
                data_form_dict['billing_city_name']=bill_data.get('city', None)
                data_form_dict['payment_method']=data_dict.get('payment_method', None)
                data_form_dict['avail_credit']=data_dict.get('avail_credit', None)
                data_form_dict['redeem_reward_points']=data_dict.get('redeem_reward_points', None)
                data_form_dict['delivery_choice']=data_dict.get('delivery_choice', None)
                data_form_dict['delivery_slot']=data_dict.get('delivery_slot', None)
                data_form_dict['email']=data_dict.get('email', None)
                data_form_dict['phone']=data_dict.get('phone', None)
                data_form_dict['gst_no']=data_dict.get('gst_no', None)
               
                try:
                    response = checkout2.process_order_api(request, data_form_dict)
                    # print(response,'aaaaaaaa')
                except checkout2.NotEnoughCreditError as e1:
                    logger.exception("error while processing order.")
                    checkout_errors.append(
                        "Unable to place order. you do not have sufficient credit.")
                    return Response(checkout_errors, status=status.HTTP_400_BAD_REQUEST)

                except NoStockError as e2:
                    logger.exception("error while processing order.")
                    checkout_errors.append(
                        "Unable to place order. Product -%s does not have sufficient stock." % (e2))
                    return Response(checkout_errors, status=status.HTTP_400_BAD_REQUEST)

                except Exception as e3:
                    logger.exception("error while processing order.")
                    checkout_errors.append(
                        "error while processing order." % (e3))
                    return Response(checkout_errors, status=status.HTTP_400_BAD_REQUEST)
                else:
                    pass
                finally:
                    pass

                # since all orders in  same cart will have same transaction_id***
                transaction_id = None
                for result in response:
                    transaction_id = result["transaction_id"]

                payment_method = data_dict.get('payment_method', None)
                credentials = {}
                if not payment_method == "cod":
                    # pay_method = OrderPayment.PAYUMONEY
                    # payment_gateway_credential = get_payment_gateway_credential(request,pay_method)
                    # environment = payment_gateway_credential.get('env')
                    # if environment == "test":
                    # # if USE_TEST_PAYMENT_GATEWAY:
                    #     # salt = TEST_MERCHANT_SALT
                    #     # key = TEST_MERCHANT_KEY
                    #     salt = payment_gateway_credential.get('salt',None)
                    #     key = payment_gateway_credential.get('key',None)   
                    #     # payment_gateway_url = PAYMENT_GATEWAY_TEST_URL
                    #     payment_gateway_url =  payment_gateway_credential.get('payment_gateway_url',None)
                    # else:
                    #     # salt = PROD_MERCHANT_SALT
                    #     # key = PROD_MERCHANT_KEY
                    #     salt = payment_gateway_credential.get('salt',None)
                    #     key = payment_gateway_credential.get('key',None)
                    #     # payment_gateway_url = PAYMENT_GATEWAY_PROD_URL
                    #     payment_gateway_url =  payment_gateway_credential.get('payment_gateway_url',None)

                    # # success_url = PAYMENT_GATEWAY_RETURN_SUCCESS_URL
                    # # failure_url = PAYMENT_GATEWAY_RETURN_FAILURE_URL
                    # # cancel_url = PAYMENT_GATEWAY_RETURN_CANCEL_URL
                    # success_url = payment_gateway_credential.get('success_url',None)
                    # failure_url = payment_gateway_credential.get('failure_url',None)
                    # cancel_url = payment_gateway_credential.get('cancel_url',None)

                    # txnid = transaction_id
                    # amount = data_dict.get("balance_payable_by_payment_method", None)
                    # # # build product info****
                    # productinfo = "products"
                    # phone = data_form_dict['phone']
                    # # data_form_dict['billing_phone_no']
                    # email = data_form_dict['email']
                    # gst_no = data_form_dict['gst_no']

                    # first_name = data_form_dict['billing_name']
                    # address1 = data_form_dict['billing_address_1']
                    # address2 = data_form_dict['billing_address_2']
                    # zipcode = data_form_dict['billing_zip']
                    # state = data_form_dict['billing_state']
                    # country = data_form_dict['billing_country']
                    # city = data_form_dict['billing_city_name']


                    # post_dict = {}

                    # post_dict["txnid"] = txnid

                    # post_dict["key"] = key
                    # post_dict["udf1"] = request.user.username
                    # post_dict["udf2"] = request.session.get("user_pref_pincode")
                    # post_dict["udf3"] = ""
                    # post_dict["udf4"] = ""
                    # post_dict["udf5"] = ""
                    # post_dict["udf6"] = ""
                    # post_dict["udf7"] = ""
                    # post_dict["udf8"] = ""
                    # post_dict["udf9"] = ""
                    # post_dict["udf10"] = ""
                    # post_dict["amount"] = amount

                    # post_dict["productinfo"] = productinfo
                    # post_dict["phone"] = phone
                    # post_dict["firstname"] = first_name

                    # post_dict["email"] = email

                    # post_dict["address1"] = address1
                    # post_dict["address2"] = address2
                    # post_dict["city"] = city
                    # post_dict["country"] = country
                    # post_dict["state"] = state
                    # post_dict["zipcode"] = zipcode

                    # post_dict["surl"] = success_url
                    # post_dict["furl"] = failure_url
                    # post_dict["service_provider"] = "payu_paisa"

                    # # hashing *********************
                    # hash_dict = dict(post_dict)
                    # hash_dict["key"] = key
                    # hash_dict["salt"] = salt

                    # # string_to_hash = HASH_SEQUENCE % hash_dict
                    # hash_sequence = payment_gateway_credential.get('hash_sequence')
                    # string_to_hash = hash_sequence % hash_dict
                    # string_to_hash = string_to_hash.encode('utf-8')
                    # # print HASH_SEQUENCE
                    # # print hash_dict
                    # # print(string_to_hash)

                    # hash_object = hashlib.sha512(string_to_hash)
                    # hex_dig = hash_object.hexdigest()
                    # # print(hex_dig)

                    # # add hash to post params ***********
                    # post_dict["hash"] = hex_dig

                    # print(post_dict,'djjjjjjjjjj')

                    # template = loader.get_template('checkout/payment_gateway.html')
                    # context = {'post_dict': post_dict.items(
                    # ), 'payment_gateway_url': payment_gateway_url}
                    # response = template.render(context, request)
                    # print response
                    # return HttpResponse(response)
                    response = {
                    "message":"Order placed waiting for payment.",
                    "transaction_id":transaction_id,
                    }
                    return Response(response)


                else:
                    # if payment_method == "cod":*****

                    # order_number = response.get('order_number', 0)
                    # error_message = response.get('message', '')
                    if len(response) > 0:

                        orders = []
                        for result in response:
                            orders.append(result['order'])

                        if 'order_number' not in request.session:
                            checkout2.send_order_notification(request, response)
                            # checkout2.OrderNotifyThread(request, response).start()
                            send_sms_response_for_orders(request, "success", orders)

                        modified_response = []
                        for result in response:
                            modified_response.append(
                                {'order_number': result['order_number'], })

                        # request.session['order_number'] = modified_response
                        # receipt_url = reverse('checkout_receipt')
                        # return HttpResponseRedirect(receipt_url)
                        response_data = {
                        "message":"Your order has been placed successfully!",
                        "transaction_id":transaction_id
                        }
                        return Response(response_data,status=status.HTTP_201_CREATED)
                    else:
                        # error
                        checkout_errors.append("error while processing order.")
                        return Response(checkout_errors, status=status.HTTP_400_BAD_REQUEST)

                response_data = {
                        "message":"Your order has been placed successfully!",
                        "transaction_id":transaction_id
                        }
                return Response(response_data, status=status.HTTP_201_CREATED)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        import traceback
        traceback.print_exc()
        logger.exception("unexpected error!")
        raise e




from django.urls import reverse
from rest_framework.status import HTTP_400_BAD_REQUEST,HTTP_201_CREATED,HTTP_200_OK,HTTP_204_NO_CONTENT

class PaypalButton(APIView):
    """
    A view that returns a Paypal Button.
    {
    "purchase_units": [
        {
            "amount": {
                "currency_code": "GBP",
                "value": "435.80",
                "breakdown": {
                    "item_total": {
                        "currency_code": "GBP",
                        "value": "380.00"
                    },
                    "shipping": {
                        "currency_code": "GBP",
                        "value": "55.80"
                    }
                }
            },
            "items": [
                {
                    "name": "Fuzi Apple 1kg",
                    "quantity": 1,
                    "unit_amount": {
                        "currency_code": "GBP",
                        "value": "190.00"
                    }
                },
                {
                    "name": "Ancient Kerala Mango Pickle Nirapara",
                    "quantity": 1,
                    "unit_amount": {
                        "currency_code": "GBP",
                        "value": "95.00"
                    }
                },
                {
                    "name": "Apple - Shimla",
                    "quantity": 1,
                    "unit_amount": {
                        "currency_code": "GBP",
                        "value": "95.00"
                    }
                }
            ]
        }
    ]
}
-------
data = {
            "cart_id": "dyMRi*$k8(X0(4I1ss2JM@CGlzTWCg1wKVlLcI7T5oAE3I6ZCI",
            "delivery_option": "2",
            "delivery_type": "2",
            "delivery_slot": ""
        }
    """
    renderer_classes = [TemplateHTMLRenderer]
    template_name='checkout/api_paypal_button.html'

    def get(self, request, *args, **kwargs):
        data = request.GET
        site_url = settings.SITE_URL
        paypal_curl = site_url + reverse('api_paypal_payment_response')
        transaction_id =data.get('tx_id',None)
        token = request.GET.get('auth')
        if token:
            user = None
            try:
                user = User.objects.get(auth_token=token)
            except User.DoesNotExist as e:
                logger.exception("user does not exists")
                raise serializers.ValidationError({'error':'user does not exist.'})
                
            login(request, user, backend='django.contrib.auth.backends.ModelBackend')

        orders = Order.objects.filter(transaction_id=transaction_id,status=Order.DRAFT)

        pg_method = OrderPayment.PAYPAL
        credentials = {}
        is_single_vendor_checkout,current_vendor=get_checkout_vendors(request,orders)
        if is_single_vendor_checkout:
            credentials= get_payment_gateway_credential(request,pg_method,current_vendor)
        else:
            credentials= get_payment_gateway_credential(request,pg_method)

        client_id =credentials.get('client_id',None)
        currency =credentials.get('currency',None)

        order_total = 0
        shipping_charges = 0
        item_total = 0
        tax_total = 0
        paypal_items = []
        for order in orders:
            order_total += order.order_total
            shipping_charges += order.shipping_charges
            for item in order.order_items.all():
                item_total +=item.get_item_total()
                tax_total +=item.get_tax_amount()
                paypal_items.append({'name':item.vendor_product.product.title, 'quantity':item.quantity, 'unit_amount':{'currency_code':currency, 'value':str(item.price)}})

        order_total = "{:.2f}".format(order_total)
        shipping_charges = "{:.2f}".format(shipping_charges)
        total_amount ={
            'currency_code': currency,
            'value':str(order_total),
            'breakdown': {
            'item_total': {'currency_code':currency, 'value':str(item_total)},
            'shipping': {'currency_code':currency, 'value':str(shipping_charges)}
            }
            }

        purchase_units = {
        'purchase_units': [{
            'amount':total_amount,
            'items':paypal_items
            }],
            'redirect_urls': {
            # 'return_url': paypal_surl,
            'cancel_url': paypal_curl
            }
            }
        paypal_data = json.dumps(purchase_units)
        # print(paypal_data)
        response_data={
        'paypal_data':paypal_data,
        "transaction_id":transaction_id,
        'site_url':site_url,
        'credentials': credentials,
        'client_id':client_id,
        'currency':currency}

        return Response(response_data)

        # return Response({'credentials': credentials,'client_id':client_id,'currency':currency},)



# @api_view(['GET','POST'])
# def paypal_payment_response(request):
#     response ={}
#     data = request.GET
#     res_status = HTTP_200_OK
#     ord_status = data.get('status')
#     if ord_status == 'success':
#         response.update({"status":200,"message":'Authorization completed.'})
#         res_status = HTTP_200_OK
#     elif ord_status == 'error':
#         response.update({"status":400,"message":'Payment Has been cancelled.'})
#         status=HTTP_400_BAD_REQUEST

#     return Response(response,status=res_status)


@api_view(['GET','POST'])
def paypal_order_update(request):  
    
    if request.method == "POST":
        checkout_dict = {}
        created_status =status.HTTP_201_CREATED
        vendor_qs = Vendor.objects.filter(status='approved')
        vendor_dict = dict([(str(v.id), v) for v in vendor_qs])
        ecomm_country = settings.ECOMM_COUNTRY
        shipping_state = None
        payment_method = None
        redeem_reward_points = None
        avail_credit = False
        userprofile_ins = None
        # if request.user.is_authenticated:
        #     user = request.user
        #     userprofile_ins = UserProfile.objects.get(user__username=user)

        data = request.data
        transaction_id = data.get('transaction_id', None)
        authorization_id = data.get('authorizationID', None)
        paypal_orderid = data.get('orderID', None)
        paypal_data = data.get('authorization', None)
        # print(paypal_data,'paypal_data')
        form_dict = {}
        response = {}
      
        order = None
        checkout_order_dict ={}
        order_items = []
        if paypal_data and transaction_id:
            payer = paypal_data.get('payer',None)
            payer_name = payer.get('name','')
            billing_name = None
            if payer_name:
                name = payer_name.get('given_name','')
                surname = payer_name.get('surname','')
                billing_name ='%s %s' %(name,surname)

            billing_address = payer.get('address','')
            purchase_units = paypal_data.get('purchase_units',[])
            shipping = None
            shipping_address = None
            shipping_name = None
            paypal_payment = None
            payee = None
            paypal_order_url = None

            for purchase in purchase_units:
                shipping = purchase.get('shipping',None)
                paypal_payment = purchase.get('payments',None)
                payee = purchase.get('payee',None)

            if shipping:
                shipping_address = shipping.get('address','')
                shipping_name = shipping.get('name','')


            if shipping_name:
                form_dict.update({
                'shipping_name':shipping_name.get('full_name',''),
                })
            if shipping_address:
                form_dict.update({
                'shipping_address_1':shipping_address.get('address_line_1',''),
                'shipping_address_2':shipping_address.get('address_line_2',''),
                'shipping_city_name':shipping_address.get('admin_area_2',''),
                'shipping_state_name':shipping_address.get('admin_area_1',''),
                'shipping_county':shipping_address.get('admin_area_1',''),
                'shipping_country':shipping_address.get('country_code',''),
                'shipping_zip':shipping_address.get('postal_code',''),
                })
            if billing_name:
                form_dict.update({
                'billing_name':billing_name,
                })

            if billing_address:
                form_dict.update({
                # 'billing_name':billing_name,
                'billing_address_1':billing_address.get('address_line_1',''),
                'billing_address_2':billing_address.get('address_line_2',''),
                'billing_city_name':billing_address.get('admin_area_2',''),
                'billing_state_name':billing_address.get('admin_area_1',''),
                'billing_county':billing_address.get('admin_area_1',''),
                'billing_country':billing_address.get('country_code',''),
                'billing_zip':billing_address.get('postal_code',''),
                })

            for link in paypal_data.get('links',[]):
                if link.get('rel') == 'self':
                    paypal_order_url = link.get('href') 

            form_dict.update({
            # 'payment_method':Order.PAYPAL_CHECKOUT,
            # 'status' :Order.DRAFT,
            'paypal_auth_id':authorization_id,
            'paypal_order_id':paypal_orderid,
            'paypal_order_url':paypal_order_url,
            })
            
            payer_number = None
            payer_id = None
            email_address = None
            refund_url = None
            update_url = None 
            payment_gateway_ref_id = None
            payment_gateway_status = None

            payer_phone = payer.get('phone')
            if payer_phone:
                phone_number = payer_phone.get('phone_number')
                payer_number = phone_number.get('national_number','')

            if payer:
                payer.get('payer_id',None)
                payer.get('email_address','')

            try:
                user = request.user
                userprofile_ins = UserProfile.objects.get(user__username=user)
                form_dict.update({
                'email':userprofile_ins.email,
                'phone':userprofile_ins.phone,
                'shipping_phone_no':userprofile_ins.phone,
                })
            except:
                if payer_number:
                     form_dict.update({
                        'phone':payer_number,
                        'shipping_phone_no':payer_number,
                        })
                if payer:
                     form_dict.update({
                        'email':payer.get('email_address',''),
                        })

            
            order_number = None
            # same payment transaction_id for all orders in same  cart***
            try:
                orders = Order.objects.filter(transaction_id=transaction_id).update(**form_dict)
                orders = Order.objects.filter(transaction_id=transaction_id)
                for order in orders:
                    # order, order_items = checkout2.create_order_2(request, form_dict, transaction_id, c)
                    order_number = order.id
                    checkout_order_dict.update({'status':1,"message":"Your order needs confirmation",'order_number': order.id,'transaction_id': str(transaction_id) })
            except NoStockError as e2:
                print(e2)
                logger.exception("error while processing order.",(e2))
                err = "Unable to checkout. Product -{0} does not have sufficient stock.".format(e2)
                checkout_order_dict.update({'status':0,'message':err,'type':'nostock'})
                # return render(request, 'checkout/payment_gateway_failure.html', locals())

            except Exception as e:
                logger.exception("error while processing order.",e)
                print(e)
                checkout_order_dict.update({'status':0,'message':e})
                # return render(request, 'checkout/payment_gateway_failure.html', locals())
        else:
            checkout_order_dict.update({'status':0,"message":"Unable to place order"})
            logger.exception("Unable to Place Order")

        # print(checkout_order_dict,'checkout_order_dict')
        return HttpResponse(json.dumps(checkout_order_dict), content_type='application/json')




@api_view(['POST'])
def paypal_order_create(request):
    ''' 
    body={
            "cart_id": "dyMRi*$k8(X0(4I1ss2JM@CGlzTWCg1wKVlLcI7T5oAE3I6ZCI",
            "delivery_option": "2",
            "delivery_type": "2",
            "delivery_slot": ""
        }
    
    '''

    if request.method == "POST":
        checkout_dict = {}
        created_status =status.HTTP_201_CREATED
        vendor_qs = Vendor.objects.filter(status='approved')
        vendor_dict = dict([(str(v.id), v) for v in vendor_qs])
        ecomm_country = settings.ECOMM_COUNTRY
        shipping_state = None
        payment_method = None
        redeem_reward_points = None
        avail_credit = False
        userprofile_ins = None
        if request.user.is_authenticated:
            user = request.user
            userprofile_ins = UserProfile.objects.get(user__username=user)
            print(userprofile_ins,'adssasas')
        # print(request.data)
        data = request.data
        used_buy_now_option = False
        cart_id = data.get('cart_id',None)
        # if cart_id:
        #     used_buy_now_option = True

        
        form_dict = {}
        response = {}
        coupon_code = data.get('coupon_code', None)
        delivery_option = data.get('delivery_option', '')
        delivery_type = data.get('delivery_type', '')
        delivery_slot = data.get('delivery_slot', '')
        delivery_args = {
                        'svc_code_id':delivery_option,
                        'del_choice_id':delivery_type,
                        'del_slot_id':delivery_slot,
                    }
        # print("delivery_args",delivery_args)
        delivery_option_percent = None
        delivery_option_title = None
        carrier_code = None
        service_code = None
        package_code = None
        if str(delivery_option) == '-1' or str(delivery_option) == '-2' :
            form_dict['delivery_option'] = None
            delivery_option_title= str(delivery_option)
            delivery_option= str(delivery_option)
            
        else:
            form_dict['delivery_option'] = delivery_option

        if cart_id:
            carts = cart2.get_carts_for_checkout(request, shipping_state=shipping_state, delivery_option_id=delivery_option, avail_credit=avail_credit, payment_method=payment_method,cart_id=cart_id, coupon_code=coupon_code, redeem_reward_points=redeem_reward_points, delivery_args=delivery_args)
        else:
            carts = cart2.get_carts_for_checkout(request, shipping_state=shipping_state, delivery_option_id=delivery_option, avail_credit=avail_credit, payment_method=payment_method, coupon_code=coupon_code, redeem_reward_points=redeem_reward_points, delivery_args=delivery_args)

        order = None
        checkout_order_dict ={}
        order_items = []
        form_dict.update({
            'delivery_option_title':delivery_option_title,
            'delivery_option_percent':delivery_option_percent,
            'payment_method':Order.PAYPAL_CHECKOUT,
            'avail_credit':avail_credit,
            'coupon_code':coupon_code,
            'status' :Order.DRAFT,
            'used_buy_now_option' :used_buy_now_option,
            'redeem_reward_points':redeem_reward_points,
            })

        if userprofile_ins:
            form_dict.update({
            'email':userprofile_ins.email,
            'phone':userprofile_ins.phone,
            })
        else:
            pass
            
        order_number = None
        # same payment transaction_id for all orders in same  cart***
        try:
            transaction_id = uuid.uuid1()
            for c in carts.vendor_carts:
                order, order_items = checkout2.create_order_2(request, form_dict, transaction_id, c)
                order_number = order.id
                checkout_order_dict.update({'status':HTTP_201_CREATED,"message":"Your order needs confirmation",'order_number': order.id,'transaction_id': str(transaction_id) })
        except NoStockError as e2:
            print(e2)
            logger.exception("error while processing order.",(e2))
            err = "Unable to checkout. Product -{0} does not have sufficient stock.".format(e2)
            checkout_order_dict.update({'status':HTTP_400_BAD_REQUEST,'message':err,'type':'nostock'})
            # return render(request, 'checkout/payment_gateway_failure.html', locals())

        except Exception as e:
            logger.exception("error while processing order.",e)
            print(e)
            checkout_order_dict.update({'status':HTTP_400_BAD_REQUEST,'message':e})
            # return render(request, 'checkout/payment_gateway_failure.html', locals())
       
        # print(checkout_order_dict,'checkout_order_dict')
        return Response(checkout_order_dict,status=checkout_order_dict.get('status'))




@api_view(['GET','POST'])
def paypal_payment_capture(request):
    '''
    {
    "transaction_id":"79fdf040-1b4f-11eb-a6ef-648099d77c42",
    "is_save_address":false
    }

    '''
    response = {}
    if request.method == "GET":
        transaction_id = request.GET.get('tx_id', None)
        # transaction_id = "a5e129ec-1b46-11eb-a6ef-648099d77c42"
        response = {}
        if transaction_id:
            orders = Order.objects.filter(transaction_id=transaction_id,status=Order.DRAFT)
            # vendors = []
            shipping_zip = None
            shipping_addr_qs = None
            billimg_addr_qs = None
            paypal_auth_id = None
            is_servicable_postcode = False
            user_address_default = None
            ecomm_country = settings.ECOMM_COUNTRY
            grand_total = decimal.Decimal(0)
            total_shipping_charges = decimal.Decimal('0.00')
            order_sub_total = decimal.Decimal('0.00')
            total_coupon_discount_amount = decimal.Decimal('0.00')
            initial_data_dict = {}

            if request.user.is_authenticated:
                user_profile = profile.retrieve(request)
                user = request.user
                user_address_default = UserAddress.objects.filter(
                    user_name__user__username=user,set_default_address=True)
                if user_address_default:
                    shipping_addr_qs = UserAddress.objects.filter(
                    user_name__user__username=user,address_type='shipping_information',set_default_address=True)

                    # billimg_addr_qs = UserAddress.objects.filter(
                    # user_name__user__username=user,address_type='billing_information')

            for order in orders:
                grand_total +=order.order_total 
                total_shipping_charges +=order.shipping_charges 
                total_coupon_discount_amount +=order.coupon_discount_amount 
                order_sub_total +=order.order_total 
                paypal_auth_id =order.paypal_auth_id 
                if order.shipping_zip:
                    shipping_zip = order.shipping_zip

            order_sub_total = round_decimal(order_sub_total - total_shipping_charges)

            if shipping_zip:
                zipcode = validate_address(request,shipping_zip,transaction_id)
                if False in zipcode:
                    is_servicable_postcode = False
                else:
                    is_servicable_postcode = True

            serializer_addr = UserAddressSerializer(shipping_addr_qs, many=True, context={'request': request, })
            user_address_default = UserAddressSerializer(user_address_default, many=True, context={'request': request, })

            checkout_info = OrderSerializer(orders,many=True, context={'request': request, })
            if orders:
                res_status = HTTP_200_OK
                response.update({
                'payment_status':'awaiting_authorization',
                'transaction_id':transaction_id,
                'orders':checkout_info.data,
                'ecomm_country':ecomm_country,
                'default_address':user_address_default.data,
                'is_servicable_postcode':is_servicable_postcode,
                'shipping_addresses':serializer_addr.data,
                'grand_total':grand_total,
                'order_sub_total':order_sub_total,
                'total_coupon_discount_amount':total_coupon_discount_amount,
                'total_shipping_charges':total_shipping_charges,
                # 'billing_addresses':billimg_addr_qs
                })
                if paypal_auth_id:
                    response.update({
                    'payment_status':'authorize_completed',
                    })
            else:
                res_status = HTTP_400_BAD_REQUEST
                response.update({
                'payment_status':'There is no order to confirm.',
                })

        return Response(response, status=res_status)

    elif request.method == 'POST':
        data = request.data
        transaction_id = data.get('transaction_id', None)
        save_address = data.get('is_save_address', None)

        headers = {
          'Content-Type': 'application/json',
        }

        if transaction_id:
            orders = Order.objects.filter(transaction_id=transaction_id)
            order = None
            checkout_order_list = []
            grand_total = decimal.Decimal(0)
            for ordr in orders:
                grand_total += ordr.order_total 
                order = ordr
                checkout_order_list.append({'order_number': order.id, 'message': '', 'transaction_id': transaction_id, 'order': order})

            credentials = {}
            is_single_vendor_checkout,current_vendor=get_checkout_vendors(request,orders)
            if is_single_vendor_checkout:
                credentials= get_payment_gateway_credential(request,OrderPayment.PAYPAL,current_vendor)
            else:
                credentials= get_payment_gateway_credential(request,OrderPayment.PAYPAL)

            cid = credentials.get('client_id')
            secret = credentials.get('client_secret')
            currency = credentials.get('currency')
            is_platform = credentials.get('is_platform')
            capture_amount= json.dumps({
                  "amount": {
                    "currency_code": currency,
                    "value": str(grand_total)
                  },
                  "final_capture": True
                })
            # print(capture_amount,'capture_amount')
            if cid and secret and order:
                if save_address:
                    prof = save_address_to_user(request,order)
                self_get = order.paypal_order_url
                try:
                    paypal_auth = requests.get(self_get, auth=(cid, secret), headers=headers)
                    if paypal_auth.status_code==200:
                        paypal_auth = paypal_auth.json()
                        purchase_units = paypal_auth.get('purchase_units',[])
                        links = []
                        capture_url = None
                        void_url = None
                        reauthorize_url = None
                        update_url = None
                        amount = None
                        reference_id = None
                        for purchase in purchase_units:
                            payments = purchase.get('payments',None)
                            reference_id = purchase.get('reference_id',None)
                            amount = purchase.get('amount',None)
                            if payments:
                                authorizations = payments.get('authorizations',[])
                                for auth in authorizations:
                                    links = auth.get('links',[])

                        for link in links:
                            if link.get('rel') == 'capture':
                                capture_url = link.get('href',None)
                            if link.get('rel') == 'void':
                                void_url = link.get('href',None)
                            if link.get('rel') == 'reauthorize':
                                reauthorize_url = link.get('href',None)
                            if link.get('rel') == 'up':
                                update_url = link.get('href',None)

                        if capture_url:
                            capture_response = None
                            try:
                                capture_response = requests.post(capture_url, auth=(cid, secret), headers=headers,data=capture_amount)
                            except Exception as e2:
                                print(e2)
                                logger.exception("Unable to capture Payment -",e2)
                                response.update({'message':e2})
                                return Response(response,status=HTTP_400_BAD_REQUEST)

                            if capture_response:
                                status_code = capture_response.status_code
                                capture = capture_response.json()
                                status = capture.get('status',None)
                                payment_dict = {}
                                payment_dict.update({
                                    'payment_method':OrderPayment.PAYPAL,
                                    'online_pay_type':None,
                                    'transaction_id':transaction_id,
                                    })

                                # print(status_code,'status_code')
                                if status and status_code == 201:
                                    refund_url = None
                                    for link in capture.get('links',[]):
                                        if link.get('rel') == 'refund':
                                            refund_url = link.get('href',None)

                                    payment_dict.update({
                                        'status':status,
                                        'payment_gateway_ref_id':capture.get('id',None),
                                        'payment_gateway_status':status,
                                        'payment_gateway_err_code':None,
                                        'payment_gateway_err_description':None,
                                        'payment_gateway_tx_ts':None,
                                        'payment_gateway_attrs':{
                                            'status':capture.get('status',None),
                                            'payer_id':capture.get('id',None),
                                            'capture_url':capture_url,
                                            'void_url':void_url,
                                            'reauthorize_url':reauthorize_url,
                                            'links':capture.get('links',[]),
                                        },
                                    })
                                    for ordr in orders:
                                        ord_payment = OrderPayment.objects.create(order=ordr,**payment_dict)
                                    
                                    if status == "COMPLETED":
                                        # form_dict = {}
                                        try:
                                            user = request.user
                                            userprofile_ins = UserProfile.objects.get(user__username=user)
                                            # form_dict.update({
                                            # 'email':userprofile_ins.email,
                                            # # 'phone':userprofile_ins.phone,
                                            # })
                                            update_orders = Order.objects.filter(transaction_id=transaction_id).update(status=Order.SUBMITTED,paypal_refund_url=refund_url,payment_is_platform_level=is_platform,email=userprofile_ins.email)
                                        except:
                                            update_orders = Order.objects.filter(transaction_id=transaction_id).update(status=Order.SUBMITTED,paypal_refund_url=refund_url,payment_is_platform_level=is_platform)

                                        if not order.used_buy_now_option:
                                            print("Payment is successful. Your order is placed. Now I can Empty the cart ")
                                            cart2.empty_cart(request)
                                        else:
                                            print("Payment is successful. Your order is placed.")

                                        checkout2.send_order_notification(request, checkout_order_list)
                                        # send_sms_response_for_orders(request, "success", orders)
                                        checkout_info = OrderSerializer(orders,many=True, context={'request': request, })
                                        response.update({'status':HTTP_201_CREATED,"message":"Your order has been successfully placed!",'orders':checkout_info.data,})
                                        return Response(response,status=HTTP_201_CREATED)

                                else:
                                    payment_dict.update({
                                        'status':"FAILED",
                                        'payment_gateway_ref_id':None,
                                        'payment_gateway_status':None,
                                        'payment_gateway_err_code':capture.get('name',''),
                                        'payment_gateway_err_description':capture.get('details',None),
                                        'payment_gateway_tx_ts':None,
                                        'payment_gateway_attrs':capture
                                    })

                                    # for ordr in orders:
                                    #     ord_payment = OrderPayment.objects.create(order=ordr,**payment_dict)
                                    response.update({'status':HTTP_400_BAD_REQUEST,"message":"Unable to Complete the Payment"})
                                    return Response(response,status=HTTP_400_BAD_REQUEST)
                            else:
                                response.update({'status':HTTP_400_BAD_REQUEST,"message":"Unable to Complete the Payment"})
                                return Response(response,status=HTTP_400_BAD_REQUEST)
                                    
                except Exception as e:
                    response.update({'status':HTTP_400_BAD_REQUEST,"message":"Unable to place order"})
                    logger.exception("Unable to capture Payment -",e)
                    print(e)
                    return Response(response,status=HTTP_400_BAD_REQUEST)
            else:
                response.update({'status':HTTP_400_BAD_REQUEST,"message":"Unable to place order"})
                logger.exception("Paypal Payment Gateway Params Client Secret and Client Id Not Setup")
                return Response(response,status=HTTP_400_BAD_REQUEST)

        else:
            response.update({'status':HTTP_400_BAD_REQUEST,"message":"Unable to place order"})
            logger.exception("Unable to Place Order")
            return Response(response,status=HTTP_400_BAD_REQUEST)

        # print(response)
        return Response(response,status=HTTP_400_BAD_REQUEST)


from django.conf import settings
import phonenumbers
from checkout.forms import validate_address as validate_address_form
from phonenumbers import NumberParseException

class PaypalAddressSerializer(serializers.Serializer):
    """docstring for PaypalAddressForm"""
    transaction_id = serializers.CharField(max_length=255,required=True)
    shipping_name = serializers.CharField(max_length=50,required=True)
    shipping_address_1 = serializers.CharField(max_length=250,required=True)
    shipping_address_2 = serializers.CharField(max_length=250,required=False)
    shipping_city_name = serializers.CharField(max_length=50,required=False)
    shipping_state_name = serializers.CharField(max_length=50,required=False)
    shipping_county = serializers.CharField(max_length=50,required=False)
    shipping_country = serializers.CharField(max_length=50,required=False)
    shipping_zip = serializers.CharField(max_length=10,required=True)
    shipping_phone_no = serializers.CharField(max_length=10,required=True)


      
    def validate_shipping_phone_no(self,value):
        if settings.ECOMM_COUNTRY == "UK":
            phone = value
            country_code = '+44'
            country_name = 'GB'

            if not phone.startswith(country_code):
                phone_with_country_code = country_code + phone
            else:
                phone=phone
            try:
                # if settings.ECOMM_COUNTRY == "UK":
                z = phonenumbers.parse(phone, country_name)  # phone number must include country code (e.g India '+91')
                # print(z,'zzzzzz')
                # print(z.national_number,'djdjdj')
                # print(phonenumbers.format_number(z, phonenumbers.PhoneNumberFormat.NATIONAL))
                if phonenumbers.is_possible_number(z) and phonenumbers.is_valid_number(z):
                    return value
                else:
                    # self.add_error('phone', 'This number is not valid!')
                    raise serializers.ValidationError('This number is not valid')
            except NumberParseException as e:
                raise serializers.ValidationError('This number is not valid')
                # self.add_error('phone', 'This number is not valid!')
                
        else:
            return value


    def validate(self,data):
        # print(self,'called')
        import requests
        shipping_data = data.get('shipping_zip')
        transaction_id = data.get('transaction_id')
        # shipping_data = "SW1W ONY"
        if settings.ECOMM_COUNTRY == 'UK':
            if not shipping_data:
                self.add_error('shipping_zip','This field is required')
            r = requests.get('https://api.postcodes.io/postcodes/%s/validate' % (shipping_data,))
            # print(r.json())
            is_valid = r.json().get('result')
            if not is_valid:
                raise serializers.ValidationError("Invalid Postcode")
            if is_valid:
                zipcode = validate_address_form(shipping_data,transaction_id)

                if False in zipcode:
                    raise serializers.ValidationError("The Postcode You Have Entered Is Not Serviceable")

        return data

@api_view(['POST'])
def paypal_order_address(request):
    '''
    {
    "transaction_id": "9f845676-1ff8-11eb-b3eb-c1e0c55a061b",
    "shipping_name": "mallu",
    "shipping_phone_no": "7541972757",
    "shipping_address_1": "asjasajks",
    "shipping_address_2": "aks",
    "shipping_city_name": "londan",
    "shipping_county": "londan",
    "shipping_country": "uk",
    "shipping_zip": "ha2 9nh"
}
    '''

    if request.method == "POST":
        data = request.data
        transaction_id = data.get('transaction_id')
        
        serializer = PaypalAddressSerializer(data=request.data)
        if serializer.is_valid(raise_exception=True):
            orders = Order.objects.filter(transaction_id=transaction_id).update(**request.data)
            # serializer.save()
            return Response({"message":"Address updated successfully."}, status=201)
        return Response(serializer.errors, status=400)
                


from django.contrib.auth import authenticate, login

# def user_auth(request):
#     token = request.GET.get('token')
#     user = authenticate(token=token)
#     login(request, user)

#     return redirect('index')

class PayuMoney(APIView):
    renderer_classes = [TemplateHTMLRenderer]
    # authentication_classes = [TokenAuthentication,]
    # permission_classes = [IsAuthenticated, ]

    template_name='checkout/payment_gateway.html'

    
    def get(self, request, *args, **kwargs):
        data = request.GET
        site_url = settings.SITE_URL
        transaction_id =data.get('tx_id',None)
        token = request.GET.get('auth')
        user = None
        try:
            if token:
                try:
                    user = User.objects.get(auth_token=token)
                except User.DoesNotExist as e:
                    logger.exception("user does not exists")
                    raise serializers.ValidationError({'error':'user does not exist.'})

                login(request, user, backend='django.contrib.auth.backends.ModelBackend')
          
            orders = Order.objects.filter(transaction_id=transaction_id)

            # pg_method = OrderPayment.PAYPAL
            # credentials = {}
            # is_single_vendor_checkout,current_vendor=get_checkout_vendors(request,orders)
            # if is_single_vendor_checkout:
            #     credentials= get_payment_gateway_credential(request,pg_method,current_vendor)
            # else:
            #     credentials= get_payment_gateway_credential(request,pg_method)

            # client_id =credentials.get('client_id',None)
            # currency =credentials.get('currency',None)

            order_data = None
            order_total = 0
            shipping_charges = 0
            item_total = 0
            tax_total = 0
            for order in orders:
                order_data = order
                order_total += order.order_total
                shipping_charges += order.shipping_charges
                # for item in order.order_items.all():
                #     item_total +=item.get_item_total()
                #     tax_total +=item.get_tax_amount()

            pay_method = OrderPayment.PAYUMONEY
            payment_gateway_credential = get_payment_gateway_credential(request,pay_method)
            environment = payment_gateway_credential.get('env')
            if environment == "test":
                salt = payment_gateway_credential.get('salt',None)
                key = payment_gateway_credential.get('key',None)   
                payment_gateway_url =  payment_gateway_credential.get('payment_gateway_url',None)
            else:
                salt = payment_gateway_credential.get('salt',None)
                key = payment_gateway_credential.get('key',None)
                payment_gateway_url =  payment_gateway_credential.get('payment_gateway_url',None)

            success_url = payment_gateway_credential.get('success_url',None)
            failure_url = payment_gateway_credential.get('failure_url',None)
            cancel_url = payment_gateway_credential.get('cancel_url',None)

            txnid = transaction_id
            if not order_data:
                raise serializers.ValidationError({"error":"Order Does not exist"})

            amount = order_data.balance_payable_by_payment_method
            # build product info****
            productinfo = "products"

            first_name = order_data.billing_name
            phone = order_data.phone
            email = order_data.email
            gst_no = order_data.gst_no
            address1 = order_data.billing_address_1
            address2 = order_data.billing_address_2
            city = order_data.billing_city_name
            state = order_data.billing_state
            country = order_data.billing_country
            zipcode = order_data.billing_zip

            # ('delivery_option', u'-1'),
            # ('payment_method', u'credit_or_debit_card'),
            # ('billing_name', u'k'),465
            # ('availed_credit_amount', Decimal('0.00'), ),
            # ('billing_address_same_as_shipping_address', False),
            # ('billing_address_1', u'#8,2nd main,1st cross'),
            # ('total', Decimal('388.00'), ),
            # ('billing_country', u'India'),
            # ('can_avail_credit', False),
            # ('total_cash_on_delivery_charges', Decimal('0.00'), ),
            # ('email', u'hemanthkumarc@gmail.com'),
            # ('shipping_name', u'k'),
            # ('shipping_charges', Decimal('0.00'), ),
            # ('shipping_city', ),
            # ('delivery_instructions', u''),
            # ('phone', u'1234567890'),
            # ('billing_address_2', u'balajinagar, s.g.palya,'),
            # ('shipping_state', u'KA'),
            # ('shipping_address_1', u'#8,2nd main,1st cross'),
            # ('shipping_address_2', u'balajinagar, s.g.palya,'),
            # ('billing_city', ),
            # ('shipping_zip', u'560029'),
            # ('balance_payable_by_payment_method', Decimal('388.00'), ),
            # ('billing_zip', u'560029'),
            # ('avail_credit', False),
            # ('shipping_country', u'India'),
            # ('billing_state', ),

            # prepare post params *************
            post_dict = {}

            post_dict["txnid"] = txnid

            post_dict["key"] = key
            post_dict["udf1"] = request.user.username
            # post_dict["udf2"] = request.session.get("user_pref_pincode")
            post_dict["udf2"] = zipcode
            post_dict["udf3"] = ""
            post_dict["udf4"] = ""
            post_dict["udf5"] = ""
            post_dict["udf6"] = ""
            post_dict["udf7"] = ""
            post_dict["udf8"] = ""
            post_dict["udf9"] = ""
            post_dict["udf10"] = ""
            post_dict["amount"] = amount

            post_dict["productinfo"] = productinfo
            post_dict["phone"] = phone
            post_dict["firstname"] = first_name

            post_dict["email"] = email

            post_dict["address1"] = address1
            post_dict["address2"] = address2
            post_dict["city"] = city
            post_dict["country"] = country
            post_dict["state"] = state
            post_dict["zipcode"] = zipcode

            post_dict["surl"] = success_url
            post_dict["furl"] = failure_url
            post_dict["service_provider"] = "payu_paisa"

            # hashing *********************
            hash_dict = dict(post_dict)
            hash_dict["key"] = key
            hash_dict["salt"] = salt

            # string_to_hash = HASH_SEQUENCE % hash_dict
            hash_sequence = payment_gateway_credential.get('hash_sequence')
            string_to_hash = hash_sequence % hash_dict
            string_to_hash = string_to_hash.encode('utf-8')
            # print HASH_SEQUENCE
            # print hash_dict
            # print(string_to_hash)

            hash_object = hashlib.sha512(string_to_hash)
            hex_dig = hash_object.hexdigest()
            # print(hex_dig)

            # add hash to post params ***********
            post_dict["hash"] = hex_dig

            # print post_dict

            # template = loader.get_template('checkout/payment_gateway.html')
            response_data={
            'post_dict': post_dict.items(), 
            'payment_gateway_url': payment_gateway_url
            }
            # print(response_data,'response_data')

            return Response(response_data)
        except Exception as e:
            import traceback
            traceback.print_exc()
            logger.exception("unexpected error!")
            raise e



@api_view(['GET','POST'])
def delete_draft_orders(request):
    '''
    {
    "transaction_id":"79fdf040-1b4f-11eb-a6ef-648099d77c42",
    "is_save_address":false
    }

    '''
    try:
        if request.method == "GET":
            transaction_id = request.GET.get('tx_id', None)
            if transaction_id:
                orders = Order.objects.filter(transaction_id=transaction_id,status=Order.DRAFT)
                order_items = OrderItem.objects.filter(order=orders).select_related('vendor_product')

                for order_item in order_items:
                    try:
                        issue_qs = ProductStockIssue.objects.filter(order_line=order_item).select_related('stock_record')
                        if issue_qs:
                            issue = issue_qs.first()
                            affected_rows = ProductStockRecord.objects.filter(id=issue.stock_record.id).update(allocated_quantity=F('allocated_quantity') - order_item.quantity)
                            issue.quantity = 0
                            issue.save()
                            affected_rows = ProductStockSummary.objects.filter(vendor_product=order_item.vendor_product).update(quantity=F('quantity') + order_item.quantity)
                    except Exception as e:
                        print("not able to add stock back",e)

                orders.delete()

            response_data={
            'message':'successfully deleted order.',
            'transaction_id': transaction_id
            }

            return Response(response_data)

    except Exception as e:
        import traceback; traceback.print_exc();
        logger.exception("unexpected error!")
        raise e
