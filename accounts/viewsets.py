import datetime
import decimal
import hashlib
# import the logging library
import logging
import random

import django.contrib.auth.password_validation as validators
from catalog.models import City, Product, Vendor, VendorProduct,StateProvince
from catalog.viewsets import CitySerializer, StateProvinceSerializer
from checkout.models import (Order, OrderCancel, OrderItem, OrderReturn,
                             OrderReturnItem, OrderReturnPolicy, Refund,
                             VendorProductOrderReturnPolicy)
# from myutils.preffered_vendors import get_preferred_vendors
from checkout.viewsets import UserAddressSerializer
from customercredit.models import CreditReconciliationSummary, CustomerCredit
from django.conf.urls import include, url
from django.contrib.auth import authenticate, login
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, render_to_response
from django.template import RequestContext
from myecommshop.settings import (EMAIL_HOST_USER, EMAIL_SUPERADMIN_USER,
                                  SITE_URL)
from myutils.mail_utils import send_mail_util
from myutils.msg91 import SendMessage
from myutils.rest_utils import DefaultsMixin
from rest_framework import (generics, permissions, routers, serializers,
                            status, viewsets)
from rest_framework.authentication import (BasicAuthentication,
                                           SessionAuthentication,
                                           TokenAuthentication)
from rest_framework.authtoken.models import Token
from rest_framework.decorators import (api_view, authentication_classes,
                                       permission_classes)
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from support.models import Query
from wishlist.models import Wishlist
from objdict import ObjDict

from .models import UserAddress, UserPreferredVendor, UserProfile
from .views import send_order_cancel_notification

# Get an instance of a logger
logger = logging.getLogger(__name__)

# from snippets.models import Snippet
# from snippets.serializers import SnippetSerializer


# Serializers define the API representation.
class UserSerializer(serializers.HyperlinkedModelSerializer):
    """
    serializer for user
    """

    class Meta:
        model = User
        fields = ('url', 'username', 'email', 'is_staff')

# ViewSets define the view behavior.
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
        request.session['username']=user.username
        
        return Response({
            "user": UserSerializer(user, context={'request': request}).data,
            "token": token.key
        })


class UserAPI(generics.RetrieveAPIView):
    permission_classes = [permissions.IsAuthenticated, ]
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user



class UserViewSet(DefaultsMixin, viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer


# api/user_preferred_vendor
# -- get


# Serializers define the API representation.
class VendorSerializer(serializers.HyperlinkedModelSerializer):

    class Meta:
        model = Vendor
        fields = ('title', 'slug',)


class UserPreferredVendorSerializer(serializers.HyperlinkedModelSerializer):

    vendor = VendorSerializer(read_only=True)

    class Meta:
        model = Vendor
        fields = ('vendor',)


class UserPreferredVendorList(DefaultsMixin, generics.ListAPIView):
    serializer_class = UserPreferredVendorSerializer

    def get_queryset(self):
        """
        This view should return a list of all the Citys
        """
        user = self.request.user

        return UserPreferredVendor.objects.filter(user_profile__user_id=user.id)


class UserPreferredVendorSerializer2(serializers.HyperlinkedModelSerializer):

        # vendor = VendorSerializer(read_only=True)

    class Meta:
        model = UserPreferredVendor
        fields = ('vendor',)


class CreateUserSerializer(serializers.HyperlinkedModelSerializer):
    # password1 = serializers.CharField( max_length=50)
    # password2 = serializers.CharField( max_length=50)

    class Meta:
        model = User
        fields = ('email', 'username', 'password')
        extra_kwargs = {'password': {'write_only': True}}

    # def create(self, validated_data):
    #     user = User(
    #         email=validated_data['email'],
    #         username=validated_data['username']
    #     )
    #     user.set_password(validated_data['password1'])
    #     user.is_active=False
    #     user.save()
    #     return user

    def validate(self, data):

        # password1 = data.get('password1')
        # password2 = data.get('password2')
        # if password1 != password2:
        #     raise serializers.ValidationError("Passwords do not match !")

        username = data.get('username')
        if username:
            try:
                User.objects.get(username=username)
                raise serializers.ValidationError(
                    "This Mobile Phone Number has been already registered.")
            except User.DoesNotExist:
                pass
        email = data.get('email')
        if email:
            try:
                User.objects.get(email=email)
                raise serializers.ValidationError(
                    "This Email has been already registered.")
            except User.DoesNotExist:
                pass

        # return data
    # def validate(self, data):

        # here data has all the fields which have validated values
        # so we can create a User instance out of it

        # user_dict = data.get('user', None)
        user = User(**data)

        # get the password from the data
        password = data.get('password')

        errors = dict()
        try:
            # validate the password and catch the exception
            validators.validate_password(password=password, user=User)

        # the exception raised here is different than serializers.ValidationError
        except serializers.ValidationError as e:
            errors['password'] = list(e.messages)

        if errors:
            raise serializers.ValidationError(errors)

        # return data
        return super(CreateUserSerializer, self).validate(data)


class UserProfileSerializer(serializers.HyperlinkedModelSerializer):

    # city = serializers.PrimaryKeyRelatedField( queryset=City.objects.all())
    # preferred_vendors = UserPreferredVendorSerializer2(many=True)
    user = CreateUserSerializer()

    class Meta:
        model = UserProfile
        fields = (
            # 'url',
            # 'activation_key',
            # 'key_expires',
            'email',
            'phone',
            # 'city',
            # 'city_soundex_code',
            # 'registered_year_code',
            # 'is_doctor',
            # 'doctor_registration_no',

            # 'registered_under_gst',
            # 'gst_no',

            # 'shipping_name',
            # 'shipping_address_1',
            # 'shipping_address_2',
            # 'shipping_state',
            # 'shipping_city',
            # 'shipping_city2',
            # 'shipping_country',
            'shipping_zip',
            # 'billing_name',
            # 'billing_address_1',
            # 'billing_address_2',
            # 'billing_state',
            # 'billing_city',
            # 'billing_city2',
            # 'billing_country',
            # 'billing_zip',
            'user',
            # 'nth_customer_in_city',
            # 'preferred_vendors',
        )
        # bad idea. shd be using fields ...
        # exclude = ('user', 'activation_key', 'key_expires',)

    def create(self, validated_data):
        # print "in create", validated_data
        user_data = validated_data.pop('user')
        user = User(
            email=user_data['email'],
            username=user_data['username']
        )
        user.set_password(user_data['password'])
        # user email verification disabled for now **************
        user.is_active = True
        # user.is_active = False
        user.save()

        # preferred_vendors = validated_data.pop('preferred_vendors')
        user_profile = UserProfile.objects.create(user=user, **validated_data)
        # for pref_vendor in preferred_vendors:
        #     UserPreferredVendor.objects.create(
        #         user_profile=user_profile, **pref_vendor)

        return user_profile

    # def validate_city(self, value):
    #     # """
    #     # Check that the blog post is about Django.
    #     # """
    #     # if 'django' not in value.lower():
    #     #     raise serializers.ValidationError("Blog post is not about Django")
    #     # return value

    #     if not value:
    #         raise serializers.ValidationError(
    #             'City is required to determine the list of preferred vendors !')

    #     return value

    def validate_email(self, value):
        if not value:
            raise serializers.ValidationError('This is a required field !')

        else:
            try:
                UserProfile.objects.get(email=value)
                raise serializers.ValidationError('There is already a user registered with this email id !')

            except UserProfile.MultipleObjectsReturned:
                raise serializers.ValidationError('There is already a user registered with this email id !')

            except UserProfile.DoesNotExist:
                pass
                # return email

        return value

    def validate_phone(self, value):
        if value:
            try:
                UserProfile.objects.get(phone=value)
                raise serializers.ValidationError(
                    "This Mobile Phone Number has been already registered.")

            except UserProfile.MultipleObjectsReturned:
                raise serializers.ValidationError('This Mobile Phone Number has been already registered.')

            except UserProfile.DoesNotExist:
                pass
        else:
            raise serializers.ValidationError('This is a required field !')


        return value

    # def validate(self, data):
    #     is_doctor = data['is_doctor']
    #     doctor_registration_no = data['doctor_registration_no']
    #     if is_doctor == True and doctor_registration_no.strip() == '':
    #         raise serializers.ValidationError('This is a required field !')

    #     # # validate
    #     # if 'registered_under_gst' in data:
    #     #     registered_under_gst = data['registered_under_gst']
    #     #     gst_no = data['gst_no']
    #     #     if registered_under_gst == True and gst_no.strip() == '':
    #     #         raise serializers.ValidationError('This is a required field !')

    #     return data


@api_view(['POST'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication))
def user_profile_register(request):
    """
    {
    "user" : {
        "email": "abc@gmail.com",
        "password" : "asdfasdf11" 
        },
          "email": "abc@gmail.com",
          "phone": "9797979797",
          "shipping_zip": ""
    }

    """

    # if this is a POST request we need to process the form data

    # create a form instance and populate it with data from the request:

    data = request.data.copy()
    data['user']['username'] = data.get('phone')

    user_pref_form = UserProfileSerializer(
        data=data, context={'request': request, })

    # print request.POST
    # create_user_form = CreateUserSerializer(data=request.data)

    user_profile_valid = False
    # create_user_valid=False
    user_profile_valid = user_pref_form.is_valid()
    # create_user_valid = create_user_form.is_valid()

    if user_profile_valid:
        user_profile = None
        username = None
        email = None
        activation_key = None
        key_expires = None
        with transaction.atomic():
            email = request.data.get('email',None)
            # save user ************
            # user_form=UserCreateForm(form_dict)
            # user=user_form.save(commit=False)
            # user.is_active = False # not active until he opens activation link
            # user.email= email
            # user=create_user_form.save(is_active=False )

            salt = hashlib.sha1(str(random.random()).encode('utf-8')).hexdigest()[:5]
            activation_key = hashlib.sha1(str(salt + email).encode('utf-8')).hexdigest()
            key_expires = datetime.datetime.today() + datetime.timedelta(2)

            # save user profile ***********************

            user_profile = user_pref_form.save(
                activation_key=activation_key, key_expires=key_expires)

            # if none of vendors are selected, select all the preferred vendors for that city
            # for the customer *********

            # atleastOneVendorSelected=False
            # for field, value in form_dict.items():
            #     vendor_id=None
            #     if field.startswith('vendor:') and value==True:
            #         atleastOneVendorSelected=True

            # if atleastOneVendorSelected:
            #     for field, value in form_dict.items():
            #         vendor_id=None
            #         if field.startswith('vendor:') and value==True:
            #             vendor_id=field.split('vendor:',1)[1]

            #             UserPreferredVendor.objects.create(user_profile=user_profile,vendor_id= vendor_id)

            # else:
            #     for field, value in form_dict.items():
            #         vendor_id=None
            #         if field.startswith('vendor:') :
            #             vendor_id=field.split('vendor:',1)[1]

            #             UserPreferredVendor.objects.create(user_profile=user_profile,vendor_id= vendor_id)

            # ****************************************************

        # print user_profile
        if user_profile:
            # print "sending mail"
            # send mail for email confirmation ***************
            username = user_profile.user.username
            email = user_profile.email

            # AccountConfirmationThread(request, username,email, activation_key).start()
            context = {'username': username, 'SITE_URL': SITE_URL, 'activation_key': activation_key}
            # comment out user email verification for time being *******************
            # try:

            #     # pass
            #     send_mail_util(
            #         'mailers_inline_css/account-confirmation.html', "Account confirmation", [email], request, context)
            # except Exception as e:
            #     logger.exception(
            #         "error while sending account confirmation mail to customer")
            # raise e

            context = {'username': username, 'SITE_URL': SITE_URL, }
            try:
                # pass
                send_mail_util('mailers_inline_css/customer-registration.html',
                               "Customer Registration", EMAIL_SUPERADMIN_USER.split(','), request, context)
            except Exception as e:
                logger.exception(
                    "error while sending customer-registration-mail-to-superadmin")
                # raise e

            try:
                mobiles = user_profile.phone

                message = "Thank you for choosing Example-Store. We look forward to serve you."
                SendMessage().send(mobiles, message)
            except Exception as e:
                logger.exception("error while sending account confirmation message to customer")

        #     # url = reverse('register_success')
        #     # return HttpResponseRedirect(url)
        #     return Response(serializer.data, status=status.HTTP_201_CREATED)
        # else:
        #     print "some error occured."

        return Response(user_pref_form.data, status=status.HTTP_201_CREATED)

    else:
        pass
        # print user_pref_form.errors
        # print create_user_form.errors

    # else:
    #     print user_pref_form.errors
    #     print create_user_form.errors

    # return render_to_response(template_name, locals(),
    # context_instance=RequestContext(request))

    return Response(user_pref_form.errors, status=status.HTTP_400_BAD_REQUEST)


# class RetrieveUserProfileView(DefaultsMixin, generics.RetrieveAPIView):
#     """
#     get user profile detail
#     """
#     queryset = UserProfile.objects.filter(user__is_active=True)
#     serializer_class = UserProfileSerializer
    # lookup_field = 'slug'


class RetrieveUserProfileView(DefaultsMixin, APIView):
    """
    Retrieve, update or delete a snippet instance.
    """
    permission_classes = [permissions.IsAuthenticated, ]


    def get_object(self, user):
        try:
            return UserProfile.objects.get(user=user)
        except UserProfile.DoesNotExist:
            raise Http404

    def get(self, request):
        user_profile = self.get_object(request.user)
        serializer = UserProfileSerializer(user_profile, context={'request': request, })
        return Response(serializer.data)

# @api_view(['GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes(( TokenAuthentication, ))
# def get_userprofile(request):

#     """
#     get user profile detail
#     """

#     user_profile=UserProfile.objects.get(user= request.user)


#     serializer=UserProfileSerializer(user_profile , context = {'request' : request,})
#     # print serializer.data

#     return Response(serializer.data)

class VendorSerializer2(serializers.ModelSerializer):

    class Meta:
        model = Vendor
        fields = ('url', 'slug', 'title',)


@api_view(['GET'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication))
def vendor_list_by_profile(request, pk):
    """
    user preferred vendor list
    """

    preferred_vendors = None
    other_vendors = None

    if request.method == 'GET':
        # preferred_vendors = get_preferred_vendors(request.user)
        preferred_vendors_qs = UserPreferredVendor.objects.filter(
            user_profile__id=pk, vendor__status='approved').select_related('vendor')


        if preferred_vendors_qs:
            preferred_vendors = [
               pref_vendor.vendor for pref_vendor in preferred_vendors_qs]
            preferred_vendor_ids = [
              pref_vendor.id for pref_vendor in preferred_vendors]
            # figure out any of preferred vendors city.
            # use this city to fetch other vendors in same city.
            # else figure out user's city and use it to fetch other vendors
            # if preferred_vendors:
            any_first_vendor = preferred_vendors[0]
            other_vendors = Vendor.objects.filter(
                Q(status='approved'), ~Q(id__in=preferred_vendor_ids), Q(locations__id=any_first_vendor.city.id))
            # print other_vendors.query
        else:

            user_profile = get_object_or_404(UserProfile, pk=pk)
            other_vendors = Vendor.objects.filter(
                Q(status='approved'), Q(locations__id=user_profile.city.id))

        # print preferred_vendors_qs
        # print other_vendors

        # fallback to default city ****
        if (not preferred_vendors) and (not other_vendors):

            preferred_vendors = Vendor.objects.filter(
                locations__name__iexact=DEFAULT_FALLBACK_CITY, status='approved')

        # vendors = Vendor.objects.filter(locations__id=pk, status='approved')
        # if vendors:
        #     pass
        # else:
        #     # fallback to default city
        #     vendors = Vendor.objects.filter(
        # locations__name__iexact=DEFAULT_FALLBACK_CITY, status='approved')

        # vendors = Vendor.objects.filter(status='approved')
        serializer = VendorSerializer2(
            preferred_vendors, many=True, context={'request': request, })
        serializer2 = VendorSerializer2(
            other_vendors, many=True, context={'request': request, })

        response_dict = {
            'preferred_vendors': serializer.data, 'other_vendors': serializer2.data}
        return Response(response_dict)

    # elif request.method == 'POST':
    #     serializer = VendorSerializer(data=request.data)
    #     if serializer.is_valid():
    #         serializer.save()
    #         return Response(serializer.data, status=status.HTTP_201_CREATED)
    # return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# need a orderreturn-detail


class OrderReturnItemSerializer(serializers.HyperlinkedModelSerializer):

    class Meta:
        model = OrderReturnItem
        fields = (
            'vendor_product',
            'quantity',

        )


class OrderReturnSerializer(serializers.HyperlinkedModelSerializer):

    returned_items = OrderReturnItemSerializer(many=True)

    class Meta:
        model = OrderReturn
        fields = ('url',
                  u'id',
                  'vendor',
                  'order',
                  'comments',
                  'status',
                  'created',
                  'modified',
                  'returned_items',

                  )


class RetrieveOrderReturnView(DefaultsMixin, generics.RetrieveAPIView):
    """
    get user profile detail
    """
    queryset = OrderReturn.objects.all()
    serializer_class = OrderReturnSerializer


class OrderReturnInfoSerializer(serializers.HyperlinkedModelSerializer):

    class Meta:
        model = OrderReturn
        fields = ('url',
                  u'id',
                  'vendor',
                  'order',
                  'comments',
                  'status',
                  'created',
                  'modified',
                  )

class ProductDetailSerializer(serializers.HyperlinkedModelSerializer):
    class Meta:
        model = Product
        fields = (
            'title',
            # 'slug',
            # 'detail_description',
            'manufacturer',
            'brand',
            # 'brand_info',
            # 'sku',
            'is_active',
            # 'is_bestseller',
            # 'is_featured',
            # 'quantity',
            # 'meta_keywords',
            # 'meta_description',
            # 'cod_not_applicable',
            'image',
            # 'image2',
            # 'image3',
            # 'image4',
            'image_thumbnail',
            # 'image_thumbnail2',
            # 'image_thumbnail3',
            # 'image_thumbnail4',
            # 'image_caption',
            # 'weight_in_grams',
            # 'tax_class',
            # 'technical_sheet_filepath',
            # 'brochure_url',
            # 'directions_for_use_url',
            # 'stock_alert_threshold_qty',
            # 'is_base_product',
            # 'is_a_product_variant',
            # 'base_product',
            # 'product_categories',

        )
class VendorProductSerializer(serializers.HyperlinkedModelSerializer):
    """
    serializer for product detail page
    """
    product = ProductDetailSerializer()
    vendor_title = serializers.SerializerMethodField()

    def get_vendor_title(self, obj):
        return obj.vendor.title
    class Meta:
        model = VendorProduct
        fields = ('id','product','vendor_title','price_incl_tax',)

class Order_itemsSerializer(serializers.ModelSerializer):
    """
    serialier for Brand
    """
    vendor_product = VendorProductSerializer()
    class Meta:
        model = OrderItem
        fields = (
                'title',
                'vendor_product',
                'quantity',
                # 'price_excl_tax',
                'discount_percent',
                'discounted_price',
                'order',
                # 'tax_class',
                # 'tax_class_title',
                # 'tax_class_percent',
                'price',
                # 'weight_in_grams',
                # 'total_weight_in_grams',
                # 'tax_amount',
                'item_total',
                # 'universal_product_sku',
                # 'vendor_sku',
                # 'hsn_code',
                # 'hsn_code_title',
                # 'reward_points',
                )

class Order_returneditemsSerializer(serializers.ModelSerializer):
    """
    serialier for Brand
    """
    vendor_product = VendorProductSerializer()
    class Meta:
        model = OrderReturnItem
        fields = ('order_return',
                    'order',
                    'order_line',
                    'vendor_product',
                    'quantity',
                    'stock_record',
                    'return_opt',
                    'refund_opt',)

class VpOrderreturnpolicyInfoSerializer(serializers.ModelSerializer):
    """
    serialier for Brand
    """
    class Meta:
        model = VendorProductOrderReturnPolicy
        fields = '__all__'

class OrderreturnpolicyInfoSerializer(serializers.ModelSerializer):
    """
    serialier for Brand
    """
    class Meta:
        model = OrderReturnPolicy
        fields = '__all__'

class Order_returnSerializer(serializers.ModelSerializer):
    """
    serialier for Brand
    """
    returned_items = Order_returneditemsSerializer(many=True, read_only=True)
    class Meta:
        model = OrderReturn
        fields = ('vendor',
                'customer',
                'order',
                'comments',
                'return_title',
                'return_comments',
                'reason',
                'status',
                'refund',
                'returned_items',
                )

class OrderInfoSerializer(serializers.ModelSerializer):

    order_items = Order_itemsSerializer(many=True, read_only=True)
    order_return = Order_returnSerializer(many=True, read_only=True)
    order_date = serializers.SerializerMethodField()
    def get_order_date(self,obj):
        return (obj.order_date.strftime("%a %d %B %Y")).upper()

    class Meta:
        model = Order
        fields = ('url',
                  u'id',
                  # 'created',
                  # 'modified',
                  'order_date',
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
                  # 'ip_address',
                  # 'user',
                  'invoice_document',
                  'transaction_id',
                  # 'vendor',
                  'vendor_title',
                  # 'vendor_state_id',
                  'payment_method',
                  # 'delivery_instructions',
                  # 'cash_on_delivery_percent',
                  # 'cash_on_delivery_charges',
                  # 'shipping_charges_slab_from_gms',
                  # 'shipping_charges_slab_to_gms',
                  # 'shipping_charges',
                  # 'delivery_option',
                  # 'delivery_option_title',
                  # 'delivery_option_percent',
                  # 'delivery_option_charges',
                  # 'avail_credit',
                  # 'availed_credit_amount',
                  # 'entry_tax',
                  # 'entry_tax_title',
                  # 'entry_tax_percent',
                  # 'entry_tax_amount',
                  # 'balance_payable_by_payment_method',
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
                  # 'coupon',
                  # 'coupon_discount_percent',
                  # 'coupon_discount_amount',
                  # 'coupon_discount_type',
                  # 'coupon_applicable_total',
                  'order_items',
                  'order_return',
                  )



@api_view(['GET'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def my_account(request):
    try:
        # my orders ************************
        orders_qs = None
        orders_qs = Order.objects.prefetch_related('vendor').select_related()\
            .filter(user=request.user).order_by('-order_date')
        vp_id=[]
        for i in orders_qs:
            for j in i.order_items.all():
                vp_id.append(j.vendor_product.id)
        vp_orderreturnpolicy_qs = VendorProductOrderReturnPolicy.objects.filter(vendor_product__id__in=vp_id).select_related('vendor_product')
        vp_orderreturnpolicyserializer = VpOrderreturnpolicyInfoSerializer(vp_orderreturnpolicy_qs, many=True, context={'request': request, })

        order_returnpolicy_qs = OrderReturnPolicy.objects.all()
        orderreturnpolicyserializer = OrderreturnpolicyInfoSerializer(order_returnpolicy_qs, many=True, context={'request': request, })

        order_serializer = OrderInfoSerializer(orders_qs, many=True, context={'request': request, })
        # print(order_serializer,'order_serializerorder_serializer')
        # my returns **************
        # order_returns_qs = OrderReturn.objects.filter(customer=request.user)

        # returns_serializer = OrderReturnInfoSerializer(order_returns_qs, many=True, context={'request': request, })
        # # my queries *********
        # queries = Query.objects.filter(customer=request.user)

        # # my wishlist *************************
        # wishlist = Wishlist.objects.filter(customer=request.user)
        # wishlist_items = None
        # if wishlist:
        #     wishlist_items = WishlistItem.objects.select_related().filter(wishlist=wishlist)

        # customer credit************************
        credit_summaries = CreditReconciliationSummary.objects.filter(
            customer=request.user, status=CreditReconciliationSummary.APPROVED)
        customer_credits = CustomerCredit.objects.filter(customer=request.user, status=CreditReconciliationSummary.APPROVED)

        total_credit = decimal.Decimal(0)
        for credit in customer_credits:
            total_credit += credit.amount

        credit_available = decimal.Decimal(0)
        for summ in credit_summaries:
            credit_available += summ.amount

        credit_used = total_credit - credit_available

        customer_credit_dict = {'total_credit': total_credit, 'credit_available': credit_available,
                                'credit_used': credit_used, }

        # my name **************
        # name = request.user.username
        return Response({'my_orders': order_serializer.data,'vp_order_returnpolicy':vp_orderreturnpolicyserializer.data,'order_returnpolicy':orderreturnpolicyserializer.data,
                         'my_credit': customer_credit_dict})
    except Exception as e:
        import traceback; traceback.print_exc();
        logger.exception("unexpected error!")
        raise e


class UserProfileAddressSerializer(serializers.HyperlinkedModelSerializer):

    # city = serializers.PrimaryKeyRelatedField( queryset=City.objects.all())
    # preferred_vendors = UserPreferredVendorSerializer2(many=True)
    # user = CreateUserSerializer()
    # id = serializers.IntegerField(required=False)

    class Meta:
        model = UserProfile
        fields = (
            'id',
            # 'url',
            # 'activation_key',
            # 'key_expires',
            # 'email',
            'phone',
            # 'city',
            # 'city_soundex_code',
            # 'registered_year_code',
            # 'is_doctor',
            # 'doctor_registration_no',
            'shipping_name',
            'shipping_address_1',
            'shipping_address_2',
            'shipping_state',
            'shipping_city',
            'shipping_city2',
            'shipping_country',
            'shipping_zip',
            'billing_name',
            'billing_address_1',
            'billing_address_2',
            'billing_state',
            'billing_city',
            'billing_city2',
            'billing_country',
            'billing_zip',
            # 'user',
            # 'nth_customer_in_city',
            # 'preferred_vendors',
        )


@api_view(['GET', 'POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication))
def get_userprofile_address(request):
    """
    List all code snippets, or create a new snippet.
    """

    user_profile = None
    try:
        user_profile = UserProfile.objects.get(user=request.user)
    except UserProfile.DoesNotExist:
        raise Http404
    if request.method == 'GET':

        serializer = UserProfileAddressSerializer(user_profile, context={'request': request, })
        return Response(serializer.data)

    elif request.method == 'POST':
        serializer = UserProfileAddressSerializer(user_profile, data=request.data, context={'request': request, })
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=201)
        return Response(serializer.errors, status=400)

# from catalog.models import StateProvince
# from checkout.viewsets import strip_non_numbers
# class UserAddressSerializer(serializers.ModelSerializer):

#     class Meta:
#         model = UserAddress
#         fields = (
#             'id',
#             'user_name',
#             'address_type',
#             'name',
#             'phone_no',
#             'address_1',
#             'address_2',
#             'state',
#             'city',
#             'country',
#             'pincode',
#             'set_default_address',
#         )

#     def validate_address_type(self, value):

#         if not value:
#             raise serializers.ValidationError('This field may not be blank.')

#         return value
#     def validate_state(self, value):

#         if not value:
#             raise serializers.ValidationError('This field may not be blank.')

#         return value
#     def validate_city(self, value):

#         if not value:
#             raise serializers.ValidationError('This field may not be blank.')

#         return value
#     def validate_country(self, value):

#         if not value:
#             raise serializers.ValidationError('This field may not be blank.')

#         return value
#     def validate_pincode(self, value):

#         if not value:
#             raise serializers.ValidationError('This field may not be blank.')

#         return value

#     def validate_name(self, value):

#         if not value:
#             raise serializers.ValidationError('This field may not be blank.')

#         return value

#     def validate_phone_no(self, value):

#         if not value:
#             raise serializers.ValidationError('This field may not be blank.')

#         stripped_phone = strip_non_numbers(value)
#         if len(stripped_phone) < 10:
#             raise serializers.ValidationError('Enter a valid phone number with area code.(e.g 555-555-5555)')
#         if len(stripped_phone) > 10:
#             raise serializers.ValidationError('Enter a valid phone number with area code.(e.g 555-555-5555)')

#         return value

#     def validate_address_1(self, value):

#         if not value:
#             raise serializers.ValidationError('This field may not be blank.')

#         return value

#     def create(self, validated_data):
#         useraddress = UserAddress.objects.create(**validated_data)
#         return validated_data

#     def update(self, instance, validated_data):
#         set_default_address = validated_data.get('set_default_address')
#         user_name = validated_data.get('user_name')
#         address_type = validated_data.get('address_type')
#         if set_default_address:
#             try:
#                 user_address_ins = UserAddress.objects.get(user_name=user_name,set_default_address=True,address_type=address_type)
#                 user_address_ins.set_default_address=False
#                 user_address_ins.save()
#             except Exception as e:
#                 pass
#             validated_data['set_default_address']=set_default_address
#             UserAddress.objects.filter(id=instance.id).update(**validated_data)
#         else:
#             UserAddress.objects.filter(id=instance.id).update(**validated_data)
#         return validated_data


@api_view(['GET', 'POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def get_user_address(request, address_type):
    """
    List all code snippets, or create a new snippet.
    """
    if address_type == 'all':
        user_addressess = UserAddress.objects.filter(user_name__user__username=request.user).order_by('-set_default_address')
    else:
        user_addressess = UserAddress.objects.filter(user_name__user__username=request.user,address_type=address_type).order_by('-set_default_address')

    if request.method == 'GET':
        state_qs = StateProvince.objects.all()
        state_list = [{"iso_code":state.iso_code,"name":state.name} for state in state_qs]

        serializer = UserAddressSerializer(user_addressess, many=True, context={'request': request, })
        address_types = UserAddress.ADDRESS_TYPES
        address_type_list = [{"name":address_type[1],"value":address_type[0]} for address_type in address_types]
        # for address_type in address_types:
        #     data = ObjDict()
        #     data.name = address_type[1]
        #     data.value = address_type[0]
        #     address_type_list.append(data)

        response = {
            "address":serializer.data,
            "state_qs":state_list,
            "address_types":address_type_list
        }
        return Response(response)

    elif request.method == 'POST':
        user_profile = UserProfile.objects.get(user=request.user)
        request.data['user_name'] = user_profile.pk
        serializer = UserAddressSerializer(data=request.data,  context={'request': request, })
        if serializer.is_valid(raise_exception=True):
            serializer.save()
            return Response(serializer.data, status=201)
        return Response(serializer.errors, status=400)



@api_view(['GET','DELETE','PUT'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def Edit_delete_user_address(request,pk):
    # for setting default
    # {
    #     "id": 11,
    #     "address_type": "shipping_information",
    #     "phone_no": "9916177378",
    #     "state": "KA",
    #     "set_default_address": false
    # }

    # for edit user address
    # {
    #     "id": 11,
    #     "address_type": "shipping_information",
    #     "name": "venkyd",
    #     "phone_no": "9916177378",
    #     "address_1": "fdgdg",
    #     "address_2": null,
    #     "state": "KA",
    #     "city": "bangalore",
    #     "country": "India",
    #     "pincode": "560029",
    #     "set_default_address": false
    # },

    user_addressess = None
    try:
        user_addressess = UserAddress.objects.get(user_name__user__username=request.user,pk=pk)
    except UserAddress.DoesNotExist:
        raise Http404

    if request.method == 'GET':
        serializer = UserAddressSerializer(user_addressess, context={'request': request, })
        state_qs = StateProvince.objects.all()
        state_list = [{"iso_code":state.iso_code,"name":state.name} for state in state_qs]
        address_types = UserAddress.ADDRESS_TYPES
        address_type_list = [{"name":address_type[1],"value":address_type[0]} for address_type in address_types]
        response = {
            "address":serializer.data,
            "state_qs":state_list,
            "address_types":address_type_list
        }
        return Response(response)

    elif request.method == 'DELETE':
        user_addressess = UserAddress.objects.get(user_name__user__username=request.user,pk=pk)
        user_addressess.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    elif request.method == 'PUT':
        # user_profile = UserProfile.objects.get(user=request.user)
        # request.data['user_name'] = user_profile.pk
        serializer = UserAddressSerializer(user_addressess,data=request.data)
        if serializer.is_valid(raise_exception=True):
            serializer.save()
            return Response(serializer.data, status=201)
        return Response(serializer.errors, status=400)

class OrdercancelSerializer(serializers.Serializer):
    refund_opt = serializers.CharField(required=False)
    order= serializers.CharField(required=True, allow_blank=True)
    reason= serializers.CharField(required=True, allow_blank=True)
    cancel_date= serializers.CharField(required=True, allow_blank=True)

    order_cancel = serializers.CharField(required=False, allow_blank=True)
    account_no = serializers.CharField(required=False, allow_blank=True)
    bank = serializers.CharField(required=False, allow_blank=True)
    branch_name = serializers.CharField(required=False, allow_blank=True)
    ifsc_code = serializers.CharField(required=False, allow_blank=True)

    def create(self, validated_data):
        request = self.context.get('request')
        order=get_object_or_404(Order.objects.select_related(), pk=validated_data.get("order"), user=request.user)
        order_cancel = {"order":order,
                "refund_opt":validated_data.get("refund_opt"),
                "reason":validated_data.get("reason"),
                "cancel_date":validated_data.get("cancel_date")}
        order_cancel = OrderCancel.objects.create(**order_cancel)

        if validated_data.get("refund_opt") == "bank_transfer":
            refund = {"order_cancel":order_cancel,
                    "account_no":validated_data.get("account_no"),
                    "bank":validated_data.get("bank"),
                    "branch_name":validated_data.get("branch_name"),
                    "ifsc_code":validated_data.get("ifsc_code")}
            Refund.objects.create(**refund)
        return validated_data
        
@api_view(['POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication))
def order_cancel(request,order_id):
    # {"reason":"sdfdsfsd",
    # "refund_opt":"bank_transfer",
    # "account_no":"45345435",
    # "bank":"sbi",
    # "branch_name":"kolar",
    # "ifsc_code":"sbi43534534"}
    order=get_object_or_404(Order.objects.select_related(), pk=order_id, user=request.user)
    today = datetime.datetime.now()
    formatedDate = today.strftime("%Y-%m-%d")
    if request.method == 'POST':
        data_dict = request.data.copy()
        data_dict.update({'order': order_id,"cancel_date":formatedDate})
        reason = request.data.get("reason")
        serializer = OrdercancelSerializer(data=[data_dict], many=True,  context={'request': request, })
        if serializer.is_valid(raise_exception=True):
            with transaction.atomic():
                order.status = 4
                order.save()
                serializer.save()
            send_order_cancel_notification(request,order.id,reason)
            return Response(serializer.data, status=201)
        return Response(serializer.errors, status=400)

@api_view(['POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication))
def order_return(request,order_id):
    # {"reason":"sdfdsfsd",
    # "refund_opt":"bank_transfer",
    # "account_no":"45345435",
    # "bank":"sbi",
    # "branch_name":"kolar",
    # "ifsc_code":"sbi43534534"}
    order=get_object_or_404(Order.objects.select_related(), pk=order_id, user=request.user)
    today = datetime.datetime.now()
    formatedDate = today.strftime("%Y-%m-%d")
    if request.method == 'POST':
        data_dict = request.data.copy()
        data_dict.update({'order': order_id,"cancel_date":formatedDate})
        reason = request.data.get("reason")
        serializer = OrdercancelSerializer(data=[data_dict], many=True,  context={'request': request, })
        if serializer.is_valid(raise_exception=True):
            with transaction.atomic():
                order.status = 4
                order.save()
                serializer.save()
            send_order_cancel_notification(request,order.id,reason)
            return Response(serializer.data, status=201)
        return Response(serializer.errors, status=400)












# from rest_framework import serializers



# class UserFirstNameLastNameSerializer(serializers.ModelSerializer):
#     first_name = serializers.CharField(max_length=30, required=True)
#     last_name = serializers.CharField(max_length=30, required=True)

#     class Meta:
#         model = User
#         fields = ('first_name', 'last_name')

# from captcha.fields import CaptchaTextInput, CaptchaField
# class CaptchaSerializer(serializers.Serializer):
#     captcha = CaptchaField()

#     def __init__(self, *args, **kwargs):
#         super(CaptchaSerializer, self).__init__(*args, **kwargs)
#         # self.helper.form_show_labels = False
#         self.fields['captcha'].label = False

# class UserEmailSerializer(serializers.ModelSerializer):
#     email = serializers.EmailField(required=True)
#     email_2 = serializers.EmailField(required=True)

#     class Meta:
#         model = User
#         fields = ('email', 'email_2')

#     def save(self, commit=True):
#         instance = super(UserEmailSerializer, self).save(commit=False)

#         if commit:
#             instance.save()
#             user_profile = UserProfile.objects.get(user=self.instance)
#             user_profile.email = instance.email
#             user_profile.save()

#         return instance

#     def clean_email(self):
#         email = self.cleaned_data['email']
#         if not email:
#             raise serializers.ValidationError('This is a required field !')
#         if self.instance.pk:
#             try:
#                 User.objects.exclude(id=self.instance.pk).get(email=email)
#                 raise serializers.ValidationError('Another account using this new e-mail id !')
#             except User.MultipleObjectsReturned:
#                 raise serializers.ValidationError('Another account using this e-mail id !')
#             except User.DoesNotExist:
#                 pass
#         return self.cleaned_data['email']

#     def clean_email_2(self):
#         email = self.cleaned_data.get('email')
#         email_2 = self.cleaned_data.get('email_2')
#         if not email_2:
#             raise serializers.ValidationError('Re-enter e-mail required !')
#         elif email != email_2:
#             raise serializers.ValidationError('Re-enter e-mail must same as new e-mail.')

#         return self.cleaned_data['email_2']


# # removed UserCreationForm
# class UserMobilPhoneAsUsernameSerializer():
#     class Meta:
#         model = User
#         fields = ('username', )

#     def clean(self):
#         cleaned_data = super(UserMobilPhoneAsUsernameSerializer, self).clean()
#         username = cleaned_data.get('username')
#         if username:
#             try:
#                 User.objects.get(username=username)
#                 raise serializers.ValidationError('Mobile number already in use')
#             except User.DoesNotExist:
#                 pass

#         return self.cleaned_data

# # removed PasswordChangeForm
# class UserPasswordChangeSerializer():
#     class Meta:
#         model = User
#         fields = ('old_password', 'new_password1', 'new_password2')
#         labels = {
#             'old_password': 'Current Password:',
#             'new_password1': 'New password:',
#             'new_password2': 'Re-enter new password:'
#         }
















# @api_view(['POST'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,BasicAuthentication,SessionAuthentication))
# def login_security(request):
#     """
#     Change Name, Email, Phone, Password
#     --------------------------------------
#     :param request: request
#     :param template_name: "accounts/login_security.html"
#     :return: render(request, template_name, locals())
#     """
#     user_profile = profile.retrieve(request)
#     user = request.user

#     is_name = False
#     is_email = False
#     is_mobile_phone = False
#     is_registration_no = False
#     is_gst = False
#     is_password = False
#     default = True

#     nav_link_root_name = "Login & Security"

#     if request.method == "GET":
#         action = request.GET.get("action")
#         if action == "CNEPP_NAME":
#             is_name = True
#             nav_link_root_name = "Change Your Name"
#             name_serializer = UserFirstNameLastNameSerializer(instance=user)

#         if action == "CNEPP_EMAIL":
#             is_email = True
#             nav_link_root_name = "Change E-mail"
#             captcha_serializer = CaptchaSerializer()

#         if action == "CNEPP_MOBILE_PHONE":
#             is_mobile_phone = True
#             nav_link_root_name = "Change Mobile Number"

#         # if action == "CNEPP_DOCTOR_REGISTRATION":
#         #     is_registration_no = True
#         #     nav_link_root_name = "Update Doctor Registration Number"
#         #     doc_reg_no_form = UserProfileDoctorRegistrationNumberForm(instance=user_profile)

#         # if action == "CNEPP_DOCTOR_GST":
#         #     is_gst = True
#         #     nav_link_root_name = "Update Doctor GST"
#         #     doc_gst_form = UserProfileDoctorGSTForm(instance=user_profile)

#         if action == "CNEPP_PASSWORD":
#             is_password = True
#             nav_link_root_name = "Change Password"

#     elif request.method == "POST":
#         action = request.POST.get("action")
#         if action == "CNEPP_NAME_CHANGE":
#             is_name = True
#             nav_link_root_name = "Change Your Name"

#             name_serializer = UserFirstNameLastNameSerializer(request.POST, instance=user)

#             if name_serializer.is_valid(raise_exception=True):
#                 name_serializer.save()
#                 is_name = False
#                 messages.add_message(request, messages.SUCCESS, "You successfully changed your account! ")
#                 return redirect('login_security')
#             else:
#                 for error in name_serializer.errors:
#                     messages.add_message(request, messages.ERROR, error)

#         if action == "CNEPP_EMAIL_CHANGE":
#             is_email = True
#             nav_link_root_name = "Change E-mail"

#             success = user.check_password(request.POST.get('password'))

#             human = False
#             captcha_serializer = CaptchaSerializer(request.POST)
#             is_errors = False

#             # Validate the form: the captcha field will automatically
#             # check the input
#             if captcha_serializer.is_valid(raise_exception=True):
#                 human = True

#             if not success:
#                 is_errors = True
#                 messages.add_message(request, messages.ERROR, "Invalid Password!")

#             if not human:
#                 is_errors = True
#                 messages.add_message(request, messages.ERROR, "Please Enter text same as Captcha image.")

#             email_form = UserEmailSerializer(request.POST, instance=user)
#             email = request.POST.get('email')
#             if email == user.email:
#                 messages.add_message(request, messages.ERROR, "The new e-mail address you have provided is"
#                                                               " the same as your current e-mail address.")
#                 is_errors = True

#             if email_form.is_valid(raise_exception=True) and not is_errors:
#                 email_form.save()
#                 is_email = False
#                 messages.add_message(request, messages.SUCCESS, "You successfully changed your account! ")
#                 return redirect('login_security')
#             else:
#                 captcha_serializer = CaptchaSerializer()
#                 for key, value in json.loads(email_form.errors.as_json()).iteritems():
#                     messages.add_message(request, messages.ERROR, value[0]['message'])

#         is_mobile_exist = False
#         otp_sent = False
#         otp_verified = False


#         if action == "CNEPP_MOBILE_PHONE_CHANGE":
#             is_mobile_phone = True
#             nav_link_root_name = "Change Mobile Number"

#             mobile_phone = request.POST.get("mobile_phone")

#             if validate_mobile_phone_number(mobile_phone):
#                 user_phone_form = UserMobilPhoneAsUsernameSerializer(request.POST, instance=user)
#                 if not user_phone_form.is_valid(raise_exception=True):
#                     is_mobile_exist = True
#                     messages.add_message(request, messages.ERROR,
#                                          'Mobile number already in use. Another Example-Store account exist.')
#                 else:
#                     send_otp = SendOTP()
#                     if user.email is not None:
#                         resp = send_otp.send(mobile=mobile_phone, email=user.email)
#                     else:
#                         resp = send_otp.send(mobile=mobile_phone)
#                     # resp = {'message': "386c72726777323731383237", 'type': "success"}
#                     if resp['type'] == 'success':
#                         otp_sent = True

#                     data = {'resp' : resp }

#                 return JsonResponse(data , safe=False)
#             else:
#                 messages.add_message(request, messages.ERROR, 'Invalid mobile number you have entered.')

#         if action == "CHANGE_MOBILE_PHONE_CONFLICT_WARNED_VERIFY":
#             # If Mobile Phone Number got conflict then disable other accounts excluding current logged in account
#             mobile_phone = request.GET.get("mobile_phone")

#             users = User.objects.filter(username=mobile_phone).exclude(id=user.id)

#             account_count = 0
#             for u in users:
#                 account_count += 1
#                 u.username = '{0}_{1}_disabled_by_user__mobile_phone_conflict_acc_{2}'.format(str(u.username), str(mobile_phone), str(account_count))
#                 u.is_active = False
#                 u.save()

#             user.is_active = True
#             user.save()
#             send_otp = SendOTP()
#             if user.email is not None:
#                 resp = send_otp.send(mobile=mobile_phone, email=user.email)
#             else:
#                 resp = send_otp.send(mobile=mobile_phone)
#             # resp = {'message': "386c72726777323731383237", 'type': "success"}
#             if resp['type'] == 'success':
#                 otp_sent = True

#             data = {'resp' : resp}

#             return JsonResponse(data)

#         if action == "MOBILE_PHONE_VERIFICATION":
#             mobile_phone = request.POST.get('mobile_phone')
#             code = request.POST.get('code')
#             if len(code) == int(settings.MSG91_OTP_LENGTH):
#                 send_otp = SendOTP()
#                 resp = send_otp.verify(mobile=mobile_phone, otp=code)
#                 # resp = {'message': "386c72726777323731383237", 'type': "success"}
#                 otp_verified = True
#             else:
#                 otp_verified = False
#             data = {'resp' : resp }
#             return JsonResponse(data)

#         if action == "CHANGE_PHONE_CONFIRMED":
#             mobile_phone = request.POST.get('mobile_phone')
#             password = request.POST.get('password')

#             success = user.check_password(password)
#             if success:
#                 user.username = mobile_phone
#                 user.save()
#                 user_profile.phone = mobile_phone
#                 user_profile.save()
#                 messages.add_message(request, messages.SUCCESS, "You successfully changed your account! ")
#                 return redirect('login_security')
#             else:
#                 otp_verified = True

#             data = {'success' : success, 'otp_verified' : otp_verified}
#             return JsonResponse(data)

#         # if action == "CNEPP_DOCTOR_REGISTRATION_CHANGE":
#         #     is_registration_no = True
#         #     nav_link_root_name = "Update Doctor Registration Number"

#         #     doc_reg_no_form = UserProfileDoctorRegistrationNumberForm(request.POST, instance=user_profile)

#         #     if doc_reg_no_form.is_valid():
#         #         doc_reg_no_form.save(commit=True)

#         #         is_registration_no = False
#         #         messages.add_message(request, messages.SUCCESS, "You successfully changed your account! ")
#         #         return redirect('login_security')
#         #     else:
#         #         for key, value in json.loads(doc_reg_no_form.errors.as_json()).iteritems():
#         #             messages.add_message(request, messages.ERROR, value[0]['message'])

#         # if action == "CNEPP_DOCTOR_GST_CHANGE":
#         #     is_gst = True
#         #     nav_link_root_name = "Update Doctor GST"

#         #     doc_gst_form = UserProfileDoctorGSTForm(request.POST, instance=user_profile)

#         #     if doc_gst_form.is_valid():
#         #         doc_gst_form.save(commit=True)

#         #         is_gst = False
#         #         messages.add_message(request, messages.SUCCESS, "You successfully changed your account! ")
#         #         return redirect('login_security')
#         #     else:
#         #         for key, value in json.loads(doc_gst_form.errors.as_json()).iteritems():
#         #             messages.add_message(request, messages.ERROR, value[0]['message'])

#         if action == "CNEPP_PASSWORD_CHANGE":
#             is_password = True
#             nav_link_root_name = "Change Password"

#             # This is a very quick tip about how to create a change password view using the built-in PasswordChangeForm.
#             # For that matter, using a function-based view is easier, because the PasswordChangeForm is slightly
#             # different. It does not inherit from ModelForm and it takes an user argument in its constructor.
#             password_change_form = UserPasswordChangeSerializer(request.user, request.POST)

#             if password_change_form.is_valid(raise_exception=True):
#                 user = password_change_form.save()

#                 # Now an important bit is to call update_session_auth_hash() after you save the form.
#                 # Otherwise the user’s auth session will be invalidated and she/he will have to log in again.
#                 update_session_auth_hash(request, user)  # Important!

#                 messages.success(request, 'You successfully changed your account!')
#                 is_password = False
#                 return redirect('login_security')
#             else:
#                 for key, value in json.loads(password_change_form.errors.as_json()).iteritems():
#                     messages.add_message(request, messages.ERROR, value[0]['message'])

#     if is_name or is_email or is_mobile_phone or is_registration_no or is_gst or is_password:
#         user_profile = profile.retrieve(request)
#         user = user_profile.user

#         default = False
#     data = {'user_profile' : user_profile, 'user' : user}

#     return JsonResponse(data)