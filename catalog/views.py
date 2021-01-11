# coding=utf-8
# coding=utf-8
import collections
import csv
import datetime
import decimal
import json
# import the logging library
import logging
import math
import os
import uuid
# import schedule
import time
from decimal import *
from urllib.parse import urlparse, urlunparse

import attr
import cart
from accounts.models import (CustomerCategoryPricing,
                             CustomerCategoryRewardPoint,
                             CustomerCategoryRewardPointPercentage,
                             RewardPointPercentage, UserProfile)
from cart.cart2 import NotEnoughProductStockWithVendorError, _generate_cart_id
from cart.models import CartItem
from catalog import catalog_helper
from catalog.forms import ProductAddToCartForm, ProductRemoveFromCartForm
from catalog.models import (Brand, Category, City, GmcOldProduct, GmcProduct,
                            HomePageConfig, HomePageMainBanner,
                            HomePageSubBanner1, HomePageSubBanner2,
                            IntraStateTax, OrderThankYouBanner, PageChunk,
                            PageChunkItem, Picture, Product, ProductAttribute,
                            ProductOffer, ProductOfferItem, ProductReview,
                            ProductReviewSummary, ProductStockRecord,
                            ProductStockSummary, ProductVariationAttribute,
                            RowChunk, ShopByBrandBanner, ShopByVendorBanner,
                            StateProvince, Vendor, VendorProduct,DeliveryOption, ZipCode, VendorZipCode,Package)
from myutils.mail_utils import send_mail_util
from catalog.templatetags.catalog_filters import url_delete
from checkout import checkout2
from checkout.models import Order, OrderReturnPolicy
from company.models import CompanyProfile, JumbotronImage, Quote
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.flatpages.models import FlatPage
from django.core.exceptions import ObjectDoesNotExist
from django.db import transaction
from django.db.models import Avg, Case, Count, Q, When
from django.http import (Http404, HttpResponse, HttpResponseBadRequest,
                         HttpResponsePermanentRedirect, HttpResponseRedirect,
                         JsonResponse, QueryDict)
from django.shortcuts import get_object_or_404, redirect, render
from django.template import RequestContext
from django.template.defaultfilters import striptags
from django.urls import reverse
from django.utils.encoding import force_text
from django.utils.http import urlencode
from django.utils.text import slugify
from facetednav.forms import FacetedNavForm
from google_shopping import Merchant
from myecommshop import settings
from myecommshop.settings import (DEFAULT_FALLBACK_CITY, DOMAIN_PREFIX,
                                  SITE_NAME, SITE_URL,USE_SHARED_CATALOG,
                                  NO_IMAGE_PLACEHOLDER_NAME_150x150,
                                  NO_IMAGE_PLACEHOLDER_NAME_200x100,
                                  NO_IMAGE_PLACEHOLDER_NAME_250x250)
from myutils.decimal_utils import round_decimal
from myutils.preffered_vendors import get_pref_vendors
from myutils.views import check_username_is_phone_or_not
from search import search
from search.search import autosuggest_suggester, autosuggest_terms

from .forms import (GmcCustomlabelForm, GmcProductForm, ProductReviewForm,
                    ShoyByVendorForm)
from .models import (CHUNK_TYPES, BrandLandingPageConfig,
                     BrandLandingPageConfigRow, CategoryLandingPageConfig,
                     CategoryLandPageConfigRow, HomePageConfigRow,
                     VendorBrandPageConfig, VendorBrandPageConfigRow,
                     VendorCategoryPageConfig, VendorCategoryPageConfigRow,
                     VendorLandingPageConfig, VendorLandingPageConfigRow)


# from django.contrib.gis.geoip import GeoIP
# import pygeoip

# Get an instance of a logger
logger = logging.getLogger(__name__)

class BannerDisplay(object):
    """docstring for BannerDisplay"""

    def __init__(self, banner, banner_items):
        super(BannerDisplay, self).__init__()
        self.banner = banner
        # self.rangeitems=rangeitems
        self.banner_items = banner_items

# static pages

def page_detail(request, slug):
    site_name = SITE_NAME
    no_image_placeholder_path = NO_IMAGE_PLACEHOLDER_NAME_150x150

    quotes = None
    images = None
    company_profile = CompanyProfile.objects.first()
    if company_profile:
        quotes = Quote.objects.filter(companyprofile_id=company_profile.id)
        images = JumbotronImage.objects.filter(
            companyprofile_id=company_profile.id)

    flatpage = None
    try:
        flatpage = FlatPage.objects.get(url="/%s/" % slug)
    except:
        pass

    context_instance = RequestContext(request)
    context_instance.autoescape = False

    return render(request, 'flatpages/default.html', locals())

def normalize_city(city):
    city_dict = {'Bangalore': 'Bengaluru', }

    if city in city_dict:
        return city_dict[city]
    else:
        return city

#used
def browse_products(request, category_slug=None, brand_slug=None, template_name="catalog/browse.html"):
    # # get preferred vendors **********************************************
    # city = None

    # # print category_slug, brand_slug

    # default_fallback_city = DEFAULT_FALLBACK_CITY

    # brand = None
    # category = None

    # if brand_slug:
    #     try:
    #         brand = Brand.objects.get(slug=brand_slug)
    #     except Brand.DoesNotExist:
    #         pass

    # if category_slug:
    #     try:
    #         category = Category.objects.get(slug=category_slug)
    #     except Category.DoesNotExist:
    #         pass

    # if 'user_pref_city' in request.session:
    #     city = request.session['user_pref_city']
    # elif 'user_city_by_ipaddress' in request.session:
    #     city = request.session['user_city_by_ipaddress']

    # if not city:
    #     city = default_fallback_city
    #     request.session['user_pref_city'] = default_fallback_city

    # if city:
    #     city = normalize_city(city)

    # preferred_vendors = None

    # # if request.user.is_authenticated and request.user.is_staff == False:
    # #     preferred_vendors_qs = UserPreferredVendor.objects.filter(
    # #         user_profile__user=request.user, vendor__status='approved').select_related('vendor')

    # #     if preferred_vendors_qs:
    # #         preferred_vendors = [
    # #             pref_vendor.vendor for pref_vendor in preferred_vendors_qs]
    # #     # preferred_vendors = get_preferred_vendors(request)
    # #     # print(preferred_vendors)

    # # else:

    # if city:
    #     preferred_vendors = Vendor.objects.filter(
    #         locations__name__iexact=city, status='approved')

    # # *********************************************************
    # if not preferred_vendors:
    #     # Currently, there are no vendors in this city. You can purchase from one of the vendors in Bangalore. We are in the process of finding best vendor for your city
    #     # messages.add_message(request, messages.ERROR, 'Currently, there are no vendors in this city. You can purchase from one of the vendors in %s. We are in the process of finding best vendor for your city-%s.' % (default_fallback_city,city ))
    #     city = default_fallback_city
    #     request.session['user_pref_city'] = default_fallback_city
    #     # user_pref_city = default_fallback_city
    #     preferred_vendors = Vendor.objects.filter(
    #         locations__name__iexact=default_fallback_city, status='approved')

    # if not preferred_vendors:
    #     raise Http404("No Preferred Vendors found in city- %s." % city)

    preferred_vendors = get_pref_vendors(request)
    q = None
    new_search_request = None

    vendor_slug = None
    search_text = None
    action_type = None
    post_dict = None
    # q=None

    action_type = None
    search_text = None
    if request.method == 'GET':
        action_type = "init"

        if brand_slug:
            action_type = "brand_nav"
        elif category_slug:
            action_type = "category_nav"

        all_filters_dict, search_cat_summary_dict, \
        search_prod_attr_summary_dict, right_nav_summary_dict, \
        vps, vendor_product_review_dict, page, paginator, page_obj, category_tuple = \
            catalog_helper.get_all_vendor_products(request, preferred_vendors, category_slug=category_slug,
                                                   brand_slug=brand_slug, search_text=search_text,
                                                   action_type=action_type)

        form = FacetedNavForm(all_filters_dict, vendor_slug=vendor_slug,
                              category_dict=search_cat_summary_dict, attribute_dict=search_prod_attr_summary_dict,
                              search_key_word=None, right_nav_dict=right_nav_summary_dict)

    elif request.method == 'POST':
        if "new_search_request" in request.POST and request.POST["new_search_request"] == "yes":
            action_type = "new_search"
            search_text = request.POST["q"]
            q = search_text

            # q= request.POST.get('q', None)
            new_search_request = request.POST.get('new_search_request', None)

        elif "search_key_word" in request.POST and request.POST.get("search_key_word"):
            search_text = request.POST["search_key_word"]
            q = search_text

        all_filters_dict, search_cat_summary_dict, \
        search_prod_attr_summary_dict, right_nav_summary_dict, \
        vps, vendor_product_review_dict, page, paginator, page_obj, category_tuple = \
            catalog_helper.get_all_vendor_products(request, preferred_vendors, category_slug=category_slug,
                                                   brand_slug=brand_slug, search_text=search_text,
                                                   action_type=action_type, post_dict=request.POST)

        form = FacetedNavForm(all_filters_dict, vendor_slug=vendor_slug,
                              category_dict=search_cat_summary_dict, attribute_dict=search_prod_attr_summary_dict,
                              search_key_word=search_text, right_nav_dict=right_nav_summary_dict)

    cat_dict_by_id, cat_parent_dict, cat_tree, cat_tree_list, partial_cat_tree_dict = category_tuple

    return render(request, template_name, locals())

#used
def browse_site_category_land(request, category_slug=None, brand_slug=None,
                              template_name="browse_site_category_land.html"):
    site_name = SITE_NAME
    # no_image_placeholder_path = NO_IMAGE_PLACEHOLDER_NAME_150x150
    no_image_placeholder_path = NO_IMAGE_PLACEHOLDER_NAME_200x100

    category = get_object_or_404(Category, slug=category_slug)

    # banner_item_dict = catalog_helper.get_site_category_banners(category_slug)

    # fetch range produccts **************************************
    # rangeDisplays, range_vendor_product_review_dict = catalog_helper.get_site_category_product_ranges(category_slug)

    # brand_ranges, _ = catalog_helper.get_site_category_brand_ranges(category_slug)

    vendor_slug = None
    cat_page_config = make_page_config('cat-home-page', vendor_slug, category_slug, brand_slug)
    # print(cat_page_config)
    return render(request, template_name, locals())

#used
def browse_site_brand_land(request, category_slug=None, brand_slug=None, template_name="browse_site_brand_land.html"):
    site_name = SITE_NAME

    no_image_placeholder_path = NO_IMAGE_PLACEHOLDER_NAME_200x100

    brand = get_object_or_404(Brand, slug=brand_slug)

    # fetch vendor banners ***************************************************
    # banner_item_dict = catalog_helper.get_site_brand_banners(brand_slug)

    # fetch range produccts **************************************
    # rangeDisplays, range_vendor_product_review_dict = catalog_helper.get_site_brand_product_ranges(brand_slug)

    # cat_ranges, _ = catalog_helper.get_site_brand_category_ranges(brand_slug)

    # page_title = 'Example Store'
    vendor_slug = None
    brand_page_config = make_page_config('brand-home-page', vendor_slug, category_slug, brand_slug)
    # context={
    #     'brand_page_config':brand_page_config,
    #     'site_name':site_name,
    #     'no_image_placeholder_path':no_image_placeholder_path,
    #     'brand':brand,
    #     'banner_item_dict':banner_item_dict,
    #     'banner_item_dict':banner_item_dict,
    #     'rangeDisplays':rangeDisplays,
    #     'range_vendor_product_review_dict':range_vendor_product_review_dict,
    #     'cat_ranges':cat_ranges,
    # }

    return render(request, template_name, locals())

# used ************************************************************************
def index3(request, category_slug=None, brand_slug=None, template_name="landing_page3.html"):
    wishlist_list =[]
    wishlist_items = []
    if request.user.is_authenticated:
        # if request.user.is_staff == False and request.user.is_superuser ==False:
        #     try:
        #         user_profile = UserProfile.objects.get(user=request.user)
        #         request.session['user_pref_pincode'] = user_profile.shipping_zip
        #     except UserProfile.DoesNotExist:
        #         pass

        wishlist_items = WishlistItem.objects.filter(wishlist__customer=request.user)
        
    for wish in wishlist_items:
        wishlist_list.append(wish.vendor_product.product.slug)
    if request.user.username:
        CartItem.objects.filter(user=request.user,is_buy_now=True).delete()
        cart_item_qs=CartItem.objects.filter(user=request.user,is_buy_now=False).order_by('-created')
        cart_id=''
        for cart in cart_item_qs[:1]:
            cart_id= str(cart.cart_id)
        request.session['cart_id'] = cart_id

    site_name = SITE_NAME
    no_image_placeholder_path = NO_IMAGE_PLACEHOLDER_NAME_150x150

    default_fallback_city = DEFAULT_FALLBACK_CITY
    # user_pref_city = None
    user_pref_pincode = ''
    user_city_by_ipaddress = None
    no_vendor_banner_uploaded = "static/dist/images/1366x380_no_image_uploaded.png"

    if request.user.is_authenticated:
        username_is_phone = check_username_is_phone_or_not(request)

    preferred_vendors = get_pref_vendors(request)

    if 'user_pref_pincode' in request.session:
        user_pref_pincode = request.session['user_pref_pincode']
    elif 'user_city_by_ipaddress' in request.session:
        user_city_by_ipaddress = request.session['user_city_by_ipaddress']
    user_profile = None
    if request.user.is_authenticated and request.user.is_staff == False:
        user_profile = UserProfile.objects.get(user__username=request.user.username)

    # banner_item_dict = {}
    # banner_item_dict = catalog_helper.get_site_banners()
    # ***********************************************************************************************

    quotes = None
    images = None
    company_profile = CompanyProfile.objects.first()
    if company_profile:
        quotes = Quote.objects.filter(companyprofile_id=company_profile.id)
        images = JumbotronImage.objects.filter(
            companyprofile_id=company_profile.id)

    # fetch range produccts **************************************

    # rangeDisplays = []
    # range_vendor_product_review_dict = {}
    # rangeDisplays, range_vendor_product_review_dict = catalog_helper.get_site_ranges()

    # cat_ranges, _ = catalog_helper.get_site_category_ranges()
    # brand_ranges, _ = catalog_helper.get_site_brand_ranges()
    # fetch range produccts **************************************

    # show_products = (request.method == "GET" and category_slug) \
    #                 or (request.method == "POST" and "current_category_slug" in request.POST and request.POST[
    #     "current_category_slug"]) \
    #                 or (request.method == "POST" and "new_search_request" in request.POST
    #                     and request.POST.get("new_search_request") == "yes") \
    #                 or (request.method == "POST" and "search_key_word" in request.POST and request.POST.get(
    #     "search_key_word"))

    q = None
    new_search_request = None
    if "new_search_request" in request.POST and request.POST["new_search_request"] == "yes":
        q = request.POST["q"]
        new_search_request = request.POST["new_search_request"]

    top_brands = Brand.objects.filter(is_top_brand=True).order_by("title")

    homepage_config = make_homepage_config()

    # # return HttpResponse(dump, content_type='application/json')
    # data = json.JSONEncoder(homepage_config)
    # print(json.loads(data))
    # print(homepage_config)
    # pay_list=[]
    # for i in homepage_config.rows:
    #     for i in i.items:
    #         pay_list.append(i.page_chunk_id)
    # paychunk=PageChunk.objects.filter(id__in=pay_list)
    # for i in paychunk:
    #     print(i.id)

    context = {
        'wishlist_list':wishlist_list,
        'homepage_config': homepage_config,
        'user_pref_pincode': user_pref_pincode,
        'user_city_by_ipaddress': user_city_by_ipaddress,
        'user_profile': user_profile,
        'top_brands': top_brands,
        'new_search_request': new_search_request,
        'no_vendor_banner_uploaded': no_vendor_banner_uploaded,
        'site_name': site_name,
        'no_image_placeholder_path': no_image_placeholder_path,
        'default_fallback_city': default_fallback_city,
        'preferred_vendors': preferred_vendors,
        'user_profile': user_profile,
        'quotes': quotes,
        'images': images,
    }
    # print(context)
    return render(request, template_name, context)

def make_pagechunks(chunk_types, kwargs):
    def get_vps(vp_ids):
        vps = VendorProduct.objects.filter(id__in=vp_ids).select_related('vendor').select_related('product')
        # take care of base products -- only show if any variants have stock
        base_prod_vp_dict = dict(
            [("%s-%s" % (vp.product_id, vp.vendor_id), vp.id) for vp in vps if vp.product.is_base_product])
        base_prod_ids = [vp.product_id for vp in vps if vp.product.is_base_product]
        variants = VendorProduct.objects.filter(product__base_product_id__in=base_prod_ids, product__is_active=True,
                                                is_active=True).values_list('id', 'product__base_product_id',
                                                                            'vendor_id')
        base_prod_dict = collections.defaultdict(list)
        for v_id, product__base_product_id, vendor_id in variants:
            base_prod_dict["%s-%s" % (product__base_product_id, vendor_id)].append(v_id)
        variant_ids = [v_id for v_id, _, _ in variants]
        range_vps = vp_ids + variant_ids
        # print vp_ids
        stocksummaries_dict = {}
        if range_vps:
            try:
                stocksummaries_dict = dict(ProductStockSummary.objects.filter(
                    vendor_product_id__in=range_vps).values_list('vendor_product_id', 'quantity'))
            except Exception as e:
                logger.exception("error retrieving stock summary")
        # base prods ****
        for prod_id_v_id, base_vars in base_prod_dict.items():
            # base_prod_id, vendor_id=prod_id_v_id.split('-')
            base_prod_has_stock = False
            for v in base_vars:
                st = stocksummaries_dict.get(v)
                if st and st > 0:
                    base_prod_has_stock = True
                    break
            if base_prod_has_stock:
                stocksummaries_dict[base_prod_vp_dict.get(prod_id_v_id)] = 1
            else:
                stocksummaries_dict[base_prod_vp_dict.get(prod_id_v_id)] = 0
        # for calucating price, we need taxes in place ****************************
        prod_tax_dict = collections.defaultdict(list)
        if vps:
            p_ids = [vp.product_id for vp in vps]
            intra_state_taxes = IntraStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')
            for t in intra_state_taxes:
                prod_tax_dict[t.product_id].append(t.tax_class)
            for vp in vps:
                vp.set_tax_classes(prod_tax_dict.get(vp.product_id, []))
        vp_dict = dict([(vp.id, vp) for vp in vps if stocksummaries_dict.get(vp.id, 0) > 0])
        return vp_dict

    @attr.s
    class PPageChunk(object):
        """docstring for PageChunk"""
        title = attr.ib()
        chunk_type = attr.ib()
        time_interval_in_secs = attr.ib()
        show_in_app_only = attr.ib()
        vendor_id = attr.ib()
        vendor__slug = attr.ib()
        vendor__title = attr.ib()
        category_id = attr.ib()
        category__slug = attr.ib()
        category__name = attr.ib()
        brand_id = attr.ib()
        brand__slug = attr.ib()
        brand__title = attr.ib()
        limit_to = attr.ib()
        is_bold = attr.ib()
        is_center = attr.ib()
        font_size = attr.ib()
        id = attr.ib()
        items = attr.ib(default=attr.Factory(list))

    @attr.s
    class PPageChunkItem(object):
        """docstring for PageChunkItem"""
        banner_type = attr.ib()
        image = attr.ib()
        vendor_product = attr.ib()
        category = attr.ib()
        brand = attr.ib()
        vendor = attr.ib()
        vendor_id = attr.ib()
        vendor_product_id = attr.ib()
        category_id = attr.ib()
        brand_id = attr.ib()
        page_chunk_id = attr.ib()
        custom_url = attr.ib()
        pcb_image=attr.ib()
        product=attr.ib()
        product_vendor=attr.ib()
        product_brand=attr.ib()
        vp_price=attr.ib()
        vp_discounted_price=attr.ib()
        vp_discount_percent=attr.ib()

        id = attr.ib()

    # code start here ************

    chunks = PageChunk.timeframed.filter(is_active=True, chunk_type__in=chunk_types).values(
        'id',
        'title',
        'chunk_type',
        'time_interval_in_secs',
        'show_in_app_only',
        'vendor_id',
        'vendor__slug',
        'vendor__title',
        'category_id',
        'category__slug',
        'category__name',
        'brand_id',
        'brand__slug',
        'brand__title',
        # 'is_active',
        'limit_to',
        'is_bold',
        'is_center',
        'font_size',
    )
    if 'vendor' in kwargs.keys():
        vendor = kwargs['vendor']
        chunks = chunks.filter(vendor__id=vendor.id)

    if 'category' in kwargs.keys():
        category = kwargs['category']
        chunks = chunks.filter(category__id=category.id)

    if 'brand' in kwargs.keys():
        brand = kwargs['brand']
        chunks = chunks.filter(brand__id=brand.id)

    chunk_ids = [c.get('id') for c in chunks]
    chunk_items = PageChunkItem.objects.filter(page_chunk_id__in=chunk_ids).values('id', 'page_chunk_id',
                                                                                   'vendor_product_id', 'vendor_id',
                                                                                   'banner_type', 'image',
                                                                                   'category_id', 'brand_id','custom_url')
    chunk_item_dict = collections.defaultdict(list)
    for ci in chunk_items:
        chunk_item_dict[ci.get('page_chunk_id')].append(ci)
    vp_ids = [(ci.get('id'), ci.get('vendor_product_id')) for ci in chunk_items if ci.get('vendor_product_id')]
    vendor_ids = [(ci.get('id'), ci.get('vendor_id')) for ci in chunk_items if ci.get('vendor_id')]
    cat_ids = [(ci.get('id'), ci.get('category_id')) for ci in chunk_items if ci.get('category_id')]
    brand_ids = [(ci.get('id'), ci.get('brand_id')) for ci in chunk_items if ci.get('brand_id')]
    vp_dict = get_vps([vp_id for ci_id, vp_id in vp_ids])
    cats = Category.objects.filter(id__in=[cat_id for ci_id, cat_id in cat_ids])
    cat_dict = dict([(cat.id, cat) for cat in cats])
    brands = Brand.objects.filter(id__in=[brand_id for ci_id, brand_id in brand_ids])
    brand_dict = dict([(brand.id, brand) for brand in brands])
    vendors = Vendor.objects.filter(id__in=[vendor_id for ci_id, vendor_id in vendor_ids])
    vendor_dict = dict([(vendor.id, vendor) for vendor in vendors])
    pc_dict = {}
    for c in chunks:
        items = chunk_item_dict.get(c.get('id'), None)
        its = []
        if items:
            for it in items:
                vp = None
                cat = None
                brand = None
                vendor = None
                custom_url = None
                pcb_image = None
                product = None
                product_vendor = None
                vp_price = None
                product_brand = None
                vp_discounted_price =None
                vp_discount_percent = None
                if it.get('custom_url', None):
                    custom_url = it.get('custom_url')
                vp_id = it.get('vendor_product_id', None)
                if vp_id:
                    vp = vp_dict.get(vp_id, None)
                    vp_ins = VendorProduct.objects.get(id=vp_id)
                    pcb_image = vp_ins.product.image
                    product = vp_ins.product
                    product_vendor=vp_ins.vendor
                    product_brand = vp_ins.product.brand
                    vp_price=vp_ins.get_price_incl_tax()
                    if vp_ins.discount_percent>0:
                        vp_discounted_price=vp_ins.get_price()
                        vp_discount_percent=vp_ins.get_discount_percent()
                cat_id = it.get('category_id', None)
                if cat_id:
                    cat = cat_dict.get(cat_id, None)
                    cat_ins = Category.objects.get(id=cat_id)
                    pcb_image = cat_ins.image
                brand_id = it.get('brand_id', None)
                if brand_id:
                    brand = brand_dict.get(brand_id, None)
                    brand_ins = Brand.objects.get(id=brand_id)
                    pcb_image = brand_ins.image
                vendor_id = it.get('vendor_id', None)
                if vendor_id:
                    vendor = vendor_dict.get(vendor_id, None)
                    v_ins = Vendor.objects.get(id=vendor_id)
                    if not pcb_image:
                        pcb_image = v_ins.logo
                pci = PPageChunkItem(vendor_product=vp, product_brand=product_brand,pcb_image=pcb_image,vp_price=vp_price,vp_discounted_price=vp_discounted_price,vp_discount_percent=vp_discount_percent,product=product,product_vendor=product_vendor,category=cat, brand=brand, vendor=vendor, **it)
                its.append(pci)
        pc = PPageChunk(items=its, **c)
        pc_dict[pc.id] = pc
    return pc_dict

def make_rows(chunk_types, page_chunk_dict, config_instance):
    @attr.s
    class PRow(object):
        """docstring for PRow"""
        seq_no = attr.ib()
        items = attr.ib(default=attr.Factory(list))

    @attr.s
    class PRowChunk(object):
        """docstring for PRowChunk"""
        row_id = attr.ib()
        row__seq_no = attr.ib()
        page_chunk = attr.ib()
        page_chunk_id = attr.ib()
        seq_no = attr.ib()
        cols = attr.ib()
        height = attr.ib()
        mobile_view_height = attr.ib()
        align = attr.ib()
        is_full_width = attr.ib()

    # code starts here ****
    todays_date = datetime.datetime.today()
    config_rows_qs = config_instance.config_rows.all()
    row_list = []
    for config_row in config_rows_qs:
        row_list.append(config_row.row.id)
    # row_chunks=RowChunk.objects.filter(page_chunk__start__lte=todays_date,page_chunk__end__gte=todays_date, page_chunk__chunk_type__in=chunk_types).values('row_id', 'row__seq_no' ,'page_chunk_id', 'seq_no', 'cols', 'height', 'align')
    row_chunks = RowChunk.objects.filter(row__id__in=row_list, page_chunk__start__lte=todays_date,
                                         page_chunk__end__gte=todays_date,
                                         page_chunk__chunk_type__in=chunk_types).values('row_id', 'row__seq_no',
                                                                                        'page_chunk_id', 'seq_no',
                                                                                        'cols', 'height',
                                                                                        'mobile_view_height', 'align','is_full_width')
    r_dict = collections.defaultdict(list)
    for r_chunk in row_chunks:
        r_dict[r_chunk.get('row_id')].append(r_chunk)

    rows = []
    for row_id, r_chunks in r_dict.items():
        row_seq_no = 0
        if r_chunks:
            t_row_chunk = r_chunks[0]
            row_seq_no = t_row_chunk.get('row__seq_no')
        its = []
        for it in r_chunks:
            chunk = page_chunk_dict.get(it.get('page_chunk_id'), None)
            # print("chunk", chunk)
            if chunk:
                its.append(PRowChunk(page_chunk=chunk, **it))
        its = sorted(its, key=lambda pc: pc.seq_no)
        rows.append(PRow(seq_no=row_seq_no, items=its))
    rows = sorted(rows, key=lambda r: r.seq_no)
    return rows

def make_homepage_config():
    @attr.s
    class PHomePageConfig(object):
        """docstring for HomePageConfig"""
        is_full_width = attr.ib()
        height = attr.ib()
        mobile_view_height = attr.ib()
        sub_banner1_height = attr.ib()
        mobile_view_sub_banner1_height = attr.ib()
        sub_banner2_height = attr.ib()
        mobile_view_sub_banner2_height = attr.ib()
        main_banner_cols = attr.ib()
        sub_banner_cols = attr.ib()
        main_banner = attr.ib(default=None)
        side_banner1 = attr.ib(default=None)
        side_banner2 = attr.ib(default=None)
        rows = attr.ib(default=attr.Factory(list))

    # code starts here *********
    cs = HomePageConfig.objects.values('height', 'mobile_view_height', 'mobile_view_sub_banner1_height',
                                       'mobile_view_sub_banner2_height', 'sub_banner1_height', 'sub_banner2_height',
                                       'main_banner_cols', 'sub_banner_cols','is_full_width' )
    config_instance = HomePageConfig.objects.first()
    todays_date = datetime.datetime.today()
    m_banner = HomePageMainBanner.objects.filter(page_chunk__start__lte=todays_date,
                                                 page_chunk__end__gte=todays_date).values_list('page_chunk_id',
                                                                                               flat=True)
    s1_banner = HomePageSubBanner1.objects.filter(page_chunk__start__lte=todays_date,
                                                  page_chunk__end__gte=todays_date).values_list('page_chunk_id',
                                                                                                flat=True)
    s2_banner = HomePageSubBanner2.objects.filter(page_chunk__start__lte=todays_date,
                                                  page_chunk__end__gte=todays_date).values_list('page_chunk_id',
                                                                                                flat=True)
    # print(m_banner)
    # print(s1_banner)
    # print(s2_banner)
    # banner_chunk_ids=m_banner + s1_banner + s2_banner
    # print(cs)
    config = None
    if cs:
        c = cs[0]

        # make page chunks *****
        if settings.ECOMM_COUNTRY =="UK":
            homepage_chunk_types = ['banner', 'custom-banner','brand-range', 'cat-range', 'prod-range','vendor-range']
        else:
            homepage_chunk_types = ['banner', 'custom-banner','brand-range', 'cat-range', 'prod-range']

        page_chunk_dict = make_pagechunks(homepage_chunk_types, {})

        # rows *****
        rows = make_rows(homepage_chunk_types, page_chunk_dict, config_instance)

        # banners *******
        m_banner_chunk_id = None
        s1_banner_chunk_id = None
        s2_banner_chunk_id = None
        if m_banner:
            m_banner_chunk_id = m_banner[0]
        if s1_banner:
            s1_banner_chunk_id = s1_banner[0]
        if s2_banner:
            s2_banner_chunk_id = s2_banner[0]

        config = PHomePageConfig(main_banner=page_chunk_dict.get(m_banner_chunk_id, None),
                                 side_banner1=page_chunk_dict.get(s1_banner_chunk_id, None),
                                 side_banner2=page_chunk_dict.get(s2_banner_chunk_id, None), rows=rows, **c)

    return config

def fetch_site_paged_products(request, category_slug=None, brand_slug=None, page_no=None,
                              template_name="catalog/paged_products.html"):
    # city = None

    # if 'user_pref_city' in request.session:
    #     city = request.session['user_pref_city']
    # elif 'user_city_by_ipaddress' in request.session:
    #     city = request.session['user_city_by_ipaddress']

    # if city:
    #     city = normalize_city(city)

    # preferred_vendors = None

    # # if request.user.is_authenticated and request.user.is_staff == False:
    # #     # preferred_vendors = get_preferred_vendors(request)

    # #     preferred_vendors_qs = UserPreferredVendor.objects.filter(
    # #         user_profile__user=request.user, vendor__status='approved').select_related('vendor')

    # #     if preferred_vendors_qs:
    # #         preferred_vendors = [
    # #             pref_vendor.vendor for pref_vendor in preferred_vendors_qs]

    # # else:

    # if city:
    #     preferred_vendors = Vendor.objects.filter(
    #         locations__name__iexact=city, status='approved')
    preferred_vendors = get_pref_vendors(request)

    # *********************************************************

    search_text = None
    action_type = None
    post_dict = None

    q = None
    # catalog_helper.get_vendor_products(vendor_slug, category_slug, brand_slug, search_text, action_type, post_dict)
    vendor_slug = None
    action_type = None
    search_text = None
    if request.method == 'GET':
        action_type = "init"

        if brand_slug:
            action_type = "brand_nav"
        elif category_slug:
            action_type = "category_nav"

        all_filters_dict, search_cat_summary_dict, \
        search_prod_attr_summary_dict, right_nav_summary_dict, \
        vps, vendor_product_review_dict, page, paginator, page_obj, category_tuple = \
            catalog_helper.get_all_vendor_products(request, preferred_vendors, category_slug=category_slug,
                                                   brand_slug=brand_slug, search_text=search_text,
                                                   action_type=action_type, page_no=page_no)

        form = FacetedNavForm(all_filters_dict, vendor_slug=vendor_slug,
                              category_dict=search_cat_summary_dict, attribute_dict=search_prod_attr_summary_dict,
                              search_key_word=None, right_nav_dict=right_nav_summary_dict)

    elif request.method == 'POST':
        if "new_search_request" in request.POST and request.POST["new_search_request"] == "yes":
            action_type = "new_search"
            search_text = request.POST["q"]
            q = search_text
        elif "search_key_word" in request.POST and request.POST.get("search_key_word"):
            search_text = request.POST["search_key_word"]
            q = search_text

        all_filters_dict, search_cat_summary_dict, \
        search_prod_attr_summary_dict, right_nav_summary_dict, \
        vps, vendor_product_review_dict, page, paginator, page_obj, category_tuple = \
            catalog_helper.get_all_vendor_products(request, preferred_vendors, category_slug=category_slug,
                                                   brand_slug=brand_slug, search_text=search_text,
                                                   action_type=action_type, post_dict=request.POST, page_no=page_no)

        form = FacetedNavForm(all_filters_dict, vendor_slug=vendor_slug,
                              category_dict=search_cat_summary_dict, attribute_dict=search_prod_attr_summary_dict,
                              search_key_word=search_text, right_nav_dict=right_nav_summary_dict)

    # print all_filters_dict
    return render(request, template_name, locals())

#not used
def show_site_faceted_nav(request, category_slug=None, brand_slug=None,
                          template_name="catalog/faceted_nav_partial.html"):
    # get preferred vendors **********************************************
    # city = None

    # # print category_slug, brand_slug

    # if 'user_pref_city' in request.session:
    #     city = request.session['user_pref_city']
    # elif 'user_city_by_ipaddress' in request.session:
    #     city = request.session['user_city_by_ipaddress']

    # if city:
    #     city = normalize_city(city)

    # preferred_vendors = None

    # # if request.user.is_authenticated and request.user.is_staff == False:
    # #     # preferred_vendors = get_preferred_vendors(request)

    # #     preferred_vendors_qs = UserPreferredVendor.objects.filter(
    # #         user_profile__user=request.user, vendor__status='approved').select_related('vendor')

    # #     if preferred_vendors_qs:
    # #         preferred_vendors = [
    # #             pref_vendor.vendor for pref_vendor in preferred_vendors_qs]

    # # else:

    # if city:
    #     preferred_vendors = Vendor.objects.filter(
    #         locations__name__iexact=city, status='approved')

    # # *********************************************************

    # if not preferred_vendors:
    #     raise Http404("No Preferred Vendors found.")

    preferred_vendors = get_pref_vendors(request)

    vendor_slug = None
    search_text = None
    action_type = None
    post_dict = None
    q = None

    action_type = None
    search_text = None
    if request.method == 'GET':
        action_type = "init"

        if brand_slug:
            action_type = "brand_nav"
        elif category_slug:
            action_type = "category_nav"

        all_filters_dict, search_cat_summary_dict, \
        search_prod_attr_summary_dict, right_nav_summary_dict, \
        vps, vendor_product_review_dict, page, paginator, page_obj, category_tuple = \
            catalog_helper.get_all_vendor_products(request, preferred_vendors, category_slug=category_slug,
                                                   brand_slug=brand_slug, search_text=search_text,
                                                   action_type=action_type)

        form = FacetedNavForm(all_filters_dict, vendor_slug=vendor_slug,
                              category_dict=search_cat_summary_dict, attribute_dict=search_prod_attr_summary_dict,
                              search_key_word=None, right_nav_dict=right_nav_summary_dict)

    elif request.method == 'POST':
        if "new_search_request" in request.POST and request.POST["new_search_request"] == "yes":
            action_type = "new_search"
            search_text = request.POST["q"]
            q = search_text
        elif "search_key_word" in request.POST and request.POST.get("search_key_word"):
            search_text = request.POST["search_key_word"]
            q = search_text

        all_filters_dict, search_cat_summary_dict, \
        search_prod_attr_summary_dict, right_nav_summary_dict, \
        vps, vendor_product_review_dict, page, paginator, page_obj, category_tuple = \
            catalog_helper.get_all_vendor_products(request, preferred_vendors, category_slug=category_slug,
                                                   brand_slug=brand_slug, search_text=search_text,
                                                   action_type=action_type, post_dict=request.POST)

        form = FacetedNavForm(all_filters_dict, vendor_slug=vendor_slug,
                              category_dict=search_cat_summary_dict, attribute_dict=search_prod_attr_summary_dict,
                              search_key_word=search_text, right_nav_dict=right_nav_summary_dict)

    cat_dict_by_id, cat_parent_dict, cat_tree, cat_tree_list, partial_cat_tree_dict = category_tuple

    return render(request, template_name, locals())

class VendorNotActivatedError(Exception):
    pass

# used
def fetch_vendor_paged_products(request, vendor_slug, category_slug=None, brand_slug=None, page_no=None,
                                template_name="catalog/paged_products.html"):
    if vendor_slug is None:
        raise AttributeError("No Vendor specified in url !")

    vendor = None
    try:

        vendor = Vendor.objects.get(
            slug=vendor_slug, status=Vendor.VENDOR_STATUSES.approved)
    except ObjectDoesNotExist:
        raise VendorNotActivatedError(vendor_slug)

    search_text = None
    action_type = None
    post_dict = None

    q = None
    # catalog_helper.get_vendor_products(vendor_slug, category_slug, brand_slug, search_text, action_type, post_dict)

    action_type = None
    search_text = None
    if request.method == 'GET':
        action_type = "init"

        if brand_slug:
            action_type = "brand_nav"

        elif category_slug:
            action_type = "category_nav"

        all_filters_dict, search_cat_summary_dict, \
        search_prod_attr_summary_dict, right_nav_summary_dict, \
        vps, vendor_product_review_dict, page, paginator, page_obj, category_tuple = \
            catalog_helper.get_vendor_products(request, vendor_slug, category_slug=category_slug, brand_slug=brand_slug,
                                               search_text=search_text, action_type=action_type, page_no=page_no)

        form = FacetedNavForm(all_filters_dict, vendor_slug=vendor_slug,
                              category_dict=search_cat_summary_dict, attribute_dict=search_prod_attr_summary_dict,
                              search_key_word=None, right_nav_dict=right_nav_summary_dict)

    elif request.method == 'POST':
        if "new_search_request" in request.POST and request.POST["new_search_request"] == "yes":
            action_type = "new_search"
            search_text = request.POST["q"]
            q = search_text
        elif "search_key_word" in request.POST and request.POST.get("search_key_word"):
            search_text = request.POST["search_key_word"]
            q = search_text

        all_filters_dict, search_cat_summary_dict, \
        search_prod_attr_summary_dict, right_nav_summary_dict, \
        vps, vendor_product_review_dict, page, paginator, page_obj, category_tuple = \
            catalog_helper.get_vendor_products(request, vendor_slug, category_slug=category_slug, brand_slug=brand_slug,
                                               search_text=search_text, action_type=action_type, post_dict=request.POST,
                                               page_no=page_no)

        form = FacetedNavForm(all_filters_dict, vendor_slug=vendor_slug,
                              category_dict=search_cat_summary_dict, attribute_dict=search_prod_attr_summary_dict,
                              search_key_word=search_text, right_nav_dict=right_nav_summary_dict)

    return render(request, template_name, locals())

#not used
# def show_vendor_faceted_nav(request, vendor_slug, category_slug=None, brand_slug=None,
#                             template_name="catalog/faceted_nav_partial.html"):
#     if vendor_slug is None:
#         raise AttributeError("No Vendor specified in url !")

#     vendor = None
#     try:

#         vendor = Vendor.objects.get(
#             slug=vendor_slug, status=Vendor.VENDOR_STATUSES.approved)
#     except ObjectDoesNotExist:
#         raise VendorNotActivatedError(vendor_slug)

#     search_text = None
#     action_type = None
#     post_dict = None
#     q = None

#     action_type = None
#     search_text = None
#     if request.method == 'GET':
#         action_type = "init"

#         if brand_slug:
#             action_type = "brand_nav"
#         elif category_slug:
#             action_type = "category_nav"

#         all_filters_dict, search_cat_summary_dict, \
#         search_prod_attr_summary_dict, right_nav_summary_dict, \
#         vps, vendor_product_review_dict, page, paginator, page_obj, category_tuple = \
#             catalog_helper.get_vendor_products(request, vendor_slug, category_slug=category_slug, brand_slug=brand_slug,
#                                                search_text=search_text, action_type=action_type)

#         form = FacetedNavForm(all_filters_dict, vendor_slug=vendor_slug,
#                               category_dict=search_cat_summary_dict, attribute_dict=search_prod_attr_summary_dict,
#                               search_key_word=None, right_nav_dict=right_nav_summary_dict)

#     elif request.method == 'POST':
#         if "new_search_request" in request.POST and request.POST["new_search_request"] == "yes":
#             action_type = "new_search"
#             search_text = request.POST["q"]
#             q = search_text
#         elif "search_key_word" in request.POST and request.POST.get("search_key_word"):
#             search_text = request.POST["search_key_word"]
#             q = search_text

#         all_filters_dict, search_cat_summary_dict, \
#         search_prod_attr_summary_dict, right_nav_summary_dict, \
#         vps, vendor_product_review_dict, page, paginator, page_obj, category_tuple = \
#             catalog_helper.get_vendor_products(request, vendor_slug, category_slug=category_slug, brand_slug=brand_slug,
#                                                search_text=search_text, action_type=action_type, post_dict=request.POST)

#         form = FacetedNavForm(all_filters_dict, vendor_slug=vendor_slug,
#                               category_dict=search_cat_summary_dict, attribute_dict=search_prod_attr_summary_dict,
#                               search_key_word=search_text, right_nav_dict=right_nav_summary_dict)

#     cat_dict_by_id, cat_parent_dict, cat_tree, cat_tree_list, partial_cat_tree_dict = category_tuple

#     return render(request, template_name, locals())

#not used
# def show_vendor_catalog3(request, vendor_slug, category_slug=None, brand_slug=None,
#                          template_name="catalog/vendor3.html"):
#     # def get_vendor_products(vendor_slug, category_slug=None, brand_slug=None, search_text=None, action_type=None, post_dict=None):

#     no_image_placeholder_path = NO_IMAGE_PLACEHOLDER_NAME_200x100

#     template_name = "catalog/vendor3.html"
#     if vendor_slug is None:
#         raise AttributeError("No Vendor specified in url !")

#     vendor = None
#     try:

#         vendor = Vendor.objects.get(
#             slug=vendor_slug, status=Vendor.VENDOR_STATUSES.approved)
#         request.session["vendor"] = vendor_slug
#         request.session["vendor_id"] = vendor.id
#     except ObjectDoesNotExist:
#         raise VendorNotActivatedError(vendor_slug)

#     # fetch vendor banners ***************************************************

#     banner_item_dict = catalog_helper.get_vendor_banners(vendor)
#     # *****************************************************************************

#     # fetch range produccts **************************************

#     rangeDisplays, range_vendor_product_review_dict = catalog_helper.get_vendor_ranges(vendor)

#     cat_ranges, _ = catalog_helper.get_vendor_category_ranges(vendor)
#     brand_ranges, _ = catalog_helper.get_vendor_brand_ranges(vendor)

#     page_title = 'Example Store'

#     vendor_slug = vendor_slug
#     vendor_page_config = make_page_config('v-home-page', vendor_slug, category_slug, brand_slug)
#     # print("***************",vendor_page_config)

#     return render(request, template_name, locals())

# used
def browse_vendor_catalog_category_land(request, vendor_slug, category_slug=None, brand_slug=None,
                                        template_name="catalog/browse_vendor_catalog_category_land.html"):
    no_image_placeholder_path = NO_IMAGE_PLACEHOLDER_NAME_200x100

    if vendor_slug is None:
        raise AttributeError("No Vendor specified in url !")

    vendor = None
    try:

        vendor = Vendor.objects.get(
            slug=vendor_slug, status=Vendor.VENDOR_STATUSES.approved)
        request.session["vendor"] = vendor_slug
        request.session["vendor_id"] = vendor.id
    except ObjectDoesNotExist:
        raise VendorNotActivatedError(vendor_slug)

    category = get_object_or_404(Category, slug=category_slug)

    banner_item_dict = catalog_helper.get_vendor_category_banners(vendor, category_slug)

    # fetch range produccts **************************************
    rangeDisplays, range_vendor_product_review_dict = catalog_helper.get_vendor_category_product_ranges(vendor,
                                                                                                        category_slug)

    brand_ranges, _ = catalog_helper.get_vendor_category_brand_ranges(vendor, category_slug)

    page_title = 'Example Store'
    vendor_slug = vendor_slug
    vendor_catalog_category_config = make_page_config('v-cat-home-page', vendor_slug, category_slug, brand_slug)
    # print("sdsddddddddddddddddd", vendor_catalog_category_config)

    return render(request, template_name, locals())

# used
def browse_vendor_catalog_brand_land(request, vendor_slug, category_slug=None, brand_slug=None,
                                     template_name="catalog/browse_vendor_catalog_brand_land.html"):
    no_image_placeholder_path = NO_IMAGE_PLACEHOLDER_NAME_200x100

    if vendor_slug is None:
        raise AttributeError("No Vendor specified in url !")

    vendor = None
    try:

        vendor = Vendor.objects.get(
            slug=vendor_slug, status=Vendor.VENDOR_STATUSES.approved)
        request.session["vendor"] = vendor_slug
        request.session["vendor_id"] = vendor.id
    except ObjectDoesNotExist:
        raise VendorNotActivatedError(vendor_slug)

    brand = get_object_or_404(Brand, slug=brand_slug)

    # fetch vendor banners ***************************************************
    banner_item_dict = catalog_helper.get_vendor_brand_banners(vendor, brand_slug)

    # fetch range produccts **************************************
    rangeDisplays, range_vendor_product_review_dict = catalog_helper.get_vendor_brand_product_ranges(vendor, brand_slug)

    cat_ranges, _ = catalog_helper.get_vendor_brand_category_ranges(vendor, brand_slug)

    page_title = 'Example Store'
    vendor_slug = vendor_slug
    category_slug = None
    vendor_catalog_brand_config = make_page_config('v-brand-home-page', vendor_slug, category_slug, brand_slug)
    return render(request, template_name, locals())

# used
def browse_vendor_catalog(request, vendor_slug, category_slug=None, brand_slug=None,
                          template_name="catalog/browse_vendor_catalog.html"):
    # def get_vendor_products(vendor_slug, category_slug=None, brand_slug=None, search_text=None, action_type=None, post_dict=None):

    no_image_placeholder_path = NO_IMAGE_PLACEHOLDER_NAME_200x100

    # template_name ="catalog/vendor3.html"
    if vendor_slug is None:
        raise AttributeError("No Vendor specified in url !")

    vendor = None
    try:

        vendor = Vendor.objects.get(
            slug=vendor_slug, status=Vendor.VENDOR_STATUSES.approved)
        request.session["vendor"] = vendor_slug
        request.session["vendor_id"] = vendor.id
    except ObjectDoesNotExist:
        raise VendorNotActivatedError(vendor_slug)

    # fetch vendor banners ***************************************************

    banner_item_dict = catalog_helper.get_vendor_banners(vendor)
    # *****************************************************************************

    # fetch range produccts **************************************

    rangeDisplays, range_vendor_product_review_dict = catalog_helper.get_vendor_ranges(vendor)

    cat_ranges, _ = catalog_helper.get_vendor_category_ranges(vendor)
    brand_ranges, _ = catalog_helper.get_vendor_brand_ranges(vendor)

    q = None
    new_search_request = None

    # if "q" in request.POST:
    #     q = request.POST["q"]
    #     new_search_request= request.POST["new_search_request"]

    search_text = None
    action_type = None
    post_dict = None
    # q=None

    action_type = None
    search_text = None
    if request.method == 'GET':
        action_type = "init"

        if brand_slug:
            action_type = "brand_nav"
        elif category_slug:
            action_type = "category_nav"

        all_filters_dict, search_cat_summary_dict, \
        search_prod_attr_summary_dict, right_nav_summary_dict, \
        vps, vendor_product_review_dict, page, paginator, page_obj, category_tuple = \
            catalog_helper.get_vendor_products(request, vendor_slug, category_slug=category_slug, brand_slug=brand_slug,
                                               search_text=search_text, action_type=action_type)

        form = FacetedNavForm(all_filters_dict, vendor_slug=vendor_slug,
                              category_dict=search_cat_summary_dict, attribute_dict=search_prod_attr_summary_dict,
                              search_key_word=None, right_nav_dict=right_nav_summary_dict)

    elif request.method == 'POST':
        if "new_search_request" in request.POST and request.POST["new_search_request"] == "yes":
            action_type = "new_search"
            search_text = request.POST["q"]
            q = search_text
            new_search_request = request.POST["new_search_request"]

        elif "search_key_word" in request.POST and request.POST.get("search_key_word"):
            search_text = request.POST["search_key_word"]
            q = search_text

        all_filters_dict, search_cat_summary_dict, \
        search_prod_attr_summary_dict, right_nav_summary_dict, \
        vps, vendor_product_review_dict, page, paginator, page_obj, category_tuple = \
            catalog_helper.get_vendor_products(request, vendor_slug, category_slug=category_slug, brand_slug=brand_slug,
                                               search_text=search_text, action_type=action_type, post_dict=request.POST)

        form = FacetedNavForm(all_filters_dict, vendor_slug=vendor_slug,
                              category_dict=search_cat_summary_dict, attribute_dict=search_prod_attr_summary_dict,
                              search_key_word=search_text, right_nav_dict=right_nav_summary_dict)

    cat_dict_by_id, cat_parent_dict, cat_tree, cat_tree_list, partial_cat_tree_dict = category_tuple

    page_title = 'Example Store'

    return render(request, template_name, locals())

#not used
# def show_vendor_catalog2(request, vendor_slug, category_slug=None, brand_slug=None,
#                          template_name="catalog/vendor2.html"):
#     # def get_vendor_products(vendor_slug, category_slug=None, brand_slug=None, search_text=None, action_type=None, post_dict=None):

#     if vendor_slug is None:
#         raise AttributeError("No Vendor specified in url !")

#     vendor = None
#     try:

#         vendor = Vendor.objects.get(
#             slug=vendor_slug, status=Vendor.VENDOR_STATUSES.approved)
#         request.session["vendor"] = vendor_slug
#         request.session["vendor_id"] = vendor.id
#     except ObjectDoesNotExist:
#         raise VendorNotActivatedError(vendor_slug)

#     # fetch vendor banners ***************************************************

#     banner_item_dict = catalog_helper.get_vendor_banners(vendor)
#     # *****************************************************************************

#     # fetch range produccts **************************************

#     rangeDisplays, range_vendor_product_review_dict = catalog_helper.get_vendor_ranges(vendor)

#     search_text = None
#     action_type = None
#     post_dict = None

#     # catalog_helper.get_vendor_products(vendor_slug, category_slug, brand_slug, search_text, action_type, post_dict)

#     action_type = None
#     search_text = None
#     if request.method == 'GET':
#         action_type = "init"

#         if brand_slug:
#             action_type = "brand_nav"
#         elif category_slug:
#             action_type = "category_nav"

#         all_filters_dict, search_cat_summary_dict, \
#         search_prod_attr_summary_dict, right_nav_summary_dict, \
#         vps, vendor_product_review_dict, page, paginator, page_obj, category_tuple = \
#             catalog_helper.get_vendor_products(request, vendor_slug, category_slug=category_slug, brand_slug=brand_slug,
#                                                search_text=search_text, action_type=action_type)

#         form = FacetedNavForm(all_filters_dict, vendor_slug=vendor_slug,
#                               category_dict=search_cat_summary_dict, attribute_dict=search_prod_attr_summary_dict,
#                               search_key_word=None, right_nav_dict=right_nav_summary_dict)

#     elif request.method == 'POST':
#         if "new_search_request" in request.POST and request.POST["new_search_request"] == "yes":
#             action_type = "new_search"
#             search_text = request.POST["q"]
#         elif "search_key_word" in request.POST and request.POST.get("search_key_word"):
#             search_text = request.POST["search_key_word"]

#         all_filters_dict, search_cat_summary_dict, \
#         search_prod_attr_summary_dict, right_nav_summary_dict, \
#         vps, vendor_product_review_dict, page, paginator, page_obj, category_tuple = \
#             catalog_helper.get_vendor_products(request, vendor_slug, category_slug=category_slug, brand_slug=brand_slug,
#                                                search_text=search_text, action_type=action_type, post_dict=request.POST)

#         form = FacetedNavForm(all_filters_dict, vendor_slug=vendor_slug,
#                               category_dict=search_cat_summary_dict, attribute_dict=search_prod_attr_summary_dict,
#                               search_key_word=search_text, right_nav_dict=right_nav_summary_dict)

#     page_title = 'Example Store'

#     return render(request, template_name, locals())

#not used
# def show_vendor_catalog(request, vendor_slug, category_slug=None, brand_slug=None,
#                         template_name="catalog/vendor2.html"):
#     # return show_vendor_catalog2(request,vendor_slug, category_slug,brand_slug,template_name)
#     return show_vendor_catalog3(request, vendor_slug, category_slug, brand_slug, template_name)
#     # return show_vendor_faceted_nav(request,vendor_slug, category_slug,brand_slug,template_name)


def get_servicable_vendors(request,vendor_id):
    serviceable = False
    vendor_qs = None
    if Vendor.objects.filter(id=vendor_id,all_postcode=True).exists():
        serviceable = True
    else:
        if 'user_pref_pincode' in request.session:
            user_pref_pincode = request.session['user_pref_pincode']
            if user_pref_pincode:
                # print(Vendor.objects.filter(id=vendor_id,all_postcode=True).exists())
                postcodes_split = str(user_pref_pincode).split(" ")
                outcode = postcodes_split[0]
                serviceable= VendorZipCode.objects.filter(outward_code__iexact=outcode,vendor__id=vendor_id)

    return serviceable

class VariantProduct(object):
    """docstring for VariantProduct"""

    def __init__(self, vendor_product, attributes, stocksummary, form):
        super(VariantProduct, self).__init__()
        self.vendor_product = vendor_product
        self.attributes = attributes
        self.stocksummary = stocksummary
        self.form = form

def buy_product_now(request):
    product_slug = request.GET.get('product_slug', '')
    vendor_id = request.GET.get('vendor_id', '')
    quantity = request.GET.get('quantity', '')
    next_url = request.GET.get('next_url', '')
    # print(next_url)
    if settings.ECOMM_COUNTRY == "UK":
        assert product_slug
        serviceable=get_servicable_vendors(request,vendor_id)
        if not serviceable:
            errors_dict = {}
            e2 = "Product Is Not Serviceable To The Entered Postcode."
            errors_dict['messages'] = e2
            return HttpResponseBadRequest(json.dumps(errors_dict))
        
        cart_id = add_to_cart2(request, product_slug, vendor_id, quantity)
        checkout_url = reverse('show_cart')
        coupon_code = ""
        checkout_url = "%s?%s&coupon_code=%s" % (checkout_url, urlencode({'cart_id': cart_id}), coupon_code)
        # print(checkout_url)
    else:
        if not request.user.is_authenticated:
            # checkout_url =  reverse('login' )
            checkout_url = "%s?next=%s" % (reverse('login'), next_url)

        else:
            assert product_slug

            cart_id = add_to_cart2(request, product_slug, vendor_id, quantity)
            
            checkout_url = checkout2.get_checkout_url(request)
            coupon_code = ""
            checkout_url = "%s?%s&coupon_code=%s" % (checkout_url, urlencode({'cart_id': cart_id}), coupon_code)
        # print(checkout_url)
    data = {
        'success_url': checkout_url,
    }

    return JsonResponse(data)

# @login_required
def add_to_cart2(request, product_slug, vendor_id, quantity):
    if vendor_id == None:
        raise Exception("error: invalid vendor id")
    # fetch the product or return a missing page error
    # p = get_object_or_404(Product, slug=product_slug, vendor_id=vendor_id)
    # check if vendor product exits *************************
    cart_id = _generate_cart_id()
    cart_products = []
    # fetch the product or return a missing page error
    # check if vendor product exits *************************
    vendor_product = None
    try:
        vendor_product = VendorProduct.objects. \
            select_related('product').select_related('vendor'). \
            get(product__slug=product_slug, vendor_id=vendor_id, product__is_active=True, is_active=True)
    except Exception as e:
        raise e
    # validate if enough stock exists for prod to add to cart***
    stock_qs = ProductStockSummary.objects.filter(vendor_product=vendor_product)
    if stock_qs:
        if stock_qs.first().quantity < int(quantity):
            raise NotEnoughProductStockWithVendorError(vendor_product.product, vendor_product.vendor)
        # # check to see if item is already in cart *************
        # if present augument the qty
        # else add the item to cart ***************************

    with transaction.atomic():
        # create and save a new cart item
        ci = CartItem()
        ci.vendor_product = vendor_product
        ci.quantity = quantity
        ci.cart_id = cart_id
        ci.is_buy_now = True
        if request.user.is_authenticated:
            ci.user = request.user
        ci.save()
    return cart_id


def show_product(request, product_slug, template_name="catalog/product2.html"):
    # company_profile = CompanyProfile.objects.first()

    # check whether we are selling this product ??
    wishlist_list =[]
    wishlist_items = []
    if request.user.is_authenticated:
        wishlist_items = WishlistItem.objects.filter(wishlist__customer=request.user)
        
    for wish in wishlist_items:
        wishlist_list.append(wish.vendor_product.product.slug)
    cust_category = None
    if request.user.is_authenticated and not request.user.is_staff and not request.user.is_superuser:
        cust = UserProfile.objects.select_related('customer_cat').get(user=request.user)
        cust_category = cust.customer_cat

    domain_prefix = DOMAIN_PREFIX

    get_object_or_404(Product, slug=product_slug)

    vendor_slug = request.GET.get('vendor_slug', None)
    # if not vendor_slug , figuore out a vendor who has stock***
    # if not vendor_slug:
    v_stocks = ProductStockSummary.objects.filter(vendor_product__product__slug=product_slug, quantity__gt=0,
                                                  vendor_product__vendor__status='approved').select_related(
        'vendor_product__vendor').select_related('vendor_product')
    if v_stocks:
        if not vendor_slug:
            vendor_slug = v_stocks.first().vendor_product.vendor.slug

        # figoure out other vendors selling this prod , who also have stoack ****

        # other_vendor_stocks = v_stocks[1:5]
        # other_vps = [s.vendor_product for s in other_vendor_stocks]
        other_vps = [s.vendor_product for s in v_stocks if not vendor_slug == s.vendor_product.vendor.slug]

        # for calculating price in a performant way ***********
        prod_tax_dict = collections.defaultdict(list)
        if other_vps:
            taxes = IntraStateTax.objects.filter(product__slug=product_slug).select_related('tax_class')
            for vp in other_vps:
                vp.set_tax_classes([t.tax_class for t in taxes])

            vp_ids = [vp.id for vp in other_vps]

            # update cust category *****
            if cust_category:
                cust_cat_pricing_qs = CustomerCategoryPricing.objects.filter(vendor_product_id__in=vp_ids,
                                                                             customer_cat=cust_category)
                cust_cat_pricing_dict = {}

                for pricing in cust_cat_pricing_qs:
                    cust_cat_pricing_dict[pricing.vendor_product_id] = pricing.discount_percent

                for vp in other_vps:
                    vp.set_customer_category(cust_cat_pricing_dict.get(vp.id, None))

    else:
        v_stocks = ProductStockSummary.objects.filter(vendor_product__product__slug=product_slug,
                                                      vendor_product__vendor__status='approved').select_related(
            'vendor_product__vendor')
        if v_stocks and not vendor_slug:
            vendor_slug = v_stocks.first().vendor_product.vendor.slug
        else:
            pass
            # this product is not sold by any vendors ***************

    p = None
    vendor_product = None
    no_image_placeholder_path = NO_IMAGE_PLACEHOLDER_NAME_250x250

    zipcode = None
    try:
        if request.user and request.user.is_authenticated and not request.user.is_staff \
                and not request.user.is_superuser:
            zipcode = ZipCode.objects.filter(zipcode=request.user.userprofile.shipping_zip).first()
        elif 'user_pref_pincode' in request.session:
            zipcode = ZipCode.objects.get(zipcode=request.session['user_pref_pincode'])
        elif 'user_pref_city' in request.session:
            zipcode = ZipCode.objects.filter(city_name__exact=request.session['user_pref_city']).first()
        elif 'user_city_by_ipaddress' in request.session:
            zipcode = ZipCode.objects.filter(city_name__exact=request.session['user_city_by_ipaddress']).first()
    except Exception:
        pass

    try:
        vendor_product = VendorProduct.objects.select_related('product').get(
            vendor__slug=vendor_slug, product__slug=product_slug, product__is_active=True, is_active=True)
        p = vendor_product.product
        vendor_id = vendor_product.vendor_id

        prod_off_ranges = ProductOffer.timeframed.filter(vendor__slug=vendor_slug)
        prod_off_qs = ProductOfferItem.objects.select_related('vendor_product').filter(
            product_offer__in=prod_off_ranges, vendor_product=vendor_product
        )
        if prod_off_qs.count() > 0:
            vendor_product.set_product_on_offer(True)
            vendor_product.set_offer_items(prod_off_qs)

        # tax related setup**************
        intra_state_taxes = IntraStateTax.objects.filter(product_id=vendor_product.product_id).select_related(
            'tax_class')
        tax_classes = []
        if intra_state_taxes:
            tax_classes = [t.tax_class for t in intra_state_taxes]
        vendor_product.set_tax_classes(tax_classes)
        if cust_category:
            cust_cat_pricing_qs = CustomerCategoryPricing.objects.filter(vendor_product_id=vendor_product.id,
                                                                         customer_cat=cust_category)
            cust_cat_pricing_dict = {}

            for pricing in cust_cat_pricing_qs:
                cust_cat_pricing_dict[pricing.vendor_product_id] = pricing.discount_percent

            vendor_product.set_customer_category(cust_cat_pricing_dict.get(vendor_product.id, None))

    except VendorProduct.DoesNotExist:
        raise Http404("")
    # except VendorProduct.MultipleObjectsReturned:
    #     raise Http404("")

    variant_products = None
    variant_attributes_dict = {}
    variants = None
    variant_attributes = None
    variant_prod_ids = None
    variants_stocksummary = None
    variants_stocksummary_dict = {}

    product_variation_attributes = None
    product_variation_attributes_dict = None

    # fetch product variants
    if vendor_product.product.is_base_product or vendor_product.product.is_a_product_variant:
        variant_products = []

        # variants = VendorProduct.objects.select_related('product').prefetch_related( \
        #     'vendor').filter(product__base_product=vendor_product.product, \
        #                      vendor__slug=vendor_slug, product__is_active=True, is_active=True)
        if vendor_product.product.is_base_product:
            variants = VendorProduct.visible.get_visible_vps(request.user).select_related('product').prefetch_related('vendor').filter(product__base_product=vendor_product.product, vendor__slug=vendor_slug, product__is_active=True, is_active=True)
        else:
            variants = VendorProduct.visible.get_visible_vps(request.user).select_related('product').prefetch_related('vendor').filter(product__base_product=vendor_product.product.base_product,product__is_a_product_variant=True, vendor__slug=vendor_slug, product__is_active=True, is_active=True)

        # print("variants",variants)
        # for calculating price in a performant way ***********
        prod_tax_dict = collections.defaultdict(list)
        if variants:
            p_ids = [vp.product_id for vp in variants]

            intra_state_taxes = IntraStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')
            # inter_state_taxes =InterStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')

            for t in intra_state_taxes:
                prod_tax_dict[t.product_id].append(t.tax_class)

            for vp in variants:
                vp.set_tax_classes(prod_tax_dict.get(vp.product_id, []))

            vp_ids = [vp.id for vp in variants]
            # update cust category *****
            if cust_category:
                cust_cat_pricing_qs = CustomerCategoryPricing.objects.filter(vendor_product_id__in=vp_ids,
                                                                             customer_cat=cust_category)
                cust_cat_pricing_dict = {}

                for pricing in cust_cat_pricing_qs:
                    cust_cat_pricing_dict[pricing.vendor_product_id] = pricing.discount_percent

                for vp in variants:
                    vp.set_customer_category(cust_cat_pricing_dict.get(vp.id, None))

        # *******************************************************

        variant_prod_ids = [variant.product_id for variant in variants]
        variant_attributes = ProductAttribute.objects.select_related('attribute').filter(
            product_id__in=variant_prod_ids).order_by('attribute__title')
        variants_stocksummary = ProductStockSummary.objects.filter(
            vendor_product__in=variants)


        if vendor_product.product.is_base_product:

            product_variation_attributes = ProductVariationAttribute.objects.select_related('attribute').filter(product=vendor_product.product).order_by('attribute__title')
        else:

            product_variation_attributes = ProductVariationAttribute.objects.select_related('attribute').filter(product=vendor_product.product.base_product).order_by('attribute__title')



        product_variation_attributes_dict = collections.OrderedDict(
            [(attr.attribute.title, attr) for attr in product_variation_attributes])

        if not product_variation_attributes_dict:
            product_variation_attributes_dict = {}

        attrs = None
        for attr in variant_attributes:
            if attr.attribute.title in product_variation_attributes_dict:
                if attr.product_id in variant_attributes_dict:
                    attrs = variant_attributes_dict[attr.product_id]
                    attrs.append((attr.attribute.title, attr))
                else:
                    attrs = []
                    attrs.append((attr.attribute.title, attr))
                    variant_attributes_dict[attr.product_id] = attrs

        # take care  of missing attributes for some of variants******
        tuple_found = False
        new_attr_list = []
        attr_tuple = None
        for prod_id, attr_list in variant_attributes_dict.items():

            new_attr_list = []
            for k, v in product_variation_attributes_dict.items():
                tuple_found = False
                attr_tuple = (k, None)
                for attr_title, attr in attr_list:
                    if k == attr_title:
                        tuple_found = True
                        attr_tuple = (attr_title, attr)

                new_attr_list.append(attr_tuple)

            variant_attributes_dict[prod_id] = new_attr_list
        # ************************************************

        for stock in variants_stocksummary:

            if stock.vendor_product_id in variants_stocksummary_dict:
                pass
            else:
                variants_stocksummary_dict[stock.vendor_product_id] = stock

        # import pdb; pdb.set_trace()
        attrs = None
        stock = None
        prod_variant_form = None
        for variant in variants:
            attrs = None
            if variant.product_id in variant_attributes_dict:
                attrs = variant_attributes_dict[variant.product_id]

                # print("attrs",attrs)

            stock = None
            if variant.id in variants_stocksummary_dict:
                stock = variants_stocksummary_dict[variant.id]

                if stock and stock.quantity > 0:
                    prod_variant_form = ProductAddToCartForm(
                        label_suffix=':', prefix="%s-%s" % (variant.vendor_id, variant.product.slug))
                    prod_variant_form.fields['product_slug'].widget.attrs[
                        'value'] = variant.product.slug
                    prod_variant_form.fields['vendor_id'].widget.attrs[
                        'value'] = variant.vendor_id
                    variant_products.append(VariantProduct(
                        variant, attrs, stock, prod_variant_form))
    # print(variant_products)

    # is this a variant *************

    stocksummary = None
    try:
        stocksummary = ProductStockSummary.objects.get(vendor_product=vendor_product)
    except ProductStockSummary.DoesNotExist:
        logger.exception(
            "stock has not been entered for vendor product-%s" % vendor_product)

    # attr_opts=AttributeOption.objects.filter(show_in_right_nav=False)
    attributes = p.attributes.filter(attribute__show_in_right_nav=False)
    # attributes = p.productattribute_set.filter(
    #     attribute__show_in_right_nav=False)
    categories = p.categories.all()
    page_title = p.title
    meta_keywords = p.meta_keywords
    meta_description = p.meta_description
    # print(request.POST.get('submit'))

    # need to evaluate the HTTP method.

    if request.method == 'POST':
        # add to cart...create the bound form
        postdata = request.POST.copy()
        form = ProductAddToCartForm(request, postdata)
        # check if posted data is valid
        if form.is_valid():

            # add to cart and redirect to cart page
            cart.cart2.add_to_cart(request)
            # if test cookie worked, get rid of it
            if request.session.test_cookie_worked():
                request.session.delete_test_cookie()

            url = reverse('show_cart')
            return HttpResponseRedirect(url)

        else:
            print(form.errors)
    else:

        form = ProductAddToCartForm(
            label_suffix=':', prefix="%s-%s" % (vendor_id, product_slug))

    form.fields['product_slug'].widget.attrs['value'] = product_slug
    form.fields['vendor_id'].widget.attrs['value'] = vendor_id

    product_review_summary = None
    product_rating = None
    try:
        product_review_summary = ProductReviewSummary.objects.get(
            vendor_product=vendor_product)

        # rating starts from 0-9
        # minus 1 is for correcting this
        product_rating = round(product_review_summary.rating * 2) / 2
    except Exception as e:
        pass

    product_reviews = ProductReview.approved.filter(
        vendor_product=vendor_product, is_approved=True).order_by('-created')
    review_form = ProductReviewForm()
    orderreturnpolicy = None
    if hasattr(vendor_product, 'vendorproductorderreturnpolicy'):
        if vendor_product.vendorproductorderreturnpolicy.return_window > 0:
            orderreturnpolicy = vendor_product.vendorproductorderreturnpolicy
    else:
        orp = None
        orp_qs = OrderReturnPolicy.objects.all()
        if orp_qs.count() > 0:
            orp = orp_qs.first()
        orderreturnpolicy = orp

    product_reward_points = get_product_reward_points(request.user, vendor_product)
    request.session.set_test_cookie()
    # print(variant_products,"ddddddddddd")
    return render(request, "catalog/product2.html", locals())

def product_old_url_to_new_url_redirect_301(request, vendor_slug, product_slug):
    url = SITE_URL + "/product/" + product_slug + "/"
    return HttpResponsePermanentRedirect(url)

@login_required
def add_review(request):
    form = ProductReviewForm(request.POST)

    # print  request.POST
    if form.is_valid():

        review = form.save(commit=False)

        slug = request.POST.get('slug')
        vendor_slug = request.POST.get('vendor_slug')
        order_id = request.POST.get('order_id')

        vendor_product = None
        try:
            vendor_product = VendorProduct.objects.get(
                product__slug=slug, vendor__slug=vendor_slug, product__is_active=True, is_active=True)
        except VendorProduct.DoesNotExist as e:
            raise e

        with transaction.atomic():
            # how many reviews per product per user should we support ?
            review.user = request.user
            review.vendor_product = vendor_product
            review.save()

            # create or update summary
            rating_dict = ProductReview.objects.filter(
                vendor_product=vendor_product, is_approved=True).aggregate(Avg('rating'), Count('rating'))
            # #print rating_dict

            if rating_dict["rating__avg"] == None:
                rating_dict["rating__avg"] = 0

            # print rating_dict
            try:
                review_summary = ProductReviewSummary.objects.get(
                    vendor_product=vendor_product)
                review_summary.rating = rating_dict['rating__avg']
                review_summary.number_of_users = rating_dict['rating__count']
                review_summary.save()

            except Exception as e:
                ProductReviewSummary.objects.create(vendor_product=vendor_product, rating=rating_dict[
                    "rating__avg"], number_of_users=rating_dict["rating__count"])

        # template = "catalog/product_review.html"
        # html = render_to_string(template, {'review': review})
        # response = json.dumps( 'html': html})
        return HttpResponse('Submitted Sucessfully')

    else:
        errors_dict = {}
        if form.errors:
            for error in form.errors:
                e = form.errors[error]
                errors_dict[error] = str(striptags(e))

        return HttpResponseBadRequest(json.dumps(errors_dict))

        # html = form.errors.as_ul()
        # response = json.dumps({'success': 'False', 'html': html})
    # return HttpResponse(response, content_type='application/javascript; charset=utf-8')

def get_basket_count(request,vendor_id,product_slug):
    cart_item_count = 0
    v_prod_id = "%s-%s" % (product_slug, vendor_id)
    vendor_product = VendorProduct.objects.get(product__slug=product_slug,vendor__id=vendor_id)
    cart_items= CartItem.objects.filter(cart_id=cart.cart2._cart_id(request),vendor_product=vendor_product)
    for cart_item in cart_items:
        cart_item_count += cart_item.quantity 

    return cart_item_count


def add_to_cart(request):
    # postdata = request.POST.copy()
    # form = ProductAddToCartForm(request, postdata)

    vendor_id = None
    product_slug = None
    quantity = None
    # print(request.POST,'request.POST')
    for k, v in request.POST.items():
        if k.endswith('vendor_id'):
            vendor_id = v
        if k.endswith('product_slug'):
            product_slug = v
        if k.endswith('quantity'):
            quantity = v

    if vendor_id == None:
        logger.error("Add to cart : vendor_id is empty")
        raise RuntimeError("Add to cart : vendor_id is required !")

    if product_slug == None:
        logger.error("Add to cart : product_slug is empty")
        raise RuntimeError("Add to cart : product_slug is required !")

    if settings.ECOMM_COUNTRY == "UK":
        serviceable=get_servicable_vendors(request,vendor_id)
        if not serviceable:
            errors_dict = {}
            # messages.add_message(request, messages.ERROR, "Product Is Not Serviceable To The Entered Postcode.")
            e2 = "Product Is Not Serviceable To The Entered Postcode."
            errors_dict['messages'] = e2
            return HttpResponseBadRequest(json.dumps(errors_dict))
        
    form = ProductAddToCartForm(request.POST,
                                label_suffix=':', prefix="%s-%s" % (vendor_id, product_slug))

    # check if posted data is valid
    if form.is_valid():

        try:
            cart.cart2.add_to_cart(request, product_slug, vendor_id, quantity)

        except NotEnoughProductStockWithVendorError as e2:
            logger.exception("Unable to add product to cart.")
            errors_dict = {}
            errors_dict["%s-%s-%s" % (vendor_id, product_slug, 'quantity')] = str(e2)

            return HttpResponseBadRequest(json.dumps(errors_dict))
        except Exception as e:
            logger.exception("Unable to add product to cart.")
            errors_dict = {}
            errors_dict["%s-%s-%s" % (vendor_id, product_slug, 'quantity')] = \
                str("Some error occurred. Unable to add product to cart.")

            return HttpResponseBadRequest(json.dumps(errors_dict))

        else:
            html = ''
            messages.add_message(request, messages.INFO, "product added to cart.")

            django_messages = []
            for message in messages.get_messages(request):
                django_messages.append({
                    "level": message.level,
                    "message": message.message,
                    "extra_tags": message.tags,
                })

            basket_item_count = get_basket_count(request,vendor_id,product_slug)
            

            data = {}
            data['html'] = html
            data['success'] = True
            data['basket_item_count'] = basket_item_count
            data['messages'] = django_messages
            response = json.dumps(data)
            return HttpResponse(response)
        finally:
            pass

    else:
        print (form.errors)
        # html = form.errors.as_ul()
        # response = json.dumps({'success': 'False', 'html': html})
        errors_dict = {}
        if form.errors:
            for error in form.errors:
                e = form.errors[error]
                errors_dict["%s-%s-%s" % (vendor_id, product_slug, error)] = str(striptags(e))

        return HttpResponseBadRequest(json.dumps(errors_dict))

    # return HttpResponse(response, content_type="application/json; charset=utf-8")

def remove_from_cart(request):
    if request.method == 'POST':
        form = ProductRemoveFromCartForm(request.POST)

        # postdata = request.POST.copy()
        # #print postdata
        # form = ProductRemoveFromCartForm(request, postdata)

        # check if posted data is valid
        if form.is_valid():
            cart.cart2.remove_from_cart2(request)

            html = ''
            messages.add_message(request, messages.INFO,
                                 "product removed from cart.")

            django_messages = []
            for message in messages.get_messages(request):
                django_messages.append({
                    "level": message.level,
                    "message": message.message,
                    "extra_tags": message.tags,
                })

            data = {}
            data['html'] = html
            data['success'] = True
            data['messages'] = django_messages
            response = json.dumps(data)
        else:
            html = form.errors.as_ul()
            response = json.dumps({'success': 'False', 'html': html})

    return HttpResponse(response, content_type="application/json; charset=utf-8")

# @staff_member_required
def image_upload(request):
    if not (request.user.is_authenticated and request.user.is_staff == True):
        return render(request, '404.html')

    if request.method == 'POST':
        response = {'files': []}
        # Loop through our files in the files list uploaded
        with transaction.atomic():
            for image in request.FILES.getlist('file'):
                # Create a new entry in our database
                new_image = Picture(title=image.name)
                # Save the image using the model's ImageField settings
                # print image.name, image.file, image.size

                filename, ext = os.path.splitext(image.name)
                new_image.file.save(
                    "%s-%s%s" % (image.name, datetime.datetime.now(), ext), image)
                new_image.save()
                # Save output for return as JSON
                response['files'].append({
                    'name': '%s' % image.name,
                    'size': '%d' % image.size,
                    'url': '%s' % new_image.file.url,
                    'thumbnailUrl': '%s' % new_image.file.url,
                    'deleteUrl': '\/image\/delete\/%s' % image.name,
                    "deleteType": 'DELETE'
                })

        return HttpResponse(json.dumps(response), content_type='application/json')
    else:

        return render(request, 'file_upload.html', locals())

def slugify_names(request):
    slugified_names = []
    # dataReader = csv.reader(open('/home/hemanth/myecommshop/prodnames.csv'), delimiter=',', quotechar='"')
    dataReader = csv.reader(open(
        '/home/hemanth/myecommshop/catalog/picture_names.csv'), delimiter=',', quotechar='"')
    for row in dataReader:
        slugified_names.append(slugify(force_text(row[0])))

    return HttpResponse(json.dumps(slugified_names), content_type='application/json')

def seo_browse_products(request, category_slug=None, brand_slug=None):
    if category_slug:
        return HttpResponseRedirect(reverse(browse_products, args=[request, category_slug]))
    elif brand_slug:
        return HttpResponseRedirect(reverse(browse_products, args=[request, brand_slug]))
    return

def zipcode_availability(request):
    if request.method == 'POST':
        user = request.user
        zip_code = request.POST.get('zipcode')
        try:
            zipcode = ZipCode.objects.get(zipcode=zip_code)
        except ObjectDoesNotExist:
            zipcode = None
        response_data = {'zipcode': zip_code}
        is_valid_zip_code = False
        is_same_as_shipping_address = False
        is_same_as_billing_address = False
        city_name = None
        state_name = None
        district_name = None
        if zipcode:
            request.session['user_pref_pincode'] = zipcode.zipcode
            is_valid_zip_code = True
            if user:
                if user.is_authenticated and not user.is_staff and not user.is_superuser:
                    user_profile = UserProfile.objects.get(user=user)
                    if user_profile:
                        if user_profile.shipping_zip == str(zipcode.zipcode):
                            is_same_as_shipping_address = True
                        if user_profile.billing_zip == str(zipcode.zipcode):
                            is_same_as_billing_address = True

            if zipcode.city:
                city_name = zipcode.city.name
                request.session['user_pref_city'] = city_name
            if zipcode.state:
                state_name = zipcode.state.name
            if zipcode.district:
                district_name = zipcode.district.name
            response_data = {'isValidZipCode': is_valid_zip_code, 'zipcode': zipcode.zipcode,
                             'serviceable': zipcode.serviceable, 'cash_on_delivery': zipcode.cash_on_delivery,
                             'city': city_name, 'delivery_within_days': zipcode.delivery_within_days,
                             'district': district_name, 'state': state_name, 'country_code': zipcode.country.iso_code,
                             'isSameAsShippingAddress': is_same_as_shipping_address,
                             'isSameAsBillingAddress': is_same_as_billing_address}
        else:
            response_data = {'isValidZipCode': is_valid_zip_code, 'zipcode': zip_code, }
            # 'isSameAsShippingAddress': isSameAsShippingAddress,
            # 'isSameAsBillingAddress': isSameAsBillingAddress}

        return HttpResponse(json.dumps(response_data), content_type='application/json')

    else:
        return redirect('/')

def get_reorder_modal(request, template_name='catalog/reorder_modal.html'):
    if request.method == 'GET':
        path_params = request.GET

        stock = True

        order_id = path_params['orderId']
        v_product_id = path_params['vpId']

        order = Order.objects.get(id=order_id)

        try:
            vendor_product = VendorProduct.objects.select_related('product').get(
                id=v_product_id, product__is_active=True, is_active=True)
            p = vendor_product.product
            vendor_id = vendor_product.vendor_id
            product_slug = vendor_product.product.slug

            # tax related setup**************
            intra_state_taxes = IntraStateTax.objects.filter(product_id=vendor_product.product_id) \
                .select_related('tax_class')
            tax_classes = []
            if intra_state_taxes:
                tax_classes = [t.tax_class for t in intra_state_taxes]
            vendor_product.set_tax_classes(tax_classes)

            stock = ProductStockSummary.objects.get(vendor_product=vendor_product)

        except ObjectDoesNotExist:
            raise Http404("")

        # need to evaluate the HTTP method
        if request.method == 'POST':
            # add to cart...create the bound form
            postdata = request.POST.copy()
            form = ProductAddToCartForm(request, postdata)
            # check if posted data is valid
            if form.is_valid():

                # add to cart and redirect to cart page
                cart.cart2.add_to_cart(request)
                # if test cookie worked, get rid of it
                if request.session.test_cookie_worked():
                    request.session.delete_test_cookie()

                url = reverse('show_cart')
                return HttpResponseRedirect(url)
        else:

            form = ProductAddToCartForm(
                label_suffix=':', prefix="%s-%s" % (vendor_id, product_slug))

    return render(request, template_name, locals())

def bia_add_to_cart(request):
    vendor_id = request.POST.get('biaVendor')
    product_slug = request.POST.get('biaProduct')
    quantity = request.POST.get('biaQuantity')

    data = {
        'errors': {},
        'success': True
    }
    errors_dict = {}

    if vendor_id is None:
        logger.error("Add to cart : vendor_id is empty")
        errors_dict.update({"Add to cart": "vendor_id is required !"})
        data.update({"success": False})
        messages.add_message(request, messages.ERROR, "Malformed request found.")

    if product_slug is None:
        logger.error("Add to cart : product_slug is empty")
        errors_dict.update({"Add to cart": "product_slug is required !"})
        data.update({"success": False})
        messages.add_message(request, messages.ERROR, "Malformed request found.")

    try:
        cart.cart2.add_to_cart(request, product_slug, vendor_id, quantity)
        data.update({"success": True})
        messages.add_message(request, messages.INFO, "product added to cart.")

    except NotEnoughProductStockWithVendorError:
        logger.exception("Unable to add product to cart.")
        errors_dict = {'quantity': 'Unable to add product to cart.'}
        data.update({"success": False})
        messages.add_message(request, messages.ERROR, "Unable to add product to cart.")
    except Exception:
        logger.exception("Unable to add product to cart.")
        errors_dict = {'quantity': str("Some error occurred. Unable to add product to cart.")}
        data.update({"success": False})
        messages.add_message(request, messages.ERROR, "Some error occurred. Unable to add product to cart.")

    django_messages = []
    for message in messages.get_messages(request):
        django_messages.append({
            "level": message.level,
            "message": message.message,
            "extra_tags": message.tags,
        })

    data['messages'] = django_messages

    data.update({"errors": errors_dict})
    response = json.dumps(data)
    return HttpResponse(response)

# def snowflake_vendors(request, template_name='catelog/snowflake_vendors.html'):
#     vendors_qs = Vendor.objects.filter(status=Vendor.VENDOR_STATUSES.approved)
#     vendors_list = [vendor.title for vendor in vendors_qs]
#     return render(request, template_name, locals())

models_dict = {
    'home-page': HomePageConfig,
    'brand-home-page': BrandLandingPageConfig,
    'cat-home-page': CategoryLandingPageConfig,
    'v-home-page': VendorLandingPageConfig,
    'v-brand-home-page': VendorBrandPageConfig,
    'v-cat-home-page': VendorCategoryPageConfig,
    'shop-by-brand': ShopByBrandBanner,
    'shop-by-vendor': ShopByVendorBanner,
    'order-thank-you-banner': OrderThankYouBanner,
}
rel_models_dict = {
    'home-page': HomePageConfigRow,
    'brand-home-page': BrandLandingPageConfigRow,
    'cat-home-page': CategoryLandPageConfigRow,
    'v-home-page': VendorLandingPageConfigRow,
    'v-brand-home-page': VendorBrandPageConfigRow,
    'v-cat-home-page': VendorCategoryPageConfigRow,
}

def get_models_by_page_type(page_type_slug):
    model = models_dict.get(page_type_slug)
    rel_model = rel_models_dict.get(page_type_slug)
    return model, rel_model

def get_related_chunk_types(page_type_slug):
    return sorted([k for k, label, page in CHUNK_TYPES if page == page_type_slug], key=lambda t: t[0])

@attr.s
class PageConfig(object):
    """docstring for HomePageConfig"""
    height = attr.ib(default=None)
    mobile_view_height = attr.ib(default=None)
    sub_banner1_height = attr.ib(default=None)
    mobile_view_sub_banner1_height = attr.ib(default=None)
    sub_banner2_height = attr.ib(default=None)
    mobile_view_sub_banner2_height = attr.ib(default=None)
    main_banner_cols = attr.ib(default=None)
    sub_banner_cols = attr.ib(default=None)
    main_banner = attr.ib(default=None)
    side_banner1 = attr.ib(default=None)
    side_banner2 = attr.ib(default=None)
    vendor = attr.ib(default=False)
    category = attr.ib(default=False)
    brand = attr.ib(default=False)
    rows = attr.ib(default=attr.Factory(list))

def make_page_config(page_type_slug, vendor_slug=None, category_slug=None, brand_slug=None):
    todays_date = datetime.datetime.today()

    vendor, category, brand, cs, rs = None, None, None, None, None
    config = None

    if page_type_slug == 'v-cat-home-page':
        try:
            cs = VendorCategoryPageConfig.objects.get(vendor__slug=vendor_slug, category__slug=category_slug)
            category = cs.category
            vendor = cs.vendor
            rs = VendorCategoryPageConfigRow.objects.filter(config=cs)
        except VendorCategoryPageConfig.DoesNotExist:
            pass

    elif page_type_slug == 'v-brand-home-page':
        try:
            cs = VendorBrandPageConfig.objects.get(vendor__slug=vendor_slug, brand__slug=brand_slug)
            brand = cs.brand
            vendor = cs.vendor
            rs = VendorBrandPageConfigRow.objects.filter(config=cs)
        except VendorBrandPageConfig.DoesNotExist:
            pass

    elif page_type_slug == 'brand-home-page':
        try:
            cs = BrandLandingPageConfig.objects.get(brand__slug=brand_slug)
            brand = cs.brand
            rs = BrandLandingPageConfigRow.objects.filter(config=cs)
        except BrandLandingPageConfig.DoesNotExist:
            pass

    elif page_type_slug == 'cat-home-page':
        try:
            cs = CategoryLandingPageConfig.objects.get(category__slug=category_slug)
            category = cs.category
            rs = CategoryLandPageConfigRow.objects.filter(config=cs)
        except CategoryLandingPageConfig.DoesNotExist:
            pass
    elif page_type_slug == 'v-home-page':
        try:
            cs = VendorLandingPageConfig.objects.get(vendor__slug=vendor_slug)
            vendor = cs.vendor
            rs = VendorLandingPageConfigRow.objects.filter(config=cs)
        except VendorLandingPageConfig.DoesNotExist:
            pass

    kwargs = {}
    if vendor:
        kwargs.update({'vendor': vendor})
    if category:
        kwargs.update({'category': category})
    if brand:
        kwargs.update({'brand': brand})
    page_chunk_types = get_related_chunk_types(page_type_slug)

    if cs and rs:
        # c = cs

        # make page chunks *****
        # model_name, rel_model_name = get_models_by_page_type(page_chunk_types)
        # print(model_name)
        page_chunk_dict = make_pagechunks(page_chunk_types, kwargs)

        # rows *****
        rows = make_rows(page_chunk_types, page_chunk_dict, cs)

        # banners *******
        # m_banner_chunk_id=None
        # s1_banner_chunk_id=None
        # s2_banner_chunk_id=None
        # if m_banner:
        #     m_banner_chunk_id=m_banner[0]
        # if s1_banner:
        #     s1_banner_chunk_id=s1_banner[0]
        # if s2_banner:
        #     s2_banner_chunk_id=s2_banner[0]

        config = PageConfig(vendor=vendor, category=category, brand=brand, rows=rows)
    else:
        config = None
    return config

def get_user_pincode_vendors(request):
    user_pref_pincode = None
    serviceable_list = []
    serviceable = []
    if 'user_pref_pincode' in request.session:
        user_pref_pincode = request.session['user_pref_pincode']

    if request.user.is_authenticated and not (request.user.is_staff == True or request.user.is_superuser == True):
        if user_pref_pincode:
            serviceable = VendorZipCode.objects.filter(zipcode__zipcode=user_pref_pincode)
    else:
        if user_pref_pincode:
           
            serviceable = VendorZipCode.objects.filter(zipcode__zipcode=user_pref_pincode)
    
    for ven in serviceable:
        serviceable_list.append(ven.vendor.id)

    return serviceable_list


def get_user_pref_postcode(request):
    user_pref_pincode = None
    serviceable_list = []
    serviceable = []
    if 'user_pref_pincode' in request.session:
        user_pref_pincode = request.session['user_pref_pincode']

    if request.user.is_authenticated and not (request.user.is_staff == True or request.user.is_superuser == True):
        user_profile = UserProfile.objects.get(user=request.user)
        postcode = user_profile.shipping_zip

        if user_pref_pincode:
            postcodes_split = str(user_pref_pincode).split(" ")
        else:
            postcodes_split = str(postcode).split(" ")
        
        outcode = postcodes_split[0]
        serviceable = VendorZipCode.objects.filter(outward_code=outcode)
    else:
        if user_pref_pincode:
            postcodes_split = str(user_pref_pincode).split(" ")
            outcode = postcodes_split[0]
            serviceable = VendorZipCode.objects.filter(outward_code=outcode)
    
    for ven in serviceable:
        serviceable_list.append(ven.vendor.id)

    return serviceable_list


def make_shop_by_brand(request):
    vendor_slug = None
    if 'vendor' in request.path:
        # print(request.path)
        req_splits = request.path.split('/')
        try:
            # pass
            v_indx = req_splits.index("vendor")
            vendor_slug = req_splits[v_indx+1]
        except Exception as e:
            pass

    print(vendor_slug,'-----------')
    model_name, rel_model_name = get_models_by_page_type('shop-by-brand')
    page_chunk_types = get_related_chunk_types('shop-by-brand')
    page_chunk_dict = make_pagechunks(page_chunk_types, {})

    @attr.s
    class PShopByBrand(object):
        """docstring for PShopByBrand"""
        height = attr.ib()
        mobile_view_height = attr.ib()
        page_chunk = attr.ib()
        groups = attr.ib(default=attr.Factory(list))

    @attr.s
    class PBrandGroup(object):
        """docstring for VendorGroup"""

        starting_letter = attr.ib()
        brands = attr.ib(default=attr.Factory(list))

    @attr.s
    class PBrand(object):
        """docstring for PVendor"""

        img_url = attr.ib()
        brand_title = attr.ib()
        brand_slug = attr.ib()
    # if settings.ECOMM_COUNTRY == "UK":
    #     serviceable_list = get_user_pref_postcode(request)
    #     brand_qs = Brand.objects.filter(vendor__id__in=serviceable_list).order_by('title')
    # else:
    if vendor_slug:
        brand_qs = Brand.objects.filter(vendor__slug=vendor_slug).order_by('title')
    else:
        brand_qs = Brand.objects.all().order_by('title')

    brand_letters_dict = collections.defaultdict(list)
    for b in brand_qs:
        brand_letters_dict[b.title.title()[0]].append(b)

    brand_starting_letters = []
    for start_letter, brands in sorted(brand_letters_dict.items()):
        brand_urls_list = []
        for b in brands:
            pbrand = PBrand(
                img_url=b.image,
                brand_title=b.title.title(),
                brand_slug=b.slug,
            )
            brand_urls_list.append(pbrand)
        brand_group = PBrandGroup(
            starting_letter=start_letter,
            brands=brand_urls_list,
        )
        brand_starting_letters.append(brand_group)
    page_chunk = None
    banner_height = None
    todays_date = datetime.datetime.today()
    mobile_view_banner_height = 0
    try:
        cs = model_name.objects.get(page_chunk__start__lte=todays_date, page_chunk__end__gte=todays_date)
        banner_height = cs.height
        mobile_view_banner_height = cs.mobile_view_height

        if cs:
            for page_chunk in page_chunk_dict.values():
                page_chunk = page_chunk
                break
    except model_name.DoesNotExist:
        pass

    shop_by_brand = PShopByBrand(
        height=banner_height,
        mobile_view_height=mobile_view_banner_height,
        page_chunk=page_chunk,
        groups=brand_starting_letters,
    )

    return shop_by_brand

def shop_by_brand(request):
    shop_by_brand_obj = make_shop_by_brand(request)

    context = {'shop_by_brand': shop_by_brand_obj, }

    return render(request, 'catalog/shop_by_brand.html', context)


def make_vendor_shop_by_brand(request,vendor_slug):

    model_name, rel_model_name = get_models_by_page_type('shop-by-brand')
    page_chunk_types = get_related_chunk_types('shop-by-brand')
    page_chunk_dict = make_pagechunks(page_chunk_types, {})

    @attr.s
    class PShopByBrand(object):
        """docstring for PShopByBrand"""
        height = attr.ib()
        mobile_view_height = attr.ib()
        page_chunk = attr.ib()
        groups = attr.ib(default=attr.Factory(list))

    @attr.s
    class PBrandGroup(object):
        """docstring for VendorGroup"""

        starting_letter = attr.ib()
        brands = attr.ib(default=attr.Factory(list))

    @attr.s
    class PBrand(object):
        """docstring for PVendor"""

        img_url = attr.ib()
        brand_title = attr.ib()
        brand_slug = attr.ib()
    # if settings.ECOMM_COUNTRY == "UK":
    #     serviceable_list = get_user_pref_postcode(request)
    #     brand_qs = Brand.objects.filter(vendor__id__in=serviceable_list).order_by('title')
    # else:
    if vendor_slug:
        brand_qs = Brand.objects.filter(vendor__slug=vendor_slug).order_by('title')
    else:
        brand_qs = Brand.objects.all().order_by('title')

    brand_letters_dict = collections.defaultdict(list)
    for b in brand_qs:
        brand_letters_dict[b.title.title()[0]].append(b)

    brand_starting_letters = []
    for start_letter, brands in sorted(brand_letters_dict.items()):
        brand_urls_list = []
        for b in brands:
            pbrand = PBrand(
                img_url=b.image,
                brand_title=b.title.title(),
                brand_slug=b.slug,
            )
            brand_urls_list.append(pbrand)
        brand_group = PBrandGroup(
            starting_letter=start_letter,
            brands=brand_urls_list,
        )
        brand_starting_letters.append(brand_group)
    page_chunk = None
    banner_height = None
    todays_date = datetime.datetime.today()
    mobile_view_banner_height = 0
    try:
        cs = model_name.objects.get(page_chunk__start__lte=todays_date, page_chunk__end__gte=todays_date)
        banner_height = cs.height
        mobile_view_banner_height = cs.mobile_view_height

        if cs:
            for page_chunk in page_chunk_dict.values():
                page_chunk = page_chunk
                break
    except model_name.DoesNotExist:
        pass

    shop_by_brand = PShopByBrand(
        height=banner_height,
        mobile_view_height=mobile_view_banner_height,
        page_chunk=page_chunk,
        groups=brand_starting_letters,
    )

    return shop_by_brand

def vendor_shop_by_brand(request,vendor_slug):
    shop_by_brand_obj = make_vendor_shop_by_brand(request,vendor_slug)

    context = {'shop_by_brand': shop_by_brand_obj,'vendor_slug':vendor_slug }

    return render(request, 'catalog/shop_by_brand.html', context)


def shop_by_brand_from_letter(request,letter):
    shop_by_brand_obj = make_shop_by_brand(request)
   
    brand_qs = Brand.objects.filter(title__istartswith=letter).order_by('title')
 
    context = {'shop_by_brand': shop_by_brand_obj, 'brand_qs':brand_qs,'letter':letter}
    return render(request, 'catalog/shop_by_brand_from_letter.html', context)


def city_autocomplete(request):
    if request.is_ajax():
        # print("brand suggestive search")
        q = request.GET.get('search')

        # queryset = Brand.objects.filter(title__icontains=q)
        queryset = City.objects.filter(name__icontains=q).select_related('state')

        citys = list(queryset[:100])
        city_ids = []
        for city in citys:
            city_ids.append(city.id)

        result_list = []
        for city in citys:
            result_list.append({"label": "%s-%s" % (city.name, city.state), "id": city.id})
        data = {
            'result_list': result_list,
        }

        return JsonResponse(data)

def make_shop_by_vendor(request,city):
    model_name, rel_model_name = get_models_by_page_type('shop-by-vendor')

    page_chunk_types = get_related_chunk_types('shop-by-vendor')

    page_chunk_dict = make_pagechunks(page_chunk_types, {})

    @attr.s
    class PShopByVendor(object):
        """docstring for PShopByBrand"""
        height = attr.ib()
        mobile_view_height = attr.ib()
        page_chunk = attr.ib()
        groups = attr.ib(default=attr.Factory(list))

    @attr.s
    class PVendorGroup(object):
        """docstring for VendorGroup"""

        starting_letter = attr.ib()
        vendors = attr.ib(default=attr.Factory(list))

    @attr.s
    class PVendor(object):
        """docstring for PVendor"""

        img_url = attr.ib()
        vendor_title = attr.ib()
        vendor_slug = attr.ib()

    # if settings.ECOMM_COUNTRY == "UK":
    #     vendor_qs = []
    #     serviceable_list = get_user_pref_postcode(request)
    #     if serviceable_list:
    #         vendor_qs = Vendor.objects.filter(id__in=serviceable_list,status='approved',).order_by('title')
    #     elif city:
    #         vendor_qs = Vendor.objects.filter(id__in=serviceable_list, city__id=city).order_by('title')
    
    # else:

    if city:
        vendor_qs = Vendor.objects.filter(status='approved', city__id=city).order_by('title')
    else:
        vendor_qs = Vendor.objects.filter(status='approved').order_by('title')
    
    vendor_letters_dict = collections.defaultdict(list)
    for b in vendor_qs:
        vendor_letters_dict[b.title.title()[0]].append(b)
    vendor_starting_letters = []
    for start_letter, vendors in sorted(vendor_letters_dict.items()):
        vendor_list = []
        for b in vendors:
            p_vendor = PVendor(
                img_url=b.logo,
                vendor_title=b.title.title(),
                vendor_slug=b.slug,
            )
            vendor_list.append(p_vendor)
        vendor_group = PVendorGroup(
            starting_letter=start_letter,
            vendors=vendor_list,
        )
        vendor_starting_letters.append(vendor_group)
    page_chunk = None
    banner_height = None
    mobile_view_banner_height = None
    todays_date = datetime.datetime.today()
    try:
        cs = model_name.objects.get(page_chunk__start__lte=todays_date, page_chunk__end__gte=todays_date)
        banner_height = cs.height
        mobile_view_banner_height = cs.mobile_view_height
        if cs:
            for page_chunk in page_chunk_dict.values():
                page_chunk = page_chunk
                break
    except model_name.DoesNotExist:
        pass

    shop_by_brand = PShopByVendor(
        height=banner_height,
        mobile_view_height=mobile_view_banner_height,
        page_chunk=page_chunk,
        groups=vendor_starting_letters,
    )

    return shop_by_brand

def shop_by_vendor(request):
    ecomm_country = settings.ECOMM_COUNTRY
    city = None
    if request.method == 'POST':
        pass
    else:
        if request.is_ajax():
            city = request.GET.get('city')
            shop_by_vendor_obj = make_shop_by_vendor(request,city)
            if city:
                city = City.objects.get(id=city)
                form = ShoyByVendorForm(initial={'city': city})

            context = {'form': form,'ecomm_country': ecomm_country, 'shop_by_vendor': shop_by_vendor_obj, }

            tmpl_name = 'catalog/includes/shop_by_vendor.html'

            return render(request, tmpl_name, context)
    form = ShoyByVendorForm()
    shop_by_vendor_obj = make_shop_by_vendor(request,city)
    context = {'form': form,'ecomm_country': ecomm_country, 'shop_by_vendor': shop_by_vendor_obj, }

    tmpl_name = 'catalog/shop_by_vendor_obj.html'

    return render(request, tmpl_name, context)

    # return render(request, 'catalog/shop_by_vendor_form.html',context)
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

from search.search import ck360_autosuggest_suggester
def autocomplete(request):
    q = request.POST.get('q', '')

    if settings.ECOMM_COUNTRY == "UK":
        vendor_slug = request.POST.get('vendor_slug', '')
        suggestions = ck360_autosuggest_suggester(q,vendor_slug)
    else:
        suggestions = autosuggest_suggester(q)
    terms = autosuggest_terms(q)

    suggestions.extend(terms)

    seen = set()
    suggestions = [obj for obj in suggestions
                   if obj.get('term', None) not in seen and not seen.add(obj.get('term', None))]

    the_data = json.dumps({
        'query': q,
        'suggestions': suggestions[:10]
    })

    return HttpResponse(the_data, content_type='application/json')

def build_list_values_to_url_multi_value_parameter(obj_list, obj, param_name):
    param = ""
    join_char = "|"
    li = None
    if isinstance(obj_list, list):
        li = list(obj_list)
        v = ''
        if param_name in obj:
            v = u'%s' % obj.get(param_name)
        elif 'id' in obj:
            v = u'%s' % obj.get("id")
        if obj.get("checked"):
            li.remove(v)
        elif v not in obj_list:
            li.append(v)

    if li and len(li) > 0:
        param = join_char.join(str(o) for o in li)
    return param

def replace_or_delete_query_param(url, key_value_dict, replace=True, delete=False):
    (scheme, netloc, path, params, query, fragment) = urlparse(url)
    query_dict = QueryDict(query).copy()

    for key, value in key_value_dict.items():
        if replace:
            query_dict[key] = value

        if delete:
            try:
                del query_dict[key]
            except KeyError:
                pass

    query = query_dict.urlencode()
    return urlunparse((scheme, netloc, path, params, query, fragment)).replace("=&", "&")

def build_facet(request, search_url_full_path, data, show_extra_filters, categories=[], brands=[], vendors=[]):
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

                url_param = build_list_values_to_url_multi_value_parameter(vendors, vendor, 'id')
                if url_param != '':
                    vendor['url'] = replace_or_delete_query_param(search_url_full_path,
                                                                  {'ref_rfven': url_param, 'exf': ''})
                else:
                    vendor['url'] = replace_or_delete_query_param(search_url_full_path, {'ref_rfven': ''}, delete=True)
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
            # print(product_categories_ids)
            # ordering = 'FIELD(`id`, %s)' % ','.join(str(cid) for cid in product_categories_ids)
            clauses = ' '.join(['WHEN id=%s THEN %s' % (pk, i) for i, pk in enumerate(product_categories_ids)])
            ordering = 'CASE %s END' % clauses
            categories_qs = Category.objects.filter(pk__in=product_categories_ids).extra(
                select={'ordering': ordering}, order_by=('ordering',)).values(
                'id', 'name', 'slug')

            # Here's Django level
            # preserved = Case(*[When(pk=pk, then=pos) for pos, pk in enumerate(product_categories_ids)])
            # categories_qs = Category.objects.filter(pk__in=product_categories_ids).order_by(preserved).values(
            #     'id', 'name', 'slug')
            # print(product_categories_ids_count_dict)

            for cat in categories_qs:
                cat["checked"] = False
                cid = u'%s' % cat.get("id")
                if cid in categories:
                    cat["checked"] = True

                cat["product_count"] = product_categories_ids_count_dict.get(str(cat.get('id')))
                # cat["product_count"] = Product.objects.filter(categories__id=cat.get('id')).count()

                url_param = build_list_values_to_url_multi_value_parameter(categories, cat, 'id')
                if url_param != '':
                    cat['url'] = replace_or_delete_query_param(search_url_full_path,
                                                               {'ref_rfcid': url_param, 'exf': ''})
                else:
                    cat['url'] = replace_or_delete_query_param(search_url_full_path, {'ref_rfcid': ''}, delete=True)
                categories_list.append(cat)

            categories_list.sort(key=lambda x: x['checked'], reverse=True)
        # print(categories_list)
        if len(brand_facet) > 0:
            product_brand_ids = brand_facet[::2]
            product_brand_count = brand_facet[::-2][::-1]
            product_brand_ids_count_dict = dict(zip(product_brand_ids, product_brand_count))

            # ordering = 'FIELD(`id`, %s)' % ','.join(str(bid) for bid in product_brand_ids)
            clauses = ' '.join(['WHEN id=%s THEN %s' % (pk, i) for i, pk in enumerate(product_brand_ids)])
            ordering = 'CASE %s END' % clauses
            brand_qs = Brand.objects.filter(pk__in=product_brand_ids).extra(
                select={'ordering': ordering}, order_by=('ordering',)).values(
                'id', 'title', 'slug')

            for br in brand_qs:
                br["checked"] = False
                # if settings.ECOMM_COUNTRY == "UK":
                bid = u'%s' % br.get("id")
                # else:
                    # bid = u'%s' % br.get("title")
                if bid in brands:
                    br["checked"] = True

                br["product_count"] = Product.objects.filter(brand_info__id=br.get('id')).count()

                url_param = build_list_values_to_url_multi_value_parameter(brands, br, 'id')
                # if settings.ECOMM_COUNTRY == "UK":
                # else:
                    # url_param = build_list_values_to_url_multi_value_parameter(brands, br, 'title')
                if url_param != '':
                    br['url'] = replace_or_delete_query_param(search_url_full_path, {'ref_rfb': url_param, 'exf': ''})
                else:
                    br['url'] = replace_or_delete_query_param(search_url_full_path, {'ref_rfb': ''}, delete=True)
                brand_list.append(br)

            brand_list.sort(key=lambda x: x['checked'], reverse=True)
            # print(brand_list,'---------')

    if num_found > 0:
        stats_fields = stats.get('stats_fields', {})

        price = stats_fields.get('price', {})
        discount_percent = stats_fields.get('discount_percent', {})

        if price.get('min') and price.get('max'):
            price.update({'min': math.floor(decimal.Decimal(price.get('min', 0.0)))})
            price.update({'max': math.ceil(decimal.Decimal(price.get('max', 0.0)))})
            price.update({'sum': math.ceil(decimal.Decimal(price.get('sum', 0.0)))})
            price.update({'mean': math.ceil(decimal.Decimal(price.get('mean', 0.0)))})
            try:
                price.update({'stddev': math.ceil(decimal.Decimal(price.get('stddev', 0.0)))})
            except:
                price.update({'stddev':0.0})

            # print(price.get('stddev', 0.0),'stddev after ceil')

        if discount_percent.get('min') and discount_percent.get('max'):
            discount_percent.update({'min': math.floor(decimal.Decimal(discount_percent.get('min', 0.0)))})
            discount_percent.update({'max': math.ceil(decimal.Decimal(discount_percent.get('max', 0.0)))})
            discount_percent.update({'sum': math.ceil(decimal.Decimal(discount_percent.get('sum', 0.0)))})
            discount_percent.update({'mean': math.ceil(decimal.Decimal(discount_percent.get('mean', 0.0)))})
            discount_percent.update({'stddev': math.ceil(decimal.Decimal(discount_percent.get('stddev', 0.0)))})

    return vendor_list, categories_list, brand_list, price, discount_percent

def calculate_discounted_price(doc, discount_percent):
    price = doc.get('price')
    if price and price > 0:
        try:
            discounted_price = round_decimal(decimal.Decimal(price - (price * discount_percent / 100.0)))
            doc.update({'discounted_price': discounted_price})
        except Exception as e:
            logger.error("calculate_discounted_price error: %s", e)

def build_products(request, cust_category, data):
    products = []
    response = data.get('response')
    num_found = response.get('numFound')
    if num_found > 0:
        result_docs = response.get('docs', [])

        vpids = [doc.get('vendor_product_id') for doc in result_docs]


        cust_cat_pricing_dict = {}

        if cust_category:
            cust_cat_pricing_qs = CustomerCategoryPricing.objects.filter(vendor_product_id__in=vpids,
                                                                         customer_cat=cust_category)

            for pricing in cust_cat_pricing_qs:
                cust_cat_pricing_dict[pricing.vendor_product_id] = pricing.discount_percent

        prod_off_ranges = ProductOffer.timeframed.all()
        prod_off_qs = ProductOfferItem.objects.select_related('vendor_product').filter(
            product_offer__in=prod_off_ranges)
        prod_off_vid = prod_off_qs.values_list("vendor_product_id", flat=True)

        variant_dict={}

        attributes=[]
        attr_dict={}
        for doc in result_docs:
            variant_products=Product.objects.filter(slug=doc.get('product_slug'),is_a_product_variant=True)
            # print(variant_products,"variant_products")
            for var in variant_products:
                attr_dict={}
                attributes=ProductAttribute.objects.filter(product=var)
            # print(attributes,"attributes")
                for attr in attributes:
                # for attr in attrs:
                      attr_dict[attr.attribute.title]= attr.value
                      # print(attr_dict)
                variant_dict[var.slug]= attr_dict
            # print(variant_dict,"hhhhhhhhhhhhhhhh")
            for key,value in variant_dict.items():
                for var in variant_products:
                    if key == var.slug:

                        doc.update({'attributes':{key:value}})
                # print(doc)


            # for key,value in variant_dict.items():



        # for doc in result_docs:
        #     variant_products=Product.objects.filter(id=doc.get('product_id'),is_a_product_variant=True)
        #     print(variant_products,"variant_products")
        #     for var in variant_products:
        #         attributes=ProductAttribute.objects.filter(product=var)
        #         for attr in attributes:
        #             doc.update({"weight":attr.value})
        #             print(doc,"ggggggggggggggg")
            # attributes=ProductAttribute.objects.filter(product_id=doc.get('product_id'))
            # for i in attributes:

            # print(doc,"dddddddddddddddddddddddddddddddddddd")
            for key, value in doc.items():
                if isinstance(value, list):
                    if len(value) == 1:
                        # for i in attributes:
                            doc.update({key: value[0]})


            vp_id = doc.get('vendor_product_id')
            doc.update({'discounted_price': 0.0})

            if vp_id in prod_off_vid:
                doc.update({'is_product_on_offer': True})
                text = ""
                offer_qs = prod_off_qs.filter(vendor_product_id=vp_id)
                if offer_qs.count() == 1:
                    text += offer_qs.first().product_offer.offer_text
                elif offer_qs.count() > 1:
                    text += offer_qs.first().product_offer.offer_text + " & 1 More"

                doc.update({'offer_text': text})
            discount_percent = doc.get('discount_percent')
            if discount_percent and discount_percent > 0:
                cust_cat_disc = cust_cat_pricing_dict.get(vp_id, None)
                if cust_cat_disc and cust_cat_disc > 0:
                    calculate_discounted_price(doc, float(cust_cat_disc))
                else:
                    calculate_discounted_price(doc, discount_percent)

            products.append(doc)
            # print(products,"products")

    return products

def build_discount_percent_facet():
    dict_facet = {
        'pct_off_with_tax_1': {'text': '10% Off or More', 'value': 10, 'fq': 'discount_percent:[10 TO *]',
                               'checked': False},
        'pct_off_with_tax_2': {'text': '25% Off or More', 'value': 25, 'fq': 'discount_percent:[25 TO *]',
                               'checked': False},
        'pct_off_with_tax_3': {'text': '35% Off or More', 'value': 35, 'fq': 'discount_percent:[35 TO *]',
                               'checked': False},
        'pct_off_with_tax_4': {'text': '50% Off or More', 'value': 50, 'fq': 'discount_percent:[50 TO *]',
                               'checked': False}
    }

    return dict_facet

def build_discount_percent_facet_api():
    dict_facet = [
        {'url':'pct_off_with_tax_1','text': '10% Off or More', 'value': 10, 'fq': 'discount_percent:[10 TO *]',
                               'checked': False},
        {'url':'pct_off_with_tax_2','text': '25% Off or More', 'value': 25, 'fq': 'discount_percent:[25 TO *]',
                               'checked': False},
        {'url':'pct_off_with_tax_3','text': '35% Off or More', 'value': 35, 'fq': 'discount_percent:[35 TO *]',
                               'checked': False},
        {'url':'pct_off_with_tax_4','text': '50% Off or More', 'value': 50, 'fq': 'discount_percent:[50 TO *]',
                               'checked': False}
    ]

    return dict_facet

def build_sort_facet():
    dict_facet = {
        'relevancerank': {'text': 'Relevance', 'sort': ['ranking desc', 'score desc'], 'checked': False},
        'popularrank': {'text': 'Popularity',
                        'sort': ['popularity desc', 'vp_rating desc', 'vp_number_of_users desc', 'ranking desc',
                                 'score desc'], 'checked': False},
        'price-asc-rank': {'text': 'Price: Low to High', 'sort': ['price asc', 'ranking desc', 'score desc'],
                           'checked': False},
        'price-desc-rank': {'text': 'Price: High to Low', 'sort': ['price desc', 'ranking desc', 'score desc'],
                            'checked': False},
        'discount-desc-rank': {'text': 'Disc. High to Low', 'sort': ['discount_percent desc', 'ranking desc',
                                                                     'score desc'], 'checked': False},
        'review-rank': {'text': 'Avg. Customer Review',
                        'sort': ['vp_rating desc', 'vp_number_of_users desc', 'ranking desc', 'score desc'],
                        'checked': False},
        'date-desc-rank': {'text': 'Newest Arrivals', 'sort': ['vp_product_created desc', 'ranking desc', 'score desc'],
                           'checked': False}
    }

    return dict_facet

def build_availability_facet():
    dict_facet = {
        'default': {'text': 'Exclude Out of Stock', 'instock': 'true', 'checked': False},
        'availability': {'text': 'Include Out of Stock', 'instock': 'false', 'checked': False}
    }
    return dict_facet

def build_new_arrivals_facet():
    dict_facet = {
        'arrival-30-days': {'text': 'Last 30 days', 'fq': 'vp_product_created:[NOW-1MONTHS/DAY TO NOW]',
                            'sort': 'vp_product_created desc', 'checked': False},
        'arrival-90-days': {'text': 'Last 90 days', 'fq': 'vp_product_created:[NOW-3MONTHS/DAY TO NOW]',
                            'sort': 'vp_product_created desc', 'checked': False}
    }
    return dict_facet

def build_new_arrivals_facet_api():
    facet_list = [
        {'url':'arrival-30-days','text': 'Last 30 days', 'fq': 'vp_product_created:[NOW-1MONTHS/DAY TO NOW]',
                            'sort': 'vp_product_created desc', 'checked': False},
        {'url':'arrival-90-days','text': 'Last 90 days', 'fq': 'vp_product_created:[NOW-3MONTHS/DAY TO NOW]',
                            'sort': 'vp_product_created desc', 'checked': False}
    ]
    return facet_list

def build_cod_facet():
    dict_facet = {
        'cod_eligible': {'text': 'Eligible for Cash on Delivery', 'fq': 'cod_not_applicable:false', 'checked': False}
    }
    return dict_facet

def build_review_rating_facet():
    dict_facet = {
        'rating-1': {'text': '4★ & above', 'value': 4, 'width': '80', 'fq': 'vp_rating:[4 TO *]', 'checked': False},
        'rating-2': {'text': '3★ & above', 'value': 3, 'width': '60', 'fq': 'vp_rating:[3 TO *]', 'checked': False},
        'rating-3': {'text': '2★ & above', 'value': 2, 'width': '40', 'fq': 'vp_rating:[2 TO *]', 'checked': False},
        'rating-4': {'text': '1★ & above', 'value': 1, 'width': '20', 'fq': 'vp_rating:[1 TO *]', 'checked': False}
    }
    return dict_facet

def build_review_rating_facet_api():
    facet_list = [
        {'url':'rating-1','text': '4★ & above', 'value': 4, 'width': '80', 'fq': 'vp_rating:[4 TO *]', 'checked': False},
        {'url':'rating-2','text': '3★ & above', 'value': 3, 'width': '60', 'fq': 'vp_rating:[3 TO *]', 'checked': False},
        {'url':'rating-3','text': '2★ & above', 'value': 2, 'width': '40', 'fq': 'vp_rating:[2 TO *]', 'checked': False},
        {'url':'rating-4','text': '1★ & above', 'value': 1, 'width': '20', 'fq': 'vp_rating:[1 TO *]', 'checked': False}
    ]
    return facet_list

def build_price_range_facet(min_price, max_price, checked=False):
    # TODO need to implement dynamic range gaps based on max price
    dict_facet = {
        'min-price': min_price,
        'max-price': max_price,
        'checked': checked
    }
    return dict_facet


def build_price_range_facet_new(min_price, max_price, checked=False):
    # TODO need to implement dynamic range gaps based on max price
    # dict_facet = {
    #         'min-price': min_price,
    #         'max-price': max_price,
    #         'checked': checked
    #     }
    price_range = [(0,30),(31,60),(61,90),(91,120)]
    dict_facet = []
    for pric in price_range:
        price_facet = {
            'min_price': pric[0],
            'max_price': pric[1],
            'checked': checked
        }
        dict_facet.append(price_facet)

    return dict_facet

def build_filter_reset_urls(search_url_full_path):
    dict_facet = {
        'instock': {'url': url_delete(url=search_url_full_path, key='instock'), 'enabled': False},
        'ref_rfcid': {'url': url_delete(url=search_url_full_path, key='ref_rfcid'), 'enabled': False},
        'ref_rfb': {'url': url_delete(url=search_url_full_path, key='ref_rfb'), 'enabled': False},
        'ref_rfven': {'url': url_delete(url=search_url_full_path, key='ref_rfven'), 'enabled': False},
        'prcrange': {'url': url_delete(url=url_delete(url=search_url_full_path, key='min-price'), key='max-price'),
                     'enabled': False},
        'dcp': {'url': url_delete(url=search_url_full_path, key='dcp'), 'enabled': False},
        'rt': {'url': url_delete(url=search_url_full_path, key='rt'), 'enabled': False},
        'ar': {'url': url_delete(url=search_url_full_path, key='ar'), 'enabled': False}
    }

    return dict_facet

def set_filter_reset_url(param_dict, reset_urls_dict, key):
    if key in param_dict:
        reset_urls_dict[key]['enabled'] = True

def check_and_convert_int(value):
    if str(value).isdigit():
        return int(value)
    return value

def get_sort_list(sorting_list, catalog_sort_order, catalog_rank_sort_order, category, brands, vendors):
    if catalog_sort_order and catalog_sort_order != '':

        # category based ranking order
        if catalog_sort_order == 'cat_rnk_srt':
            sorting_list.insert(0, catalog_rank_sort_order.get('cat'))
            if len(brands) > 0 and len(vendors) > 0:
                sorting_list.insert(1, catalog_rank_sort_order.get('brand'))
                sorting_list.insert(2, catalog_rank_sort_order.get('vendor'))
            elif len(brands) > 0:
                sorting_list.insert(1, catalog_rank_sort_order.get('brand'))
            elif len(vendors) > 0:
                sorting_list.insert(1, catalog_rank_sort_order.get('vendor'))

        # brand based ranking order
        elif catalog_sort_order == 'brd_rnk_srt':
            sorting_list.insert(0, catalog_rank_sort_order.get('brand'))
            if category and len(vendors) > 0:
                sorting_list.insert(1, catalog_rank_sort_order.get('cat'))
                sorting_list.insert(2, catalog_rank_sort_order.get('vendor'))
            elif category:
                sorting_list.insert(1, catalog_rank_sort_order.get('cat'))
            elif len(vendors) > 0:
                sorting_list.insert(1, catalog_rank_sort_order.get('vendor'))

        # vendor based ranking order
        elif catalog_sort_order == 'ven_rnk_srt':
            sorting_list.insert(0, catalog_rank_sort_order.get('vendor'))
            if category and len(brands) > 0:
                sorting_list.insert(1, catalog_rank_sort_order.get('cat'))
                sorting_list.insert(2, catalog_rank_sort_order.get('brand'))
            elif category:
                sorting_list.insert(1, catalog_rank_sort_order.get('cat'))
            elif len(brands):
                sorting_list.insert(1, catalog_rank_sort_order.get('brand'))

    return sorting_list

def search_products(request, template_name="search/search.html"):
    wishlist_list =[]
    wishlist_items = []
    v_stock_list1 = []
    v_stocks = ProductStockSummary.objects.filter(quantity=0)
    for stock in v_stocks:

        v_stock_list1.append(stock.vendor_product.id)
        
    # print(v_stock_list,"hhhhhhhhhhhhhhhh")
    if request.user.is_authenticated:
        wishlist_items = WishlistItem.objects.filter(wishlist__customer=request.user)
        
    for wish in wishlist_items:
        wishlist_list.append(wish.vendor_product.product.id)
    q = None
    page = 1
    no_of_products = settings.PRODUCTS_PER_PAGE
    products_found = 0
    cust_category = None
    show_paginator = False
    if settings.ECOMM_COUNTRY == "UK":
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

    search_url_full_path = request.get_full_path()
    search_url_full_path = replace_or_delete_query_param(search_url_full_path, {'page': ''}, replace=False, delete=True)

    # append if any other parameters required in url
    search_url = reverse('search_products')
    show_extra_filters_url = "&exf"
    search_url_full_path = replace_or_delete_query_param(search_url_full_path, {'exf': ''}, replace=True, delete=False)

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

    discount_percent_facet = build_discount_percent_facet()
    availability_facet = build_availability_facet()
    new_arrivals_facet = build_new_arrivals_facet()
    sort_facet = build_sort_facet()
    cod_facet = build_cod_facet()
    review_rating_facet = build_review_rating_facet()
    price_range_facet = build_price_range_facet(min_price, max_price)
    price_range_facet_new = build_price_range_facet_new(min_price, max_price)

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
            # if settings.ECOMM_COUNTRY == "UK":
            min_price = req_get_data.get("min-price")
            max_price = req_get_data.get("max-price")
            # else:
            #     min_price = check_and_convert_int(req_get_data.get("min-price"))
            #     max_price = check_and_convert_int(req_get_data.get("max-price"))

                # if min_price and min_price != '' and str(min_price).isdigit():
                #     reset_urls_dict['prcrange']['enabled'] = True
                # else:
                #     min_price = '1'

                # if max_price and max_price != '' and str(max_price).isdigit():
                #     reset_urls_dict['prcrange']['enabled'] = True
                # else:
                #     max_price = '*'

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
    # print(min_price,max_price,'min_price max_price')
    if settings.ECOMM_COUNTRY == "IN":
        serviceable_list = get_user_pincode_vendors(request)
        kwargs.update({
        "wishlist_list":wishlist_list,   
        'v_stock_list1':v_stock_list1,    
        "page": page,
        "products_per_page": no_of_products,
        "instock": availability_facet.get(instock).get('instock'),
        "sort": sorting_list,
        "min-price": min_price,
        "max-price": max_price
        })
        if serviceable_list:
            kwargs.update({
                "vendors":serviceable_list,
            })
    else:
        kwargs.update({
            "wishlist_list":wishlist_list,
            
            'v_stock_list1':v_stock_list1,
            
            "page": page,
            "products_per_page": no_of_products,
            "instock": availability_facet.get(instock).get('instock'),
            "sort": sorting_list,
            "min-price": min_price,
            "max-price": max_price
        })

    data = search.get_products_solr(q, **kwargs)

    response = data.get('response')
    products_found = response.get('numFound')

    if products_found > no_of_products:
        show_paginator = True

    vendor_list, categories_list, brand_list, price, discount_percent = build_facet(
        request, search_url_full_path, data, show_extra_filters, categories, brands, vendors)

    if not category:
        cat_count_dict = {}
        for cat in categories_list:
            cat_count_dict[cat.get('id')]=cat.get('product_count')
        # print(cat_count_dict)
        search_categories_tree = category_tree_left_facet([cat.get('id') for cat in categories_list], cat_count_dict)

    products = build_products(request, cust_category, data)
    
    vendor_slug = None
    if settings.ECOMM_COUNTRY == "UK":
        if len(vendor_list) == 1:
            for vendor in vendor_list:
                vendor_slug = vendor.get('slug',None)
        elif len(vendors) == 1:
                vendor = Vendor.objects.filter(id__in=vendors).first()
                vendor_slug = vendor.slug

    return render(request, template_name, locals())

def load_carousel_products(request, template_name='catalog/widgets/row_featured_div_products.html'):
    wishlist_list =[]
    wishlist_items = []
    if request.user.is_authenticated:
        wishlist_items = WishlistItem.objects.filter(wishlist__customer=request.user)
        
    for wish in wishlist_items:
        wishlist_list.append(wish.vendor_product.product.id)
    vpid = None
    products_type = "related"
    vendor_product = None
    category = None
    category_slug = None
    vendor_slug = None
    row_title = ''

    products = []

    extra_kwargs = {'products_type': products_type}

    cust_category = None
    # Customer category related discount
    if request.user.is_authenticated and not request.user.is_staff and not request.user.is_superuser:
        cust = UserProfile.objects.select_related('customer_cat').get(user=request.user)
        cust_category = cust.customer_cat

    if request.method == 'GET' and 'vpid' in request.GET:
        vpid = request.GET.get('vpid')
        products_type = request.GET.get('products')

        vendor_product = get_object_or_404(VendorProduct, pk=vpid)

        exclude_product_fq = '-vendor_product_id:%s' % vendor_product.id

        extra_kwargs['exclude_product_fq'] = exclude_product_fq

        category_qs = vendor_product.product.categories.all()

        q = '*:*'
        if category_qs.count() > 0:
            category = category_qs.first()
            category_slug = category.slug

        if products_type == 'similar':
            if settings.ECOMM_COUNTRY == "UK":
                row_title = 'Products related to this category'
            else:
                row_title = 'Products similar to this item'

            if category:
                q = 'product_categories_ids:%s' % category.id
                extra_kwargs['category'] = 'product_categories_ids:%s' % category.id
            extra_kwargs['mlt_field_list'] = 'product_categories,price,score'

        elif products_type == 'related':
            q = 'vendor_product_id:%s' % vendor_product.id
            if settings.ECOMM_COUNTRY == "UK":
                row_title = 'Products related to this item'
                extra_kwargs['mlt_field_list'] = 'product_title,price,score'
            else:
                row_title = 'Products related to this item'
                if category:
                    extra_kwargs['category'] = '-product_categories_ids:%s' % category.id
                extra_kwargs['mlt_field_list'] = 'product_title,product_categories,price,score'

        data = search.get_more_like_this_products_solr(q, **extra_kwargs)

        response = data.get('response')
        if response:
            products = build_products(request, cust_category, data)

    return render(request, template_name, locals())

@attr.s
class PCat(object):
    """docstring for PCat"""

    cat = attr.ib()
    children = attr.ib(default=attr.Factory(list))
    has_stock = attr.ib(default=True)
    product_count = attr.ib(default=None)

def make_tree(cats, stock_dict, cat_count_dict={}):
    # dict of parent and child nodes
    # print(cat_count_dict,"make tree")
    parent_child_dict = collections.defaultdict(list)
    for c in cats:
        parent_child_dict[c.parent_id].append(c)
    # identify root cats
    root_cats = [c for c in cats if not c.parent]
    tree = build_tree(root_cats, parent_child_dict, stock_dict, cat_count_dict)
    return tree

def build_tree(root_cats, parent_child_dict, stock_dict, cat_count_dict={}):
    tree = []
    # print(cat_count_dict,"build tree")
    for root_cat in root_cats:
        product_count = Product.objects.filter(categories__id=root_cat.id).count()
        if root_cat.id not in parent_child_dict:
            # it is a leaf node
            if stock_dict.get(root_cat.id, None):
                # print(root_cat.slug, stock_dict.get(root_cat.id, None))
                prod_count = cat_count_dict.get(root_cat.id)
                tree.append(PCat(cat=root_cat,children=[],product_count=prod_count))
        else:
            # it must have  child node
            children = parent_child_dict.get(root_cat.id, [])
            # has_stock = stock_dict.get(root_cat.id, None)

            child_tree = build_tree(children, parent_child_dict, stock_dict, cat_count_dict)
            if child_tree:
                prod_count = cat_count_dict.get(root_cat.id)
                tree.append(PCat(cat=root_cat, children=child_tree,product_count=prod_count))
    return tree

def category_tree_left_facet(category_ids, cat_count_dict={}):
    stock_dict = {}
    # print(category_ids,cat_count_dict,"category_tree_left_facet")

    if category_ids:
        preserved = Case(*[When(pk=pk, then=pos) for pos, pk in enumerate(category_ids)])
        categories_qs = Category.objects.select_related('parent').filter(is_active=True).order_by(preserved)
    else:
        categories_qs = Category.objects.select_related('parent').filter(is_active=True)


    for cat in categories_qs:
        if cat.id in category_ids:
            stock_dict[cat.id] = True
        else:
            stock_dict[cat.id] = False

    cats_tree = make_tree(categories_qs, stock_dict, cat_count_dict)

    return cats_tree

def replace_url_path(url, new_path):
    (scheme, netloc, path, params, query, fragment) = urlparse(url)
    query_dict = QueryDict(query).copy()

    query = query_dict.urlencode()
    return urlunparse((scheme, netloc, new_path, params, query, fragment)).replace("=&", "&")

def catalog_ranking_sort_order():
    """
    ranking                 # this is considering for search
    vendor_page_rank        # this is considering for browse vendor
    cat_page_rank           # this is considering for browse category
    brand_page_rank         # this is considering for browse brand
    home_cat_page_rank      # this is not considering
    home_brand_page_rank    # this is not considering

    """

    sort_order = {
        "cat": 'cat_page_rank desc',
        "brand": 'brand_page_rank desc',
        "vendor": 'vendor_page_rank desc'
    }

    return sort_order
from wishlist.models import WishlistItem

def browse_category_landing(request, category_slug=None, template_name="catalog/browse_site_category_land.html"):
    wishlist_list =[]
    wishlist_items = []
    v_stock_list1 = []
    v_stocks = ProductStockSummary.objects.filter(quantity=0)
    for stock in v_stocks:

        v_stock_list1.append(stock.vendor_product.id)
    if request.user.is_authenticated:
        wishlist_items = WishlistItem.objects.filter(wishlist__customer=request.user)
        
    for wish in wishlist_items:
        wishlist_list.append(wish.vendor_product.product.id)
    page = 1
    no_of_products = settings.PRODUCTS_PER_PAGE
    products_found = 0
    cust_category = None
    show_paginator = False
    show_extra_filters = True
    categories = []
    preferred_vendors = get_pref_vendors(request)

    site_name = SITE_NAME
    no_image_placeholder_path = NO_IMAGE_PLACEHOLDER_NAME_200x100

    category = get_object_or_404(Category, slug=category_slug)
    cat_children_ids = []
    cat_children_slugs = []
    ancestors_ids = [c.id for c in category.get_ancestors_qs()]
    for c in category.get_family():
        if c.id not in ancestors_ids:
            cat_children_ids.append(u'%s' % c.id)
            cat_children_slugs.append(c.slug)
    cat_children_ids.append(u'%s' % category.id)
    cat_children_slugs.append(category.slug)

    search_url_full_path = replace_url_path(request.get_full_path(), reverse('search_products'))
    search_url_full_path = replace_or_delete_query_param(search_url_full_path, {'exf': '', 'ref_ct_so_ord': 'cat_rnk_srt'},
                                                         replace=True, delete=False)
    search_url_full_path = replace_or_delete_query_param(search_url_full_path, {'ref_rfcid': category.id},
                                                         replace=True, delete=False)
    search_url_full_path = replace_or_delete_query_param(search_url_full_path, {'page': ''}, replace=False, delete=True)

    show_extra_filters_url = "&exf"

    sort_order = "popularrank"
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

    discount_percent_facet = build_discount_percent_facet()
    availability_facet = build_availability_facet()
    new_arrivals_facet = build_new_arrivals_facet()
    sort_facet = build_sort_facet()
    cod_facet = build_cod_facet()
    review_rating_facet = build_review_rating_facet()
    price_range_facet = build_price_range_facet(min_price, max_price)
    price_range_facet_new = build_price_range_facet_new(min_price, max_price)

    reset_urls_dict = build_filter_reset_urls(search_url_full_path)

    if request.method == 'GET':
        req_get_data = request.GET
        page = req_get_data.get("page", 1)

    page = check_and_convert_int(page)

    catalog_rank_sort_order = catalog_ranking_sort_order()
    sorting_list = sort_facet.get(sort_order).get('sort')
    sorting_list.insert(0, catalog_rank_sort_order.get('cat'))
    if settings.ECOMM_COUNTRY == "IN":
        serviceable_list = get_user_pincode_vendors(request)
        kwargs.update({
            "wishlist_list":wishlist_list,
            "categories": cat_children_ids,
            'v_stock_list1':v_stock_list1,
            "page": page,
            "products_per_page": no_of_products,
            "instock": availability_facet.get(instock).get('instock'),
            "sort": sorting_list,
            "min-price": min_price,
            "max-price": max_price
        })
        if serviceable_list:
            kwargs.update({
                "vendors":serviceable_list,
            })
    else:
        kwargs.update({
            "wishlist_list":wishlist_list,
            "categories": cat_children_ids,
            'v_stock_list1':v_stock_list1,
            "page": page,
            "products_per_page": no_of_products,
            "instock": availability_facet.get(instock).get('instock'),
            "sort": sorting_list,
            "min-price": min_price,
            "max-price": max_price
        })

    data = search.get_products_solr("*:*", **kwargs)

    response = data.get('response')
    products_found = response.get('numFound')

    if products_found > no_of_products:
        show_paginator = True

    vendor_list, categories_list, brand_list, price, discount_percent = build_facet(
        request, search_url_full_path, data, show_extra_filters, categories, [], [])

    products = build_products(request, cust_category, data)


    if page < 2:
        cat_page_config_list = []
        for slug in cat_children_slugs:
            cat_page_config_list.append(make_page_config('cat-home-page', category_slug=slug))
    
    vendor_slug = None
    if settings.ECOMM_COUNTRY=="UK" and category.vendor:
        vendor_slug = category.vendor.slug

    return render(request, template_name, locals())

def browse_brand_landing(request, brand_slug=None, template_name="catalog/browse_site_brand_land.html"):
    v_stock_list1 = []
    v_stocks = ProductStockSummary.objects.filter(quantity=0)
    for stock in v_stocks:

        v_stock_list1.append(stock.vendor_product.id)
    wishlist_list =[]
    wishlist_items = []
    if request.user.is_authenticated:
        wishlist_items = WishlistItem.objects.filter(wishlist__customer=request.user)
        
    for wish in wishlist_items:
        wishlist_list.append(wish.vendor_product.product.id)
    
    page = 1
    no_of_products = settings.PRODUCTS_PER_PAGE
    products_found = 0
    cust_category = None
    show_paginator = False
    show_extra_filters = True
    brands = []
    preferred_vendors = get_pref_vendors(request)

    site_name = SITE_NAME
    no_image_placeholder_path = NO_IMAGE_PLACEHOLDER_NAME_200x100

    brand = get_object_or_404(Brand, slug=brand_slug)
    # if settings.ECOMM_COUNTRY == "UK":
    # else:
    #     brands.append(u'%s' % brand.title)
    brands.append(u'%s' % brand.id)

    search_url_full_path = replace_url_path(request.get_full_path(), reverse('search_products'))
    search_url_full_path = replace_or_delete_query_param(
        search_url_full_path, {'exf': '', 'ref_ct_so_ord': 'brd_rnk_srt'}, replace=True, delete=False)
    # if settings.ECOMM_COUNTRY == "UK":
    search_url_full_path = replace_or_delete_query_param(search_url_full_path, {'ref_rfb': brand.id},
                                                         replace=True, delete=False)
    # else:
    #     search_url_full_path = replace_or_delete_query_param(search_url_full_path, {'ref_rfb': brand.title},
                                                         # replace=True, delete=False)
    search_url_full_path = replace_or_delete_query_param(search_url_full_path, {'page': ''}, replace=False, delete=True)

    show_extra_filters_url = "&exf"

    sort_order = "popularrank"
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

    discount_percent_facet = build_discount_percent_facet()
    availability_facet = build_availability_facet()
    new_arrivals_facet = build_new_arrivals_facet()
    sort_facet = build_sort_facet()
    cod_facet = build_cod_facet()
    review_rating_facet = build_review_rating_facet()
    price_range_facet = build_price_range_facet(min_price, max_price)
    price_range_facet_new = build_price_range_facet_new(min_price, max_price)

    reset_urls_dict = build_filter_reset_urls(search_url_full_path)

    if request.method == 'GET':
        req_get_data = request.GET
        page = req_get_data.get("page", 1)

    page = check_and_convert_int(page)

    catalog_rank_sort_order = catalog_ranking_sort_order()
    sorting_list = sort_facet.get(sort_order).get('sort')
    sorting_list.insert(0, catalog_rank_sort_order.get('brand'))
    if settings.ECOMM_COUNTRY == "IN":
        serviceable_list = get_user_pincode_vendors(request)
        kwargs.update({
            "wishlist_list":wishlist_list,
            'v_stock_list1':v_stock_list1,
            "brands": brands,
            "page": page,
            "products_per_page": no_of_products,
            "instock": availability_facet.get(instock).get('instock'),
            "sort": sorting_list,
            "min-price": min_price,
            "max-price": max_price
        })
        if serviceable_list:
            kwargs.update({
                "vendors":serviceable_list,
            })
    else:
        kwargs.update({
            "wishlist_list":wishlist_list,
            'v_stock_list1':v_stock_list1,
            "brands": brands,
            "page": page,
            "products_per_page": no_of_products,
            "instock": availability_facet.get(instock).get('instock'),
            "sort": sorting_list,
            "min-price": min_price,
            "max-price": max_price
        })

    data = search.get_products_solr("*:*", **kwargs)

    response = data.get('response')
    products_found = response.get('numFound')

    if products_found > no_of_products:
        show_paginator = True

    vendor_list, categories_list, brand_list, price, discount_percent = build_facet(
        request, search_url_full_path, data, show_extra_filters, [], brands, [])

    products = build_products(request, cust_category, data)
    cat_count_dict = {}
    for cat in categories_list:
        cat_count_dict[cat.get('id')]=cat.get('product_count')
    # print(cat_count_dict)
    search_categories_tree = category_tree_left_facet([cat.get('id') for cat in categories_list], cat_count_dict)

    if page < 2 and brand:
        brand_page_config = make_page_config('brand-home-page', None, None, brand.slug)
    
    vendor_slug = None
    if settings.ECOMM_COUNTRY=="UK" and brand.vendor:
        vendor_slug = brand.vendor.slug
    # if settings.ECOMM_COUNTRY == "UK" and len(vendor_list) == 1:
    #     for vendor in vendor_list:
    #         vendor_slug = vendor.get('slug',None) 
            
    return render(request, template_name, locals())

def browse_vendor_landing(request, vendor_slug=None, template_name="catalog/vendor2.html"):
    v_stock_list1 = []
    v_stocks = ProductStockSummary.objects.filter(quantity=0)
    for stock in v_stocks:

        v_stock_list1.append(stock.vendor_product.id)
    wishlist_list =[]
    wishlist_items = []
    if request.user.is_authenticated:
        wishlist_items = WishlistItem.objects.filter(wishlist__customer=request.user)
        
    for wish in wishlist_items:
        wishlist_list.append(wish.vendor_product.product.id)
    page = 1
    no_of_products = settings.PRODUCTS_PER_PAGE
    products_found = 0
    cust_category = None
    show_paginator = False
    show_extra_filters = True
    vendors = []
    # preferred_vendors = get_pref_vendors(request)

    site_name = SITE_NAME
    no_image_placeholder_path = NO_IMAGE_PLACEHOLDER_NAME_200x100

    search_categories_tree = None

    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendors.append(u'%s' % vendor.id)
    vendor_id=vendor.id

    search_url_full_path = replace_url_path(request.get_full_path(), reverse('search_products'))
    search_url_full_path = replace_or_delete_query_param(
        search_url_full_path, {'exf': '', 'ref_ct_so_ord': 'ven_rnk_srt'}, replace=True, delete=False)
    search_url_full_path = replace_or_delete_query_param(search_url_full_path, {'ref_rfven': vendor.id},
                                                         replace=True, delete=False)
    search_url_full_path = replace_or_delete_query_param(search_url_full_path, {'page': ''}, replace=False, delete=True)

    show_extra_filters_url = "&exf"

    sort_order = "popularrank"
    instock = "default"
    min_price = "1"
    max_price = "*"
    kwargs = {}
    # print("called")
    # Customer category related discount
    if request.user.is_authenticated and not request.user.is_staff and not request.user.is_superuser:
        cust = UserProfile.objects.select_related('customer_cat').get(user=request.user)
        cust_category = cust.customer_cat

    req_get_data = {}

    price_min = 0
    # price_max = ceil_max(float(price.get('max')))
    # if request.method == 'POST':
    #     # add to cart...create the bound form
    #     postdata = request.POST.copy()
    #     form = ProductAddToCartForm(request, postdata)
    #     # check if posted data is valid
    #     if form.is_valid():

    #         # add to cart and redirect to cart page
    #         cart.cart2.add_to_cart(request)
    #         # if test cookie worked, get rid of it
    #         if request.session.test_cookie_worked():
    #             request.session.delete_test_cookie()

    #         url = reverse('show_cart')
    #         return HttpResponseRedirect(url)

    #     else:
    #         print(form.errors)
    # else:

    #     form = ProductAddToCartForm()
    #         label_suffix=':', prefix="%s-%s" % (vendor_id, product_slug))

    # form.fields['product_slug'].widget.attrs['value'] = product_slug
    # form.fields['vendor_id'].widget.attrs['value'] = vendor_id

    discount_percent_facet = build_discount_percent_facet()
    availability_facet = build_availability_facet()
    new_arrivals_facet = build_new_arrivals_facet()
    sort_facet = build_sort_facet()
    cod_facet = build_cod_facet()
    review_rating_facet = build_review_rating_facet()
    price_range_facet = build_price_range_facet(min_price, max_price)
    price_range_facet_new = build_price_range_facet_new(min_price, max_price)

    reset_urls_dict = build_filter_reset_urls(search_url_full_path)

    if request.method == 'GET':
        req_get_data = request.GET
        page = req_get_data.get("page", 1)

    page = check_and_convert_int(page)

    catalog_rank_sort_order = catalog_ranking_sort_order()
    sorting_list = sort_facet.get(sort_order).get('sort')
    sorting_list.insert(0, catalog_rank_sort_order.get('vendor'))

    kwargs.update({
        "wishlist_list":wishlist_list,
        'v_stock_list1':v_stock_list1,
        "vendors": vendors,
        "page": page,
        "products_per_page": no_of_products,
        "instock": availability_facet.get(instock).get('instock'),
        "sort": sorting_list,
        "min-price": min_price,
        "max-price": max_price
    })
    # print(kwargs)
    data = search.get_products_solr("*:*", **kwargs)
    # print(data)
    response = data.get('response')

    # print("v response",response)
    products_found = response.get('numFound')

    if products_found > no_of_products:
        show_paginator = True

    vendor_list, categories_list, brand_list, price, discount_percent = build_facet(
        request, search_url_full_path, data, show_extra_filters, [], [], vendors)

    products = build_products(request, cust_category, data)
    # print(categories_list,"categories_list")
    cat_count_dict = {}
    for cat in categories_list:
        cat_count_dict[cat.get('id')]=cat.get('product_count')
    # print(cat_count_dict)
    search_categories_tree = category_tree_left_facet([cat.get('id') for cat in categories_list], cat_count_dict)

    if page < 2:
        banner_item_dict = catalog_helper.get_vendor_banners(vendor)
        rangeDisplays, range_vendor_product_review_dict = catalog_helper.get_vendor_ranges(vendor)

        cat_ranges, _ = catalog_helper.get_vendor_category_ranges(vendor)
        brand_ranges, _ = catalog_helper.get_vendor_brand_ranges(vendor)

        vendor_page_config = make_page_config('v-home-page', vendor_slug, None, None)

    return render(request, template_name, locals())

def gmcfilter(vendor_id,brand_name=None,price_range_end=None,price_range_start=None):

    gmc_qs = GmcProduct.objects.all().select_related('vendor_product__product').select_related('vendor_product__vendor')
    gmc_list = []

    for gmc in gmc_qs:
        gmc_list.append(gmc.vendor_product.id)

    old_gmcproduct = GmcOldProduct.objects.all()

    cust_label1_slug = []
    old_product_title_slug = []
    old_product_oldname_slug = []
    for op in old_gmcproduct:
        old_product_title_slug.append(op.title)
        old_product_oldname_slug.append(op.old_name)
        cust_label1_slug.append(op.cust_label1)

    if vendor_id and brand_name and not price_range_start and not price_range_end:
        vendor_list = VendorProduct.objects.filter(product__brand__icontains=brand_name,vendor__id=vendor_id).select_related('product').select_related('vendor')
    elif vendor_id and not brand_name and  price_range_start and  price_range_end:
        vendor_list = VendorProduct.objects.filter(vendor__id=vendor_id,price_incl_tax__gte=price_range_start,price_incl_tax__lte=price_range_end ).select_related('product').select_related('vendor')
    elif vendor_id and not price_range_start and not price_range_end and not brand_name:
        vendor_list = VendorProduct.objects.filter(vendor__id=vendor_id).select_related('product').select_related('vendor')
    else:
        vendor_list = VendorProduct.objects.filter(product__brand__icontains=brand_name,vendor__id=vendor_id,price_incl_tax__gte=price_range_start,price_incl_tax__lte=price_range_end ).select_related('product').select_related('vendor')

    for vp in vendor_list:
        guid = '%s' % uuid.uuid1()
        p_slug = vp.product.slug
        vendor_slug = vp.vendor.slug

        if int(vp.id) not in gmc_list :
            if p_slug in old_product_title_slug and vendor_slug in cust_label1_slug:
                try:
                    ogp_qs = GmcOldProduct.objects.get(title=p_slug,cust_label1=vendor_slug)
                    old_guid = ogp_qs.old_offer_id
                    # print(old_guid,'old_guid 1')
                    GmcProduct.objects.create(vendor_product =vp,offer_id=old_guid)
                except:
                    pass
            elif p_slug in old_product_oldname_slug and vendor_slug in cust_label1_slug :
                try:
                    ogp_qs = GmcOldProduct.objects.get(old_name=p_slug,cust_label1=vendor_slug)
                    old_guid = ogp_qs.old_offer_id
                    # print(old_guid,'old_guid')
                    GmcProduct.objects.create(vendor_product =vp,offer_id=old_guid)
                except:
                    pass
            else:
                # print('not found')
                GmcProduct.objects.create(vendor_product =vp,offer_id=guid)

        else:
            pass

    return gmcfilter

def superadmin_gmc_product_list(request, template_name='catalog/superadmin_dashboard_gmc_product_list.html'):
    
    use_shared_catalog = USE_SHARED_CATALOG
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    gmc_qs = GmcProduct.objects.all().select_related('vendor_product').select_related('vendor_product__product').select_related('vendor_product__vendor')
    vendors_list = Vendor.objects.filter(status='approved').values('slug', 'id', 'title').order_by('title')
    brand_list = Brand.objects.all().prefetch_related('categories').order_by('title')

    if request.method == 'POST' :
        list_of_vendors = request.POST.getlist('vendors')
        list_of_brands = request.POST.getlist('brands')
        form = GmcProductForm(request.POST, prefix='item')
        if form.is_valid():
            price_range_start = form.cleaned_data.get('price_range_start')
            price_range_end = form.cleaned_data.get('price_range_end')
            for vendor_id in list_of_vendors:
                if vendor_id=='on':
                    pass
                else:
                    if list_of_brands and not price_range_start and not price_range_end :
                        for brand_name in list_of_brands:
                            if brand_name == 'on':
                                pass
                            else:
                                gmcfilter(vendor_id=vendor_id,brand_name=brand_name)
                    elif vendor_id and price_range_start and price_range_end and not list_of_brands:
                        gmcfilter(vendor_id=vendor_id,price_range_start=price_range_start,price_range_end=price_range_end)

                    elif list_of_brands and price_range_start and price_range_end :
                        for brand_name in list_of_brands:
                            if brand_name == 'on':
                                pass
                            else:
                                gmcfilter(vendor_id=vendor_id,brand_name=brand_name,price_range_start=price_range_start,price_range_end=price_range_end)
                    else:
                        gmcfilter(vendor_id=vendor_id)
            success_url = reverse('superadmin_gmc_product_list')
            return HttpResponseRedirect(success_url)
        else:
            print(form.errors)
            context={'form': form,'gmc_qs': gmc_qs,'vendors_list':vendors_list,'brand_list':brand_list}
            return render(request, template_name,context )

    else:
        form = GmcProductForm(prefix='item')
        context={'form': form,'gmc_qs': gmc_qs,'vendors_list':vendors_list,'brand_list':brand_list}
        return render(request, template_name,context )

def superadmin_dashboard_gmcproduct_delete(request, id):
    post = GmcProduct.objects.get(id=id)
    post.delete()
    messages.error(request,"Successfully Deleted product ")
    url = reverse('superadmin_gmc_product_list')
    return HttpResponseRedirect(url)

def gmc_list(request):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    merchant_id = settings.GMC_MERCHANT_ID
    country_code = settings.GMC_COUNTRY_CODE
    merchant = Merchant(merchant_id, country_code)

    # Get all products
    products=None
    try:
        products = list(merchant.products.list())
    except:
        pass

    context = {'products':products}
    return render(request, 'catalog/gmc_list.html',context)

def create_product_sample(merchant,method, **overwrites):

    gmc_list = GmcProduct.objects.filter(publish=True).select_related("vendor_product").select_related('vendor_product__product')
    product_stock=ProductStockRecord.objects.filter(quantity__gt=0).select_related("vendor_product").select_related('vendor_product__product')

    merchant_id = settings.GMC_MERCHANT_ID
    website_url = settings.GMC_WEBSITE_URL

    stock = []
    for ps in product_stock:
        stock.append(ps.vendor_product.id)

    product_list = []

    vp_ids=[p.vendor_product_id for p in gmc_list]
    vps=VendorProduct.objects.filter(id__in=vp_ids).select_related('vendor').select_related('product')

    category_qs = []
    for cat in vps:
        category_qs.append(cat.product.categories.all())

    vp_dict ={vp.id: vp for vp in vps}
    for gmc in gmc_list:
        resource_id = 'online:en:%s:%s' %(settings.GMC_COUNTRY_CODE,str(gmc.offer_id))
        # cust_0,cust_1,cust_2,cust_3,cust_4 = get_custom_labels()
        cust_0 = None
        if gmc.cust_lbl0_from_fld:
            vp = vp_dict.get(gmc.vendor_product_id)
            cust_0 =gmc.cust_lbl0_from_fld
            p1_cust0,p2_cust0=cust_0.split('__')
            if str(p1_cust0) == "vp":
                cust_0 = getattr(vp, str(p2_cust0))

            elif str(p1_cust0)== "p":
                cust_0 = getattr(vp.product, str(p2_cust0))

            elif str(p1_cust0)== "v":
                cust_0 = getattr(vp.vendor, str(p2_cust0))

            elif str(p1_cust0)== "cat":
                # cust_0 = getattr(vp.product.categories.all(), str(p2_cust0))
                cs=vp.product.categories.all()
                cust_0_arr=[]
                for c in cs:
                    lbl0 = getattr(c, str(p2_cust0))
                    cust_0_arr.append(lbl0)
                # print(cust_0_arr,'oooo')
                cust_0 = ','.join(cust_0_arr)

        else:
            cust_0 = gmc.cust_lbl0

        dec = Decimal(1)
        if type(cust_0) is not type(dec):
            cust_0=cust_0
        else:
            cust_0=float(cust_0)

        cust_1= None
        if gmc.cust_lbl1_from_fld:
            vp = vp_dict.get(gmc.vendor_product_id)

            cust_1 =gmc.cust_lbl1_from_fld
            p1_cust1,p2_cust1=cust_1.split('__')
            if str(p1_cust1) == "vp":
                cust_1 = getattr(vp, str(p2_cust1))

            elif str(p1_cust1)== "p":
                cust_1 = getattr(vp.product, str(p2_cust1))

            elif str(p1_cust1)== "v":
                cust_1 = getattr(vp.vendor, str(p2_cust1))

            elif str(p1_cust1)== "cat":
                # cust_1 = getattr(vp.product.categories.all(), str(p2_cust1))

                cs=vp.product.categories.all()
                cust_1_arr=[]
                for c in cs:
                    lbl1 = getattr(c, str(p2_cust1))
                    cust_1_arr.append(lbl1)
                # print(cust_1_arr,'oooo')
                cust_1 = ','.join(cust_1_arr)
                # print(cust_1,'212')
        else:
            cust_1 = gmc.cust_lbl1

        dec = Decimal(1)
        if type(cust_1) is not type(dec):
            cust_1=cust_1
        else:
            cust_1=float(cust_1)

        cust_2 = None
        if gmc.cust_lbl2_from_fld:
            vp = vp_dict.get(gmc.vendor_product_id)

            cust_2 =gmc.cust_lbl2_from_fld
            p1_cust2,p2_cust2=cust_2.split('__')
            if str(p1_cust2) == "vp":
                cust_2 = getattr(vp, str(p2_cust2))

            elif str(p1_cust2)== "p":
                cust_2 = getattr(vp.product, str(p2_cust2))

            elif str(p1_cust2)== "v":
                cust_2 = getattr(vp.vendor, str(p2_cust2))

            elif str(p1_cust2)== "cat":
                # cust_2 = getattr(vp.product.categories.all(), str(p2_cust2))
                cs=vp.product.categories.all()
                cust_2_arr=[]
                for c in cs:
                    lbl2 = getattr(c, str(p2_cust2))
                    cust_2_arr.append(lbl2)
                # print(cust_2_arr,'oooo')
                cust_2 = ','.join(cust_2_arr)
                print(cust_2,'212')
        else:
            cust_2 = gmc.cust_lbl2

        dec = Decimal(1)
        if type(cust_2) is not type(dec):
            cust_2=cust_2
        else:
            cust_2=float(cust_2)

        cust_3 = None
        if gmc.cust_lbl3_from_fld:
            vp = vp_dict.get(gmc.vendor_product_id)

            cust_3 =gmc.cust_lbl3_from_fld
            p1_cust3,p2_cust3=cust_3.split('__')
            if str(p1_cust3) == "vp":
                cust_3 = getattr(vp, str(p2_cust3))

            elif str(p1_cust3)== "p":
                cust_3 = getattr(vp.product, str(p2_cust3))

            elif str(p1_cust3)== "v":
                cust_3 = getattr(vp.vendor, str(p2_cust3))

            elif str(p1_cust3)== "cat":
                # cust_3 = getattr(vp.product.categories.all(), str(p2_cust3))
                cs=vp.product.categories.all()
                cust_3_arr=[]
                for c in cs:
                    lbl3 = getattr(c, str(p2_cust3))
                    cust_3_arr.append(lbl3)
                # print(cust_3_arr,'oooo')
                cust_3 = ','.join(cust_3_arr)
                print(cust_3,'232')
        else:
            cust_3 = gmc.cust_lbl3

        dec = Decimal(1)
        if type(cust_3) is not type(dec):
            cust_3=cust_3
        else:
            cust_3=float(cust_3)

        cust_4 = None
        if gmc.cust_lbl4_from_fld:
            vp = vp_dict.get(gmc.vendor_product_id)

            cust_4 =gmc.cust_lbl4_from_fld
            p1_cust4,p2_cust4=cust_4.split('__')
            if str(p1_cust4) == "vp":
                cust_4 = getattr(vp, str(p2_cust4))

            elif str(p1_cust4)== "p":
                cust_4 = getattr(vp.product, str(p2_cust4))

            elif str(p1_cust4)== "v":
                cust_4 = getattr(vp.vendor, str(p2_cust4))

            elif str(p1_cust4)== "cat":
                # cust_4 = getattr(vp.product.categories.all(), str(p2_cust4))
                cs=vp.product.categories.all()
                cust_4_arr=[]
                for c in cs:
                    lbl4 = getattr(c, str(p2_cust4))
                    cust_4_arr.append(lbl4)
                # print(cust_4_arr,'oooo')
                cust_4 = ','.join(cust_4_arr)
                # print(cust_4,'4')
        else:
            cust_4 = gmc.cust_lbl4

        dec = Decimal(1)
        if type(cust_4) is not type(dec):
            cust_4=cust_4
        else:
            cust_4=float(cust_4)

        gmc_image = None
        image1 = gmc.vendor_product.product.image.name
        image2 = gmc.vendor_product.product.image2.name
        if image1 and not image2:
            gmc_image = gmc.vendor_product.product.image.name
        elif image2 and not image1:
            gmc_image = gmc.vendor_product.product.image2.name
        elif image2 and image1:
            gmc_image = gmc.vendor_product.product.image2.name
        else:
            pass

        if gmc.vendor_product.id in stock:
            entry ={
            "batchId":int(gmc.vendor_product.id),
            "merchantId": merchant_id,
            "method": method,
            "productId":resource_id,
            "product":{
              'offerId':
                  str(gmc.offer_id) ,
              'title':
                  gmc.vendor_product.product.title + ' by example-store.com',
              'description':
                  gmc.vendor_product.product.meta_description,
              'link':
                  website_url +gmc.vendor_product.product.get_absolute_url() ,
              'imageLink':
                  website_url +'/media/'+gmc_image,
              'contentLanguage':
                  settings.GMC_CONTENT_LANGUAGE,
              'targetCountry':
                  settings.GMC_TARGET_COUNTRY,
              'channel':
                  settings.GMC_CHANNEL,
              'brand':
                  gmc.vendor_product.product.brand,
              'customLabel0':
                  cust_0,
              'customLabel1':
                  cust_1,
              'customLabel2':
                  cust_2,
              'customLabel3':
                  cust_3,
              'customLabel4':
                  cust_4,
              'availability':
                  'In Stock',
              'condition':
                  'new',
              'googleProductCategory':
                  'Business & Industrial > Dentistry',
              'price': {
                  'value': float(gmc.vendor_product.get_price()),
                  'currency': 'INR'
              },
              'shipping': [{
                  'country': 'IN',
                  'service': 'Standard shipping',
                  'price': {
                      'value': '0.00',
                      'currency': 'INR'
                  }
              }],
              'shippingWeight': {
                  'value':float(gmc.vendor_product.product.weight_in_grams),
                  'unit': 'grams'
              }
            }
            }

            entry.update(overwrites)
            product_list.append(entry)
        else:
            entry ={
            "batchId":int(gmc.vendor_product.id),
            "merchantId": merchant_id,
            "method": method,
            "productId": resource_id,
            "product":{
              'offerId':
                  str(gmc.offer_id) ,
              'title':
                  gmc.vendor_product.product.title + ' by example-store.com',
              'description':
                  gmc.vendor_product.product.meta_description,
              'link':
                  website_url +gmc.vendor_product.product.get_absolute_url() ,
              'imageLink':
                  website_url +'/media/'+gmc.vendor_product.product.image.name,
              'contentLanguage':
                  settings.GMC_CONTENT_LANGUAGE,
              'targetCountry':
                  settings.GMC_TARGET_COUNTRY,
              'channel':
                  settings.GMC_CHANNEL,
              'brand':
                  gmc.vendor_product.product.brand,
              'customLabel0':
                   cust_0,
              'customLabel1':
                  cust_1,
              'customLabel2':
                  cust_2,
              'customLabel3':
                  cust_3,
              'customLabel4':
                  cust_4,
              'availability':
                  'Out of Stock',
              'condition':
                  'new',
              'googleProductCategory':
                  'Business & Industrial > Dentistry',
              'price': {
                  'value': float(gmc.vendor_product.get_price()),
                  'currency': 'INR'
              },
              'shipping': [{
                  'country': 'IN',
                  'service': 'Standard shipping',
                  'price': {
                      'value': '0.00',
                      'currency': 'INR'
                  }
              }],
              'shippingWeight': {
                  'value':float(gmc.vendor_product.product.weight_in_grams),
                  'unit': 'grams'
              }
            }
            }

            entry.update(overwrites)
            product_list.append(entry)

    return product_list

def gmc_batch_insert(request):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    merchant_id = settings.GMC_MERCHANT_ID
    gmc_qs = GmcProduct.objects.filter(publish=True).select_related("vendor_product").select_related('vendor_product__product')

    country_code = settings.GMC_COUNTRY_CODE
    merchant = Merchant(merchant_id, country_code)
    method = 'insert'
    dry_run = True
    entries = create_product_sample(merchant,method)

    request_body = merchant.products.batch(entries, method)

    messages.success(request,"Successfully Updated All published Products To Mercahant Center  ")
    success_url = reverse('superadmin_gmc_product_list')
    return HttpResponseRedirect(success_url)

def gmc_batch_select_product(request):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    merchant_id = settings.GMC_MERCHANT_ID
    gmc_qs = GmcProduct.objects.all().select_related("vendor_product").select_related('vendor_product__product').select_related('vendor_product__vendor')

    country_code = settings.GMC_COUNTRY_CODE
    merchant = Merchant(merchant_id, country_code)

    if request.method == 'POST' and request.POST.get('filter_type')=='Unpublish':
        checklist = request.POST.getlist('checks')
        gmc_qs = GmcProduct.objects.filter(publish=True).select_related("vendor_product").select_related('vendor_product__product').select_related('vendor_product__vendor')
        method ="delete"
        entries = []
        if checklist:
            for gmc in gmc_qs:
                if str(gmc.offer_id) in checklist:
                    resource_id = 'online:en:%s:%s' %(settings.GMC_COUNTRY_CODE,str(gmc.offer_id))
                    entry = {
                            'batchId': int(gmc.vendor_product.id),
                            'merchantId':merchant_id,
                            'method': method,
                            'productId':resource_id,
                        }

                    entries.append(entry)
        else:
            m_list = list(merchant.products.list())
            product_list=[]

            for product in m_list:
                product_list.append(product.id)

            for gmc in gmc_qs:
                resource_id = 'online:en:%s:%s' %(settings.GMC_COUNTRY_CODE,str(gmc.offer_id))
                if resource_id not in product_list:
                    GmcProduct.objects.filter(publish=True, offer_id=gmc.offer_id).update(publish=False, offer_id=gmc.offer_id)
                else:
                    pass

        delete_product = merchant.products.batch_delete(entries)

        gmc_products = list(merchant.products.list())

        gmc_product_list = list(merchant.products.list())
        product_list=[]
        for product in gmc_product_list:
            product_list.append(product.id)

        for entry in checklist:
            resource_id = 'online:en:%s:%s' %(settings.GMC_COUNTRY_CODE,entry)
            if resource_id not in product_list:
                GmcProduct.objects.filter(publish=True, offer_id=entry).update(publish=False, offer_id=entry)

            else:
                pass
                # messages.success(request,"Product Is Not Deleted From Merchant Center Account %s" %merchant_id)

        messages.success(request,"Successfully Removed All Selected Products From Merchant Center  ")
        success_url = reverse('superadmin_gmc_product_list')
        return HttpResponseRedirect(success_url)

    if request.method == 'POST' and request.POST.get('filter_type')=='Publish':
        checklist = request.POST.getlist('checks')
        gmc_qs = GmcProduct.objects.all().select_related("vendor_product").select_related('vendor_product__product').select_related('vendor_product__vendor')
        website_url = settings.GMC_WEBSITE_URL
        method = 'insert'
        dry_run = True
        entries = []
        stock = []

        if checklist:
            product_stock=ProductStockRecord.objects.filter(quantity__gt=0)
            for ps in product_stock:
                stock.append(ps.vendor_product.id)

            vp_ids=[p.vendor_product_id for p in gmc_qs]
            vps=VendorProduct.objects.filter(id__in=vp_ids).select_related('vendor').select_related('product')

            category_qs = []
            for cat in vps:
                category_qs.append(cat.product.categories.all())

            vp_dict ={vp.id: vp for vp in vps}
            for gmc in gmc_qs:
                if str(gmc.offer_id) in checklist:
                    # print(gmc.offer_id,'check')

                    cust_0 = None
                    if gmc.cust_lbl0_from_fld:
                        vp = vp_dict.get(gmc.vendor_product_id)
                        cust_0 =gmc.cust_lbl0_from_fld
                        p1_cust0,p2_cust0=cust_0.split('__')
                        if str(p1_cust0) == "vp":
                            cust_0 = getattr(vp, str(p2_cust0))

                        elif str(p1_cust0)== "p":
                            cust_0 = getattr(vp.product, str(p2_cust0))

                        elif str(p1_cust0)== "v":
                            cust_0 = getattr(vp.vendor, str(p2_cust0))

                        elif str(p1_cust0)== "cat":
                            # cust_0 = getattr(vp.product.categories.all(), str(p2_cust0))
                            cs=vp.product.categories.all()
                            cust_0_arr=[]
                            for c in cs:
                                lbl0 = getattr(c, str(p2_cust0))
                                cust_0_arr.append(lbl0)
                            # print(cust_0_arr,'oooo')
                            cust_0 = ','.join(cust_0_arr)

                    else:
                        cust_0 = gmc.cust_lbl0

                    dec = Decimal(1)
                    if type(cust_0) is not type(dec):
                        cust_0=cust_0
                    else:
                        cust_0=float(cust_0)

                    cust_1= None
                    if gmc.cust_lbl1_from_fld:
                        vp = vp_dict.get(gmc.vendor_product_id)

                        cust_1 =gmc.cust_lbl1_from_fld
                        p1_cust1,p2_cust1=cust_1.split('__')
                        if str(p1_cust1) == "vp":
                            cust_1 = getattr(vp, str(p2_cust1))

                        elif str(p1_cust1)== "p":
                            cust_1 = getattr(vp.product, str(p2_cust1))

                        elif str(p1_cust1)== "v":
                            cust_1 = getattr(vp.vendor, str(p2_cust1))

                        elif str(p1_cust1)== "cat":
                            # cust_1 = getattr(vp.product.categories.all(), str(p2_cust1))

                            cs=vp.product.categories.all()
                            cust_1_arr=[]
                            for c in cs:
                                lbl1 = getattr(c, str(p2_cust1))
                                cust_1_arr.append(lbl1)
                            # print(cust_1_arr,'oooo')
                            cust_1 = ','.join(cust_1_arr)
                            # print(cust_1,'212')
                    else:
                        cust_1 = gmc.cust_lbl1

                    dec = Decimal(1)
                    if type(cust_1) is not type(dec):
                        cust_1=cust_1
                    else:
                        cust_1=float(cust_1)

                    cust_2 = None
                    if gmc.cust_lbl2_from_fld:
                        vp = vp_dict.get(gmc.vendor_product_id)

                        cust_2 =gmc.cust_lbl2_from_fld
                        p1_cust2,p2_cust2=cust_2.split('__')
                        if str(p1_cust2) == "vp":
                            cust_2 = getattr(vp, str(p2_cust2))

                        elif str(p1_cust2)== "p":
                            cust_2 = getattr(vp.product, str(p2_cust2))

                        elif str(p1_cust2)== "v":
                            cust_2 = getattr(vp.vendor, str(p2_cust2))

                        elif str(p1_cust2)== "cat":
                            # cust_2 = getattr(vp.product.categories.all(), str(p2_cust2))
                            cs=vp.product.categories.all()
                            cust_2_arr=[]
                            for c in cs:
                                lbl2 = getattr(c, str(p2_cust2))
                                cust_2_arr.append(lbl2)
                            # print(cust_2_arr,'oooo')
                            cust_2 = ','.join(cust_2_arr)

                    else:
                        cust_2 = gmc.cust_lbl2

                    dec = Decimal(1)
                    if type(cust_2) is not type(dec):
                        cust_2=cust_2
                    else:
                        cust_2=float(cust_2)

                    cust_3 = None
                    if gmc.cust_lbl3_from_fld:
                        vp = vp_dict.get(gmc.vendor_product_id)

                        cust_3 =gmc.cust_lbl3_from_fld
                        p1_cust3,p2_cust3=cust_3.split('__')
                        if str(p1_cust3) == "vp":
                            cust_3 = getattr(vp, str(p2_cust3))

                        elif str(p1_cust3)== "p":
                            cust_3 = getattr(vp.product, str(p2_cust3))

                        elif str(p1_cust3)== "v":
                            cust_3 = getattr(vp.vendor, str(p2_cust3))

                        elif str(p1_cust3)== "cat":
                            # cust_3 = getattr(vp.product.categories.all(), str(p2_cust3))
                            cs=vp.product.categories.all()
                            cust_3_arr=[]
                            for c in cs:
                                lbl3 = getattr(c, str(p2_cust3))
                                cust_3_arr.append(lbl3)
                            # print(cust_3_arr,'oooo')
                            cust_3 = ','.join(cust_3_arr)

                    else:
                        cust_3 = gmc.cust_lbl3

                    dec = Decimal(1)
                    if type(cust_3) is not type(dec):
                        cust_3=cust_3
                    else:
                        cust_3=float(cust_3)

                    cust_4 = None
                    if gmc.cust_lbl4_from_fld:
                        vp = vp_dict.get(gmc.vendor_product_id)

                        cust_4 =gmc.cust_lbl4_from_fld
                        p1_cust4,p2_cust4=cust_4.split('__')
                        if str(p1_cust4) == "vp":
                            cust_4 = getattr(vp, str(p2_cust4))

                        elif str(p1_cust4)== "p":
                            cust_4 = getattr(vp.product, str(p2_cust4))

                        elif str(p1_cust4)== "v":
                            cust_4 = getattr(vp.vendor, str(p2_cust4))

                        elif str(p1_cust4)== "cat":
                            # cust_4 = getattr(vp.product.categories.all(), str(p2_cust4))
                            cs=vp.product.categories.all()
                            cust_4_arr=[]
                            for c in cs:
                                lbl4 = getattr(c, str(p2_cust4))
                                cust_4_arr.append(lbl4)
                            # print(cust_4_arr,'oooo')
                            cust_4 = ','.join(cust_4_arr)
                            # print(cust_4,'4')
                    else:
                        cust_4 = gmc.cust_lbl4

                    dec = Decimal(1)
                    if type(cust_4) is not type(dec):
                        cust_4=cust_4
                    else:
                        cust_4=float(cust_4)

                    gmc_image = None
                    image1 = gmc.vendor_product.product.image.name
                    image2 = gmc.vendor_product.product.image2.name
                    if image1 and not image2:
                        gmc_image = gmc.vendor_product.product.image.name
                    elif image2 and not image1:
                        gmc_image = gmc.vendor_product.product.image2.name
                    elif image2 and image1:
                        gmc_image = gmc.vendor_product.product.image2.name
                    else:
                        pass

                    # cust_0,cust_1,cust_2,cust_3,cust_4 = get_custom_labels()
                    resource_id = 'online:en:%s:%s' %(settings.GMC_COUNTRY_CODE,str(gmc.offer_id))
                    if gmc.vendor_product.id in stock:
                        entry ={
                        "batchId":int(gmc.vendor_product.id),
                        "merchantId": merchant_id,
                        "method": method,
                        "productId":resource_id,
                        "product":{
                          'offerId':
                              str(gmc.offer_id),
                          'title':
                              gmc.vendor_product.product.title + ' by example-store.com',
                          'description':
                              gmc.vendor_product.product.meta_description,
                          'link':
                              website_url +gmc.vendor_product.product.get_absolute_url() ,
                          'imageLink':
                              website_url +'/media/'+gmc_image,
                          'contentLanguage':
                              settings.GMC_CONTENT_LANGUAGE,
                          'targetCountry':
                              settings.GMC_TARGET_COUNTRY,
                          'channel':
                              settings.GMC_CHANNEL,
                          'brand':
                              gmc.vendor_product.product.brand,
                          'customLabel0':
                             cust_0,
                           'customLabel1':
                              cust_1,
                           'customLabel2':
                              cust_2,
                           'customLabel3':
                              cust_3,
                           'customLabel4':
                              cust_4,
                          'availability':
                              'In Stock',
                          'condition':
                              'new',
                          'googleProductCategory':
                              'Business & Industrial > Dentistry',
                          'price': {
                              'value': float(gmc.vendor_product.get_price()),
                              'currency': 'INR'
                          },
                          'shipping': [{
                              'country': 'IN',
                              'service': 'Standard shipping',
                              'price': {
                                  'value': '0.00',
                                  'currency': 'INR'
                              }
                          }],
                          'shippingWeight': {
                              'value':float(gmc.vendor_product.product.weight_in_grams),
                              'unit': 'grams'
                          }
                        }
                        }
                        # entry.update(overwrites)
                        entries.append(entry)
                    else:
                        entry ={
                        "batchId":int(gmc.vendor_product.id),
                        "merchantId": merchant_id,
                        "method": method,
                        "productId": resource_id,
                        "product":{
                          'offerId':
                              str(gmc.offer_id),
                          'title':
                              gmc.vendor_product.product.title + ' by example-store.com',
                          'description':
                              gmc.vendor_product.product.meta_description,
                          'link':
                              website_url +gmc.vendor_product.product.get_absolute_url() ,
                          'imageLink':
                              website_url +'/media/'+gmc.vendor_product.product.image.name,
                          'contentLanguage':
                              settings.GMC_CONTENT_LANGUAGE,
                          'targetCountry':
                              settings.GMC_TARGET_COUNTRY,
                          'channel':
                              settings.GMC_CHANNEL,
                          'brand':
                              gmc.vendor_product.product.brand,
                           'customLabel0':
                              cust_0,
                           'customLabel1':
                              cust_1,
                           'customLabel2':
                              cust_2,
                           'customLabel3':
                              cust_3,
                           'customLabel4':
                              cust_4,
                          'availability':
                              'Out of Stock',
                          'condition':
                              'new',
                          'googleProductCategory':
                              'Business & Industrial > Dentistry',
                          'price': {
                              'value': float(gmc.vendor_product.get_price()),
                              'currency': 'INR'
                          },
                          'shipping': [{
                              'country': 'IN',
                              'service': 'Standard shipping',
                              'price': {
                                  'value': '0.00',
                                  'currency': 'INR'
                              }
                          }],
                          'shippingWeight': {
                              'value':float(gmc.vendor_product.product.weight_in_grams),
                              'unit': 'grams'
                          }
                        }
                        }

                        entries.append(entry)
        else:
            gmc_qs = GmcProduct.objects.filter(publish=False).select_related("vendor_product").select_related('vendor_product__product').select_related('vendor_product__vendor')
            m_list = list(merchant.products.list())
            product_list=[]

            for product in m_list:
                product_list.append(product.id)

            for gmc in gmc_qs:
                resource_id = 'online:en:%s:%s' %(settings.GMC_COUNTRY_CODE,str(gmc.offer_id))
                if resource_id in product_list:
                    GmcProduct.objects.filter(publish=False, offer_id=gmc.offer_id).update(publish=True, offer_id=gmc.offer_id)
                else:
                    pass

        request_body = merchant.products.batch(entries, method)

        gmc_products = list(merchant.products.list())

        m_list = list(merchant.products.list())
        product_list=[]

        for product in m_list:
            product_list.append(product.id)

        for check in checklist:
            resource_id = 'online:en:%s:%s' %(settings.GMC_COUNTRY_CODE,check)
            # print(resource_id,'juj')
            if resource_id in product_list:
                GmcProduct.objects.filter(publish=False, offer_id=check).update(publish=True, offer_id=check)
            else:
                # print('not added')
                pass

        messages.success(request,"Successfully Added All Selected Products To Merchant Center")
        success_url = reverse('superadmin_gmc_product_list')
        return HttpResponseRedirect(success_url)

    if request.method == 'POST' and request.POST.get('filter_type')=='Delete':
        checklist = request.POST.getlist('checks')
        for checked in checklist:
            post = GmcProduct.objects.get(offer_id=checked)
            if post.publish == False:
                post.delete()
            else:
                pass
        messages.error(request,"Successfully Deleted All Selected Product ")
        url = reverse('superadmin_gmc_product_list')
        return HttpResponseRedirect(url)

    context={'gmc_qs': gmc_qs,}
    template_name='catalog/superadmin_dashboard_gmc_product_list.html'
    return render(request, template_name,context )

# def cust_gmc_filter(vendor_id,form,brand_name=None,price_range_end=None,price_range_start=None):
#     gmc_qs = GmcProduct.objects.all().select_related('vendor_product').select_related('vendor_product__product').select_related('vendor_product__vendor')

#     gmc_list = []
#     for gmc in gmc_qs:
#         gmc_list.append(gmc.vendor_product.id)

#     cust_lbl0 = form.cleaned_data.get('cust_lbl0')
#     cust_lbl1 = form.cleaned_data.get('cust_lbl1')
#     cust_lbl2 = form.cleaned_data.get('cust_lbl2')
#     cust_lbl3 = form.cleaned_data.get('cust_lbl3')
#     cust_lbl4 = form.cleaned_data.get('cust_lbl4')
#     cust_lbl0_from_fld = form.cleaned_data.get('cust_lbl0_from_fld')
#     cust_lbl1_from_fld = form.cleaned_data.get('cust_lbl1_from_fld')
#     cust_lbl2_from_fld = form.cleaned_data.get('cust_lbl2_from_fld')
#     cust_lbl3_from_fld = form.cleaned_data.get('cust_lbl3_from_fld')
#     cust_lbl4_from_fld = form.cleaned_data.get('cust_lbl4_from_fld')

#     if vendor_id and brand_name and not price_range_start and not price_range_end:
#         vendor_list = VendorProduct.objects.filter(product__brand__icontains=brand_name,vendor__id=vendor_id).select_related('product').select_related('vendor')

#     elif vendor_id and not brand_name and  price_range_start and  price_range_end:
#         vendor_list = VendorProduct.objects.filter(vendor__id=vendor_id,price_incl_tax__gte=price_range_start,price_incl_tax__lte=price_range_end ).select_related('product').select_related('vendor')
#     elif vendor_id and not brand_name and not price_range_start and not price_range_end:
#         vendor_list = VendorProduct.objects.filter(vendor__id=vendor_id).select_related('product').select_related('vendor')
#     else:
#         vendor_list = VendorProduct.objects.filter(product__brand__icontains=brand_name,vendor__id=vendor_id,price_incl_tax__gte=price_range_start,price_incl_tax__lte=price_range_end ).select_related('product').select_related('vendor')

#     for vp in vendor_list:
#         if int(vp.id) in gmc_list:
#                 GmcProduct.objects.filter(vendor_product = vp).update(cust_lbl0=cust_lbl0,cust_lbl1=cust_lbl1,cust_lbl2=cust_lbl2,cust_lbl3=cust_lbl3,cust_lbl4=cust_lbl4,cust_lbl0_from_fld=cust_lbl0_from_fld ,cust_lbl1_from_fld=cust_lbl1_from_fld , cust_lbl2_from_fld=cust_lbl2_from_fld,cust_lbl3_from_fld=cust_lbl3_from_fld ,cust_lbl4_from_fld=cust_lbl4_from_fld)
#         else:
#             success_url = reverse('superadmin_gmc_product_list')
#             return HttpResponseRedirect(success_url)

#     return cust_gmc_filter

def superadmin_gmc_product_apply_cust_labels(request, template_name='catalog/superadmin_dashboard_gmc_product_apply_cust_labels.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    gmc_qs = GmcProduct.objects.all().select_related('vendor_product').select_related('vendor_product__product').select_related('vendor_product__vendor')

    if request.method == 'POST' and request.POST.getlist('checks'):
        checklist = request.POST.getlist('checks')
        # print(checklist)
        form = GmcCustomlabelForm(request.POST)
        if form.is_valid():
            for checked in checklist:
                cust_lbl0 = form.cleaned_data.get('cust_lbl0')
                cust_lbl1 = form.cleaned_data.get('cust_lbl1')
                cust_lbl2 = form.cleaned_data.get('cust_lbl2')
                cust_lbl3 = form.cleaned_data.get('cust_lbl3')
                cust_lbl4 = form.cleaned_data.get('cust_lbl4')
                cust_lbl0_from_fld = form.cleaned_data.get('cust_lbl0_from_fld')
                cust_lbl1_from_fld = form.cleaned_data.get('cust_lbl1_from_fld')
                cust_lbl2_from_fld = form.cleaned_data.get('cust_lbl2_from_fld')
                cust_lbl3_from_fld = form.cleaned_data.get('cust_lbl3_from_fld')
                cust_lbl4_from_fld = form.cleaned_data.get('cust_lbl4_from_fld')

                GmcProduct.objects.filter(vendor_product__id = checked).update(cust_lbl0=cust_lbl0,cust_lbl1=cust_lbl1,cust_lbl2=cust_lbl2,cust_lbl3=cust_lbl3,cust_lbl4=cust_lbl4,cust_lbl0_from_fld=cust_lbl0_from_fld ,cust_lbl1_from_fld=cust_lbl1_from_fld , cust_lbl2_from_fld=cust_lbl2_from_fld,cust_lbl3_from_fld=cust_lbl3_from_fld ,cust_lbl4_from_fld=cust_lbl4_from_fld)

        else:
            print(form.errors)
            context={'form': form,'gmc_qs': gmc_qs,}
            return render(request, template_name, context)
        success_url = reverse('superadmin_gmc_product_list')
        return HttpResponseRedirect(success_url)

    else:
        form = GmcCustomlabelForm()
        context = {'gmc_qs':gmc_qs,'form':form,}
        return render(request, template_name,context )

from django.db.models import Count

def add_to_cart_thumbnail(request):
    product_slug = request.POST.get('product', None)
    vendor_id = request.POST.get('vendor', None)
    quantity = request.POST.get('quantity',1)

    # quantity = 1
    # vendor_id = None
    # product_slug = None
    # quantity = None
    # print(request.POST,'request.POST')
    # for k, v in request.POST.items():
    #     if k.endswith('vendor_id'):
    #         vendor_id = v
    #     if k.endswith('product_slug'):
    #         product_slug = v
    #     if k.endswith('quantity'):
    #         quantity = v

    if vendor_id == None:
        logger.error("Add to cart : vendor_id is empty")
        raise RuntimeError("Add to cart : vendor_id is required !")

    if product_slug == None:
        logger.error("Add to cart : product_slug is empty")
        raise RuntimeError("Add to cart : product_slug is required !")

    if settings.ECOMM_COUNTRY == "UK":
        serviceable=get_servicable_vendors(request,vendor_id)
        if not serviceable:
            errors_dict = {}
            e2 = "Product Is Not Serviceable To The Entered Postcode."
            errors_dict['messages'] = e2
            return HttpResponseBadRequest(json.dumps(errors_dict))
        
    # form = ProductAddToCartForm(request.POST,
    #                             label_suffix=':', prefix="%s-%s" % (vendor_id, product_slug))

    # # check if posted data is valid
    # if form.is_valid():

    try:
        cart.cart2.add_to_cart(request, product_slug, vendor_id, quantity)

    except NotEnoughProductStockWithVendorError as e2:
        logger.exception("Unable to add product to cart.")
        errors_dict = {}
        errors_dict["%s-%s-%s" % (vendor_id, product_slug, 'quantity')] = str(e2)
        errors_dict['messages'] = str(e2)
        return HttpResponseBadRequest(json.dumps(errors_dict))
    except Exception as e:
        logger.exception("Unable to add product to cart.")
        errors_dict = {}
        errors_dict["%s-%s-%s" % (vendor_id, product_slug, 'quantity')] = \
            str("Some error occurred. Unable to add product to cart.")
        errors_dict['messages'] = "some error occurred"

        return HttpResponseBadRequest(json.dumps(errors_dict))

    else:
        html = ''
        messages.add_message(request, messages.INFO, "Product added to cart.")

        django_messages = []
        for message in messages.get_messages(request):
            django_messages.append({
                "level": message.level,
                "message": message.message,
                "extra_tags": message.tags,
            })

        basket_item_count = get_basket_count(request,vendor_id,product_slug)

        data = {}
        data['html'] = html
        data['product_count'] = basket_item_count
        data['success'] = True
        data['messages'] = django_messages
        response = json.dumps(data)
        return HttpResponse(response)
    finally:
        pass

    # else:
    #     print(form.errors)
    #     # html = form.errors.as_ul()
    #     # response = json.dumps({'success': 'False', 'html': html})
    #     errors_dict = {}
    #     if form.errors:
    #         for error in form.errors:
    #             e = form.errors[error]
    #             errors_dict["%s-%s-%s" % (vendor_id, product_slug, error)] = str(striptags(e))

    #     return HttpResponseBadRequest(json.dumps(errors_dict))


def pro_notify_to_vendor(request):

    # v_eml_without_null_value = []
    # v_name = []
    # v_eml = []
    # pr_id = []
    # pr_price = []
    # v_product_img = []
    # product_name = []
    # v_product_qty = []
    # a = ProductStockSummary.objects.values('quantity', 'vendor_product', 'vendor_product_id' , 'vendor_product__threshold_qty' )
    # for k in a:
    #  if (k['quantity'] < k['vendor_product__threshold_qty']):
    #     pr_id.append(k['vendor_product_id'])
    # for pr in pr_id:
    #     vv = VendorProduct.objects.get(id = pr)
    #     pr_price.append(vv.price_incl_tax)
    #     v_eml.append(vv.vendor.email)
    #     v_name.append(vv.vendor.title)
    #     v_product_img.append(vv.product.image)
    #     v_product_qty.append(vv.product.quantity)
    #     product_name.append(vv.product.title)
    # v_eml = list(set(v_eml))
    # for string in v_eml:
    #     if (string != ""):
    #         v_eml_without_null_value.append(string)
    # context = {'vender_title': v_name, 'product_img' : v_product_img, 'product_price' :pr_price, 'product_title': product_name, product_qty : v_product_qty}
    # try:
    #     logger.error("product notification to vendor")
    #     send_mail_util('mailers_inline_css/stock_notify_to_vendor.html', "notify to vendor",[v_eml_without_null_value],
    #                    request, context)
    # except Exception as e:
    #     # log errors to log file
    #     logger.exception("error while sending product notification email to vendor.")






    v_eml_without_null_value = [] 
    v_name = []
    v_eml = [] 
    pr_id = []
    pr_price = []
    v_product_img = []
    product_name = []
    v_product_qty = []

    v_idd = []

    detail_dic = {}
    record = []

    a = ProductStockSummary.objects.values('quantity', 'vendor_product', 'vendor_product_id' , 'vendor_product__threshold_qty' ) 

    for k in a: 
        if (k['vendor_product__threshold_qty'] != None):
            pr_id.append(k['vendor_product_id']) 

    vendor_id = Vendor.objects.all()
    for v_id in vendor_id:
        v_idd.append(v_id.id)

    for pr in pr_id:
        vv = VendorProduct.objects.get(id = pr)
        vender_detai = {'vendor_id' : vv.vendor.id, 'pri' :  vv.price_incl_tax, 'emai': vv.vendor.email, 'ven_name' : vv.vendor.title, 'pro_img': vv.product.image, 'pro_qty' :vv.product.quantity, 'product_name' : vv.product.title}
        record.append(vender_detai)
        detail_dic[vv.vendor.id]=record

    fina = []
    for se, v in detail_dic.items():
        for af in v:
            for ag in v:
                v_eml_without_null_value = ag['emai']

                try:
                    logger.error("product notification to vendor")
                    if v_eml_without_null_value:
                        context = {'vender_title': ag['ven_name'], 'product_img' : ag['pro_img'], 'product_price' :ag['pri'], 'product_title': ag['product_name'], 'product_qty' : ag['pro_qty']}
                        send_mail_utill('mailers_inline_css/stock_notify_to_vendor.html', 'notify to vendor',[v_eml_without_null_value],request, context)
                except Exception as e:
                    # log errors to log file
                    logger.exception("error while sending product notification email to vendor.")
                    print(ag['ven_name'], 'nnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnnn' )








from catalog.models import BackInStkNotify

def back_to_notified(request):
    variant_product_id = request.GET.get('variant_product_id', None)
    email = request.GET.get('email', None)
    print(variant_product_id, email)

    eml = []
    vali = BackInStkNotify.objects.all()
    for em in vali:
        eml.append(em.cust_email)

    prod_detail = VendorProduct.objects.get(id=variant_product_id)
    product_stock = ProductStockSummary.objects.get(vendor_product__id=variant_product_id)
    if (product_stock.quantity > product_stock.vendor_product.threshold_qty):

        context_dict = {'product_img' : prod_detail.product.image, 'product_price' :prod_detail.price_incl_tax, 'product_title': prod_detail.product}
        try:
            logger.error("product notification to customer success")
            send_mail_util('mailers_inline_css/product_notify_to_customer.html',"product back to stock", [email], request, context_dict)
        except Exception as e:
            # log errors to log file
            logger.exception("error while sending product notification email to customer.")

        data = {
        'msg':"we will notify soon"
        }
    return JsonResponse(data)




def service_zipcode(request):
    postcode = request.POST.get('user_pref_pincode', None)
    vendor_slug = request.POST.get('vendor', None)
    if settings.ECOMM_COUNTRY == "UK":
        if request.method == 'POST':
            import requests
            data = {}
            postdata = request.POST.copy()
            # if "submit" in postdata and postdata['submit'] == 'Go':
            postcode = postdata.get('user_pref_pincode', None)
            vendor_slug = postdata.get('vendor', None)
        # print(pin,"fdffdfddf")
            r = requests.get('https://api.postcodes.io/postcodes/%s/validate' % (postcode,),verify=False)
            is_valid = r.json().get('result')
            if not is_valid:
                data['success'] = False
                data['city'] = ""
                request.session['city'] = ""

                data['message'] = "Invalid postcode  %s" % postcode
                return JsonResponse(data)

                # raise Http404("Invalid postcode %s" % postcode)
            else:
                postcodes_split = str(postcode).split(" ")
                outcode = postcodes_split[0]   

                # vendor = Vendor.objects.get(slug=vendor_slug)
                # v_zp = VendorZipCode.objects.filter(vendor__slug=str(vendor_slug),outward_code=outcode )
                if not vendor_slug:
                    v_zp = Vendor.objects.filter(all_postcode=True).exists()
                    if not v_zp:
                        v_zp = VendorZipCode.objects.filter(outward_code__iexact=outcode,vendor__all_postcode=False)
                else:
                    v_zp = Vendor.objects.filter(slug=vendor_slug,all_postcode=True).exists()
                    if not v_zp:
                        v_zp = VendorZipCode.objects.filter(vendor__slug=vendor_slug, outward_code__iexact=outcode,vendor__all_postcode=False)
                    
                # v_zp = VendorZipCode.objects.get(vendor__slug=str(vendor_slug),outward_code=outcode )
                if not v_zp:
                    # request.session['user_pref_pincode'] = postcode
                    if 'user_pref_pincode' in request.session.keys():
                        del request.session['user_pref_pincode']
                    data['success'] = False
                    data['city'] = ""
                    request.session['city'] = ""

                    data['message'] = "Service to  postcode  %s is not available" % postcode
                    return JsonResponse(data)
                    # raise Http404("Service to  postcode  %s is not available" % postcode)
                else:
                    request.session['user_pref_pincode'] = postcode
                    request.session['city'] = "Bengaluru"
                    data['city'] = "Bengaluru"

                    data['success'] = True
                    data['message'] = "Service to  postcode  %s is available" % postcode
                    return JsonResponse(data)


    else:
        if not vendor_slug:
            v_zp = VendorZipCode.objects.filter(zipcode__zipcode=postcode)
        else:
            v_zp = VendorZipCode.objects.filter(vendor__slug=vendor_slug, zipcode__zipcode=postcode)
        data = {}
        if not v_zp:
            if 'user_pref_pincode' in request.session.keys():
                del request.session['user_pref_pincode']
            # request.session['user_pref_pincode'] = postcode
            data['success'] = False
            data['city'] = ""
            request.session['city'] = ""
            data['message'] = "Service to  pincode  %s is not available" % postcode
            return JsonResponse(data)
            # raise Http404("Service to  postcode  %s is not available" % postcode)
        else:
            request.session['user_pref_pincode'] = postcode
            request.session['city'] = "Bengaluru"
            data['success'] = True
            data['message'] = "Service to  pincode  %s is available" % postcode
            return JsonResponse(data)



def vendor_page_search_products(request,vendor_slug, template_name="search/search.html"):
    wishlist_list =[]
    wishlist_items = []
    v_stock_list1 = []
    vendor_list = []
    try:
        vendor = Vendor.objects.get(slug=vendor_slug)
        vendor_list.append(vendor.id)
    except:
        pass
    
    v_stocks = ProductStockSummary.objects.filter(quantity=0)
    for stock in v_stocks:

        v_stock_list1.append(stock.vendor_product.id)
        
    # print(v_stock_list,"hhhhhhhhhhhhhhhh")
    if request.user.is_authenticated:
        wishlist_items = WishlistItem.objects.filter(wishlist__customer=request.user)
        
    for wish in wishlist_items:
        wishlist_list.append(wish.vendor_product.product.id)
    q = None
    page = 1
    no_of_products = settings.PRODUCTS_PER_PAGE
    products_found = 0
    cust_category = None
    show_paginator = False
    if settings.ECOMM_COUNTRY == "UK":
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

    search_url_full_path = request.get_full_path()
    search_url_full_path = replace_or_delete_query_param(search_url_full_path, {'page': ''}, replace=False, delete=True)

    # append if any other parameters required in url
    search_url = reverse('vendor_search_products', kwargs={'vendor_slug':vendor_slug})
    show_extra_filters_url = "&exf"
    search_url_full_path = replace_or_delete_query_param(search_url_full_path, {'exf': ''}, replace=True, delete=False)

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

    discount_percent_facet = build_discount_percent_facet()
    availability_facet = build_availability_facet()
    new_arrivals_facet = build_new_arrivals_facet()
    sort_facet = build_sort_facet()
    cod_facet = build_cod_facet()
    review_rating_facet = build_review_rating_facet()
    price_range_facet = build_price_range_facet(min_price, max_price)
    price_range_facet_new = build_price_range_facet_new(min_price, max_price)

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

    if settings.ECOMM_COUNTRY == "IN":
        serviceable_list = get_user_pincode_vendors(request)
        kwargs.update({
        "wishlist_list":wishlist_list,   
        'v_stock_list1':v_stock_list1,    
        "page": page,
        "products_per_page": no_of_products,
        "instock": availability_facet.get(instock).get('instock'),
        "sort": sorting_list,
        "min-price": min_price,
        "max-price": max_price
        })
        if serviceable_list:
            kwargs.update({
                "vendors":serviceable_list,
            })
    else:
        kwargs.update({
            "vendors":vendor_list,
            "wishlist_list":wishlist_list,
            
            'v_stock_list1':v_stock_list1,
            
            "page": page,
            "products_per_page": no_of_products,
            "instock": availability_facet.get(instock).get('instock'),
            "sort": sorting_list,
            "min-price": min_price,
            "max-price": max_price
        })

    data = search.get_products_solr(q, **kwargs)

    response = data.get('response')
    products_found = response.get('numFound')

    if products_found > no_of_products:
        show_paginator = True

    vendor_list, categories_list, brand_list, price, discount_percent = build_facet(
        request, search_url_full_path, data, show_extra_filters, categories, brands, vendors)

    if not category:
        cat_count_dict = {}
        for cat in categories_list:
            cat_count_dict[cat.get('id')]=cat.get('product_count')
        # print(cat_count_dict)
        search_categories_tree = category_tree_left_facet([cat.get('id') for cat in categories_list], cat_count_dict)

    products = build_products(request, cust_category, data)
    
    vendor_slug = vendor_slug
    return render(request, template_name, locals())

def basket_list(request, template_name="catalog/basket_list.html"):
    basket_list = Package.objects.all()
    return render(request, template_name, locals())
    # pass