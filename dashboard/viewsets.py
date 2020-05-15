import collections
import logging

from django.contrib.auth.models import User
from django.core.mail import mail_managers
from django.db import transaction
from django.db.models import Count, Sum
from django.http import Http404
from django.utils import timezone
from rest_framework import serializers, generics, status
from rest_framework.authentication import TokenAuthentication
from rest_framework.decorators import api_view, permission_classes, authentication_classes, parser_classes
from rest_framework.generics import get_object_or_404
from rest_framework.parsers import FileUploadParser, FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet
from wkhtmltopdf.views import PDFTemplateView

from catalog.models import Vendor, VendorAdminUser, VendorProduct, ProductStockSummary
from checkout.models import Order, OrderReturn, OrderItem, OrderReturnItem, OrderPickupRequest, OrderCancelReason, \
    Invoice, InvoiceLineItem, OrderConversation
from dashboard.forms import VendorAdminMonthwiseFilterForm, VendorAdminDaywiseFilterForm, OrderFilterForm, \
    ShipDocUploadForm, InvoiceDocUploadForm
from dashboard.models import VendorAdminDashboardPref
from dashboard.views import get_order_summary_for_today, get_order_summary_for_yesterday, \
    get_order_summary_for_this_week, get_order_summary_for_this_month, get_order_summary_for_last_month, \
    get_order_summary_till_date, relativedelta, get_pending_orders, get_order_summary_quarterwise, \
    get_order_summary_day_and_month_wise
from myecommshop.settings import SITE_URL
from myutils.rest_utils import DefaultsAdminMixin
from support.models import Query, Conversation

# Get an instance of a logger
logger = logging.getLogger(__name__)


def allow_admin_users_only(request):
    if not request.user.is_authenticated and not request.user.is_staff or request.user.is_superuser:
        raise Http404


class UserSerializer(serializers.ModelSerializer):
    """
    serializer for user
    """

    class Meta:
        model = User
        fields = ('id', 'username')


class VendorInfoSerializer(serializers.HyperlinkedModelSerializer):
    """
    serializer for vendor detail
    """

    class Meta:
        model = Vendor
        fields = ('url',
                  'id',
                  # 'created',
                  # 'modified',
                  'title',
                  'description',
                  'slug',
                  # 'year_established',
                  # 'no_of_employees' ,
                  'logo',
                  'punch_line',
                  'addressline1',
                  'addressline2',
                  'zipcode',
                  'phone_number',
                  # 'fax',
                  # 'email',
                  # 'contact_person',
                  # 'contact_person_email',
                  # 'contact_person_phone',
                  # 'exact_business_name',
                  # 'pan_number',
                  # 'tin',
                  # 'tan',
                  # 'cst',
                  # 'drug_license_number',
                  # 'drug_license_date',
                  # 'bank_account_name' ,
                  # 'bank_account_no' ,
                  # 'bank_ifsc_code' ,
                  # 'do_you_sell_online' ,
                  # 'no_of_outlets' ,
                  # 'product_categories_interested_in' ,
                  # 'website' ,
                  # 'status',
                  # 'company_type' ,
                  'state',
                  'city',
                  'locations',
                  )
        # fields = '__all__'


class RetrieveVendorProfileView(DefaultsAdminMixin, APIView):
    """
    Retrieve, update or delete a snippet instance.
    """

    def get_object(self, user):

        if not user.is_authenticated and not user.is_staff and user.is_superuser:
            raise Http404
        try:

            vendor_admin = VendorAdminUser.objects.select_related('vendor').get(user=user, vendor__status='approved')
            vendor_slug = vendor_admin.vendor.slug

            vendor = Vendor.objects.get(slug=vendor_slug)

            return vendor
        except User.DoesNotExist:
            raise Http404

    def get(self, request):
        vendor = self.get_object(request.user)
        serializer = VendorInfoSerializer(vendor, context={'request': request, })
        return Response(serializer.data)


vendor_profile = RetrieveVendorProfileView.as_view()


# class ObtainAuthTokenForStaff(APIView):

#     def create_request_obj(self, request, token):
#         # request.method = 'GET'
#         request['Authorization'] = 'Token ' + token
#         return request

#     def post(self, request, *args, **kwargs):
#         res_auth = ObtainAuthToken.as_view()(request).render()
#         res_txt = force_text(res_auth.content, encoding=res_auth.charset)
#         response = HttpResponse({res_txt}, content_type='application/json; charset=utf-8')
#         token_key_dict = ast.literal_eval(response.getvalue())
#         token = token_key_dict['token']

#         token_str = 'Token ' + token
#         c = Client()
#         c.get(path='/',
#               headers={'WWW-Authenticate': token_str, 'encoding': 'utf-8', 'Content-Type': 'application/json'})
#         # c = request
#         # example using a query string param
#         # c.get('/some/path/', {'qs_param': 'foo'}, **{'HTTP_USER_AGENT': 'silly-human', 'REMOTE_ADDR': '127.0.0.1'})

#         # example without a query string param
#         # c.get('/', **{'Authorization': token_str, 'encoding': 'utf-8', 'format': 'application/json'})
#         request.META['WWW-Authenticate'] = str(token_str)
#         vendor = RetrieveVendorProfileView.as_view()(request).render()
#         print vendor
#         return Response({})


@api_view(['GET', 'POST'])
@permission_classes((IsAuthenticated, IsAdminUser,))
@authentication_classes((TokenAuthentication,))
def order_summary(request):
    allow_admin_users_only(request)
    vendor_admin = get_object_or_404(VendorAdminUser, user=request.user, vendor__status='approved')
    if vendor_admin.vendor is None:
        raise AttributeError('No Vendor specified in Url !')

    vendor_slug = vendor_admin.vendor.slug

    today_c, today_v = get_order_summary_for_today(vendor_slug)
    yest_c, yest_v = get_order_summary_for_yesterday(vendor_slug)
    this_week_c, this_week_v = get_order_summary_for_this_week(vendor_slug)
    this_month_c, this_month_v = get_order_summary_for_this_month(vendor_slug)
    last_month_c, last_month_v = get_order_summary_for_last_month(vendor_slug)
    till_date_c, till_date_v = get_order_summary_till_date(vendor_slug)

    daywise_from_date = None
    daywise_thru_date = None

    monthwise_from_date = None
    monthwise_thru_date = None

    user_pref = None

    user_pref_qs = VendorAdminDashboardPref.objects.filter(vendor_admin=vendor_admin)

    if user_pref_qs:
        user_pref = user_pref_qs.first()

        if daywise_from_date:
            daywise_from_date = user_pref.daywise_from_date + relativedelta(hour=0, minute=0)

        if daywise_thru_date:
            daywise_thru_date = user_pref.daywise_thru_date + relativedelta(hour=23, minute=59)

        if monthwise_from_date:
            monthwise_from_date = user_pref.monthwise_from_date + relativedelta(hour=0, minute=0)

        if monthwise_thru_date:
            monthwise_thru_date = user_pref.monthwise_thru_date + relativedelta(hour=23, minute=59)

    if not daywise_from_date:
        daywise_thru_date = timezone.now() + relativedelta(hour=0, minute=0)
        daywise_from_date = daywise_thru_date + relativedelta(days=-365, hour=23, minute=59)

    if not monthwise_from_date:
        monthwise_thru_date = timezone.now() + relativedelta(hour=0, minute=0)
        monthwise_from_date = monthwise_thru_date + relativedelta(days=-365, hour=23, minute=59)

    # Day wise Filters ***********
    if request.method == 'POST' and request.POST.get('filter_type') == 'daywise':
        # create a form instance and populate it with data from the request:
        daywise_form = VendorAdminDaywiseFilterForm(request.POST, instance=user_pref)
        # check whether it's valid:
        if daywise_form.is_valid():
            # process the data in daywise_form.cleaned_data as required
            # ...
            f_date = daywise_form.cleaned_data.get('daywise_from_date')
            t_date = daywise_form.cleaned_data.get('daywise_thru_date')

            if not request.user.is_superuser:
                user_pref = daywise_form.save(commit=False)
                user_pref.vendor_admin = vendor_admin
                user_pref.save()

            daywise_from_date = f_date + relativedelta(hour=0, minute=0)
            daywise_thru_date = t_date + relativedelta(hour=23, minute=59)
            daywise_summ, month_summ = get_order_summary_day_and_month_wise(vendor_slug, daywise_from_date,
                                                                            daywise_thru_date,
                                                                            monthwise_from_date, monthwise_thru_date)
            return Response({'daywise_summ': daywise_summ})
        else:
            pass

    # monthwise filter *********************************
    if request.method == 'POST' and request.POST.get('filter_type') == 'monthwise':

        # create a form instance and populate it with data from the request:
        monthwise_form = VendorAdminMonthwiseFilterForm(request.POST, instance=user_pref)
        # check whether it's valid:
        if monthwise_form.is_valid():
            # process the data in monthwise_form.cleaned_data as required
            # ...

            f_date = monthwise_form.cleaned_data.get('monthwise_from_date')
            t_date = monthwise_form.cleaned_data.get('monthwise_thru_date')
            if not request.user.is_superuser:
                user_pref = monthwise_form.save(commit=False)
                user_pref.vendor_admin = vendor_admin
                user_pref.save()

            monthwise_from_date = f_date + relativedelta(hour=0, minute=0)
            monthwise_thru_date = t_date + relativedelta(hour=23, minute=59)
            daywise_summ, month_summ = get_order_summary_day_and_month_wise(vendor_slug, daywise_from_date,
                                                                            daywise_thru_date,
                                                                            monthwise_from_date, monthwise_thru_date)
            return Response({'month_summ': month_summ})
        else:
            pass

    daywise_summ, month_summ = get_order_summary_day_and_month_wise(vendor_slug, daywise_from_date, daywise_thru_date,
                                                                    monthwise_from_date, monthwise_thru_date)
    quarterwise_summ = get_order_summary_quarterwise(vendor_slug)
    status_summ = Order.objects.filter(status__in=[Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.CANCELLED],
                                       vendor__slug=vendor_slug).values('status').annotate(order_count=Count('id'))

    # find out total pending order count
    pending_order_count = 0
    for summ in status_summ:
        pending_order_count += summ.get('order_count')

    # update status name
    for summ in status_summ:
        status = summ.get('status')
        if status == Order.SUBMITTED:
            summ['status_name'] = 'Submitted'
        if status == Order.PROCESSED:
            summ['status_name'] = 'Processed'
        if status == Order.SHIPPED:
            summ['status_name'] = 'Shipped'
        if status == Order.CANCELLED:
            summ['status_name'] = 'Cancelled'
    response_data = {'today_c': today_c, 'today_v': today_v,
                     'yest_c': yest_c, 'yest_v': yest_v,
                     'this_week_c': this_week_c, 'this_week_v': this_month_v,
                     'this_month_c': this_month_c, 'this_month_v': this_month_v,
                     'last_month_c': last_month_c, 'last_month_v': last_month_v,
                     'till_date_c': till_date_c, 'till_date_v': till_date_v,
                     'pending_order_count': pending_order_count,
                     'daywise_summ': daywise_summ, 'month_summ': month_summ, 'quarterwise_summ': quarterwise_summ,
                     'status_summ': status_summ, }

    return Response(response_data)


@api_view(['GET'])
@authentication_classes((TokenAuthentication,))
@permission_classes((IsAdminUser, IsAuthenticated,))
def catalog_summary(request):
    allow_admin_users_only(request)
    vendor_admin = get_object_or_404(VendorAdminUser, user=request.user, vendor__status='approved')
    if vendor_admin.vendor is None:
        raise AttributeError('No Vendor specified in Url !')

    vendor_slug = vendor_admin.vendor.slug

    # vendor_prod_summ_list = VendorProduct.objects.filter(vendor__slug=vendor_slug).values('vendor__title') \
    #     .annotate(product_count=Count('id'))

    # vendor_prod_summ = None
    # if vendor_prod_summ_list:
    #     vendor_prod_summ = vendor_prod_summ_list[0]

    vendor_category_summ = VendorProduct.objects.filter(vendor__slug=vendor_slug) \
        .values('product__categories__name', 'product__categories__slug') \
        .order_by('product__categories__slug').annotate(product_count=Count('id'))

    # vendor_category_products = VendorProduct.objects.filter(vendor__slug=vendor_slug)\
    #     .values('vendor__title', 'product__categories__slug', 'product__categories__name', 'product__title').order_by(
    #     'vendor__title', 'product__categories__name')
    #
    # cat_products_dict = collections.defaultdict(list)
    # for p in vendor_category_products:
    #     cat_products_dict[p.get('product__categories__slug', None)].append(p.get('product__title'))
    #
    # cat_summ = []
    # for p in vendor_category_summ:
    #     cat_products = cat_products_dict.get(p.get('product__categories__slug', None), [])
    #     cat_summ.append({'category_slug': p.get('product__categories__name', None), 'product_count': len(cat_products),
    #                      'product_list': cat_products})

    # total stock report ****
    product_stock = ProductStockSummary.objects.select_related('vendor_product') \
        .select_related('vendor_product__product').select_related('vendor_product__vendor') \
        .filter(vendor_product__vendor__slug=vendor_slug).values('vendor_product__product__title', 'quantity')

    # low stock report ****
    # low_stock_products = ProductStockSummary.objects \
    #     .select_related('vendor_product') \
    #     .select_related('vendor_product__product') \
    #     .select_related('vendor_product__vendor') \
    #     .filter(vendor_product__vendor__slug=vendor_slug, quantity__lte=5) \
    #     .values('vendor_product__vendor__title', 'vendor_product__product__title', 'quantity')

    return Response({'cat_summ': vendor_category_summ, 'product_stock': product_stock})


@api_view(['POST'])
@authentication_classes((TokenAuthentication,))
@permission_classes((IsAdminUser, IsAuthenticated,))
def category_product_stock(request):
    allow_admin_users_only(request)
    vendor_admin = get_object_or_404(VendorAdminUser, user=request.user, vendor__status='approved')
    if vendor_admin.vendor is None:
        raise AttributeError('No Vendor specified in Url !')

    vendor_slug = vendor_admin.vendor.slug

    if request.POST.get('category_slug'):
        category_slug = request.POST.get('category_slug')

        product_stock = ProductStockSummary.objects.select_related('vendor_product') \
            .select_related('vendor_product__product').select_related('vendor_product__vendor') \
            .filter(vendor_product__vendor__slug=vendor_slug, vendor_product__product__categories__slug=category_slug) \
            .values('vendor_product__product__title', 'quantity')

        return Response(product_stock)
    return Response({'details': 'Not found'}, status=status.HTTP_400_BAD_REQUEST)

    # else:
    #
    #     product_stock = ProductStockSummary.objects \
    #         .select_related('vendor_product') \
    #         .select_related('vendor_product__product') \
    #         .select_related('vendor_product__vendor') \
    #         .filter(vendor_product__vendor__slug=vendor_slug) \
    #         .values('vendor_product__vendor__title', 'vendor_product__product__title', 'quantity')
    #
    #     return Response(product_stock)


@api_view(['GET'])
@authentication_classes((TokenAuthentication,))
@permission_classes((IsAuthenticated, IsAdminUser))
def customer_summary(request):
    allow_admin_users_only(request)
    vendor_admin = get_object_or_404(VendorAdminUser, user=request.user, vendor__status='approved')
    if vendor_admin.vendor is None:
        raise AttributeError('No Vendor specified in Url !')

    vendor_slug = vendor_admin.vendor.slug

    order_qs = Order.objects.filter(vendor__slug=vendor_slug,
                                    status__in=[Order.SUBMITTED, Order.PROCESSED, Order.SHIPPED, Order.COMPLETED])

    # customer_order_summ = order_qs.values('user__username').annotate(order_count=Count('id'),
    #                                                                  order_value=Sum('order_total'))
    #
    # orders_by_city_summ = order_qs.values('shipping_city_name').annotate(order_count=Count('id'),
    #                                                                      order_value=Sum('order_total'))

    # customers_by_city = order_qs.values('user__username', 'shipping_city_name')\
    #     .annotate(order_count=Count('id'), order_value=Sum('order_total'))
    customers_by_value = order_qs.values('user__username', 'shipping_city_name', 'email', 'phone') \
        .annotate(order_count=Count('id'), order_value=Sum('order_total')).order_by('-order_value')

    # return Response({'customer_order_summ': customer_order_summ, 'orders_by_city_summ': orders_by_city_summ,
    #                  'customers_by_city': customers_by_city})
    return Response(customers_by_value)


@api_view(['GET'])
@authentication_classes((TokenAuthentication,))
@permission_classes((IsAuthenticated, IsAdminUser))
def order_returns_summary(request):
    allow_admin_users_only(request)
    vendor_admin = get_object_or_404(VendorAdminUser, user=request.user, vendor__status='approved')
    if vendor_admin.vendor is None:
        raise AttributeError('No Vendor specified in Url !')

    vendor_slug = vendor_admin.vendor.slug

    return_summary = OrderReturn.objects.filter(vendor__slug=vendor_slug).values('status').annotate(
        order_count=Count('id'))

    for summ in return_summary:
        if summ.get('status') == OrderReturn.SUBMITTED:
            summ['status_name'] = 'SUBMITTED'

        if summ.get('status') == OrderReturn.APPROVED:
            summ['status_name'] = 'APPROVED'

        if summ.get('status') == OrderReturn.DECLINED:
            summ['status_name'] = 'DECLINED'

    returns = OrderReturn.objects.select_related('user').filter(vendor__slug=vendor_slug) \
        .values('id', 'customer__username', 'order_id', 'status', 'comments', 'created', 'modified').order_by(
        '-created')
    submitted_returns = returns.filter(status=OrderReturn.SUBMITTED)
    approved_returns = returns.filter(status=OrderReturn.APPROVED)
    declined_returns = returns.filter(status=OrderReturn.DECLINED)
    return Response({'return_summary': return_summary, 'submitted_returns': submitted_returns,
                     'approved_returns': approved_returns, 'declined_returns': declined_returns, })


class QuerySerializer(serializers.ModelSerializer):
    customer = serializers.PrimaryKeyRelatedField(source='customer.username', read_only=True)
    status = serializers.SerializerMethodField()

    class Meta:
        model = Query
        fields = (
            'url',
            u'id',
            u'created',
            u'modified',
            u'customer',
            u'order',
            u'subject',
            u'status',
        )

    def get_status(self, obj):
        return obj.get_status_display()


@api_view(['GET'])
@authentication_classes((TokenAuthentication,))
@permission_classes((IsAuthenticated, IsAdminUser))
def customer_queries(request):
    allow_admin_users_only(request)
    vendor_admin = get_object_or_404(VendorAdminUser, user=request.user, vendor__status='approved')
    if vendor_admin.vendor is None:
        raise AttributeError('No Vendor specified in Url !')

    vendor_slug = vendor_admin.vendor.slug

    queries_qs = Query.objects.filter(order__vendor__slug=vendor_slug).select_related('customer')

    query_summ = queries_qs.filter().values('status').annotate(status_count=Count('id'))

    for summ in query_summ:

        if summ.get('status', None) == Query.OPEN:
            summ['status_name'] = 'OPEN'
        if summ.get('status', None) == Query.CLOSED:
            summ['status_name'] = 'CLOSED'
        if summ.get('status', None) == Query.CANCELLED:
            summ['status_name'] = 'CANCELLED'

    all_queries = QuerySerializer(queries_qs, many=True, context={'request': request})
    # open_queries = QuerySerializer(queries_qs.filter(status=Query.OPEN), many=True, context={'request': request})
    # closed_queries = QuerySerializer(queries_qs.filter(status=Query.CLOSED), many=True, context={'request': request})
    # cancelled_queries = QuerySerializer(queries_qs.filter(status=Query.CANCELLED), many=True,
    #                                     context={'request': request})

    return Response({'query_summ': query_summ, 'all_queries': all_queries.data})


class ConversationSerializer(serializers.ModelSerializer):
    customer = serializers.PrimaryKeyRelatedField(source='customer.username', read_only=True)
    vendoradmin = serializers.PrimaryKeyRelatedField(source='vendoradmin.username', read_only=True)

    class Meta:
        model = Conversation
        fields = (
            'url',
            u'id',
            u'created',
            u'modified',
            u'query',
            u'vendoradmin',
            u'customer',
            u'body'
        )


class RetrieveConversationView(DefaultsAdminMixin, generics.RetrieveAPIView):
    """
    get query detail
    """

    queryset = Conversation.objects.all()
    serializer_class = ConversationSerializer


class QueryConversationsSerializer(serializers.ModelSerializer):
    customer = serializers.PrimaryKeyRelatedField(source='customer.username', read_only=True)
    status = serializers.SerializerMethodField()
    conversations = ConversationSerializer(source='conversation_set', many=True)

    class Meta:
        model = Query
        fields = (
            'url',
            u'id',
            u'created',
            u'modified',
            u'customer',
            u'order',
            u'subject',
            u'status',
            'conversations'
        )

    def get_status(self, obj):
        return obj.get_status_display()


class RetrieveQueryView(DefaultsAdminMixin, generics.RetrieveAPIView):
    """
    get query detail
    """

    queryset = Query.objects.all()
    serializer_class = QuerySerializer


@api_view(['GET'])
@authentication_classes((TokenAuthentication,))
@permission_classes((IsAuthenticated, IsAdminUser,))
def query_conversation(request, query_id):
    allow_admin_users_only(request)
    vendor_admin = get_object_or_404(VendorAdminUser, user=request.user, vendor__status='approved')
    if vendor_admin.vendor is None:
        raise AttributeError('No Vendor specified in Url !')

    vendor_slug = vendor_admin.vendor.slug

    query = get_object_or_404(Query, pk=query_id, order__vendor__slug=vendor_slug)

    query_stauses = Query.QUERY_STATUSES

    serializer = QueryConversationsSerializer(query, context={'request': request, })

    return Response({'query_status': query_stauses, 'query_conversations': serializer.data})


class QueryCreateOrUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Query.QUERY_STATUSES, required=True)

    class Meta:
        model = Query
        fields = '__all__'

    def update(self, instance, validated_data):
        instance.status = validated_data.get('status', instance.status)
        instance.save()
        return instance


@api_view(['POST'])
@authentication_classes((TokenAuthentication,))
@permission_classes((IsAuthenticated, IsAdminUser))
def update_query(request, query_id):
    allow_admin_users_only(request)
    vendor_admin = get_object_or_404(VendorAdminUser, user=request.user, vendor__status='approved')
    if vendor_admin.vendor is None:
        raise AttributeError('No Vendor specified in Url !')

    vendor_slug = vendor_admin.vendor.slug

    query = get_object_or_404(Query, pk=query_id, order__vendor__slug=vendor_slug)

    serializer = QueryCreateOrUpdateSerializer(query, data=request.data, context={'request', request})
    if serializer.is_valid():
        with transaction.atomic():
            instance = serializer.save()
            query_serializer = QuerySerializer(instance, context={'request': request})
            return Response(query_serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ConversationCreateOrUpdateSerializer(serializers.Serializer):
    query = serializers.PrimaryKeyRelatedField(queryset=Query.objects.all(), required=True)
    body = serializers.CharField(max_length=None, min_length=None, trim_whitespace=True, required=True)

    class Meta:
        model = Conversation
        fields = '__all__'

    def create(self, validated_data):
        response = Conversation.objects.create(**validated_data)
        return response


@api_view(['POST'])
@authentication_classes((TokenAuthentication,))
@permission_classes((IsAuthenticated, IsAdminUser))
def add_conversation(request, query_id):
    allow_admin_users_only(request)
    vendor_admin = get_object_or_404(VendorAdminUser, user=request.user, vendor__status='approved')
    if vendor_admin.vendor is None:
        raise AttributeError('No Vendor specified in Url !')

    vendor_slug = vendor_admin.vendor.slug

    query = get_object_or_404(Query, pk=query_id, order__vendor__slug=vendor_slug)

    serializer = ConversationCreateOrUpdateSerializer(data=request.data, context={'request': request})
    if serializer.is_valid():
        with transaction.atomic():
            instance = serializer.save(query=query, vendoradmin=vendor_admin.user)
            conversation_serializer = ConversationSerializer(Conversation.objects.get(id=instance.id),
                                                             context={'request': request})
            return Response(conversation_serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = (
            'id',
            'created',
            'title',
            'quantity',
            'price_excl_tax',
            'discount_percent',
            'discounted_price',
            'price',
            'item_total',
            'vendor_product',
            'order'
        )


class OrderReturnItemSerializer(serializers.ModelSerializer):
    # order_line = OrderItemSerializer()
    product_title = serializers.PrimaryKeyRelatedField(source="vendor_product.product.title", read_only=True)

    class Meta:
        model = OrderReturnItem
        fields = (
            u'id',
            u'created',
            u'modified',
            u'order_return',
            u'order',
            u'order_line',
            u'vendor_product',
            'product_title',
            u'quantity',
            u'stock_record'
        )


class OrderSerializer1(serializers.ModelSerializer):
    order_items = OrderItemSerializer(many=True, )
    user = serializers.PrimaryKeyRelatedField(source='user.username', read_only=True)
    # vendor = serializers.PrimaryKeyRelatedField(source='vendor.title', read_only=True)
    payment_method = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = (
            'url',
            'id',
            'created',
            # 'modified',
            # 'email',
            # 'phone',
            # 'shipping_name',
            # 'shipping_address_1',
            # 'shipping_address_2',
            # 'shipping_city_name',
            # 'shipping_state_name',
            # 'shipping_country',
            # 'shipping_zip',
            # 'billing_name',
            # 'billing_address_1',
            # 'billing_address_2',
            # 'billing_city_name',
            # 'billing_state_name',
            # 'billing_country',
            # 'billing_zip',
            # 'order_date',
            'status',
            'vendor_title',
            'payment_method',
            # 'balance_payable_by_payment_method',
            'order_total',
            'user',
            'vendor',
            'order_items',
        )

    def get_payment_method(self, obj):
        return obj.get_payment_method_display()

    def get_status(self, obj):
        return obj.get_status_display()


class OrderReturnSerializer(serializers.ModelSerializer):
    customer = serializers.PrimaryKeyRelatedField(source='customer.username', read_only=True)
    vendor = serializers.PrimaryKeyRelatedField(source='vendor.title', read_only=True)
    order = OrderSerializer1()
    status = serializers.SerializerMethodField()
    reason = serializers.PrimaryKeyRelatedField(source='reason.title', read_only=True)
    returned_items = OrderReturnItemSerializer(many=True, )

    class Meta:
        model = OrderReturn
        fields = (
            u'id',
            u'created',
            u'modified',
            u'vendor',
            u'customer',
            u'order',
            u'comments',
            u'reason',
            u'status',
            'returned_items'
        )

    def get_status(self, obj):
        return obj.get_status_display()


@api_view(['GET'])
@authentication_classes((TokenAuthentication,))
@permission_classes((IsAuthenticated, IsAdminUser))
def get_order_return(request, return_id):
    allow_admin_users_only(request)
    vendor_admin = get_object_or_404(VendorAdminUser, user=request.user, vendor__status='approved')
    if vendor_admin.vendor is None:
        raise AttributeError('No Vendor specified in Url !')

    vendor_slug = vendor_admin.vendor.slug

    order_return = get_object_or_404(OrderReturn, pk=return_id, vendor__slug=vendor_slug)
    # order_return_serializer = OrderReturnSerializer(order_return, context={'request': request})
    # order_return_items = OrderReturnItem.objects.filter(order_return=order_return).select_related('vendor_product')\
    #     .select_related('vendor_product__product')

    # order = Order.objects.get(pk=order_return.order_id)
    order_serializer = OrderReturnSerializer(order_return, context={'request': request})
    # order_items = OrderItem.objects.filter(order=order).select_related('vendor_product')\
    #     .select_related('vendor_product__product')

    return Response({'order_return': order_serializer.data, 'order_return_status': OrderReturn.ORDER_RETURN_STATUSES})


class OrderReturnCreateOrUpdateSerializer(serializers.Serializer):
    comments = serializers.CharField(max_length=None, min_length=None, trim_whitespace=True, required=True)
    status = serializers.ChoiceField(OrderReturn.ORDER_RETURN_STATUSES, required=True)

    class Meta:
        model = OrderReturn

    def update(self, instance, validated_data):
        instance.comments = validated_data.get('comments', instance.comments)
        instance.status = validated_data.get('status', instance.status)
        instance.save()
        return instance


class OrderReturnSerializer1(serializers.ModelSerializer):
    customer = serializers.PrimaryKeyRelatedField(source='customer.username', read_only=True)
    vendor = serializers.PrimaryKeyRelatedField(source='vendor.title', read_only=True)
    status = serializers.SerializerMethodField()
    reason = serializers.PrimaryKeyRelatedField(source='reason.title', read_only=True)

    class Meta:
        model = OrderReturn
        fields = (
            u'id',
            u'created',
            u'modified',
            u'vendor',
            u'customer',
            u'order',
            u'comments',
            u'reason',
            u'status',
        )

    def get_status(self, obj):
        return obj.get_status_display()


@api_view(['POST'])
@authentication_classes((TokenAuthentication,))
@permission_classes((IsAuthenticated, IsAdminUser))
def update_return(request, return_id):
    allow_admin_users_only(request)
    vendor_admin = get_object_or_404(VendorAdminUser, user=request.user, vendor__status='approved')
    if vendor_admin.vendor is None:
        raise AttributeError('No Vendor specified in Url !')

    vendor_slug = vendor_admin.vendor.slug

    return_order = get_object_or_404(OrderReturn, pk=return_id, vendor__slug=vendor_slug)

    serializer = OrderReturnCreateOrUpdateSerializer(return_order, data=request.data, context={'request': request})
    if serializer.is_valid():
        with transaction.atomic():
            instance = serializer.save()
            order_return_serializer = OrderReturnSerializer1(instance, context={'request', request})
            return Response(order_return_serializer.data, status=status.HTTP_201_CREATED)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class OrderSerializer2(serializers.ModelSerializer):
    payment_method = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()
    user = serializers.PrimaryKeyRelatedField(source='user.username', read_only=True)

    class Meta:
        model = Order
        fields = (
            'url',
            'id',
            'created',
            'modified',
            'email',
            'phone',
            'shipping_name',
            # 'shipping_address_1',
            # 'shipping_address_2',
            'shipping_city_name',
            # 'shipping_state_name',
            # 'shipping_country',
            # 'shipping_city',
            # 'shipping_state',
            'shipping_zip',
            # 'billing_name',
            # 'billing_address_1',
            # 'billing_address_2',
            # 'billing_city_name',
            # 'billing_state_name',
            # 'billing_country',
            # 'billing_city',
            # 'billing_state',
            # 'billing_zip',
            'status',
            'payment_method',
            'order_total',
            'vendor_title',
            'comments',
            'airway_bill_no',
            # 'order_date',
            'user',
            # 'vendor_state_id',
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
            # 'entry_tax_percent',
            # 'entry_tax_title',
            # 'entry_tax_amount',
            # 'balance_payable_by_payment_method',
            # 'coupon_code',
            # 'coupon_discount_percent',
            # 'coupon_discount_amount',
            # 'coupon_discount_type',
            # 'coupon_applicable_total',
            # 'vendor',
            # 'vendor_city',
            # 'coupon',
            # 'cancel_reason'
        )

    def get_payment_method(self, obj):
        return obj.get_payment_method_display()

    def get_status(self, obj):
        return obj.get_status_display()


@api_view(['GET', 'POST'])
@authentication_classes((TokenAuthentication,))
@permission_classes((IsAuthenticated, IsAdminUser))
def all_order_list(request):
    allow_admin_users_only(request)
    vendor_admin = get_object_or_404(VendorAdminUser, user=request.user, vendor__status='approved')
    if vendor_admin.vendor is None:
        raise AttributeError('No Vendor specified in Url !')

    vendor_slug = vendor_admin.vendor.slug

    order_status = None

    if request.method == 'POST':
        # create a form instance and populate it with data from the request:
        form = OrderFilterForm(request.POST)
        # check whether it's valid:
        if form.is_valid():
            order_status = form.cleaned_data.get('order_status', Order.SUBMITTED)

    # if a GET (or any other method) we'll create a blank form
    else:
        order_status = Order.SUBMITTED

    order_list = Order.objects.filter(status__in=[order_status], vendor__slug=vendor_slug).select_related('vendor') \
        .order_by('-created')
    order_serializer = OrderSerializer2(order_list, many=True, context={'request': request})
    return Response(order_serializer.data)


class OrderSerializer3(serializers.ModelSerializer):
    ship_doc_upload_by = serializers.PrimaryKeyRelatedField(source='ship_doc_upload_by.username', read_only=True)
    inv_doc_upload_by = serializers.PrimaryKeyRelatedField(source='inv_doc_upload_by.username', read_only=True)
    class Meta:
        model = Order
        fields = '__all__'


@api_view(['GET'])
@authentication_classes((TokenAuthentication,))
@permission_classes((IsAuthenticated, IsAdminUser))
def get_order_detail(request, pk):
    allow_admin_users_only(request)
    vendor_admin = get_object_or_404(VendorAdminUser, user=request.user, vendor__status='approved')
    if vendor_admin.vendor is None:
        raise AttributeError('No Vendor specified in Url !')

    vendor_slug = vendor_admin.vendor.slug

    order = get_object_or_404(Order, pk=pk, vendor__slug=vendor_slug)

    order_serializer = OrderSerializer3(order, context={'request': request, })

    return Response(order_serializer.data)


def send_mail_to_admin(subject, body):
    try:
        mail_managers(subject, body)

        # send_mail_util('mailers_inline_css/account-confirmation.html', "Account confirmation",
        #                [EMAIL_SUPERADMIN_USER], self.request, context)
    except Exception as e:
        logger.exception("error while sending account confirmation mail to customer")


class OrderPickupRequestSerializer(serializers.ModelSerializer):
    vendor_admin = serializers.PrimaryKeyRelatedField(source="vendor_admin.username", read_only=True)

    class Meta:
        model = OrderPickupRequest
        fields = (
            'id',
            'created',
            'modified',
            'order',
            'vendor_admin',
            'comment'
        )


class OrderPickupRequestCreateOrUpdateSerializer(serializers.Serializer):
    comment = serializers.CharField(max_length=None, min_length=None, required=False)

    class Meta:
        model = OrderPickupRequest

    def create(self, validated_data):
        response = OrderPickupRequest.objects.create(**validated_data)

        return response


@api_view(['GET', 'POST'])
@authentication_classes((TokenAuthentication,))
@permission_classes((IsAuthenticated, IsAdminUser))
def order_pickup_request(request, order_id):
    allow_admin_users_only(request)
    vendor_admin = get_object_or_404(VendorAdminUser, user=request.user, vendor__status='approved')
    if vendor_admin.vendor is None:
        raise AttributeError('No Vendor specified in Url !')

    vendor_slug = vendor_admin.vendor.slug

    order = get_object_or_404(Order, pk=order_id)

    if request.method == "POST":

        # *****************************************
        # mutable = request.POST._mutable
        # request.POST._mutable = True
        # request.POST['vendor_admin'] = vendor_admin
        # request.POST['order'] = order
        # request.POST._mutable = mutable
        # *****************************************

        serializer = OrderPickupRequestCreateOrUpdateSerializer(data=request.data, context={'request': request, })
        if serializer.is_valid():
            with transaction.atomic():
                instance = serializer.save(order=order, vendor_admin=vendor_admin.user)

                opr_serializer = OrderPickupRequestSerializer(OrderPickupRequest.objects.get(id=instance.id),
                                                              context={'request': request, })

                # ********************************************************
                subject = 'Pickup request for order# %s' % (str(order.id))

                body = """
                    hi Admin,

                    Pickup request has been raised for order# {order_id}  by  admin user- {admin}

                    vendor - {vendor_slug}

                    Pickup request comment - {comment}
                    """.format(order_id=order.id, admin=vendor_admin, vendor_slug=vendor_slug,
                               comment=instance.comment)

                send_mail_to_admin(subject, body)
                # ***********************************************************

                return Response(opr_serializer.data, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    elif request.method == "GET":
        pickup_request_qs = OrderPickupRequest.objects.filter(order=order).order_by('-created')
        pickup_request_serializer = OrderPickupRequestSerializer(pickup_request_qs, many=True,
                                                                 context={'request': request, })
        return Response(pickup_request_serializer.data)


class AirWayBillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = (
            u'id',
            'comments',
            'airway_bill_no',
        )


@api_view((['GET']))
@authentication_classes((TokenAuthentication,))
@permission_classes((IsAuthenticated, IsAdminUser))
def airway_bill_no(request, order_id):
    allow_admin_users_only(request)
    vendor_admin = get_object_or_404(VendorAdminUser, user=request.user, vendor__status='approved')
    if vendor_admin.vendor is None:
        raise AttributeError('No Vendor specified in Url !')

    vendor_slug = vendor_admin.vendor.slug

    order = get_object_or_404(Order.objects.select_related(), id=order_id, vendor__slug=vendor_slug)

    serializer = AirWayBillSerializer(order, context={'request': request, })

    return Response(serializer.data)


class ShipDispDocUploadSerializer(serializers.Serializer):
    shipment_dispatch_document = serializers.FileField(max_length=1024, allow_empty_file=False, use_url=True,
                                                       required=True, allow_null=False)
    ship_doc_upload_by = serializers.PrimaryKeyRelatedField(queryset=User.objects.all(), required=False)

    class Meta:
        model = Order

    def update(self, instance, validated_data):
        instance.shipment_dispatch_document = validated_data.get('shipment_dispatch_document',
                                                                 instance.shipment_dispatch_document)
        instance.ship_doc_upload_by = validated_data.get('ship_doc_upload_by', instance.ship_doc_upload_by)
        instance.save()
        return instance


class ShipmentDispatchDocument(DefaultsAdminMixin, APIView):
    parser_classes = (FormParser, MultiPartParser)

    def post(self, request, order_id, filename=None, format=None):
        allow_admin_users_only(request)
        vendor_admin = get_object_or_404(VendorAdminUser, user=request.user, vendor__status='approved')
        if vendor_admin.vendor is None:
            raise AttributeError('No Vendor specified in Url !')

        vendor_slug = vendor_admin.vendor.slug

        order = get_object_or_404(Order.objects.select_related(), id=order_id, vendor__slug=vendor_slug)

        # ship_doc_upload_form = ShipDocUploadForm(request.POST, request.FILES, instance=order)
        # if ship_doc_upload_form.is_valid():
        #     if len(request.FILES) > 0:
        #         # print request.FILES['shipment_dispatch_document'].name
        #         ship_doc = request.data['shipment_dispatch_document']
        #         try:
        #             # order.shipment_dispatch_document = ship_doc
        #             # order.ship_doc_upload_by = vendor_admin.user
        #             order.save()
        #             order_serializer = OrderSerializer3(order, context={'request': request, })
        #             return Response(order_serializer.data, status=status.HTTP_201_CREATED)
        #         except Exception as e:
        #             raise logger.exception("Shipment dispatch document not uploaded.")
        # else:
        #     return Response(ship_doc_upload_form.errors, status=status.HTTP_406_NOT_ACCEPTABLE)

        # rest serializer is similar to the django form validate
        serializer = ShipDispDocUploadSerializer(order, data=request.data, context={'request': request, })
        if serializer.is_valid():
            with transaction.atomic():
                # instance = serializer.save(ship_doc_upload_by=vendor_admin.user)
                instance = serializer.save()
                instance.ship_doc_upload_by = request.user
                instance.save()
                order_serializer = OrderSerializer3(instance, context={'request': request, })
                return Response(order_serializer.data, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UpdateOrderStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Order.ORDER_STATUSES, required=True)
    cancel_reason = serializers.PrimaryKeyRelatedField(queryset=OrderCancelReason.objects.all(), required=False,
                                                       allow_null=True, allow_empty=True)
    cancel_comments = serializers.CharField(max_length=1024, required=False, allow_null=True, allow_blank=True)

    class Meta:
        model = Order

    def update(self, instance, validated_data):
        instance.status = validated_data.get('status', instance.status)
        instance.cancel_reason = validated_data.get('cancel_reason', instance.cancel_reason)
        instance.cancel_comments = validated_data.get('cancel_comments', instance.cancel_comments)
        instance.save()
        return instance

    def validate_status(self, value):
        curr_status = self.instance.status

        if value == curr_status:
            raise serializers.ValidationError("No Change in Status !")

        order_status_dict = {}
        order_status_dict[str(Order.SUBMITTED)] = (Order.PROCESSED, Order.CANCELLED)
        order_status_dict[str(Order.PROCESSED)] = (Order.SHIPPED, Order.CANCELLED,)
        order_status_dict[str(Order.SHIPPED)] = (Order.CANCELLED, Order.COMPLETED,)
        order_status_dict[str(Order.CANCELLED)] = ()
        order_status_dict[str(Order.COMPLETED)] = ()

        next_states = order_status_dict.get(str(curr_status), None)

        if not next_states:
            raise serializers.ValidationError("Cant Change Order Status, since current status is a Final State !")

        valid_next_state = False

        for state in next_states:
            if state == value:
                valid_next_state = True

        if not valid_next_state:
            raise serializers.ValidationError("This is an Invalid State at this point !")

        return value


@api_view(['GET', 'POST'])
@authentication_classes((TokenAuthentication,))
@permission_classes((IsAuthenticated, IsAdminUser))
def update_order_status(request, order_id):
    allow_admin_users_only(request)
    vendor_admin = get_object_or_404(VendorAdminUser, user=request.user, vendor__status='approved')
    if vendor_admin.vendor is None:
        raise AttributeError('No Vendor specified in Url !')

    vendor_slug = vendor_admin.vendor.slug

    order = get_object_or_404(Order.objects.select_related(), id=order_id, vendor__slug=vendor_slug)

    if request.method == 'POST':
        serializer = UpdateOrderStatusSerializer(order, data=request.data, context={'request': request, })
        if serializer.is_valid():
            with transaction.atomic():
                instance = serializer.save()
                # create invoice if status is "completed"
                if instance.status == Order.COMPLETED:
                    invoice = Invoice.create_from_order(order, request.user)

                order_serializer = OrderSerializer3(instance, context={'request': request, })
                return Response(order_serializer.data, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    else:
        order_status = Order.ORDER_STATUSES
        cancel_reasons = OrderCancelReason.objects.all().values('id', 'title')

        return Response({'order_status': order_status, 'cancel_reasons': cancel_reasons})


class UploadInvoiceDocUploadSerializer(serializers.Serializer):
    invoice_document = serializers.FileField(max_length=1024, allow_empty_file=False, use_url=True,
                                             required=True, allow_null=False)

    class Meta:
        model = Order

    def update(self, instance, validated_data):
        instance.invoice_document = validated_data.get('invoice_document', instance.invoice_document)
        instance.save()
        return instance


class UploadInvoiceDocument(DefaultsAdminMixin, APIView):
    parser_classes = (FormParser, MultiPartParser)

    def post(self, request, order_id, filename=None, format=None):
        allow_admin_users_only(request)
        vendor_admin = get_object_or_404(VendorAdminUser, user=request.user, vendor__status='approved')
        if vendor_admin.vendor is None:
            raise AttributeError('No Vendor specified in Url !')

        vendor_slug = vendor_admin.vendor.slug

        order = get_object_or_404(Order.objects.select_related(), id=order_id, vendor__slug=vendor_slug)

        # invoice_doc_upload_form = InvoiceDocUploadForm(request.POST, request.FILES, instance=order)
        # if invoice_doc_upload_form.is_valid():
        #     if len(request.FILES) > 0:
        #         # print request.FILES['invoice_document'].name
        #         invoice_doc = request.data['invoice_document']
        #         try:
        #             # order.shipment_dispatch_document = invoice_doc
        #             # order.inv_doc_upload_by = vendor_admin.user
        #             order.save()
        #             order_serializer = OrderSerializer3(order, context={'request': request, })
        #             return Response(order_serializer.data, status=status.HTTP_201_CREATED)
        #         except Exception as e:
        #             raise logger.exception("Invoice document not uploaded.")
        # else:
        #     return Response(invoice_doc_upload_form.errors, status=status.HTTP_406_NOT_ACCEPTABLE)

        # rest serializer is similar to the django form validate
        serializer = UploadInvoiceDocUploadSerializer(order, data=request.data, context={'request': request, })
        if serializer.is_valid():
            with transaction.atomic():
                # instance = serializer.save(inv_doc_upload_by=vendor_admin.user)
                instance = serializer.save()
                instance.inv_doc_upload_by = request.user
                instance.save()
                order_serializer = OrderSerializer3(instance, context={'request': request, })
                return Response(order_serializer.data, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class InvoicePDF(PDFTemplateView):
    template_name = 'invoice.html'
    cmd_options = {
        'margin-top': 3,
    }

    def get_filename(self):
        order_id = self.kwargs.get('order_id', None)
        return "invoice_for_order_no_%s.pdf" % str(order_id)

    def get_context_data(self, **kwargs):
        context = super(InvoicePDF, self).get_context_data(**kwargs)
        invoice = Invoice.objects.get(order_id=kwargs['order_id'])
        line_items = InvoiceLineItem.objects.filter(invoice=invoice)

        context['invoice'] = invoice
        context['line_items'] = line_items
        context['site_url'] = SITE_URL

        return context


class OrderInvoicePdfDownload(DefaultsAdminMixin, APIView):

    def get(self, request, order_id):
        allow_admin_users_only(request)
        vendor_admin = get_object_or_404(VendorAdminUser, user=request.user, vendor__status='approved')
        if vendor_admin.vendor is None:
            raise AttributeError('No Vendor specified in Url !')

        vendor_slug = vendor_admin.vendor.slug
        get_object_or_404(Order, pk=order_id, vendor__slug=vendor_slug)
        get_object_or_404(Invoice, order_id=order_id)
        return InvoicePDF.as_view()(request, order_id=order_id)


class OrderPDF(PDFTemplateView):
    template_name = 'order_details_pdf.html'
    cmd_options = {
        'margin-top': 3,
    }

    def get_filename(self):
        order_id = self.kwargs.get('order_id', None)
        return "order_details_for_order_no_%s.pdf" % str(order_id)

    def get_context_data(self, **kwargs):
        context = super(OrderPDF, self).get_context_data(**kwargs)
        order = Order.objects.get(id=kwargs['order_id'])
        order_items = OrderItem.objects.filter(order=order)

        context['order'] = order
        context['order_items'] = order_items
        context['site_url'] = SITE_URL

        return context


class OrderPdfDownload(DefaultsAdminMixin, APIView):
    def get(self, request, order_id):
        allow_admin_users_only(request)
        vendor_admin = get_object_or_404(VendorAdminUser, user=request.user, vendor__status='approved')
        if vendor_admin.vendor is None:
            raise AttributeError('No Vendor specified in Url !')

        vendor_slug = vendor_admin.vendor.slug
        get_object_or_404(Order, pk=order_id, vendor__slug=vendor_slug)

        return OrderPDF.as_view()(request, order_id=order_id)


class OrderConversationSerializer(serializers.ModelSerializer):
    vendor_admin = UserSerializer()
    super_user = UserSerializer()

    class Meta:
        model = OrderConversation
        fields = (
            'id',
            'created',
            'order',
            'message',
            'vendor_admin',
            'super_user'
        )


class OrderConversationCreateOrUpdateSerializer(serializers.Serializer):
    order = serializers.PrimaryKeyRelatedField(queryset=Order.objects.select_related(), required=True)
    message = serializers.CharField(max_length=1024, required=True)
    vendor_admin = serializers.PrimaryKeyRelatedField(queryset=User.objects.select_related(), required=False,
                                                      allow_null=True, allow_empty=True)

    class Meta:
        model = OrderConversation

    def create(self, validated_data):
        response = OrderConversation.objects.create(**validated_data)
        return response


@api_view(['GET', 'POST'])
@authentication_classes((TokenAuthentication,))
@permission_classes((IsAuthenticated, IsAdminUser))
def order_conversation(request, order_id):
    allow_admin_users_only(request)
    vendor_admin = get_object_or_404(VendorAdminUser, user=request.user, vendor__status='approved')
    if vendor_admin.vendor is None:
        raise AttributeError('No Vendor specified in Url !')

    vendor_slug = vendor_admin.vendor.slug

    order = get_object_or_404(Order.objects.select_related(), id=order_id, vendor__slug=vendor_slug)

    if request.method == 'POST':
        serializer = OrderConversationCreateOrUpdateSerializer(data=request.data, context={'request': request})

        if serializer.is_valid():
            with transaction.atomic():
                if request.user.is_superuser:
                    instance = serializer.save(order=order, super_user=request.user)
                else:
                    instance = serializer.save(order=order, vendor_admin=request.user)

                order_conversation_serializer = OrderConversationSerializer(
                    OrderConversation.objects.get(id=instance.id), context={'request': request, })

                # ********************************************************
                subject = 'Query by Vendor for order# %s' % (str(order_id))

                body = """
                            hi Admin,

                            A Query has been raised for order# {order_id}  by  admin user- {admin}

                            vendor - {vendor_slug}

                            message - {message}
                            """.format(order_id=order_id, admin=request.user, vendor_slug=vendor_slug,
                                       message=instance.message)

                send_mail_to_admin(subject, body)
                # ***********************************************************

                return Response(order_conversation_serializer.data, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    else:
        conversations = OrderConversation.objects.select_related().filter(order=order)
        order_queries_serializer = OrderConversationSerializer(conversations, many=True, context={'request': request, })
        return Response(order_queries_serializer.data)
