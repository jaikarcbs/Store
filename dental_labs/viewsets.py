import re
import uuid
from sets import Set

import datetime
from django.contrib.auth.models import User
from django.db import transaction
from django.forms.fields import DateTimeField
from django.utils import timezone
from rest_framework.authentication import TokenAuthentication
from rest_framework.decorators import api_view, permission_classes, authentication_classes, renderer_classes
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.renderers import JSONRenderer
from rest_framework.response import Response
from rest_framework import serializers, status, generics
from rest_framework.validators import UniqueTogetherValidator

from catalog.models import StateProvince, City
from dental_labs import checkout
from dental_labs.models import Lab, Order, OrderItem, Service, MaterialBrand, Certificate, ChatRoom, ChatMessage, \
    LabService, RatingReview
import logging

from myecommshop import settings

logger = logging.getLogger(__name__)


class OrderItemSerializer(serializers.ModelSerializer):
    # lab_service = LabServiceSerializer()

    # lab_service = serializers.HyperlinkedRelatedField(view_name='labservice-detail', read_only=True)
    # order = serializers.HyperlinkedRelatedField(view_name='order-detail', read_only=True)

    class Meta:
        model = OrderItem
        fields = (
            u'id',
            'title',
            'lab_service',
            'order',
        )

        read_only_fields = (
            u'id',
            'created',
            'modified',
            'title',
            # 'lab_service',
            # 'order',
        )


class RatingReviewSerializer(serializers.ModelSerializer):
    url = serializers.HyperlinkedIdentityField(view_name='update-lab-review')
    lab = serializers.SlugRelatedField(read_only=True, slug_field='title')
    user = serializers.SlugRelatedField(read_only=True, slug_field='username')
    class Meta:
        model = RatingReview
        fields = (
            'url',
            u'id',
            'lab_service',
            'lab',
            'user',
            'title',
            'created',
            'modified',
            'rating',
            'is_approved',
            'content'
        )


class LabServicesSerializer(serializers.ModelSerializer):
    class Meta:
        model = LabService
        fields = (
            u'id',
            'created',
            # 'modified',
            'title',
            'lab',
            'service',
            'price_excl_tax',
            'discount_percent',
            # 'updated_by'
            # '__all__'
        )
        read_only_fields = (
            u'id',
            'created',
            'modified',
            'title',
            # 'lab',
            # 'service',
            # # 'price_excl_tax',
            # # 'discount_percent',
            # # 'updated_by'
        )


class OrderInfoSerializer(serializers.ModelSerializer):
    url = serializers.HyperlinkedIdentityField(view_name='lab-order-details')
    status = serializers.SerializerMethodField()
    order_items = OrderItemSerializer(many=True, required=False)
    chat_room = serializers.HyperlinkedIdentityField(view_name='chat-history')

    class Meta:
        model = Order
        fields = ('url',
                  u'id',
                  'created',
                  'status',
                  'patient_name',
                  'due_date',
                  'chat_room',
                  'order_items'
                  )

    def get_status(self, obj):
        return obj.get_status_display()


@api_view(['GET'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def get_orders_list(request):
    # my lab orders ************************
    orders_qs = Order.objects.prefetch_related('lab').select_related().filter(user=request.user).order_by('-order_date')
    order_serializer = OrderInfoSerializer(orders_qs, many=True, context={'request': request, })

    return Response({'labOrderLists': order_serializer.data})


class MaterialBrandSerializer(serializers.ModelSerializer):
    class Meta:
        model = MaterialBrand
        fields = (
            u'id',
            # 'created',
            # 'modified',
            'title',
            'description',
            'slug',
            'image',
            # '__all__'
        )
        read_only_fields = (
            u'id',
            'created',
            'modified',
            # 'title',
            # 'description',
            'slug',
            # 'image',
        )


class ServicesSerializer(serializers.ModelSerializer):
    class Meta:
        model = Service
        fields = (
            u'id',
            # 'created',
            # 'modified',
            'slug',
            'title',
            'description',
            # 'tax_percent',
            # 'is_active'
            # '__all__'
        )


class CertificateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Certificate
        fields = (
            u'id',
            'name'
            # '__all__'
        )


class LabsSerializer(serializers.HyperlinkedModelSerializer):
    # services = ServicesSerializer(many=True, read_only=True)
    city = serializers.SlugRelatedField(read_only=True, slug_field='name')
    state = serializers.SlugRelatedField(read_only=True, slug_field='name')
    # locations = serializers.SlugRelatedField(many=True, read_only=True, slug_field='name')
    url = serializers.HyperlinkedIdentityField(view_name='lab-details')

    class Meta:
        model = Lab
        fields = (
            'url',
            u'id',
            'slug',
            'title',
            'description',
            'logo',
            # 'services'
            'address_line1',
            'address_line2',
            'city',
            'state',
            'zipcode',
            'longitude',
            'latitude',
            'locations'
        )

    # def get_city(self, obj):
    #     return obj.get_city_display()
    #
    # def get_state(self, obj):
    #     return obj.get_state_display()


class ServiceFilterInfo(object):
    """docstring for CategoryFilterInfo"""
    def __init__(self, title, slug, id, description):
        super(ServiceFilterInfo, self).__init__()
        self.title = title
        self.slug = slug
        self.id = id
        self.description = description


class ServiceFilterSerializer(serializers.Serializer):
    title = serializers.CharField()
    slug = serializers.CharField(required=True)
    id = serializers.CharField()
    description = serializers.CharField(max_length=None)

    def create(self, validated_data):
        return ServiceFilterInfo(**validated_data)


@api_view(['GET', 'POST'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes(( TokenAuthentication, ))
def get_labs_list(request):
    labs = Lab.objects.filter(status='approved')
    if request.method == 'GET':
        if labs:
            pass
        else:
            labs = Lab.objects.filter(status='approved')

        serializer = LabsSerializer(labs, many=True, context={'request': request, })
        return Response({'lab_list': serializer.data})
    if request.method == 'POST':
        data = request.data
        services_serializer = ServiceFilterSerializer(data=data.get('services', None), context={'request': request, }, many=True)
        if not services_serializer.is_valid():
            return Response(services_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        services = services_serializer.save()
        # print services

        cert_ids = [int(instance.id) for instance in services]
        # print cert_ids
        cert_ids = Set(cert_ids)

        results = labs.filter(services__id__in=cert_ids).distinct()
        serializer = LabsSerializer(results, many=True, context={'request': request, })
        return Response({'lab_list': serializer.data})


class LocationsSerializer(serializers.ModelSerializer):
    class Meta:
        model = City
        fields = (
            'id',
            'name',
            'is_capital',
            'soundex_code',
            'state'
            # '__all__'
        )


class LabSerializer(serializers.ModelSerializer):
    # locations = LocationsSerializer(many=True, read_only=True)
    # certificates = CertificateSerializer(many=True, read_only=True)
    # services = ServicesSerializer(many=True, read_only=True)
    material_brands = MaterialBrandSerializer(many=True, read_only=True)
    lab_services = LabServicesSerializer(many=True, read_only=True)

    city = serializers.SlugRelatedField(read_only=True, slug_field='name')
    state = serializers.SlugRelatedField(read_only=True, slug_field='name')
    locations = serializers.SlugRelatedField(read_only=True, many=True, slug_field='name')
    certificates = serializers.SlugRelatedField(read_only=True, many=True, slug_field='name')
    services = serializers.SlugRelatedField(read_only=True, many=True, slug_field='title')
    # material_brands = serializers.SlugRelatedField(read_only=True, many=True, slug_field='title')

    # reviews = RatingReviewSerializer(many=True)

    class Meta:
        model = Lab
        fields = (
            'id',
            # 'created',
            # 'modified',
            'title',
            'description',
            'slug',
            'year_established',
            'years_of_experience',
            'logo',
            'banner',
            'address_line1',
            'address_line2',
            'city',
            'state',
            'zipcode',
            # 'phone_number',
            # 'email',
            # 'contact_person',
            # 'contact_person_email',
            # 'contact_person_phone',
            # 'gst_registration_no',
            # 'pan_number',
            # 'bank_account_name',
            # 'bank_account_no',
            # 'bank_ifsc_code',
            'status',
            'locations',
            'certificates',
            'services',
            'material_brands',
            'lab_services'
            # 'reviews'
        )


@api_view(['GET'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def lab_details(request, pk):
    # single lab details
    if pk is None:
        raise AttributeError("No Lab specified in url !")

    lab = get_object_or_404(Lab, pk=pk, status=Lab.LAB_STATUSES.approved)
    lab_serializer = LabSerializer(lab, context={'request': request, })
    reviewed = False
    try:
        review = RatingReview.objects.get(user=request.user, lab=lab)
        if review:
            review_serializer = RatingReviewSerializer(review, context={'request': request, })
            reviewed = True
            return Response({'lab': lab_serializer.data, 'review': review_serializer.data, 'reviewed': reviewed})
    except RatingReview.DoesNotExist:
        reviewed = False

    return Response({'lab': lab_serializer.data, 'reviewed': reviewed})


class OrderSerializer(serializers.ModelSerializer):
    # lab_service = LabServiceSerializer()

    shipping_city = serializers.HyperlinkedRelatedField(view_name='city-detail', read_only=True)
    billing_city = serializers.HyperlinkedRelatedField(view_name='city-detail', read_only=True)
    shipping_state = serializers.HyperlinkedRelatedField(view_name='stateprovince-detail', read_only=True)
    billing_state = serializers.HyperlinkedRelatedField(view_name='stateprovince-detail', read_only=True)

    lab = serializers.HyperlinkedRelatedField(view_name='lab-details', read_only=True)
    lab_state_id = serializers.HyperlinkedRelatedField(view_name='stateprovince-detail', read_only=True)

    lab_city = serializers.HyperlinkedRelatedField(view_name='city-detail', read_only=True)
    lab_city_name = serializers.CharField(source='lab_city.name')

    username = serializers.CharField(source='user.username')

    order_items = OrderItemSerializer(many=True)

    status = serializers.SerializerMethodField()
    material = serializers.CharField(source='material.title')

    class Meta:
        model = Order
        fields = (
            'id',
            'status',
            'created',
            'modified',
            'patient_name',
            'patient_age',
            'patient_gender',
            'due_date',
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
            # 'ip_address',
            'user',
            'username',
            # 'transaction_id',
            'lab',
            'lab_title',
            'lab_address_line1',
            'lab_address_line2',
            'lab_city',
            'lab_city_name',
            'lab_state_id',
            'lab_zipcode',
            'lab_gst_registration_no',
            'shade',
            'material',
            'pontic_design',
            'teeth',
            'fpd_upper_lower',
            'cervical',
            'middle',
            'incisal_occlusal',
            'upper_left',
            'lower_left',
            'upper_right',
            'lower_right',
            'order_items'
            # '__all__'
        )

    def get_status(self, obj):
        return obj.get_status_display()


@api_view(['GET'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def order_details(request, pk):
    if pk is None:
        raise AttributeError("No Order specified in url !")

    order = get_object_or_404(Order, pk=pk)
    order_serializer = OrderSerializer(order, context={'request': request, })

    return Response(order_serializer.data)


def strip_non_numbers(data):
    """ gets rid of all non-number characters """
    non_numbers = re.compile('\D')
    return non_numbers.sub('', data)


class ValidateShippingBillingInfoSerializer(serializers.ModelSerializer):
    billing_info_same_as_shipping_info = serializers.BooleanField(default=False)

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

        super(ValidateShippingBillingInfoSerializer, self).__init__(*args, **kwargs)

    def validate_email(self, value):
        # print self.__dict__

        # check for email format
        if not value:
            raise serializers.ValidationError('This field may not be blank.')

        return value

    def validate_phone(self, value):

        # check for phone format
        if not value:
            raise serializers.ValidationError('This field may not be blank.')

        stripped_phone = strip_non_numbers(value)
        if len(stripped_phone) < 10:
            raise serializers.ValidationError('Enter a valid phone number with area code.(e.g 555-555-5555)')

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

        billing_info_same_as_shipping_info = self.initial_data.get('billing_info_same_as_shipping_info')
        if not billing_info_same_as_shipping_info:

            if not value:
                raise serializers.ValidationError('This field may not be blank.')

        return value

    # def validate_billing_address_2(self, value):

    #     if not value:
    #         raise serializers.ValidationError('This field may not be blank.')

    #     return value

    def validate_billing_city_name(self, value):
        billing_info_same_as_shipping_info = self.initial_data.get('billing_info_same_as_shipping_info')

        if not billing_info_same_as_shipping_info:

            if not value:
                raise serializers.ValidationError('This field may not be blank.')

        return value

    def validate_billing_state(self, value):

        billing_info_same_as_shipping_info = self.initial_data.get('billing_info_same_as_shipping_info')

        if not billing_info_same_as_shipping_info:

            if not value:
                raise serializers.ValidationError('This field may not be blank.')

        return value

    # def validate_billing_country(self, value):
    #     billing_info_same_as_shipping_info = self.initial_data.get('billing_info_same_as_shipping_info')

    #     if not billing_info_same_as_shipping_info:

    #         if not value:
    #             raise serializers.ValidationError('This field may not be blank.')

    #     return value

    def validate_billing_zip(self, value):
        billing_info_same_as_shipping_info = self.initial_data.get('billing_info_same_as_shipping_info')

        if not billing_info_same_as_shipping_info:

            if not value:
                raise serializers.ValidationError('This field may not be blank.')

        return value


@api_view(['POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def validate_shipping_billing_info(request):
    """
    /api/checkout/validate_shipping_billing_info/
    """

    serializer = ValidateShippingBillingInfoSerializer(data=request.data, context={'request': request, })
    if serializer.is_valid():
        # serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


def get_material_brand():
    options = MaterialBrand.objects.all()

    choices = []
    for opt in options:
        choices.append((opt.id, opt.title))
    return choices


class OrderResponse(object):
    """docstring for OrderResponse"""

    def __init__(self, response, errors, order_placed):
        super(OrderResponse, self).__init__()
        self.response = response
        self.errors = errors
        self.order_placed = order_placed

    def get_response(self):
        return self.response


class CreateOrderSerializer(serializers.Serializer):
    # lab_service = LabServiceSerializer()

    # shipping_city = serializers.HyperlinkedRelatedField(view_name='city-detail' , read_only=True)
    # billing_city = serializers.HyperlinkedRelatedField(view_name='city-detail' , read_only=True)
    # shipping_state = serializers.HyperlinkedRelatedField(view_name='stateprovince-detail' , read_only=True)
    # billing_state = serializers.HyperlinkedRelatedField(view_name='stateprovince-detail' , read_only=True)

    # lab = serializers.HyperlinkedRelatedField(view_name='lab-detail' , read_only=True)
    # lab_state_id = serializers.HyperlinkedRelatedField(view_name='stateprovince-detail' , read_only=True)

    email = serializers.EmailField(max_length=50, required=True)
    phone = serializers.CharField(max_length=20, required=True)

    # shipping information
    shipping_name = serializers.CharField(max_length=50, required=True)
    shipping_address_1 = serializers.CharField(max_length=50, required=True)
    shipping_address_2 = serializers.CharField(max_length=50, required=False)
    shipping_city_name = serializers.CharField(max_length=255, required=True)
    shipping_state = serializers.PrimaryKeyRelatedField(required=True, queryset=StateProvince.objects.all())
    shipping_country = serializers.CharField(max_length=50, required=True, allow_blank=True)
    shipping_zip = serializers.CharField(max_length=10, required=True)

    # billing information
    billing_name = serializers.CharField(max_length=50, required=True)
    billing_address_1 = serializers.CharField(max_length=50, required=True)
    billing_address_2 = serializers.CharField(max_length=50, required=False)
    billing_city_name = serializers.CharField(max_length=255, required=True)
    billing_state = serializers.PrimaryKeyRelatedField(queryset=StateProvince.objects.all(),required=True)
    billing_country = serializers.CharField(max_length=50, required=True, allow_blank=True)
    billing_zip = serializers.CharField(max_length=10, required=True)

    # patient info
    patient_name = serializers.CharField(max_length=80, required=True)
    patient_age = serializers.IntegerField(required=True)
    patient_gender = serializers.CharField(max_length=8, required=True)
    due_date = serializers.DateTimeField(required=True)

    # Instructions
    shade = serializers.CharField(max_length=8, required=False, allow_null=True, allow_blank=True)
    material = serializers.ChoiceField(choices=get_material_brand(), required=False, allow_null=True, allow_blank=True)
    pontic_design = serializers.CharField(max_length=32, required=False, allow_null=True, allow_blank=True)
    teeth = serializers.CharField(max_length=16, required=False, allow_null=True, allow_blank=True)
    # teeth thirds cervical, middle, incisal/ occlusal
    cervical = serializers.CharField(max_length=256, required=False, allow_null=True, allow_blank=True)
    middle = serializers.CharField(max_length=256, required=False, allow_null=True, allow_blank=True)
    incisal_occlusal = serializers.CharField(max_length=256, required=False, allow_null=True, allow_blank=True)
    # tooth numbers
    upper_left = serializers.CharField(max_length=64, required=False, allow_null=True, allow_blank=True)
    lower_left = serializers.CharField(max_length=64, required=False, allow_null=True, allow_blank=True)
    upper_right = serializers.CharField(max_length=64, required=False, allow_null=True, allow_blank=True)
    lower_right = serializers.CharField(max_length=64, required=False, allow_null=True, allow_blank=True)
    fpd_upper_lower = serializers.CharField(max_length=16, required=False, allow_null=True, allow_blank=True)

    def validate_phone(self, value):
        """
        Check that the blog post is about Django.
        """
        stripped_phone = strip_non_numbers(value)
        if len(stripped_phone) < 10:
            raise serializers.ValidationError('Enter a valid phone number with area code.(e.g 555-555-5555)')

        return value

    def validate(self, data):

        lab_qs = Lab.objects.filter(status='approved')
        lab_dict = dict([(str(v.id), v) for v in lab_qs])

        request = self.context.get('request')

        return data

    def create(self, validated_data):
        request = self.context.get('request')
        response = None
        checkout_errors = []
        form_dict = {}
        form_dict.update(validated_data)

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
            labservice_id = request.data["labservice_id"]
            response = checkout.process_order_api(request, form_dict, labservice_id)
            order_placed = True
        except Exception as e:
            logger.exception("error while processing order.")
            checkout_errors.append("Unexpected Error Occurred. Unable to place order. ")
        else:
            pass
        finally:
            pass

        return OrderResponse(response=response, order_placed=order_placed, errors=checkout_errors)


@api_view(['POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def create_order(request):
    serializer = CreateOrderSerializer(
        data=request.data, context={'request': request, })

    # print serializer.instance
    if serializer.is_valid():
        with transaction.atomic():
            instance = serializer.save()
            # print "instance", instance.get_response()

        # raise Exception("testing")

        orders = []
        for o in instance.get_response():
            order = get_object_or_404(Order, pk=o.get('order_number', ''))

            serializer = OrderSerializer(order, context={'request': request, })
            orders.append({'order': serializer.data, })

        return Response({'orders': orders, 'errors': instance.errors, 'order_placed': instance.order_placed},
                        status=status.HTTP_201_CREATED)
    else:
        pass
        # print serializer.errors

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ChatMessageSerializer(serializers.ModelSerializer):
    status = serializers.SerializerMethodField()
    url = serializers.HyperlinkedIdentityField(view_name="update-message")

    class Meta:
        model = ChatMessage
        fields = (
            'url',
            'id',
            'status',
            'created',
            # 'modified',
            'username',
            'message',
            'image',
            'video',
            'document',
            'room',
            'user'
            # '__all__'
        )
        # read_only_fields = (
        #     "id",
        #     'status',
        #     'created',
        #     'modified',
        #     'username',
        #     # 'message',
        #     # 'image',
        #     # 'video',
        #     # 'document',
        #     # 'room',
        #     # 'user'
        # )

    def get_status(self, obj):
        return obj.get_status_display()


class ChatRoomSerializer(serializers.ModelSerializer):
    status = serializers.SerializerMethodField()
    chat_messages = ChatMessageSerializer(many=True, )
    lab = serializers.CharField(source="lab.title", read_only=True)

    class Meta:
        model = ChatRoom
        fields = (
            'id',
            'status',
            'created',
            # 'modified',
            'order',
            'user',
            'lab',
            'chat_messages'
            # '__all__'
        )

    def get_status(self, obj):
        return obj.get_status_display()


@api_view(['GET'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def get_chat_history(request, pk):
    chat_room = get_object_or_404(ChatRoom, order=pk, user=request.user)
    serializer = ChatRoomSerializer(chat_room, context={'request': request, })
    return Response(serializer.data)


class CreateOrUpdateChatMessageSerializer(serializers.Serializer):
    room = serializers.PrimaryKeyRelatedField(queryset=ChatRoom.objects.all(), required=False)
    user = serializers.PrimaryKeyRelatedField(queryset=User.objects.all(), required=False)
    message = serializers.CharField(max_length=None, min_length=None, allow_blank=True, allow_null=True,
                                    trim_whitespace=True, required=False)
    image = serializers.ImageField(max_length=None, allow_empty_file=False, use_url=True, required=False, allow_null=True)
    video = serializers.FileField(max_length=None, allow_empty_file=False, use_url=True, required=False, allow_null=True)
    document = serializers.FileField(max_length=None, allow_empty_file=False, use_url=True, required=False, allow_null=True)
    status = serializers.ChoiceField(choices=ChatMessage.CHATMESSAGE_STATUS, required=False, allow_blank=True, allow_null=True)

    class Meta:
        model = ChatMessage
        fields = '__all__'

    def update(self, instance, validated_data):
        """
        Update and return an existing `ChatMessage` instance, given the validated data.
        """
        instance.room = validated_data.get('room', instance.room)
        instance.user = validated_data.get('user', instance.user)
        instance.message = validated_data.get('message', instance.message)
        instance.image = validated_data.get('image', instance.image)
        instance.video = validated_data.get('video', instance.video)
        instance.document = validated_data.get('document', instance.document)
        instance.status = validated_data.get('status', instance.status)
        instance.save()
        return instance

    def create(self, validated_data):
        """
        Create and return a new `ChatMessage` instance, given the validated data.
        """
        # request = self.context.get('request')
        response = None
        try:
            response = ChatMessage.objects.create(**validated_data)
            # message_sent = True
        except Exception as e:
            logger.exception("error while creating message.")

        return response


@api_view(['POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def create_message(request):
    data = request.data
    serializer = CreateOrUpdateChatMessageSerializer(data=data, context={'request': request, })
    if serializer.is_valid():
        with transaction.atomic():
            instance = serializer.save(user=request.user)
            message_serializer = ChatMessageSerializer(instance, context={'request': request, })
            # print message_serializer.data
            message_id = message_serializer.instance.id
            message = get_object_or_404(ChatMessage, pk=message_id)
            message_serializer = ChatMessageSerializer(message, context={'request': request, })
            return Response(message_serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def update_message(request, pk):
    data = request.data
    message = get_object_or_404(ChatMessage, pk=pk)
    serializer = CreateOrUpdateChatMessageSerializer(message, data=data, context={'request': request, })
    if serializer.is_valid():
        with transaction.atomic():
            instance = serializer.save()
            message_serializer = ChatMessageSerializer(instance, context={'request': request, })
            return Response(message_serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# class AttrPKField(serializers.PrimaryKeyRelatedField):
#     def get_queryset(self):
#         user = self.context['request'].user
#         queryset = User.objects.get(id=user.id)
#         return queryset


class CreateOrUpdateRatingReviewSerializer(serializers.Serializer):
    lab_service = serializers.PrimaryKeyRelatedField(queryset=LabService.objects.all(), required=False)
    lab = serializers.PrimaryKeyRelatedField(queryset=Lab.objects.all(), required=False)
    user = serializers.PrimaryKeyRelatedField(queryset=User.objects.all(), required=False)
    title = serializers.CharField(max_length=50, required=False)
    rating = serializers.ChoiceField(choices=RatingReview.RATINGS, required=False)
    content = serializers.CharField(max_length=None, min_length=None, allow_blank=True, allow_null=True,
                                    trim_whitespace=True, required=False)

    class Meta:
        model = RatingReview
        # validators = [
        #     UniqueTogetherValidator(
        #         queryset=RatingReview.objects.all(),
        #         fields=(('lab', 'user'))
        #     )
        # ]
        fields = (
            u'id',
            'lab_service',
            'lab',
            'user',
            'title',
            'created',
            'modified',
            'rating',
            'content',
            'is_approved'
            # '__all__'
        )
        read_only_fields = (
            u'id',
            # 'lab_service',
            # 'lab',
            # 'user',
            # 'title',
            'created',
            'modified',
            # 'rating',
            # 'content',
            'is_approved'
        )

    def update(self, instance, validated_data):
        """
        :param instance: It is existing object
        :param validated_data: data is from request to update object
        :return: return updated object through response
        """
        instance.lab_service = validated_data.get('lab_service', instance.lab_service)
        instance.lab = validated_data.get('lab', instance.lab)
        instance.user = validated_data.get('user', instance.user)
        instance.title = validated_data.get('title', instance.title)
        instance.rating = validated_data.get('rating', instance.rating)
        instance.content = validated_data.get('content', instance.content)
        instance.save()
        return instance

    def create(self, validated_data):
        """
        :param validated_data: data from request to create new object
        :return: return created object to user through response
        """
        # request = self.context.get('request')
        response = None
        # review_errors = []
        # form_dict = {}
        # form_dict.update(validated_data)
        try:
            response = RatingReview.objects.create(**validated_data)
        except Exception as e:
            logger.exception("error while rating the review.")
            # review_errors.append("Unexpected Error Occurred. Unable to submit rating review. ")
        else:
            pass
        finally:
            pass

        return response


@api_view(['POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def create_lab_rating(request):
    data = request.data
    serializer = CreateOrUpdateRatingReviewSerializer(data=data, context={'request': request, })
    if serializer.is_valid():
        with transaction.atomic():
            instance = serializer.save(user=request.user)
            review = RatingReviewSerializer(instance, context={'request': request, })
        return Response(review.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def update_lab_review(request, pk):
    data = request.data
    rating_review = get_object_or_404(RatingReview, pk=pk)
    serializer = CreateOrUpdateRatingReviewSerializer(rating_review, data=data, context={'request': request, })
    if serializer.is_valid():
        with transaction.atomic():
            serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def get_filters(request):

    certificates = Certificate.objects.filter(certificates__in=Lab.objects.all()).distinct()
    cert_serializer = CertificateSerializer(certificates, context={'request': request, }, many=True)

    services = Service.objects.filter(services__in=Lab.objects.all()).distinct()
    services_serializer = ServicesSerializer(services, context={'request': request, }, many=True)

    filters = {
        'certificates': cert_serializer.data,
        'services': services_serializer.data,
    }

    return Response(filters)
