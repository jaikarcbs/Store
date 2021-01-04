import collections
import json
import logging
import pickle

import requests
from accounts.models import (CustomerCategoryPricing, UserPreferredVendor,
                             UserProfile)
from banner.models import Banner, BannerItem, VendorBanner, VendorBannerItem
from cart import cart2
from cart.cart2 import _generate_cart_id, get_cart_items_by_cartid
from cart.models import CartItem
from cart.viewsets import AddCartItemSerializer, CartItemSerializer
from catalog.views import (build_availability_facet, build_cod_facet,
                           build_discount_percent_facet, build_facet,
                           build_filter_reset_urls, build_new_arrivals_facet,
                           build_price_range_facet, build_products,
                           build_review_rating_facet, build_sort_facet,
                           catalog_ranking_sort_order, check_and_convert_int,
                           index3, make_homepage_config, make_page_config,
                           make_shop_by_brand, replace_or_delete_query_param,
                           replace_url_path)
from catalog.views import set_filter_reset_url,get_sort_list,category_tree_left_facet,replace_url_path,replace_or_delete_query_param,build_discount_percent_facet_api,build_availability_facet, \
build_new_arrivals_facet_api,build_facet,build_products,build_sort_facet,build_cod_facet,build_review_rating_facet_api, \
build_price_range_facet,build_price_range_facet_new,build_filter_reset_urls,check_and_convert_int,catalog_ranking_sort_order
from checkout.views import make_order_thank_you
from company.models import CompanyProfile
from django import forms
from django.contrib.auth import authenticate, login
from django.contrib.auth.models import User
from django.core.exceptions import ObjectDoesNotExist
from django.core.serializers.json import DjangoJSONEncoder
from django.views.decorators.csrf import csrf_exempt
from django.db import connection
from django.db.models import Q, Sum
from django.http import Http404, HttpResponse,JsonResponse
from django.shortcuts import get_object_or_404, reverse
from facetednav.models import CategorySummary, ProductAttributeSummary
from mptt.utils import previous_current_next
from myecommshop import settings
from myecommshop.settings import (DEFAULT_FALLBACK_CITY, HAYSTACK_CONNECTIONS,
                                  SITE_NAME, SOLR_PASS, SOLR_USER,
                                  NO_IMAGE_PLACEHOLDER_NAME_150x150,
                                  NO_IMAGE_PLACEHOLDER_NAME_200x100,
                                  NO_IMAGE_PLACEHOLDER_NAME_250x250)
from myutils.preffered_vendors import get_pref_vendors
from myutils.rest_utils import DefaultsMixin
from objdict import ObjDict
from rest_framework import generics, permissions, serializers, status, viewsets
from rest_framework.authentication import (BasicAuthentication,
                                           SessionAuthentication,
                                           TokenAuthentication)
from rest_framework.authtoken.models import Token
from rest_framework.decorators import (api_view, authentication_classes,
                                       permission_classes)
from rest_framework.pagination import PageNumberPagination,LimitOffsetPagination
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from search import search as search2
from search.search import (autosuggest_suggester, autosuggest_terms,
                           solr_get_request, solr_query_parms_build)
from support.models import HelpCategory, HelpTopic
from wishlist.models import Wishlist, WishlistItem

from . import catalog_helper
from .models import (AttributeOption, Brand, BrandRange, BrandRangeItem,
                     Category, CategoryRange, CategoryRangeItem, City,
                     IntraStateTax, Product, ProductAttribute, ProductReview,
                     ProductReviewSummary, ProductStockSummary, Range,
                     RangeItem, StateProvince, Taxclass, Vendor,
                     VendorBrandRange, VendorBrandRangeItem,
                     VendorCategoryRange, VendorCategoryRangeItem,
                     VendorProduct, VendorRange, VendorRangeItem, ZipCode)
from collections import Counter
from search.search import get_more_like_this_products_solr
from search import search
from catalog.models import VendorZipCode
from checkout.models import Order
from checkout.viewsets import OrderSerializer

# from myutils.preffered_vendors import get_preferred_vendors

# from catalog.catalog_helper import build_category_structures
# from snippets.models import Snippet
# from snippets.serializers import SnippetSerializer

logger = logging.getLogger(__name__)

# sort order related constants********
LATEST_MODIFIED_PRODUCTS_FIRST = 'latest_modified_products_first'
PRICE_LOW_TO_HIGH = 'price_low_to_high'
DISCOUNT_HIGH_TO_LOW = 'discount_high_to_low'

VENDOR_CATALOG_SEARCH = 'vendor_catalog_search'
VENDOR_BRAND_CATALOG = 'vendor_brand_catalog'
VENDOR_BRAND_CATEGORY_CATALOG = 'vendor_brand_category_catalog'
VENDOR_CATEGORY_CATALOG = 'vendor_category_catalog'
LANDINGPAGE_CATALOG_SEARCH = 'landingpage_catalog_search'
LANDINGPAGE_BRAND_CATALOG = 'landingpage_brand_catalog'
LANDINGPAGE_BRAND_CATEGORY_CATALOG = 'landingpage_brand_category_catalog'
LANDINGPAGE_CATEGORY_CATALOG = 'landingpage_category_catalog'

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
        raise serializers.ValidationError(
            "Unable to log in with provided credentials.")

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

class CategoryInfoSerializer(serializers.ModelSerializer):

    class Meta:
        model = Category
        fields = (

            'id',
            # 'children',
            # 'created',
            # 'modified',
            'name',
            # 'slug',
            # 'description',
            # 'is_active',
            # 'meta_keywords',
            # 'meta_description',
            # 'commission_percent',
            # 'show_in_main_menu',
            # 'menu_order',
            # 'show_in_faceted_nav',
            'image',
            # 'lft',
            # 'rght',
            # 'tree_id',
            # 'level',
            # 'parent',
        )

class StateProvinceSerializer(serializers.HyperlinkedModelSerializer):
    """
    serializer for stateprovince

    """

    class Meta:
        model = StateProvince
        fields = ('url', 'iso_code', 'name',)

# Serializers define the API representation.
class CitySerializer(serializers.HyperlinkedModelSerializer):
    """
    serializer for city
    """

    state = serializers.SlugRelatedField(slug_field='iso_code', read_only=True)

    class Meta:
        model = City
        fields = ('url', 'id', 'name', 'state', 'is_capital', 'soundex_code',)

class RetrieveCityView(generics.RetrieveAPIView):
    """
    get city detail
    """

    queryset = City.objects.all()
    serializer_class = CitySerializer

class RetrieveStateProvinceView(generics.RetrieveAPIView):
    """
    get state detail
    """
    queryset = StateProvince.objects.all()
    serializer_class = StateProvinceSerializer

# # ViewSets define the view behavior.
# class CityViewSet(DefaultsMixin, viewsets.ModelViewSet):
#     queryset = City.objects.all()
#     serializer_class = CitySerializer

# # ViewSets define the view behavior.
# class StateProvinceViewSet(DefaultsMixin, viewsets.ModelViewSet):
#     queryset = StateProvince.objects.all()
#     serializer_class = StateProvinceSerializer

class CityList(generics.ListAPIView):
    """
    Get city list
    """

    serializer_class = CitySerializer

    def get_queryset(self):
        """
        This view should return a list of all the Citys
        """
        return City.objects.all()

class StateProvinceList(generics.ListAPIView):
    """
    Get State list
    """
    serializer_class = StateProvinceSerializer

    def get_queryset(self):
        """
        This view should return a list of all the StateProvinces
        """
        return StateProvince.objects.all()

# api/vendor
# -- get
# -- vendor list can be cached

# api/city
# -- get
# -- can be cached

# api/state
# -- get
# -- can be cached

# class ProductSerializer(serializers.HyperlinkedModelSerializer):
#   class Meta:
#       model = Product
#       fields = (

#       'title',
#       'description',
#       'slug',
#       'manufacturer',
#       'brand',
#       'sku',
#       'is_active',
#       'is_bestseller',
#       'is_featured',
#       'quantity',
#       'detail_description',
#       'meta_keywords',
#       'meta_description',
#       # 'categories',
#       'image',
#       'image2',
#       'image3',
#       'image4',
#       'image_thumbnail',
#       'image_thumbnail2',
#       'image_thumbnail3',
#       'image_thumbnail4',
#       'image_caption',
#       'weight_in_grams',
#       # 'tax_class',
#       'technical_sheet_filepath',
#       'brochure_url',
#       'stock_alert_threshold_qty',
#       'is_base_product',
#       'is_a_product_variant',
#       # 'base_product',
#       )

# class VendorSerializer(serializers.HyperlinkedModelSerializer):

#   class Meta:
#       model = Vendor
#       fields = ('title' , 'slug',)

# class VendorProductSerializer(serializers.HyperlinkedModelSerializer):

#   product = ProductSerializer(read_only=True)
#   vendor = VendorSerializer(read_only=True)

#   class Meta:
#       model = VendorProduct
#       fields = (
#       'vendor',
#       'product',
#       'price_excl_tax',
#       'discount_percent',
#       # 'updated_by',
#       'sku', )

# class VendorCatalog(DefaultsMixin, generics.ListAPIView):
#     serializer_class = VendorProductSerializer

#     def get_queryset(self):
#         """
#         This view should return vendor catalog
#         """

#         vendor_slug = self.kwargs['vendor_slug']
#         return  VendorProduct.objects.prefetch_related( \
#           'vendor').select_related('product').filter(vendor__slug=vendor_slug, \
#           product__is_active=True, is_active=True)

# @api_view(['GET'])
# def user_city_by_lat_long(request):
#     """
#     """
#     if request.method == 'GET':
#         snippets = Snippet.objects.all()
#         serializer = SnippetSerializer(snippets, many=True)
#         return Response(serializer.data)

class BrandSerializer2(serializers.ModelSerializer):
    """
    serialier for Brand
    """

    class Meta:
        model = Brand
        fields = ('url', 'title', 'description', 'image',)

class VendorSerializer2(serializers.ModelSerializer):
    """
    serialier for vendor
    """

    brands = BrandSerializer2(many=True)

    class Meta:
        model = Vendor
        fields = ('url', 'slug', 'title', 'description',
                  'punch_line', 'logo', 'brands')

class VendorSerializer3(serializers.HyperlinkedModelSerializer):
    """
    serializer for vendor detail
    """

    class Meta:
        model = Vendor
        fields = ("url",
                  "id",
                  # "created",
                  # "modified",
                  "title",
                  "description",
                  "slug",
                  "year_established",
                  "no_of_employees",
                  "logo",
                  "punch_line",
                  "addressline1",
                  "addressline2",
                  "zipcode",
                  "phone_number",
                  "fax",
                  "email",
                  "contact_person",
                  "contact_person_email",
                  "contact_person_phone",
                  "exact_business_name",
                  "pan_number",
                  "tin",
                  "tan",
                  "cst",
                  "drug_license_number",
                  "drug_license_date",
                  # "bank_account_name" ,
                  # "bank_account_no" ,
                  # "bank_ifsc_code" ,
                  # "do_you_sell_online" ,
                  # "no_of_outlets" ,
                  # "product_categories_interested_in" ,
                  # "website" ,
                  "status",
                  # "company_type" ,
                  "state",
                  "city",
                  "locations",
                  )
        # fields = '__all__'
        # fields = ('id', 'title', 'code', 'linenos', 'language', 'style')

class VendorInfoSerializer1(serializers.HyperlinkedModelSerializer):
    """
    serializer for vendor detail
    """

    class Meta:
        model = Vendor
        fields = ("url",
                  "id",
                  # "created",
                  # "modified",
                  "title",
                  "description",
                  "slug",
                  # "year_established",
                  # "no_of_employees" ,
                  "logo",
                  "punch_line",
                  "addressline1",
                  "addressline2",
                  "zipcode",
                  "phone_number",
                  # "fax",
                  # "email",
                  # "contact_person",
                  # "contact_person_email",
                  # "contact_person_phone",
                  # "exact_business_name",
                  # "pan_number",
                  # "tin",
                  # "tan",
                  # "cst",
                  # "drug_license_number",
                  # "drug_license_date",
                  # "bank_account_name" ,
                  # "bank_account_no" ,
                  # "bank_ifsc_code" ,
                  # "do_you_sell_online" ,
                  # "no_of_outlets" ,
                  # "product_categories_interested_in" ,
                  # "website" ,
                  # "status",
                  # "company_type" ,
                  "state",
                  "city",
                  "locations",
                  )
        # fields = '__all__'
        # fields = ('id', 'title', 'code', 'linenos', 'language', 'style')

# class RetrieveVendorView(DefaultsMixin, generics.RetrieveAPIView):
#     """
#     get vendor detail
#     """
#     queryset = Vendor.objects.filter(status='approved')
#     serializer_class = VendorSerializer3

class RetrieveVendorView(generics.ListAPIView):
    serializer_class = VendorSerializer3
    # queryset = Vendor.objects.filter(status='approved')
    model = serializer_class.Meta.model
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]

    def get_queryset(self):
        pk = self.kwargs['pk']
        queryset = self.model.objects.filter(pk=pk, status='approved')
        return queryset

@api_view(['GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
def vendor_list_by_city(request, pk):
    """
    get list of vendors by city.
    if no vendors in city, get list of vendors for default fallback city - Bengaluru
    """

    try:
        city = City.objects.get(id=pk)

        preferred_vendors = []
        if city:
            preferred_vendors = Vendor.objects.filter(
                locations__id=city.id, status='approved')

            other_city_name = None
            if preferred_vendors.count() == 0:
                capital_city_qs = City.objects.filter(
                    state_id=city.state_id, is_capital=True)

                if capital_city_qs:
                    preferred_vendors = Vendor.objects.filter(
                        locations__id=capital_city_qs[0].id, status='approved')
                else:

                    preferred_vendors = Vendor.objects.filter(
                        locations__name=DEFAULT_FALLBACK_CITY, status='approved')

        serializer = VendorSerializer2(
            preferred_vendors, many=True, context={'request': request, })
        return Response(serializer.data)
    except Exception as e:
        import traceback; traceback.print_exc();
        logger.exception("unexpected error!")
        raise e

class AttributeOptionSerializer(serializers.ModelSerializer):
    """
    serializer for AttributeOption
    """

    class Meta:
        model = AttributeOption
        fields = ('title', 'description')

class ProductAttributeSerializer(serializers.ModelSerializer):
    """
    serializer for productAttribute
    """

    attribute_title = serializers.SerializerMethodField()

    # attribute = AttributeOptionSerializer()

    def get_attribute_title(self, obj):
        return obj.attribute.title

    class Meta:
        model = ProductAttribute
        fields = ('attribute_title', 'value')

class TaxclassSerializer(serializers.HyperlinkedModelSerializer):
    """
    serializer for taxclass
    """

    class Meta:
        model = Taxclass
        fields = ('url', 'title', 'tax_percent',)

class ProductSerializer(serializers.HyperlinkedModelSerializer):
    """
    serializer for product
    """
    # variants = RecursiveField(many=True , required=False, allow_null=True)

    # tax_class = TaxclassSerializer()

    intra_state_taxes = TaxclassSerializer(many=True)
    inter_state_taxes = TaxclassSerializer(many=True)

    attributes = serializers.SerializerMethodField()
    # attributes = ProductAttributeSerializer(many=True)

    product_categories = serializers.SerializerMethodField()

    hsn_code = serializers.SerializerMethodField()

    def get_attributes(self, obj):

        attributes = obj.attributes.filter(
            attribute__show_in_right_nav=False).select_related('attribute')
        serializer = ProductAttributeSerializer(
            attributes, many=True, context=self.context)

        return serializer.data

    def get_product_categories(self, obj):

        prd_cats = obj.product_categories.all().select_related('category')

        cats = [prd_cat.category for prd_cat in prd_cats]

        serializer = CategoryInfoSerializer(
            cats, many=True, context=self.context)

        return serializer.data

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
            # 'sku',
            # 'is_active',
            # 'is_bestseller',
            # 'is_featured',
            # 'quantity',
            'detail_description',
            # 'meta_keywords',
            # 'meta_description',
            'image',
            'image2',
            'image3',
            'image4',
            'image_thumbnail',
            'image_thumbnail2',
            'image_thumbnail3',
            'image_thumbnail4',
            'image_caption',
            'weight_in_grams',
            # 'tax_class',

            'hsn_code',

            'intra_state_taxes',
            'inter_state_taxes',

            'technical_sheet_filepath',
            'brochure_url',
            'directions_for_use_url',

            # 'stock_alert_threshold_qty',
            'is_base_product',
            'is_a_product_variant',
            'base_product',

            # 'variants',

            'attributes',

            'product_categories',
        )

class ProductInfoSerializer(serializers.HyperlinkedModelSerializer):
    """
    serializer for product
    """
    tax_class = TaxclassSerializer()

    # variants = RecursiveField(many=True , required=False, allow_null=True)
    class Meta:
        model = Product
        fields = (
            'title',
            'manufacturer',
            'brand',
            'sku',
            'is_active',
            # 'is_bestseller',
            # 'is_featured',
            # 'quantity',
            # 'detail_description',
            # 'meta_keywords',
            # 'meta_description',
            'image',
            'image2',
            'image3',
            'image4',
            'image_thumbnail',
            'image_thumbnail2',
            'image_thumbnail3',
            'image_thumbnail4',
            'image_caption',
            'weight_in_grams',
            'tax_class',
            # 'technical_sheet_filepath',
            # 'brochure_url',
            # 'directions_for_use_url',
            # 'stock_alert_threshold_qty',
            'is_base_product',
            'is_a_product_variant',
            # 'base_product',
        )

class SubCategorySerializer(serializers.ModelSerializer):
    """
    serializer for category
    """

    # url = serializers.HyperlinkedRelatedField(read_only=True, view_name='landing_page_category_catalog')

    # children = serializers.ListField(child=RecursiveField())
    # parent = RecursiveField()
    # children = RecursiveField(required=False, allow_null=True, many=True)

    # children = CategorySerializer(many=True)
    permission_classes = [permissions.IsAuthenticated, ]

    class Meta:
        model = Category
        fields = (

            'url',
            'id',
            'children',
            # 'created',
            # 'modified',
            'name',
            'slug',
            'description',
            'is_active',
            # 'meta_keywords',
            # 'meta_description',
            # 'commission_percent',
            'show_in_main_menu',
            'menu_order',
            'show_in_faceted_nav',
            'image',
            # 'lft',
            # 'rght',
            # 'tree_id',
            # 'level',
            # 'parent',
        )

class CategorySerializer(serializers.ModelSerializer):
    """
    serializer for category
    """

    # url = serializers.HyperlinkedRelatedField(read_only=True, view_name='landing_page_category_catalog')

    # children = serializers.ListField(child=RecursiveField())
    # parent = RecursiveField()
    # children = RecursiveField(required=False, allow_null=True, many=True)

    children = SubCategorySerializer(many=True)
    permission_classes = [permissions.IsAuthenticated, ]

    class Meta:
        model = Category
        fields = (

            'id',
            'children',
            # 'created',
            # 'modified',
            'name',
            'slug',
            'description',
            'is_active',
            # 'meta_keywords',
            # 'meta_description',
            # 'commission_percent',
            'show_in_main_menu',
            'menu_order',
            'show_in_faceted_nav',
            'image',
            # 'lft',
            # 'rght',
            # 'tree_id',
            # 'level',
            # 'parent',
        )

class CategorySummarySerializer(serializers.ModelSerializer):
    """
    serializer for category summary
    """

    # children = serializers.ListField(child=RecursiveField())
    # parent = RecursiveField()
    # children = RecursiveField(required=False, allow_null=True, many=True)

    class Meta:
        model = CategorySummary
        fields = ('category_slug', 'product_count',)

class BrandSerializer(serializers.HyperlinkedModelSerializer):
    """
    serializer for brand
    """
    # categories = CategorySerializer(many=True)
    permission_classes = [permissions.IsAuthenticated, ]

    # url = serializers.HyperlinkedIdentityField(read_only=True, view_name='landing_page_brand_catalog')
    class Meta:
        model = Brand
        exclude = ('categories',)

class ProductReviewSummarySerializer(serializers.ModelSerializer):
    """
    serializer for ProductReviewSummary
    """

    class Meta:
        model = ProductReviewSummary
        fields = (
            'rating',
            'number_of_users',
        )

class ProductReviewSerializer(serializers.ModelSerializer):
    """
    serializer for ProductReview
    """

    class Meta:
        model = ProductReview
        fields = (

            'title',
            'created',
            'rating',
            'is_approved',
            'content',
        )
    def to_representation(self, instance):
      representation = super(ProductReviewSerializer, self).to_representation(instance)
      representation['created'] = instance.created.strftime("%b.%d,%Y, %H:%M %p")
      return representation

class VendorProductSerializer(serializers.HyperlinkedModelSerializer):
    """
    serializer for vendor product
    """
    product = ProductSerializer()

    # vendor_title = serializers.RelatedField(source='vendor' ,read_only=True)
    vendor_title = serializers.SerializerMethodField()

    # vendor = VendorSerializer()

    is_product_in_stock = serializers.SerializerMethodField()

    review_summary = ProductReviewSummarySerializer(many=True)
    # reviews = ProductReviewSerializer(many=True)

    product_reviews = serializers.SerializerMethodField()

    variants = serializers.SerializerMethodField()
    price_excl_tax = serializers.SerializerMethodField()

    def get_variants(self, obj):

        variant_products = None
        # variant_attributes_dict = {}
        variants = None
        # variant_attributes = None
        # variant_prod_ids = None
        # variants_stocksummary = None
        # variants_stocksummary_dict = {}

        # product_variation_attributes = None
        # product_variation_attributes_dict = None

        # fetch product variants
        if obj.product.is_base_product:
            variant_products = []

            variants = VendorProduct.objects.select_related('product').prefetch_related(
                'vendor').filter(product__base_product=obj.product,
                                 vendor=obj.vendor, product__is_active=True, is_active=True)

            # price incl of tax setup chagnes ***********
            if variants:
                prod_tax_dict = collections.defaultdict(list)
                p_ids = [vp.product_id for vp in variants]

                intra_state_taxes = IntraStateTax.objects.filter(
                    product_id__in=p_ids).select_related('tax_class')
                # inter_state_taxes =InterStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')

                for t in intra_state_taxes:
                    prod_tax_dict[t.product_id].append(t.tax_class)

                for vp in variants:
                    vp.set_tax_classes(prod_tax_dict.get(vp.product_id, []))

            serializer = VendorProductSerializer(
                variants, many=True, context=self.context)
            return serializer.data
        else:
            variants = []

        return variants

        # variant_prod_ids = [variant.product_id for variant in variants]
        # variant_attributes = ProductAttribute.objects.select_related('attribute').filter(
        #     product_id__in=variant_prod_ids).order_by('attribute__title')
        # variants_stocksummary = ProductStockSummary.objects.filter(
        #     vendor_product__in=variants)
        # product_variation_attributes = ProductVariationAttribute.objects.select_related(
        #     'attribute').filter(product=vendor_product.product).order_by('attribute__title')

        # product_variation_attributes_dict = collections.OrderedDict(
        #     [(attr.attribute.title, attr) for attr in product_variation_attributes])

        # if not product_variation_attributes_dict:
        #     product_variation_attributes_dict = {}

        # attrs = None
        # for attr in variant_attributes:
        #     if attr.attribute.title in product_variation_attributes_dict:
        #         if attr.product_id in variant_attributes_dict:
        #             attrs = variant_attributes_dict[attr.product_id]
        #             attrs.append( (attr.attribute.title, attr) )
        #         else:
        #             attrs = []
        #             attrs.append( (attr.attribute.title, attr ))
        #             variant_attributes_dict[attr.product_id] = attrs

        # # take care  of missing attributes for some of variants******
        # tuple_found=False
        # new_attr_list=[]
        # attr_tuple=None
        # for prod_id, attr_list in variant_attributes_dict.items():

        #     new_attr_list=[]
        #     for k,v in product_variation_attributes_dict.items():
        #         tuple_found=False
        #         attr_tuple=(k,None)
        #         for attr_title,attr in attr_list:
        #             if k == attr_title:
        #                 tuple_found=True
        #                 attr_tuple = (attr_title,attr)

        #         new_attr_list.append(attr_tuple)

        #     variant_attributes_dict[prod_id] = new_attr_list
        # # ************************************************

        # for stock in variants_stocksummary:

        #     if stock.vendor_product_id in variants_stocksummary_dict:
        #         pass
        #     else:
        #         variants_stocksummary_dict[stock.vendor_product_id] = stock

        # # import pdb; pdb.set_trace()
        # attrs = None
        # stock = None
        # prod_variant_form = None
        # for variant in variants:
        #     attrs = None
        #     if variant.product_id in variant_attributes_dict:
        #         attrs = variant_attributes_dict[variant.product_id]

        #     stock = None
        #     if variant.id in variants_stocksummary_dict:
        #         stock = variants_stocksummary_dict[variant.id]

        #     # #print stock
        #     prod_variant_form = ProductAddToCartForm(
        #          label_suffix=':', prefix="%s-%s" % (variant.vendor_id, variant.product.slug))
        #     prod_variant_form.fields['product_slug'].widget.attrs[
        #         'value'] = variant.product.slug
        #     prod_variant_form.fields['vendor_id'].widget.attrs[
        #         'value'] = variant.vendor_id

        #     variant_products.append(VariantProduct(
        #         variant, attrs, stock, prod_variant_form))

    def get_product_reviews(self, obj):
        queryset = obj.reviews.filter(is_approved=True)
        # if 'request' in self.context:
        #     queryset = queryset.filter(author=self.context['request'].user)
        serializer = ProductReviewSerializer(
            queryset, many=True, context=self.context)
        return serializer.data

    def get_is_product_in_stock(self, obj):
        qs = obj.stock_summary.all()
        if qs:
            return qs[0].quantity > 0

        return False

    def get_price_excl_tax(self, obj):

        # tax setup *****
        intra_state_taxes = IntraStateTax.objects.filter(
            product_id=obj.product_id).select_related('tax_class')
        # inter_state_taxes =InterStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')

        tax_classes = []
        if intra_state_taxes:
            tax_classes = [t.tax_class for t in intra_state_taxes]

        obj.set_tax_classes(tax_classes)

        return obj.get_price_excl_tax()

    # def get_product_average_rating(self, obj):
    #     qs = obj.review_summary.all()
    #     if qs:

    #         return "This Product has an average rating of %s "   %  ()

    #     return "Product not yet rated."

    def get_vendor_title(self, obj):
        return obj.vendor.title

    # def __init__(self, *args, **kwargs):
    #     super(VendorProductSerializer, self).__init__(*args, **kwargs)
    #     self.fields['reviews'].queryset = ProductReview.objects.filter(is_approved=True)

    class Meta:
        model = VendorProduct
        fields = ('url', 'vendor', 'vendor_title', 'product',
                  'price_excl_tax', 'price_incl_tax', 'discount_percent', '', 'sku',
                  'is_product_in_stock', 'review_summary', 'product_reviews', 'variants',)

class VendorProductInfoSerializer(serializers.HyperlinkedModelSerializer):
    """
    serializer for vendor product
    """
    # vendor_title = serializers.SerializerMethodField()

    product = ProductInfoSerializer()
    is_product_in_stock = serializers.SerializerMethodField()
    price_excl_tax = serializers.SerializerMethodField()
    discounted_price_incl_tax = serializers.SerializerMethodField()

    def get_is_product_in_stock(self, obj):
        stock = self.context.get('stock', None)
        if stock:

            if obj.id in stock:
                return stock.get(obj.id, 0) > 0

        return False

    def get_price_excl_tax(self, obj):

        # tax setup *****
        intra_state_taxes = IntraStateTax.objects.filter(
            product_id=obj.product_id).select_related('tax_class')
        # inter_state_taxes =InterStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')

        tax_classes = []
        if intra_state_taxes:
            tax_classes = [t.tax_class for t in intra_state_taxes]

        obj.set_tax_classes(tax_classes)

        return obj.get_price_excl_tax()

    def get_discounted_price_incl_tax(self, obj):
        return obj.get_discounted_price_incl_tax()

    # def get_vendor_title(self, obj):
    #     return obj.vendor.title

    class Meta:
        model = VendorProduct
        fields = ('url', 'vendor', 'product',
                  'price_excl_tax', 'discount_percent', 'sku', 'is_product_in_stock', 'price_incl_tax',
                  'discounted_price_incl_tax',)

# class RetrieveVendorProductView(DefaultsMixin, generics.RetrieveAPIView):
#     """
#     get vendor product detail
#     """
#     queryset = VendorProduct.objects.all()
#     serializer_class = VendorProductSerializer
#     permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]
#     lookup_fields = ['vendor','product','is_active','price_excl_tax','price_incl_tax','discount_percent','updated_by','visible']

# class RetrieveVendorProductView(generics.ListAPIView):
#     serializer_class = VendorProductSerializer
#     model = serializer_class.Meta.model
#     permission_classes = [permissions.IsAuthenticated,permissions.IsAdminUser ]

#     def get_queryset(self):
#         pk = self.kwargs['pk']
#         queryset = self.model.objects.filter(pk=pk)
#         return queryset

# def get_vendor_product(request, pk):

#     product_review_summary = None
#     product_rating = None
#     try:
#         product_review_summary = ProductReviewSummary.objects.get(
#             vendor_product=vendor_product)

#         # rating starts from 0-9
#         # minus 1 is for correcting this
#         product_rating = round(product_review_summary.rating * 2) /2
#     except Exception as e:
#         pass

#     product_reviews = ProductReview.approved.filter(
#         vendor_product=vendor_product, is_approved=True).order_by('-created')

#     return Response()

class RetrieveProductView(DefaultsMixin, generics.RetrieveAPIView):
    """
    get product detail
    """
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [permissions.IsAuthenticated, ]

# class RetrieveCategoryView(DefaultsMixin, generics.RetrieveAPIView):
#     """
#     get category detail
#     """
#     queryset = Category.objects.all()
#     serializer_class = CategorySerializer
#     permission_classes = [permissions.IsAuthenticated, ]

class RetrieveCategoryView(generics.ListAPIView):
    serializer_class = CategorySerializer
    model = serializer_class.Meta.model
    paginate_by = 100
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        pk = self.kwargs['pk']
        queryset = self.model.objects.filter(pk=pk)
        return queryset.order_by('created')

class RetrieveTaxclassView(DefaultsMixin, generics.RetrieveAPIView):
    """
    get taxclass detail
    """
    queryset = Taxclass.objects.all()
    serializer_class = TaxclassSerializer
    permission_classes = [permissions.IsAuthenticated, ]

class RetrieveBrandView(generics.RetrieveAPIView):
    """
    get brand detail
    """

    queryset = Brand.objects.all()
    serializer_class = BrandSerializer
    permission_classes = [permissions.IsAuthenticated, ]

# class RetrieveBrandView(generics.ListAPIView):
#     serializer_class = BrandSerializer
#     model = serializer_class.Meta.model
#     paginate_by = 100
#     permission_classes = [permissions.IsAuthenticated, ]

#     def get_queryset(self):
#         pk = self.kwargs['pk']
#         queryset = self.model.objects.filter(pk=pk)
#         return queryset.order_by('created')

@api_view(['GET'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def vendor_catalog(request, pk):
    """
    get vendor catalog - paginated
    """

    if pk is None:
        raise AttributeError("No Vendor specified in url !")

    vendor = None
    vendor = get_object_or_404(
        Vendor, pk=pk, status=Vendor.VENDOR_STATUSES.approved)
    # try:

    #     vendor = Vendor.objects.get(pk=pk, status=Vendor.VENDOR_STATUSES.approved)
    # except ObjectDoesNotExist:
    #     raise VendorNotActivatedError(vendor_slug)

    # print pk

    vps_qs = VendorProduct.objects.prefetch_related(
        'vendor').select_related('product').filter(vendor__id=vendor.id,
                                                   product__is_active=True,
                                                   is_active=True)  # .exclude( product__base_product__isnull=True)
    # vps_qs = vps_qs.filter(product_id__in=product_ids)

    # context={'request': request}
    paginator = PageNumberPagination()
    # shd be configured in settings.py
    paginator.page_size = 10
    result_page = paginator.paginate_queryset(vps_qs, request)

    serializer = VendorProductInfoSerializer(
        result_page, context={'request': request, }, many=True)

    return paginator.get_paginated_response(serializer.data)

    # return Response(serializer.data)

#   search_text=None
#   action_type=None
#   post_dict = None

#   q=None
#   # catalog_helper.get_vendor_products(vendor_slug, category_slug, brand_slug, search_text, action_type, post_dict)

#   action_type=None
#   search_text = None
#   category_slug=None
#   brand_slug=None
#   page_no=None

#   if request.method == 'GET':
# action_type = "init"
# if category_slug:
#     action_type = "category_nav"

# all_filters_dict, search_cat_summary_dict, \
#     search_prod_attr_summary_dict, right_nav_summary_dict  ,\
#     vps, vendor_product_review_dict, page,paginator, page_obj , category_tuple= \
#     catalog_helper.get_vendor_products(request, vendor.slug, category_slug, brand_slug, search_text, action_type, page_no)

# response_dict = {
#   # "all_filters_dict": all_filters_dict,
#   # "search_cat_summary_dict": search_cat_summary_dict ,
#   # "search_prod_attr_summary_dict": search_prod_attr_summary_dict,
#   # "right_nav_summary_dict": right_nav_summary_dict ,
#   "vps": vps,
#   # "vendor_product_review_dict": vendor_product_review_dict ,
#   # "page": page ,
#   # "paginator": paginator ,
#   # "page_obj": page_obj ,
#   # "category_tuple": category_tuple,
#   }

# # context={'request': request}
# # paginator = PageNumberPagination()
# # paginator.page_size = 10
# # # person_objects = Person.objects.all()
# # result_page = paginator.paginate_queryset(vps_qs, request)
# # serializer = PersonSerializer(result_page, many=True)
# # return paginator.get_paginated_response(serializer.data)

# print response_dict

# return Response(response_dict)

class CategoryInfo2(object):
    """docstring for CategoryInfo2"""

    def __init__(self, url, cat_id, children, name, slug, description, is_active, show_in_main_menu, menu_order,
                 show_in_faceted_nav, image,vendor_slug=None,name_with_vendor=None):
        super(CategoryInfo2, self).__init__()
        self.url = url
        self.id = cat_id
        self.children = children
        self.name = name
        self.slug = slug
        self.description = description
        self.is_active = is_active
        self.show_in_main_menu = show_in_main_menu
        self.menu_order = menu_order
        self.show_in_faceted_nav = show_in_faceted_nav
        self.image = image
        self.vendor_slug = vendor_slug
        self.name_with_vendor = name_with_vendor

class RecursiveField(serializers.Serializer):

    def to_representation(self, value):
        serializer = self.parent.parent.__class__(value, context=self.context)
        return serializer.data

class CategoryInfo2Serializer(serializers.Serializer):
    """docstring for CategoryInfo2Serializer"""
    url = serializers.URLField()
    id = serializers.IntegerField()
    name = serializers.CharField()
    slug = serializers.CharField()
    children = RecursiveField(many=True)
    description = serializers.CharField()
    is_active = serializers.BooleanField()
    show_in_main_menu = serializers.BooleanField()
    menu_order = serializers.IntegerField()
    show_in_faceted_nav = serializers.BooleanField()
    image = serializers.CharField()

class BrandInfo2(object):
    """docstring for BrandInfo2"""

    def __init__(self, url, created, modified, title, description, slug, image, categories):
        super(BrandInfo2, self).__init__()
        self.url = url
        self.created = created
        self.modified = modified
        self.title = title
        self.description = description
        self.slug = slug
        self.image = image
        self.categories = categories

class BrandInfo2Serializer(serializers.Serializer):
    """
    serializer for brand
    """

    # url = serializers.HyperlinkedIdentityField(read_only=True, view_name='landing_page_brand_catalog')
    url = serializers.URLField()
    created = serializers.DateTimeField()
    modified = serializers.DateTimeField()
    title = serializers.CharField()
    description = serializers.CharField()
    slug = serializers.CharField()
    image = serializers.CharField()
    categories = CategoryInfo2Serializer(many=True)

def build_cat_tree(parent_id, cat_qs, cat_dict, cat_summs_qs_dict):
    cat_tree = []
    product_count = 0
    # child_cat_tree=[]
    # for cat in cat_qs:
    #   if cat.parent_id== parent_id:

    if parent_id in cat_dict:
        children = cat_dict[parent_id]

        # child_cat_tree=[]
        child_prod_count = 0
        for child in children:

            child_tree, child_prod_count = build_cat_tree(
                child.id, cat_qs, cat_dict, cat_summs_qs_dict)
            if child.slug in cat_summs_qs_dict:
                child_prod_count += cat_summs_qs_dict[child.slug]

                cat_summs_qs_dict[child.slug] = child_prod_count

            product_count += child_prod_count
            cat_tree.append((child, child_tree))

    # cat_tree.append((cat, child_cat_tree))
    # print "product_count", cat_tree, product_count
    return (cat_tree, product_count)

def build_cat_tree_list(cat_tree, cat_tree_list, indent, cat_summs_qs_dict):
    product_count = 0
    for cat, children in cat_tree:
        product_count = 0
        if cat.slug in cat_summs_qs_dict:
            product_count = cat_summs_qs_dict[cat.slug]

        cat_tree_list.append((cat, indent, product_count))
        build_cat_tree_list(children, cat_tree_list, "%s-" %
                            indent, cat_summs_qs_dict)

def build_partial_cat_tree(cat_tree_list, partial_cat_tree_dict, indent):
    max_tree_depth = 0
    for cat in cat_tree_list:
        if len(cat[1]) > max_tree_depth:
            max_tree_depth = len(cat[1])

    # print "max_tree_depth", max_tree_depth

    indent = ""
    for count in range(max_tree_depth):
        indent += '-'
        part_cat_list = []
        for cat in cat_tree_list:
            if cat[1] == indent:
                # if len(part_cat_list) > 0:
                #   build_partial_cat_tree(part_cat_list, partial_cat_tree_dict, "%s-" % indent )

                part_cat_list = []
                partial_cat_tree_dict[cat[0].slug] = part_cat_list

            if len(cat[1]) >= len(indent):
                part_cat_list.append(cat)

    # for k,v in partial_cat_tree_dict.items():
    #   print k,v

    # part_cat_list=[]
    # for cat in cat_tree_list:
    #   if cat[1] == indent :
    #       if len(part_cat_list) > 0:
    #           build_partial_cat_tree(part_cat_list, partial_cat_tree_dict, "%s-" % indent )

    #       part_cat_list=[]
    #       partial_cat_tree_dict[cat[0].slug] = part_cat_list
    #   part_cat_list.append( cat )

def build_category_structures(cat_qs, cat_summs_qs_dict):
    # build category  dict by id********
    cat_dict_by_id = dict([(cat.id, cat) for cat in cat_qs])

    # build category parent dict by cat_slug**********
    cat_parent_dict = {}
    for cat in cat_qs:
        if cat.parent_id in cat_dict_by_id:
            cat_parent_dict[cat.slug] = (cat, cat_dict_by_id[cat.parent_id])
        else:
            # handle root catergories***
            cat_parent_dict[cat.slug] = (cat, None)

    # build category tree********
    cat_tree = []

    cat_children_dict = collections.defaultdict(list)
    children = []
    for cat in cat_qs:

        if cat.parent_id:
            cat_children_dict[cat.parent_id].append(cat)

        else:
            cat_children_dict["root"].append(cat)

    # cat_children_dict={}
    # children=[]
    # for cat in cat_qs:
    #     if cat.parent_id in cat_children_dict:
    #         children = cat_children_dict[cat.parent_id]
    #         children.append(cat)
    #     else:
    #         children=[]
    #         children.append(cat)
    #         cat_children_dict[cat.parent_id] = children

    # cat_plain_dict = dict([(cat.id, cat)   for cat in cat_qs  ])
    # print "cat_children_dict", cat_children_dict
    cat_tree, _ = build_cat_tree(
        "root", cat_qs, cat_children_dict, cat_summs_qs_dict)

    # print cat_tree

    # for k,v in cat_summs_qs_dict.items():
    #     print k,v

    # print cat_tree
    # build category tree as a list ***********
    cat_tree_list = []
    build_cat_tree_list(cat_tree, cat_tree_list, "-", cat_summs_qs_dict)

    # print "cat_tree_list",cat_tree_list
    # for cat in cat_tree_list:
    #   print cat

    # build dict of partial root category trees******
    #
    partial_cat_tree_dict = collections.OrderedDict()
    # for v in cat_tree_list:
    #   print v
    build_partial_cat_tree(cat_tree_list, partial_cat_tree_dict, "-")
    # for k,v in partial_cat_tree_dict.items():
    #   print k,v

    # print partial_cat_tree_dict
    # print "partial_cat_tree_dict"
    # for k,v in partial_cat_tree_dict.items():
    #   print k,v

    # for k,v in cat_dict_by_id.items():
    #   print k,v
    # for k,v in cat_parent_dict.items():
    #   print k,v

    # for v in cat_tree:
    #   print v
    # for v in cat_tree_list:
    #   print v

    category_tuple = (cat_dict_by_id, cat_parent_dict,
                      cat_tree, cat_tree_list, partial_cat_tree_dict)
    return category_tuple

def create_children2(children, request, brand_cat_product_count_dict, brand_slug, cat_summs_qs_dict):
    if not children:
        return []

    cs = []
    for cat, subcats in children:

        k = "%s$$%s" % (brand_slug, cat.slug)
        if k in brand_cat_product_count_dict and brand_cat_product_count_dict.get(k, None):
            cat_info2 = CategoryInfo2(request.build_absolute_uri(reverse('landing-page-category-catalog', args=[cat.id, ])), cat.id,
                                      create_children(
                                          subcats, request, cat_summs_qs_dict), cat.name, cat.slug,
                                      cat.description, cat.is_active, cat.show_in_main_menu, cat.menu_order,
                                      cat.show_in_faceted_nav, cat.image)
            cs.append(cat_info2)

    return cs

def create_children(children, request, cat_summs_qs_dict):
    if not children:
        return []

    cs = []
    for cat, subcats in children:

        prod_count = cat_summs_qs_dict.get(cat.slug, 0)
        if prod_count > 0:
            cat_info2 = CategoryInfo2(request.build_absolute_uri(reverse('landing-page-category-catalog', args=[cat.id, ])), cat.id,
                                      create_children(
                                          subcats, request, cat_summs_qs_dict), cat.name, cat.slug,
                                      cat.description, cat.is_active, cat.show_in_main_menu, cat.menu_order,
                                      cat.show_in_faceted_nav, cat.image)
            cs.append(cat_info2)

    return cs

class Stack:

    def __init__(self):
        self.stack = []

    def pop(self):
        if self.is_empty():
            return None
        else:
            return self.stack.pop()

    def push(self, val):
        return self.stack.append(val)

    def peek(self):
        if self.is_empty():
            return None
        else:
            return self.stack[-1]

    def size(self):
        return len(self.stack)

    def is_empty(self):
        return self.size() == 0

def build_cat_hier_internal(request, cats):
    s = Stack()

    cat = cats[0]
    root_obj = CategoryInfo2(request.build_absolute_uri(reverse('landing-page-category-catalog', args=[cat.id, ])), cat.id, [],
                             cat.name, cat.slug, cat.description, cat.is_active, cat.show_in_main_menu, cat.menu_order,
                             cat.show_in_faceted_nav, cat.image)

    s.push((cat, root_obj))

    cats = cats[1:]
    for c in cats:
        while True:
            c_curr, c_obj_curr = s.peek()
            if c.lft > c_curr.rght:
                s.pop()
            else:
                break

        cat_info3 = CategoryInfo2(request.build_absolute_uri(reverse('landing-page-category-catalog', args=[c.id, ])), c.id, [],
                                  c.name, c.slug, c.description, c.is_active, c.show_in_main_menu, c.menu_order,
                                  c.show_in_faceted_nav, c.image)

        c_obj_curr.children.append(cat_info3)
        s.push((c, cat_info3))

    return root_obj

def build_cat_hier(request, cat_family):
    cat_hier = []
    cats = []

    cat_split = []

    for p, c, n in previous_current_next(cat_family):
        # starting new root
        if c.lft == 1:
            if cats:
                cat_split.append(cats)
            cats = []

        cats.append(c)

        if not n:
            cat_split.append(cats)

    for cats in cat_split:
        cat_hier.append(build_cat_hier_internal(request, cats))

    return cat_hier

@api_view(['GET'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def vendor_menu(request, pk):
    """
    get vendor menu
        -- shop by category
        -- shop by brand

    """

    if pk is None:
        raise AttributeError("No Vendor specified in url !")

    vendor = None
    vendor = get_object_or_404(
        Vendor, pk=pk, status=Vendor.VENDOR_STATUSES.approved)

    # cat prod ids **********************
    summ_qs = CategorySummary.objects.filter(
        vendor=vendor, product_count__gt=0)
    cat_product_ids_dict = {}
    prod_ids = []
    for s in summ_qs:
        prod_ids = [int(prod_id)
                    for prod_id in s.product_ids.split(',') if prod_id]
        cat_product_ids_dict[s.category_slug] = set(prod_ids)

    # attr prod ids *****************
    attr_summ_qs = ProductAttributeSummary.objects.filter(attribute_slug='product_manufacturer', vendor=vendor,
                                                          product_count__gt=0)
    attr_product_ids_dict = {}
    prod_ids = []
    for s in attr_summ_qs:
        prod_ids = [int(prod_id)
                    for prod_id in s.product_ids.split(',') if prod_id]
        attr_product_ids_dict[s.attribute_value_slug] = set(prod_ids)

    category_slugs = [summ.category_slug for summ in summ_qs]

    cat_qs = Category.objects.filter(is_active=True, slug__in=category_slugs)

    cat_and_desc = Category.objects.get_queryset_descendants(cat_qs, True)

    cat_family = Category.objects.get_queryset_ancestors(cat_and_desc, True)

    # for c in cat_family:
    #     print '--' * c.level , c.slug , c.lft , c.rght

    cat_hier = build_cat_hier(request, cat_family)

    cat_serializer = CategoryInfo2Serializer(
        cat_hier, context={'request': request, }, many=True)

    summ_serializer = CategorySummarySerializer(
        summ_qs, context={'request': request, }, many=True)

    # shop by brand -- brand cat serialzer ****************************
    attr_summ_list = [
        s.attribute_value_slug for s in attr_summ_qs if s.attribute_value_slug]

    brand_qs = Brand.objects.filter(slug__in=attr_summ_list)

    brand_cats = []
    for brand in brand_qs:

        cat_and_desc = Category.objects.get_queryset_descendants(
            brand.categories.all(), True)

        cat_brand_match = []
        brand_prod_set = set()
        if brand.slug in attr_product_ids_dict:
            brand_prod_set = attr_product_ids_dict.get(brand.slug, set())

        for cat in cat_and_desc:
            if cat.slug in cat_product_ids_dict:
                cat_prod_set = cat_product_ids_dict.get(cat.slug, set())

                tmp_set = brand_prod_set & cat_prod_set

                if tmp_set:
                    cat_brand_match.append(cat)

        slugs = [cat.slug for cat in cat_brand_match]

        cat_and_desc_latest = Category.objects.get_queryset_descendants(
            Category.objects.filter(slug__in=slugs), True)
        cat_family = Category.objects.get_queryset_ancestors(
            cat_and_desc_latest, True)
        brand_cats.append((brand, cat_family))

        # print brand
        # for c in cat_family:
        #     print '--' * c.level , c.slug , c.lft , c.rght

    brand_infos = []
    for brand, cat_family in brand_cats:

        cat_hier = build_cat_hier(request, cat_family)

        if cat_hier:
            brand_info2 = BrandInfo2(request.build_absolute_uri(reverse('brand-detail', args=[brand.id, ])),
                                     brand.created, brand.modified, brand.title, brand.description, brand.slug,
                                     brand.image, cat_hier)

            brand_infos.append(brand_info2)

    brand_info2_serializer = BrandInfo2Serializer(
        brand_infos, context={'request': request, }, many=True)

    return Response({"shop_by_categories": cat_serializer.data,
                     "shop_by_brand": brand_info2_serializer.data,
                     "category_summary": summ_serializer.data})

@api_view(['GET'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def vendor_menu_shop_by_cat(request, pk):
    """
    get vendor menu
        -- shop by category
        -- shop by brand

    """

    if pk is None:
        raise AttributeError("No Vendor specified in url !")

    vendor = None
    vendor = get_object_or_404(
        Vendor, pk=pk, status=Vendor.VENDOR_STATUSES.approved)

    # cat_qs=Category.objects.filter(is_active=True)
    # # print "cat_qs",cat_qs

    # # build category  dict by id********

    # cat_summs_qs_dict = dict( CategorySummary.objects.filter(vendor__slug = vendor_slug).values_list('category_slug', 'product_count') )
    # category_tuple = build_category_structures(cat_qs, cat_summs_qs_dict)
    # cat_dict_by_id,cat_parent_dict,cat_tree,cat_tree_list, partial_cat_tree_dict = category_tuple

    category_qs = Category.objects.root_nodes()
    category_serializer = CategorySerializer(
        category_qs, context={'request': request, }, many=True)

    # brand_qs = Brand.objects.all()
    # brand_serializer = BrandSerializer(
    #     brand_qs, context={'request': request, }, many=True)

    summ_qs = CategorySummary.objects.filter(vendor=pk)
    summ_serializer = CategorySummarySerializer(
        summ_qs, context={'request': request, }, many=True)

    return Response({"shop_by_categories": category_serializer.data,
                     # "shop_by_brand": brand_serializer.data,
                     "category_summary": summ_serializer.data})

@api_view(['GET'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def vendor_menu_shop_by_brand(request, pk):
    """
    get vendor menu
        -- shop by category
        -- shop by brand

    """

    if pk is None:
        raise AttributeError("No Vendor specified in url !")

    vendor = None
    vendor = get_object_or_404(
        Vendor, pk=pk, status=Vendor.VENDOR_STATUSES.approved)

    # cat_qs=Category.objects.filter(is_active=True)
    # # print "cat_qs",cat_qs

    # # build category  dict by id********

    # cat_summs_qs_dict = dict( CategorySummary.objects.filter(vendor__slug = vendor_slug).values_list('category_slug', 'product_count') )
    # category_tuple = build_category_structures(cat_qs, cat_summs_qs_dict)
    # cat_dict_by_id,cat_parent_dict,cat_tree,cat_tree_list, partial_cat_tree_dict = category_tuple

    # category_qs = Category.objects.root_nodes()
    # category_serializer = CategorySerializer(
    #     category_qs, context={'request': request, }, many=True)

    brand_qs = Brand.objects.all()
    brand_serializer = BrandSerializer(
        brand_qs, context={'request': request, }, many=True)

    summ_qs = CategorySummary.objects.filter(vendor=pk)
    summ_serializer = CategorySummarySerializer(
        summ_qs, context={'request': request, }, many=True)

    return Response({  # "shop_by_categories":  category_serializer.data,
        "shop_by_brand": brand_serializer.data,
        "category_summary": summ_serializer.data})

@api_view(['GET'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def landing_page_menu(request):
    """
    get landing page menu
        -- shop by category
        -- shop by brand
    """

    # cat prod ids **********************
    summ_qs = CategorySummary.objects.filter(product_count__gt=0)
    cat_product_ids_dict = {}
    prod_ids = []
    for s in summ_qs:
        prod_ids = [int(prod_id)
                    for prod_id in s.product_ids.split(',') if prod_id]
        cat_product_ids_dict[s.category_slug] = set(prod_ids)

    # attr prod ids *****************
    attr_summ_qs = ProductAttributeSummary.objects.filter(
        attribute_slug='product_manufacturer', product_count__gt=0)
    attr_product_ids_dict = {}
    prod_ids = []
    for s in attr_summ_qs:
        prod_ids = [int(prod_id)
                    for prod_id in s.product_ids.split(',') if prod_id]
        attr_product_ids_dict[s.attribute_value_slug] = set(prod_ids)

    category_slugs = [summ.category_slug for summ in summ_qs]

    cat_qs = Category.objects.filter(is_active=True, slug__in=category_slugs)

    cat_and_desc = Category.objects.get_queryset_descendants(cat_qs, True)

    cat_family = Category.objects.get_queryset_ancestors(cat_and_desc, True)

    # for c in cat_family:
    #     print '--' * c.level , c.slug , c.lft , c.rght

    cat_hier = build_cat_hier(request, cat_family)

    cat_serializer = CategoryInfo2Serializer(
        cat_hier, context={'request': request, }, many=True)

    summ_serializer = CategorySummarySerializer(
        summ_qs, context={'request': request, }, many=True)

    # shop by brand -- brand cat serialzer ****************************
    attr_summ_list = [
        s.attribute_value_slug for s in attr_summ_qs if s.attribute_value_slug]

    brand_qs = Brand.objects.filter(slug__in=attr_summ_list)

    brand_cats = []
    for brand in brand_qs:

        cat_and_desc = Category.objects.get_queryset_descendants(
            brand.categories.all(), True)

        cat_brand_match = []
        brand_prod_set = set()
        if brand.slug in attr_product_ids_dict:
            brand_prod_set = attr_product_ids_dict.get(brand.slug, set())

        for cat in cat_and_desc:
            if cat.slug in cat_product_ids_dict:
                cat_prod_set = cat_product_ids_dict.get(cat.slug, set())

                tmp_set = brand_prod_set & cat_prod_set

                if tmp_set:
                    cat_brand_match.append(cat)

        slugs = [cat.slug for cat in cat_brand_match]

        cat_and_desc_latest = Category.objects.get_queryset_descendants(
            Category.objects.filter(slug__in=slugs), True)
        cat_family = Category.objects.get_queryset_ancestors(
            cat_and_desc_latest, True)
        brand_cats.append((brand, cat_family))

        # print brand
        # for c in cat_family:
        #     print '--' * c.level , c.slug , c.lft , c.rght

    brand_infos = []
    for brand, cat_family in brand_cats:

        cat_hier = build_cat_hier(request, cat_family)

        if cat_hier:
            brand_info2 = BrandInfo2(request.build_absolute_uri(reverse('brand-detail', args=[brand.id, ])),
                                     brand.created, brand.modified, brand.title, brand.description, brand.slug,
                                     brand.image, cat_hier)

            brand_infos.append(brand_info2)

    brand_info2_serializer = BrandInfo2Serializer(
        brand_infos, context={'request': request, }, many=True)

    return Response({"shop_by_categories": cat_serializer.data,
                     "shop_by_brand": brand_info2_serializer.data,
                     "category_summary": summ_serializer.data})

class RangeItemSerializer(serializers.ModelSerializer):
    """
    serializer for range item
    """
    vendor_product = VendorProductInfoSerializer()

    class Meta:
        model = RangeItem
        fields = ('range', 'vendor_product',)

class RangeSerializer(serializers.ModelSerializer):
    """
    serializer for range
    """

    products = RangeItemSerializer(many=True)

    class Meta:
        model = Range
        fields = ('id', 'title', 'description', 'products')

class CategoryRangeItemSerializer(serializers.ModelSerializer):
    """
    serializer for cateory range item
    """
    category = serializers.HyperlinkedRelatedField(
        read_only=True, view_name='landing-page-category-catalog')

    # category = CategorySerializer()

    class Meta:
        model = CategoryRangeItem
        fields = ('category_range', 'category',)

class CategoryRangeSerializer(serializers.ModelSerializer):
    """
    serializer for category range
    """
    categories = CategoryRangeItemSerializer(many=True)

    class Meta:
        model = CategoryRange
        fields = ('id', 'title', 'description', 'categories')

class BrandInfoSerializer1(serializers.ModelSerializer):
    """
    serializer for brand range item
    """

    # brand = serializers.HyperlinkedRelatedField(
    #     read_only=True, view_name='brand-detail')

    class Meta:
        model = Brand
        fields = ('title', 'description', 'image')

class BrandRangeItemSerializer(serializers.ModelSerializer):
    """
    serializer for brand range item
    """
    # brand = serializers.HyperlinkedRelatedField(
    #     read_only=True, view_name='brand-detail')

    brand = BrandInfoSerializer1()

    class Meta:
        model = BrandRangeItem
        fields = ('brand_range', 'brand',)

class BrandRangeSerializer(serializers.ModelSerializer):
    """
    serializer for brand range
    """

    brands = BrandRangeItemSerializer(many=True)

    class Meta:
        model = BrandRange
        fields = ('id', 'title', 'description', 'brands')

class BannerSerializer(serializers.ModelSerializer):
    """
    serializer for banner
    """

    # banner_items = BannerItemSerializer(many=True)
    class Meta:
        model = Banner
        fields = ('id', 'title', 'time_interval_in_secs', 'show_in_app_only',)

class BannerItemSerializer(serializers.ModelSerializer):
    """
    serializer for banner item
    """

    category = serializers.SerializerMethodField()
    vendor = serializers.SerializerMethodField()
    brand = serializers.SerializerMethodField()
    banner_type = serializers.SerializerMethodField()

    def get_category(self, obj):
        return obj.banner.category_id

    def get_brand(self, obj):
        return obj.banner.brand_id

    def get_vendor(self, obj):
        return obj.banner.vendor_id

    def get_banner_type(self, obj):
        return obj.banner.banner_type

    banner = BannerSerializer()

    class Meta:
        model = BannerItem
        fields = ('banner', 'image', 'category',
                  'brand', 'vendor', 'banner_type',)
        # fields = ('banner',  'image',  'link', 'api_link' )

# vendor related ********************************************

class VendorCategoryRangeItemSerializer(serializers.ModelSerializer):
    """
    serializer for vendor category range item
    """
    category = serializers.HyperlinkedRelatedField(
        read_only=True, view_name='category-detail')

    class Meta:
        model = VendorCategoryRangeItem
        fields = ('category_range', 'category',)

class VendorCategoryRangeSerializer(serializers.ModelSerializer):
    """
    serializer for vendor category range
    """
    vendor = serializers.HyperlinkedRelatedField(
        read_only=True, view_name='vendor-detail')

    categories = VendorCategoryRangeItemSerializer(many=True)

    class Meta:
        model = VendorCategoryRange
        fields = ('id', 'title', 'description', 'vendor', 'categories')

class VendorBrandRangeItemSerializer(serializers.ModelSerializer):
    """
    serializer for vendor brand range item
    """
    brand = serializers.HyperlinkedRelatedField(
        read_only=True, view_name='brand-detail')

    class Meta:
        model = VendorBrandRangeItem
        fields = ('brand_range', 'brand',)

class VendorBrandRangeSerializer(serializers.ModelSerializer):
    """
    serializer for vendor brand range
    """
    vendor = serializers.HyperlinkedRelatedField(
        read_only=True, view_name='vendor-detail')

    brands = VendorBrandRangeItemSerializer(many=True)

    class Meta:
        model = VendorBrandRange
        fields = ('id', 'title', 'description', 'vendor', 'brands')

class VendorRangeItemSerializer(serializers.ModelSerializer):
    """
    serializer for vendor range item
    """
    vendor_product = VendorProductInfoSerializer()

    class Meta:
        model = VendorRangeItem
        fields = ('range', 'vendor_product',)

class VendorRangeSerializer(serializers.ModelSerializer):
    """
    serializer for vendor range
    """
    vendor = serializers.HyperlinkedRelatedField(
        read_only=True, view_name='vendor-detail')

    products = VendorRangeItemSerializer(many=True)

    class Meta:
        model = VendorRange
        fields = ('id', 'vendor', 'title', 'description', 'products')

class VendorBannerSerializer(serializers.ModelSerializer):
    """
    serializer for vendor banner
    """
    vendor = serializers.HyperlinkedRelatedField(
        read_only=True, view_name='vendor-detail')

    # banner_items = VendorBannerItemSerializer(many=True)

    class Meta:
        model = VendorBanner
        # fields = ('id', 'title', 'time_interval_in_secs', 'vendor', 'banner_items')
        fields = ('id', 'title', 'time_interval_in_secs',
                  'vendor', 'show_in_app_only',)

class VendorBannerItemSerializer(serializers.ModelSerializer):
    """
    serializer for vendor banner item
    """
    # banner = VendorBannerSerializer()
    # class Meta:
    #     model = VendorBannerItem
    #     fields = ('banner',  'image',  'link', 'api_link')

    category = serializers.SerializerMethodField()
    vendor = serializers.SerializerMethodField()
    brand = serializers.SerializerMethodField()
    banner_type = serializers.SerializerMethodField()

    def get_category(self, obj):
        return obj.banner.category_id

    def get_brand(self, obj):
        return obj.banner.brand_id

    def get_vendor(self, obj):
        return obj.banner.vendor_id

    def get_banner_type(self, obj):
        return obj.banner.banner_type

    banner = VendorBannerSerializer()

    class Meta:
        model = VendorBannerItem
        fields = ('banner', 'image', 'category',
                  'brand', 'vendor', 'banner_type',)

@api_view(['GET'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def vendor_profile(request, pk):
    """
    get vendor profile
        -- vendor
        -- product range
        -- category range
        -- brand range
        -- banners
    """

    if pk is None:
        raise AttributeError("No Vendor specified in url !")

    vendor = None
    vendor = get_object_or_404(
        Vendor, pk=pk, status=Vendor.VENDOR_STATUSES.approved)

    # cat_qs=Category.objects.filter(is_active=True)
    # # print "cat_qs",cat_qs

    # # build category  dict by id********

    # cat_summs_qs_dict = dict( CategorySummary.objects.filter(vendor__slug = vendor_slug).values_list('category_slug', 'product_count') )
    # category_tuple = build_category_structures(cat_qs, cat_summs_qs_dict)
    # cat_dict_by_id,cat_parent_dict,cat_tree,cat_tree_list, partial_cat_tree_dict = category_tuple

    # range_items = None
    # ranges = None
    # ranges = VendorRange.timeframed.filter(vendor_id=vendor.id, is_active=True)
    # if ranges:
    #     range_items = VendorRangeItem.objects.filter(range__in=ranges)

    banner_items = None
    banners = None
    banners = VendorBanner.timeframed.filter(
        vendor_id=vendor.id, show_in_app_only=True)
    if banners:
        banner_items = VendorBannerItem.objects.filter(banner__in=banners)

    # category_items = None
    # categorys = None
    # categorys = VendorCategoryRange.timeframed.filter(
    #     vendor_id=vendor.id, is_active=True)
    # if categorys:
    #     category_items = VendorCategoryRangeItem.objects.filter(category_range__in=categorys)\
    #         .select_related('category')

    # brand_items = None
    # brands = None
    # brands = VendorBrandRange.timeframed.filter(
    #     vendor_id=vendor.id, is_active=True)
    # if brands:
    #     brand_items = VendorBrandRangeItem.objects.filter(
    #         brand_range__in=brands)

    # qs=Category.objects.all()
    # serializer=CategorySerializer(qs,context={'request': request,} , many=True)

    vendor_serializer = VendorInfoSerializer1(
        vendor, context={'request': request, })
    # range_serializer = VendorRangeSerializer(
    #     ranges, context={'request': request, },  many=True)
    # range_item_serializer = VendorRangeItemSerializer(
    #     range_items, context={'request': request, },  many=True)

    # category_serializer = VendorCategoryRangeSerializer(
    #     categorys, context={'request': request, },  many=True)
    # category_item_serializer = VendorCategoryRangeItemSerializer(
    #     category_items, context={'request': request, },  many=True)

    # banner_serializer = VendorBannerSerializer(
    #     banners, context={'request': request, },  many=True)
    banner_item_serializer = VendorBannerItemSerializer(
        banner_items, context={'request': request, }, many=True)

    # brand_serializer = VendorBrandRangeSerializer(
    #     brands, context={'request': request, },  many=True)
    # brand_item_serializer = VendorBrandRangeItemSerializer(
    #     brand_items, context={'request': request, },  many=True)

    return Response({"vendor": vendor_serializer.data,
                     # "product_ranges": range_serializer.data, #"range_items": range_item_serializer.data,
                     # "category_ranges": category_serializer.data, #"category_items": category_item_serializer.data,
                     # "brand_ranges": brand_serializer.data, #"brand_items": brand_item_serializer.data,
                     # "banner_ranges": banner_serializer.data,
                     "banner_items": banner_item_serializer.data,

                     })

@api_view(['GET'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def landing_page(request):
    """
    get landing page data
        -- user preferred vendors
        -- other vendors

        -- product range
        -- category range
        -- brand range
        -- banners
    """

    # preferred vendors list ******************

    # cities = None
    preferred_vendors = None
    preferred_vendor_ids = []
    # city=None

    preferred_vendors_qs = None
    other_vendors = None

    # print request.user

    # user = request.user
    # user = User.objects.get(username='u1')

    # print request.user
    # print request.user.is_authenticated
    if request.user.is_authenticated and request.user.is_staff == False:
        # preferred_vendors = get_preferred_vendors(request)

        preferred_vendors_qs = UserPreferredVendor.objects.filter(
            user_profile__user=request.user, vendor__status='approved').select_related('vendor')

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

            user_profile = get_object_or_404(UserProfile, user=request.user)
            other_vendors = Vendor.objects.filter(
                Q(status='approved'), Q(locations__id=user_profile.city.id))

        # print preferred_vendors_qs
        # print other_vendors

        # fallback to default city ****
        if (not preferred_vendors_qs) and (not other_vendors):
            preferred_vendors = Vendor.objects.filter(
                locations__name__iexact=DEFAULT_FALLBACK_CITY, status='approved')

    else:
        # raise exception*******
        pass

    # # ranges ************
    # range_items = None
    # ranges = None
    # ranges = Range.timeframed.filter(is_active=True)
    # if ranges:
    #     range_items = RangeItem.objects.filter(range__in=ranges)

    banner_items = None
    banners = None
    banners = Banner.timeframed.filter(show_in_app_only=True)

    if banners:
        banner_items = BannerItem.objects.filter(
            banner__in=banners).select_related('banner')

    # category_items = None
    # categorys = None
    # categorys = CategoryRange.timeframed.filter(is_active=True)
    # # if categorys:
    # #     category_items = CategoryRangeItem.objects.filter(category_range__in=categorys)\
    # #         .select_related('category')

    # brand_items = None
    # brands = None
    # brands = BrandRange.timeframed.filter(is_active=True)
    # if brands:
    #     brand_items = BrandRangeItem.objects.filter(brand_range__in=brands)

    # qs=Category.objects.all()
    # serializer=CategorySerializer(qs,context={'request': request,} , many=True)

    # vendor_serializer= VendorSerializer3(vendor , context={'request': request,})
    # range_serializer = RangeSerializer(
    #     ranges, context={'request': request, },  many=True)
    # range_item_serializer = RangeItemSerializer(
    #     range_items, context={'request': request, },  many=True)

    # category_serializer = CategoryRangeSerializer(
    #     categorys, context={'request': request, },  many=True)
    # category_item_serializer = CategoryRangeItemSerializer(
    #     category_items, context={'request': request, },  many=True)

    # banner_serializer = BannerSerializer(
    #     banners, context={'request': request, },  many=True)
    banner_item_serializer = BannerItemSerializer(
        banner_items, context={'request': request, }, many=True)

    # brand_serializer = BrandRangeSerializer(
    #     brands, context={'request': request, },  many=True)
    # brand_item_serializer = BrandRangeItemSerializer(
    #     brand_items, context={'request': request, },  many=True)

    vendor_serializer = VendorSerializer2(
        preferred_vendors, context={'request': request, }, many=True)
    other_vendor_serializer = VendorSerializer2(
        other_vendors, context={'request': request, }, many=True)

    return Response({
        # "product_ranges": range_serializer.data, #"range_items": range_item_serializer.data,
        # "category_ranges": category_serializer.data, #"category_items": category_item_serializer.data,
        # "brand_ranges": brand_serializer.data, #"brand_items": brand_item_serializer.data,
        # "banner_ranges": banner_serializer.data,
        "banner_items": banner_item_serializer.data,
        "preferred_vendors": vendor_serializer.data,
        "other_vendors": other_vendor_serializer.data,

    })

@api_view(['GET'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def landing_page_catalog(request):
    """
    get landing page catalog - paginated
    """

    # if pk is None:
    #     raise AttributeError("No Vendor specified in url !")

    # vendor = None
    # vendor = get_object_or_404(
    #     Vendor, pk=pk, status=Vendor.VENDOR_STATUSES.approved)
    # try:

    #     vendor = Vendor.objects.get(pk=pk, status=Vendor.VENDOR_STATUSES.approved)
    # except ObjectDoesNotExist:
    #     raise VendorNotActivatedError(vendor_slug)

    # print pk
    # preferred_vendors = get_preferred_vendors(request)

    preferred_vendors_qs = UserPreferredVendor.objects.filter(
        user_profile__user=request.user, vendor__status='approved').select_related('vendor')

    vendor_ids = [v.id for v in preferred_vendors_qs]
    vps_qs = VendorProduct.objects.prefetch_related(
        'vendor').select_related('product').filter(vendor__id__in=vendor_ids,
                                                   product__is_active=True,
                                                   is_active=True)  # .exclude( product__base_product__isnull=True)
    # vps_qs = vps_qs.filter(product_id__in=product_ids)

    # context={'request': request}
    paginator = PageNumberPagination()
    # shd be configured in settings.py
    paginator.page_size = 10
    result_page = paginator.paginate_queryset(vps_qs, request)

    serializer = VendorProductInfoSerializer(
        result_page, context={'request': request, }, many=True)

    return paginator.get_paginated_response(serializer.data)

# @api_view(['GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
# def landing_page_category_catalog(request, pk):
#     """
#     get landing page category catalog - paginated
#     """

#     # print  pk
#     cat_qs = Category.objects.filter(is_active=True)
#     cat_summs_qs_dict = dict(
#         CategorySummary.objects.values_list('category_slug').annotate(prod_count=Sum('product_count')))

#     category_tuple = catalog_helper.build_category_structures(cat_qs, cat_summs_qs_dict)
#     cat_dict_by_id, cat_parent_dict, cat_tree, cat_tree_list, partial_cat_tree_dict = category_tuple

#     # print type(int(pk))
#     category = cat_dict_by_id.get(int(pk), None)

#     if not category:
#         # print "no category"
#         raise Http404
#         # raise exception, saying invalid category id
#     # print cat_dict_by_id
#     # print cat_parent_dict
#     # print cat_tree
#     # print cat_tree_list
#     # print partial_cat_tree_dict
#     # preferred_vendors = get_preferred_vendors(request)

#     preferred_vendors_qs = UserPreferredVendor.objects.filter(
#         user_profile__user=request.user, vendor__status='approved').select_related('vendor')
#     vendor_ids = [v.vendor.id for v in preferred_vendors_qs]

#     cat_list = partial_cat_tree_dict.get(category.slug, None)
#     cat_slugs = [cat.slug for cat, _, count in cat_list]

#     summ_qs = CategorySummary.objects.filter(category_slug__in=cat_slugs, vendor__in=vendor_ids)

#     cat_set = set()
#     browse_cat_set = set()
#     for summ in summ_qs:
#         product_ids = []
#         tmp_product_ids = []
#         tmp_product_ids.extend(summ.product_ids.split(","))
#         product_ids = [int(prod_id) for prod_id in tmp_product_ids if prod_id]

#         cat_set = set(product_ids)

#         browse_cat_set |= cat_set

#     prod_ids = list(browse_cat_set)

#     vps_qs = VendorProduct.objects.prefetch_related(
#         'vendor').select_related('product').filter(vendor__id__in=vendor_ids,
#                                                    product__is_active=True,
#                                                    is_active=True)  # .exclude( product__base_product__isnull=True)
#     vps_qs = vps_qs.filter(product_id__in=prod_ids)

#     # context={'request': request}
#     paginator = PageNumberPagination()
#     # shd be configured in settings.py
#     paginator.page_size = 10
#     result_page = paginator.paginate_queryset(vps_qs, request)

#     serializer = VendorProductInfoSerializer(
#         result_page, context={'request': request, }, many=True)

#     return paginator.get_paginated_response(serializer.data)

# @api_view(['GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
# def landing_page_brand_catalog(request, pk):
#     """
#     get landing page category catalog - paginated
#     """
#     # brands =Brand.objects.all()
#     # for b in brands:
#     #     print b.__dict__
#     # print brands
#     # print type(pk) , pk

#     brand = None
#     try:
#         brand = Brand.objects.get(id=int(pk))  # .select_related('categories')
#         # print brand.__dict__
#     except Exception as e:
#         raise Http404
#     else:
#         pass
#     finally:
#         pass

#     # print brand.categories.all()

#     # print  pk
#     cat_qs = Category.objects.filter(is_active=True)
#     cat_summs_qs_dict = dict(
#         CategorySummary.objects.values_list('category_slug').annotate(prod_count=Sum('product_count')))

#     category_tuple = catalog_helper.build_category_structures(cat_qs, cat_summs_qs_dict)
#     cat_dict_by_id, cat_parent_dict, cat_tree, cat_tree_list, partial_cat_tree_dict = category_tuple

#     # print type(int(pk))

#     # category=cat_dict_by_id.get(int(pk),None)

#     # if not category:
#     #     print "no category"
#     #     raise Http404
#     #     # raise exception, saying invalid category id

#     # print cat_dict_by_id
#     # print cat_parent_dict
#     # print cat_tree
#     # print cat_tree_list
#     # print partial_cat_tree_dict

#     # preferred_vendors = get_preferred_vendors(request)

#     preferred_vendors_qs = UserPreferredVendor.objects.filter(
#         user_profile__user=request.user, vendor__status='approved').select_related('vendor')
#     vendor_ids = [v.vendor.id for v in preferred_vendors_qs]

#     cat_list = []
#     for cat in brand.categories.all():
#         tmp_cat_list = partial_cat_tree_dict.get(cat.slug, None)
#         cat_list.extend(tmp_cat_list)

#     cat_slugs = [cat.slug for cat, _, count in cat_list]

#     summ_qs = CategorySummary.objects.filter(category_slug__in=cat_slugs, vendor__in=vendor_ids)

#     cat_set = set()
#     browse_cat_set = set()
#     for summ in summ_qs:
#         product_ids = []
#         tmp_product_ids = []
#         tmp_product_ids.extend(summ.product_ids.split(","))
#         product_ids = [int(prod_id) for prod_id in tmp_product_ids if prod_id]

#         cat_set = set(product_ids)

#         browse_cat_set |= cat_set

#     prod_ids = list(browse_cat_set)

#     vps_qs = VendorProduct.objects.prefetch_related(
#         'vendor').select_related('product').filter(vendor__id__in=vendor_ids,
#                                                    product__is_active=True,
#                                                    is_active=True)  # .exclude( product__base_product__isnull=True)
#     vps_qs = vps_qs.filter(product_id__in=prod_ids)

#     # context={'request': request}
#     paginator = PageNumberPagination()
#     # shd be configured in settings.py
#     paginator.page_size = 10
#     result_page = paginator.paginate_queryset(vps_qs, request)

#     serializer = VendorProductInfoSerializer(
#         result_page, context={'request': request, }, many=True)

#     return paginator.get_paginated_response(serializer.data)

class SearchForm(forms.Form):
    """
    form for  validating search params
    """

    q = forms.CharField(required=True, max_length=100)

    # """docstring for SearchForm"""
    # def __init__(self, arg):
    #     super(SearchForm, self).__init__()
    #     self.arg = arg

@api_view(['POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def landing_page_search(request):
    """
    landing page catalog search - paginated

    form data:
    q=<search term>

    """

    # if pk is None:
    #     raise AttributeError("No Vendor specified in url !")

    # vendor = None
    # vendor = get_object_or_404(
    #     Vendor, pk=pk, status=Vendor.VENDOR_STATUSES.approved)
    # try:

    #     vendor = Vendor.objects.get(pk=pk, status=Vendor.VENDOR_STATUSES.approved)
    # except ObjectDoesNotExist:
    #     raise VendorNotActivatedError(vendor_slug)

    # print pk

    # validate q *************************
    # print request.data

    q = request.data.get('q', '')

    form = SearchForm(request.data)

    if form.is_valid() == False:
        return Response(form.errors, status=status.HTTP_400_BAD_REQUEST)

    preferred_vendors_qs = UserPreferredVendor.objects.filter(
        user_profile__user=request.user, vendor__status='approved').select_related('vendor')
    # preferred_vendors = get_preferred_vendors(request)

    vendor_ids = [v.id for v in preferred_vendors_qs]

    vps_qs = search2.products3(request, vendor_ids, q).get('products')

    # vps_qs = search2.products(
    #     request, q, vendor_slug).get('products')

    # vps_qs = VendorProduct.objects.prefetch_related(
    #     'vendor').select_related('product').filter(vendor__id__in= vendor_ids,
    #                                                product__is_active=True, is_active=True)  # .exclude( product__base_product__isnull=True)
    # vps_qs = vps_qs.filter(product_id__in=product_ids)

    # context={'request': request}
    paginator = PageNumberPagination()
    # shd be configured in settings.py
    paginator.page_size = 10
    result_page = paginator.paginate_queryset(vps_qs, request)

    serializer = VendorProductSerializer(
        result_page, context={'request': request, }, many=True)

    return paginator.get_paginated_response(serializer.data)

@api_view(['POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def vendor_catalog_search(request, pk):
    """
    vendor catalog search- paginated;

    form data:
    q=<search term>

    """

    if pk is None:
        raise AttributeError("No Vendor specified in url !")

    vendor = None
    vendor = get_object_or_404(
        Vendor, pk=pk, status=Vendor.VENDOR_STATUSES.approved)
    # try:

    #     vendor = Vendor.objects.get(pk=pk, status=Vendor.VENDOR_STATUSES.approved)
    # except ObjectDoesNotExist:
    #     raise VendorNotActivatedError(vendor_slug)

    # print pk

    # validate q *************************
    # print request.data

    q = request.data.get('q', '')

    form = SearchForm(request.data)

    if form.is_valid() == False:
        return Response(form.errors, status=status.HTTP_400_BAD_REQUEST)

    # preferred_vendors_qs = UserPreferredVendor.objects.filter(
    # user_profile__user=request.user,
    # vendor__status='approved').select_related('vendor')

    # vendor_ids = [v.vendor_id for v in preferred_vendors_qs]

    # vps_qs = search2.products3(request, vendor_ids ,q).get('products')

    vps_qs = search2.products(
        request, q, vendor.slug).get('products')

    # vps_qs = VendorProduct.objects.prefetch_related(
    #     'vendor').select_related('product').filter(vendor__id__in= vendor_ids,
    #                                                product__is_active=True, is_active=True)  # .exclude( product__base_product__isnull=True)
    # vps_qs = vps_qs.filter(product_id__in=product_ids)

    # context={'request': request}
    paginator = PageNumberPagination()
    # shd be configured in settings.py
    paginator.page_size = 10
    result_page = paginator.paginate_queryset(vps_qs, request)

    serializer = VendorProductInfoSerializer(
        result_page, context={'request': request, }, many=True)

    return paginator.get_paginated_response(serializer.data)

class AddProductReviewSerializer(serializers.ModelSerializer):
    """
    serializer for ProductReview
    """

    # rating = serializers.IntegerField(required=True)

    # def validate_rating(self, value):
    #     """
    #     validate rating -- required field
    #     """
    #     print value

    #     if not value:
    #         raise serializers.ValidationError("This is a required field.")
    #     return value

    class Meta:
        model = ProductReview
        fields = (

            'title',
            'rating',
            # 'is_approved',
            'content',
        )

@api_view(['POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def add_review(request, pk):
    vendor_product = get_object_or_404(VendorProduct, pk=pk)

    serializer = AddProductReviewSerializer(data=request.data)
    if serializer.is_valid(raise_exception=True):
        serializer.save(user=request.user, vendor_product=vendor_product)

        return Response(serializer.data, status=status.HTTP_201_CREATED)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    # form = ProductReviewForm(request.POST)

    # # print  request.POST
    # if form.is_valid():

    #     review = form.save(commit=False)

    #     slug = request.POST.get('slug')
    #     vendor_slug = request.POST.get('vendor_slug')

    #     vendor_product = None
    #     try:
    #         vendor_product = VendorProduct.objects.get(
    #             product__slug=slug, vendor__slug=vendor_slug, product__is_active=True, is_active=True)
    #     except VendorProduct.DoesNotExist as e:
    #         raise e

    #     with transaction.atomic():
    #         # how many reviews per product per user should we support ?
    #         review.user = request.user
    #         review.vendor_product = vendor_product
    #         review.save()

    #         # create or update summary
    #         rating_dict = ProductReview.objects.filter(
    #             vendor_product=vendor_product, is_approved=True).aggregate(Avg('rating'), Count('rating'))
    #         # #print rating_dict

    #         if rating_dict["rating__avg"] == None:
    #             rating_dict["rating__avg"] = 0

    #         # print rating_dict
    #         try:
    #             review_summary = ProductReviewSummary.objects.get(
    #                 vendor_product=vendor_product)
    #             review_summary.rating = rating_dict['rating__avg']
    #             review_summary.number_of_users = rating_dict['rating__count']
    #             review_summary.save()

    #         except Exception as e:
    #             ProductReviewSummary.objects.create(vendor_product=vendor_product, rating=rating_dict[
    #                                                 "rating__avg"], number_of_users=rating_dict["rating__count"])

    #     # template = "catalog/product_review.html"
    #     # html = render_to_string(template, {'review': review})
    #     # response = simplejson.dumps( 'html': html})
    #     return HttpResponse('OK')

    # else:
    #     errors_dict = {}
    #     if form.errors:
    #         for error in form.errors:
    #             e = form.errors[error]
    #             errors_dict[error] = str(striptags(e))

    #     return HttpResponseBadRequest(simplejson.dumps(errors_dict))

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
    id = serializers.CharField()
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
    id = serializers.CharField()
    product_count = serializers.IntegerField()
    vendor = serializers.IntegerField()
    selected = serializers.BooleanField()

    def create(self, validated_data):
        return ProductAttributeSummaryInfo(**validated_data)

def get_filters_for_catalog(prod_ids, vendor_ids):
    prod_set = set(prod_ids)

    # show_in_right_nav = True ??
    attr_slugs = AttributeOption.objects.filter(
        show_in_filter=True).values_list('slug')

    assert vendor_ids
    # assert prod_ids
    cat_summ_qs = CategorySummary.objects.filter(product_count__gt=0, vendor__in=vendor_ids) \
        .prefetch_related('vendor').order_by('category_slug', 'vendor')
    attr_summ_qs = ProductAttributeSummary.objects.filter(product_count__gt=0, vendor__in=vendor_ids,
                                                          attribute_slug__in=attr_slugs).prefetch_related(
        'vendor').order_by('attribute_slug', 'vendor')

    # create single category filter for all vendors- group by category_slug
    cat_product_ids_dict = {}
    # prod_ids = []
    for summ in cat_summ_qs:
        tmp_ids = [int(pid) for pid in summ.product_ids.split(',')]

        if summ.category_slug in cat_product_ids_dict:
            cat_product_ids_dict[summ.category_slug][1].extend(tmp_ids)
        else:
            cat_product_ids_dict[summ.category_slug] = (summ, tmp_ids)

    # find intersection****
    cat_filters = []
    for category_slug, summ_tuple in cat_product_ids_dict.items():
        summ, tmp_ids = summ_tuple
        tmp_set = set(tmp_ids)
        cmn_set = prod_set & tmp_set

        if cmn_set:
            cat_filters.append(
                CategorySummaryInfo(summ.category_slug, summ.category_slug, summ.category_slug, 0, 0, False))

    attr_product_ids_dict = {}
    # curr_attr_slug=None
    for summ in attr_summ_qs:
        tmp_ids = [int(pid) for pid in summ.product_ids.split(',')]

        slug = "%s^%s" % (summ.attribute_slug, summ.attribute_value_slug)
        if slug in attr_product_ids_dict:
            attr_product_ids_dict[slug][1].extend(tmp_ids)
        else:
            attr_product_ids_dict[slug] = (summ, tmp_ids)

    attr_filters_dict = {}
    attr_filters = []
    for slug, summ_tuple in attr_product_ids_dict.items():
        attribute_slug = slug.split('^')[0]

        summ, prod_ids = summ_tuple
        tmp_set = set(prod_ids)

        cmn_set = prod_set & tmp_set

        if cmn_set:
            prod_attr_summ_info = ProductAttributeSummaryInfo(summ.attribute_slug, summ.attribute_slug,
                                                              summ.attribute_value, summ.attribute_value_slug,
                                                              summ.attribute_slug, 0, 0,
                                                              False)
            if attribute_slug in attr_filters_dict:
                attr_filters_dict[attribute_slug].append(prod_attr_summ_info)

            else:
                attr_filters_dict[attribute_slug] = [prod_attr_summ_info]

    return cat_filters, attr_filters_dict

def get_vendors_by_request_type(**kwargs):
    catalog_request_type = kwargs.get('catalog_request_type', None)
    paging = kwargs.get('paging', False)
    apply_filter = kwargs.get('apply_filter', False)
    vendor_id = kwargs.get('vendor_id', None)
    brand_id = kwargs.get('brand_id', None)
    category_id = kwargs.get('category_id', None)
    q = kwargs.get('q', None)
    request = kwargs.get('request', None)

    assert request

    vendor_ids = []
    if catalog_request_type == VENDOR_CATALOG_SEARCH:
        assert vendor_id
        vendor_ids.append(vendor_id)

    if catalog_request_type == VENDOR_BRAND_CATALOG:
        assert vendor_id
        vendor_ids.append(vendor_id)

    if catalog_request_type == VENDOR_BRAND_CATEGORY_CATALOG:
        assert vendor_id
        vendor_ids.append(vendor_id)

    if catalog_request_type == VENDOR_CATEGORY_CATALOG:
        assert vendor_id
        vendor_ids.append(vendor_id)

    if catalog_request_type == LANDINGPAGE_CATALOG_SEARCH:
        # all vendors in preferred city
        # move this code to its own function
        pref_vendors = UserPreferredVendor.objects.filter(
            user_profile__user=request.user)
        # preferred_vendors = get_preferred_vendors(request)

        vendor_ids = [pv.id for pv in pref_vendors]

    return vendor_ids

class CatalogParamSerializer(serializers.Serializer):
    """docstring for CatalogParamSerializer"""
    catalog_request_type = serializers.CharField(required=True)
    paging = serializers.BooleanField(required=False)
    apply_filter = serializers.BooleanField(required=False)
    vendor_id = serializers.CharField(required=False)
    brand_id = serializers.CharField(required=False)
    category_id = serializers.CharField(required=False)
    q = serializers.CharField(required=False)
    sort_order = serializers.CharField(required=False)

    def validate_catalog_request_type(self, value):
        if value not in (VENDOR_CATALOG_SEARCH, VENDOR_BRAND_CATALOG, VENDOR_BRAND_CATEGORY_CATALOG,
                         VENDOR_CATEGORY_CATALOG, LANDINGPAGE_CATALOG_SEARCH):
            raise serializers.ValidationError("Invalid catalog request type.")

        return value

    def validate_sort_order(self, value):
        if value not in (LATEST_MODIFIED_PRODUCTS_FIRST, PRICE_LOW_TO_HIGH, DISCOUNT_HIGH_TO_LOW):
            raise serializers.ValidationError("Invalid sort order type.")

        return value

    def __init__(self, *args, **kwargs):
        super(CatalogParamSerializer, self).__init__(*args, **kwargs)
        self.errors_dict = {}

    def add_error(self, field, msg):

        assert field
        assert msg

        if field in self.errors_dict:
            self.errors_dict[field].append(msg)
        else:
            self.errors_dict[field] = [msg]

    def check_if_empty(self, key, value):
        assert key
        # assert value
        if not value:
            self.add_error(key, "This field is required.")

    def check_if_object_exists(self, key, model_object, **kwargs):
        assert key
        try:
            model_object.objects.get(**kwargs)
        except ObjectDoesNotExist:
            self.add_error(key, "This object does not exist.")
        # raise
        else:
            pass
        finally:
            pass

    def check_if_object_of_type_int(self, key, value):
        try:
            int(value)
        except Exception as e:
            self.add_error(key, "This value should be a whole number")
        # raise
        else:
            pass
        finally:
            pass

    def check_vendor_id(self, key, value):
        self.check_if_empty(key, value)
        if value:
            self.check_if_object_of_type_int(key, value)
        if not self.errors_dict or (key not in self.errors_dict):
            self.check_if_object_exists(
                key, Vendor, pk=value, status='approved')

    def check_brand_id(self, key, value):
        self.check_if_empty(key, value)
        if value:
            self.check_if_object_of_type_int(key, value)
        if not self.errors_dict or (key not in self.errors_dict):
            self.check_if_object_exists(key, Brand, pk=value)

    def check_category_id(self, key, value):
        self.check_if_empty(key, value)
        if value:
            self.check_if_object_of_type_int(key, value)
        if not self.errors_dict or (key not in self.errors_dict):
            self.check_if_object_exists(key, Category, pk=value)

    def validate(self, data):
        """
        validate catalog request params
        """

        catalog_request_type = data.get('catalog_request_type', None)
        paging = data.get('paging', False)
        apply_filter = data.get('apply_filter', False)
        vendor_id = data.get('vendor_id', None)
        brand_id = data.get('brand_id', None)
        category_id = data.get('category_id', None)
        q = data.get('q', None)

        if catalog_request_type == VENDOR_CATALOG_SEARCH:
            self.check_vendor_id('vendor_id', vendor_id)
            self.check_if_empty("q", q)

        if catalog_request_type == VENDOR_BRAND_CATALOG:
            self.check_vendor_id('vendor_id', vendor_id)
            self.check_brand_id('brand_id', brand_id)

        if catalog_request_type == VENDOR_BRAND_CATEGORY_CATALOG:
            self.check_vendor_id('vendor_id', vendor_id)

            # validate brand
            self.check_brand_id('brand_id', brand_id)

            # validate category
            self.check_category_id('category_id', category_id)

        if catalog_request_type == VENDOR_CATEGORY_CATALOG:
            self.check_vendor_id('vendor_id', vendor_id)
            # validate category
            self.check_category_id('category_id', category_id)

        if catalog_request_type == LANDINGPAGE_CATALOG_SEARCH:
            self.check_if_empty("q", q)

        if self.errors_dict:
            raise serializers.ValidationError(self.errors_dict)

        return data

class CategoryFilterInfo(object):
    """docstring for CategoryFilterInfo"""

    def __init__(self, name, slug, id, selected):
        super(CategoryFilterInfo, self).__init__()
        self.name = name
        self.slug = slug
        self.id = id
        self.selected = selected

class CategoryFilterSerializer(serializers.Serializer):
    name = serializers.CharField()
    slug = serializers.CharField(required=True)
    id = serializers.CharField()
    # id = serializers.IntegerField()
    # product_count = serializers.IntegerField()
    # vendor = serializers.IntegerField()
    selected = serializers.BooleanField(required=True)

    def create(self, validated_data):
        return CategoryFilterInfo(**validated_data)

class ProductAttributeFilterInfo(object):
    """docstring for ProductAttributeFilterInfo"""

    def __init__(self, attribute_title, attribute_slug, attribute_value, attribute_value_slug, id, selected):
        super(ProductAttributeFilterInfo, self).__init__()
        self.attribute_title = attribute_title
        self.attribute_slug = attribute_slug
        self.attribute_value = attribute_value
        self.attribute_value_slug = attribute_value_slug
        self.id = id
        self.selected = selected

class ProductAttributeFilterSerializer(serializers.Serializer):
    attribute_title = serializers.CharField()
    attribute_slug = serializers.CharField(required=True)
    attribute_value = serializers.CharField()
    attribute_value_slug = serializers.CharField(required=True)
    id = serializers.CharField()
    # id = serializers.IntegerField()
    # product_count = serializers.IntegerField()
    # vendor = serializers.IntegerField()
    selected = serializers.BooleanField(required=True)

    def create(self, validated_data):
        return ProductAttributeFilterInfo(**validated_data)

def apply_filter_to_catalog(cat_filter_instances, attr_filter_serializer_dict, prod_ids, vendor_ids):
    cat_slugs = []
    for instance in cat_filter_instances:
        if instance.selected:
            cat_slugs.append(instance.slug)

    attr_slugs = []
    attr_value_slug_dict = {}
    for attr_slug, attr_filter_instances in attr_filter_serializer_dict.items():
        for instance in attr_filter_instances:
            if instance.selected:
                if instance.attribute_slug not in attr_slugs:
                    attr_slugs.append(instance.attribute_slug)

                if instance.attribute_slug in attr_value_slug_dict:
                    attr_value_slug_dict[instance.attribute_slug].append(
                        instance.attribute_value_slug)
                else:
                    attr_value_slug_dict[instance.attribute_slug] = [
                        instance.attribute_value_slug]
    # print cat_slugs
    # print attr_slugs
    # print attr_value_slug_dict

    if cat_slugs or attr_slugs:
        # prod_set = set(prod_ids)

        cmn_set = set(prod_ids)

        if cat_slugs:
            summ_qs = CategorySummary.objects.filter(category_slug__in=cat_slugs,
                                                     vendor__id__in=vendor_ids, product_count__gt=0)

            cat_prod_ids = []
            for summ in summ_qs:
                tmp_ids = [int(pid) for pid in summ.product_ids.split(',')]
                cat_prod_ids.extend(tmp_ids)

            cat_set = set(cat_prod_ids)

            # apply filter
            cmn_set = cat_set & cmn_set

        if attr_slugs:
            # print vendor_ids
            attr_summ_qs = ProductAttributeSummary.objects.filter(attribute_slug__in=attr_slugs,
                                                                  vendor__id__in=vendor_ids, product_count__gt=0)

            attr_prod_ids_dict = {}
            for summ in attr_summ_qs:
                if summ.attribute_slug in attr_value_slug_dict:
                    value_slugs = attr_value_slug_dict[summ.attribute_slug]
                    if summ.attribute_value_slug in value_slugs:
                        tmp_ids = [int(pid)
                                   for pid in summ.product_ids.split(',')]

                        if summ.attribute_slug in attr_prod_ids_dict:
                            attr_prod_ids_dict[
                                summ.attribute_slug].extend(tmp_ids)
                        else:
                            attr_prod_ids_dict[summ.attribute_slug] = tmp_ids
            # print attr_prod_ids_dict

            for attr_slug, attr_prod_ids in attr_prod_ids_dict.items():
                attr_set = set(attr_prod_ids)
                cmn_set = cmn_set & attr_set

        return list(cmn_set)
    else:
        return prod_ids

@api_view(['GET', 'POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def get_catalog(request):

    cust_category = None
    if request.user.is_authenticated and not request.user.is_staff and not request.user.is_superuser:
        cust = UserProfile.objects.select_related(
            'customer_cat').get(user=request.user)
        cust_category = cust.customer_cat

    catalog_request_type = request.GET.get('catalog_request_type', None)
    paging = request.GET.get('paging', False)
    apply_filter = request.GET.get('apply_filter', False)
    vendor_id = request.GET.get('vendor_id', None)
    brand_id = request.GET.get('brand_id', None)
    category_id = request.GET.get('category_id', None)
    q = request.GET.get('q', None)
    sort_order = request.GET.get('sort_order', LATEST_MODIFIED_PRODUCTS_FIRST)

    # sort_order - latest_modified_products_first, price_low_to_high , discount_high_to_low

    # print  'catalog_request_type',catalog_request_type
    # print  'paging',paging
    # print  'apply_filter',apply_filter
    # print  'vendor_id',vendor_id
    # print  'brand_id',brand_id
    # print  'category_id',category_id
    # print  'q',q

    kwargs = {
        'request': request,
        'catalog_request_type': catalog_request_type,
        'paging': paging,
        'apply_filter': apply_filter,
        'vendor_id': vendor_id,
        'brand_id': brand_id,
        'category_id': category_id,
        'q': q,
        'sort_order': sort_order, }

    vendor_ids = []
    prod_ids = []
    cat_filters = []
    attr_filters_dict = {}

    if request.method == 'GET':

        # validate params
        paramSerializer = CatalogParamSerializer(data=request.GET)
        if not paramSerializer.is_valid():
            return Response(paramSerializer.errors, status=status.HTTP_400_BAD_REQUEST)
        vendor_ids = get_vendors_by_request_type(**kwargs)
        # get catalog
        prod_ids, sqs, _ = get_catalog_by_request_type(**kwargs)
        # get filters based on catalog
        cat_filters, attr_filters_dict = get_filters_for_catalog(
            prod_ids, vendor_ids)

    elif request.method == 'POST':

        # validate params
        paramSerializer = CatalogParamSerializer(data=request.GET)
        if not paramSerializer.is_valid():
            return Response(paramSerializer.errors, status=status.HTTP_400_BAD_REQUEST)

        # validate filters ********************************
        # filter post data struct -
        # { "filters": {
        #       "packaging": [
        #         {
        #           "attribute_title": "packaging",
        #           "attribute_slug": "packaging",
        #           "attribute_value": "Carton",
        #           "attribute_value_slug": "carton",
        #           "id": "packaging",
        #           "product_count": 0,
        #           "vendor": 0,
        #           "selected": false
        #         }
        #       ],
        #       "category_filters": [
        #         {
        #           "name": "cat-4",
        #           "slug": "cat-4",
        #           "id": "cat-4",
        #           "product_count": 0,
        #           "vendor": 0,
        #           "selected": false
        #         }
        #       ]
        #     }
        # }
        # *************************************************

        # validate category filters *************
        filters_dict = request.data.get('filters', None)
        cat_filter_serializer = CategoryFilterSerializer(data=filters_dict.get('category_filters', None),
                                                         context={'request': request}, many=True)
        if not cat_filter_serializer.is_valid():
            return Response(cat_filter_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        cat_filter_instances = cat_filter_serializer.save()

        # validate attr filters ********************
        attr_filter_serializer_dict = {}
        for attr_slug, filters in filters_dict.items():
            if attr_slug == "category_filters":
                pass
            else:
                attr_serializer = ProductAttributeFilterSerializer(data=filters, context={'request': request},
                                                                   many=True)
                if not attr_serializer.is_valid():
                    return Response(attr_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
                attr_filter_instances = attr_serializer.save()
                attr_filter_serializer_dict[attr_slug] = attr_filter_instances
        # print cat_filter_instances
        # print attr_filter_serializer_dict

        # get vendor ids
        vendor_ids = get_vendors_by_request_type(**kwargs)

        # get catalog
        prod_ids, sqs, _ = get_catalog_by_request_type(**kwargs)
        # print prod_ids
        # apply filters to catalog
        prod_ids = apply_filter_to_catalog(
            cat_filter_instances, attr_filter_serializer_dict, prod_ids, vendor_ids)

    # serialize filters ****************
    cat_serializer = CategorySummaryInfoSerializer(
        cat_filters, context={'request': request, }, many=True)

    filter_response = {'category_filters': cat_serializer.data}
    for slug, filters in attr_filters_dict.items():
        attr_serializer = ProductAttributeSummaryInfoSerializer(
            filters, context={'request': request, }, many=True)
        filter_response[slug] = attr_serializer.data

    vps_no_stock = []

    with connection.cursor() as cursor:
        cursor.execute("select  vp.id from catalog_vendorproduct vp left outer join catalog_productstocksummary ss  on vp.id=ss.vendor_product_id where ss.vendor_product_id is null  ", [])
        for row in cursor.fetchall():
            vps_no_stock.append(row[0])

    stock_summ = ProductStockSummary.objects.filter(
        vendor_product__product__id__in=prod_ids, quantity=0)
    no_stock_lst = [int(s.vendor_product_id) for s in stock_summ]
    no_stock_lst.extend(vps_no_stock)

    no_stock_set = set(no_stock_lst)

    # serialize catalog ***********************
    result_page = []
    if sqs:
        # sqs_docs = sqs.docs
        # if sqs_docs:
        vps_tmp = []
        for s in sqs:
            # or s.get('vendor_product_id') not in base_product_vp_list:
            if s.get('vendor_product_id') and s.get('vendor_product_id') not in no_stock_set:
                vps_tmp.append(s.get('vendor_product_id'))

        paginator = PageNumberPagination()
        # shd be configured in settings.py
        vps_qs_tmp = []
        if vps_tmp:
            vps_qs_tmp = VendorProduct.objects.filter(id__in=vps_tmp)
            paginator.page_size = 10
            result_page = paginator.paginate_queryset(vps_qs_tmp, request)

    else:
        catalog = VendorProduct.objects.exclude(id__in=no_stock_set).filter(product__id__in=prod_ids, vendor__in=vendor_ids, product__is_base_product=False).select_related(
            'product').prefetch_related('vendor')

        # sorting *****
        if sort_order and sort_order == PRICE_LOW_TO_HIGH:
            catalog = catalog.order_by(
                'product__is_base_product', 'price_incl_tax', )
        elif sort_order and sort_order == DISCOUNT_HIGH_TO_LOW:
            catalog = catalog.order_by('-discount_percent')
        else:

            if catalog:
                if catalog_request_type == VENDOR_BRAND_CATALOG:
                    catalog = catalog.order_by('brand_page_rank')

                elif catalog_request_type == VENDOR_CATEGORY_CATALOG:
                    catalog = catalog.order_by('cat_page_rank')
                else:
                    catalog = catalog.order_by('-product__modified')
                # catalog = catalog.order_by('-product__modified')

        paginator = PageNumberPagination()
        # shd be configured in settings.py
        paginator.page_size = 10
        result_page = paginator.paginate_queryset(catalog, request)

    # price calculation **********
    vp_ids = [vp.id for vp in result_page]
    prod_tax_dict = collections.defaultdict(list)
    if result_page:
        p_ids = [vp.product_id for vp in result_page]
        intra_state_taxes = IntraStateTax.objects.filter(
            product_id__in=p_ids).select_related('tax_class')
        # inter_state_taxes =InterStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')
        for t in intra_state_taxes:
            prod_tax_dict[t.product_id].append(t.tax_class)
        for vp in result_page:
            vp.set_tax_classes(prod_tax_dict.get(vp.product_id, []))

        vp_ids = [vp.id for vp in result_page]

        # update cust category *****
        if cust_category:
            cust_cat_pricing_qs = CustomerCategoryPricing.objects.filter(
                vendor_product_id__in=vp_ids, customer_cat=cust_category)
            cust_cat_pricing_dict = {}

            for pricing in cust_cat_pricing_qs:
                cust_cat_pricing_dict[
                    pricing.vendor_product_id] = pricing.discount_percent

            for vp in result_page:
                vp.set_customer_category(
                    cust_cat_pricing_dict.get(vp.id, None))

    # fetch product stock *****************************
    stocksummaries_dict = {}
    if vp_ids:

        try:
            stocksummaries_dict = dict(ProductStockSummary.objects.filter(
                vendor_product_id__in=vp_ids).values_list('vendor_product_id', 'quantity'))

        except Exception as e:

            logger.exception("error retrieving stock summary")

            # **************************************

    serializer = VendorProductInfoSerializer(
        result_page, context={'request': request, 'stock': stocksummaries_dict}, many=True)

    if request.method == "GET":
        return paginator.get_paginated_response({'filters': filter_response, 'catalog': serializer.data})
    else:
        return paginator.get_paginated_response({'catalog': serializer.data})

def vendor_catalog_search_handler(**kwargs):
    catalog_request_type = kwargs.get('catalog_request_type', None)
    paging = kwargs.get('paging', False)
    apply_filter = kwargs.get('apply_filter', False)
    vendor_id = kwargs.get('vendor_id', None)
    brand_id = kwargs.get('brand_id', None)
    category_id = kwargs.get('category_id', None)
    q = kwargs.get('q', None)
    request = kwargs.get('request', None)

    vendor = get_object_or_404(Vendor, pk=vendor_id)
    sqs, prod_ids, vp_ids = search2.products_solr(request, q, vendor.slug)

    # vps_qs = search2.products(request, q, vendor.slug).get('products')

    # prod_ids = [vp.product_id for vp in vps_qs]

    return prod_ids, sqs, vp_ids

def vendor_brand_catalog_handler(**kwargs):
    catalog_request_type = kwargs.get('catalog_request_type', None)
    paging = kwargs.get('paging', False)
    apply_filter = kwargs.get('apply_filter', False)
    vendor_id = kwargs.get('vendor_id', None)
    brand_id = kwargs.get('brand_id', None)
    category_id = kwargs.get('category_id', None)
    q = kwargs.get('q', None)

    assert vendor_id
    assert brand_id
    brand = get_object_or_404(Brand, pk=brand_id)
    cats = brand.categories.all()

    cat_slugs = []
    for cat in cats:
        cat_slugs.append(cat.slug)
        for descendant in cat.get_descendants():
            cat_slugs.append(descendant.slug)

    # TODO: need to get all child cats as well ***********

    summ_qs = CategorySummary.objects.filter(
        vendor_id=vendor_id, category_slug__in=cat_slugs)

    prod_ids = []
    for summ in summ_qs:
        prod_ids.extend(summ.product_ids.split(','))
    int_prod_ids = [int(id) for id in prod_ids if id]

    attr_summ_qs = ProductAttributeSummary.objects.filter(vendor_id=vendor_id, attribute_slug='product_manufacturer',
                                                          attribute_value_slug=brand.slug)

    attr_prod_ids = []
    for summ in attr_summ_qs:
        attr_prod_ids.extend(summ.product_ids.split(','))
    int_attr_prod_ids = [int(id) for id in attr_prod_ids if id]

    cat_set = set(int_prod_ids)
    attr_set = set(int_attr_prod_ids)

    return list(cat_set & attr_set), None, None

def vendor_brand_category_catalog_handler(**kwargs):
    catalog_request_type = kwargs.get('catalog_request_type', None)
    paging = kwargs.get('paging', False)
    apply_filter = kwargs.get('apply_filter', False)
    vendor_id = kwargs.get('vendor_id', None)
    brand_id = kwargs.get('brand_id', None)
    category_id = kwargs.get('category_id', None)
    q = kwargs.get('q', None)

    assert vendor_id
    assert brand_id
    assert category_id
    # TODO: validate that  this brand is in this category
    brand = get_object_or_404(Brand, pk=brand_id)

    # cat =get_object_or_404(Category, pk = category_id)

    cat_qs = Category.objects.filter(is_active=True, pk=category_id)
    cat_and_desc = Category.objects.get_queryset_descendants(cat_qs, True)
    # cat_family = Category.objects.get_queryset_ancestors(cat_and_desc, True)

    cat_slugs = [cat.slug for cat in cat_and_desc]

    summ_qs = CategorySummary.objects.filter(
        vendor=vendor_id, category_slug__in=cat_slugs)

    prod_ids = []

    for summ in summ_qs:
        prod_ids.extend(summ.product_ids.split(','))

    # print prod_ids
    int_prod_ids = []
    if prod_ids:
        int_prod_ids = [int(prod_id) for prod_id in prod_ids if prod_id]

    attr_summ_qs = ProductAttributeSummary.objects.filter(vendor_id=vendor_id, attribute_slug='product_manufacturer',
                                                          attribute_value_slug=brand.slug)

    attr_prod_ids = []
    for summ in attr_summ_qs:
        attr_prod_ids.extend(summ.product_ids.split(','))
    int_attr_prod_ids = [int(id) for id in attr_prod_ids if id]

    cat_set = set(int_prod_ids)
    attr_set = set(int_attr_prod_ids)

    return list(cat_set & attr_set), None, None

def vendor_category_catalog_handler(**kwargs):
    catalog_request_type = kwargs.get('catalog_request_type', None)
    paging = kwargs.get('paging', False)
    apply_filter = kwargs.get('apply_filter', False)
    vendor_id = kwargs.get('vendor_id', None)
    brand_id = kwargs.get('brand_id', None)
    category_id = kwargs.get('category_id', None)
    q = kwargs.get('q', None)
    # print  'catalog_request_type',catalog_request_type
    # print  'paging',paging
    # print  'apply_filter',apply_filter
    # print  'vendor_id',vendor_id
    # print  'brand_id',brand_id
    # print  'category_id',category_id
    # print  'q',q

    assert vendor_id
    assert category_id
    # cat =get_object_or_404(Category, pk = category_id)

    cat_qs = Category.objects.filter(is_active=True, pk=category_id)
    cat_and_desc = Category.objects.get_queryset_descendants(cat_qs, True)
    # cat_family = Category.objects.get_queryset_ancestors(cat_and_desc, True)

    cat_slugs = [cat.slug for cat in cat_and_desc]

    summ_qs = CategorySummary.objects.filter(
        vendor=vendor_id, category_slug__in=cat_slugs)

    prod_ids = []
    for summ in summ_qs:
        prod_ids.extend(summ.product_ids.split(','))

    # print prod_ids
    int_prod_ids = [int(prod_id) for prod_id in prod_ids if prod_id]

    return int_prod_ids, None, None

def landingpage_catalog_search_handler(**kwargs):
    catalog_request_type = kwargs.get('catalog_request_type', None)
    paging = kwargs.get('paging', False)
    apply_filter = kwargs.get('apply_filter', False)
    vendor_id = kwargs.get('vendor_id', None)
    brand_id = kwargs.get('brand_id', None)
    category_id = kwargs.get('category_id', None)
    q = kwargs.get('q', None)
    request = kwargs.get('request', None)

    # preferred_vendors = get_preferred_vendors(request)

    preferred_vendors_qs = UserPreferredVendor.objects.filter(
        user_profile__user=request.user, vendor__status='approved').select_related('vendor')

    vendor_ids = [v.id for v in preferred_vendors_qs]

    sqs, prod_ids, vp_ids = search2.products3_solr(request, vendor_ids, q)

    # prod_ids =[vp.product_id for vp in vps_qs]

    return prod_ids, sqs, vp_ids

def get_catalog_by_request_type(**kwargs):
    catalog_request_type = kwargs.get('catalog_request_type', None)

    catalog_request_handler_dict = {

        'vendor_catalog_search': vendor_catalog_search_handler,
        'vendor_brand_catalog': vendor_brand_catalog_handler,
        'vendor_brand_category_catalog': vendor_brand_category_catalog_handler,
        'vendor_category_catalog': vendor_category_catalog_handler,
        'landingpage_catalog_search': landingpage_catalog_search_handler,

    }

    catalog_request_handler = catalog_request_handler_dict.get(
        catalog_request_type, None)

    if catalog_request_handler:
        catalog = catalog_request_handler(**kwargs)

    else:
        raise Http404

    return catalog

class ZipCodeSerializer(serializers.ModelSerializer):
    city_name = serializers.CharField(source="city.name", read_only=True)
    state_name = serializers.CharField(source="state.name", read_only=True)

    class Meta:
        model = ZipCode
        fields = (
            'slug',
            'zipcode',
            'serviceable',
            'cash_on_delivery',
            'prepaid',
            'delivery_within_days',
            'city_name',
            'city',
            'district',
            'state_name',
            'state',
            'country'
        )

@api_view(["GET"])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def get_zipcode_info(request, zipcode):
    zip_instance = get_object_or_404(ZipCode, zipcode=zipcode)

    if zip_instance:
        serializer = ZipCodeSerializer(
            zip_instance, context={"request": request})

        return Response(serializer.data, status=status.HTTP_200_OK)

    return Response({"zipcode": "Invalid pincode"}, status=status.HTTP_404_NOT_FOUND)

class AllCatalogParamSerializer(serializers.Serializer):
    """docstring for AllCatalogParamSerializer"""
    catalog_request_type = serializers.CharField(required=True)
    paging = serializers.BooleanField(required=False)
    apply_filter = serializers.BooleanField(required=False)
    brand_id = serializers.CharField(required=False)
    category_id = serializers.CharField(required=False)
    q = serializers.CharField(required=False)
    sort_order = serializers.CharField(required=False)

    def validate_catalog_request_type(self, value):
        if value not in (LANDINGPAGE_BRAND_CATALOG, LANDINGPAGE_BRAND_CATEGORY_CATALOG, LANDINGPAGE_CATEGORY_CATALOG,
                         LANDINGPAGE_CATALOG_SEARCH):
            raise serializers.ValidationError("Invalid catalog request type.")

        return value

    def validate_sort_order(self, value):
        if value not in (LATEST_MODIFIED_PRODUCTS_FIRST, PRICE_LOW_TO_HIGH, DISCOUNT_HIGH_TO_LOW):
            raise serializers.ValidationError("Invalid sort order type.")

        return value

    def __init__(self, *args, **kwargs):
        super(AllCatalogParamSerializer, self).__init__(*args, **kwargs)
        self.errors_dict = {}

    def add_error(self, field, msg):

        assert field
        assert msg

        if field in self.errors_dict:
            self.errors_dict[field].append(msg)
        else:
            self.errors_dict[field] = [msg]

    def check_if_empty(self, key, value):
        assert key
        # assert value
        if not value:
            self.add_error(key, "This field is required.")

    def check_if_object_exists(self, key, model_object, **kwargs):
        assert key
        try:
            model_object.objects.get(**kwargs)
        except ObjectDoesNotExist:
            self.add_error(key, "This object does not exist.")
        # raise
        else:
            pass
        finally:
            pass

    def check_if_object_of_type_int(self, key, value):
        try:
            int(value)
        except Exception as e:
            self.add_error(key, "This value should be a whole number")
        # raise
        else:
            pass
        finally:
            pass

    def check_brand_id(self, key, value):
        self.check_if_empty(key, value)
        if value:
            self.check_if_object_of_type_int(key, value)
        if not self.errors_dict or (key not in self.errors_dict):
            self.check_if_object_exists(key, Brand, pk=value)

    def check_category_id(self, key, value):
        self.check_if_empty(key, value)
        if value:
            self.check_if_object_of_type_int(key, value)
        if not self.errors_dict or (key not in self.errors_dict):
            self.check_if_object_exists(key, Category, pk=value)

    def validate(self, data):
        """
        validate catalog request params
        """

        catalog_request_type = data.get('catalog_request_type', None)
        paging = data.get('paging', False)
        apply_filter = data.get('apply_filter', False)
        brand_id = data.get('brand_id', None)
        category_id = data.get('category_id', None)
        q = data.get('q', None)

        if catalog_request_type == LANDINGPAGE_BRAND_CATALOG:
            self.check_brand_id('brand_id', brand_id)

        if catalog_request_type == LANDINGPAGE_BRAND_CATEGORY_CATALOG:
            # validate brand
            self.check_brand_id('brand_id', brand_id)

            # validate category
            self.check_category_id('category_id', category_id)

        if catalog_request_type == LANDINGPAGE_CATEGORY_CATALOG:
            # validate category
            self.check_category_id('category_id', category_id)

        if catalog_request_type == LANDINGPAGE_CATALOG_SEARCH:
            self.check_if_empty("q", q)

        if self.errors_dict:
            raise serializers.ValidationError(self.errors_dict)

        return data

def get_all_filters_for_catalog(prod_ids):
    prod_set = set(prod_ids)

    # show_in_right_nav = True ??
    attr_slugs = AttributeOption.objects.filter(
        show_in_filter=True).values_list('slug')

    # assert prod_ids
    cat_summ_qs = CategorySummary.objects.filter(product_count__gt=0).prefetch_related('vendor') \
        .order_by('category_slug', 'vendor')
    attr_summ_qs = ProductAttributeSummary.objects.filter(product_count__gt=0, attribute_slug__in=attr_slugs) \
        .prefetch_related('vendor').order_by('attribute_slug', 'vendor')

    # create single category filter for all vendors- group by category_slug
    cat_product_ids_dict = {}
    # prod_ids = []
    for summ in cat_summ_qs:
        tmp_ids = [int(pid) for pid in summ.product_ids.split(',')]

        if summ.category_slug in cat_product_ids_dict:
            cat_product_ids_dict[summ.category_slug][1].extend(tmp_ids)
        else:
            cat_product_ids_dict[summ.category_slug] = (summ, tmp_ids)

    # find intersection****
    cat_filters = []
    for category_slug, summ_tuple in cat_product_ids_dict.items():
        summ, tmp_ids = summ_tuple
        tmp_set = set(tmp_ids)
        cmn_set = prod_set & tmp_set

        if cmn_set:
            cat_filters.append(
                CategorySummaryInfo(summ.category_slug, summ.category_slug, summ.category_slug, 0, 0, False))

    attr_product_ids_dict = {}
    # curr_attr_slug=None
    for summ in attr_summ_qs:
        tmp_ids = [int(pid) for pid in summ.product_ids.split(',')]

        slug = "%s^%s" % (summ.attribute_slug, summ.attribute_value_slug)
        if slug in attr_product_ids_dict:
            attr_product_ids_dict[slug][1].extend(tmp_ids)
        else:
            attr_product_ids_dict[slug] = (summ, tmp_ids)

    attr_filters_dict = {}
    attr_filters = []
    for slug, summ_tuple in attr_product_ids_dict.items():
        attribute_slug = slug.split('^')[0]

        summ, prod_ids = summ_tuple
        tmp_set = set(prod_ids)

        cmn_set = prod_set & tmp_set

        if cmn_set:
            prod_attr_summ_info = ProductAttributeSummaryInfo(summ.attribute_slug, summ.attribute_slug,
                                                              summ.attribute_value, summ.attribute_value_slug,
                                                              summ.attribute_slug, 0, 0, False)
            if attribute_slug in attr_filters_dict:
                attr_filters_dict[attribute_slug].append(prod_attr_summ_info)

            else:
                attr_filters_dict[attribute_slug] = [prod_attr_summ_info]

    return cat_filters, attr_filters_dict

def landingpage_brand_catalog_handler(**kwargs):
    brand_id = kwargs.get('brand_id', None)

    assert brand_id
    brand = get_object_or_404(Brand, pk=brand_id)
    cats = brand.categories.all()

    cat_slugs = []
    for cat in cats:
        cat_slugs.append(cat.slug)
        for descendant in cat.get_descendants():
            cat_slugs.append(descendant.slug)

    # TODO: need to get all child cats as well ***********

    summ_qs = CategorySummary.objects.filter(category_slug__in=cat_slugs)

    prod_ids = []
    for summ in summ_qs:
        prod_ids.extend(summ.product_ids.split(','))
    int_prod_ids = [int(id) for id in prod_ids if id]

    attr_summ_qs = ProductAttributeSummary.objects.filter(attribute_slug='product_manufacturer',
                                                          attribute_value_slug=brand.slug)

    attr_prod_ids = []
    for summ in attr_summ_qs:
        attr_prod_ids.extend(summ.product_ids.split(','))
    int_attr_prod_ids = [int(id) for id in attr_prod_ids if id]

    cat_set = set(int_prod_ids)
    attr_set = set(int_attr_prod_ids)

    return list(cat_set & attr_set), None, None

def landingpage_brand_category_catalog_handler(**kwargs):
    brand_id = kwargs.get('brand_id', None)
    category_id = kwargs.get('category_id', None)

    assert brand_id
    assert category_id
    # TODO: validate that  this brand is in this category
    brand = get_object_or_404(Brand, pk=brand_id)

    # cat =get_object_or_404(Category, pk = category_id)

    cat_qs = Category.objects.filter(is_active=True, pk=category_id)
    cat_and_desc = Category.objects.get_queryset_descendants(cat_qs, True)
    # cat_family = Category.objects.get_queryset_ancestors(cat_and_desc, True)

    cat_slugs = [cat.slug for cat in cat_and_desc]

    summ_qs = CategorySummary.objects.filter(category_slug__in=cat_slugs)

    prod_ids = []

    for summ in summ_qs:
        prod_ids.extend(summ.product_ids.split(','))

    # print prod_ids
    int_prod_ids = []
    if prod_ids:
        int_prod_ids = [int(prod_id) for prod_id in prod_ids if prod_id]

    attr_summ_qs = ProductAttributeSummary.objects.filter(attribute_slug='product_manufacturer',
                                                          attribute_value_slug=brand.slug)

    attr_prod_ids = []
    for summ in attr_summ_qs:
        attr_prod_ids.extend(summ.product_ids.split(','))
    int_attr_prod_ids = [int(id) for id in attr_prod_ids if id]

    cat_set = set(int_prod_ids)
    attr_set = set(int_attr_prod_ids)

    return list(cat_set & attr_set), None, None

def landingpage_category_catalog_handler(**kwargs):
    category_id = kwargs.get('category_id', None)

    assert category_id
    cat_qs = Category.objects.filter(is_active=True, pk=category_id)
    cat_and_desc = Category.objects.get_queryset_descendants(cat_qs, True)
    # cat_family = Category.objects.get_queryset_ancestors(cat_and_desc, True)

    cat_slugs = [cat.slug for cat in cat_and_desc]

    summ_qs = CategorySummary.objects.filter(category_slug__in=cat_slugs)

    prod_ids = []
    for summ in summ_qs:
        prod_ids.extend(summ.product_ids.split(','))

    # print prod_ids
    int_prod_ids = [int(prod_id) for prod_id in prod_ids if prod_id]

    return int_prod_ids, None, None

def landingpage_all_catalog_search_handler(**kwargs):
    q = kwargs.get('q', None)
    request = kwargs.get('request', None)

    preferred_vendors_qs = Vendor.objects.filter(status='approved')

    vendor_ids = [v.id for v in preferred_vendors_qs]

    sqs, prod_ids, vp_ids = search2.products3_solr(request, vendor_ids, q)

    return prod_ids, sqs, vp_ids

def get_all_catalog_by_request_type(**kwargs):
    catalog_request_type = kwargs.get('catalog_request_type', None)

    catalog_request_handler_dict = {
        'landingpage_brand_catalog': landingpage_brand_catalog_handler,
        'landingpage_brand_category_catalog': landingpage_brand_category_catalog_handler,
        'landingpage_category_catalog': landingpage_category_catalog_handler,
        'landingpage_catalog_search': landingpage_all_catalog_search_handler,
    }

    catalog_request_handler = catalog_request_handler_dict.get(
        catalog_request_type, None)

    if catalog_request_handler:
        catalog = catalog_request_handler(**kwargs)

    else:
        raise Http404

    return catalog

def apply_filter_to_all_catalog(cat_filter_instances, attr_filter_serializer_dict, prod_ids):
    cat_slugs = []
    for instance in cat_filter_instances:
        if instance.selected:
            cat_slugs.append(instance.slug)

    attr_slugs = []
    attr_value_slug_dict = {}
    for attr_slug, attr_filter_instances in attr_filter_serializer_dict.items():
        for instance in attr_filter_instances:
            if instance.selected:
                if instance.attribute_slug not in attr_slugs:
                    attr_slugs.append(instance.attribute_slug)

                if instance.attribute_slug in attr_value_slug_dict:
                    attr_value_slug_dict[instance.attribute_slug].append(
                        instance.attribute_value_slug)
                else:
                    attr_value_slug_dict[instance.attribute_slug] = [
                        instance.attribute_value_slug]

    if cat_slugs or attr_slugs:
        # prod_set = set(prod_ids)

        cmn_set = set(prod_ids)

        if cat_slugs:
            summ_qs = CategorySummary.objects.filter(
                category_slug__in=cat_slugs, product_count__gt=0)

            cat_prod_ids = []
            for summ in summ_qs:
                tmp_ids = [int(pid) for pid in summ.product_ids.split(',')]
                cat_prod_ids.extend(tmp_ids)

            cat_set = set(cat_prod_ids)

            # apply filter
            cmn_set = cat_set & cmn_set

        if attr_slugs:
            # print vendor_ids
            attr_summ_qs = ProductAttributeSummary.objects.filter(
                attribute_slug__in=attr_slugs, product_count__gt=0)

            attr_prod_ids_dict = {}
            for summ in attr_summ_qs:
                if summ.attribute_slug in attr_value_slug_dict:
                    value_slugs = attr_value_slug_dict[summ.attribute_slug]
                    if summ.attribute_value_slug in value_slugs:
                        tmp_ids = [int(pid)
                                   for pid in summ.product_ids.split(',')]

                        if summ.attribute_slug in attr_prod_ids_dict:
                            attr_prod_ids_dict[
                                summ.attribute_slug].extend(tmp_ids)
                        else:
                            attr_prod_ids_dict[summ.attribute_slug] = tmp_ids
            # print attr_prod_ids_dict

            for attr_slug, attr_prod_ids in attr_prod_ids_dict.items():
                attr_set = set(attr_prod_ids)
                cmn_set = cmn_set & attr_set

        return list(cmn_set)
    else:
        return prod_ids

@api_view(['GET', 'POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def get_all_catalog(request):
    catalog_request_type = request.GET.get('catalog_request_type', None)
    paging = request.GET.get('paging', False)
    apply_filter = request.GET.get('apply_filter', False)
    brand_id = request.GET.get('brand_id', None)
    category_id = request.GET.get('category_id', None)
    q = request.GET.get('q', None)
    sort_order = request.GET.get('sort_order', LATEST_MODIFIED_PRODUCTS_FIRST)

    kwargs = {
        'request': request,
        'catalog_request_type': catalog_request_type,
        'paging': paging,
        'apply_filter': apply_filter,
        'brand_id': brand_id,
        'category_id': category_id,
        'q': q,
        'sort_order': sort_order, }

    prod_ids = []
    cat_filters = []
    attr_filters_dict = {}

    if request.method == 'GET':

        # validate params
        paramSerializer = AllCatalogParamSerializer(data=request.GET)
        if not paramSerializer.is_valid():
            return Response(paramSerializer.errors, status=status.HTTP_400_BAD_REQUEST)

        # get catalog
        prod_ids, sqs, _ = get_all_catalog_by_request_type(**kwargs)

        # get filters based on catalog
        cat_filters, attr_filters_dict = get_all_filters_for_catalog(prod_ids)

    elif request.method == 'POST':

        # validate params
        paramSerializer = AllCatalogParamSerializer(data=request.GET)
        if not paramSerializer.is_valid():
            return Response(paramSerializer.errors, status=status.HTTP_400_BAD_REQUEST)

        filters_dict = request.data.get('filters', None)
        cat_filter_serializer = CategoryFilterSerializer(data=filters_dict.get('category_filters', None),
                                                         context={'request': request}, many=True)
        if not cat_filter_serializer.is_valid():
            return Response(cat_filter_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        cat_filter_instances = cat_filter_serializer.save()

        # validate attr filters ********************
        attr_filter_serializer_dict = {}
        for attr_slug, filters in filters_dict.items():
            if attr_slug == "category_filters":
                pass
            else:
                attr_serializer = ProductAttributeFilterSerializer(data=filters, context={'request': request},
                                                                   many=True)
                if not attr_serializer.is_valid():
                    return Response(attr_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
                attr_filter_instances = attr_serializer.save()
                attr_filter_serializer_dict[attr_slug] = attr_filter_instances
        # print cat_filter_instances
        # print attr_filter_serializer_dict

        # get catalog
        prod_ids, sqs, _ = get_all_catalog_by_request_type(**kwargs)
        # print prod_ids
        # apply filters to catalog
        prod_ids = apply_filter_to_all_catalog(
            cat_filter_instances, attr_filter_serializer_dict, prod_ids)

    # serialize filters ****************
    cat_serializer = CategorySummaryInfoSerializer(
        cat_filters, context={'request': request, }, many=True)

    filter_response = {'category_filters': cat_serializer.data}
    for slug, filters in attr_filters_dict.items():
        attr_serializer = ProductAttributeSummaryInfoSerializer(
            filters, context={'request': request, }, many=True)
        filter_response[slug] = attr_serializer.data

    # serialize catalog ***********************
    if sqs:
        # shd be configured in settings.py
        # sqs_docs = sqs.docs
        # if sqs_docs:
        vps_tmp = []
        for s in sqs:
            if s.get('vendor_product_id'):
                vps_tmp.append(s.get('vendor_product_id'))

        vps_tmp_qs = VendorProduct.objects.filter(id__in=vps_tmp)

        paginator = PageNumberPagination()
        paginator.page_size = 10
        result_page = paginator.paginate_queryset(vps_tmp_qs, request)

        # result_page = [s.object for s in sqs_result_page]

    else:
        catalog = VendorProduct.objects.filter(product__id__in=prod_ids).select_related('vendor') \
            .prefetch_related('product')

        # sorting *****
        if sort_order and sort_order == PRICE_LOW_TO_HIGH:
            catalog = catalog.order_by(
                'product__is_base_product', 'price_excl_tax', )
        elif sort_order and sort_order == DISCOUNT_HIGH_TO_LOW:
            catalog = catalog.order_by('-discount_percent')

        else:
            if catalog:
                catalog = catalog.order_by('-product__modified')

        paginator = PageNumberPagination()
        # shd be configured in settings.py
        paginator.page_size = 10
        result_page = paginator.paginate_queryset(catalog, request)

    # fetch product stock *****************************
    vp_ids = [vp.id for vp in result_page]

    prod_tax_dict = collections.defaultdict(list)
    if result_page:

        p_ids = [vp.product_id for vp in result_page]

        intra_state_taxes = IntraStateTax.objects.filter(
            product_id__in=p_ids).select_related('tax_class')
        # inter_state_taxes =InterStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')

        for t in intra_state_taxes:
            prod_tax_dict[t.product_id].append(t.tax_class)

        for vp in result_page:
            vp.set_tax_classes(prod_tax_dict.get(vp.product_id, []))

    stocksummaries_dict = {}

    if vp_ids:
        # print "in"
        try:

            stocksummaries_dict = dict(ProductStockSummary.objects.filter(
                vendor_product_id__in=vp_ids).values_list('vendor_product_id', 'quantity'))

            # print stocksummaries_dict
        except Exception as e:
            # print e
            logger.exception("error retrieving stock summary")
    # **************************************

    serializer = VendorProductInfoSerializer(
        result_page, context={'request': request, 'stock': stocksummaries_dict}, many=True)

    if request.method == "GET":
        return paginator.get_paginated_response({'filters': filter_response, 'catalog': serializer.data})
    else:
        return paginator.get_paginated_response({'catalog': serializer.data})

def divide_dic(dic):
    dic2 = {}

    # Iterate through the dictionary based on keys.
    for dic_iter in dic:

        # Create a copy of the dictionary list divided by 2.
        list_values = [(x / 2) for x in dic[dic_iter]]

        # Add the dictionary entry to the new dictionary.
        dic2.update({dic_iter: list_values})

    return dic2

# from catalog.models import HomePageConfig,HomePageConfigRow,HomePageMainBanner,PageChunk
# class ConfigRow(serializers.ModelSerializer):

#     class Meta:
#         model = HomePageConfigRow
#         fields = ('row',)

# class Paychenck(serializers.ModelSerializer):

#     class Meta:
#         model = PageChunk
#         fields = ('chunk_type',)

# class MainBanner(serializers.ModelSerializer):

#     page_chunk_items = Paychenck(many=True, read_only=True)
#     class Meta:
#         model = HomePageMainBanner
#         fields = ('config','page_chunk_items')

# class HomePageSerializer(serializers.ModelSerializer):

#     config_rows = ConfigRow(many=True, read_only=True)
#     main_banners = MainBanner(many=True, read_only=True)
#     class Meta:
#         model = HomePageConfig
#         fields = ('height','mobile_view_height',
#                   'sub_banner1_height',
#                   'mobile_view_sub_banner1_height',
#                   'sub_banner2_height',
#                   'mobile_view_sub_banner2_height',
#                   'main_banner_cols',
#                   'sub_banner_cols','config_rows','main_banners')

#     homepage=HomePageConfig.objects.all()

#     serializer = HomePageSerializer(homepage, many=True,context={'request': request})

#     return Response(serializer.data)

def make_pagechunk_json(page_chunk):
    jpage_chunk = ObjDict()

    jpage_chunk.title = page_chunk.title.title()
    jpage_chunk.chunk_type = page_chunk.chunk_type
    jpage_chunk.time_interval_in_secs = page_chunk.time_interval_in_secs
    jpage_chunk.show_in_app_only = page_chunk.show_in_app_only
    jpage_chunk.vendor_id = page_chunk.vendor_id
    jpage_chunk.vendor__slug = page_chunk.vendor__slug
    jpage_chunk.vendor__title = page_chunk.vendor__title
    jpage_chunk.category_id = page_chunk.category_id
    jpage_chunk.category__slug = page_chunk.category__slug
    jpage_chunk.category__name = page_chunk.category__name
    jpage_chunk.brand_id = page_chunk.brand_id
    jpage_chunk.brand__slug = page_chunk.brand__slug
    jpage_chunk.brand__title = page_chunk.brand__title
    jpage_chunk.limit_to = page_chunk.limit_to
    jpage_chunk.id = page_chunk.id

    jpage_chunk.page_chunks = []

    for itm in page_chunk.items:

        jitm = ObjDict()

        jitm.banner_type = itm.banner_type
        jitm.url = None
        if itm.image:
          jitm.url = "/media/" + itm.image
        jitm.vendor_product =None
        if itm.vendor_product:
          jitm.vendor_product = itm.vendor_product.product.title
        jitm.category = itm.category
        jitm.brand = itm.brand
        jitm.vendor = itm.vendor
        jitm.vendor_id = itm.vendor_id
        jitm.vendor_product_id = itm.vendor_product_id
        jitm.category_id = itm.category_id
        jitm.brand_id = itm.brand_id
        jitm.page_chunk_id = itm.page_chunk_id
        jitm.custom_url = itm.custom_url
        jitm.id = itm.id
        jitm.pcb_image = None
        if itm.pcb_image:
          jitm.pcb_image = itm.pcb_image.url
        jitm.product = None
        if itm.product:
          jitm.product = itm.product.title
          jitm.product_slug = itm.product.slug
          # jitm.vendor = itm.product_vendor
        jitm.product_vendor = None
        if itm.product_vendor:
          jitm.vendor_id = itm.product_vendor.id
          jitm.product_vendor = itm.product_vendor.title
        jitm.vp_price = itm.vp_price
        jitm.vp_discounted_price = itm.vp_discounted_price
        jitm.vp_discount_percent = itm.vp_discount_percent
        jitm.product_brand = itm.product_brand

        jpage_chunk.page_chunks.append(jitm)

    return jpage_chunk

@api_view(['GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
def orderthankingyou(request):
    try:
        transaction_id = request.GET.get('tx_id')
        # order = Order.objects.filter(transaction_id=transaction_id,status=Order.COMPLETED)
        order = Order.objects.filter(transaction_id=transaction_id,status=Order.SUBMITTED)
        serializer = OrderSerializer(order,many=True, context={'request': request, })
        order_thank_you_obj = make_order_thank_you()
        data = ObjDict()
        data.thank_page_chunck = []
        if order_thank_you_obj.page_chunk:

            itmm = ObjDict()
            itmm.height = order_thank_you_obj.height
            itmm.mobile_view_height = order_thank_you_obj.mobile_view_height
            itmm.page_chunk = make_pagechunk_json(order_thank_you_obj.page_chunk)
            data.thank_page_chunck.append(itmm)

        json_data = data.dumps()
        response = {
        'orderthank':json.loads(json_data),
        'order':serializer.data
        }
        return Response(response)
    except Exception as e:
        import traceback; traceback.print_exc();
        logger.exception("unexpected error!")
        raise e


@api_view(['GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
def shopbybrand(request):
    try:
        shop_by_brand = make_shop_by_brand(request)
        data = ObjDict()
        data.brand_page_chunck = []
        if shop_by_brand.page_chunk:

            itmm = ObjDict()
            itmm.height = shop_by_brand.height
            itmm.mobile_view_height = shop_by_brand.mobile_view_height
            itmm.page_chunk = make_pagechunk_json(shop_by_brand.page_chunk)
            data.brand_page_chunck.append(itmm)

        json_data = data.dumps()

        return Response(json.loads(json_data))
    except Exception as e:
        import traceback; traceback.print_exc();
        logger.exception("unexpected error!")
        raise e


from objdict import ObjDict
@api_view(['GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
def get_homepage(request):
    home_page = make_homepage_config()
    preferred_vendors = get_pref_vendors(request)
    top_brands = Brand.objects.filter(is_top_brand=True).order_by("title")

    try:

        data = ObjDict()
        data.homebanner = []
        
        banner = ObjDict()
        banner.ban = []

        if home_page:
            banner.height = home_page.height
            banner.mobile_view_height = home_page.mobile_view_height
            banner.sub_banner1_height = home_page.sub_banner1_height
            banner.mobile_view_sub_banner1_height = home_page.mobile_view_sub_banner1_height
            banner.sub_banner2_height = home_page.sub_banner2_height
            banner.mobile_view_sub_banner2_height = home_page.mobile_view_sub_banner2_height
            banner.main_banner_cols = home_page.main_banner_cols
            banner.sub_banner_cols = home_page.sub_banner_cols
            data.homebanner.append(banner)
            if home_page.main_banner:
                data.main_banner = make_pagechunk_json(home_page.main_banner)

            if home_page.side_banner1:

                data.side_banner1 = make_pagechunk_json(home_page.side_banner1)

            if home_page.side_banner2:

                data.side_banner2 = make_pagechunk_json(home_page.side_banner2)

            data.rows = []

            for rw in home_page.rows:

                rww = ObjDict()

                rww.seq_no = rw.seq_no

                rww.row_data = []

                for itm in rw.items:

                    itmm = ObjDict()

                    itmm.row_id = itm.row_id
                    itmm.row__seq_no = itm.row__seq_no
                    # itmm.page_chunk=itm.page_chunk
                    itmm.page_chunk_id = itm.page_chunk_id
                    itmm.seq_no = itm.seq_no
                    itmm.cols = itm.cols
                    itmm.height = itm.height
                    itmm.mobile_view_height = itm.mobile_view_height
                    itmm.align = itm.align

                    itmm.page_chunk = make_pagechunk_json(itm.page_chunk)

                    rww.row_data.append(itmm)

                data.rows.append(rww)

        data.preferred_vendors =[]
        for ven in preferred_vendors:
          vendor = ObjDict()
          vendor.id=ven.id
          vendor.name=ven.title
          vendor.slug=ven.slug
          vendor.logo=None
          if ven.logo:
            vendor.logo=ven.logo.url
          data.preferred_vendors.append(vendor)

        data.top_brands =[]
        for top_brand in top_brands:
          brand = ObjDict()
          brand.id=top_brand.id
          brand.name=top_brand.title
          brand.slug=top_brand.slug
          brand.image=None
          if top_brand.image:
            brand.image=top_brand.image.url
          data.top_brands.append(brand)

        json_data = data.dumps()

        return Response(json.loads(json_data))
    except Exception as e:
        import traceback; traceback.print_exc();
        logger.exception("unexpected error!")
        raise e

class HelpTopicsSerializer2(serializers.ModelSerializer):
    """
    serialier for Brand
    """

    class Meta:
        model = HelpTopic
        fields = ('category', 'view_or_read',
                  'popular_topic', 'question', 'answer')

class HelpSerializer2(serializers.ModelSerializer):
    """
    serialier for vendor
    """
    tracks = HelpTopicsSerializer2(many=True, read_only=True)

    class Meta:
        model = HelpCategory
        fields = ('category', 'tracks')

class CompanyProfileSerializer(serializers.ModelSerializer):
    """
    serialier for vendor
    """
    class Meta:
        model = CompanyProfile
        fields = '__all__'

@api_view(['GET'])
def help_center(request):
    try:

        help_cat = HelpCategory.objects.all()
        company = CompanyProfile.objects.all()
        serializer = HelpSerializer2(help_cat, many=True)

        serializer1 = CompanyProfileSerializer(company, many=True)

        response = {
            'help_center': serializer.data,
            'company_prof': serializer1.data
        }
        return Response(response)
    except Exception as e:
        import traceback; traceback.print_exc();
        logger.exception("unexpected error!")
        raise e



def get_shopby_list_data(request):
    page = request.GET.get("page", 1)
    no_of_products = settings.PRODUCTS_PER_PAGE
    products_found = 0
    cust_category = None
    show_extra_filters = True
    categories = []
    brands = []
    vendors = []

    search_url_full_path = request.get_full_path()
    search_url_full_path = replace_or_delete_query_param(search_url_full_path, {'page': ''}, replace=False, delete=True)
    # append if any other parameters required in url
    search_url = reverse('search_products')
    show_extra_filters_url = "&exf"
    search_url_full_path = replace_or_delete_query_param(search_url_full_path, {'exf': ''}, replace=True, delete=False)

    sort_order = "popularrank"
    instock = "default"
    min_price = "1"
    max_price = "*"
    kwargs = {}

    availability_facet = build_availability_facet()
    sort_facet = build_sort_facet()

    catalog_rank_sort_order = catalog_ranking_sort_order()
    sorting_list = sort_facet.get(sort_order).get('sort')
    sorting_list.insert(0, catalog_rank_sort_order.get('cat'))

    kwargs.update({
        "products_per_page": no_of_products,
        "instock": availability_facet.get(instock).get('instock'),
        "sort": sorting_list,
        "min-price": min_price,
        "max-price": max_price,
        "for_api": 'all_products',
        "page":page,
    })

    data = search2.get_products_solr("*:*", **kwargs)

    vendor_list, categories_list, brand_list, price, discount_percent = build_facet(
    request, search_url_full_path, data, show_extra_filters, categories, brands, vendors)

    return vendor_list,categories_list,brand_list



@api_view(['GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
def category_list(request):
    try:
        vendor_list,categories_list,brand_list=get_shopby_list_data(request)
        category_slugs = [cat.get('slug') for cat in categories_list]
        cat_qs = Category.objects.filter(is_active=True, slug__in=category_slugs)

        cat_and_desc = Category.objects.get_queryset_descendants(cat_qs, True)

        cat_family = Category.objects.get_queryset_ancestors(cat_and_desc, True)

        cat_hier = build_cat_hier(request, cat_family)

        cat_serializer = CategoryInfo2Serializer(cat_hier, context={'request': request, }, many=True)
        return Response({"shop_by_categories": cat_serializer.data,})

        # return JsonResponse(categories_list,safe=False)
    except Exception as e:
        import traceback; traceback.print_exc();
        logger.exception("unexpected error!")
        raise e



# def build_tree(root_cats, parent_child_dict, stock_dict, cat_count_dict={}):
#     tree = []
#     print(cat_count_dict,"build tree")
#     for root_cat in root_cats:
#         product_count = Product.objects.filter(categories__id=root_cat.id).count()
#         if root_cat.id not in parent_child_dict:
#             # it is a leaf node
#             if stock_dict.get(root_cat.id, None):
#                 # print(root_cat.slug, stock_dict.get(root_cat.id, None))
#                 prod_count = cat_count_dict.get(root_cat.id)
#                 tree.append(CategoryInfo2(request.build_absolute_uri(reverse('landing-page-category-catalog', args=[root_cat.id, ])), root_cat.id, [],
#                                   root_cat.name, root_cat.slug, root_cat.description, root_cat.is_active, root_cat.show_in_main_menu, root_cat.menu_order,
#                                   root_cat.show_in_faceted_nav, root_cat.image))
#         else:
#             # it must have  child node
#             children = parent_child_dict.get(root_cat.id, [])
#             # has_stock = stock_dict.get(root_cat.id, None)

#             child_tree = build_tree(children, parent_child_dict, stock_dict, cat_count_dict)
#             print(child_tree,'sssssss')
#             if child_tree:
#                 prod_count = cat_count_dict.get(root_cat.id)
#                 tree.append(CategoryInfo2(request.build_absolute_uri(reverse('landing-page-category-catalog', args=[root_cat.id, ])), root_cat.id, [],
#                                   root_cat.name, root_cat.slug, root_cat.description, root_cat.is_active, root_cat.show_in_main_menu, root_cat.menu_order,
#                                   root_cat.show_in_faceted_nav, root_cat.image))
#     return tree


def build_tree_api(request,root_cats, parent_child_dict, stock_dict, cat_slugs_list=[]):
    tree=[]
    for root_cat in root_cats:
        if root_cat and root_cat.id not in parent_child_dict:
            # it is a leaf node
            if stock_dict.get(root_cat.id, None):
                if root_cat.slug in cat_slugs_list:
                # print(root_cat.slug, stock_dict.get(root_cat.id, None))
                    vendor_slug =None
                    name_with_vendor =None
                    if root_cat.vendor:
                      vendor_slug = root_cat.vendor.slug
                      name_with_vendor ="%s-%s"%(root_cat.name,root_cat.vendor.title)
                    tree.append(CategoryInfo2(request.build_absolute_uri(reverse('landing-page-category-catalog', args=[root_cat.id, ])), root_cat.id, [],
                                  root_cat.name, root_cat.slug, root_cat.description, root_cat.is_active, root_cat.show_in_main_menu, root_cat.menu_order,
                                  root_cat.show_in_faceted_nav, root_cat.image,vendor_slug,name_with_vendor))
        else:
            #it must have  child node
            if root_cat:
                children=parent_child_dict.get(root_cat.id, [])
                child_tree = build_tree_api(request,children, parent_child_dict, stock_dict, cat_slugs_list)
                if child_tree:
                    vendor_slug =None
                    name_with_vendor =None
                    if root_cat.vendor:
                      vendor_slug = root_cat.vendor.slug
                      name_with_vendor ="%s-%s"%(root_cat.name,root_cat.vendor.title)
                    p_cat = CategoryInfo2(request.build_absolute_uri(reverse('landing-page-category-catalog', args=[root_cat.id, ])), root_cat.id, [],
                                      root_cat.name, root_cat.slug, root_cat.description, root_cat.is_active, root_cat.show_in_main_menu, root_cat.menu_order,
                                  root_cat.show_in_faceted_nav, root_cat.image,vendor_slug,name_with_vendor)

                    p_cat.children = child_tree
                    tree.append(p_cat)
    return tree

def make_tree_api(request,cats, stock_dict, cat_slugs_list = []):
    # dict of parent and child nodes
    parent_child_dict = collections.defaultdict(list)
    for c in cats:
        parent_child_dict[c.parent_id].append(c)
    # identify root cats
    root_cats = [cat for cat in cats if not cat.parent ]
    tree = build_tree_api(request,root_cats, parent_child_dict, stock_dict, cat_slugs_list)
    return tree




@api_view(['GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
def category_list_by_vendor(request,vendor_slug):
    try:
        vendor_list,categories_list,brand_list=get_shopby_list_data(request)
        category_slugs = [cat.get('slug') for cat in categories_list]

        # cat_qs = Category.objects.filter(is_active=True, slug__in=category_slugs,vendor__slug=vendor_slug)

        # cat_and_desc = Category.objects.get_queryset_descendants(cat_qs, True)

        # cat_family = Category.objects.get_queryset_ancestors(cat_and_desc, True)
        # print(cat_qs,'aaaaaaa')
        # cat_hier = build_cat_hier(request, cat_qs)

        all_categories_qs = Category.objects.filter(vendor__slug=vendor_slug,is_active=True).select_related('parent')
        stock_dict = {}
        for cat in all_categories_qs:
            if cat.slug in category_slugs:
                stock_dict[cat.id]=True
            else:
                stock_dict[cat.id]=False

        cats_tree = make_tree_api(request,all_categories_qs, stock_dict, category_slugs)

        cat_serializer = CategoryInfo2Serializer(cats_tree, context={'request': request, }, many=True)
        return Response({"vendor_slug":vendor_slug,"shop_by_categories": cat_serializer.data,})

        # return JsonResponse(categories_list,safe=False)
    except Exception as e:
        import traceback; traceback.print_exc();
        logger.exception("unexpected error!")
        raise e

@api_view(['GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
def brand_list_by_vendor(request,vendor_slug):
    try:

        vendor_list,categories_list,brand_list=get_shopby_list_data(request)
        # return JsonResponse(brand_list,safe=False)
        brand_id_list = [brand.get('id') for brand in brand_list]
        brand_qs = Brand.objects.filter(vendor__slug=vendor_slug).order_by('title')
        brand_letters_dict = collections.defaultdict(list)
        data = ObjDict()
        data.vendor_slug = vendor_slug

        for b in brand_qs:
            brand_letters_dict[b.title.title()[0]].append(b)

        data.rows = []
        for start_letter, brands in sorted(brand_letters_dict.items()):
            rww= ObjDict()
            rww.letter= start_letter
            rww.brands=[]
            for b in brands:
                itmm = ObjDict()
                itmm.id=b.id
                itmm.name=b.title
                itmm.slug=b.slug
                itmm.url= request.build_absolute_uri(reverse('landing-page-brand-catalog', args=[b.id, ]))
                itmm.img_url= str(b.image)

                rww.brands.append(itmm)
                # pbrand = PBrand
            data.rows.append(rww)

        json_data = json.dumps(data)
        return Response(json.loads(json_data))

    except Exception as e:
        import traceback; traceback.print_exc();
        logger.exception("unexpected error!")
        raise e

@api_view(['GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
def brand_list(request):
    try:

        vendor_list,categories_list,brand_list=get_shopby_list_data(request)
        # return JsonResponse(brand_list,safe=False)
        brand_id_list = [brand.get('id') for brand in brand_list]
        brand_qs = Brand.objects.filter(id__in=brand_id_list).order_by('title')
        brand_letters_dict = collections.defaultdict(list)
        data = ObjDict()

        for b in brand_qs:
            brand_letters_dict[b.title.title()[0]].append(b)

        data.rows = []
        for start_letter, brands in sorted(brand_letters_dict.items()):
            rww= ObjDict()
            rww.letter= start_letter
            rww.brands=[]
            for b in brands:
                itmm = ObjDict()
                itmm.id=b.id
                itmm.name=b.title
                itmm.slug=b.slug
                itmm.url= request.build_absolute_uri(reverse('landing-page-brand-catalog', args=[b.id, ]))
                itmm.img_url= str(b.image)

                rww.brands.append(itmm)
                # pbrand = PBrand
            data.rows.append(rww)

        json_data = json.dumps(data)
        return Response(json.loads(json_data))

    except Exception as e:
        import traceback; traceback.print_exc();
        logger.exception("unexpected error!")
        raise e


@api_view(['GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
def vendor_list(request):
    try:

        vendor_list,categories_list,brand_list=get_shopby_list_data(request)
        # return JsonResponse(vendor_list,safe=False)
        vendor_id_list = [vendor.get('id') for vendor in vendor_list]
        vendor_qs = Vendor.objects.filter(id__in=vendor_id_list).order_by('title')
        vendor_letters_dict = collections.defaultdict(list)
        data = ObjDict()

        for b in vendor_qs:
            vendor_letters_dict[b.title.title()[0]].append(b)

        data.rows = []
        for start_letter, vendors in sorted(vendor_letters_dict.items()):
            rww= ObjDict()
            rww.letter= start_letter
            rww.vendors=[]
            for b in vendors:
                itmm = ObjDict()
                itmm.id=b.id
                itmm.name=b.title
                itmm.slug=b.slug
                itmm.url= request.build_absolute_uri(reverse('landing-page-vendor-catalog', args=[b.id, ]))
                itmm.img_url= str(b.logo)

                rww.vendors.append(itmm)
            data.rows.append(rww)

        json_data = json.dumps(data)
        return Response(json.loads(json_data))


    except Exception as e:
        import traceback; traceback.print_exc();
        logger.exception("unexpected error!")
        raise e



class WishlistItemSerializer(serializers.ModelSerializer):

    class Meta:
        model = WishlistItem
        fields = ['id', 'vendor_product', 'wishlist', ]

    def create(self, validated_data):
        vendor_product = validated_data.pop('vendor_product')
        wishlist = validated_data.pop('wishlist')
        # user = self.context['request'].user
        vp_id = None
        try:
            vp_id = WishlistItem.objects.get(vendor_product=vendor_product,wishlist=wishlist)
        except:
            pass
        if vp_id:
            raise serializers.ValidationError({'detail':"Product already Exist In Wishlist"})

        wishlist_item = WishlistItem.objects.create(vendor_product=vendor_product,wishlist=wishlist)

        return wishlist_item

def get_wishlist_details(request,item):
    data = ObjDict()
    data.id = item.id
    data.wishlist_id = item.wishlist.id
    data.vendor_product_id = item.vendor_product.id
    vp = VendorProduct.objects.get(id=item.vendor_product.id)
    data.product = vp.product.title
    data.vendor = vp.vendor.title
    data.brand = vp.product.brand
    data.vp_image = "%s" % (vp.product.image)
    data.vp_price = str(vp.price_incl_tax)
    if vp.discount_percent > 0:
        data.vp_discounted_price = str(vp.get_price())
        data.vp_discount_percent = str(vp.get_discount_percent())
    else:
        data.vp_discounted_price = None
        data.vp_discount_percent = None

    return data


@csrf_exempt
@api_view(['GET', 'POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def wish_list(request):
    '''request body=
    {
    "vendor_product":1
    }
    '''

    if request.method == 'GET':
        try:
            wishlist = Wishlist.objects.get(customer=request.user)
            wishlist_item = WishlistItem.objects.filter(wishlist=wishlist)
            data = ObjDict()
            data.rows = []
            for i in wishlist_item:
                itmm = get_wishlist_details(request,i)
                data.rows.append(itmm)
            json_data = json.dumps(data)
            return Response(json.loads(json_data))
        except Wishlist.DoesNotExist:
            return Response({},status=status.HTTP_200_OK)
            # pass
            # msg = {'error':"Wishlist DoesNotExist"}
            # return Response(msg,status=status.HTTP_404_NOT_FOUND)
        
        except Exception as e:
            import traceback; traceback.print_exc();
            logger.exception("unexpected error!")
            raise e

    elif request.method == 'POST':
        try:
            wishlist = Wishlist.objects.get(customer=request.user)
        except Wishlist.DoesNotExist:
            wishlist = Wishlist.objects.create(customer=request.user)
        request.data['wishlist'] = wishlist.id
        # print(request.data,'request')
        serializer = WishlistItemSerializer(data=request.data)
        if serializer.is_valid(raise_exception=True):
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@csrf_exempt
@api_view(['GET', 'PUT', 'DELETE'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def wishlist_detail(request, pk):
    '''request body=
    {
    "vendor_product":1,
    }
    '''
    try:
        wishlist_item = WishlistItem.objects.get(pk=pk,wishlist__customer=request.user)
    except WishlistItem.DoesNotExist:
        return Response(status=status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        try:
            data = get_wishlist_details(request,wishlist_item)
            json_data = json.dumps(data)
            return Response(json.loads(json_data))
        except Exception as e:
            import traceback; traceback.print_exc();
            logger.exception("unexpected error!")
            raise e
      
    elif request.method == 'PUT':
        wishlist = Wishlist.objects.get(customer=request.user)
        request.data['wishlist'] = wishlist.id
        serializer = WishlistItemSerializer(wishlist_item, data=request.data)
        if serializer.is_valid(raise_exception=True):
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    elif request.method == 'DELETE':
        wishlist_item.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)




# @api_view(['GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,BasicAuthentication,SessionAuthentication))
# def wish_list1(request):
#     try:
#         wishlist = Wishlist.objects.get(customer=request.user)

#         wishlist_item = WishlistItem.objects.filter(wishlist=wishlist)
#         data = ObjDict()
#         data.rows = []
#         for i in wishlist_item:
#             itmm = ObjDict()
#             itmm.id = i.id
#             itmm.vendor_product_id = i.vendor_product.id
#             vp = VendorProduct.objects.get(id=i.vendor_product.id)
#             itmm.product = vp.product.title
#             itmm.vendor = vp.vendor.title
#             itmm.brand = vp.product.brand
#             itmm.vp_image = "%s" % (vp.product.image)
#             itmm.vp_price = str(vp.price_incl_tax)
#             if vp.discount_percent > 0:
#                 itmm.vp_discounted_price = str(vp.get_price())
#                 itmm.vp_discount_percent = str(vp.get_discount_percent())
#             else:
#                 itmm.vp_discounted_price = None
#                 itmm.vp_discount_percent = None

#             data.rows.append(itmm)

#         json_data = json.dumps(data)
#         return Response(json.loads(json_data))
#     except Exception as e:
#         import traceback; traceback.print_exc();
#         logger.exception("unexpected error!")
#         raise e


class BrandInfoSerializer(serializers.ModelSerializer):

    class Meta:
        model = Brand
        fields = ('id','title',)

class VendorInfoSerializer(serializers.ModelSerializer):

    class Meta:
        model = Vendor
        fields = ('id','title',)


class ProductDetailSerializer(serializers.ModelSerializer):

    brand_info = BrandInfoSerializer()
    product_categories = serializers.SerializerMethodField()
    attributes = serializers.SerializerMethodField()
    def get_attributes(self, obj):

        attributes = obj.attributes.filter(
            attribute__show_in_right_nav=False).select_related('attribute')
        serializer = ProductAttributeSerializer(
            attributes, many=True, context=self.context)

        return serializer.data

    def get_product_categories(self, obj):

        prd_cats = obj.product_categories.all().select_related('category')

        cats = [prd_cat.category for prd_cat in prd_cats]

        serializer = CategoryInfoSerializer(cats, many=True, context=self.context)

        return serializer.data

    class Meta:
        model = Product
        fields = (
            'id',
            'title',
            'description',
            'slug',
            'detail_description',
            'manufacturer',
            'brand_info',
            'sku',
            'is_active',
            'is_bestseller',
            'is_featured',
            # 'quantity',
            # 'meta_keywords',
            # 'meta_description',
            'cod_not_applicable',
            'image',
            'image2',
            'image3',
            'image4',
            'image_thumbnail',
            'image_thumbnail2',
            'image_thumbnail3',
            'image_thumbnail4',
            'image_caption',
            'weight_in_grams',
            'technical_sheet_filepath',
            'brochure_url',
            'directions_for_use_url',
            'is_base_product',
            'is_a_product_variant',
            'base_product',
            'product_categories',
            'attributes',

        )


class VariantProductSerializer(serializers.ModelSerializer):

    brand_info = BrandInfoSerializer()
    # product_categories = serializers.SerializerMethodField()
    attributes = serializers.SerializerMethodField()
    def get_attributes(self, obj):

        attributes = obj.attributes.filter(
            attribute__show_in_right_nav=False).select_related('attribute')
        serializer = ProductAttributeSerializer(
            attributes, many=True, context=self.context)

        return serializer.data

    class Meta:
        model = Product
        fields = (
            'id',
            'title',
            'slug',
            'detail_description',
            'manufacturer',
            'brand_info',
            'sku',
            'is_active',
            'is_bestseller',
            'is_featured',
            # 'quantity',
            'cod_not_applicable',
            'is_base_product',
            'is_a_product_variant',
            'base_product',
            'attributes',

        )


class VendorProductVariantsSerializer(serializers.ModelSerializer):
    product = VariantProductSerializer()
    vendor = VendorInfoSerializer()
    discounted_price_incl_tax = serializers.SerializerMethodField()
    is_product_in_stock = serializers.SerializerMethodField()

    def get_is_product_in_stock(self, obj):
        qs = obj.stock_summary.all()
        if qs:
            return qs[0].quantity > 0

        return False

    def get_discounted_price_incl_tax(self, obj):
        return obj.get_discounted_price_incl_tax()
  
    class Meta:
        model = VendorProduct
        fields = ('id', 'vendor', 'product', 'price_excl_tax', 'price_incl_tax', 'discount_percent', 'sku', 'is_product_in_stock', 'discounted_price_incl_tax')


class VendorProductDetailPageSerializer(serializers.ModelSerializer):

    product = ProductDetailSerializer()
    vendor = VendorInfoSerializer()
    discounted_price_incl_tax = serializers.SerializerMethodField()
    is_product_in_stock = serializers.SerializerMethodField()
    review_summary = ProductReviewSummarySerializer(many=True)
    product_reviews = serializers.SerializerMethodField()
    variants = serializers.SerializerMethodField()
    price_excl_tax = serializers.SerializerMethodField()
    rating_details = serializers.SerializerMethodField()
    related_prods = serializers.SerializerMethodField()
    similar_prods = serializers.SerializerMethodField()

    def get_variants(self, obj):

        variant_products = None
        # variant_attributes_dict = {}
        variants = None
        user =  self.context['request'].user
        if obj.product.is_base_product or obj.product.is_a_product_variant:
            variant_products = []

            if obj.product.is_base_product:
                variants = VendorProduct.visible.get_visible_vps(user).select_related('product').prefetch_related('vendor').filter(product__base_product=obj.product, vendor=obj.vendor, product__is_active=True, is_active=True)
            else:
                variants = VendorProduct.visible.get_visible_vps(user).select_related('product').prefetch_related('vendor').filter(product__base_product=obj.product.base_product,product__is_a_product_variant=True, vendor=obj.vendor, product__is_active=True, is_active=True)

            # price incl of tax setup chagnes ***********
            if variants:
                prod_tax_dict = collections.defaultdict(list)
                p_ids = [vp.product_id for vp in variants]

                intra_state_taxes = IntraStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')
                # inter_state_taxes =InterStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')

                for t in intra_state_taxes:
                    prod_tax_dict[t.product_id].append(t.tax_class)

                for vp in variants:
                    vp.set_tax_classes(prod_tax_dict.get(vp.product_id, []))

            serializer = VendorProductVariantsSerializer(
                variants, many=True, context=self.context)
            return serializer.data
        else:
            variants = []

        return variants

    def get_product_reviews(self, obj):
        queryset = obj.reviews.filter(is_approved=True)
        # if 'request' in self.context:
        #     queryset = queryset.filter(author=self.context['request'].user)
        serializer = ProductReviewSerializer(
            queryset, many=True, context=self.context)
        return serializer.data

    def get_is_product_in_stock(self, obj):
        qs = obj.stock_summary.all()
        if qs:
            return qs[0].quantity > 0

        return False

    def get_price_excl_tax(self, obj):

        # tax setup *****
        intra_state_taxes = IntraStateTax.objects.filter(
            product_id=obj.product_id).select_related('tax_class')
        # inter_state_taxes =InterStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')

        tax_classes = []
        if intra_state_taxes:
            tax_classes = [t.tax_class for t in intra_state_taxes]

        obj.set_tax_classes(tax_classes)

        return obj.get_price_excl_tax()

    def get_product_average_rating(self, obj):
        qs = obj.review_summary.all()
        if qs:
            return "This Product has an average rating of %s " % ()
        return "Product not yet rated."

    def get_discounted_price_incl_tax(self, obj):
        return obj.get_discounted_price_incl_tax()

    def get_rating_details(self, obj):
        # print(obj,obj.product ,obj.product.id,obj.product.title,"jjj")

        # vpid = VendorProduct.objects.get(product_id=obj.product.id)
        # print(vpid,vpid.id, 'dddddddddddddd')
        rating_detail = []
        queryset = obj.reviews.filter(is_approved=True)
        for i in queryset:
          # print(i.rating, i.user)
          rating_detail.append(i.rating)
        data = dict(Counter(rating_detail))
        rating_details = data

        return rating_details

    def get_related_prods(self, obj):
        # vendor_product_data = VendorProduct.objects.get(product_id=obj.product.id)
        vpid = None
        products_type = "related"
        # vendor_product = None
        category = None
        category_slug = None
        vendor_slug = None
        row_title = ''

        products = []

        extra_kwargs = {'products_type': products_type}

        cust_category = None
        # Customer category related discount
        user = None
        request = self.context.get("request")

        if request.user.is_authenticated and not request.user.is_staff and not request.user.is_superuser:
          cust = UserProfile.objects.select_related('customer_cat').get(user=request.user)
          cust_category = cust.customer_cat
          # print(cust_category,"gggggg")

        if request.method == 'GET':
            # vpid = vendor_product_data.id
            products_type = request.GET.get('products')

            # vendor_product = get_object_or_404(VendorProduct, pk=vpid)

            exclude_product_fq = '-vendor_product_id:%s' % obj.id

            extra_kwargs['exclude_product_fq'] = exclude_product_fq

            category_qs = obj.product.categories.all()

            q = '*:*'
            if category_qs.count() > 0:
                category = category_qs.first()
                category_slug = category.slug


            # print(category_qs)
            # if products_type == 'related':
            q = 'vendor_product_id:%s' % obj.id
            if settings.ECOMM_COUNTRY == "UK":
                row_title = 'Products related to this item'
                extra_kwargs['mlt_field_list'] = 'product_title,price,score'
            else:
                row_title = 'Products related to this item'
                if category:
                    extra_kwargs['category'] = '-product_categories_ids:%s' % category.id
                extra_kwargs['mlt_field_list'] = 'product_title,product_categories,price,score'

                # q = 'vendor_product_id:%s' % vendor_product.id
                # if settings.ECOMM_COUNTRY == "UK":
                #     row_title = 'Products related to this item'
                #     extra_kwargs['mlt_field_list'] = 'product_title,price,score'
                # else:
                #     row_title = 'Products related to this item'
                #     if category:
                #         extra_kwargs['category'] = '-product_categories_ids:%s' % category.id
                #     extra_kwargs['mlt_field_list'] = 'product_title,product_categories,price,score'

            data = search.get_more_like_this_products_solr(q, **extra_kwargs)

            response = data.get('response')
            if response:
                products = build_products(request, cust_category, data)

        return products

    def get_similar_prods(self, obj):
        # vendor_product_data = VendorProduct.objects.get(product_id=obj.product.id)
        vpid = None
        products_type = "similar"
        vendor_product = None
        category = None
        category_slug = None
        vendor_slug = None
        row_title = ''

        products = []

        extra_kwargs = {'products_type': products_type}

        cust_category = None
        # Customer category related discount
        user = None
        request = self.context.get("request")

        if request.user.is_authenticated and not request.user.is_staff and not request.user.is_superuser:
          cust = UserProfile.objects.select_related('customer_cat').get(user=request.user)
          cust_category = cust.customer_cat
          # print(cust_category,"gggggg")

        if request.method == 'GET':
            # vpid = vendor_product_data.id
            products_type = request.GET.get('products')

            # vendor_product = get_object_or_404(VendorProduct, pk=vpid)

            exclude_product_fq = '-vendor_product_id:%s' % obj.id

            extra_kwargs['exclude_product_fq'] = exclude_product_fq

            category_qs = obj.product.categories.all()

            q = '*:*'
            if category_qs.count() > 0:
                category = category_qs.first()
                category_slug = category.slug
            # print(category_qs)
            # if products_type == 'similar':
            if settings.ECOMM_COUNTRY == "UK":
                row_title = 'Products related to this category'
            else:
                row_title = 'Products similar to this item'

            if category:
                q = 'product_categories_ids:%s' % category.id
                extra_kwargs['category'] = 'product_categories_ids:%s' % category.id
            extra_kwargs['mlt_field_list'] = 'product_categories,price,score'

            data = search.get_more_like_this_products_solr(q, **extra_kwargs)

            response = data.get('response')
            if response:
                products = build_products(request, cust_category, data)

        return products


    class Meta:
        model = VendorProduct
        fields = ('id', 'vendor', 'product', 'price_excl_tax', 'price_incl_tax', 'discount_percent', 'sku', 'is_product_in_stock', 'discounted_price_incl_tax', 'review_summary', 'product_reviews', 'variants','rating_details','similar_prods','related_prods')




class OtherVpsSerializer(serializers.ModelSerializer):
    # product = ProductDetailSerializer()
    vendor = VendorInfoSerializer()
    discounted_price_incl_tax = serializers.SerializerMethodField()
    is_product_in_stock = serializers.SerializerMethodField()
    product_id = serializers.SerializerMethodField()

    def get_is_product_in_stock(self, obj):
        qs = obj.stock_summary.all()
        if qs:
            return qs[0].quantity > 0

        return False

    def get_discounted_price_incl_tax(self, obj):
        return obj.get_discounted_price_incl_tax()

    def get_product_id(self, obj):
        return obj.product.id

    class Meta:
        model = VendorProduct
        fields = ('id', 'vendor', 'product_id', 'price_excl_tax', 'price_incl_tax', 'discount_percent', 'is_product_in_stock', 'discounted_price_incl_tax',)



@api_view(['GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
def product_detail_page(request, pk):

    cust_category = None
    if request.user.is_authenticated and not request.user.is_staff and not request.user.is_superuser:
        cust = UserProfile.objects.select_related('customer_cat').get(user=request.user)
        cust_category = cust.customer_cat

    try:
        vendor_product = VendorProduct.objects.select_related('product').select_related('vendor').get(id=pk)

        product_slug = vendor_product.product.slug
        vendor_slug = vendor_product.vendor.slug

        v_stocks = ProductStockSummary.objects.filter(vendor_product__product__slug=product_slug, quantity__gt=0, vendor_product__vendor__status='approved').select_related(
            'vendor_product__vendor').select_related('vendor_product')

        other_vps = []
        if v_stocks:
            for oth in v_stocks:
                if vendor_slug != oth.vendor_product.vendor.slug and oth.vendor_product not in other_vps:
                    other_vps.append(oth.vendor_product)

            # prod_tax_dict = collections.defaultdict(list)
            # if other_vps:
            #   taxes = IntraStateTax.objects.filter(product__slug=product_slug).select_related('tax_class')
            #   for vp in other_vps:
            #       vp.set_tax_classes([t.tax_class for t in taxes])

            #   vp_ids = [vp.id for vp in other_vps]
            #   # update cust category *****
            #   if cust_category:
            #       cust_cat_pricing_qs = CustomerCategoryPricing.objects.filter(vendor_product_id__in=vp_ids, customer_cat=cust_category)
            #       cust_cat_pricing_dict = {}

            #       for pricing in cust_cat_pricing_qs:
            #           cust_cat_pricing_dict[pricing.vendor_product_id] = pricing.discount_percent

            #       for vp in other_vps:
            #           vp.set_customer_category(cust_cat_pricing_dict.get(vp.id, None))

        else:
            v_stocks = ProductStockSummary.objects.filter(vendor_product__product__slug=product_slug, vendor_product__vendor__status='approved').select_related('vendor_product__vendor')
            if v_stocks and not vendor_slug:
                vendor_slug = v_stocks.first().vendor_product.vendor.slug
            else:
                pass

        serializer = VendorProductDetailPageSerializer(vendor_product, context={'request': request})
        serializer2 = OtherVpsSerializer(other_vps, many=True, context={'request': request})

        response = {
            'vendor_product': serializer.data,
            'other_vps': serializer2.data
        }

        return Response(response)
    except Exception as e:
        import traceback; traceback.print_exc();
        logger.exception("unexpected error!")
        raise e


@api_view(['GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
def auto_complete(request):
    try:
        url_dict = HAYSTACK_CONNECTIONS.get('default')
        url = url_dict.get('URL')
        path_url = '/select'
        full_url = url + path_url
        headers = {'content-type': "application/json"}
        q = '*:*'
        params = {
            "q": '*:*',
            'fl': 'product_title,vendor_product_id,vendor_slug',
            "rows": "100000",
        }
        response = requests.get(full_url, params=params,
                                headers=headers, auth=(SOLR_USER, SOLR_PASS))
        data = json.loads(response.content.decode('utf-8'))
        suggest = data.get('response', None)
        suggest1 = suggest.get('docs', None)
        # suggest2 = []
        # for i in suggest1:
        #     # for j in i.get('product_title', None):
        #     suggest2.append(
        #         {'product': i.get('product_title'), 'vendor_product_id': i.get('vendor_product_id')})

        the_data = json.dumps({
            'suggestions': suggest1
        })

        return HttpResponse(the_data, content_type='application/json')
    except Exception as e:
        import traceback; traceback.print_exc();
        logger.exception("unexpected error!")
        raise e


@api_view(['GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
def vendor_auto_complete(request,vendor_slug):
    try:
        
        vendor = Vendor.objects.get(slug=vendor_slug)

        filter_query = []
        vendor_filter = ','.join(['exists(query(vendor_id:%s))' % vendor.id])
        filter_query.append("(%s)" % vendor_filter)

        url_dict = HAYSTACK_CONNECTIONS.get('default')
        url = url_dict.get('URL')
        path_url = '/select'
        full_url = url + path_url
        headers = {'content-type': "application/json"}
        q = '*:*'
        params = {
            "q": '*:*',
            'fl': 'product_title,vendor_product_id,vendor_slug',
            'fq': filter_query,
            "rows": "100000",
        }


        response = requests.get(full_url, params=params,
                                headers=headers, auth=(SOLR_USER, SOLR_PASS))
        data = json.loads(response.content)
        suggest = data.get('response', None)
        suggest1 = suggest.get('docs', None)
        # suggest2 = []
        # for i in suggest1:
        #     # for j in i.get('product_title', None):
        #     suggest2.append(
        #         {'product': i.get('product_title'), 'vendor_product_id': i.get('vendor_product_id')})

        the_data = json.dumps({
            'suggestions': suggest1
        })

        return HttpResponse(the_data, content_type='application/json')
    except Exception as e:
        import traceback; traceback.print_exc();
        logger.exception("unexpected error!")
        raise e

# landing pages catalog****************************************
def landing_page_rows(request,page_config):
     
      data = ObjDict()
      data.rows = []
      if page_config:
          for rw in page_config.rows:
              rww = ObjDict()

              rww.seq_no = rw.seq_no

              rww.row_items = []

              for itm in rw.items:

                  itmm = ObjDict()

                  itmm.row_id = itm.row_id
                  itmm.row__seq_no = itm.row__seq_no
                  # itmm.page_chunk=itm.page_chunk
                  itmm.page_chunk_id = itm.page_chunk_id
                  itmm.seq_no = itm.seq_no
                  itmm.cols = itm.cols
                  itmm.height = itm.height
                  itmm.mobile_view_height = itm.mobile_view_height
                  itmm.align = itm.align

                  itmm.page_chunk = make_pagechunk_json(itm.page_chunk)

                  rww.row_items.append(itmm)

              data.rows.append(rww)

      return data

from facetednav.viewsets import facetednav,build_facet_api

def get_landing_page_facetednav(request,data,min_price,max_price):
    show_extra_filters = True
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

@api_view(['GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
def landing_page_brand_catalog(request,pk):
    try:
        page = request.GET.get("page", 1)
        no_of_products = settings.PRODUCTS_PER_PAGE
        cust_category = None
        brands = []
        site_name = SITE_NAME
        no_image_placeholder_path = NO_IMAGE_PLACEHOLDER_NAME_200x100

        brand = get_object_or_404(Brand, id=pk)
        brands.append(u'%s' % brand.id)
        # if settings.ECOMM_COUNTRY == "UK":
        # else:
        #     brands.append(u'%s' % brand.title)

        sort_order = "popularrank"
        instock = "default"
        min_price = "1"
        max_price = "*"
        kwargs = {}

        if request.user.is_authenticated and not request.user.is_staff and not request.user.is_superuser:
            cust = UserProfile.objects.select_related(
                'customer_cat').get(user=request.user)
            cust_category = cust.customer_cat

        availability_facet = build_availability_facet()
        sort_facet = build_sort_facet()

        catalog_rank_sort_order = catalog_ranking_sort_order()
        sorting_list = sort_facet.get(sort_order).get('sort')
        sorting_list.insert(0, catalog_rank_sort_order.get('brand'))

        kwargs.update({
            "brands": brands,
            "products_per_page": 30,
            "instock": availability_facet.get(instock).get('instock'),
            "sort": sorting_list,
            "min-price": min_price,
            "max-price": max_price,
            "for_api": 'all_products',
            "page":page,
        })
        data = search2.get_products_solr("*:*", **kwargs)
        products = build_products(request, cust_category, data)
        paginator = LimitOffsetPagination()

        # paginator.page_size = 10
        result_page = paginator.paginate_queryset(products, request)
        facetednav_data = get_landing_page_facetednav(request,data,min_price,max_price)

        # brand = Brand.objects.get(pk=pk)
        brand_serializer = BrandInfoSerializer1(
        brand, context={'request': request, })
        # brand_page_config = make_page_config('v-home-page', brand.slug, None, None)
        # rows = landing_page_rows(request,brand_page_config)
        # "rows":rows,
        vendor_slug = None
        if brand.vendor:
          vendor_slug = brand.vendor.slug

        result = {
        'vendor_slug':vendor_slug,
        "details":brand_serializer.data,
        "products":result_page,
        "facetednav":facetednav_data
        }

        return paginator.get_paginated_response(result)

    except Exception as e:
        import traceback; traceback.print_exc();
        logger.exception("unexpected error!")
        raise e

@api_view(['GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
def landing_page_category_catalog(request,pk):
    try:
        page = request.GET.get("page", 1)
        no_of_products = settings.PRODUCTS_PER_PAGE
        products_found = 0
        cust_category = None
        categories = []
        no_image_placeholder_path = NO_IMAGE_PLACEHOLDER_NAME_200x100
        category = get_object_or_404(Category, id=pk)
        cat_children_ids = []
        cat_children_slugs = []
        ancestors_ids = [c.id for c in category.get_ancestors_qs()]
        for c in category.get_family():
            if c.id not in ancestors_ids:
                cat_children_ids.append(u'%s' % c.id)
                cat_children_slugs.append(c.slug)
        cat_children_ids.append(u'%s' % category.id)
        cat_children_slugs.append(category.slug)

        # cat_children_ids = []
        sort_order = "popularrank"
        instock = "default"
        min_price = "1"
        max_price = "*"
        kwargs = {}

        # Customer category related discount
        if request.user.is_authenticated and not request.user.is_staff and not request.user.is_superuser:
            cust = UserProfile.objects.select_related(
                'customer_cat').get(user=request.user)
            cust_category = cust.customer_cat

        availability_facet = build_availability_facet()
        sort_facet = build_sort_facet()

        catalog_rank_sort_order = catalog_ranking_sort_order()
        sorting_list = sort_facet.get(sort_order).get('sort')
        sorting_list.insert(0, catalog_rank_sort_order.get('cat'))

        kwargs.update({
            "categories": cat_children_ids,
            "products_per_page": no_of_products,
            "instock": availability_facet.get(instock).get('instock'),
            "sort": sorting_list,
            "min-price": min_price,
            "max-price": max_price,
            "for_api": 'all_products',
            "page":page,
        })

        data = search2.get_products_solr("*:*", **kwargs)

        response = data.get('response')

        if products_found > no_of_products:
            show_paginator = True

        products = build_products(request, cust_category, data)
        # paginator = PageNumberPagination()
        paginator = LimitOffsetPagination()

        # paginator.page_size = 10
        result_page = paginator.paginate_queryset(products, request)
        facetednav_data = get_landing_page_facetednav(request,data,min_price,max_price)

        # category = Category.objects.get(pk=pk)
        category_serializer = CategoryInfoSerializer(
        category, context={'request': request, })
        # category_page_config = make_page_config('v-home-page', category.slug, None, None)
        # rows = landing_page_rows(request,category_page_config)
        # "rows":rows,
        vendor_slug = None
        if category.vendor:
          vendor_slug = category.vendor.slug

        result = {
        'vendor_slug':vendor_slug,
        "details":category_serializer.data,
        "products":result_page,
        "facetednav":facetednav_data
        }

        return paginator.get_paginated_response(result)

    except Exception as e:
        import traceback; traceback.print_exc();
        logger.exception("unexpected error!")
        raise e


class VendorInfoSerializer2(serializers.ModelSerializer):

    class Meta:
        model = Vendor
        fields = ('id',
                  'title',
                  "description",
                  "slug",
                  "logo",
                  "punch_line",
                  "addressline1",
                  "addressline2",
                  "zipcode",
                  "phone_number",
                  "state",
                  "city",
                  "locations",)






@api_view(['GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
def landing_page_vendor_catalog(request,pk):
    try:

        page = request.GET.get("page", 1)
        no_of_products = settings.PRODUCTS_PER_PAGE
        cust_category = None
        vendors = []

        site_name = SITE_NAME
        no_image_placeholder_path = NO_IMAGE_PLACEHOLDER_NAME_200x100

        search_categories_tree = None

        vendor = get_object_or_404(Vendor, id=pk)
        vendors.append(u'%s' % vendor.id)
        show_extra_filters_url = "&exf"

        sort_order = "popularrank"
        instock = "default"
        min_price = "1"
        max_price = "*"
        kwargs = {}

        # Customer category related discount
        if request.user.is_authenticated and not request.user.is_staff and not request.user.is_superuser:
            cust = UserProfile.objects.select_related(
                'customer_cat').get(user=request.user)
            cust_category = cust.customer_cat

        availability_facet = build_availability_facet()
        sort_facet = build_sort_facet()

        catalog_rank_sort_order = catalog_ranking_sort_order()
        sorting_list = sort_facet.get(sort_order).get('sort')
        sorting_list.insert(0, catalog_rank_sort_order.get('vendor'))

        kwargs.update({
            "vendors": vendors,
            "products_per_page": no_of_products,
            "instock": availability_facet.get(instock).get('instock'),
            "sort": sorting_list,
            "min-price": min_price,
            "max-price": max_price,
            "for_api": 'all_products',
            "page" : page ,
        })

        data = search2.get_products_solr("*:*", **kwargs)
        response = data.get('response')
        products = build_products(request, cust_category, data)

        # paginator = PageNumberPagination()
        paginator = LimitOffsetPagination()

        # paginator.page_size = 10

        result_page = paginator.paginate_queryset(products, request)

        facetednav_data = get_landing_page_facetednav(request,data,min_price,max_price)
        vendor = Vendor.objects.get(id=pk)
        vendor_serializer = VendorInfoSerializer2(
        vendor, context={'request': request, })
        # vendor_page_config = make_page_config('v-home-page', vendor.slug, None, None)
        # rows = landing_page_rows(request,vendor_page_config)
        # "rows":rows,
        
        result = {
        "details":vendor_serializer.data,
        "products":result_page,
        "facetednav":facetednav_data
        }

        return paginator.get_paginated_response(result)

    except Exception as e:
        import traceback; traceback.print_exc();
        logger.exception("unexpected error!")
        raise e

from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger

@api_view(['GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
def landing_page_catalog_new(request):
    try:

        page = request.GET.get("page", 1)
        no_of_products = settings.PRODUCTS_PER_PAGE
        cust_category = None
        show_extra_filters = True
        vendors = []
        categories = []

        site_name = SITE_NAME
        no_image_placeholder_path = NO_IMAGE_PLACEHOLDER_NAME_200x100

        search_categories_tree = None
        show_extra_filters_url = "&exf"

        sort_order = "popularrank"
        instock = "default"
        min_price = "1"
        max_price = "*"
        kwargs = {}

        # Customer category related discount
        if request.user.is_authenticated and not request.user.is_staff and not request.user.is_superuser:
            cust = UserProfile.objects.select_related(
                'customer_cat').get(user=request.user)
            cust_category = cust.customer_cat

        availability_facet = build_availability_facet()
        sort_facet = build_sort_facet()
       

        catalog_rank_sort_order = catalog_ranking_sort_order()
        sorting_list = sort_facet.get(sort_order).get('sort')
        sorting_list.insert(0, catalog_rank_sort_order.get('vendor'))

        kwargs.update({
            "vendors": vendors,
            "products_per_page": no_of_products,
            "instock": availability_facet.get(instock).get('instock'),
            "sort": sorting_list,
            "min-price": min_price,
            "max-price": max_price,
            "for_api": 'all_products',
            "page" : page ,
        })

        data = search2.get_products_solr("*:*", **kwargs)
        response = data.get('response')
        products = build_products(request, cust_category, data)

        # paginator = PageNumberPagination()
        paginator = LimitOffsetPagination()
        # paginator.page_size = 100
        result_page = paginator.paginate_queryset(products, request)

        facetednav_data = get_landing_page_facetednav(request,data,min_price,max_price)
        result = {
        "products":result_page,
        "facetednav":facetednav_data
        }

        return paginator.get_paginated_response(result)

    except Exception as e:
        import traceback; traceback.print_exc();
        logger.exception("unexpected error!")
        raise e

# landing pages configarations****************************************

@api_view(['GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
def landing_page_category_rows(request, pk):
    try:
        category = Category.objects.get(id=pk)
        category_page_config = make_page_config(
            'cat-home-page', None, category.slug, None)
        data = ObjDict()

        data.rows = []
        if category_page_config:
            for rw in category_page_config.rows:

                rww = ObjDict()

                rww.seq_no = rw.seq_no

                rww.row_items = []

                for itm in rw.items:

                    itmm = ObjDict()

                    itmm.row_id = itm.row_id
                    itmm.row__seq_no = itm.row__seq_no
                    # itmm.page_chunk=itm.page_chunk
                    itmm.page_chunk_id = itm.page_chunk_id
                    itmm.seq_no = itm.seq_no
                    itmm.cols = itm.cols
                    itmm.height = itm.height
                    itmm.mobile_view_height = itm.mobile_view_height
                    itmm.align = itm.align

                    itmm.page_chunk = make_pagechunk_json(itm.page_chunk)

                    rww.row_items.append(itmm)

                data.rows.append(rww)

        json_data = data.dumps()

        return Response(json.loads(json_data))
    except Category.DoesNotExist:
        logger.exception("Category DoesNotExist!")
        msg = {'error':"Category DoesNotExist"}
        return Response(msg,status=status.HTTP_404_NOT_FOUND)
        
    except Exception as e:
        import traceback; traceback.print_exc();
        logger.exception("unexpected error!")
        raise e

@api_view(['GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
def landing_page_brand_rows(request, pk):
    try:
        brand = Brand.objects.get(id=pk)
        brand_page_config = make_page_config(
            'brand-home-page', None, None, brand.slug)
        data = ObjDict()
        data.rows = []
        if brand_page_config:
            for rw in brand_page_config.rows:

                rww = ObjDict()

                rww.seq_no = rw.seq_no

                rww.row_items = []

                for itm in rw.items:

                    itmm = ObjDict()

                    itmm.row_id = itm.row_id
                    itmm.row__seq_no = itm.row__seq_no
                    # itmm.page_chunk=itm.page_chunk
                    itmm.page_chunk_id = itm.page_chunk_id
                    itmm.seq_no = itm.seq_no
                    itmm.cols = itm.cols
                    itmm.height = itm.height
                    itmm.mobile_view_height = itm.mobile_view_height
                    itmm.align = itm.align

                    itmm.page_chunk = make_pagechunk_json(itm.page_chunk)

                    rww.row_items.append(itmm)

                data.rows.append(rww)

        json_data = data.dumps()

        return Response(json.loads(json_data))
    except Brand.DoesNotExist:
        msg = {'error':"Brand DoesNotExist"}
        return Response(msg,status=status.HTTP_404_NOT_FOUND)
        
    except Exception as e:
        import traceback; traceback.print_exc();
        logger.exception("unexpected error!")
        raise e

@api_view(['GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
def landing_page_vendor_rows(request, pk):
    try:
        vendor = Vendor.objects.get(id=pk)
        vendor_page_config = make_page_config(
            'v-home-page', vendor.slug, None, None)
        data = ObjDict()
        data.rows = []
        if vendor_page_config:

            for rw in vendor_page_config.rows:

                rww = ObjDict()

                rww.seq_no = rw.seq_no

                rww.row_items = []

                for itm in rw.items:

                    itmm = ObjDict()

                    itmm.row_id = itm.row_id
                    itmm.row__seq_no = itm.row__seq_no
                    # itmm.page_chunk=itm.page_chunk
                    itmm.page_chunk_id = itm.page_chunk_id
                    itmm.seq_no = itm.seq_no
                    itmm.cols = itm.cols
                    itmm.height = itm.height
                    itmm.mobile_view_height = itm.mobile_view_height
                    itmm.align = itm.align

                    itmm.page_chunk = make_pagechunk_json(itm.page_chunk)

                    rww.row_items.append(itmm)

                data.rows.append(rww)

        json_data = data.dumps()

        return Response(json.loads(json_data))
    except Vendor.DoesNotExist:
        logger.exception("Vendor DoesNotExist!")
        msg = {'error':"Vendor DoesNotExist"}
        return Response(msg,status=status.HTTP_404_NOT_FOUND)
        
    except Exception as e:
        import traceback; traceback.print_exc();
        logger.exception("unexpected error!")
        raise e

@api_view(['POST'])
@permission_classes((IsAuthenticated,))
@authentication_classes((TokenAuthentication,))
def buy_now(request):
    """
    create buy now cart
          {
          "items": [
              {
                "quantity": 1,
                "vendor_product": 2198,
              }
            ]
          }
    """
    if request.method == 'POST':
        cart_id = cart2._generate_cart_id()
        cartitems = request.data.get("items", None)
        serializer = AddCartItemSerializer(data=cartitems, many=True)

        if serializer.is_valid(raise_exception=True):
            serializer.save(cart_id=cart_id, is_buy_now=True,
                            user=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
def get_company_details(request):

    # try:
    if request.method == "GET":
      company_qs = CompanyProfile.objects.all()
      serializer = CompanyProfileSerializer(company_qs,many=True)
      
      return Response(serializer.data)

    # except Exception as e:
    #     import traceback; traceback.print_exc();
    #     logger.exception("unexpected error!")
    #     raise e

@api_view(['GET'])
# @permission_classes((IsAuthenticated,))
# @authentication_classes((TokenAuthentication,))
def get_currency(request):
    try:
        data = ObjDict()
        data.currency = settings.CURRENCY_SYMBOL
        json_data = data.dumps()

        return Response(json.loads(json_data))
    except Exception as e:
        import traceback; traceback.print_exc();
        logger.exception("unexpected error!")
        raise e




@api_view(['GET','POST'])
def service_zipcode_api(request):
    postcode = request.POST.get('user_pref_pincode', None)
    vendor_slug = request.POST.get('vendor', None)
    if request.method == 'POST':
        if settings.ECOMM_COUNTRY == "UK":
            import requests
            data = {}
            postdata = request.data
            postcode = postdata.get('user_pref_pincode', None)
            vendor_slug = postdata.get('vendor', None)
            r = requests.get('https://api.postcodes.io/postcodes/%s/validate' % (postcode,),verify=False)
            is_valid = r.json().get('result')
            if not is_valid:
                data['success'] = False
                data['city'] = ""
                request.session['city'] = ""

                data['message'] = "Invalid postcode  %s" % postcode
                return Response({'result' : data})

            else:
                postcodes_split = str(postcode).split(" ")
                outcode = postcodes_split[0]   


                if not vendor_slug:
                    v_zp = Vendor.objects.filter(all_postcode=True).exists()
                    if not v_zp:
                        v_zp = VendorZipCode.objects.filter(outward_code=outcode,vendor__all_postcode=False)
                else:
                    v_zp = Vendor.objects.filter(slug=vendor_slug,all_postcode=True).exists()
                    if not v_zp:
                        v_zp = VendorZipCode.objects.filter(vendor__slug=vendor_slug, outward_code=outcode,vendor__all_postcode=False)
                    
                if not v_zp:
                    request.session['user_pref_pincode'] = postcode
                    data['success'] = False
                    data['city'] = ""
                    request.session['city'] = ""

                    data['message'] = "Service to  postcode  %s is not available" % postcode
                    return Response({'result' : data})
                else:
                    request.session['user_pref_pincode'] = postcode
                    request.session['city'] = "Bengaluru"
                    data['city'] = "Bengaluru"

                    data['success'] = True
                    data['message'] = "Service to  postcode  %s is available" % postcode
                    return Response({'result' : data})
        else:
            postdata = request.data
            postcode = postdata.get('user_pref_pincode', None)
            vendor_slug = postdata.get('vendor', None)
            if not vendor_slug:
                v_zp = VendorZipCode.objects.filter(zipcode__zipcode=postcode)
            else:
                v_zp = VendorZipCode.objects.filter(vendor__slug=vendor_slug, zipcode__zipcode=postcode)
            data = {}
            if not v_zp:
                if 'user_pref_pincode' in request.session.keys():
                    del request.session['user_pref_pincode']
                data['success'] = False
                data['city'] = ""
                request.session['city'] = ""
                data['message'] = "Service to  pincode  %s is not available" % postcode
                return Response({'result' : data})
            else:
                request.session['user_pref_pincode'] = postcode
                request.session['city'] = "Bengaluru"
                data['success'] = True
                data['message'] = "Service to  pincode  %s is available" % postcode
                return Response({'result' : data})



    else:
        if not vendor_slug:
            v_zp = VendorZipCode.objects.filter(zipcode__zipcode=postcode)
        else:
            v_zp = VendorZipCode.objects.filter(vendor__slug=vendor_slug, zipcode__zipcode=postcode)
        data = {}
        if not v_zp:
            if 'user_pref_pincode' in request.session.keys():
                del request.session['user_pref_pincode']
            data['success'] = False
            data['city'] = ""
            request.session['city'] = ""
            data['message'] = "Service to  pincode  %s is not available" % postcode

            return Response({'result' : data})
        else:
            request.session['user_pref_pincode'] = postcode
            request.session['city'] = "Bengaluru"
            data['success'] = True
            data['message'] = "Service to  pincode  %s is available" % postcode
            return Response({'result' : data})


from django.contrib.flatpages.models import FlatPage 
import re

def cleanhtml(raw_html):
    cleanr = re.compile('<.*?>|&([a-z0-9]+|#[0-9]{1,6}|#x[0-9a-f]{1,6});')
    cleantext = re.sub(cleanr, '', raw_html)
    return cleantext

class FlatPageSerializer(serializers.ModelSerializer):
    content_str = serializers.SerializerMethodField()

    def get_content_str(self,obj):
        content = cleanhtml(obj.content)
        return content

    class Meta:
        model = FlatPage
        fields = ('url','title','content','content_str')

@api_view(['GET'])
def get_flatpages_data(request):
    try:
        flat_pages = FlatPage.objects.all()
        flatpages_data = FlatPageSerializer(flat_pages,many=True)
        return Response({"flatpages":flatpages_data.data})
    except Exception as e:
        import traceback; traceback.print_exc();
        logger.exception("unexpected error!")
        raise e
