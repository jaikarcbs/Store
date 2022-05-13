import datetime
import decimal
import hashlib
# import the logging library
import logging
import random

import django.contrib.auth.password_validation as validators
from catalog.models import City, Product, Vendor, VendorProduct,StateProvince,Package,Subscription
from catalog.viewsets import CitySerializer, StateProvinceSerializer
from checkout.models import (Order, OrderCancel, OrderItem, OrderReturn,
                             OrderReturnItem,ReturnProductStockRecord,ProductStockIssue, OrderReturnPolicy, Refund,
                             VendorProductOrderReturnPolicy,OrderReturnReason,OrderCancelItem,OrderReturnItemImage)
# from myutils.preffered_vendors import get_preferred_vendors
from checkout.viewsets import UserAddressSerializer, NewUserAddressSerializer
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
                                  SITE_URL,ECOMM_COUNTRY, SITE_NAME)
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
from rest_framework.parsers import MultiPartParser, FormParser
from support.models import Query
from wishlist.models import Wishlist
from objdict import ObjDict

from .models import UserAddress, UserPreferredVendor, UserProfile
from .views import send_order_cancel_notification,send_item_order_return_notification,get_order_item_return_avail_quantity
from rest_framework.generics import UpdateAPIView
from django.utils.translation import gettext_lazy as _
from django.conf import settings
import myutils.postcodes  as postcodes

from drf_extra_fields.fields import Base64ImageField
from django.core.files.base import ContentFile
import base64

api  = postcodes.Api(debug_http=True)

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
# @authentication_classes((TokenAuthentication,))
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
                pass

                # need to setup api key for mobile sms
                # mobiles = user_profile.phone
                # message = "Thank you for choosing %s. We look forward to serve you." %SITE_NAME
                # SendMessage().send(mobiles, message)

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


class OrderReturnItemSerializer(serializers.ModelSerializer):

    ordered_quantity = serializers.SerializerMethodField()
    vendor_product_name = serializers.SerializerMethodField()

    def get_ordered_quantity(self,obj):
        if obj.order_line:
            return obj.order_line.quantity
        else:
            return None
    def get_vendor_product_name(self,obj):
            if obj.vendor_product:
                return obj.vendor_product.product.title
            else:
                return None


    class Meta:
        model = OrderReturnItem
        fields = (
            'id',
            'vendor_product',
            'vendor_product_name',
            'order_line',
            'ordered_quantity',
            'quantity',

        )


class OrderReturnSerializer(serializers.ModelSerializer):

    returned_items = OrderReturnItemSerializer(many=True)
    status = serializers.SerializerMethodField()
    class Meta:
        model = OrderReturn
        fields = (
                  'id',
                  'vendor',
                  'order',
                  'comments',
                  'status',
                  'created',
                  'modified',
                  'returned_items',

                  )

    def get_status(self, obj):
        return obj.get_status_display()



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
                'id',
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
                'tax_amount',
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
    status_title = serializers.SerializerMethodField()

    def get_order_date(self,obj):
        return (obj.order_date.strftime("%a %d %B %Y")).upper()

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
                  'status_title',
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

        if settings.ECOMM_COUNTRY == 'UK':
            serializer = NewUserAddressSerializer(user_addressess, many=True, context={'request': request, })
        else:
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
        if settings.ECOMM_COUNTRY =="UK":
            serializer = NewUserAddressSerializer(data=request.data,  context={'request': request, })
        else:
            serializer = UserAddressSerializer(data=request.data,  context={'request': request, })
        if serializer.is_valid(raise_exception=True):
            serializer.save()
            return Response(serializer.data, status=201)
        return Response(serializer.errors, status=400)



@api_view(['GET','DELETE','PUT'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def Edit_delete_user_address(request,pk):
    """for setting default
                {
                    "id": 11,
                    "address_type": "shipping_information",
                    "phone_no": "9916177378",
                    "state": "KA",
                    "set_default_address": True
                }
            
                for edit user address
                {
                    "id": 11,
                    "address_type": "shipping_information",
                    "name": "venkyd",
                    "phone_no": "9916177378",
                    "address_1": "fdgdg",
                    "address_2": null,
                    "state": "KA",
                    "city": "bangalore",
                    "country": "India",
                    "pincode": "560029",
                    "set_default_address": false
                },"""

    user_addressess = None
    try:
        user_addressess = UserAddress.objects.get(user_name__user__username=request.user,pk=pk)
    except UserAddress.DoesNotExist:
        raise Http404

    if request.method == 'GET':
        if settings.ECOMM_COUNTRY == 'UK':
            serializer = NewUserAddressSerializer(user_addressess, context={'request': request, })
        else:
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
        all_data = request.data
        if all_data:
            if settings.ECOMM_COUNTRY == 'UK':
                serializer = NewUserAddressSerializer(user_addressess,data=request.data)
                if all_data['set_default_address'] == True:
                    true_address = UserAddress.objects.exclude(id=pk)
                    for ua in true_address:
                        set_default_address_false = UserAddress.objects.filter(id=ua.id,address_type=all_data['address_type']).update(set_default_address=False)
            else:
                serializer = UserAddressSerializer(user_addressess,data=request.data)
                if all_data['set_default_address'] == True:
                    true_address = UserAddress.objects.exclude(id=pk)
                    for ua in true_address:
                        set_default_address_false = UserAddress.objects.filter(id=ua.id,address_type=all_data['address_type']).update(set_default_address=False)
            if serializer.is_valid(raise_exception=True):
                serializer.save()
                return Response(serializer.data, status=201)
            return Response(serializer.errors, status=400)

class OrdercancelSerializer(serializers.Serializer):
    refund_opt = serializers.CharField(required=False)
    order= serializers.CharField(required=True, allow_blank=True)
    reason= serializers.CharField(required=True, allow_blank=True)
    cancel_date= serializers.CharField(required=True, allow_blank=True)

    # order_cancel = serializers.CharField(required=False, allow_blank=True)
    # account_no = serializers.CharField(required=False, allow_blank=True)
    # bank = serializers.CharField(required=False, allow_blank=True)
    # branch_name = serializers.CharField(required=False, allow_blank=True)
    # ifsc_code = serializers.CharField(required=False, allow_blank=True)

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
@authentication_classes((TokenAuthentication,))
def order_cancel(request,order_id):
    '''{
    "reason":"sdfdsfsd",
        }
    '''
    try:
        # ord_status = [Order.SUBMITTED,Order.PROCESSED]
        order=Order.objects.get(pk=order_id,user=request.user.id)
    except Order.DoesNotExist:
        return Response({'error':'Order does not Exist'},status=status.HTTP_404_NOT_FOUND)
        
    # order=get_object_or_404(Order.objects.select_related(), pk=order_id, user=request.user)
    today = datetime.datetime.now()
    formatedDate = today.strftime("%Y-%m-%d")
    if request.method == 'POST':
        data_dict = request.data.copy()
        data_dict.update({'order': order_id,"cancel_date":formatedDate,'refund_opt':'bank_transfer'})
        # print(data_dict, "mmmmmmmmmmmmm")

        reason = request.data.get("reason")
        serializer = OrdercancelSerializer(data=[data_dict], many=True,  context={'request': request, })
        if serializer.is_valid(raise_exception=True):
            with transaction.atomic():
                order.status = 4
                order.save()
                serializer.save()
            send_order_cancel_notification(request,order.id,reason)
            response={"order":order_id,"message":"'Your order cancel request has been successfully submitted.!"}
            return Response(response, status=201)
        return Response(serializer.errors, status=400)

@api_view(['POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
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




# update user name 

class UsernameSerializer(serializers.ModelSerializer):
    first_name = serializers.CharField(max_length=50)
    last_name = serializers.CharField(max_length=50)
    # username = serializers.CharField(max_length=50)
    class Meta:
        model = User
        fields = ('id', 'first_name', 'last_name')
        extra_kwargs = {'first_name' : {'required' : False}, 'last_name' : {'required' : False}}
        # fields = '__all__'


@api_view(['GET', 'PUT'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def update_user(request, pk):
    data = request.data
    try:
        user_detail = User.objects.get(pk=pk)
    except User.DoesNotExist:
        return Response(status=status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        serializer = UsernameSerializer(user_detail)
        return Response(serializer.data)

    elif request.method == 'PUT':
        serializer = UsernameSerializer(user_detail, data=request.data ,context={'id':pk})
        if serializer.is_valid():
            # UserProfile.objects.update(email = data.get("email"))
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

 
# update user email

class UseremailSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id','email')
        # fields = '__all__'

                
@api_view(['GET', 'PUT'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def update_user_email(request, pk):
    data = request.data
    try:
        user_detaill = User.objects.get(pk=pk)
    except User.DoesNotExist:
        return Response(status=status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        serializer = UseremailSerializer(user_detaill)
        return Response(serializer.data)

    elif request.method == 'PUT':
        serializer = UseremailSerializer(user_detaill, data=request.data)
        if serializer.is_valid(raise_exception=True):
            UserProfile.objects.filter(user_id = pk).update(email = data.get("email"))
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)





# update user mobile number 
class UsermobilenumberSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = ('id', 'phone')
        extra_kwargs = {'phone' : {'required' : True}}



    def validate_phone(self, data):
        if data:
            try:
                UserProfile.objects.get(phone=data)
                raise serializers.ValidationError("This Mobile Phone Number has been already registered.")

            except UserProfile.MultipleObjectsReturned:
                raise serializers.ValidationError('This Mobile Phone Number has been already registered.')

            except UserProfile.DoesNotExist:
                pass
        else:
            raise serializers.ValidationError('This is a required field !')


        return data

@api_view(['GET', 'PUT'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def user_mobile_update(request, pk):

    try:
        user_no = UserProfile.objects.get(pk=pk)
    except UserProfile.DoesNotExist:
        return Response(status=status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        serializer = UsermobilenumberSerializer(user_no)
        return Response(serializer.data)

    elif request.method == 'PUT':
        serializer = UsermobilenumberSerializer(user_no, data=request.data ,context={'id':pk})
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)



# change password
class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(max_length=128, write_only=True, required=True)
    new_password1 = serializers.CharField(max_length=128, write_only=True, required=True)
    new_password2 = serializers.CharField(max_length=128, write_only=True, required=True)

    def validate_old_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError(
                _('Your old password was entered incorrectly. Please enter it again.')
            )
        return value

    def validate(self, data):
        if data['new_password1'] != data['new_password2']:
            raise serializers.ValidationError({'new_password2': _("The two password fields didn't match.")})
        validators.validate_password(data['new_password1'], self.context['request'].user)
        return data

    def save(self, **kwargs):
        password = self.validated_data['new_password1']
        user = self.context['request'].user
        user.set_password(password)
        user.save()
        return user


@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
class ChangePasswordView(UpdateAPIView):
    serializer_class = ChangePasswordSerializer

    def update(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        # if using drf authtoken, create a new token 
        if hasattr(user, 'auth_token'):
            user.auth_token.delete()
        token, created = Token.objects.get_or_create(user=user)
        # return new token
        return Response({'token': token.key}, status=status.HTTP_200_OK)

import attr
import collections
from accounts.models import CustomerCategoryRewardPoint,CustomerCategoryRewardPointPercentage,RewardPointPercentage
class RewardSerializer(serializers.Serializer):
    rewards_list = serializers.ListField(allow_empty=True)
    earned_reward_points = serializers.DecimalField(max_digits=5, decimal_places=5)
    redeemed_reward_points = serializers.DecimalField(max_digits=5, decimal_places=5)
    available_reward_points = serializers.DecimalField(max_digits=5, decimal_places=5)
    pending_reward_points = serializers.DecimalField(max_digits=5, decimal_places=5)





def get_default_percentage(vendor_product):
    reward_points = vendor_product.get_product_reward_point()
    product_reward_points = 0
    if reward_points:
        product_reward_points=reward_points
    else:
        try:
            prp = RewardPointPercentage.objects.all()
            if len(prp) > 0:
                product_rp_percentage = prp.first().reward_point_percentage
                product_reward_points = get_rp(product_rp_percentage, vendor_product)
        except RewardPointPercentage.DoesNotExist:
            pass
    return product_reward_points

def get_product_reward_points(user, vendor_product):

    product_reward_points = 0
    user_category = None

    if not user.is_authenticated :
        product_reward_points = get_default_percentage(vendor_product)
        return product_reward_points

    try:
        prof=UserProfile.objects.get(user=user)

    except UserProfile.DoesNotExist:
        product_reward_points = get_default_percentage(vendor_product)
        return product_reward_points

    if prof:
        user_category = prof.customer_cat
        try:
            product_reward_points = CustomerCategoryRewardPoint.objects.get(customer_category=user_category,
                                                                            vendor_product=vendor_product).reward_points
        except CustomerCategoryRewardPoint.DoesNotExist:
            try:
                product_rp_percentage = CustomerCategoryRewardPointPercentage.objects.get(customer_category=user_category).reward_point_percentage
                product_reward_points = get_rp(product_rp_percentage,vendor_product)
            except CustomerCategoryRewardPointPercentage.DoesNotExist:
                reward_points = vendor_product.get_product_reward_point()
                if reward_points:
                    product_reward_points=reward_points
                else:
                    try:
                        prp = RewardPointPercentage.objects.all()
                        if len(prp) > 0:
                            product_rp_percentage = prp.first().reward_point_percentage
                            product_reward_points = get_rp(product_rp_percentage, vendor_product)
                    except RewardPointPercentage.DoesNotExist:
                        pass

    return product_reward_points

def get_rp(product_rp_percentage,vendor_product):
    if vendor_product.get_discount_percent() > 0:
        prod_price=vendor_product.get_discounted_price_incl_tax()
        rp_discount = round(prod_price * product_rp_percentage / decimal.Decimal(100))
    else:
        prod_price=vendor_product.get_price_incl_tax()
        rp_discount = round(prod_price * product_rp_percentage / decimal.Decimal(100))
    return rp_discount

def get_orderwise_pending_reward_points(user, order_items):
    order_reward_dict = collections.defaultdict(list)
    user_category = None
    prof=UserProfile.objects.get(user=user)
    user_category=prof.customer_cat
    products_in_cust_cat_reward_dict = {}
    if user_category:
        products_in_cust_cat = CustomerCategoryRewardPoint.objects.filter(customer_category=user_category).select_related('vendor_product')
        for prd in products_in_cust_cat:
            products_in_cust_cat_reward_dict[prd.vendor_product.id]=prd.reward_points
    for order_item in order_items:
        vp_id = int(order_item.vendor_product.id)
        p_reward_point = get_product_reward_points(user, order_item.vendor_product)

        # p_reward_point = order_item.vendor_product.get_product_reward_point()
        if vp_id in products_in_cust_cat_reward_dict.keys():
            p_reward_point = products_in_cust_cat_reward_dict[vp_id]

        earned_reward_points = p_reward_point * order_item.quantity
        order_reward_dict[order_item.order.id].append(earned_reward_points)
    return order_reward_dict

@attr.s
class  OrderRewardPoint(object):
    order_id = attr.ib()
    order_date = attr.ib()
    order_status = attr.ib()
    order_total = attr.ib()
    redeemed_reward_point = attr.ib(default=decimal.Decimal(0))
    earned_reward_point = attr.ib(default=decimal.Decimal(0))
    pending_reward_points = attr.ib(default=decimal.Decimal(0))

@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
class reward_points_api(APIView):
    def get(self, request):
        context = []
        earned_reward_points = 0
        redeemed_reward_points = 0
        available_reward_points = 0
        id_order_dict = {}
        # providing reward points start
        rewarding_date = datetime.date(2019, 10, 1)
        criteria = Q(reward_points__gt=0) | Q(order__redeem_reward_points=True)
        reward_points_qs = OrderItem.objects.filter(criteria, order__user=request.user,order__order_date__gt=rewarding_date).order_by('-order').select_related('order')

        order_items_qs = OrderItem.objects.filter(order__user=request.user, order__status__in=[1,2,3],order__order_date__gt=rewarding_date).order_by('-order').select_related('order')
        if order_items_qs:
            for ord_item in order_items_qs:
                # print(ord_item.order,"df")
                id_order_dict[ord_item.order.id]= ord_item.order
        pending_reward_points_dict = get_orderwise_pending_reward_points(request.user, order_items_qs)
        order_reward_dict = collections.defaultdict(list)
        if reward_points_qs:
            for reward_point in reward_points_qs:
                # print(reward_point.order)
                id_order_dict[reward_point.order.id]= reward_point.order
                order_reward_dict[reward_point.order.id].append(reward_point)

        reward_list = []
        order_reward_data_dict = {}
        for order_id, item_rewards in order_reward_dict.items():
            order_earned_reward = 0
            for item_reward in item_rewards:
                order_earned_reward += item_reward.reward_points
                earned_reward_points += item_reward.reward_points
            order = id_order_dict[order_id]
            orderrewardpoint = OrderRewardPoint(
                order_id = order_id,
                order_date= order.order_date,
                order_status = order.get_status_display,
                order_total= order.order_total,
                redeemed_reward_point= order.redeemed_reward_points,
                earned_reward_point= order_earned_reward,
                )
            order_reward_data_dict[order_id] = orderrewardpoint
            redeemed_reward_points += order.redeemed_reward_points

        total_pending_reward_points = 0
        for order_id, order_reward_values in pending_reward_points_dict.items():
            pending_reward_points = sum(order_reward_values)
            if pending_reward_points:
                total_pending_reward_points = sum(order_reward_values)
                order = id_order_dict[order_id]
                if order_id in order_reward_data_dict.keys():
                    order_rd_obj = order_reward_data_dict[order_id]
                    order_rd_obj.pending_reward_points = pending_reward_points
                else:
                    orderrewardpoint = OrderRewardPoint(
                        order_id = order_id,
                        order_date= order.order_date,
                        order_status = order.get_status_display,
                        order_total= order.order_total,
                        redeemed_reward_point= order.redeemed_reward_points,
                        pending_reward_points= pending_reward_points,
                        )
                    order_reward_data_dict[order_id] = orderrewardpoint

        reward_list = sorted(order_reward_data_dict.values(),reverse=True)
        available_reward_points = earned_reward_points - redeemed_reward_points

        context.append({
            'rewards_list':reward_list,
            'earned_reward_points':earned_reward_points,
            'redeemed_reward_points':redeemed_reward_points,
            'available_reward_points':available_reward_points,
            'pending_reward_points':total_pending_reward_points,
            })
        # print(context,"lllllllll")
        results = RewardSerializer(context, many=True).data
        return Response(results)



from support.models import HelpTopic, HelpCategory


class HelpTopicCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = HelpCategory
        fields = ('category', 'parent')


class HelpTopicSerializer(serializers.ModelSerializer):
    category = HelpTopicCategorySerializer()
    class Meta:
        model = HelpTopic
        fields = ('category', 'view_or_read', 'popular_topic', 'question', 'answer')

from catalog.viewsets import CompanyProfileSerializer
from company.models import CompanyProfile

@api_view(['GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
def help_topic_list(request):

    try:
        if request.method == 'GET':
            help_topic = HelpTopic.objects.exclude(category__category=settings.FAQ_CATEGORY)
            serializer = HelpTopicSerializer(help_topic, many=True)
            company_qs = CompanyProfile.objects.all().first()
            cmp_serializer = CompanyProfileSerializer(company_qs)
            response = {
            'help_topic':serializer.data,
            'company':cmp_serializer.data
            }
            return Response(response)
    except Exception as e:
            import traceback; traceback.print_exc();
            logger.exception("unexpected error!")
            raise e


@api_view(['GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
def faqs_list(request):

    try:
        if request.method == 'GET':
            help_topic = HelpTopic.objects.filter(category__category=settings.FAQ_CATEGORY)
            serializer = HelpTopicSerializer(help_topic, many=True)
            return Response(serializer.data)
    except Exception as e:
            import traceback; traceback.print_exc();
            logger.exception("unexpected error!")
            raise e



class CreateNewUserSerializer(serializers.HyperlinkedModelSerializer):


    class Meta:
        model = User
        fields = ('email', 'username', 'password')
        extra_kwargs = {'password': {'write_only': True}}


    def validate(self, data):

        # password1 = data.get('password1')
        # password2 = data.get('password2')
        # if password1 != password2:
        #     raise serializers.ValidationError("Passwords do not match !")

        username = data.get('username')
        # if username:
        #     try:
        #         User.objects.get(username=username)
        #         raise serializers.ValidationError(
        #             "This Mobile Phone Number has been already registered.")
        #     except User.DoesNotExist:
        #         pass
        email = data.get('email')
        if email:
            try:
                User.objects.get(email=email)
                raise serializers.ValidationError(
                    "This Email has been already registered.")
            except User.DoesNotExist:
                pass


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
        return super(CreateNewUserSerializer, self).validate(data)


class UserProfileRegisterSerializer1(serializers.HyperlinkedModelSerializer):

    user = CreateNewUserSerializer()

    class Meta:
        model = UserProfile
        fields = (
            # 'url',
            # 'activation_key',
            # 'key_expires',
            'email',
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

    def validate_shipping_zip(self, value):
        if settings.ECOMM_COUNTRY == "UK":
            if value:
                postcode_valid = api.is_postcode_valid(value)
                if postcode_valid:
                    return value
                else:
                    raise serializers.ValidationError('Zipcode Not available !')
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
# @authentication_classes((TokenAuthentication,))
def new_user_profile_register(request):
    """
    {
    "user" : {
        "email": "abc@gmail.com",
        "password" : "asdfasdf11" 
        },
          "email": "abc@gmail.com",
          "shipping_zip": ""
    }

    """

    # if this is a POST request we need to process the form data

    # create a form instance and populate it with data from the request:

    data = request.data.copy()
    # print(data, "ddddddddddddddd")
    data['user']['username'] = data.get('email')
    user_pref_form = UserProfileRegisterSerializer1(
        data=data, context={'request': request, })

    user_profile_valid = False
    user_profile_valid = user_pref_form.is_valid()

    if user_profile_valid:
        user_profile = None
        username = None
        email = None
        activation_key = None
        key_expires = None
        with transaction.atomic():
            email = request.data.get('email',None)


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

            # try:
            #     mobiles = user_profile.phone

            #     message = "Thank you for choosing Example-Store. We look forward to serve you."
            #     SendMessage().send(mobiles, message)
            # except Exception as e:
            #     logger.exception("error while sending account confirmation message to customer")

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







class UserListSerializer(serializers.HyperlinkedModelSerializer):
    first_name = serializers.CharField()
    last_name = serializers.CharField()
    email = serializers.EmailField()
    password = serializers.CharField(style={'input_type': 'password'})
    vat_number = serializers.CharField()


@api_view(['GET'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def user_list(request):
    """ for update phone_no., vat_number use user_profile_id and remain fields will update with user_id"""

    try:
        user_data = UserProfile.objects.get(user=request.user)

    except UserProfile.DoesNotExist:
        return Response(status=status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':

        final_dict = {}
        user_data1= {'user_id' : user_data.user.id, 'user_profile_id' : user_data.id,'first_name' : user_data.user.first_name, 'last_name' : user_data.user.last_name, 
        'email' : user_data.user.email, 'phone_no': user_data.phone, 'password' : user_data.user.password ,'shipping_zip' : user_data.shipping_zip,  'vat_number' : user_data.gst_no}
        final_dict.update({'data' : user_data1})

        return Response(final_dict)



from checkout.views import paypal_refund_amount


class NewOrdercancelSerializer(serializers.Serializer):
# check your order id for paticular user:- order = Order.objects.filter(user=id) 
# """{"reason": "asdfgh"}""" 
    refund_opt = serializers.CharField(required=False)
    order= serializers.CharField(required=True, allow_blank=True)
    reason= serializers.CharField(required=True, allow_blank=True)
    cancel_date= serializers.CharField(required=True, allow_blank=True)

    order_cancel = serializers.CharField(required=False, allow_blank=True)
    # account_no = serializers.CharField(required=False, allow_blank=True)
    # bank = serializers.CharField(required=False, allow_blank=True)
    # branch_name = serializers.CharField(required=False, allow_blank=True)
    # ifsc_code = serializers.CharField(required=False, allow_blank=True)

    def create(self, validated_data):
        request = self.context.get('request')
        # order=get_object_or_404(Order.objects.select_related(), pk=validated_data.get("order"), user=request.user)
        today = datetime.datetime.now()
        formatedDate = today.strftime("%Y-%m-%d")
        order=Order.objects.get(pk=validated_data.get("order"),user=request.user.id)
        order_cancel = {"order":order,
                        "reason":validated_data.get("reason"),
                        "cancel_date":formatedDate}

        refund_amt = order.order_total
        refund = paypal_refund_amount(request,order.id,refund_amt)

        if refund and refund.status_code == 201:
            print('Order Item Cancel Amount Refunded Successfully')
            refund = refund.json()
            status = refund.get('status','')
            refund_id = refund.get('id','')
            link = refund.get('links',[])
            order_cancel = OrderCancel.objects.create(**order_cancel)
            # order_cancel_item = OrderCancelItem.objects.create(order=order,vendor_product=order_item.vendor_product,quantity=order_item.quantity,reason=reason,cancel_status=OrderCancel.CANCELLED,cancel_date=today)
            order_refund = Refund.objects.create(order_cancel=order_cancel,payment_txnid=refund_id,refund_amt=refund_amt,refund_response=refund,refund_date=today)

        return validated_data


@api_view(['POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def new_order_cancel(request,order_id):
    '''
    {
    "reason": "asdfgh"
    }
    '''
    # order=get_object_or_404(Order.objects.select_related(), pk=order_id, user=request.user)
    try:
        # ord_status = [Order.SUBMITTED,Order.PROCESSED]
        order=Order.objects.get(pk=order_id,user=request.user.id)
    except Order.DoesNotExist:
        return Response({'error':'Order does not Exist'},status=status.HTTP_404_NOT_FOUND)
        
    today = datetime.datetime.now()
    formatedDate = today.strftime("%Y-%m-%d")
    if request.method == 'POST':
        data_dict = request.data.copy()
        data_dict.update({'order': order_id,"cancel_date":formatedDate})
        reason = request.data.get("reason")
        serializer = NewOrdercancelSerializer(data=[data_dict], many=True,  context={'request': request, })
        if serializer.is_valid(raise_exception=True):
            with transaction.atomic():
                order.status = 4
                order.save()
                serializer.save()
            send_order_cancel_notification(request,order.id,reason)
            response = {"order":order_id,'reason':reason,"cancel_date":formatedDate,'message':"Your order has been Successfully Cancelled.!"}
            return Response(response, status=201)
        return Response(serializer.errors, status=400)





from accounts.views import update_order,get_shipping_charges_after_cancel_item,send_item_order_cancel_notification
from myutils.decimal_utils import round_decimal

class NewOrderItemcancelSerializer(serializers.Serializer):
    refund_opt = serializers.CharField(required=False)
    order= serializers.CharField(required=True, allow_blank=True)
    order_item= serializers.CharField(required=True, allow_blank=True)
    reason= serializers.CharField(required=True, allow_blank=True)
    cancel_date= serializers.CharField(required=True, allow_blank=True)
    order_cancel = serializers.CharField(required=False, allow_blank=True)

    def create(self, validated_data):
        request = self.context.get('request')
        # order=get_object_or_404(Order.objects.select_related(), pk=validated_data.get("order"), user=request.user)
        today = datetime.datetime.now()
        formatedDate = today.strftime("%Y-%m-%d")
        try:
            order=Order.objects.get(pk=validated_data.get("order"),user=request.user.id)
            order_item=OrderItem.objects.get(pk=validated_data.get("order_item"),order=order)
        except Order.DoesNotExist:
            raise serializers.ValidationError({'error':'Order does not Exist'})
        except OrderItem.DoesNotExist:
            raise serializers.ValidationError({'error':'Order Item does not Exist'})
      
        vendor = order_item.vendor_product.vendor
        item_id = order_item.id
        reason = validated_data.get("reason")
        order_cancel = {"order":order,
                        "reason":reason,
                        "cancel_date":formatedDate}

        # refund_amt = order.order_total
        if settings.ECOMM_COUNTRY == "UK":
            refund = None
            refund_amt = order_item.item_total
            old_order_value = order.order_total
            shipping_charges,total=get_shipping_charges_after_cancel_item(request,vendor,order,order_item.id) 
            new_order_value = round_decimal(total + shipping_charges)
            if not order.shipping_charges:
                if shipping_charges:
                    print('shipping charges Applied,Unable to cancel')
                else:
                    refund = paypal_refund_amount(request,order.id,refund_amt)
            else:
                refund = paypal_refund_amount(request,order.id,refund_amt)
            
            if refund and refund.status_code == 201:
                print('Order Item Cancel Amount Refunded Successfully')
                refund = refund.json()
                status = refund.get('status','')
                refund_id = refund.get('id','')
                link = refund.get('links',[])
                order_cancel_item = OrderCancelItem.objects.create(order=order,vendor_product=order_item.vendor_product,quantity=order_item.quantity,reason=reason,cancel_status=OrderCancel.CANCELLED,cancel_date=today)
                order_refund = Refund.objects.create(order_cancel_item=order_cancel_item,payment_txnid=refund_id,refund_amt=refund_amt,refund_response=refund,refund_date=today)
                update_order(request,order,item_id,order_item,total,shipping_charges)
                print('you are going to cancel your order hence we deduct shipping charges')
                send_item_order_cancel_notification(request,order,order_item,reason)
                # serializers.ValidationError("Your order has been successfully cancelled.")
            elif refund and refund.status_code != 201:
                raise serializers.ValidationError({"error":"Unable to process cancel at this time."})
            elif shipping_charges:
                raise serializers.ValidationError({"error":"Sorry.You are not able to cancel items of Free Delivery "})
            else:
                raise serializers.ValidationError({"error":"Unable to process cancel item at this time."})
        else:
            order_cancel = OrderCancelItem.objects.create(order=order,vendor_product=order_item.vendor_product,quantity=order_item.quantity,reason=reason,cancel_status=OrderCancel.INITIATED,cancel_date=today)
            shipping_charges,total=get_shipping_charges_after_cancel_item(request,vendor,order,order_item.id) 
            print(total,shipping_charges,'33333333333')
            update_order(request,order,item_id,order_item,total,shipping_charges)
            # order_items=OrderItem.objects.filter(id=item_id).delete()
            # status = 1
            # message = messages.success(request,"Order Cancel request has been submitted.")
            # deduct_reward_points(order)
            send_item_order_cancel_notification(request,order,order_item,reason)
        
        
        return validated_data



        


@api_view(['POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def order_item_cancel(request,order_id,item_id):
    '''
    {
    "reason": "testing cancel item api"
    }
    '''
    try:
        # ord_status = [Order.SUBMITTED,Order.PROCESSED]
        order=Order.objects.get(pk=order_id,user=request.user.id)
        # order_item=OrderItem.objects.get(pk=item_id,order=order).select_related('vendor_product')
    except Order.DoesNotExist:
        return Response({'error':'Order does not Exist'},status=status.HTTP_404_NOT_FOUND)
    # except OrderItem.DoesNotExist:
    #     return Response({'error':'Order does not Exist'},status=status.HTTP_404_NOT_FOUND)
        
    today = datetime.datetime.now()
    formatedDate = today.strftime("%Y-%m-%d")
    if request.method == 'POST':
        data_dict = request.data.copy()
        data_dict.update({'order': order_id,'order_item':item_id,"cancel_date":formatedDate})
        reason = request.data.get("reason")
        serializer = NewOrderItemcancelSerializer(data=[data_dict], many=True,  context={'request': request, })
        if serializer.is_valid(raise_exception=True):
            with transaction.atomic():
                # order.status = 4
                # order.save()
                serializer.save()
            # send_order_cancel_notification(request,order.id,reason)
            response = {"order":order_id,"order_item":item_id,'reason':reason,"cancel_date":formatedDate,'message':"Your order item has been Successfully Cancelled.!"}
            return Response(response, status=201)
        return Response(serializer.errors, status=400)


class Order_return_ck_Serializer(serializers.Serializer):
    reason= serializers.CharField(required=True, allow_blank=True)
    comments= serializers.CharField(required=True, allow_blank=True)
    order_id =  serializers.CharField(required=True, allow_blank=True)


    def create(self, validated_data):
        request = self.context.get('request')
        order = self.context.get('order')
        remaining_items = self.context.get('remaining_items',[])
        is_order_returned = False
        reason = validated_data.get("reason")
        order_id = validated_data.get("order_id")
        comments = validated_data.get("comments")
        con = OrderReturnReason.objects.get(id=reason)
        refund_amt_total =decimal.Decimal(0.00)

        if not remaining_items:
            raise serializers.ValidationError({'error':'Oops something happened. Try again after some time!'})

        order_return = {
                "order" : order,
                "vendor_id" :order.vendor_id,
                "reason":con,
                "comments":validated_data.get("comments"),
                "status" : OrderReturn.SUBMITTED,
                "customer" : request.user,
                }

        order_return = OrderReturn.objects.create(**order_return)
        for item_dict in remaining_items:
            return_quantity = item_dict.get('quantity_to_return', 0)
            order_quantity = item_dict.get('quantity', 0)
            item_total = item_dict.get('item_total', 0)
            item_id = item_dict.get('order_item_id')
            refund = item_dict.get('refund')
            # return_opt = item_dict.get('return_opt')
            return_opt = 'return'
            refund_opt = item_dict.get('refund_opt')
            actual_order_quantity = item_dict.get('actual_order_quantity')
             
            orderitem=None
            try:
                orderitem=OrderItem.objects.get(pk=item_id,order=order)
            except OrderItem.DoesNotExist:
                raise serializers.ValidationError({'error':'Order item does not Exist'})
            
            refund_amt_total += decimal.Decimal(item_total)

            returned_qty = ReturnProductStockRecord.objects.filter(
                order=order, vendor_product=item_dict.get('vendor_product', None)).aggregate(Sum('quantity'))
            # *********************************
            if returned_qty['quantity__sum'] is None or (returned_qty['quantity__sum'] + order_quantity) <= actual_order_quantity:

                stock_issue = ProductStockIssue.objects.filter(order_line=orderitem)
                order_return_item = OrderReturnItem.objects.create(
                    order_return=order_return, order=order, order_line=orderitem,refund_amt=item_total, vendor_product=orderitem.vendor_product, stock_record=stock_issue.first().stock_record, quantity=order_quantity,return_opt=return_opt,refund_opt=refund_opt)
                order_return.refund =refund
                order_return.refund_amt_total =refund_amt_total
                order_return.save()

                ReturnProductStockRecord.objects.create(
                    order_return=order_return, order_return_item=order_return_item, order=order, vendor_product=orderitem.vendor_product, quantity=order_quantity)
                
                #update order to know this order return request submitted
                is_order_returned = True
            else:
                raise serializers.ValidationError({'error':'Cant Return More than order quantity !'})
        
        if is_order_returned:
            #update order to know this order return request submitted
            order.is_order_returned = True
            order.save()
            # order_return = OrderReturn.objects.filter(order=order)
            send_item_order_return_notification(request,order,comments,reason,"Submitted",order_return)
        
        return validated_data

from accounts.views import get_return_items_list

def get_remaining_items(order,order_items):
    initial_return_items = []
    order_items_list = list(order_items)
    avail_return_items_list = get_return_items_list(order_items_list)
    order_returned_dict = collections.defaultdict(list)
    order_return_items = OrderReturnItem.objects.filter(order=order)
    for order_return_item in order_return_items:
        order_returned_dict[order_return_item.order_line.id].append(order_return_item.quantity)

    # todo - fetch already returned items and their quantities
    for oi in order_items:
        if oi.id in avail_return_items_list:
            returned_quantity = 0
            if oi.id in order_returned_dict.keys():
                returned_quantity = sum(order_returned_dict[oi.id])
            avail_quant = oi.quantity - returned_quantity
            per_item_amt = oi.item_total / oi.quantity
            avail_amount = round(avail_quant * per_item_amt, 2)
            if avail_quant > 0:
                initial_return_items.append(
                    {
                     'order_item_id': oi.id,
                     'actual_order_quantity': oi.quantity,
                     'vendor_product': oi.vendor_product.id,
                     'vendor_product_name': oi.vendor_product.product.title,
                     'quantity': avail_quant,
                     'quantity_to_return': 0,
                     'item_total': avail_amount,
                     })
    return initial_return_items

@api_view(['GET','POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def order_return_ck(request,order_id):
    """     {
    "reason":1,
    "comment" : "asdfasdfas",
    "remaining_items":remaining_items
    } """


    try:
        # ord_status = [Order.SUBMITTED,Order.PROCESSED]
        order=Order.objects.get(pk=order_id,user=request.user.id,status=Order.COMPLETED)
    except Order.DoesNotExist:
        return Response({'error':'Order does not Exist'},status=status.HTTP_404_NOT_FOUND)


    if request.method == 'GET':
        return_reason = OrderReturnReason.objects.all()
        r = [{"name":res.title,"value":res.id} for res in return_reason ]
        
        today = datetime.datetime.now()
        formatedDate = today.strftime("%Y-%m-%d")
        # order_item = Order_itemsSerializer(order_item)
        order_items = OrderItem.objects.select_related('vendor_product').select_related('vendor_product__product').filter(
        order=order)
        remaining_items = get_remaining_items(order,order_items)

        order_return = OrderReturn.objects.filter(order=order)
        order_return_serializer = OrderReturnSerializer(order_return,many=True)
        # order_return_items = OrderReturnItem.objects.filter(order_return__in=order_return)
        # order_return_item_serializer = OrderReturnItemSerializer(order_return_items,many=True)
        response = {'return_form_for' : str(order), 'order_date' : order.order_date, 'payment_method' : order.payment_method, 'sold_by' : order.vendor_title, 'order_status' : order.status, 'ordert_total' : order.order_total, 'shipping_charges' : order.shipping_charges,}
        response["return_reason"] = r
        response["order_return"] = order_return_serializer.data
        response["remaining_items"] = remaining_items
        return Response(response)


    if request.method == 'POST':
        # order=Order.objects.get(id=order_id, user=request.user)
        data_dict = {}
        reason = request.data.get("reason")
        comments = request.data.get("comment")
        remaining_items = request.data.get("remaining_items")
        data_dict.update({'reason': reason,"comments":comments, 'order_id' : order_id})
        serializer = Order_return_ck_Serializer(data=[data_dict], many=True,  context={'request': request,'order':order,'remaining_items':remaining_items })
        if serializer.is_valid(raise_exception=True):
            with transaction.atomic():
                # OrderReturn.objects.create(order=order, vendor_id=order.vendor_id, customer=request.user, comments=comments, reason=con, status=OrderReturn.SUBMITTED)
                serializer.save()
            response = {"message":"Your order return request has been successfully submitted."}
            return Response(response, status=201)
        return Response(serializer.errors, status=400)

from django.db.models import F, Q, Sum
from cart import cart2


def get_shipping_charges_after_return_item(order,order_item,return_quantity,order_returned_dict):
    shipping_charges = decimal.Decimal('0.00')
    vendor = order.vendor
    total = decimal.Decimal('0.00')
    total_weight_in_grams = decimal.Decimal('0.00')
    order_items = OrderItem.objects.filter(order__id=order.id)

    
    for item in order_items:
        if item.id in order_returned_dict.keys():
            returned_quantity = order_returned_dict.get(item.id)
            add_qty = int(sum(returned_quantity)) + int(return_quantity)
            if order_item == item and int(add_qty) > item.quantity:
                raise serializers.ValidationError({'error':"Return quantity can't be > order quantity."})

            if int(sum(returned_quantity)) < item.quantity:
                if order_item == item:
                    remaining_qt = int(item.quantity) - int(add_qty)
                    if remaining_qt <= item.quantity:
                        total += round_decimal(decimal.Decimal(item.price * remaining_qt))
                        total_weight_in_grams += round_decimal(decimal.Decimal(item.weight_in_grams * remaining_qt))
                else:
                    remaining_qt = int(item.quantity) - int(sum(returned_quantity))
                    if remaining_qt <= item.quantity:
                        total += round_decimal(decimal.Decimal(item.price * remaining_qt))
                        total_weight_in_grams += round_decimal(decimal.Decimal(item.weight_in_grams * remaining_qt))
            # else:
            #     raise serializers.ValidationError({'error':"Return quantity can't be > order quantity."})
        else:
            if order_item == item:
                if return_quantity <  item.quantity:
                    remaining_qt = item.quantity - return_quantity
                    total += round_decimal(decimal.Decimal(item.price * remaining_qt))
                    total_weight_in_grams += round_decimal(decimal.Decimal(item.weight_in_grams * remaining_qt))
                    # print(total_weight_in_grams,total,'ifffffffff')
            else:
                total += item.item_total
                total_weight_in_grams += item.total_weight_in_grams

    delivery_args = {
        'svc_code_id':order.svc_code.id if order.svc_code else None,
        'del_choice_id':order.del_choice.id if order.del_choice else None,
        'del_slot_id':order.del_slot.id if order.del_slot else None,
    }                        
   
    del_api_enum = order.del_api_enum,
    delivery_data = cart2.get_delivery_data(delivery_args,vendor.id,del_api_enum,total_weight_in_grams)
    if delivery_data:
        shipping_charges = delivery_data.sum_ship_charge

    shp_chrgs = cart2.get_free_shp_charges(vendor,total,shipping_charges)
    # shp_chrgs = get_free_shp_charges_by_order_date(vendor,total,shipping_charges,order.order_date)
    # tup=calc_shp_chargs(vendor,total,total_weight_in_grams)
    shipping_charges = decimal.Decimal(shp_chrgs)

    # print(shipping_charges,total,'new_order_value',order.old_return_total)
    return shipping_charges,total

class OrderReturnItemImageSerializer(serializers.ModelSerializer):
    """docstring for OrderReturnItemImage"""
    class Meta:
        model = OrderReturnItemImage
        fields = ('image',)






class NewOrderReturnItemSerializer(serializers.Serializer):
    """docstring for NewOrderReturnItemSerializer"""
    order =  serializers.CharField(required=True, allow_blank=True)
    order_item =  serializers.CharField(required=False, allow_blank=True)
    quantity_to_return= serializers.IntegerField(required=False)
    reason= serializers.CharField(required=True, allow_blank=True)
    comment= serializers.CharField(required=False, allow_blank=True)
    # images = ImageSerializer(many=True)
    image1 = Base64ImageField(max_length=None, use_url=True,)
    image2 = Base64ImageField(max_length=None, use_url=True,)
    image3 = Base64ImageField(max_length=None, use_url=True,required=False)
    image4 = Base64ImageField(max_length=None, use_url=True,required=False)
    image5 = Base64ImageField(max_length=None, use_url=True,required=False)

    # class Meta:
    #     model = OrderReturnItem
    #     fields = ('order','order_line','image1','image2','image3','image4','image5','quantity_to_return','reason','comment',)

    def create(self, validated_data):
        # print(validated_data,'validated_data-----------')
        request = self.context.get('request')
        reason = validated_data.get("reason")
        order_id = validated_data.get("order")
        item_id = validated_data.get("order_item")
        return_quantity = validated_data.get("quantity_to_return")
        comment = validated_data.get("comment")
        image1 = validated_data.get("image1")
        image2 = validated_data.get("image2")
        image3 = validated_data.get("image3")
        image4 = validated_data.get("image4")
        image5 = validated_data.get("image5")
        images = [image1,image2,image3,image4,image5]

      
        try:
            con = OrderReturnReason.objects.get(id=reason)
            order=Order.objects.get(pk=order_id,user=request.user,status=Order.COMPLETED)
            orderitem=OrderItem.objects.get(pk=item_id,order=order)
        except Order.DoesNotExist:
            raise serializers.ValidationError({'error':'Order does not Exist'})
        except OrderItem.DoesNotExist:
            raise serializers.ValidationError({'error':'Order item does not Exist'})
        except OrderReturnReason.DoesNotExist:
            raise serializers.ValidationError({'error':'Order item does not Exist'})

        actual_order_quantity = orderitem.quantity
        return_opt = 'return'
        refund_opt = None

        order_return = {
                "order" : order,
                "vendor_id" :order.vendor_id,
                "reason":con,
                "comments":validated_data.get("comment"),
                "status" : OrderReturn.SUBMITTED,
                "customer" : request.user,
                }

        order_return = OrderReturn.objects.create(**order_return)
        if return_quantity:
            order_returned_dict = collections.defaultdict(list)
            order_return_items = OrderReturnItem.objects.filter(order=order)
            for order_return_item in order_return_items:
                order_returned_dict[order_return_item.order_line.id].append(order_return_item.quantity)

            if return_quantity > orderitem.quantity :
                raise serializers.ValidationError({'error':"Return quantity can't be > order quantity."})

            if orderitem.quantity == int(return_quantity):
                refund_amount = orderitem.item_total
            else:
                per_item = orderitem.item_total / orderitem.quantity
                refund_amount = per_item * int(return_quantity)

            refund_amt = refund_amount
            refund_amt_total = refund_amount

            shipping_charges,total = get_shipping_charges_after_return_item(order,orderitem,return_quantity,order_returned_dict)
            new_order_value = round_decimal(shipping_charges + total)
            if not order.shipping_charges and shipping_charges:
            # if new_order_value > order.old_return_total :
                raise serializers.ValidationError({'error':"Sorry! You are not eligble to return free shipped order items.You can return the entire order."})

            # raise serializers.ValidationError({'error':"testing.........."})
            returned_qty = ReturnProductStockRecord.objects.filter(
                        order=order, vendor_product=orderitem.vendor_product).aggregate(Sum('quantity'))
            if returned_qty['quantity__sum'] is None or (returned_qty['quantity__sum'] + return_quantity) <= actual_order_quantity:

                stock_issue = ProductStockIssue.objects.filter(order_line=orderitem)
                order_return_item = OrderReturnItem.objects.create(
                    order_return=order_return, order=order, order_line=orderitem,refund_amt=refund_amt, vendor_product=orderitem.vendor_product, stock_record=stock_issue.first().stock_record, quantity=return_quantity,return_opt=return_opt,refund_opt=refund_opt)
                # order_return.refund =refund
                order_return.refund_amt_total =refund_amt_total
                order_return.save()


                # if settings.ECOMM_COUNTRY == "UK":
                if not images:
                    raise serializers.ValidationError({'error':'Please add images. !'})

                for img in images:
                    # img = file.get('image')
                    if img:
                        OrderReturnItemImage.objects.create(order_return_item=order_return_item,image=img)
               
                ReturnProductStockRecord.objects.create(
                    order_return=order_return, order_return_item=order_return_item, order=order, vendor_product=orderitem.vendor_product, quantity=return_quantity)
                order.old_return_total = new_order_value
                order.save()
                send_item_order_return_notification(request,order,comment,reason,"Submitted",order_return)
            else:
                raise serializers.ValidationError({'error':'Cant Return More than order quantity !'})
        
        return validated_data




class OrderReturnItemView(APIView):
    parser_classes = (MultiPartParser, FormParser)
    authentication_classes = [TokenAuthentication,SessionAuthentication, BasicAuthentication]
    permission_classes = [IsAuthenticated, ]


    def get(self, request, *args, **kwargs):
        """     {
        "reason":1,
        "comment" : "asdfasdfas",
        "quantity_to_return" : 1
        } """
        order_id = kwargs.get('order_id')
        item_id = kwargs.get('item_id')
        try:
            # ord_status = [Order.SUBMITTED,Order.PROCESSED]
            order=Order.objects.get(pk=order_id,user=request.user.id,status=Order.COMPLETED)
            order_item=OrderItem.objects.get(pk=item_id,order=order)
        except Order.DoesNotExist:
            return Response({'error':'Order does not Exist'},status=status.HTTP_404_NOT_FOUND)
        except OrderItem.DoesNotExist:
            return Response({'error':'Order item does not Exist'},status=status.HTTP_404_NOT_FOUND)
            
        remaining_qt,item_returned = get_order_item_return_avail_quantity(order,order_item)

        return_reason = OrderReturnReason.objects.all()
        r = [{"name":res.title,"value":res.id} for res in return_reason ]
        today = datetime.datetime.now()
        formatedDate = today.strftime("%Y-%m-%d")
        order_item = Order_itemsSerializer(order_item)
        order_return = OrderReturn.objects.filter(order=order)
        order_return_items = OrderReturnItem.objects.filter(order_return__in=order_return)
        order_return_serializer = OrderReturnSerializer(order_return,many=True)
        # order_return_item_serializer = OrderReturnItemSerializer(order_return_items,many=True)
        response = {'return_form_for' : str(order),
                'remaining_qt':remaining_qt,
                'item_returned':item_returned,
                'order_date' : order.order_date, 
                'payment_method' : order.payment_method,
                'sold_by' : order.vendor_title,
                'order_status' : order.status,
                'ordert_total' : order.order_total,
                'shipping_charges' : order.shipping_charges,
                'order_item':order_item.data
                }
        response["return_reason"] = r
        response["order_return"] = order_return_serializer.data
        # response["order_return_items"] = r
        return Response(response)


    def post(self, request, *args, **kwargs):
      
        order_id = kwargs.get('order_id')
        item_id = kwargs.get('item_id')
        postdata = request.data.copy()
        postdata['order'] = order_id
        postdata['order_item'] = item_id
        # print(postdata,'postdata')
        serializer = NewOrderReturnItemSerializer(data=postdata, context={'request': request, })
        # print(serializer,'=================')
        if serializer.is_valid(raise_exception=True):
            # # with transaction.atomic():
            serializer.save()
            response = {"message":"Your order item return request has been successfully submitted."}
            return Response(response, status=201)
        return Response(serializer.errors, status=400)



@api_view(['POST', 'GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication, ))
def basket_detail(request):
    package = Package.objects.all()
    pack_data = []

    for pack in package:
        pack_dict = {}
        pack_dict['id'] = pack.id
        pack_dict['title'] = pack.title
        if pack.image:
            pack_dict['image'] = pack.image.url
        else:
            pack_dict['image'] = ""

        pack_data.append(pack_dict)

    # print(pack_data,"jjjjjjjj")
    return Response(pack_data)



class Package_add_serializer(serializers.ModelSerializer):
    SU = 'sunday'
    MO = 'monday'
    TU = 'tuesday'
    WE = 'wednesday'
    TH = 'thursday'
    FR = 'friday'
    SA = 'saturday'

    DAY_CHOICES = (
    (SU, 'Sunday'),
    (MO, 'Monday'),
    (TU, 'Tuesday'),
    (WE, 'Wednesday'),
    (TH, 'Thursday'),
    (FR, 'Friday'),
    (SA, 'Saturday'),

    )
    weekdays = serializers.MultipleChoiceField(choices=DAY_CHOICES)
    class Meta:
        model = Subscription
        fields = ('id','user','package','quantity','active','frequency','on_date','weekdays','time_st','time_end','shipping_address','billing_address','skip_up_del','skip_dates','payment_method','del_choice','svc_code','del_slot',)

    def validate(self,data):
        if data:
            qty = data.get('quantity')

            if qty <= 0:
                raise serializers.ValidationError("qty should be greater then zero")
            return data
        else:
            pass


@api_view(['POST', 'GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,BasicAuthentication,SessionAuthentication))
def basket_add(request, package_id):
    # print(package_id,'package_id')

    try:
        pack = Package.objects.get(id=package_id)
        # print(pack.get_product_names,"produt")
    except Package.DoesNotExist:
        return Response(status=status.HTTP_404_NOT_FOUND)

    if request.method == "GET":
        pack_list =[]
        pack_dict = {}
        product_name = []
        pack_dict['id'] = pack.id
        pack_dict['package_name'] = pack.title
        if pack.image:
            pack_dict['image'] = pack.image.url
        else:
            pack_dict['image'] = None
        if pack.discount_percent:
            pack_dict['discount_percent'] = pack.discount_percent
        else:
            pack_dict['discount_percent'] = None
        pack_dict['package_products'] = pack.get_products_prices()
        pack_list.append(pack_dict)

        return Response(pack_list)
    else:
        pass


@api_view(['POST', 'GET'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,BasicAuthentication,SessionAuthentication))
def subscription_add(request):
    """{
        "package": 1,
        "quantity": 0,
        "frequency": "custom_day",
        "on_date": null,
        "weekdays": [
            "wednesday",
            "thursday",
            "friday",
            "saturday"
        ],
        "time_st": "11:00:00",
        "time_end": "11:00:00",
        "shipping_address": null,
        "billing_address": null,
        "skip_up_del": 0,
        "skip_dates": null,
        "payment_method": null,
        "del_choice": null,
        "svc_code": null,
        "del_slot": null
    }
    """

    if request.method == "GET":
        frq = Subscription.FREQ_CHOICES
        # print(dict(frq))
        day = Subscription.DAY_CHOICES


        package_qs = Package.objects.filter(is_active=True)

        package_list = []
        package_dict = {}
        frequency_list = []
        weekdays_list = []
        for key, value in dict(frq).items():
            frequency_list.append({'key':key, 'value':value})
        for package in package_qs:
            package_dict[package.id]=package.title
            package_list.append({'id':package.id, 'title':package.title})
        for key, value in dict(day).items():
            weekdays_list.append({'key':key, 'value':value})



        response_data = {"frq_qs" : frequency_list, "weekdays_qs" : weekdays_list, 'package_qs':package_list, 'package_dict':package_dict}




        return Response(response_data)


        # data = Subscription.objects.all()
        # # serializer = Package_add_serializer(data, many=True)
        # lis = []


        # for sub in data:
        #     lis_dic = {}
        #     lis_dic['id'] = sub.id
        #     lis_dic['package'] = sub.package.id
        #     lis_dic['quantity'] = sub.quantity
        #     lis_dic['frequency'] = sub.frequency
        #     lis_dic['on_date'] = sub.on_date
        #     lis_dic['weekdays'] = sub.weekdays
        #     lis_dic['time_st'] = sub.time_st
        #     lis_dic['time_end'] = sub.time_end
        #     lis_dic['shipping_address'] = sub.shipping_address
        #     lis_dic['billing_address'] = sub.billing_address
        #     lis_dic['skip_up_del'] = sub.skip_up_del
        #     lis_dic['skip_dates'] = sub.skip_dates
        #     lis_dic['payment_method'] = sub.payment_method
        #     lis_dic['del_choice'] = sub.del_choice
        #     lis_dic['svc_code'] = sub.svc_code
        #     lis_dic['del_slot'] = sub.del_slot
        #     lis.append(lis_dic)
        #     # print(lis)
        # # return Response(serializer.data)
        # return Response(lis)
    elif request.method == "POST":
        # print(request.data,"ffffffffffff")

        serializer = Package_add_serializer(data=request.data)
        if serializer.is_valid(raise_exception=True):
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        else:
            # print(serializer.errors)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)





@api_view(['GET'])
def drop_down_list(request):
    frq = Subscription.FREQ_CHOICES
    # print(dict(frq))
    day = Subscription.DAY_CHOICES


    di = {"frq" : dict(frq), "day" : dict(day)}

    return Response(di)