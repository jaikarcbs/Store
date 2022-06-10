import decimal
from django.shortcuts import get_object_or_404, redirect, render

from catalog.models import (IntraStateTax, Product, ProductStockSummary,
                            UsualShippingTime, Vendor, VendorProduct,Brand,VendorZipCode)
from catalog.templatetags import catalog_filters
from coupon.models import Coupon, CouponUser
from django.contrib.auth import authenticate, login
from django.contrib.auth.forms import PasswordResetForm
from django.contrib.auth.models import User
from django.db import transaction
from myutils.rest_utils import DefaultsMixin
from objdict import ObjDict
from rest_framework import (generics, permissions, routers, serializers,
                            status, viewsets)
from rest_framework.authentication import (BasicAuthentication,
                                           SessionAuthentication,
                                           TokenAuthentication)
from rest_framework.authtoken.models import Token
# from catalog.viewsets import VendorProductSerializer
# from catalog.viewsets import VendorProductSerializer
from rest_framework.decorators import (api_view, authentication_classes,
                                       permission_classes)
from rest_framework.generics import GenericAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from . import cart2
from .models import CartItem
import logging
logger = logging.getLogger(__name__)
from wishlist.models import Wishlist, WishlistItem
from django.contrib import messages
from django.http import Http404

# from myutils.preffered_vendors import get_preferred_vendors

# from catalog.catalog_helper import build_category_structures
# from snippets.models import Snippet
# from snippets.serializers import SnippetSerializer


# sort order related constants********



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

class BrandInfoSerializer(serializers.ModelSerializer):

    class Meta:
        model = Brand
        fields = ('id','title',)

class ProductSerializer(serializers.ModelSerializer):
    brand_info = BrandInfoSerializer()

    class Meta:
        model = Product
        fields = (
            'id',
            'title',
            'brand_info',
            'image',
            'image2',
        )

class VendorInfoSerializer(serializers.ModelSerializer):
    # city = serializers.SerializerMethodField()

    # def get_city(self, obj):
    #     if obj.city:
    #         return obj.city.name

    class Meta:
        model = Vendor
        fields = ('id','title','city_name','zipcode',)

class CartItemVendorProductSerializer(serializers.ModelSerializer):
    """
    serializer for vendor product
    """
    product = ProductSerializer()
    vendor = VendorInfoSerializer()
    discounted_price_incl_tax = serializers.SerializerMethodField()
    is_product_in_stock = serializers.SerializerMethodField()
    price_excl_tax = serializers.SerializerMethodField()
    from_days = serializers.SerializerMethodField()
    to_days = serializers.SerializerMethodField()

    def get_is_product_in_stock(self, obj):
        qs = obj.stock_summary.all()
        if qs:
            return qs[0].quantity > 0

        return False

    def get_from_days(self, obj):
        from_days = None
        try:
            usualshippingtime = UsualShippingTime.objects.get(vendor_product_id=obj.id)
            from_days = usualshippingtime.from_days
        except UsualShippingTime.DoesNotExist:
            pass
        return from_days

    def get_to_days(self, obj):
        to_days = None
        try:
            usualshippingtime = UsualShippingTime.objects.get(vendor_product_id=obj.id)
            to_days = usualshippingtime.to_days
        except UsualShippingTime.DoesNotExist:
            pass
        return to_days

    def get_price_excl_tax(self, obj):

        # tax setup *****
        intra_state_taxes = IntraStateTax.objects.filter(product_id=obj.product_id).select_related('tax_class')
        # inter_state_taxes =InterStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')

        tax_classes = []
        if intra_state_taxes:
            tax_classes = [t.tax_class for t in intra_state_taxes]

        obj.set_tax_classes(tax_classes)

        return obj.get_price_excl_tax()

    def get_discounted_price_incl_tax(self, obj):
        return obj.get_discounted_price_incl_tax()


    class Meta:
        model = VendorProduct
        fields = ('id', 'url', 'vendor', 'from_days', 'to_days', 'product',
                  'price_excl_tax', 'price_incl_tax', 'discount_percent', 'discounted_price_incl_tax', 'sku',
                  'is_product_in_stock',)




# Serializers define the API representation.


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
            raise serializers.ValidationError("This coupon code is not valid.")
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
            raise serializers.ValidationError("This coupon code is expired.")

        # validate against min order amount ********
        # vendor_qs = Vendor.objects.filter(status='approved')
        # vendor_dict = dict( [ (str(v.id), v) for v in vendor_qs])

        # cart_items = cart2.get_cart_items(self.request)
        # vendor_carts = cart2.group_cart_by_vendor(cart_items,vendor_dict)
        # cart_total = cart2.get_vendor_carts_total(vendor_carts)

        self.applicable_vendors = coupon.applicable_vendors.all()
        applicable_order_amount = decimal.Decimal(0.0)
        for vendor in self.applicable_vendors:
            for cart in self.vendor_carts:
                # print cart.vendor_id
                # print vendor.id
                if str(cart.vendor_id) == str(vendor.id):
                    applicable_order_amount += cart.total

        if coupon.min_order_amount > applicable_order_amount:
            raise serializers.ValidationError("This cart's applicable order amount is less than Coupon's minimum order amount.")

        return value


class CartItemSerializer(serializers.ModelSerializer):

    vendor_product = CartItemVendorProductSerializer()
    line_count = serializers.SerializerMethodField()
    save_amount = serializers.SerializerMethodField()
    is_product_in_stock = serializers.SerializerMethodField()

    def get_line_count(self, obj):
        if obj.vendor_product.discount_percent > 0:
            return obj.quantity * obj.vendor_product.get_discounted_price_incl_tax()
        else:
            return obj.quantity * obj.vendor_product.price_incl_tax

    def get_save_amount(self, obj):
        if obj.vendor_product.discount_percent > 0:
            return (obj.vendor_product.price_incl_tax - obj.vendor_product.get_discounted_price_incl_tax())*obj.quantity
    
    def get_is_product_in_stock(self, obj):
        qs = obj.vendor_product.stock_summary.all()
        if qs:
            return qs[0].quantity > 0

        return False

    class Meta:
        model = CartItem
        fields = (
            'id',
            'user',
            'cart_id',
            'quantity',
            'vendor_product',
            'line_count',
            'save_amount',
            'is_product_in_stock'

        )


class AddCartItemSerializer(serializers.ModelSerializer):

    class Meta:
        model = CartItem
        fields = (
            'cart_id',
            'quantity',
            'vendor_product',
            'user',

        )

        read_only_fields = ('cart_id', 'user',)

    def validate(self, data):
        """
        validate if we have enought stock
        """
        vendor_product = data.get('vendor_product', None)
        quantity = data.get('quantity', 0)

        if int(quantity) > 0:
            qty_to_add = int(quantity)
            stock_qs = ProductStockSummary.objects.filter(vendor_product=vendor_product)
            if stock_qs:
                if stock_qs.first().quantity < qty_to_add:
                    # msg= str(NotEnoughProductStockWithVendorError(\
                    #     cart_item.vendor_product.product, cart_item.vendor_product.vendor))
                    raise serializers.ValidationError("Not Enough Stock for vendor_product - %s" % vendor_product)

        return data

   

    def create(self, validated_data):
        quantity = validated_data.get('quantity', 0)
        vendor_product = validated_data.get('vendor_product', None)
        user = validated_data.get('user', None)

        if int(quantity) > 0:
            qty_to_add = int(quantity)
            stock_qs = ProductStockSummary.objects.filter(vendor_product=vendor_product)
            if stock_qs:
                if stock_qs.first().quantity < qty_to_add:
                    # msg= str(NotEnoughProductStockWithVendorError(\
                    #     cart_item.vendor_product.product, cart_item.vendor_product.vendor))
                    raise serializers.ValidationError("Not Enough Stock for vendor_product - %s" % vendor_product)
        
        cart = None
        try:
            cart = CartItem.objects.get(user=user, is_buy_now=False, vendor_product=vendor_product)
        except CartItem.DoesNotExist:
            pass
            
        if cart:
            if vendor_product and int(quantity) >0: 
                cart.quantity=quantity
                cart.save()
            elif vendor_product and int(quantity) == 0:
                cart.delete()
        else:
            cart = CartItem(**validated_data)
            cart.save()

        return cart



# @api_view(['POST', 'GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
# def get_cart_List(request):

#     coupon_code = request.data.get('coupon_code')

#     # validate cart_id *****
#     cart_id = None
#     cart_item_qs = CartItem.objects.filter(user__username=request.user, is_buy_now=False).order_by('-created')
#     for i in cart_item_qs[:1]:
#         cart_id = i.cart_id

#     vendor_qs = Vendor.objects.filter(status='approved')
#     vendor_dict = dict([(str(v.id), v) for v in vendor_qs])

#     cart_items = cart2.get_cart_items_by_cartid(cart_id)

#     serializer = CartItemSerializer(cart_items, many=True, context={'request': request, })

#     vendor_carts = cart2.group_cart_by_vendor(cart_items, vendor_dict)
#     # cart_total = cart2.get_vendor_carts_total(vendor_carts)

#     if coupon_code:

#         coupon_serializer = CouponSerializer(data={'coupon_code': coupon_code, }, user=request.user, request=request, vendor_carts=vendor_carts)

#         if coupon_serializer.is_valid():

#             try:
#                 coupon = Coupon.objects.get(coupon_code=coupon_code)
#                 vendor_carts = cart2.group_cart_by_vendor(cart_items, vendor_dict, coupon)

#             except Coupon.DoesNotExist:
#                 # print "coupon_code does not exist-%s" % coupon_code
#                 pass
#                 # raise
#             else:
#                 pass
#             finally:
#                 pass

#         else:

#             return Response(coupon_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

#     cart_info = {}

#     cart_total = decimal.Decimal(0)
#     coupon_discount = decimal.Decimal(0)
#     shipping_charges = decimal.Decimal(0)
#     subtotal = decimal.Decimal(0)

#     for v_cart in vendor_carts:
#         subtotal += v_cart.subtotal
#         cart_total += v_cart.total
#         coupon_discount += v_cart.coupon_discount_amount
#         shipping_charges += v_cart.shipping_charges

#     cart_info['subtotal'] = catalog_filters.currency(subtotal)
#     cart_info['cart_total'] = catalog_filters.currency(cart_total)
#     cart_info['coupon_discount'] = catalog_filters.currency(coupon_discount)
#     cart_info['shipping_charges'] = catalog_filters.currency(shipping_charges)
#     cart_info["cart_items"] = serializer.data
#     cart_info["cart_id"] = cart_id

#     return Response(cart_info)


# @api_view(['GET','POST'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,BasicAuthentication,SessionAuthentication))
# def create_cart2(request):
#     """
#     create cart

#     input json-
#         {
#         "coupon_code":"YLKF0Q",
#         "items": [ { "quantity": 1, "vendor_product": 203 },
#                      { "quantity": 1, "vendor_product": 198 } ]
#         }
#     """
#     cart_id = None
#     cart = CartItem.objects.filter(user__username=request.user, is_buy_now=False).order_by('-created')
#     if cart:
#         cart_id = cart.first().cart_id

#     if request.method == 'GET':
#         vendor_qs = Vendor.objects.filter(status='approved')
#         vendor_dict = dict([(str(v.id), v) for v in vendor_qs])
#         cart_items = cart2.get_cart_items_by_cartid(cart_id)
#         serializer = CartItemSerializer(cart_items, many=True, context={'request': request, })
#         vendor_carts = cart2.group_cart_by_vendor(cart_items, vendor_dict)

#         cart_info = get_cart_info(cart_id,vendor_carts)
#         cart_info["cart_items"] = serializer.data
#         return Response(cart_info) 

#     if request.method == 'POST':
#         # get cartid
#         # cart = CartItem.objects.filter(user__username=request.user, is_buy_now=False)
#         # cart_id = None
#         if not cart_id:
#         #     cart_id = cart.first().cart_id
#             cart_id = cart2._generate_cart_id()

#         # add item to cart ***
#         cartitems = request.data.get("items", None)
#         coupon_code = request.data.get('coupon_code', None)

#         serializer = AddCartItemSerializer(data=cartitems, many=True)
#         # print serializer.instance
#         if serializer.is_valid(raise_exception=True):
#             for cart in cartitems:
#                 vp_id = cart.get('vendor_product')
#                 quantity = cart.get('quantity')
#                 cart_item = None
#                 try:
#                     cart_item = CartItem.objects.get(user=request.user, is_buy_now=False, vendor_product_id=vp_id)
#                 except CartItem.DoesNotExist:
#                     pass
                    
#                 if cart_item:
#                     if vp_id and int(quantity)>0: 
#                         cart_item.quantity=quantity
#                         cart_item.save()
#                     elif vp_id and int(quantity) == 0:
#                         cart_item.delete()
#                 else:
#                     serializer.save(cart_id=cart_id, user=request.user)

#             vendor_qs = Vendor.objects.filter(status='approved')
#             vendor_dict = {str(v.id): v for v in vendor_qs}
#             cart_items = CartItem.objects.select_related('vendor_product').select_related('vendor_product__vendor').select_related('vendor_product__product').filter(cart_id=cart_id)
#             cartitem_serializer = CartItemSerializer(cart_items, many=True, context={'request': request, })
#             vendor_carts = cart2.group_cart_by_vendor(cart_items, vendor_dict)
#             # cart_total = cart2.get_vendor_carts_total(vendor_carts)
#             if coupon_code:
#                 coupon_serializer = CouponSerializer(data={'coupon_code': coupon_code, }, user=request.user, request=request, vendor_carts=vendor_carts)
#                 if coupon_serializer.is_valid():
#                     try:
#                         coupon = Coupon.objects.get(coupon_code=coupon_code)
#                         vendor_carts = cart2.group_cart_by_vendor(cart_items, vendor_dict, coupon)

#                     except Coupon.DoesNotExist:
#                         msg = "coupon_code does not exist-%s" % coupon_code
#                         raise serializers.ValidationError(msg)
#                         # raise
#                 else:
#                     return Response(coupon_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

#             cart_info = get_cart_info(cart_id,vendor_carts)
#             cart_info["cart_items"] = cartitem_serializer.data
#             return Response(cart_info, status=status.HTTP_201_CREATED)

#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)



def get_cart_info(cart_id,vendor_carts):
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

    cart_info["cart_id"] = cart_id
    cart_info['subtotal'] = subtotal
    cart_info['coupon_discount'] = coupon_discount
    cart_info['cart_total'] = cart_total
    cart_info['shipping_charges'] = shipping_charges
    return cart_info

def add_to_cart_from_api(request,vendor_product,quantity):
    # get products in cart **************
    cart_products = cart2.get_cart_items(request)

    # validate if enough stock exists for prod to add to cart***
    qty_to_add = int(quantity)
    for cart_item in cart_products:
        if cart_item.vendor_product_id == vendor_product.id :
            qty_to_add += cart_item.quantity

    stock_qs=ProductStockSummary.objects.filter(vendor_product = vendor_product)
    if stock_qs:
        if stock_qs.first().quantity < qty_to_add:
            no_stock = cart2.NotEnoughProductStockWithVendorError(vendor_product.product, vendor_product.vendor)
            # return Response({"error":no_stock},status=status.HTTP_400_BAD_REQUEST)
            raise serializers.ValidationError({"error":no_stock})
    # check to see if item is already in cart *************
    # if present augument the qty
    product_in_cart = False
    for cart_item in cart_products:
        if cart_item.vendor_product_id == vendor_product.id :
            cart_item.augment_quantity(quantity)
            product_in_cart = True

    # else add the item to cart ***************************
    if not product_in_cart:
        # create and save a new cart item
        ci = CartItem()
        ci.vendor_product= vendor_product
        ci.quantity = quantity
        ci.cart_id = cart2._cart_id(request)

        if request.user.is_authenticated:
            ci.user= request.user

        ci.save()



@api_view(['GET','POST'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,BasicAuthentication,SessionAuthentication))
def create_cart(request):
    """create_cart --- api
    input json-

    {
    "cart":  {
    "coupon_code" :null,
    "items": [ { "quantity": 1, "vendor_product": 203 },
                 { "quantity": 1, "vendor_product": 198 } ]
    }
    }
    """
    try:
        user = request.user
        exist_items = []
        cart_id = None
        if request.user.is_authenticated:
            exist_items=CartItem.objects.filter(user=user)
        else:
            exist_items = cart2.get_cart_items(request, cart_id)

        if exist_items:
            cart_id = exist_items.first().cart_id
        else:
            cart_id = cart2._cart_id(request)

        exist_item_dict = {exist_item.vendor_product.id: exist_item  for exist_item in exist_items}
        cart_status =status.HTTP_200_OK
        if exist_items:
            cart_id = exist_items.first().cart_id

        vendor_qs = Vendor.objects.filter(status='approved')
        vendor_dict = dict([(str(v.id), v) for v in vendor_qs])
        # cart_items = cart2.get_cart_items_by_cartid(cart_id)
        cart_items = cart2.get_cart_items(request, cart_id)

        vendor_carts = cart2.group_cart_by_vendor(cart_items, vendor_dict)

        cart = request.data.get('cart', None)
        if cart:
            coupon_code = cart.get('coupon_code', None)
            items = cart.get("items", None)
            item_dict = {item.get('vendor_product'):item  for item in items}
            vp_ids= [item.get('vendor_product') for item in items]
            new_cart_set = set(vp_ids)
           
            exist_cart_set = set( [item.vendor_product.id for item in exist_items])

            items_to_add = new_cart_set - exist_cart_set
            items_to_remove = exist_cart_set - new_cart_set
            items_to_upd = new_cart_set - items_to_add.union(items_to_remove)
            # print(items_to_remove,items_to_upd,'----------------',items_to_add)
            # add items to cart
            if items_to_add:
                for vp_id in list(items_to_add):
                    item =item_dict.get(vp_id)
                    quantity = item.get('quantity')
                    vp = get_object_or_404(VendorProduct, id=vp_id)
                    add_cart = add_to_cart_from_api(request,vp,quantity)
                    # if request.user.is_authenticated:
                    #     CartItem.objects.create(user=user, cart_id=cart_id, vendor_product=vp,quantity=quantity)
                    # else:
                    #     CartItem.objects.create(cart_id=cart_id, vendor_product=vp,quantity=quantity)
                    
                    cart_status =status.HTTP_201_CREATED

            # remove items from cart
            if items_to_remove:
                CartItem.objects.filter(vendor_product_id__in=list(items_to_remove))

            # upd items
            if items_to_upd:
                for vp_id in list(items_to_upd):
                    new_item =item_dict.get(vp_id)
                    vendor_product = new_item.get('vendor_product')
                    quantity = new_item.get('quantity')
                    exist_item = exist_item_dict.get(vp_id)

                    stock_qs=ProductStockSummary.objects.filter(vendor_product = vendor_product)
                    if stock_qs:
                        if stock_qs.first().quantity < quantity:
                            msg = "%s-%s - Product does not have enough stock" %(exist_item.vendor_product.product.title,exist_item.vendor_product.vendor.title)
                            raise serializers.ValidationError({"error":msg})

                    exist_item.quantity = quantity
                    exist_item.save()
                    cart_status =status.HTTP_201_CREATED

            # print(cart_id,quantity)
            # remove items having quantity <= 0
            CartItem.objects.filter(quantity__lte=0, cart_id = cart_id).delete()
            # cart_items =CartItem.objects.filter(cart_id = cart_id)
            # cart_items = cart2.get_cart_items_by_cartid(cart_id)
            cart_items = cart2.get_cart_items(request, cart_id)

            # vendor_carts = cart2.group_cart_by_vendor(cart_items, vendor_dict)
            if coupon_code:
                if request.user.is_authenticated:
                    coupon_serializer = CouponSerializer(data={'coupon_code': coupon_code, }, user=user, request=request, vendor_carts=vendor_carts)
                else:
                    coupon_serializer = CouponSerializer(data={'coupon_code': coupon_code, }, request=request, vendor_carts=vendor_carts)
                if coupon_serializer.is_valid(raise_exception=True):
                    try:
                        coupon = Coupon.objects.get(coupon_code=coupon_code)
                        vendor_carts = cart2.group_cart_by_vendor(cart_items, vendor_dict, coupon)

                    except Coupon.DoesNotExist:
                        msg = "coupon_code does not exist-%s" % coupon_code
                        raise serializers.ValidationError(msg)
                        # raise
                else:
                    return Response(coupon_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        
        cart_items_resp = None
        if request.user.is_authenticated:
            cart_items_resp=CartItem.objects.filter(user=user)
        else:
            cart_items_resp = cart2.get_cart_items(request, cart_id)

        serializer = CartItemSerializer(cart_items_resp, many=True, context={'request': request, })
        
        vendor_carts = cart2.group_cart_by_vendor(cart_items_resp, vendor_dict)
        cart_info = get_cart_info(cart_id,vendor_carts)
        save_total = 0
        for cart_item in cart_items_resp:
            if cart_item.vendor_product.discount_percent > 0:
                save_total += (cart_item.vendor_product.price_incl_tax - cart_item.vendor_product.get_discounted_price_incl_tax())*cart_item.quantity
        cart_info["total_save_amount"] = save_total
        cart_info["cart_items"] = serializer.data
        return Response(cart_info,status=cart_status)
    except Exception as e:
        import traceback; traceback.print_exc();
        logger.exception("unexpected error!")
        raise e



# post api/cart/<cart_id>/apply_coupon/<coupon_coode>/


# @api_view(['POST'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
# def apply_coupon_to_cart(request, cart_id):
#     coupon_code = request.data.get("coupon_code", None)

#     vendor_qs = Vendor.objects.filter(status='approved')
#     vendor_dict = dict([(str(v.id), v) for v in vendor_qs])

#     cart_items = cart2.get_cart_items_by_cartid(cart_id)

#     vendor_carts = cart2.group_cart_by_vendor(cart_items, vendor_dict)
#     # cart_total = cart2.get_vendor_carts_total(vendor_carts)

#     serializer = CouponSerializer(data={'coupon_code': coupon_code, }, user=request.user, request=request, vendor_carts=vendor_carts)

#     if serializer.is_valid(raise_exception=True):

#         cart_info = {}

#         # coupon_code=form.cleaned_data.get('coupon_code', None)
#         # if coupon_code:
#         try:
#             coupon = Coupon.objects.get(coupon_code=coupon_code)
#             vendor_carts = cart2.group_cart_by_vendor(cart_items, vendor_dict, coupon)

#             cart_total = decimal.Decimal(0)
#             coupon_discount = decimal.Decimal(0)
#             for v_cart in vendor_carts:
#                 cart_total += v_cart.total
#                 coupon_discount += v_cart.coupon_discount_amount

#             cart_info['cart_total'] = cart_total
#             cart_info['coupon_discount'] = coupon_discount

#         except Coupon.DoesNotExist:
#             # print "coupon_code does not exist-%s" % coupon_code
#             pass
#             # raise
#         else:
#             pass
#         finally:
#             pass

#         # return HttpResponse(json.dumps(cart_info))
#         return Response(cart_info)

#     else:

#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)




# @api_view(['POST'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
# def update_cart(request, cart_id):
#     """
#     /api/cart/<cart_id>/update/

#     replace cart

#     input json-
#         {
#         "items": [
#             { "quantity": 1, "vendor_product": 203 },
#              { "quantity": 1, "vendor_product": 198 }
#           ]
#         }


#     output json:
#         [
#           {
#             "cart_id": "6ErN^kwzrHRDF%&Ilx4)mSI*(&QK(b0(#6f^eXxrsDoMg48mZT",
#             "quantity": 1,
#             "vendor_product": 203,
#             "user": 4
#           },
#           {
#             "cart_id": "6ErN^kwzrHRDF%&Ilx4)mSI*(&QK(b0(#6f^eXxrsDoMg48mZT",
#             "quantity": 1,
#             "vendor_product": 198,
#             "user": 4
#           }
#         ]
#     """

#     # cart_id = cart2._generate_cart_id()
#     cartitems = request.data.get("items", None)
#     for cart in cartitems:
#         try:
#             cart_item = CartItem.objects.get(user=request.user, is_buy_now=False, vendor_product_id=cart.get('vendor_product'))
#             cart_item.quantity = cart.get('quantity')
#             cart_item.save()
#         except CartItem.DoesNotExist:
#             pass


#         coupon_code = request.data.get('coupon_code')
        
#         # validate cart_id *****

#         vendor_qs = Vendor.objects.filter(status='approved')
#         vendor_dict = dict([(str(v.id), v) for v in vendor_qs])

#         cart_items = cart2.get_cart_items_by_cartid(cart_id)
#         cartitem_serializer = CartItemSerializer(cart_items, many=True, context={'request': request, })

#         vendor_carts = cart2.group_cart_by_vendor(cart_items, vendor_dict)
#         # cart_total = cart2.get_vendor_carts_total(vendor_carts)

#         if coupon_code:

#             coupon_serializer = CouponSerializer(data={'coupon_code': coupon_code, }, user=request.user, request=request, vendor_carts=vendor_carts)

#             if coupon_serializer.is_valid(raise_exception=True):

#                 # coupon_code=form.cleaned_data.get('coupon_code', None)
#                 # if coupon_code:
#                 try:
#                     coupon = Coupon.objects.get(coupon_code=coupon_code)
#                     vendor_carts = cart2.group_cart_by_vendor(cart_items, vendor_dict, coupon)

#                 except Coupon.DoesNotExist:
#                     # print "coupon_code does not exist-%s" % coupon_code
#                     pass
#                     # raise
#                 else:
#                     pass
#                 finally:
#                     pass
#             else:
#                 return Response(coupon_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

#         cart_info = {}
#         cart_total = decimal.Decimal(0)
#         coupon_discount = decimal.Decimal(0)
#         shipping_charges = decimal.Decimal(0)
#         subtotal = decimal.Decimal(0)

#         for v_cart in vendor_carts:
#             subtotal += v_cart.subtotal
#             cart_total += v_cart.total
#             coupon_discount += v_cart.coupon_discount_amount
#             shipping_charges += v_cart.shipping_charges

#         cart_info['subtotal'] = catalog_filters.currency(subtotal)
#         cart_info['cart_total'] = catalog_filters.currency(cart_total)
#         cart_info['coupon_discount'] = catalog_filters.currency(coupon_discount)
#         cart_info['shipping_charges'] = catalog_filters.currency(shipping_charges)
#         cart_info["cart_items"] = cartitem_serializer.data
#         cart_info["cart_id"] = cart_id

#         return Response(cart_info, status=status.HTTP_201_CREATED)
#         # return Response(serializer.data, status=status.HTTP_201_CREATED)

#     return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# class CartItemlistSerializer(serializers.ModelSerializer):

#     # vendor_product = VendorProductSerializer()

#     class Meta:
#         model = CartItem
#         fields = (
#             'id',
#             'cart_id',
#             'quantity',
#             'vendor_product',
#             'user',
#         )

#         read_only_fields = ('cart_id', 'user',)


# @api_view(['GET', 'DELETE'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,BasicAuthentication,SessionAuthentication))
# def delete_cartitem(request, pk):

#     cart_items = None
#     try:
#         cart_items = CartItem.objects.get(user__username=request.user, pk=pk)
#     except CartItem.DoesNotExist:
#         raise Http404

#     if request.method == 'GET':
#         serializer = CartItemlistSerializer(cart_items, context={'request': request, })
#         return Response(serializer.data)

#     elif request.method == 'DELETE':
#         cart_item = CartItem.objects.get(pk=pk, user=request.user)
#         cart_item.delete()
#         return Response(status=status.HTTP_204_NO_CONTENT)


class EmailSerializer(serializers.Serializer):
    email = serializers.EmailField()

class reset_password_request_token(GenericAPIView):

    serializer_class = EmailSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data['email']

        try:
            user = User.objects.get(email=email)
            form = PasswordResetForm({'email': user.email})
            if form.is_valid():
                form.save(email_template_name='registration/password_reset_email.html')
            return Response({'status': 'Ok','message':'We have sent a mail to the email address, Please check your mail.'})
        except User.DoesNotExist:
            return Response({'email': 'This email does not exist'}, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
def replace_cart_item(request):
    """
    /api/replace_cart_item/

    input json:
        {"vendor_id":1,"product_slug":"neelam-mango","quantity":4}

    output json:
       {
            "message": "Successfully Updated the cart",
            "cart_item": {
                "name": "Neelam Mango-acme ltd.",
                "quantity": 4
            }
        }
    """
    vendor_id = request.data.get("vendor_id")
    product_slug = request.data.get("product_slug")
    quantity = request.data.get("quantity")
    print(vendor_id , product_slug, quantity)
    cart_info = {}
    if settings.ECOMM_COUNTRY == "UK":
        serviceable=get_servicable_vendors(request,vendor_id)
        if not serviceable:
            errors_dict = {}
            e2 = "Product Is Not Serviceable To The Entered Postcode."
            errors_dict['messages'] = e2
            return Response(errors_dict)
    try:
        cart_item = CartItem.objects.get(cart_id=cart2._cart_id(request), is_buy_now=False, vendor_product__vendor_id=vendor_id, vendor_product__product__slug=product_slug)
        cart_item.quantity = quantity
        cart_item.save()
    except CartItem.DoesNotExist as e:
        vendor_product = None
        try:
            vendor_product = VendorProduct.objects.get(vendor_id=vendor_id, product__slug=product_slug)
        except Exception as e:
            print(e)
            raise e
        cart_item = CartItem.objects.create(cart_id=cart2._cart_id(request), is_buy_now=False, vendor_product=vendor_product,quantity=quantity)
    cart_info["message"] = "Successfully Updated the cart"
    cart_info["cart_item"] = {"name":cart_item.vendor_product.get_title(), "quantity":cart_item.quantity}

    return Response(cart_info, status=status.HTTP_201_CREATED)
    


from catalog.views import get_servicable_vendors
from django.conf import settings

class NewAddCartItemSerializer(serializers.Serializer):
    quantity = serializers.IntegerField(required=True)
    vendor_id = serializers.IntegerField(required=True)
    product_slug = serializers.CharField(required=True)
    postcode = serializers.CharField(required=False)

    def create(self, validated_data):
        quantity = validated_data.get('quantity')
        vendor_id = validated_data.get('vendor_id')
        product_slug = validated_data.get('product_slug')
        postcode = validated_data.get('postcode')
        request = self.context.get('request')
        # print(validated_data,'validated_data')
        if settings.ECOMM_COUNTRY == "UK":
            serviceable = False
            if Vendor.objects.filter(id=vendor_id,all_postcode=True).exists():
                serviceable = True
            else:
                postcodes_split = str(postcode).split(" ")
                outcode = postcodes_split[0]
                serviceable= VendorZipCode.objects.filter(outward_code__iexact=outcode,vendor__id=vendor_id).exists()

            if not serviceable:
                raise serializers.ValidationError({"error":"Product Is Not Serviceable To The Entered Postcode."})

        cart_items = {}
        vendor_product=None
        try:
            vendor_product = VendorProduct.objects.\
                select_related('product').select_related('vendor').\
                get(product__slug=product_slug, vendor_id=vendor_id, product__is_active=True, is_active=True)
        except Exception as e:
            raise serializers.ValidationError({"error":"VendorProduct Does Not Exist"})

        # get products in cart **************
        cart_products = cart2.get_cart_items(request)
        # validate if enough stock exists for prod to add to cart***
        qty_to_add = int(quantity)
        for cart_item in cart_products:
            if cart_item.vendor_product_id == vendor_product.id :
                qty_to_add += cart_item.quantity

        stock_qs=ProductStockSummary.objects.filter(vendor_product = vendor_product)
        if stock_qs:
            if stock_qs.first().quantity < qty_to_add:
                raise serializers.ValidationError({"error":"Product does not have enough stock"})

        product_in_cart = False
        for cart_item in cart_products:
            if cart_item.vendor_product_id == vendor_product.id :
                if quantity == 0:
                    cart_item.delete()
                else:
                    cart_item.update_quantity(quantity)
                #     cart_item.update_quantity(quantity)
                # else:
                #     cart_item.augment_quantity(quantity)
                product_in_cart = True

        # else add the item to cart ***************************
        if not product_in_cart:
            # create and save a new cart item
            cart_items = CartItem()
            cart_items.vendor_product= vendor_product
            cart_items.quantity = quantity
            cart_items.cart_id = cart2._cart_id(request)

            if request.user.is_authenticated:
                cart_items.user= request.user

            cart_items.save()

        return validated_data


@api_view(['GET','POST'])
def add_to_cart_api(request):
    ''' request_body

    {"vendor_id":1,"product_slug":"product-1","quantity":1,"postcode":"ha2 9nh"}

    or
    
    {"vendor_id":14,"product_slug":"apple-shimla-fresh-foods","quantity":1,"postcode":"ha2 9nh"}
    '''
    if request.method == "GET":
        try:
            return Response({})
        except Exception as e:
            import traceback; traceback.print_exc();
            logger.exception("unexpected error!")
            raise e
    

    elif request.method == "POST":
        serializer = NewAddCartItemSerializer(data=request.data,context={'request': request})
        # vendor_id = request.data.get('vendor_id',None)
        # if settings.ECOMM_COUNTRY == "UK":
        #     serviceable=get_servicable_vendors(request,vendor_id)
        #     print(serviceable,'asssssssssss')
        #     if not serviceable:
        #         errors_dict = {}
        #         e2 = "Product Is Not Serviceable To The Entered Postcode."
        #         errors_dict['messages'] = e2
        #         return Response(errors_dict)
        if serializer.is_valid(raise_exception=True):
            serializer.save()
            return Response({"quantity":serializer.data.get('quantity',0)}, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(["GET"])
def get_cart_items(request,cart_id):
    try:
        if request.method == 'GET':
            # cart_items = cart2.get_cart_items(request, cart_id)
            vendor_qs = Vendor.objects.filter(status='approved')
            vendor_dict = dict([(str(v.id), v) for v in vendor_qs])
            cart_items = cart2.get_cart_items_by_cartid(cart_id)
            serializer = CartItemSerializer(cart_items, many=True, context={'request': request, })
            vendor_carts = cart2.group_cart_by_vendor(cart_items, vendor_dict)
            cart_info = get_cart_info(cart_id,vendor_carts)
            cart_info["cart_items"] = serializer.data
            save_total = 0
            for cart_item in cart_items:
                if cart_item.vendor_product.discount_percent > 0:
                    save_total += (cart_item.vendor_product.price_incl_tax - cart_item.vendor_product.get_discounted_price_incl_tax())*cart_item.quantity
            cart_info["total_save_amount"] = save_total
            cart_info["cart_count"] = len(cart_items)
            cart_info["cart_items"] = serializer.data
            return Response(cart_info,status=status.HTTP_200_OK)
    except Exception as e:
        import traceback; traceback.print_exc();
        logger.exception("unexpected error!")
        raise e


# move to wishlist
def get_single_item(request, item_id, cust_cart_id=None):
    item=None
    if not cust_cart_id:
        try:
            item=CartItem.objects.\
                select_related('vendor_product').\
                select_related('vendor_product__product').\
                select_related('vendor_product__vendor').get(id = item_id, cart_id= _cart_id(request))
        except CartItem.DoesNotExist:
            pass
    else:
        try:
            item=CartItem.objects.\
                select_related('vendor_product').\
                select_related('vendor_product__product').\
                select_related('vendor_product__vendor').get(id = item_id, cart_id= cust_cart_id)
        except CartItem.DoesNotExist:
            pass

    return item




class Move_to_wishlist_serializer(serializers.Serializer):
    cart_item_id = serializers.IntegerField()
    new_char = serializers.CharField(required=False, allow_blank=True)


    def create(self, validated_data):
        cart_item_id = validated_data.get("cart_item_id")
        try:
            cart_data = CartItem.objects.get(id=cart_item_id)
        except  CartItem.DoesNotExist:
            raise serializers.ValidationError({"error":'Cart item does not Exist.!'})

        item_id = cart_data.id
        cart_id = cart_data.cart_id
        vendor_id = cart_data.vendor_product.vendor.id
        vendor_product_slug = cart_data.vendor_product.product.slug



        request = self.context.get('request')

        if not cart_id:
            cart_item = get_single_item(request, item_id)
        else:
            cart_item = get_single_item(request, item_id, cart_id)
        try:
            vendor_product = VendorProduct.objects.get(
                product__slug=vendor_product_slug, vendor_id=vendor_id, product__is_active=True, is_active=True)
            wishlist, created = Wishlist.objects.get_or_create(
                customer=request.user)

        except Exception as e:
            raise serializers.ValidationError({"error":"Oops something happened. Try after some time."})

        if wishlist:
            if created:
                WishlistItem.objects.create(
                    wishlist=wishlist, vendor_product=vendor_product)
            else:
                try:

                    WishlistItem.objects.get(
                        wishlist=wishlist, vendor_product=vendor_product)
                    raise serializers.ValidationError({"error":'This Product already exists in your wishlist !'})

                except  WishlistItem.DoesNotExist:
                    WishlistItem.objects.create(
                        wishlist=wishlist, vendor_product=vendor_product)

                except WishlistItem.MultipleObjectsReturned:
                    raise serializers.ValidationError({"error":'This Product already exists in your wishlist !'})

            # pass

        if cart_item:
            cart_item.delete()



@api_view(["GET" , "POST"])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def move_to_wishlist(request):
    '''{
    "cart_item_id":1
    }
    '''
    if request.method == "GET":
        cart_data = {}
        final = {}
        data = CartItem.objects.filter(user=request.user)
        for i in data:
            cart_data[i.id] =  str(i.vendor_product.product)
        final["all_product_in_cart"] = cart_data
        return Response(final)

    if request.method == "POST":
        data=request.data
        data.update({"new_char" : "asdfasdf"})
        serializer = Move_to_wishlist_serializer(data=[data],many=True,  context={'request': request, })
        if serializer.is_valid(raise_exception=True):
            with transaction.atomic():
                serializer.save()
                response = {'message':"Product added to Wishlist.."}
            return Response(response, status=201)
        return Response(serializer.errors, status=400)

