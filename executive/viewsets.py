import datetime
# import the logging library
import logging

from accounts.models import UserProfile
from checkout.models import Order
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from django.db.models import Sum
from django.http import Http404, HttpResponseBadRequest
from executive.models import (BannerItem, CommissionAgainstOrder,
                              CommissionSlab, Executive,
                              ExecutiveCollectedOffer, ExecutiveCustomer,
                              OfferBanner, Payment, PaymentLine, Resource)
from myecommshop.settings import EMAIL_SUPERADMIN_USER, SITE_URL, SITE_NAME
from myutils.mail_utils import send_mail_util
from myutils.msg91 import SendMessage
from myutils.rest_utils import DefaultsMixin
from rest_framework import serializers, status
from rest_framework.authentication import TokenAuthentication
from rest_framework.decorators import (api_view, authentication_classes,
                                       permission_classes)
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

# Get an instance of a logger
logger = logging.getLogger(__name__)


class CreateUserSerializer(serializers.HyperlinkedModelSerializer):
    class Meta:
        model = User
        fields = ('email', 'username', 'first_name', 'last_name', 'password')
        extra_kwargs = {'password': {'write_only': True}}

    def validate(self, data):

        username = data.get('username')
        if username:
            try:
                User.objects.get(username=username)
                raise serializers.ValidationError(
                    {'username': "This username is already taken up. Please pick another one."})
            except User.DoesNotExist:
                pass

        user = User(**data)

        # get the password from the data
        password = data.get('password')

        errors = dict()
        try:
            # validate the password and catch the exception
            validate_password(password=password, user=User)

        # the exception raised here is different than serializers.ValidationError
        except serializers.ValidationError as e:
            errors['password'] = list(e.message)

        if errors:
            raise serializers.ValidationError(errors)

        # return data
        return super(CreateUserSerializer, self).validate(data)


class ExecutiveProfileSerializer(serializers.ModelSerializer):
    user = CreateUserSerializer()
    area_of_operation = serializers.CharField(source='area_of_operation.name')
    city = serializers.CharField(source='city.name')
    state = serializers.CharField(source='state.name')

    class Meta:
        model = Executive
        fields = (
            u'id',
            "email",
            "phone",
            "alternate_phone",
            "area_of_operation",
            "name",
            "address_1",
            "address_2",
            "city_name",
            "city",
            "state",
            "country",
            "zip",
            "bank_name",
            "account_holder_name",
            "account_no",
            "ifsc_code",
            "bank_branch",
            "is_employee",
            "company_name",
            "user"
        )


class ExecutiveSerializer(serializers.ModelSerializer):
    user = CreateUserSerializer()

    class Meta:
        model = Executive
        fields = (
            u'id',
            "email",
            "phone",
            "area_of_operation",
            "city_name",
            "city",
            "state",
            "user",
            "is_employee",
            "company_name"
        )

        # exclude = (
        #     "id",
        #     "created",
        #     "modified",
        #     "activation_key",
        #     "key_expires",
        #     "unique_code",
        #     "nth_executive_in_city",
        # )

    def create(self, validated_data):
        user_data = validated_data.pop('user')
        user = User(
            email=user_data['email'],
            username=user_data['username']
        )
        user.set_password(user_data['password'])
        # user email verification disabled for now **************
        # user.is_active = True
        user.is_active = False
        user.save()

        executive = Executive.objects.create(user=user, **validated_data)

        return executive

    def validate_area_of_operation(self, value):
        if not value:
            raise serializers.ValidationError('Area of Operation is required to link Doctors!')

        return value

    def validate_email(self, value):
        if not value:
            raise serializers.ValidationError('This is a required field !')

        else:
            try:
                Executive.objects.get(email=value)
                raise serializers.ValidationError('There is already a user registered with this email id !')

            except Executive.MultipleObjectsReturned:
                raise serializers.ValidationError('There is already a user registered with this email id !')

            except Executive.DoesNotExist:
                pass

        return value

    def validate(self, data):
        is_employee = data['is_employee']
        company_name = data['company_name']
        if is_employee == True and company_name.strip() == '':
            raise serializers.ValidationError({'company_name': 'This is a required field !'})

        return data


@api_view(['POST'])
def executive_register(request):
    executive_register_form = ExecutiveSerializer(data=request.data, context={'request': request, })
    executive_valid = executive_register_form.is_valid()

    if executive_valid:
        with transaction.atomic():
            executive = executive_register_form.save()

            user_profile = UserProfile()

            user_profile.phone = executive.phone
            user_profile.email = executive.email
            user_profile.city = executive.area_of_operation
            user_profile.shipping_city = executive.area_of_operation
            user_profile.billing_city = executive.area_of_operation
            user_profile.user = executive.user
            user_profile.save()

        if executive:
            # print "sending mail"
            # send mail for email confirmation ***************
            username = executive.user.username
            email = executive.email

            # AccountConfirmationThread(request, username,email, activation_key).start()
            context = {'username': username, 'SITE_URL': SITE_URL, 'activation_key': executive.activation_key}
            # comment out user email verification for time being *******************
            try:
                send_mail_util('mailers_inline_css/executive-account-confirmation.html', "Account confirmation",
                               [email], request, context)
            except Exception as e:
                logger.exception("error while sending account confirmation mail to executive")
                raise e

            context = {'username': username, 'SITE_URL': SITE_URL, }
            try:
                send_mail_util('mailers_inline_css/executive-registration.html', "Executive Registration",
                               EMAIL_SUPERADMIN_USER.split(','), request, context)
            except Exception as e:
                logger.exception("error while sending executive-registration-mail-to-superadmin")
                # raise e

            try:
                mobiles = executive.phone

                message = "Thank you for choosing %s. We look forward to serve you." %SITE_NAME
                SendMessage().send(mobiles, message)
            except Exception as e:
                logger.exception("error while sending account confirmation message to executive")

        return Response(executive_register_form.data, status=status.HTTP_201_CREATED)

    else:
        pass

    return Response(executive_register_form.errors, status=status.HTTP_400_BAD_REQUEST)


class RetrieveExecutiveView(DefaultsMixin, APIView):
    """
    Retrieve, update or delete a snippet instance.
    """

    def get_object(self, user):
        try:
            return Executive.objects.get(user=user)
        except Executive.DoesNotExist:
            raise Http404

    def get(self, request):
        if not request.user.is_active:
            raise Http404
        executive = self.get_object(user=request.user)
        serializer = ExecutiveProfileSerializer(executive, context={'request': request, })
        return Response(serializer.data)


class UserFNameLNameUpdateSerializer(serializers.ModelSerializer):
    first_name = serializers.CharField(max_length=30, required=True)
    last_name = serializers.CharField(max_length=30, required=True)

    class Meta:
        model = User
        fields = ('first_name', 'last_name')

    def validate_first_name(self, value):
        if not value:
            raise serializers.ValidationError('This is a required field !')
        return value

    def validate_last_name(self, value):
        if not value:
            raise serializers.ValidationError('This is a required field !')
        return value

    def update(self, instance, validated_data):
        instance.first_name = validated_data.get('first_name', instance.first_name)
        instance.last_name = validated_data.get('last_name', instance.last_name)
        instance.save()
        return instance


class UserEmailUpdateSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(required=True)

    class Meta:
        model = User
        fields = ('email',)

    def validate_email(self, value):
        if not value:
            raise serializers.ValidationError('This is a required field !')
        else:
            try:
                Executive.objects.get(email=value)
                raise serializers.ValidationError('There is already a user registered with this email id !')

            except Executive.MultipleObjectsReturned:
                raise serializers.ValidationError('There is already a user registered with this email id !')

            except Executive.DoesNotExist:
                pass

        return value

    def update(self, instance, validated_data):
        instance.email = validated_data.get("email", instance.email)
        instance.save()
        return instance


class ExecutiveBankDetailsUpdateSerializer(serializers.ModelSerializer):
    bank_name = serializers.CharField(max_length=255, required=True)
    account_holder_name = serializers.CharField(max_length=100, required=True)
    account_no = serializers.CharField(max_length=64, required=True)
    ifsc_code = serializers.CharField(max_length=32, required=True)
    bank_branch = serializers.CharField(max_length=100, required=False)

    class Meta:
        model = Executive
        fields = ('bank_name', 'account_holder_name', 'account_no', 'ifsc_code', 'bank_branch')

    def update(self, instance, validated_data):
        instance.bank_name = validated_data.get("bank_name", instance.bank_name)
        instance.account_holder_name = validated_data.get("account_holder_name", instance.account_holder_name)
        instance.account_no = validated_data.get("account_no", instance.account_no)
        instance.ifsc_code = validated_data.get("ifsc_code", instance.ifsc_code)
        instance.bank_branch = validated_data.get("bank_branch", instance.bank_branch)
        instance.save()
        return instance


class ExecutiveAddressDetailsUpdateSerializer(serializers.ModelSerializer):
    # name = serializers.CharField(max_length=100, required=True)
    # alternate_phone = serializers.CharField(max_length=20, required=False)
    # address_1 = serializers.CharField(max_length=255, required=True)
    # address_2 = serializers.CharField(max_length=255, required=True)
    # city = serializers.PrimaryKeyRelatedField(queryset=City.objects.all(), required=True)
    # state = serializers.PrimaryKeyRelatedField(queryset=StateProvince.objects.all(), required=True)
    # zip = serializers.CharField(max_length=10, required=True)
    is_employee = serializers.BooleanField(required=True)
    company_name = serializers.CharField(max_length=255, required=False)

    class Meta:
        model = Executive
        fields = ('name',
                  'address_1',
                  'address_2',
                  'city_name',
                  'city',
                  'state',
                  'country',
                  'zip',
                  'alternate_phone',
                  'is_employee',
                  'company_name'
                  )

    def validate_name(self, value):
        if not value:
            raise serializers.ValidationError('This is a required field !')
        return value

    def validate_address_1(self, value):
        if not value:
            raise serializers.ValidationError('This is a required field !')
        return value

    def validate_address_2(self, value):
        if not value:
            raise serializers.ValidationError('This is a required field !')
        return value

    def validate_city(self, value):
        if not value:
            raise serializers.ValidationError('This is a required field !')
        return value

    def validate_state(self, value):
        if not value:
            raise serializers.ValidationError('This is a required field !')
        return value

    def validate_zip(self, value):
        if not value:
            raise serializers.ValidationError('This is a required field !')
        return value

    def validate_is_employee(self, value):
        if value is None:
            raise serializers.ValidationError('This is a required field !')
        return value

    def validate(self, data):
        is_employee = data.get('is_employee', False)
        company_name = data.get('company_name', None)
        if is_employee and not company_name:
            raise serializers.ValidationError({'company_name', 'This is a required field !'})
        return data

    def update(self, instance, validated_data):
        instance.name = validated_data.get("name", instance.name)
        instance.address_1 = validated_data.get("address_1", instance.address_1)
        instance.address_2 = validated_data.get("address_2", instance.address_2)
        instance.city_name = validated_data.get("city_name", instance.city_name)
        instance.city = validated_data.get("city", instance.city)
        instance.state = validated_data.get("state", instance.state)
        instance.country = validated_data.get("country", instance.country)
        instance.zip = validated_data.get("zip", instance.zip)
        instance.alternate_phone = validated_data.get("alternate_phone", instance.alternate_phone)
        instance.is_employee = validated_data.get("is_employee", instance.is_employee)
        instance.company_name = validated_data.get("company_name", instance.company_name)
        instance.save()
        return instance


@api_view(['POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def user_fnamelname_update(request):
    user = request.user

    if user:
        data = request.data
        user_name_form = UserFNameLNameUpdateSerializer(instance=user, data=data, context={"request": request, })
        if user_name_form.is_valid():
            with transaction.atomic():
                instance = user_name_form.save()

                user_serializer = CreateUserSerializer(instance, context={"request": request})
                return Response(user_serializer.data, status=status.HTTP_200_OK)
        else:
            return Response(user_name_form.errors, status=status.HTTP_304_NOT_MODIFIED)
    return Response(status=status.HTTP_401_UNAUTHORIZED)


@api_view(['POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def user_email_update(request):
    executive = None
    try:
        executive = Executive.objects.get(user=request.user)
    except Executive.DoesNotExist:
        raise Http404

    if executive:
        data = request.data
        if executive.email == data["email"]:
            executive_ser = ExecutiveProfileSerializer(executive, context={"request": request, })
            return Response(executive_ser.data, status=status.HTTP_304_NOT_MODIFIED)
        user_email_form = UserEmailUpdateSerializer(instance=executive.user, data=data, context={"request": request, })
        if user_email_form.is_valid():
            with transaction.atomic():
                instance = user_email_form.save()
                executive.email = instance.email
                executive_serializer = ExecutiveProfileSerializer(executive, context={"request": request, })
                executive.save()
                return Response(executive_serializer.data, status=status.HTTP_200_OK)
        else:
            return Response(user_email_form.errors, status=status.HTTP_304_NOT_MODIFIED)
    return Response(status=status.HTTP_401_UNAUTHORIZED)


@api_view(['POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def executive_bank_details_update(request):
    executive = None
    try:
        executive = Executive.objects.get(user=request.user)
    except Executive.DoesNotExist:
        raise Http404

    if executive:
        data = request.data
        executive_bank_details_form = ExecutiveBankDetailsUpdateSerializer(instance=executive, data=data,
                                                                           context={"request": request, })
        if executive_bank_details_form.is_valid():
            with transaction.atomic():
                instance = executive_bank_details_form.save()
                executive_serializer = ExecutiveProfileSerializer(instance, context={"request": request, })
                executive.save()
                return Response(executive_serializer.data, status=status.HTTP_200_OK)
        else:
            return Response(executive_bank_details_form.errors, status=status.HTTP_304_NOT_MODIFIED)
    return Response(status=status.HTTP_401_UNAUTHORIZED)


@api_view(['POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def executive_address_update(request):
    executive = None
    try:
        executive = Executive.objects.get(user=request.user)
    except Executive.DoesNotExist:
        raise Http404

    if executive:
        data = request.data
        executive_address_form = ExecutiveAddressDetailsUpdateSerializer(instance=executive, data=data,
                                                                         context={"request": request, })
        if executive_address_form.is_valid():
            with transaction.atomic():
                instance = executive_address_form.save()
                executive_serializer = ExecutiveProfileSerializer(instance, context={"request": request, })
                executive.save()
                return Response(executive_serializer.data, status=status.HTTP_200_OK)
        else:
            return Response(executive_address_form.errors, status=status.HTTP_304_NOT_MODIFIED)
    return Response(status=status.HTTP_401_UNAUTHORIZED)


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = (
            u'id',
            'email',
            'phone',
            'city',
            'city_soundex_code',
            'registered_year_code',
            'is_doctor',
            'doctor_registration_no',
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
            'nth_customer_in_city',
        )


class ExecutiveCustomerSerializer(serializers.ModelSerializer):
    userprofile = UserProfileSerializer()

    class Meta:
        model = User
        fields = (
            u'id',
            'username',
            'first_name',
            'last_name',
            'email',
            'userprofile',
        )


class RetrieveExecutiveCustomersView(DefaultsMixin, APIView):
    def get_object(self, user):
        try:
            return Executive.objects.get(user=user)
        except Executive.DoesNotExist:
            raise Http404

    def get(self, request):
        executive = self.get_object(user=request.user)

        executive_customers = ExecutiveCustomer.objects.filter(executive=executive).values('customer__id')

        customers = User.objects.filter(id__in=executive_customers)

        serializer = ExecutiveCustomerSerializer(customers, many=True, context={"request": request})

        return Response(serializer.data)


class ExecutivePaymentSerializer(serializers.ModelSerializer):
    executive = serializers.IntegerField(source='executive.id', required=False)
    transaction_ref_no = serializers.CharField(max_length=128, required=False)

    class Meta:
        model = Payment
        fields = (
            u'id',
            'created',
            'modified',
            'executive',
            'amount',
            'account_name',
            'account_no',
            'account_ifsc_code',
            'account_bank_name',
            'account_branch',
            'transaction_ref_no',
            'executive_confirmed',
        )

    def update(self, instance, validated_data):
        executive_confirmed = validated_data.get('executive_confirmed', None)
        if executive_confirmed:
            instance.executive_confirmed = executive_confirmed
            instance.save()

        return instance

    def validate(self, data):
        executive_confirmed = data['executive_confirmed']
        if not executive_confirmed:
            raise serializers.ValidationError({'executive_confirmed': 'This field required !'})

        return data


class ExecutiveLastPaymentView(DefaultsMixin, APIView):
    def get_object(self, user):
        payments = Payment.objects.filter(executive__user=user)
        if payments:
            payment = payments.order_by('-pk')[0]
            return payment
        return None

    def get(self, request):
        user = request.user
        payment = self.get_object(user=user)
        if payment:
            serializer = ExecutivePaymentSerializer(payment, context={"request": request})
            return Response(serializer.data)
        return Response({"details": "No details found"}, status=status.HTTP_404_NOT_FOUND)


class RetrieveExecutivePaymentsView(DefaultsMixin, APIView):
    def get_object(self, user):
        try:
            return Executive.objects.get(user=user)
        except Executive.DoesNotExist:
            raise Http404

    def get(self, request):
        executive = self.get_object(user=request.user)
        today = datetime.datetime.now()
        payments = Payment.objects.filter(executive=executive, created__year=today.year)

        serializer = ExecutivePaymentSerializer(payments, many=True, context={"request": request})

        return Response(serializer.data)


@api_view(['POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def executive_payment_confirm_update(request, pk):
    try:
        executive = Executive.objects.get(user=request.user)
    except Executive.DoesNotExist:
        raise HttpResponseBadRequest

    data = request.data

    payment = get_object_or_404(Payment, pk=pk, executive=executive)
    executive_payment_form = ExecutivePaymentSerializer(payment, data=data, context={"request": request})

    if executive_payment_form.is_valid():
        with transaction.atomic():
            instance = executive_payment_form.save()

            return Response(executive_payment_form.data, status=status.HTTP_201_CREATED)

    else:
        pass

    return Response(executive_payment_form.errors, status=status.HTTP_400_BAD_REQUEST)


class ResourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Resource
        fields = (
            u'id',
            'title',
            'description',
            'document',
            'url_ref'
        )


class ExecutiveResourceView(DefaultsMixin, APIView):
    def get_queryset(self):
        resources = Resource.objects.all().order_by('-pk')
        return resources

    def get(self, request):
        resources = self.get_queryset()
        serializer = ResourceSerializer(resources, many=True, context={"request": request})
        return Response(serializer.data)


class BannerItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = BannerItem
        fields = (
            u'id',
            'image',
            'link',
            'coupon_code'
        )


class OfferBannerSerializer(serializers.ModelSerializer):
    offer_banner_items = BannerItemSerializer(many=True)

    class Meta:
        model = OfferBanner
        fields = (
            u'id',
            'created',
            'modified',
            'title',
            'time_interval_in_secs',
            'offer_banner_items'
        )


class ExecutiveOfferBannerView(DefaultsMixin, APIView):
    def get_queryset(self):
        banners = OfferBanner.timeframed.filter().order_by('-modified')

        return banners

    def get(self, request):
        banners = self.get_queryset()

        serializer = OfferBannerSerializer(banners, many=True, context={"request": request})

        return Response(serializer.data)


class OrderSerializer(serializers.ModelSerializer):
    total_commission = serializers.DecimalField(max_digits=9, decimal_places=2, read_only=True)
    status = serializers.SerializerMethodField()

    class Meta:
        model = Order

        fields = (
            "id",
            "order_date",
            "delivery_date",
            "status",
            "vendor_title",
            "vendor_exact_business_name",
            "payment_method",
            "order_total",
            "user",
            "vendor",
            "vendor_city",
            "total_commission",
        )

    def get_status(self, obj):
        return obj.get_status_display()


class CustomerOrdersHistoryView(DefaultsMixin, APIView):
    def get_queryset(self, executive_customer):
        order_ids = CommissionAgainstOrder.objects.filter(
            executive=executive_customer.executive, order__user_id=executive_customer.customer_id).values_list(
            'order_id', flat=True)

        orders = Order.objects.filter(id__in=order_ids, created__gte=datetime.datetime.now() - datetime.timedelta(
            days=90)).annotate(total_commission=Sum('order_commissions__commission_amount')).order_by('-id')

        return orders

    def get(self, request):
        customer_id = request.GET.get('customer_id', None)

        executive_customer = get_object_or_404(ExecutiveCustomer, executive__user=request.user, customer_id=customer_id)

        orders = self.get_queryset(executive_customer)

        serializer = OrderSerializer(orders, many=True, context={"request": request})

        return Response(serializer.data)


class CommissionSlabSerializer(serializers.ModelSerializer):
    class Meta:
        model = CommissionSlab

        fields = (
            'id',
            'start',
            'end',
            'title',
            'description',
            'commission_type',
            'commission_apply_for',
            'percent',
            'max_amount_limit',
            'amount',
            'term_and_conditions'
        )


class ExecutiveCollectedOfferSerializer(serializers.ModelSerializer):
    commission_slab = CommissionSlabSerializer()

    class Meta:
        model = ExecutiveCollectedOffer

        fields = (
            'id',
            'executive',
            'commission_slab',
            'is_collected'
        )


class CollectedOffers(DefaultsMixin, APIView):
    def get_queryset(self, executive):
        commission_slabs = CommissionSlab.timeframed.all()

        collected_offers = ExecutiveCollectedOffer.objects.filter(commission_slab__in=commission_slabs,
                                                                  executive=executive)
        return collected_offers

    def get(self, request):
        executive = get_object_or_404(Executive, user=request.user)

        collected_offers = self.get_queryset(executive)
        serializer = ExecutiveCollectedOfferSerializer(collected_offers, many=True, context={'request': request, })

        return Response(serializer.data)


class NonCollectedOffers(DefaultsMixin, APIView):
    def get_queryset(self, executive):
        commission_slabs = CommissionSlab.timeframed.all()

        collected_offers = ExecutiveCollectedOffer.objects.filter(
            commission_slab__in=commission_slabs, executive=executive).values_list('commission_slab_id', flat=True)

        offers = commission_slabs.exclude(id__in=collected_offers)

        return offers

    def get(self, request):
        executive = get_object_or_404(Executive, user=request.user)

        offers = self.get_queryset(executive)
        serializer = CommissionSlabSerializer(offers, many=True, context={'request': request, })

        return Response(serializer.data)


class CommissionAgainstOrderSerializer(serializers.ModelSerializer):
    order_item = serializers.CharField(source='order_item.title', read_only=True)
    slab_title = serializers.CharField(source='commission_slab.title', read_only=True)
    commission_type = serializers.CharField(source='commission_slab.commission_type', read_only=True)
    commission_apply_for = serializers.CharField(source='commission_slab.commission_apply_for', read_only=True)
    percent = serializers.DecimalField(source='commission_slab.percent', max_digits=9, decimal_places=2,
                                       read_only=True)
    max_amount_limit = serializers.DecimalField(source='commission_slab.max_amount_limit', max_digits=9,
                                                decimal_places=2,
                                                read_only=True)
    amount = serializers.DecimalField(source='commission_slab.amount', max_digits=9, decimal_places=2,
                                      read_only=True)

    class Meta:
        model = CommissionAgainstOrder

        fields = (
            'id',
            'commission_amount',
            'order',
            'slab_title',
            'order_item',
            'commission_type',
            'commission_apply_for',
            'percent',
            'max_amount_limit',
            'amount'
        )


class PaymentLineSerializer(serializers.ModelSerializer):
    commission_against_order = CommissionAgainstOrderSerializer()

    class Meta:
        model = PaymentLine
        fields = (
            u'id',
            'payment',
            'commission_against_order',
        )


class PaymentDetailsView(DefaultsMixin, APIView):
    def get_queryset(self, pk, user):
        payment_lines = PaymentLine.objects.filter(payment__id=pk, payment__executive__user=user).order_by(
            'commission_against_order__order_id'
        )
        return payment_lines

    def get(self, request, pk):
        user = request.user
        payment_lines = self.get_queryset(pk=pk, user=user)

        serializer = PaymentLineSerializer(payment_lines, many=True, context={"request": request})

        return Response(serializer.data)


class ExecutiveCollectedOfferSaveSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExecutiveCollectedOffer

        fields = (
            'executive',
            'commission_slab'
        )


class CollectCommissionOfferView(DefaultsMixin, APIView):
    def check_object_already_exist(self, executive, slab):
        try:
            obj = ExecutiveCollectedOffer.objects.get(executive=executive, commission_slab=slab)
            return obj
        except ExecutiveCollectedOffer.DoesNotExist:
            return None

    def post(self, request):
        user = request.user
        slab_id = request.POST.get("slab_id", "")
        executive = get_object_or_404(Executive, user=user)
        slab = get_object_or_404(CommissionSlab, pk=slab_id)

        obj = self.check_object_already_exist(executive, slab)

        if not obj:
            data = {"executive": executive.id, "commission_slab": slab.id}
            serializer = ExecutiveCollectedOfferSaveSerializer(data=data)
            if serializer.is_valid():
                instance = serializer.save()
                serializer = ExecutiveCollectedOfferSerializer(instance, context={'request': request, })
                return Response(serializer.data, status=status.HTTP_201_CREATED)
        else:
            serializer = ExecutiveCollectedOfferSerializer(obj, context={'request': request, })
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
