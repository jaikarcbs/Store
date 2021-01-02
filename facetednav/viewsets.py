
from rest_framework import generics

from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.response import Response

from django.shortcuts import get_object_or_404
from rest_framework.pagination import PageNumberPagination,LimitOffsetPagination
from rest_framework.authentication import BasicAuthentication, TokenAuthentication, SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from django.http import Http404

from .models import CategorySummary, ProductAttributeSummary
from catalog.models import Category, AttributeOption

from rest_framework import serializers
from django.http import HttpResponse
from catalog.viewsets import VendorProductInfoSerializer
from catalog.models import VendorProduct, Vendor
from django.contrib.auth import authenticate, login
from django.contrib.auth.models import User
from rest_framework import generics, viewsets, permissions
from rest_framework.authtoken.models import Token
from search import search
from myecommshop import settings
from django.shortcuts import reverse
from accounts.models import UserProfile
import json
from catalog.models import Brand,Product,Vendor,Category
import math
from objdict import ObjDict
from myutils.preffered_vendors import get_pref_vendors
from myecommshop.settings import NO_IMAGE_PLACEHOLDER_NAME_250x250, \
    NO_IMAGE_PLACEHOLDER_NAME_150x150, SITE_NAME, NO_IMAGE_PLACEHOLDER_NAME_200x100, \
    DEFAULT_FALLBACK_CITY
from catalog.views import set_filter_reset_url,get_sort_list,category_tree_left_facet,replace_url_path,replace_or_delete_query_param,build_list_values_to_url_multi_value_parameter,build_discount_percent_facet_api,build_availability_facet, \
build_new_arrivals_facet_api,build_discount_percent_facet,build_new_arrivals_facet,build_review_rating_facet,build_facet,build_products,build_sort_facet,build_cod_facet,build_review_rating_facet_api, \
build_price_range_facet,build_price_range_facet_new,build_filter_reset_urls,check_and_convert_int,catalog_ranking_sort_order
import logging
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



class CategorySummaryInfo(object):
    def __init__(self, name, slug, id, product_count, vendor, selected):
        self.name = name
        self.slug = slug
        self.id = id
        self.product_count = product_count
        self.vendor = vendor
        self.selected = selected


class ProductAttributeSummaryInfo(object):
    def __init__(self, attribute_title, attribute_slug, attribute_value,
                 attribute_value_slug, id, product_count, vendor, selected):

        self.attribute_title = attribute_title
        self.attribute_slug = attribute_slug
        self.attribute_value = attribute_value
        self.attribute_value_slug = attribute_value_slug
        self.id = id
        self.product_count = product_count
        self.vendor = vendor
        self.selected = selected


class CategorySummaryInfoSerializer(serializers.Serializer):
    name = serializers.CharField()
    slug = serializers.CharField()
    id = serializers.IntegerField()
    product_count = serializers.IntegerField()
    vendor = serializers.IntegerField()
    selected = serializers.BooleanField()

    def create(self, validated_data):

        return CategorySummaryInfo(**validated_data)


class ProductAttributeSummaryInfoSerializer(serializers.Serializer):
    attribute_title = serializers.CharField()
    attribute_slug = serializers.CharField()
    attribute_value = serializers.CharField()
    attribute_value_slug = serializers.CharField()
    id = serializers.IntegerField()
    product_count = serializers.IntegerField()
    vendor = serializers.IntegerField()
    selected = serializers.BooleanField()

    def create(self, validated_data):
        return ProductAttributeSummaryInfo(**validated_data)


@api_view(['GET', 'POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def get_facetednav(request):

    if request.method == 'GET':
        cat_qs = Category.objects.all()

        cat_dict = dict([(cat.slug, cat) for cat in cat_qs])
        cat_summaries = CategorySummary.objects.values_list('category_slug', 'product_count', 'vendor')

        cat_summ_dict = dict([(slug, (slug, prod_count, vendor)) for slug, prod_count, vendor in cat_summaries])

        cat_summ_list = []
        for slug, cat_summ_tuple in cat_summ_dict.items():
            cat = cat_dict.get(slug, None)

            cat_slug, prod_count, vendor = cat_summ_tuple
            cat_summ_info = CategorySummaryInfo(cat.name, cat_slug, cat.id, prod_count, vendor, False)

            cat_summ_list.append(cat_summ_info)

        serializer = CategorySummaryInfoSerializer(cat_summ_list, many=True)

        attr_qs = AttributeOption.objects.filter(show_in_filter=True).order_by('sort_order')
        attr_dict = dict([(attr.slug, attr) for attr in attr_qs])

        attr_summaries = ProductAttributeSummary.objects.values_list('attribute_slug',
                                                                     'attribute_value', 'attribute_value_slug', 'vendor', 'product_count').order_by('attribute_slug')

        attr_summ_dict = {}
        tmp_attr_slug = None
        tmp_summ_list = []
        attr_title = None
        for attr_summ in attr_summaries:

            attribute_slug, attribute_value, attribute_value_slug, vendor, product_count = attr_summ

            if attribute_slug != tmp_attr_slug:
                if tmp_summ_list:
                    attr_summ_dict[tmp_attr_slug] = (tmp_summ_list, attr_title, tmp_attr_slug)
                tmp_summ_list = []

            attr = attr_dict.get(attribute_slug, None)

            if attr:
                attr_title = attr.title
                prod_attr = ProductAttributeSummaryInfo(attr.title, attribute_slug,
                                                        attribute_value, attribute_value_slug, attr.id, product_count, vendor,
                                                        False)
                tmp_summ_list.append(prod_attr)

            tmp_attr_slug = attribute_slug

        if tmp_summ_list:
            if tmp_attr_slug in attr_summ_dict:
                pass
            else:
                attr_summ_dict[tmp_attr_slug] = (tmp_summ_list, attr_title, tmp_attr_slug)

        response_dict = {'category_filters': serializer.data, }

        for key, value in attr_summ_dict.items():
            summ_list, title, slug = value

            attr_serializer = ProductAttributeSummaryInfoSerializer(summ_list, many=True)

            response_dict[slug] = attr_serializer.data

        return Response(response_dict)

    elif request.method == 'POST':

        cat_filters = request.data.get('category_filters', None)

        serializer = CategorySummaryInfoSerializer(data=cat_filters, many=True)
# print serializer.is_valid()
# print serializer.validated_data

        if not serializer.is_valid(raise_exception=True):
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        cat_summaries = serializer.save()
# print cat_summaries

        # ******************
        attr_summaries_dict = {}

        for key, filters in request.data.items():
            # print key, filter
            if key == "category_filters":
                # already  taken care
                pass

            else:

                serializer = ProductAttributeSummaryInfoSerializer(data=filters, many=True)
                if not serializer.is_valid():
                    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

                attr_summaries = serializer.save()

                attr_summaries_dict[key] = attr_summaries

        # ******************
# print attr_summaries_dict

        cat_slugs = []
        for summ in cat_summaries:
            if summ.selected:
                cat_slugs.append(summ.slug)

        selected_prod_attr_value_slugs = []
        attr_value_slugs_dict = {}
        for key, attr_summaries in attr_summaries_dict.items():
            tmp_attr_value_slugs = []
            for attr_summ in attr_summaries:
                if attr_summ.selected:
                    tmp_attr_value_slugs.append(attr_summ.attribute_value_slug)
                else:
                    pass

            attr_value_slugs_dict[key] = tmp_attr_value_slugs
            selected_prod_attr_value_slugs.extend(tmp_attr_value_slugs)

        cat_summ_qs = CategorySummary.objects.filter(category_slug__in=cat_slugs, product_count__gt=0)

        prod_attr_summ_qs = ProductAttributeSummary.objects.filter(
            attribute_value_slug__in=selected_prod_attr_value_slugs,
            product_count__gt=0)

        tmp_prod_ids = []
        for cat_summ in cat_summ_qs:
            tmp_prod_ids.extend(cat_summ.product_ids.split(','))

        prod_ids = [int(prod_id) for prod_id in tmp_prod_ids]
        prod_set = set(prod_ids)

        # tmp_attr_prod_set = set()
        for attr_slug, attr_value_slugs in attr_value_slugs_dict.items():

            tmp_prod_ids = []
            for attr_summ in prod_attr_summ_qs:
                if attr_slug == attr_summ.attribute_slug:
                    tmp_prod_ids.extend(attr_summ.product_ids.split(','))

            prod_ids = [int(prod_id) for prod_id in tmp_prod_ids]
            prod_set &= set(prod_ids)

        prod_ids = list(prod_set)
        # return product catalog based on filter criteria***

        vps_qs = VendorProduct.objects.prefetch_related(
            'vendor').select_related('product').filter(  # vendor__id__in= vendor_ids,
            product__is_active=True, is_active=True)  # .exclude( product__base_product__isnull=True)
        vps_qs = vps_qs.filter(product_id__in=prod_ids)

        # context={'request': request}
        paginator = PageNumberPagination()
        # shd be configured in settings.py
        paginator.page_size = 10
        result_page = paginator.paginate_queryset(vps_qs, request)

        serializer = VendorProductInfoSerializer(
            result_page, context={'request': request, }, many=True)

        return paginator.get_paginated_response(serializer.data)


# @api_view(['GET', 'POST'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
# def get_facetednav_by_vendor(request, pk):

#     vendor = None
#     try:
#         vendor = Vendor.objects.get(id=pk)
#     except Vendor.DoesNotExist:
#         raise Http404
#     else:
#         pass
#     finally:
#         pass

#     if request.method == 'GET':
#         cat_qs = Category.objects.all()

#         cat_dict = dict([(cat.slug, cat) for cat in cat_qs])
#         cat_summaries = CategorySummary.objects.\
#             values_list('category_slug', 'product_count', 'vendor').\
#             filter(vendor=vendor, product_count__gt=0)

#         cat_summ_dict = dict([(slug, (slug, prod_count, vendor)) for slug, prod_count, vendor in cat_summaries])

#         cat_summ_list = []
#         for slug, cat_summ_tuple in cat_summ_dict.items():
#             cat = cat_dict.get(slug, None)

#             cat_slug, prod_count, vendor = cat_summ_tuple
#             cat_summ_info = CategorySummaryInfo(cat.name, cat_slug, cat.id, prod_count, vendor, False)

#             cat_summ_list.append(cat_summ_info)

#         serializer = CategorySummaryInfoSerializer(cat_summ_list, many=True)

#         attr_qs = AttributeOption.objects.filter(show_in_filter=True).order_by('sort_order')
#         attr_dict = dict([(attr.slug, attr) for attr in attr_qs])

#         attr_summaries = ProductAttributeSummary.objects.\
#             filter(vendor=vendor, product_count__gt=0).\
#             values_list('attribute_slug',
#                         'attribute_value', 'attribute_value_slug' , 'vendor', 'product_count').\
#             order_by('attribute_slug')

#         attr_summ_dict = {}
#         tmp_attr_slug = None
#         tmp_summ_list = []
#         attr_title = None
#         for attr_summ in attr_summaries:

#             attribute_slug, attribute_value, attribute_value_slug, vendor, product_count = attr_summ

#             if attribute_slug != tmp_attr_slug:
#                 if tmp_summ_list:
#                     attr_summ_dict[tmp_attr_slug] = (tmp_summ_list, attr_title, tmp_attr_slug)
#                 tmp_summ_list = []

#             attr = attr_dict.get(attribute_slug, None)

#             if attr:
#                 attr_title = attr.title
#                 prod_attr = ProductAttributeSummaryInfo(attr.title, attribute_slug,
#                                                         attribute_value, attribute_value_slug, attr.id, product_count, vendor,
#                                                         False)
#                 tmp_summ_list.append(prod_attr)

#             tmp_attr_slug = attribute_slug

#         if tmp_summ_list:
#             if tmp_attr_slug in attr_summ_dict:
#                 pass
#             else:
#                 attr_summ_dict[tmp_attr_slug] = (tmp_summ_list, attr_title, tmp_attr_slug)

#         response_dict = {'category_filters': serializer.data, }

#         for key, value in attr_summ_dict.items():
#             summ_list, title, slug = value

#             attr_serializer = ProductAttributeSummaryInfoSerializer(summ_list, many=True)

#             response_dict[slug] = attr_serializer.data

#         return Response(response_dict)

#     elif request.method == 'POST':

#         cat_filters = request.data.get('category_filters', None)

#         serializer = CategorySummaryInfoSerializer(data=cat_filters, many=True)
#         # print serializer.is_valid()
#         # print serializer.validated_data

#         if not serializer.is_valid():
#             return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

#         cat_summaries = serializer.save()

#         # ******************
#         attr_summaries_dict = {}

#         for key, filters in request.data.items():
#             # print key, filter
#             if key == "category_filters":
#                 # already  taken care
#                 pass

#             else:

#                 serializer = ProductAttributeSummaryInfoSerializer(data=filters, many=True)
#                 if not serializer.is_valid():
#                     return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

#                 attr_summaries = serializer.save()

#                 attr_summaries_dict[key] = attr_summaries

#         # ******************

#         cat_slugs = []
#         for summ in cat_summaries:
#             if summ.selected:
#                 cat_slugs.append(summ.slug)

#         selected_prod_attr_value_slugs = []
#         attr_value_slugs_dict = {}
#         for key, attr_summaries in attr_summaries_dict.items():
#             tmp_attr_value_slugs = []
#             for attr_summ in attr_summaries:
#                 if attr_summ.selected:
#                     tmp_attr_value_slugs.append(attr_summ.attribute_value_slug)
#                 else:
#                     pass

#             attr_value_slugs_dict[key] = tmp_attr_value_slugs
#             selected_prod_attr_value_slugs.extend(tmp_attr_value_slugs)

#         if not cat_slugs and not selected_prod_attr_value_slugs:

#             vps_qs = VendorProduct.objects.prefetch_related(
#                 'vendor').select_related('product').filter(vendor=vendor,
#                                                            product__is_active=True, is_active=True)  # .exclude( product__base_product__isnull=True)
#         else:

#             prod_set = None
#             prod_ids = None

#             if cat_slugs:
#                 cat_summ_qs = CategorySummary.objects.filter(category_slug__in=cat_slugs, product_count__gt=0, vendor=vendor)

#                 prod_attr_summ_qs = ProductAttributeSummary.objects.filter(
#                     attribute_value_slug__in=selected_prod_attr_value_slugs,
#                     product_count__gt=0, vendor=vendor)

#                 tmp_prod_ids = []
#                 for cat_summ in cat_summ_qs:
#                     tmp_prod_ids.extend(cat_summ.product_ids.split(','))

#                 prod_ids = [int(prod_id) for prod_id in tmp_prod_ids]
#                 prod_set = set(prod_ids)

#             if selected_prod_attr_value_slugs:
#                 # tmp_attr_prod_set = set()
#                 for attr_slug, attr_value_slugs in attr_value_slugs_dict.items():

#                     if attr_value_slugs:
#                         tmp_set = None
#                         tmp_prod_ids = []
#                         prod_ids = None
#                         for attr_summ in prod_attr_summ_qs:
#                             # if attr_slug == attr_summ.attribute_slug:
#                             if attr_summ.attribute_value_slug in attr_value_slugs:
#                                 tmp_prod_ids.extend(attr_summ.product_ids.split(','))

#                         prod_ids = [int(prod_id) for prod_id in tmp_prod_ids]
#                         tmp_set = set(prod_ids)
#                         if prod_set:
#                             prod_set &= set(prod_ids)
#                         else:
#                             prod_set = tmp_set

#             if prod_set:
#                 prod_ids = list(prod_set)

#                 # return product catalog based on filter criteria***

#             vps_qs = VendorProduct.objects.prefetch_related(
#                 'vendor').select_related('product').filter(vendor=vendor,
#                                                            product__is_active=True, is_active=True)  # .exclude( product__base_product__isnull=True)
#             if prod_ids:
#                 vps_qs = vps_qs.filter(product_id__in=prod_ids)

#         # context={'request': request}
#         paginator = PageNumberPagination()
#         # shd be configured in settings.py
#         paginator.page_size = 10
#         result_page = paginator.paginate_queryset(vps_qs, request)

#         serializer = VendorProductInfoSerializer(
#             result_page, context={'request': request, }, many=True)

#         return paginator.get_paginated_response(serializer.data)

def build_facet_api(request, search_url_full_path, data, show_extra_filters, categories=[], brands=[], vendors=[]):
    price = None
    discount_percent = None
    vendor_ids = []
    product_categories_ids = []
    product_brand_ids = []

    vendor_list = []
    categories_list = []
    brand_list = []

    vendor_ids_count_dict = {}
    product_categories_ids_count_dict = {}
    product_brand_ids_count_dict = {}
    response = data.get('response')
    num_found = response.get('numFound')
    facet_counts = data.get('facet_counts')
    stats = data.get('stats')

    if num_found > 0:
        facet_fields = facet_counts.get('facet_fields')
        vendor_facet = facet_fields.get('vendor_id', [])
        category_facet = facet_fields.get('product_categories_ids', [])
        brand_facet = facet_fields.get('product_brand_id', [])

        if show_extra_filters and len(vendor_facet) > 0:
            vendor_ids = vendor_facet[::2]
            vendor_count = vendor_facet[::-2][::-1]
            vendor_ids_count_dict = dict(zip(vendor_ids, vendor_count))

            # ordering = 'FIELD(`id`, %s)' % ','.join(str(vid) for vid in vendor_ids)
            clauses = ' '.join(['WHEN id=%s THEN %s' % (pk, i) for i, pk in enumerate(vendor_ids)])
            ordering = 'CASE %s END' % clauses
            vendor_qs = Vendor.objects.filter(pk__in=vendor_ids, status=Vendor.VENDOR_STATUSES.approved).extra(
                select={'ordering': ordering}, order_by=('ordering',)).values(
                'id', 'title', 'slug')

            for vendor in vendor_qs:
                vendor["checked"] = False
                vid = u'%s' % vendor.get("id")
                if vid in vendors:
                    vendor["checked"] = True
                vendor['url'] = {'key': 'ref_rfven', 'value': vid}

                # url_param = build_list_values_to_url_multi_value_parameter(vendors, vendor, 'id')
                # if url_param != '':
                #     vendor['url'] = replace_or_delete_query_param(search_url_full_path,
                #                                                   {'ref_rfven': url_param, 'exf': ''})
                # else:
                #     vendor['url'] = replace_or_delete_query_param(search_url_full_path, {'ref_rfven': ''}, delete=True)
                vendor_list.append(vendor)

            vendor_list.sort(key=lambda x: x['checked'], reverse=True)

        if len(category_facet) > 0:
            product_categories_ids = category_facet[::2]
            product_categories_count = category_facet[::-2][::-1]
            product_categories_ids_count_dict = dict(zip(product_categories_ids, product_categories_count))

            # Here's a way to do it at database level
            # pk_list = [10, 2, 1]
            # ordering = 'FIELD(`id`, %s)' % ','.join(str(id) for id in pk_list)
            # queryset = Category.objects.filter(pk__in=[pk_list]).extra(
            #            select={'ordering': ordering}, order_by=('ordering',))

            # ordering = 'FIELD(`id`, %s)' % ','.join(str(cid) for cid in product_categories_ids)
            clauses = ' '.join(['WHEN id=%s THEN %s' % (pk, i) for i, pk in enumerate(product_categories_ids)])
            ordering = 'CASE %s END' % clauses
            categories_qs = Category.objects.filter(pk__in=product_categories_ids).extra(
                select={'ordering': ordering}, order_by=('ordering',)).values(
                'id', 'name', 'slug','vendor')

            # Here's Django level
            # preserved = Case(*[When(pk=pk, then=pos) for pos, pk in enumerate(product_categories_ids)])
            # categories_qs = Category.objects.filter(pk__in=product_categories_ids).order_by(preserved).values(
            #     'id', 'name', 'slug')

            for cat in categories_qs:
                cat["checked"] = False
                if settings.ECOMM_COUNTRY == "UK":
                    cat["name_vendor"] = None
                    if cat.get('vendor'):
                        vendor = Vendor.objects.get(id=cat.get('vendor'))
                        cat["name_vendor"] = "%s-%s"%(cat.get('name'),vendor.title)
                        cat["vendor_slug"] = vendor.slug
                cid = u'%s' % cat.get("id")
                if cid in categories:
                    cat["checked"] = True

                cat["product_count"] = Product.objects.filter(categories__id=cat.get('id')).count()
                cat['url'] = {'key': 'ref_rfcid', 'value': cid}

                # url_param = build_list_values_to_url_multi_value_parameter(categories, cat, 'id')
                # if url_param != '':
                #     cat['url'] = replace_or_delete_query_param(search_url_full_path,
                #                                                {'ref_rfcid': url_param, 'exf': ''})
                # else:
                #     cat['url'] = replace_or_delete_query_param(search_url_full_path, {'ref_rfcid': ''}, delete=True)
                categories_list.append(cat)

            categories_list.sort(key=lambda x: x['checked'], reverse=True)

        if len(brand_facet) > 0:
            product_brand_ids = brand_facet[::2]
            product_brand_count = brand_facet[::-2][::-1]
            product_brand_ids_count_dict = dict(zip(product_brand_ids, product_brand_count))

            # ordering = 'FIELD(`id`, %s)' % ','.join(str(bid) for bid in product_brand_ids)
            clauses = ' '.join(['WHEN id=%s THEN %s' % (pk, i) for i, pk in enumerate(product_brand_ids)])
            ordering = 'CASE %s END' % clauses
            brand_qs = Brand.objects.filter(pk__in=product_brand_ids).extra(
                select={'ordering': ordering}, order_by=('ordering',)).values(
                'id', 'title', 'slug','vendor')

            for br in brand_qs:
                br["checked"] = False
                if settings.ECOMM_COUNTRY == "UK":
                    br["name_vendor"] = None
                    bid = u'%s' % br.get("id")
                    if br.get('vendor'):
                        vendor = Vendor.objects.get(id=br.get('vendor'))
                        br["name_vendor"] = "%s-%s"%(br.get('title'),vendor.title)
                        br["vendor_slug"] = vendor.slug

                else:
                    bid = u'%s' % br.get("id")
                    # bid = u'%s' % br.get("title")
                if bid in brands:
                    br["checked"] = True

                br["product_count"] = Product.objects.filter(brand_info__id=br.get('id')).count()

                br['url'] = {'key': 'ref_rfb', 'value': bid}
                # url_param = build_list_values_to_url_multi_value_parameter(brands, br, 'title')
                # if url_param != '':
                #     br['url'] = replace_or_delete_query_param(search_url_full_path, {'ref_rfb': url_param, 'exf': ''})
                # else:
                #     br['url'] = replace_or_delete_query_param(search_url_full_path, {'ref_rfb': ''}, delete=True)
                brand_list.append(br)

            brand_list.sort(key=lambda x: x['checked'], reverse=True)

    if num_found > 0:
        stats_fields = stats.get('stats_fields', {})

        price = stats_fields.get('price', {})
        discount_percent = stats_fields.get('discount_percent', {})

        if price.get('min') and price.get('max'):
            price.update({'min': math.floor(price.get('min', 0.0))})
            price.update({'max': math.ceil(price.get('max', 0.0))})
            price.update({'sum': math.ceil(price.get('sum', 0.0))})
            price.update({'mean': math.ceil(price.get('mean', 0.0))})
            price.update({'stddev': math.ceil(price.get('stddev', 0.0))})

        if discount_percent.get('min') and discount_percent.get('max'):
            discount_percent.update({'min': math.floor(discount_percent.get('min', 0.0))})
            discount_percent.update({'max': math.ceil(discount_percent.get('max', 0.0))})
            discount_percent.update({'sum': math.ceil(discount_percent.get('sum', 0.0))})
            discount_percent.update({'mean': math.ceil(discount_percent.get('mean', 0.0))})
            discount_percent.update({'stddev': math.ceil(discount_percent.get('stddev', 0.0))})

    return vendor_list, categories_list, brand_list, price, discount_percent


from catalog.viewsets import make_tree_api,RecursiveField

class CategoryTreeSerializer(serializers.Serializer):
    """docstring for CategoryInfo2Serializer"""
    url = serializers.SerializerMethodField()

    def get_url(self,obj):
        url = {
        'key':'ref_rfcid',
        'value':obj.id
        }
        return url

    id = serializers.IntegerField()
    name = serializers.CharField()
    slug = serializers.CharField()
    children = RecursiveField(many=True)
    # description = serializers.CharField()
    # is_active = serializers.BooleanField()
    # show_in_main_menu = serializers.BooleanField()
    # menu_order = serializers.IntegerField()
    show_in_faceted_nav = serializers.BooleanField()
    # image = serializers.CharField()
    vendor_slug = serializers.CharField()
    name_with_vendor = serializers.CharField()

def faceted_cat_tree(request,categories_list):
    cat_count_dict = {}
    for cat in categories_list:
        cat_count_dict[cat.get('id')]=cat.get('product_count')

    category_slugs = [cat.get('slug') for cat in categories_list]
    all_categories_qs = Category.objects.filter(is_active=True).select_related('parent')
    stock_dict = {}
    for cat in all_categories_qs:
        if cat.slug in category_slugs:
            stock_dict[cat.id]=True
        else:
            stock_dict[cat.id]=False

    cats_tree = make_tree_api(request,all_categories_qs, stock_dict, category_slugs)

    cat_serializer = CategoryTreeSerializer(cats_tree, context={'request': request, }, many=True)

    return cat_serializer


def facetednav(request,search_url_full_path,sort_facet,categories_list, brand_list, vendor_list, discount_percent_facet, availability_facet, new_arrivals_facet,review_rating_facet,price_range_facet,price_range_facet_new,show_extra_filters):
    data = ObjDict()
    data.category=[]

    category_tree = faceted_cat_tree(request,categories_list)
    data.category = category_tree.data

    # for cat in categories_list:
    #     itmm = ObjDict()
    #     itmm.url = cat.get("url")
    #     itmm.checked = cat.get("checked")
    #     itmm.slug = cat.get("slug")
    #     itmm.name = cat.get("name")
    #     if settings.ECOMM_COUNTRY == "UK":
    #         itmm.name_with_vendor = cat.get("name_vendor")
    #         itmm.vendor_slug = cat.get("vendor_slug")
    #     itmm.id = cat.get("id")
    #     data.category.append(itmm)

    data.brand = []
    for brand in brand_list:
        itm = ObjDict()
        itm.url = brand.get("url")
        itm.title = brand.get("title")
        if settings.ECOMM_COUNTRY == "UK":
            itm.name_with_vendor = brand.get("name_vendor")
            itm.vendor_slug = brand.get("vendor_slug")
        itm.checked = brand.get("checked")
        itm.slug = brand.get("slug")
        itm.id = brand.get("id")
        data.brand.append(itm)

    if show_extra_filters :
        data.vendor = []
        for vendor in vendor_list:
            itm = ObjDict()
            itm.url = vendor.get("url")
            itm.title = vendor.get("title")
            itm.checked = vendor.get("checked")
            itm.slug = vendor.get("slug")
            itm.id = vendor.get("id")
            data.vendor.append(itm)

        # data.prince = price,
        # data.discount_percent = discount_percent,

        data.discount_percent_facet =[]
        for key,discount in discount_percent_facet.items():
            itm = ObjDict()
            itm.url = {"key":'dcp',"value":key}
            itm.text = discount.get("text")
            itm.value = discount.get("value")
            itm.discount_percent = discount.get("discount_percent")
            itm.checked = discount.get("checked")
            data.discount_percent_facet.append(itm)

        data.availability_facet =[]
        for key,avail in availability_facet.items():
            itm = ObjDict()
            itm.url = {"key":'instock',"value":key}
            itm.text = avail.get("text")
            itm.instock = avail.get("instock")
            itm.checked = avail.get("checked")
            data.availability_facet.append(itm)

        data.new_arrivals_facet = []
        for key, new_ar in new_arrivals_facet.items():
            itm = ObjDict()
            itm.url = {"key":'ar',"value":key}
            itm.text = new_ar.get("text")
            itm.fq = new_ar.get("fq")
            itm.sort = new_ar.get("sort")
            itm.checked = new_ar.get("checked")
            data.new_arrivals_facet.append(itm)


        data.review_rating_facet = []
        for key,rating in review_rating_facet.items():
            itm = ObjDict()
            itm.url = {"key":'rt',"value":key}
            itm.text = rating.get("text")
            itm.value = rating.get("value")
            itm.width = rating.get("width")
            itm.vp_rating = rating.get("vp_rating")
            itm.checked = rating.get("checked")
            data.review_rating_facet.append(itm)


        data.price_range_facet =price_range_facet,
        data.price_range_facet_new =price_range_facet_new
        
    data.sort_facet = []
    for key,sort in sort_facet.items():
        itm = ObjDict()
        itm.url = {"key":'sort_order',"value":key}
        itm.text = sort.get("text")
        itm.sort = sort.get("sort")
        itm.checked = sort.get("checked")
        data.sort_facet.append(itm)
    return data





# @api_view(['GET', 'POST'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
# def get_facetednav_by_vendor(request, pk):
#     page = 1
#     no_of_products = settings.PRODUCTS_PER_PAGE
#     products_found = 0
#     cust_category = None
#     show_paginator = False
#     show_extra_filters = True
#     vendors = []

#     site_name = SITE_NAME
#     no_image_placeholder_path = NO_IMAGE_PLACEHOLDER_NAME_200x100

#     search_categories_tree = None

#     vendor = get_object_or_404(Vendor, id=pk)
#     vendors.append(u'%s' % vendor.id)

#     search_url_full_path = replace_url_path(request.get_full_path(), reverse('search_products'))
#     search_url_full_path = replace_or_delete_query_param(
#         search_url_full_path, {'exf': '', 'ref_ct_so_ord': 'ven_rnk_srt'}, replace=True, delete=False)
#     search_url_full_path = replace_or_delete_query_param(search_url_full_path, {'ref_rfven': vendor.id},
#                                                          replace=True, delete=False)
#     search_url_full_path = replace_or_delete_query_param(search_url_full_path, {'page': ''}, replace=False, delete=True)

#     show_extra_filters_url = "&exf"

#     sort_order = "popularrank"
#     instock = "default"
#     min_price = "1"
#     max_price = "*"
#     kwargs = {}

#     # Customer category related discount
#     if request.user.is_authenticated and not request.user.is_staff and not request.user.is_superuser:
#         cust = UserProfile.objects.select_related('customer_cat').get(user=request.user)
#         cust_category = cust.customer_cat

#     req_get_data = {}

#     price_min = 0
#     # price_max = ceil_max(float(price.get('max')))

#     discount_percent_facet = build_discount_percent_facet_api()
#     availability_facet = build_availability_facet()
#     new_arrivals_facet = build_new_arrivals_facet_api()
#     sort_facet = build_sort_facet()
#     cod_facet = build_cod_facet()
#     review_rating_facet = build_review_rating_facet_api()
#     price_range_facet = build_price_range_facet(min_price, max_price)

#     reset_urls_dict = build_filter_reset_urls(search_url_full_path)

#     if request.method == 'GET':
#         req_get_data = request.GET
#         page = req_get_data.get("page", 1)

#     page = check_and_convert_int(page)

#     catalog_rank_sort_order = catalog_ranking_sort_order()
#     sorting_list = sort_facet.get(sort_order).get('sort')
#     sorting_list.insert(0, catalog_rank_sort_order.get('vendor'))

#     kwargs.update({
#         "vendors": vendors,
#         "page": page,
#         "products_per_page": no_of_products,
#         "instock": availability_facet.get(instock).get('instock'),
#         "sort": sorting_list,
#         "min-price": min_price,
#         "max-price": max_price
#     })

#     data = search.get_products_solr("*:*", **kwargs)

#     vendor_list, categories_list, brand_list, price, discount_percent = build_facet(
#         request, search_url_full_path, data, show_extra_filters, [], [], vendors)


#     search_categories_tree = category_tree_left_facet([cat.get('id') for cat in categories_list])

#     data = facetednav(search_url_full_path,sort_facet,categories_list, brand_list, vendor_list, discount_percent_facet, availability_facet, new_arrivals_facet,review_rating_facet,price_range_facet)
#     json_data = data.dumps()
#     return Response(json.loads(json_data))

# @api_view(['GET', 'POST'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
# def get_facetednav_by_brand(request, pk):
#     page = 1
#     no_of_products = settings.PRODUCTS_PER_PAGE
#     products_found = 0
#     cust_category = None
#     show_paginator = False
#     show_extra_filters = True
#     brands = []
#     preferred_vendors = get_pref_vendors(request)

#     site_name = SITE_NAME
#     no_image_placeholder_path = NO_IMAGE_PLACEHOLDER_NAME_200x100

#     brand = get_object_or_404(Brand, id=pk)
#     brands.append(u'%s' % brand.title)

#     search_url_full_path = replace_url_path(request.get_full_path(), reverse('search_products'))
#     search_url_full_path = replace_or_delete_query_param(
#         search_url_full_path, {'exf': '', 'ref_ct_so_ord': 'brd_rnk_srt'}, replace=True, delete=False)
#     search_url_full_path = replace_or_delete_query_param(search_url_full_path, {'ref_rfb': brand.title},
#                                                          replace=True, delete=False)
#     search_url_full_path = replace_or_delete_query_param(search_url_full_path, {'page': ''}, replace=False, delete=True)

#     show_extra_filters_url = "&exf"

#     sort_order = "popularrank"
#     instock = "default"
#     min_price = "1"
#     max_price = "*"
#     kwargs = {}

#     # Customer category related discount
#     if request.user.is_authenticated and not request.user.is_staff and not request.user.is_superuser:
#         cust = UserProfile.objects.select_related('customer_cat').get(user=request.user)
#         cust_category = cust.customer_cat

#     req_get_data = {}

#     price_min = 0
#     # price_max = ceil_max(float(price.get('max')))

#     discount_percent_facet = build_discount_percent_facet_api()
#     availability_facet = build_availability_facet()
#     new_arrivals_facet = build_new_arrivals_facet_api()
#     sort_facet = build_sort_facet()
#     cod_facet = build_cod_facet()
#     review_rating_facet = build_review_rating_facet_api()
#     price_range_facet = build_price_range_facet(min_price, max_price)

#     reset_urls_dict = build_filter_reset_urls(search_url_full_path)

#     if request.method == 'GET':
#         req_get_data = request.GET
#         page = req_get_data.get("page", 1)

#     page = check_and_convert_int(page)

#     catalog_rank_sort_order = catalog_ranking_sort_order()
#     sorting_list = sort_facet.get(sort_order).get('sort')
#     sorting_list.insert(0, catalog_rank_sort_order.get('brand'))

#     kwargs.update({
#         "brands": brands,
#         "page": page,
#         "products_per_page": no_of_products,
#         "instock": availability_facet.get(instock).get('instock'),
#         "sort": sorting_list,
#         "min-price": min_price,
#         "max-price": max_price
#     })

#     data = search.get_products_solr("*:*", **kwargs)

#     response = data.get('response')
#     products_found = response.get('numFound')

#     if products_found > no_of_products:
#         show_paginator = True

#     vendor_list, categories_list, brand_list, price, discount_percent = build_facet(
#         request, search_url_full_path, data, show_extra_filters, [], brands, [])

#     search_categories_tree = category_tree_left_facet([cat.get('id') for cat in categories_list])

#     data = facetednav(search_url_full_path,sort_facet,categories_list, brand_list, vendor_list, discount_percent_facet, availability_facet, new_arrivals_facet,review_rating_facet,price_range_facet)
#     json_data = data.dumps()
#     return Response(json.loads(json_data))

# @api_view(['GET', 'POST'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
# def get_facetednav_by_category(request, pk):
#     page = 1
#     no_of_products = settings.PRODUCTS_PER_PAGE
#     products_found = 0
#     cust_category = None
#     show_paginator = False
#     show_extra_filters = True
#     categories = []
#     preferred_vendors = get_pref_vendors(request)

#     site_name = SITE_NAME
#     no_image_placeholder_path = NO_IMAGE_PLACEHOLDER_NAME_200x100

#     category = get_object_or_404(Category, id=pk)
#     cat_children_ids = []
#     cat_children_slugs = []
#     ancestors_ids = [c.id for c in category.get_ancestors_qs()]
#     for c in category.get_family():
#         if c.id not in ancestors_ids:
#             cat_children_ids.append(u'%s' % c.id)
#             cat_children_slugs.append(c.slug)
#     cat_children_ids.append(u'%s' % category.id)
#     cat_children_slugs.append(category.slug)

#     search_url_full_path = replace_url_path(request.get_full_path(), reverse('search_products'))
#     search_url_full_path = replace_or_delete_query_param(search_url_full_path, {'exf': '', 'ref_ct_so_ord': 'cat_rnk_srt'},
#                                                          replace=True, delete=False)
#     search_url_full_path = replace_or_delete_query_param(search_url_full_path, {'ref_rfcid': category.id},
#                                                          replace=True, delete=False)
#     search_url_full_path = replace_or_delete_query_param(search_url_full_path, {'page': ''}, replace=False, delete=True)

#     show_extra_filters_url = "&exf"

#     sort_order = "popularrank"
#     instock = "default"
#     min_price = "1"
#     max_price = "*"
#     kwargs = {}

#     # Customer category related discount
#     if request.user.is_authenticated and not request.user.is_staff and not request.user.is_superuser:
#         cust = UserProfile.objects.select_related('customer_cat').get(user=request.user)
#         cust_category = cust.customer_cat

#     req_get_data = {}

#     price_min = 0

#     discount_percent_facet = build_discount_percent_facet()
#     availability_facet = build_availability_facet()
#     new_arrivals_facet = build_new_arrivals_facet()
#     sort_facet = build_sort_facet()
#     cod_facet = build_cod_facet()
#     review_rating_facet = build_review_rating_facet()
#     price_range_facet = build_price_range_facet(min_price, max_price)

#     reset_urls_dict = build_filter_reset_urls(search_url_full_path)

#     if request.method == 'GET':
#         req_get_data = request.GET
#         page = req_get_data.get("page", 1)

#     page = check_and_convert_int(page)

#     catalog_rank_sort_order = catalog_ranking_sort_order()
#     sorting_list = sort_facet.get(sort_order).get('sort')
#     sorting_list.insert(0, catalog_rank_sort_order.get('cat'))

#     kwargs.update({
#         "categories": cat_children_ids,
#         "page": page,
#         "products_per_page": no_of_products,
#         "instock": availability_facet.get(instock).get('instock'),
#         "sort": sorting_list,
#         "min-price": min_price,
#         "max-price": max_price
#     })

#     data = search.get_products_solr("*:*", **kwargs)

#     response = data.get('response')
#     products_found = response.get('numFound')

#     if products_found > no_of_products:
#         show_paginator = True

#     vendor_list, categories_list, brand_list, price, discount_percent = build_facet(
#         request, search_url_full_path, data, show_extra_filters, categories, [], [])

#     search_categories_tree = category_tree_left_facet([cat.get('id') for cat in categories_list])
#     data = facetednav(search_url_full_path,sort_facet,categories_list, brand_list, vendor_list, discount_percent_facet, availability_facet, new_arrivals_facet,review_rating_facet,price_range_facet)
#     json_data = data.dumps()

#     return Response(json.loads(json_data))


def get_landing_page_facetednav(request,data,min_price,max_price):
    show_extra_filters = True
    # search_url_full_path = request.get_full_path()
    full_path= request.get_full_path()
    path = full_path.replace(request.path,'')
    search_url_full_path = path
    search_url_full_path = replace_or_delete_query_param(search_url_full_path, {'page': ''}, replace=False, delete=True)
    # append if any other parameters required in url
    search_url = reverse('search_products')
    show_extra_filters_url = "&exf"
    search_url_full_path = replace_or_delete_query_param(search_url_full_path, {'exf': ''}, replace=True, delete=False)

    availability_facet = build_availability_facet()
    sort_facet = build_sort_facet()
    discount_percent_facet = build_discount_percent_facet()
    new_arrivals_facet = build_new_arrivals_facet()
    cod_facet = build_cod_facet()
    review_rating_facet = build_review_rating_facet()
    price_range_facet = build_price_range_facet(min_price, max_price)
    price_range_facet_new = build_price_range_facet_new(min_price, max_price)

    reset_urls_dict = build_filter_reset_urls(search_url_full_path)

    vendor_list, categories_list, brand_list, price, discount_percent = build_facet_api(
        request, search_url_full_path, data, show_extra_filters, [], [], [])

    # search_categories_tree = category_tree_left_facet([cat.get('id') for cat in categories_list])
    facet_data= facetednav(request,search_url_full_path,sort_facet,categories_list, brand_list, vendor_list, discount_percent_facet, availability_facet, new_arrivals_facet,review_rating_facet,price_range_facet,price_range_facet_new,show_extra_filters)
    return facet_data

@api_view(['GET', 'POST'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
def search_products(request):
    try:
        q = None
        page = request.GET.get("page", 1)
        no_of_products = settings.PRODUCTS_PER_PAGE
        products_found = 0
        cust_category = None
        show_paginator = False
        if settings.ECOMM_COUNTRY =="UK":
            show_extra_filters = True
        else:
            show_extra_filters = False
        rating = None
        arrival = None
        query_dept = ''
        category = None
        categories = []
        brands = []
        vendors = []
        # preferred_vendors = get_pref_vendors(request)

        search_categories_tree = None

        # search_url_full_path = request.get_full_path()
        full_path= request.get_full_path()
        path = full_path.replace(request.path,'')
        search_url_full_path = path
        search_url_full_path = replace_or_delete_query_param(search_url_full_path, {'page': ''}, replace=False, delete=True)

        # append if any other parameters required in url
        search_url = reverse('search_products')
        show_extra_filters_url = "&exf"
        search_url_full_path = replace_or_delete_query_param(search_url_full_path, {'exf': ''}, replace=True, delete=False)

        # print(search_url_full_path,"++++++++++++++++++++")
        catalog_sort_order = None
        sort_order = "relevancerank"
        instock = "default"
        min_price = "1"
        max_price = "*"
        kwargs = {}

        # Customer category related discount
        if request.user.is_authenticated and not request.user.is_staff and not request.user.is_superuser:
            cust = UserProfile.objects.select_related('customer_cat').get(user=request.user)
            cust_category = cust.customer_cat

        req_get_data = {}

        price_min = 0
        # price_max = ceil_max(float(price.get('max')))
        discount_percent_facet_api = build_discount_percent_facet_api()
        availability_facet = build_availability_facet()
        new_arrivals_facet_api = build_new_arrivals_facet_api()
        sort_facet = build_sort_facet()
        cod_facet = build_cod_facet()
        review_rating_facet_api = build_review_rating_facet_api()
        price_range_facet = build_price_range_facet(min_price, max_price)
        price_range_facet_new = build_price_range_facet_new(min_price, max_price)

        discount_percent_facet = build_discount_percent_facet()
        review_rating_facet = build_review_rating_facet()
        new_arrivals_facet = build_new_arrivals_facet()

        reset_urls_dict = build_filter_reset_urls(search_url_full_path)

        catalog_rank_sort_order = catalog_ranking_sort_order()
        sorting_list = []

        if request.method == 'GET':
            req_get_data = request.GET
            q = req_get_data.get("q", "")
            query_dept = req_get_data.get("di")
            page = req_get_data.get("page", 1)
            search_url += "?q=" + q

            if query_dept:
                kwargs.update({
                    "query_dept": query_dept
                })

            if 'sort_order' in req_get_data:
                sort_order = req_get_data.get("sort_order")
                sorting_list = sort_facet.get(sort_order).get('sort')

            if 'instock' in req_get_data:
                instock = req_get_data.get("instock")
                set_filter_reset_url(req_get_data, reset_urls_dict, 'instock')
                availability_facet[instock]['checked'] = True

            if all(key in req_get_data for key in ('min-price', 'max-price')):
                if settings.ECOMM_COUNTRY == "UK":
                    min_price = req_get_data.get("min-price")
                    max_price = req_get_data.get("max-price")
                else:
                    min_price = check_and_convert_int(req_get_data.get("min-price"))
                    max_price = check_and_convert_int(req_get_data.get("max-price"))

                    if min_price and min_price != '' and str(min_price).isdigit():
                        reset_urls_dict['prcrange']['enabled'] = True
                    else:
                        min_price = '1'

                    if max_price and max_price != '' and str(max_price).isdigit():
                        reset_urls_dict['prcrange']['enabled'] = True
                    else:
                        max_price = '*'

                price_range_facet = build_price_range_facet(min_price, max_price, checked=True)

            if 'dcp' in req_get_data:
                dcp = req_get_data.get("dcp")
                set_filter_reset_url(req_get_data, reset_urls_dict, 'dcp')
                discount_percent_facet[dcp]['checked'] = True

                kwargs.update({
                    "discount": discount_percent_facet.get(dcp).get('fq')
                })

            if 'exf' in req_get_data:
                show_extra_filters = True

            if 'rt' in req_get_data:
                rating = req_get_data.get('rt')
                set_filter_reset_url(req_get_data, reset_urls_dict, 'rt')
                review_rating_facet[rating]['checked'] = True

                kwargs.update({
                    "rating": review_rating_facet.get(rating).get('fq')
                })

            if 'ar' in req_get_data:
                arrival = req_get_data.get('ar')
                set_filter_reset_url(req_get_data, reset_urls_dict, 'ar')
                new_arrivals_facet[arrival]['checked'] = True

                kwargs.update({
                    "arrival": new_arrivals_facet.get(arrival).get('fq'),
                    "sort": new_arrivals_facet.get(arrival).get('sort')
                })

            if 'ref_rfcid' in req_get_data:
                cat = req_get_data.get('ref_rfcid')
                set_filter_reset_url(req_get_data, reset_urls_dict, 'ref_rfcid')

                if cat and cat != "":
                    try:
                        category = Category.objects.get(id=cat)
                    except Category.DoesNotExist:
                        pass
                    if category:
                        cat_children_ids = []
                        # cat_children_ids = [c.id for c in category.get_children()]

                        ancestors_ids = [c.id for c in category.get_ancestors_qs()]

                        for c in category.get_family():
                            if c.id not in ancestors_ids:
                                cat_children_ids.append(c.id)

                        cat_children_ids.append(category.id)
                        kwargs.update({
                            "categories": cat_children_ids
                        })

            if 'ref_rfb' in req_get_data:
                ref_brand = req_get_data.get('ref_rfb')
                set_filter_reset_url(req_get_data, reset_urls_dict, 'ref_rfb')

                if ref_brand and ref_brand != "":
                    brands = ref_brand.split('|')

                    kwargs.update({
                        "brands": brands
                    })

            if 'ref_rfven' in req_get_data:
                ref_vendor = req_get_data.get('ref_rfven')
                set_filter_reset_url(req_get_data, reset_urls_dict, 'ref_rfven')

                if ref_vendor and ref_vendor != "":
                    vendors = ref_vendor.split('|')

                    kwargs.update({
                        "vendors": vendors
                    })
            if 'ref_ct_so_ord' in req_get_data:
                catalog_sort_order = req_get_data.get('ref_ct_so_ord')

        if catalog_sort_order and catalog_sort_order != '':
            res_sorting_list = get_sort_list(sorting_list, catalog_sort_order, catalog_rank_sort_order, category, brands,
                                             vendors)
            sorting_list = res_sorting_list

        page = check_and_convert_int(page)

        kwargs.update({
            "page": page,
            "products_per_page": no_of_products,
            "instock": availability_facet.get(instock).get('instock'),
            "sort": sorting_list,
            "min-price": min_price,
            "max-price": max_price,
            "for_api": 'all_products',
        })
        # print('asdf')
        data = search.get_products_solr(q, **kwargs)
        # print('asdf data')

        response = data.get('response')
        products_found = response.get('numFound')

        if products_found > no_of_products:
            show_paginator = True

        vendor_list, categories_list, brand_list, price, discount_percent = build_facet_api(
            request, search_url_full_path, data, show_extra_filters, categories, brands, vendors)

        if not category:
            search_categories_tree = category_tree_left_facet([cat.get('id') for cat in categories_list])
        
        products = build_products(request, cust_category, data)

        # paginator = PageNumberPagination()
        paginator = LimitOffsetPagination()

        # paginator.page_size = 10
        result_page = paginator.paginate_queryset(products, request)
        # facetednav_data = get_landing_page_facetednav(request,data,min_price,max_price)
        facetednav_data = facetednav(request,search_url_full_path,sort_facet,categories_list, brand_list, vendor_list, discount_percent_facet, availability_facet, new_arrivals_facet,review_rating_facet,price_range_facet,price_range_facet_new,show_extra_filters)
        json_data = facetednav_data.dumps()
        vendor_slug = None
        if settings.ECOMM_COUNTRY == "UK":
            if len(vendor_list) == 1:
                for vendor in vendor_list:
                    vendor_slug = vendor.get('slug',None)
            elif len(vendors) == 1:
                    vendor = Vendor.objects.filter(id__in=vendors).first()
                    vendor_slug = vendor.slug

        result = {
        "vendor_slug":vendor_slug,
        "products":result_page,
        "facetednav":json.loads(json_data)
        }

        return paginator.get_paginated_response(result)

    except Exception as e:
        import traceback; traceback.print_exc();
        logger.exception("unexpected error!")
        raise e


@api_view(['GET', 'POST'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
def vendor_search_products(request,vendor_slug):
    try:
        q = None
        page = request.GET.get("page", 1)
        no_of_products = settings.PRODUCTS_PER_PAGE
        products_found = 0
        cust_category = None
        show_paginator = False
        if settings.ECOMM_COUNTRY =="UK":
            show_extra_filters = True
        else:
            show_extra_filters = False

        rating = None
        arrival = None
        query_dept = ''
        category = None
        categories = []
        brands = []
        vendors = []
        vendor_list = []
        try:
            vendor = Vendor.objects.get(slug=vendor_slug)
            vendor_list.append(vendor.id)
        except:
            pass
        # preferred_vendors = get_pref_vendors(request)

        search_categories_tree = None

        # search_url_full_path = request.get_full_path()
        full_path= request.get_full_path()
        path = full_path.replace(request.path,'')
        search_url_full_path = path
        search_url_full_path = replace_or_delete_query_param(search_url_full_path, {'page': ''}, replace=False, delete=True)

        # append if any other parameters required in url
        search_url = reverse('search_products')
        show_extra_filters_url = "&exf"
        search_url_full_path = replace_or_delete_query_param(search_url_full_path, {'exf': ''}, replace=True, delete=False)

        # print(search_url_full_path,"++++++++++++++++++++")
        catalog_sort_order = None
        sort_order = "relevancerank"
        instock = "default"
        min_price = "1"
        max_price = "*"
        kwargs = {}

        # Customer category related discount
        if request.user.is_authenticated and not request.user.is_staff and not request.user.is_superuser:
            cust = UserProfile.objects.select_related('customer_cat').get(user=request.user)
            cust_category = cust.customer_cat

        req_get_data = {}

        price_min = 0
        # price_max = ceil_max(float(price.get('max')))
        discount_percent_facet_api = build_discount_percent_facet_api()
        availability_facet = build_availability_facet()
        new_arrivals_facet_api = build_new_arrivals_facet_api()
        sort_facet = build_sort_facet()
        cod_facet = build_cod_facet()
        review_rating_facet_api = build_review_rating_facet_api()
        price_range_facet = build_price_range_facet(min_price, max_price)
        price_range_facet_new = build_price_range_facet_new(min_price, max_price)

        discount_percent_facet = build_discount_percent_facet()
        review_rating_facet = build_review_rating_facet()
        new_arrivals_facet = build_new_arrivals_facet()

        reset_urls_dict = build_filter_reset_urls(search_url_full_path)

        catalog_rank_sort_order = catalog_ranking_sort_order()
        sorting_list = []

        if request.method == 'GET':
            req_get_data = request.GET
            q = req_get_data.get("q", "")
            query_dept = req_get_data.get("di")
            page = req_get_data.get("page", 1)
            search_url += "?q=" + q

            if query_dept:
                kwargs.update({
                    "query_dept": query_dept
                })

            if 'sort_order' in req_get_data:
                sort_order = req_get_data.get("sort_order")
                sorting_list = sort_facet.get(sort_order).get('sort')

            if 'instock' in req_get_data:
                instock = req_get_data.get("instock")
                set_filter_reset_url(req_get_data, reset_urls_dict, 'instock')
                availability_facet[instock]['checked'] = True

            if all(key in req_get_data for key in ('min-price', 'max-price')):
                if settings.ECOMM_COUNTRY == "UK":
                    min_price = req_get_data.get("min-price")
                    max_price = req_get_data.get("max-price")

                else:
                    min_price = check_and_convert_int(req_get_data.get("min-price"))
                    max_price = check_and_convert_int(req_get_data.get("max-price"))

                    if min_price and min_price != '' and str(min_price).isdigit():
                        reset_urls_dict['prcrange']['enabled'] = True
                    else:
                        min_price = '1'

                    if max_price and max_price != '' and str(max_price).isdigit():
                        reset_urls_dict['prcrange']['enabled'] = True
                    else:
                        max_price = '*'

                price_range_facet = build_price_range_facet(min_price, max_price, checked=True)

            if 'dcp' in req_get_data:
                dcp = req_get_data.get("dcp")
                set_filter_reset_url(req_get_data, reset_urls_dict, 'dcp')
                discount_percent_facet[dcp]['checked'] = True

                kwargs.update({
                    "discount": discount_percent_facet.get(dcp).get('fq')
                })

            if 'exf' in req_get_data:
                show_extra_filters = True

            if 'rt' in req_get_data:
                rating = req_get_data.get('rt')
                set_filter_reset_url(req_get_data, reset_urls_dict, 'rt')
                review_rating_facet[rating]['checked'] = True

                kwargs.update({
                    "rating": review_rating_facet.get(rating).get('fq')
                })

            if 'ar' in req_get_data:
                arrival = req_get_data.get('ar')
                set_filter_reset_url(req_get_data, reset_urls_dict, 'ar')
                new_arrivals_facet[arrival]['checked'] = True

                kwargs.update({
                    "arrival": new_arrivals_facet.get(arrival).get('fq'),
                    "sort": new_arrivals_facet.get(arrival).get('sort')
                })

            if 'ref_rfcid' in req_get_data:
                cat = req_get_data.get('ref_rfcid')
                set_filter_reset_url(req_get_data, reset_urls_dict, 'ref_rfcid')

                if cat and cat != "":
                    try:
                        category = Category.objects.get(id=cat)
                    except Category.DoesNotExist:
                        pass
                    if category:
                        cat_children_ids = []
                        # cat_children_ids = [c.id for c in category.get_children()]

                        ancestors_ids = [c.id for c in category.get_ancestors_qs()]

                        for c in category.get_family():
                            if c.id not in ancestors_ids:
                                cat_children_ids.append(c.id)

                        cat_children_ids.append(category.id)
                        kwargs.update({
                            "categories": cat_children_ids
                        })

            if 'ref_rfb' in req_get_data:
                ref_brand = req_get_data.get('ref_rfb')
                set_filter_reset_url(req_get_data, reset_urls_dict, 'ref_rfb')

                if ref_brand and ref_brand != "":
                    brands = ref_brand.split('|')

                    kwargs.update({
                        "brands": brands
                    })

            if 'ref_rfven' in req_get_data:
                ref_vendor = req_get_data.get('ref_rfven')
                set_filter_reset_url(req_get_data, reset_urls_dict, 'ref_rfven')

                if ref_vendor and ref_vendor != "":
                    vendors = ref_vendor.split('|')

                    kwargs.update({
                        "vendors": vendors
                    })
            if 'ref_ct_so_ord' in req_get_data:
                catalog_sort_order = req_get_data.get('ref_ct_so_ord')

        if catalog_sort_order and catalog_sort_order != '':
            res_sorting_list = get_sort_list(sorting_list, catalog_sort_order, catalog_rank_sort_order, category, brands,
                                             vendors)
            sorting_list = res_sorting_list

        page = check_and_convert_int(page)

        kwargs.update({
            "page": page,
            "products_per_page": no_of_products,
            "instock": availability_facet.get(instock).get('instock'),
            "sort": sorting_list,
            "min-price": min_price,
            "max-price": max_price,
            "for_api": 'all_products',
        })
        if vendor_list:
            kwargs.update({
            "vendors": vendor_list,
            })

        # print('asdf')
        data = search.get_products_solr(q, **kwargs)
        # print('asdf data')

        response = data.get('response')
        products_found = response.get('numFound')

        if products_found > no_of_products:
            show_paginator = True

        vendor_list, categories_list, brand_list, price, discount_percent = build_facet_api(
            request, search_url_full_path, data, show_extra_filters, categories, brands, vendors)

        if not category:
            search_categories_tree = category_tree_left_facet([cat.get('id') for cat in categories_list])

        products = build_products(request, cust_category, data)

        # paginator = PageNumberPagination()
        paginator = LimitOffsetPagination()

        # paginator.page_size = 10
        result_page = paginator.paginate_queryset(products, request)
        # facetednav_data = get_landing_page_facetednav(request,data,min_price,max_price)
        facetednav_data = facetednav(request,search_url_full_path,sort_facet,categories_list, brand_list, vendor_list, discount_percent_facet, availability_facet, new_arrivals_facet,review_rating_facet,price_range_facet,price_range_facet_new,show_extra_filters)
        json_data = facetednav_data.dumps()

        result = {
        "vendor_slug":vendor_slug,
        "products":result_page,
        "facetednav":json.loads(json_data)
        }

        return paginator.get_paginated_response(result)

    except Exception as e:
        import traceback; traceback.print_exc();
        logger.exception("unexpected error!")
        raise e


# @api_view(['GET', 'POST'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
# def search_products_facet(request):
#     try:
#         q = None
#         page = 1
#         no_of_products = settings.PRODUCTS_PER_PAGE
#         products_found = 0
#         cust_category = None
#         show_paginator = False
#         show_extra_filters = False
#         rating = None
#         arrival = None
#         query_dept = ''
#         category = None
#         categories = []
#         brands = []
#         vendors = []
#         # preferred_vendors = get_pref_vendors(request)

#         search_categories_tree = None

#         search_url_full_path = request.get_full_path()
#         search_url_full_path = replace_or_delete_query_param(search_url_full_path, {'page': ''}, replace=False, delete=True)

#         # append if any other parameters required in url
#         search_url = reverse('search_products')
#         show_extra_filters_url = "&exf"
#         search_url_full_path = replace_or_delete_query_param(search_url_full_path, {'exf': ''}, replace=True, delete=False)

#         catalog_sort_order = None
#         sort_order = "relevancerank"
#         instock = "default"
#         min_price = "1"
#         max_price = "*"
#         kwargs = {}

#         # Customer category related discount
#         if request.user.is_authenticated and not request.user.is_staff and not request.user.is_superuser:
#             cust = UserProfile.objects.select_related('customer_cat').get(user=request.user)
#             cust_category = cust.customer_cat

#         req_get_data = {}

#         price_min = 0
#         # price_max = ceil_max(float(price.get('max')))

#         discount_percent_facet_api = build_discount_percent_facet_api()
#         availability_facet = build_availability_facet()
#         new_arrivals_facet_api = build_new_arrivals_facet_api()
#         sort_facet = build_sort_facet()
#         cod_facet = build_cod_facet()
#         review_rating_facet_api = build_review_rating_facet_api()
#         price_range_facet = build_price_range_facet(min_price, max_price)

#         discount_percent_facet = build_discount_percent_facet()
#         review_rating_facet = build_review_rating_facet()
#         new_arrivals_facet = build_new_arrivals_facet()

#         reset_urls_dict = build_filter_reset_urls(search_url_full_path)

#         catalog_rank_sort_order = catalog_ranking_sort_order()
#         sorting_list = []

#         if request.method == 'GET':
#             req_get_data = request.GET
#             q = req_get_data.get("q", "")
#             query_dept = req_get_data.get("di")
#             page = req_get_data.get("page", 1)
#             search_url += "?q=" + q

#             if query_dept:
#                 kwargs.update({
#                     "query_dept": query_dept
#                 })

#             if 'sort_order' in req_get_data:
#                 sort_order = req_get_data.get("sort_order")
#                 sorting_list = sort_facet.get(sort_order).get('sort')

#             if 'instock' in req_get_data:
#                 instock = req_get_data.get("instock")
#                 set_filter_reset_url(req_get_data, reset_urls_dict, 'instock')
#                 availability_facet[instock]['checked'] = True

#             if all(key in req_get_data for key in ('min-price', 'max-price')):
#                 min_price = check_and_convert_int(req_get_data.get("min-price"))
#                 max_price = check_and_convert_int(req_get_data.get("max-price"))

#                 if min_price and min_price != '' and str(min_price).isdigit():
#                     reset_urls_dict['prcrange']['enabled'] = True
#                 else:
#                     min_price = '1'

#                 if max_price and max_price != '' and str(max_price).isdigit():
#                     reset_urls_dict['prcrange']['enabled'] = True
#                 else:
#                     max_price = '*'

#                 price_range_facet = build_price_range_facet(min_price, max_price, checked=True)

#             if 'dcp' in req_get_data:
#                 dcp = req_get_data.get("dcp")
#                 set_filter_reset_url(req_get_data, reset_urls_dict, 'dcp')
#                 discount_percent_facet[dcp]['checked'] = True

#                 kwargs.update({
#                     "discount": discount_percent_facet.get(dcp).get('fq')
#                 })

#             if 'exf' in req_get_data:
#                 show_extra_filters = True

#             if 'rt' in req_get_data:
#                 rating = req_get_data.get('rt')
#                 set_filter_reset_url(req_get_data, reset_urls_dict, 'rt')
#                 review_rating_facet[rating]['checked'] = True

#                 kwargs.update({
#                     "rating": review_rating_facet.get(rating).get('fq')
#                 })

#             if 'ar' in req_get_data:
#                 arrival = req_get_data.get('ar')
#                 set_filter_reset_url(req_get_data, reset_urls_dict, 'ar')
#                 new_arrivals_facet[arrival]['checked'] = True

#                 kwargs.update({
#                     "arrival": new_arrivals_facet.get(arrival).get('fq'),
#                     "sort": new_arrivals_facet.get(arrival).get('sort')
#                 })

#             if 'ref_rfcid' in req_get_data:
#                 cat = req_get_data.get('ref_rfcid')
#                 set_filter_reset_url(req_get_data, reset_urls_dict, 'ref_rfcid')

#                 if cat and cat != "":
#                     try:
#                         category = Category.objects.get(id=cat)
#                     except Category.DoesNotExist:
#                         pass
#                     if category:
#                         cat_children_ids = []
#                         # cat_children_ids = [c.id for c in category.get_children()]

#                         ancestors_ids = [c.id for c in category.get_ancestors_qs()]

#                         for c in category.get_family():
#                             if c.id not in ancestors_ids:
#                                 cat_children_ids.append(c.id)

#                         cat_children_ids.append(category.id)
#                         kwargs.update({
#                             "categories": cat_children_ids
#                         })

#             if 'ref_rfb' in req_get_data:
#                 ref_brand = req_get_data.get('ref_rfb')
#                 set_filter_reset_url(req_get_data, reset_urls_dict, 'ref_rfb')

#                 if ref_brand and ref_brand != "":
#                     brands = ref_brand.split('|')

#                     kwargs.update({
#                         "brands": brands
#                     })

#             if 'ref_rfven' in req_get_data:
#                 ref_vendor = req_get_data.get('ref_rfven')
#                 set_filter_reset_url(req_get_data, reset_urls_dict, 'ref_rfven')

#                 if ref_vendor and ref_vendor != "":
#                     vendors = ref_vendor.split('|')

#                     kwargs.update({
#                         "vendors": vendors
#                     })
#             if 'ref_ct_so_ord' in req_get_data:
#                 catalog_sort_order = req_get_data.get('ref_ct_so_ord')

#         if catalog_sort_order and catalog_sort_order != '':
#             res_sorting_list = get_sort_list(sorting_list, catalog_sort_order, catalog_rank_sort_order, category, brands,
#                                              vendors)
#             sorting_list = res_sorting_list

#         page = check_and_convert_int(page)

#         kwargs.update({
#             "page": page,
#             "products_per_page": no_of_products,
#             "instock": availability_facet.get(instock).get('instock'),
#             "sort": sorting_list,
#             "min-price": min_price,
#             "max-price": max_price
#         })

#         data = search.get_products_solr(q, **kwargs)

#         response = data.get('response')
#         products_found = response.get('numFound')

#         if products_found > no_of_products:
#             show_paginator = True

#         vendor_list, categories_list, brand_list, price, discount_percent = build_facet(
#             request, search_url_full_path, data, show_extra_filters, categories, brands, vendors)

#         data = facetednav(categories_list, brand_list, vendor_list, discount_percent_facet_api, availability_facet, new_arrivals_facet_api,review_rating_facet_api,price_range_facet)
#         json_data = data.dumps()

#         return Response(json.loads(json_data))

#     except Exception as e:
#         import traceback; traceback.print_exc();
#         logger.exception("unexpected error!")
#         raise e

