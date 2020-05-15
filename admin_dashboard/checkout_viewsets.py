# -*- coding: utf-8 -*-
import decimal
import json
import logging

from django.contrib.auth import authenticate, login
from django.contrib.auth.models import User
from rest_framework import generics, viewsets, permissions
from rest_framework import serializers
from rest_framework.authentication import TokenAuthentication, BasicAuthentication, SessionAuthentication
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.generics import get_object_or_404
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response

from admin_dashboard.checkout_views import OrderEditDynamicCartItem, get_dynamic_carts_for_order_edit, \
    single_order_item_edit
from catalog.models import DeliveryOption, EntryTax, VendorProduct, Vendor, Taxclass, Product, HsnCode, \
    ProductStockSummary
from catalog.templatetags import catalog_filters
from checkout.models import OrderItem, Order, OrderItemTax
from coupon.models import Coupon
from django.contrib.auth import authenticate, login
from django.contrib.auth.models import User
from rest_framework import generics, viewsets, permissions
from rest_framework.authtoken.models import Token

logger = logging.getLogger(__name__)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'username')


class LoginUserSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField()

    def validate(self, data):
        user = authenticate(**data)
        if user and user.is_active:
            return user
        raise serializers.ValidationError("Unable to log in with provided credentials.")


class LoginAPI(generics.GenericAPIView):
    serializer_class = LoginUserSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data
        token, created = Token.objects.get_or_create(user=user)
        login(request, user)
        return Response({
            "user": UserSerializer(user, context={'request': request}).data,
            "token": token.key
        })


class UserAPI(generics.RetrieveAPIView):
    permission_classes = [permissions.IsAuthenticated, ]
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user


class OrderItemTaxSerializer(serializers.ModelSerializer):

    class Meta:
        model = OrderItemTax
        fields = ('tax_class_title', 'tax_class_percent', 'tax_amount', )


class OrderItemSerializer(serializers.ModelSerializer):
    order_item_taxes = OrderItemTaxSerializer(many=True)

    class Meta:
        model = OrderItem
        fields = (
            u'id',
            'title',
            'vendor_product',
            'quantity',
            'price_excl_tax',
            'discount_percent',
            'discounted_price',
            'tax_class',
            'tax_class_title',
            'tax_class_percent',
            'weight_in_grams',
            'total_weight_in_grams',
            'tax_amount',
            'item_total',
            'universal_product_sku',
            'vendor_sku',
            'order_item_taxes',
            'price',
            'hsn_code',
            'hsn_code_title',
        )

        read_only_fields = (
            u'id',
            'created',
            'modified',
            'title',
            'discount_percent',
            'discounted_price',
            'tax_class',
            'weight_in_grams',
            'tax_amount',
            'item_total',
        )


class DeliveryOptionSerializer(serializers.HyperlinkedModelSerializer):
    """
    serializer for DeliveryOption
    """

    class Meta:
        model = DeliveryOption
        fields = ('url', 'id', 'title', 'description', 'percent',)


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
                  'tax_percent', 'state_province',)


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

    # shipping_city = serializers.HyperlinkedRelatedField(view_name='city-detail', read_only=True)
    # billing_city = serializers.HyperlinkedRelatedField(view_name='city-detail', read_only=True)
    # shipping_state = serializers.HyperlinkedRelatedField(view_name='stateprovince-detail', read_only=True)
    # billing_state = serializers.HyperlinkedRelatedField(view_name='stateprovince-detail', read_only=True)
    #
    # vendor = serializers.HyperlinkedRelatedField(view_name='vendor-detail', read_only=True)
    # vendor_state_id = serializers.HyperlinkedRelatedField(view_name='stateprovince-detail', read_only=True)
    #
    # delivery_option = serializers.HyperlinkedRelatedField(view_name='deliveryoption-detail', read_only=True)
    # entry_tax = serializers.HyperlinkedRelatedField(view_name='entrytax-detail', read_only=True)
    # coupon = serializers.HyperlinkedRelatedField(view_name='coupon-detail', read_only=True)
    #
    # vendor_city = serializers.HyperlinkedRelatedField(view_name='city-detail', read_only=True)

    order_items = OrderItemSerializer(many=True)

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
            'status',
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

            'order_items',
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
            'entry_tax_title',
            'entry_tax_percent',
            'entry_tax_amount',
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


@api_view(['GET'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication, BasicAuthentication, SessionAuthentication))
def get_order(request, pk):
    order = get_object_or_404(Order, pk=pk)

    serializer = OrderSerializer(order, context={'request': request, })

    return Response(serializer.data)


class StandardResultsSetPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 100


class OrderViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]
    # TODO Uncomment
    # authentication_classes = (SessionAuthentication, BasicAuthentication,)
    pagination_class = StandardResultsSetPagination
    serializer_class = OrderSerializer
    queryset = Order.objects.filter(status=Order.SUBMITTED).order_by('-id')

    # def get_queryset(self):
    #     return self.request.user.orders.all()

    # def perform_create(self, serializer):
    #     serializer.save(owner=self.request.user)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'username')


class LoginUserSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField()

    def validate(self, data):
        user = authenticate(**data)
        if user and user.is_active:
            return user
        raise serializers.ValidationError("Unable to log in with provided credentials.")


class LoginAPI(generics.GenericAPIView):
    serializer_class = LoginUserSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data
        token, created = Token.objects.get_or_create(user=user)
        login(request, user)
        return Response({
            "user": UserSerializer(user, context={'request': request}).data,
            "token": token.key
        })


class UserAPI(generics.RetrieveAPIView):
    permission_classes = [permissions.IsAuthenticated, ]
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user


class TaxclassSerializer(serializers.HyperlinkedModelSerializer):
    """
    serializer for taxclass
    """

    class Meta:
        model = Taxclass
        fields = ('url', 'title', 'tax_percent',)


class HsnCodeSerializer(serializers.ModelSerializer):
    class Meta:
        model = HsnCode
        fields = (
            u'id',
            'chapter',
            'title',
        )


class ProductSerializer(serializers.HyperlinkedModelSerializer):
    """
    serializer for product
    """

    intra_state_taxes = TaxclassSerializer(many=True)
    inter_state_taxes = TaxclassSerializer(many=True)
    hsn_code = HsnCodeSerializer()

    def get_hsn_code(self, obj):
        if obj.hsn_code:
            return obj.hsn_code.title
        else:
            return ""

    class Meta:
        model = Product
        fields = (
            'title',
            # 'manufacturer',
            # 'brand',
            'sku',
            # 'is_active',
            # 'is_bestseller',
            # 'is_featured',
            # 'quantity',
            # 'detail_description',
            # 'meta_keywords',
            # 'meta_description',
            # 'image',
            # 'image2',
            # 'image3',
            # 'image4',
            # 'image_thumbnail',
            # 'image_thumbnail2',
            # 'image_thumbnail3',
            # 'image_thumbnail4',
            # 'image_caption',
            'weight_in_grams',
            # 'tax_class',
            'hsn_code',
            'intra_state_taxes',
            'inter_state_taxes',
            # 'technical_sheet_filepath',
            # 'brochure_url',
            # 'directions_for_use_url',
            # 'stock_alert_threshold_qty',
            'is_base_product',
            'is_a_product_variant',
            'base_product',
            # 'variants',
            # 'attributes',
            # 'product_categories',
        )


class VendorSerializer(serializers.ModelSerializer):
    """
    serialier for vendor
    """

    class Meta:
        model = Vendor
        fields = (
            "id",
            "title",
            "slug",
            "email",
            "phone_number",
            "addressline1",
            "addressline2",
            "city",
            "state",
            "zipcode",
            "tin",
            "tan",
            "cst",
            "pan_number",
            "gst_registration_no",
            "status",
        )


class ProductStockSummarySerializer(serializers.ModelSerializer):
    # vendor_product = VendorProductSerializer(many=True)
    class Meta:
        model = ProductStockSummary
        fields = (
            "id",
            "vendor_product",
            "quantity"
        )


class VendorProductSerializer(serializers.ModelSerializer):
    product = ProductSerializer()
    vendor = VendorSerializer()

    class Meta:
        model = VendorProduct
        fields = (
            "id",
            # "created",
            # "modified",
            "is_active",
            "price_excl_tax",
            "price_incl_tax",

            "discount_percent",
            "sku",
            # "ranking",
            "vendor",
            "product",
            # "updated_by"

            'get_title',
            'get_discounted_price_incl_tax',

        )


@api_view(['GET'])
@permission_classes((IsAuthenticated, IsAdminUser))
@authentication_classes((TokenAuthentication, BasicAuthentication, SessionAuthentication))
def product_vendors(request, pk):
    vendor_product = get_object_or_404(VendorProduct, pk=pk)

    vendor_products = VendorProduct.objects.filter(product__id=vendor_product.product.id,
                                                   product__is_active=True, is_active=True)

    vendor_product_stock_summary = ProductStockSummary.objects.filter(vendor_product__in=vendor_products)

    vendor_ids = vendor_products.values('vendor_id').distinct()

    vendors = Vendor.objects.filter(id__in=vendor_ids)

    vendors_serializer = VendorSerializer(vendors, many=True, context={'request': request, })
    vendor_product_serializer = VendorProductSerializer(vendor_products, many=True, context={'request': request, })
    vend_prod_stock_serializer = ProductStockSummarySerializer(vendor_product_stock_summary, many=True,
                                                               context={'request': request, })

    return Response({'vendors': vendors_serializer.data, 'products': vendor_product_serializer.data,
                     'vendor_prod_stock_summ': vend_prod_stock_serializer.data})


@api_view(['POST'])
@permission_classes((IsAuthenticated, IsAdminUser))
@authentication_classes((TokenAuthentication, BasicAuthentication, SessionAuthentication))
def order_edit_or_update(request, pk):
    post_order = request.data.get('order', None)
    order_update = request.data.get('order_update', False)
    order = get_object_or_404(Order, pk=pk)

    if post_order and order.order_items.first().vendor_product.id != post_order['order_items'][0]['vendor_product']:

        vendor_product_id = post_order['order_items'][0]['vendor_product']
        quantity = post_order['order_items'][0]['quantity']
        customer_id = post_order['user']

        coupon_code = post_order['coupon_code']
        shipping_state = post_order['shipping_state']
        delivery_option_id = post_order['delivery_option']
        payment_method = post_order['payment_method']
        avail_credit = post_order['avail_credit']

        oi_qs = OrderItem.objects.filter(order=order)
        vendor_product = get_object_or_404(VendorProduct, pk=vendor_product_id)
        customer = get_object_or_404(User, pk=customer_id)

        cart_items = []

        cart = OrderEditDynamicCartItem(vendor_product, quantity, customer)

        cart_items.append(cart)

        carts = get_dynamic_carts_for_order_edit(cart_items=cart_items, customer=customer, coupon_code=coupon_code,
                                                 shipping_state=shipping_state, delivery_option_id=delivery_option_id,
                                                 payment_method=payment_method, avail_credit=avail_credit)

        order, order_items = single_order_item_edit(customer, carts=carts, order=order, oi_qs=oi_qs,
                                                    order_update=order_update)

        order.shipping_name = post_order.get('shipping_name', "")
        order.shipping_address_1 = post_order.get('shipping_address_1', "")
        order.shipping_address_2 = post_order.get('shipping_address_2', "")
        order.shipping_zip = post_order.get('shipping_zip', "")
        order.billing_name = post_order.get('billing_name', "")
        order.billing_address_1 = post_order.get('billing_address_1', "")
        order.billing_address_2 = post_order.get('billing_address_2', "")
        order.billing_zip = post_order.get('billing_zip', "")
        order.comments = post_order.get('comments', "")
        order.coupon_code = post_order.get('coupon_code', "")

        if order_update:
            order.save()

        order_items_serializer = OrderItemSerializer(order_items, many=True, context={'request': request})

        order_serializer = OrderSerializer(order, context={'request': request})

        order_data = order_serializer.data

        order_data['order_items'] = order_items_serializer.data

        return Response(order_data)
    else:
        order_serializer = OrderSerializer(order, context={'request': request})
        order_data = order_serializer.data

        return Response(order_data)


class CouponSerializer(serializers.Serializer):
    coupon_code = serializers.CharField()

    def __init__(self, *args, **kwargs):
        self.user = None
        # self.types = None
        if 'user' in kwargs:
            self.user = kwargs['user']
            del kwargs['user']
        if 'request' in kwargs:
            self.request = kwargs['request']
            del kwargs['request']
        if 'vendor_carts' in kwargs:
            self.vendor_carts = kwargs['vendor_carts']
            del kwargs['vendor_carts']

        super(CouponSerializer, self).__init__(*args, **kwargs)

    def validate_coupon_code(self, value):
        code = value
        try:
            coupon = Coupon.objects.get(coupon_code=code)
        except Coupon.DoesNotExist:
            raise serializers.ValidationError("This code is not valid.")
        self.coupon = coupon

        if self.user is None:  # and coupon.user_limit is not 1:
            # coupons with can be used only once can be used without tracking the user, otherwise there is no chance
            # of excluding an unknown user from multiple usages.
            raise serializers.ValidationError(
                "The server must provide an user to this form to allow you to use this code. Maybe you need to sign in?"
            )

        if coupon.is_redeemed:
            raise serializers.ValidationError("This code has already been redeemed.")

        if coupon.is_customer_redeemed(self.user):
            raise serializers.ValidationError("This code has already been redeemed by your account.")

        # try:  # check if there is a user bound coupon existing
        #     user_coupon = coupon.users.get(user=self.user)
        #     # if user_coupon.redeemed_at is not None:
        #     raise serializers.ValidationError("This code has already been used by your account.")
        # except CouponUser.DoesNotExist:
        #     pass
        #     # if coupon.user_limit is not 0:  # zero means no limit of user count
        #     #     # only user bound coupons left and you don't have one
        #     #     if coupon.user_limit is coupon.users.filter(user__isnull=False).count():
        #     #         raise serializers.ValidationError("This code is not valid for your account.")
        #     #     if coupon.user_limit is coupon.users.filter(redeemed_at__isnull=False).count():  # all coupons redeemed
        #     #         raise serializers.ValidationError("This code has already been used.")

        # if self.types is not None and coupon.type not in self.types:
        #     raise serializers.ValidationError("This code is not meant to be used here.")

        if coupon.campaign_not_started():
            raise serializers.ValidationError("This Coupon Campaign has still not started.")

        if coupon.expired():
            raise serializers.ValidationError("This code is expired.")

        # validate against min order amount ********
        # vendor_qs = Vendor.objects.filter(status='approved')
        # vendor_dict = dict( [ (str(v.id), v) for v in vendor_qs])

        # cart_items = cart2.get_cart_items(self.request)
        # vendor_carts = cart2.group_cart_by_vendor(cart_items,vendor_dict)
        # cart_total = cart2.get_vendor_carts_total(vendor_carts)

        self.applicable_vendors = coupon.applicable_vendors.all()

        applicable_order_amount = decimal.Decimal(0.0)

        # print "applicable_vendors" ,self.applicable_vendors

        for vendor in self.applicable_vendors:
            for cart in self.vendor_carts:
                # print cart.vendor_id
                # print vendor.id
                if str(cart.vendor_id) == str(vendor.id):
                    applicable_order_amount += cart.grand_total

        # print "min_order_amount", coupon.min_order_amount
        # print "applicable_order_amount",applicable_order_amount
        if coupon.min_order_amount > applicable_order_amount:
            raise serializers.ValidationError(
                "This cart's applicable order amount is less than Coupon's minimum order amount.")

        # ************

        return value


@api_view(['POST'])
@permission_classes((IsAuthenticated, IsAdminUser))
@authentication_classes((TokenAuthentication, BasicAuthentication, SessionAuthentication))
def admin_dashboard_validate_coupon_code(request):
    post_order = request.data.get('order', None)

    vendor_product_id = post_order['order_items'][0]['vendor_product']
    quantity = post_order['order_items'][0]['quantity']
    customer_id = post_order['user']

    coupon_code = post_order['coupon_code']
    shipping_state = post_order['shipping_state']
    delivery_option_id = post_order['delivery_option']
    payment_method = post_order['payment_method']
    avail_credit = post_order['avail_credit']

    vendor_product = get_object_or_404(VendorProduct, pk=vendor_product_id)
    customer = get_object_or_404(User, pk=customer_id)

    cart_items = []

    cart = OrderEditDynamicCartItem(vendor_product, quantity, customer)

    cart_items.append(cart)

    vendor_qs = Vendor.objects.filter(status='approved')
    vendor_dict = dict([(str(v.id), v) for v in vendor_qs])

    vendor_cart = get_dynamic_carts_for_order_edit(cart_items=cart_items, customer=customer, coupon_code=coupon_code,
                                                   shipping_state=shipping_state, delivery_option_id=delivery_option_id,
                                                   payment_method=payment_method, avail_credit=avail_credit)

    serializer = CouponSerializer(data={'coupon_code': coupon_code, }, user=customer, request=request,
                                  vendor_carts=vendor_cart.vendor_carts)

    if serializer.is_valid():
        cart_info = {}

        try:
            cart_total = decimal.Decimal(0)
            coupon_discount = decimal.Decimal(0)
            for v_cart in vendor_cart.vendor_carts:
                cart_total += v_cart.grand_total
                coupon_discount += v_cart.coupon_discount_amount

            cart_info['cart_total'] = catalog_filters.currency(cart_total)
            cart_info['coupon_discount'] = catalog_filters.currency(coupon_discount)
            cart_info['status'] = "Coupon Code Valid"
            cart_info['valid'] = True

        except Coupon.DoesNotExist:
            # print "coupon_code does not exist-%s" % coupon_code
            pass
        else:
            pass
        finally:
            pass

        return Response(cart_info)
    else:
        print(serializer.errors)
        return Response({'status': "Not Valid, Please Enter Valid Coupon Code!!!", 'valid': False})
