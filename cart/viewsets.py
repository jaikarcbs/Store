from rest_framework import status
from django.contrib.auth.models import User
from rest_framework import routers, serializers, viewsets
from myutils.rest_utils import DefaultsMixin
from .models import CartItem
from rest_framework import generics
from . import cart2
# from catalog.viewsets import VendorProductSerializer
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.response import Response

from rest_framework.authentication import TokenAuthentication
from rest_framework.permissions import IsAuthenticated

from django.db import transaction
import decimal

from catalog.models import (IntraStateTax, Product, ProductStockSummary,
                            UsualShippingTime, Vendor, VendorProduct)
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
from rest_framework.decorators import (api_view, authentication_classes,
                                       permission_classes)
from rest_framework.generics import GenericAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from . import cart2
from .models import CartItem

# from myutils.preffered_vendors import get_preferred_vendors

# from catalog.catalog_helper import build_category_structures
# from snippets.models import Snippet
# from snippets.serializers import SnippetSerializer


# sort order related constants********


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'username')

class ProductSerializer(serializers.HyperlinkedModelSerializer):

    class Meta:
        model = Product
        fields = (
            'title',
            'brand',
            'image',
            'image2',
        )

class VendorProductSerializer(serializers.HyperlinkedModelSerializer):
    """
    serializer for vendor product
    """
    product = ProductSerializer()

    # vendor_title = serializers.RelatedField(source='vendor' ,read_only=True)
    vendor_title = serializers.SerializerMethodField()
    vendor_city = serializers.SerializerMethodField()
    vendor_pincode = serializers.SerializerMethodField()

    # vendor = VendorSerializer()
    discounted_price_incl_tax = serializers.SerializerMethodField()


    is_product_in_stock = serializers.SerializerMethodField()

    # review_summary = ProductReviewSummarySerializer(many=True)
    # reviews = ProductReviewSerializer(many=True)

    # product_reviews = serializers.SerializerMethodField()

    # variants = serializers.SerializerMethodField()
    price_excl_tax = serializers.SerializerMethodField()

    from_days = serializers.SerializerMethodField()
    to_days = serializers.SerializerMethodField()





    def get_is_product_in_stock(self, obj):
        qs = obj.stock_summary.all()
        if qs:
            return qs[0].quantity > 0

        return False
    def get_from_days(self, obj):
        from_days=None
        try:
            usualshippingtime = UsualShippingTime.objects.get(vendor_product_id=obj.id)
            from_days = usualshippingtime.from_days
        except UsualShippingTime.DoesNotExist:
            pass
        return from_days

    def get_to_days(self, obj):
        to_days=None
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

    def get_vendor_title(self, obj):
        return obj.vendor.title

    def get_vendor_city(self, obj):
        return '%s-%s' %(obj.vendor.city.name,obj.vendor.city.state.name)

    def get_vendor_pincode(self, obj):
        return obj.vendor.zipcode

    class Meta:
        model = VendorProduct
        fields = ('id','url', 'vendor', 'vendor_title', 'vendor_city', 'vendor_pincode','from_days','to_days', 'product', \
                  'price_excl_tax', 'price_incl_tax', 'discount_percent', 'discounted_price_incl_tax','sku', \
                  'is_product_in_stock',)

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
                    applicable_order_amount += cart.total

        # print "min_order_amount", coupon.min_order_amount
        # print "applicable_order_amount",applicable_order_amount
        if coupon.min_order_amount > applicable_order_amount:
            raise serializers.ValidationError("This cart's applicable order amount is less than Coupon's minimum order amount.")

        # ************

        return value


class CartItemSerializer(serializers.ModelSerializer):

    vendor_product = VendorProductSerializer()

    class Meta:
        model = CartItem
        fields = (
            'id',
            'cart_id',
            'quantity',
            'vendor_product',
            'user',

        )


class AddCartItemSerializer(serializers.ModelSerializer):

    # vendor_product = VendorProductSerializer()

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

        # item_id = postdata['item_id']
        # quantity = postdata['quantity']

        # # handle system cart as well ******************
        # cart_type=None
        # vendor_id=None
        # if 'cart_type' in postdata:
        #     cart_type = postdata['cart_type']
        #     vendor_id = postdata['vendor_id']

        # cart_item=None
        # if cart_type and cart_type=="system":
        #     cart_item = get_single_item_from_system_cart(request, item_id, vendor_id)
        # else:
        #     cart_item = get_single_item(request, item_id)
        # # *****************************

        # if cart_item:

        if int(quantity) > 0:
            qty_to_add = int(quantity)
            stock_qs = ProductStockSummary.objects.filter(vendor_product=vendor_product)
            if stock_qs:
                if stock_qs.first().quantity < qty_to_add:
                    # msg= str(NotEnoughProductStockWithVendorError(\
                    #     cart_item.vendor_product.product, cart_item.vendor_product.vendor))
                    raise serializers.ValidationError("Not Enough Stock for vendor_product - %s" % vendor_product)

        #     cart_item.quantity = int(quantity)
        #     cart_item.save()
        # else:
        #     remove_from_cart(request)

        # if data['start'] > data['finish']:
        #     raise serializers.ValidationError("finish must occur after start")
        return data

    def validate_quantity(self, value):
        # quantity shd be > 0

        if int(value) <= 0:
            raise serializers.ValidationError("quantity Should be >= 1.")

        return value

    # def validate_vendor_product(self, value):
    #     # validate if we this vendor product exists ??

    #     # get_object_or_404(VendorProduct , pk = value)
    #     # print value

    #     # if int(value) <= 0:
    #     #     raise serializers.ValidationError("vendor_product is a whole number !")

    #     try:
    #         VendorProduct.objects.get(pk = value)
    #     except VendorProduct.DoesNotExist:
    #         raise serializers.ValidationError("This vendor_product - %s does not exist !"  % value)
    #     else:
    #         pass
    #     finally:
    #         pass

    #     return value

    def create(self, validated_data):

        quantity = validated_data.get('quantity', 0)
        vendor_product = validated_data.get('vendor_product', None)

        if int(quantity) > 0:
            qty_to_add = int(quantity)
            stock_qs = ProductStockSummary.objects.filter(vendor_product=vendor_product)
            if stock_qs:
                if stock_qs.first().quantity < qty_to_add:
                    # msg= str(NotEnoughProductStockWithVendorError(\
                    #     cart_item.vendor_product.product, cart_item.vendor_product.vendor))
                    raise serializers.ValidationError("Not Enough Stock for vendor_product - %s" % vendor_product)

        cart_item = CartItem(**validated_data)
        cart_item.save()

        return cart_item

# class UserCart(generics.ListAPIView):
#     serializer_class = CartItemSerializer

#     def get_queryset(self):
#         """
#         This view should return a list of all the Citys
#         """
#         user = self.request.user

#         return CartItem.objects.all()


# api/cart
# -- get

@api_view(['POST','GET'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication))
def get_cart_List(request):

    coupon_code = request.data.get('coupon_code')

    # validate cart_id *****
    cart_id = None
    cart_item_qs = CartItem.objects.filter(user__username=request.user,is_buy_now=False).order_by('-created')
    for i in cart_item_qs[:1]:
        cart_id=i.cart_id

    vendor_qs = Vendor.objects.filter(status='approved')
    vendor_dict = dict([(str(v.id), v) for v in vendor_qs])

    cart_items = cart2.get_cart_items_by_cartid(cart_id)

    serializer = CartItemSerializer(cart_items, many=True, context={'request': request, })

    vendor_carts = cart2.group_cart_by_vendor(cart_items, vendor_dict)
    # cart_total = cart2.get_vendor_carts_total(vendor_carts)

    if coupon_code:

        coupon_serializer = CouponSerializer(data={'coupon_code': coupon_code, }, user=request.user, request=request, vendor_carts=vendor_carts)

        if coupon_serializer.is_valid():

            try:
                coupon = Coupon.objects.get(coupon_code=coupon_code)
                vendor_carts = cart2.group_cart_by_vendor(cart_items, vendor_dict, coupon)

            except Coupon.DoesNotExist:
                # print "coupon_code does not exist-%s" % coupon_code
                pass
                # raise
            else:
                pass
            finally:
                pass

        else:

            return Response(coupon_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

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

    cart_info['subtotal'] = catalog_filters.currency(subtotal)
    cart_info['cart_total'] = catalog_filters.currency(cart_total)
    cart_info['coupon_discount'] = catalog_filters.currency(coupon_discount)
    cart_info['shipping_charges'] = catalog_filters.currency(shipping_charges)
    cart_info["cart_items"] = serializer.data
    cart_info["cart_id"] = cart_id

    return Response(cart_info)


@api_view(['POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication))
def create_cart(request):
    """
    create cart

    input json-
        {
        "items": [
            {
              "quantity": 1,
              "vendor_product": 203

            },

             {
              "quantity": 1,
              "vendor_product": 198

            }
          ]
        }


    output json:
        [
          {
            "cart_id": "6ErN^kwzrHRDF%&Ilx4)mSI*(&QK(b0(#6f^eXxrsDoMg48mZT",
            "quantity": 1,
            "vendor_product": 203,
            "user": 4
          },
          {
            "cart_id": "6ErN^kwzrHRDF%&Ilx4)mSI*(&QK(b0(#6f^eXxrsDoMg48mZT",
            "quantity": 1,
            "vendor_product": 198,
            "user": 4
          }
        ]
    """
    if request.method == 'POST':
        # get cartid
        cart = CartItem.objects.filter(user__username=request.user,is_buy_now=False)
        cart_id = None
        if cart:
            cart_id = cart.first().cart_id

        else:
            cart_id = cart2._generate_cart_id()

        # post data
        cartitems = request.data.get("items", None)
        serializer = AddCartItemSerializer(data=cartitems, many=True)

        # print serializer.instance
        if serializer.is_valid(raise_exception=True):
            for cart in cartitems:
                vp_id = cart.get('vendor_product')
                try:
                    cart_item = CartItem.objects.get(user=request.user,is_buy_now=False,vendor_product_id=vp_id)
                    cart_item.quantity += cart.get('quantity')
                    cart_item.save()
                except CartItem.DoesNotExist:
                    serializer.save(cart_id=cart_id, user=request.user)

            coupon_code = request.data.get('coupon_code', None)
            vendor_qs = Vendor.objects.filter(status='approved')
            vendor_dict = dict([(str(v.id), v) for v in vendor_qs])

            cart_items = cart2.get_cart_items_by_cartid(cart_id)
            cartitem_serializer = CartItemSerializer(cart_items, many=True, context={'request': request, })

            vendor_carts = cart2.group_cart_by_vendor(cart_items, vendor_dict)
            # cart_total = cart2.get_vendor_carts_total(vendor_carts)

            if coupon_code:

                coupon_serializer = CouponSerializer(data={'coupon_code': coupon_code, }, user=request.user, request=request, vendor_carts=vendor_carts)

                if coupon_serializer.is_valid(raise_exception=True):

                    # coupon_code=form.cleaned_data.get('coupon_code', None)
                    # if coupon_code:
                    try:
                        coupon = Coupon.objects.get(coupon_code=coupon_code)
                        vendor_carts = cart2.group_cart_by_vendor(cart_items, vendor_dict, coupon)

                    except Coupon.DoesNotExist:
                        # print "coupon_code does not exist-%s" % coupon_code
                        pass
                        # raise
                    else:
                        pass
                    finally:
                        pass

                    # return HttpResponse(json.dumps(cart_info))
                    # return Response(cart_info)

                else:

                    return Response(coupon_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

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

            cart_info['subtotal'] = catalog_filters.currency(subtotal)
            cart_info['cart_total'] = catalog_filters.currency(cart_total)
            cart_info['coupon_discount'] = catalog_filters.currency(coupon_discount)
            cart_info['shipping_charges'] = catalog_filters.currency(shipping_charges)
            cart_info["cart_items"] = cartitem_serializer.data
            cart_info["cart_id"] = cart_id

            return Response(cart_info, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    # items = CartItem.objects.filter(cart_id=cart_id)

    # serializer =CartItemSerializer(items , many=True, context={'request': request,})

    # return Response({"cart_items" : serializer.data , "cart_id" : cart_id, })


# api/add_to_cart
# -- post

# api/update_cart
# -- post
# -- update qty
# -- remove item


# post api/cart/<cart_id>/apply_coupon/<coupon_coode>/


@api_view(['POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication))
def apply_coupon_to_cart(request, cart_id):
    coupon_code = request.data.get("coupon_code", None)

    vendor_qs = Vendor.objects.filter(status='approved')
    vendor_dict = dict([(str(v.id), v) for v in vendor_qs])

    cart_items = cart2.get_cart_items_by_cartid(cart_id)

    vendor_carts = cart2.group_cart_by_vendor(cart_items, vendor_dict)
    # cart_total = cart2.get_vendor_carts_total(vendor_carts)

    serializer = CouponSerializer(data={'coupon_code': coupon_code, }, user=request.user, request=request, vendor_carts=vendor_carts)

    if serializer.is_valid(raise_exception=True):

        cart_info = {}

        # coupon_code=form.cleaned_data.get('coupon_code', None)
        # if coupon_code:
        try:
            coupon = Coupon.objects.get(coupon_code=coupon_code)
            vendor_carts = cart2.group_cart_by_vendor(cart_items, vendor_dict, coupon)

            cart_total = decimal.Decimal(0)
            coupon_discount = decimal.Decimal(0)
            for v_cart in vendor_carts:
                cart_total += v_cart.total
                coupon_discount += v_cart.coupon_discount_amount

            cart_info['cart_total'] = catalog_filters.currency(cart_total)
            cart_info['coupon_discount'] = catalog_filters.currency(coupon_discount)

        except Coupon.DoesNotExist:
            # print "coupon_code does not exist-%s" % coupon_code
            pass
            # raise
        else:
            pass
        finally:
            pass

        # return HttpResponse(json.dumps(cart_info))
        return Response(cart_info)

    else:

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

 #        # print form.errors
 #        error_dict={}
 #        for error in form.errors:
 #            error_dict[error] = form.errors[error]
 #        # print error_dict
 #        return HttpResponseBadRequest(json.dumps(error_dict))

    # return Response()




@api_view(['POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication))
def update_cart(request, cart_id):

    """
    /api/cart/<cart_id>/update/

    replace cart

    input json-
        {
        "items": [
            {
              "quantity": 1,
              "vendor_product": 203

            },

             {
              "quantity": 1,
              "vendor_product": 198

            }
          ]
        }


    output json:
        [
          {
            "cart_id": "6ErN^kwzrHRDF%&Ilx4)mSI*(&QK(b0(#6f^eXxrsDoMg48mZT",
            "quantity": 1,
            "vendor_product": 203,
            "user": 4
          },
          {
            "cart_id": "6ErN^kwzrHRDF%&Ilx4)mSI*(&QK(b0(#6f^eXxrsDoMg48mZT",
            "quantity": 1,
            "vendor_product": 198,
            "user": 4
          }
        ]
    """

    # cart_id = cart2._generate_cart_id()
    cartitems = request.data.get("items", None)
    for cart in cartitems:
        try:
            cart_item = CartItem.objects.get(user=request.user,is_buy_now=False,vendor_product_id=cart.get('vendor_product'))
            cart_item.quantity = cart.get('quantity')
            cart_item.save()
        except CartItem.DoesNotExist:
            pass


    # serializer = AddCartItemSerializer(data=cartitems, many=True)

    # # print serializer.instance
    # if serializer.is_valid():
    #     try:
    #         with transaction.atomic():
    #             # delete existing cart
    #             CartItem.objects.filter(cart_id=cart_id).delete()
    #             # add new cart with same id
    #             serializer.save(cart_id=cart_id, user=request.user)

    #     except Exception as e:
    #         pass
    #         # print e
    #         # raise
    #         # log this exception ****
    #         # return Response() # return error
    #     else:
    #         pass
    #     finally:
    #         pass
# print serializer.data

        coupon_code = request.data.get('coupon_code')
        # print coupon_code

        # items = CartItem.objects.filter(cart_id=cart_id)

        # validate cart_id *****

        vendor_qs = Vendor.objects.filter(status='approved')
        vendor_dict = dict([(str(v.id), v) for v in vendor_qs])

        cart_items = cart2.get_cart_items_by_cartid(cart_id)
        cartitem_serializer = CartItemSerializer(cart_items, many=True, context={'request': request, })

        vendor_carts = cart2.group_cart_by_vendor(cart_items, vendor_dict)
        # cart_total = cart2.get_vendor_carts_total(vendor_carts)

        if coupon_code:

            coupon_serializer = CouponSerializer(data={'coupon_code': coupon_code, }, user=request.user, request=request, vendor_carts=vendor_carts)

            if coupon_serializer.is_valid(raise_exception=True):

                # coupon_code=form.cleaned_data.get('coupon_code', None)
                # if coupon_code:
                try:
                    coupon = Coupon.objects.get(coupon_code=coupon_code)
                    vendor_carts = cart2.group_cart_by_vendor(cart_items, vendor_dict, coupon)

                except Coupon.DoesNotExist:
                    # print "coupon_code does not exist-%s" % coupon_code
                    pass
                    # raise
                else:
                    pass
                finally:
                    pass

                # return HttpResponse(json.dumps(cart_info))
                # return Response(cart_info)

            else:

                return Response(coupon_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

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

        cart_info['subtotal'] = catalog_filters.currency(subtotal)
        cart_info['cart_total'] = catalog_filters.currency(cart_total)
        cart_info['coupon_discount'] = catalog_filters.currency(coupon_discount)
        cart_info['shipping_charges'] = catalog_filters.currency(shipping_charges)
        cart_info["cart_items"] = cartitem_serializer.data
        cart_info["cart_id"] = cart_id

        return Response(cart_info, status=status.HTTP_201_CREATED)
        # return Response(serializer.data, status=status.HTTP_201_CREATED)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)




class CartItemlistSerializer(serializers.ModelSerializer):

    # vendor_product = VendorProductSerializer()

    class Meta:
        model = CartItem
        fields = (
            'id',
            'cart_id',
            'quantity',
            'vendor_product',
            'user',
        )

        read_only_fields = ('cart_id', 'user',)



@api_view(['GET','DELETE'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication))
def delete_cartitem(request,pk):

    cart_items = None
    try:
        cart_items = CartItem.objects.get(user__username=request.user,pk=pk)
    except CartItem.DoesNotExist:
        raise Http404

    if request.method == 'GET':
        serializer = CartItemlistSerializer(cart_items, context={'request': request, })
        return Response(serializer.data)

    elif request.method == 'DELETE':
        cart_item = CartItem.objects.get(pk=pk, user=request.user)
        cart_item.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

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
            return Response({'status': 'Ok'})
        except User.DoesNotExist:
            return Response({'email':'This email does not exist'},status=status.HTTP_400_BAD_REQUEST)
