import collections
import csv
import datetime
import json as simplejson
# import the logging library
import logging
import os
import attr
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from django.core.files import File
from urllib.request import urlopen

from django.core.files.temp import NamedTemporaryFile
from myecommshop.settings import USE_SHARED_CATALOG
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.flatpages.models import FlatPage
from django.contrib.gis.geoip2 import GeoIP2
from django.urls import reverse
from django.core.exceptions import ObjectDoesNotExist
from django.db import transaction
from django.db.models import Avg, Count
from django.db.models import Q
from django.http import HttpResponse, HttpResponseBadRequest, Http404, HttpResponsePermanentRedirect
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.shortcuts import render, redirect
from django.template import RequestContext
from django.template.defaultfilters import striptags
from django.urls import reverse, reverse_lazy
from django.utils.encoding import force_text
from django.utils.text import slugify
from ipware.ip import get_ip
from django.http import JsonResponse
from .models import Vendor, Brand, Category, VendorProduct, HomePageConfig, HomePageConfigRow, PageChunk,PageChunkItem, RowChunk, Row
from .models import CategoryLandingPageConfig, BrandLandingPageConfig, VendorLandingPageConfig, VendorCategoryPageConfig, VendorBrandPageConfig
from .models import ShopByBrandBanner, ShopByVendorBanner, OrderThankYouBanner, HomePageConfigRow, HomePageMainBanner, HomePageSubBanner1, HomePageSubBanner2, BrandLandingPageConfigRow, CategoryLandPageConfigRow, VendorLandingPageConfigRow, VendorCategoryPageConfigRow, VendorBrandPageConfigRow
from .forms import SpecLandingPageForm, HomePageConfigForm, PageChunkForm, PageChunkItemFormset, RowForm, RowChunkForm
from .forms import CategoryLandingPageConfigForm, BrandLandingPageConfigForm, VendorLandingPageConfigForm, VendorCategoryPageConfigForm, VendorBrandPageConfigForm

#********************** GENERIC DATA *************************************


page_name_dict =  {
    'home-page':'Home Page',
    'brand-home-page':'Brand Landing Page',
    'cat-home-page':'Category Landing Page',
    'v-home-page':'Vendor Landing Page',
    'v-brand-home-page':'Vendor Brand Page',
    'v-cat-home-page':'Vendor Category Page',
    'shop-by-brand':'Shop By Brand Page',
    'shop-by-vendor':'Shop By Vendor Page',
    'order-thank-you-banner':'Order Thank You Page',
    }


page_name_urls_dict =  {
    'home-page':reverse_lazy('home_page_config_list'),
    'brand-home-page':reverse_lazy('landing_page_config_list', kwargs={'page_type_slug':'brand-home-page'}),
    'cat-home-page':reverse_lazy('landing_page_config_list', kwargs={'page_type_slug':'cat-home-page'}),
    'v-home-page':reverse_lazy('landing_page_config_list', kwargs={'page_type_slug':'v-home-page'}),
    'v-brand-home-page':reverse_lazy('landing_page_config_list', kwargs={'page_type_slug':'v-brand-home-page'}),
    'v-cat-home-page':reverse_lazy('landing_page_config_list', kwargs={'page_type_slug':'v-cat-home-page'}),
    'shop-by-brand':reverse_lazy('special_landing_page_config_list', kwargs={'page_type_slug':'shop-by-brand'}),
    'shop-by-vendor':reverse_lazy('special_landing_page_config_list', kwargs={'page_type_slug':'shop-by-vendor'}),
    'order-thank-you-banner':reverse_lazy('special_landing_page_config_list', kwargs={'page_type_slug':'order-thank-you-banner'}),

    }


models_dict = {
    'home-page':HomePageConfig,
    'brand-home-page':BrandLandingPageConfig,
    'cat-home-page':CategoryLandingPageConfig,
    'v-home-page':VendorLandingPageConfig,
    'v-brand-home-page':VendorBrandPageConfig,
    'v-cat-home-page':VendorCategoryPageConfig,
    'shop-by-brand':ShopByBrandBanner,
    'shop-by-vendor':ShopByVendorBanner,
    'order-thank-you-banner':OrderThankYouBanner,
    }
rel_models_dict = {
    'home-page':HomePageConfigRow,
    'brand-home-page':BrandLandingPageConfigRow,
    'cat-home-page':CategoryLandPageConfigRow,
    'v-home-page':VendorLandingPageConfigRow,
    'v-brand-home-page':VendorBrandPageConfigRow,
    'v-cat-home-page':VendorCategoryPageConfigRow,
    }
banner_rel_models_dict = {
'main-banner':HomePageMainBanner,
'sub-banner-1':HomePageSubBanner1,
'sub-banner-2':HomePageSubBanner2,
}

page_forms_dict = {
    'brand-home-page':BrandLandingPageConfigForm,
    'cat-home-page':CategoryLandingPageConfigForm,
    'v-home-page':VendorLandingPageConfigForm,
    'v-brand-home-page':VendorBrandPageConfigForm,
    'v-cat-home-page':VendorCategoryPageConfigForm,
    }

special_page_list = ['shop-by-brand', 'shop-by-vendor', 'order-thank-you-banner']

banner_chunk_types = [ 'banner', 'brand-banner', 'cat-banner', 'vendor-banner', 'vendor-brand-banner', 'vendor-cat-banner', 'sbb-banner',  'sbv-banner', 'order-thank-you-banner',]

def get_models_by_page_type(page_type_slug):
    model = models_dict.get(page_type_slug)
    rel_model = rel_models_dict.get(page_type_slug)
    return model, rel_model

def get_banner_rel_model(banner_type_slug):
    banner_rel_model = banner_rel_models_dict.get(banner_type_slug)
    return banner_rel_model

#****************** PAGE CONFIG FOR DASHBOARD ****************************
def page_config(request, template_name="catalog/superadmin_dashboard_page_config.html"):

    use_shared_catalog = USE_SHARED_CATALOG
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    context = {
    }
    return render(request, template_name, context)

#**************** HOME PAGE CONFIG ***************************************
def home_page_config_list(request, template_name="catalog/homepage_config_object_form.html"):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    context = {}
    homepageconfig = None
    row_details = []
    main_banner_list = []
    sub_banner1_list = []
    sub_banner2_list = []
    row_create_url = None
    try:
        homepageconfig = HomePageConfig.objects.first()
        if not homepageconfig:
                homepageconfig = HomePageConfig()
                homepageconfig.save()
        if homepageconfig:
            row_details = homepageconfig.config_rows.all()
            main_banner_list = homepageconfig.main_banners.all()
            sub_banner1_list = homepageconfig.sub_banner1s.all()
            sub_banner2_list = homepageconfig.sub_banner2s.all()

        row_create_url = reverse('create_row', kwargs={'page_type_slug':'home-page', 'page_id':homepageconfig.id,})
    except HomePageConfig.DoesNotExist:
        pass
    context.update({
        'rows':row_details,
        'main_banner_list':main_banner_list,
        'sub_banner1_list':sub_banner1_list,
        'sub_banner2_list':sub_banner2_list,
        'object':homepageconfig,
        'page_type_slug':'home-page',
        'main_banner_slug':'main-banner',
        'sub_banner1_slug':'sub-banner-1',
        'sub_banner2_slug':'sub-banner-2',
        'row_create_url':row_create_url,
    })
    if request.method == 'POST':
        homepage_form = HomePageConfigForm(request.POST)
        if homepage_form.is_valid():

            height = homepage_form.cleaned_data.get('height')
            mobile_view_height = homepage_form.cleaned_data.get('mobile_view_height')
            sub_banner1_height = homepage_form.cleaned_data.get('sub_banner1_height')
            mobile_view_sub_banner1_height = homepage_form.cleaned_data.get('mobile_view_sub_banner1_height')
            sub_banner2_height = homepage_form.cleaned_data.get('sub_banner2_height')
            mobile_view_sub_banner2_height = homepage_form.cleaned_data.get('mobile_view_sub_banner2_height')
            main_banner_cols = homepage_form.cleaned_data.get('main_banner_cols')
            sub_banner_cols = homepage_form.cleaned_data.get('sub_banner_cols')
            is_full_width = homepage_form.cleaned_data.get('is_full_width')

            homepageconfig.height = height
            homepageconfig.mobile_view_height = mobile_view_height
            homepageconfig.sub_banner1_height = sub_banner1_height
            homepageconfig.mobile_view_sub_banner1_height = mobile_view_sub_banner1_height
            homepageconfig.sub_banner2_height = sub_banner2_height
            homepageconfig.mobile_view_sub_banner2_height = mobile_view_sub_banner2_height
            homepageconfig.main_banner_cols = main_banner_cols
            homepageconfig.sub_banner_cols = sub_banner_cols
            homepageconfig.is_full_width = is_full_width
            homepageconfig.save()

            success_url = reverse('page_config')
            return HttpResponseRedirect(success_url)
        else:
            print(homepage_form.errors)
            context.update({'homepage_form':homepage_form,})
            templ_name = "catalog/homepage_config_partial_form.html"
            return render(request, templ_name, context)
    else:
        initial_form_content = {}
        if homepageconfig:
            initial_form_content={
                'sub_banner1_height':homepageconfig.sub_banner1_height,
                'mobile_view_sub_banner1_height':homepageconfig.mobile_view_sub_banner1_height,
                'sub_banner2_height':homepageconfig.sub_banner2_height,
                'mobile_view_sub_banner2_height':homepageconfig.mobile_view_sub_banner2_height,
                'height':homepageconfig.height,
                'mobile_view_height':homepageconfig.mobile_view_height,
                'main_banner_cols':homepageconfig.main_banner_cols,
                'sub_banner_cols':homepageconfig.sub_banner_cols,
                'is_full_width':homepageconfig.is_full_width,
            }

        homepage_form = HomePageConfigForm(initial=initial_form_content)
        context.update({'homepage_form':homepage_form,})

        return render(request, template_name, context)
    context.update({'homepage_form':homepage_form,})
    return render(request, template_name, context)


def page_chunk_list(request, page_type_slug, page_id, template_name="catalog/page_chunk_list.html" ):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    page_chunks_list = []

    banner_type_slug, row_id, row_chunk_id=None, None, None

    if request.GET.get('banner_type_slug'):
        banner_type_slug = request.GET.get('banner_type_slug')

    if request.GET.get('row_id'):
        row_id = request.GET.get('row_id')

    if request.GET.get('row_chunk_id'):
        row_chunk_id = request.GET.get('row_chunk_id')

    model, rel_model , page_name, page_name_url = None, None, None, None
    if page_type_slug:

        model, rel_model = get_models_by_page_type(page_type_slug)
        page_name = page_name_dict[page_type_slug]
        page_name_url = page_name_urls_dict[page_type_slug]
    banner_rel_model = None
    if banner_type_slug:
        banner_rel_model = get_banner_rel_model(banner_type_slug)
    page_chunks_qs = None
    row_list_url = None
    if not banner_type_slug:
        row_list_url = reverse_lazy('row_list',  kwargs={'page_type_slug':page_type_slug, 'page_id':page_id})

    #***********either 1 of 3 banners from homepage or row of every page can have list of page chunks
    if banner_rel_model and page_id:
        page_chunks_qs = banner_rel_model.objects.filter(config__id=page_id)

        # print(page_chunks_qs)

    if not page_chunks_qs and  row_id and model and rel_model and page_id:
        # print(page_id, row_id)
        try:
            rel_obj = rel_model.objects.get(config__id=page_id, row__id=row_id)
            page_chunks_qs = rel_obj.row.row_chunks.all()#.select_related('vendor').select_related('brand').select_related('category')
        except:
            pass

    create_sub_url = reverse('create_page_chunk', kwargs={'page_type_slug':page_type_slug, 'page_id':page_id})
    if not row_id:
        extra_params = '?banner_type_slug=%s' % banner_type_slug if banner_type_slug else ''
        create_url = '%s%s' % (create_sub_url, extra_params)

    else:
        extra_params = '?row_id=%s&row_chunk_id=%s' % (row_id if row_id else '' ,row_chunk_id if row_chunk_id else '')
        create_url = '%s%s' % (create_sub_url, extra_params)

    #     #it must be row related
    #     if row_chunk_id:
    #         create_url = reverse('create_page_chunk', kwargs={'page_type_slug':page_type_slug, 'page_id':page_id, 'row_chunk_id':row_chunk_id, 'row_id':row_id})
    #     else:
    #         create_url = reverse('create_page_chunk', kwargs={'page_type_slug':page_type_slug, 'page_id':page_id, 'row_id':row_id})

    context = {
    'page_type_slug':page_type_slug,
    'page_id':page_id,
    'page_name':page_name,
    'page_name_url':page_name_url,
    'page_chunks_list':page_chunks_qs,
    'row_list_url':row_list_url,
    'create_url': create_url,
    'row_chunk_id':row_chunk_id,
    'row_id':row_id,
    'banner_type_slug':banner_type_slug,
    }
    if banner_type_slug:
        context.update({'banner_type_slug':banner_type_slug,})
    if row_id:
        context.update({'row_id':row_id})
    if row_chunk_id:
        context.update({'row_chunk_id':row_chunk_id})
    # print(context)


    return render(request, template_name, context)

def save_page_chunk(page_record, page_chunk_object, instance_id, chunk_items_dict , page_type_slug, page_id, banner_type_slug=None, row_id=None, row_chunk_id=None):
    with transaction.atomic():
        if instance_id:
            # print("came here for instance update")
            pagechunk_instance = PageChunk.objects.get(id=instance_id)
        else:
            # print("came here for instance create")
            pagechunk_instance = PageChunk()


        pagechunk_instance.title = page_chunk_object.title
        pagechunk_instance.description = page_chunk_object.description
        pagechunk_instance.start = page_chunk_object.start
        pagechunk_instance.end = page_chunk_object.end
        pagechunk_instance.chunk_type = page_chunk_object.chunk_type
        pagechunk_instance.time_interval_in_secs = page_chunk_object.time_interval_in_secs
        pagechunk_instance.show_in_app_only = page_chunk_object.show_in_app_only
        pagechunk_instance.vendor = page_chunk_object.vendor
        pagechunk_instance.category = page_chunk_object.category
        pagechunk_instance.brand = page_chunk_object.brand
        pagechunk_instance.is_active = page_chunk_object.is_active
        pagechunk_instance.limit_to = page_chunk_object.limit_to
        pagechunk_instance.created_by = page_chunk_object.created_by
        pagechunk_instance.is_bold = page_chunk_object.is_bold
        pagechunk_instance.is_center = page_chunk_object.is_center
        pagechunk_instance.font_size = page_chunk_object.font_size
        pagechunk_instance.save()

        deleted_items_list = []
        latest_items_list = []

        for chunk_item in  page_chunk_object.page_chunks:
            present_image = None
            if chunk_item.chunk_item_id:
                latest_items_list.append(int(chunk_item.chunk_item_id))
            if chunk_item.chunk_item_id and int(chunk_item.chunk_item_id) in chunk_items_dict.keys():
                sub_inst = chunk_items_dict[int(chunk_item.chunk_item_id)]
                present_image = sub_inst.image

            else:
                sub_inst = PageChunkItem.objects.create(page_chunk=pagechunk_instance)
            sub_inst.vendor_product = chunk_item.vendor_product
            sub_inst.vendor = chunk_item.vendor
            sub_inst.banner_type = chunk_item.banner_type

            #save image url
            sub_inst.category = chunk_item.category
            sub_inst.brand = chunk_item.brand
            sub_inst.custom_url = chunk_item.custom_url
            sub_inst.save()
            if chunk_item.image_url:
                image_url = "file://%s" %chunk_item.image_url
                # print("image url ",image_url, present_image)
                if image_url != "file://%s" %present_image:
                    img_temp = NamedTemporaryFile(delete = True)
                    img_temp.write(urlopen(image_url).read())
                    img_temp.flush()
                    sub_inst.image.save("image_%s" % sub_inst.pk, File(img_temp))
                    sub_inst.save()

        # print(latest_items_list)
        for item_id in chunk_items_dict.keys():

            if item_id not in latest_items_list:
                # pass
                del_inst = chunk_items_dict.get(item_id)
                del_inst.delete()

        if instance_id:
            pass
        else:
            if not banner_type_slug and not row_chunk_id:
                model = models_dict[page_type_slug]
                page_record = model.objects.get(id=page_id)
                page_record.page_chunk = pagechunk_instance
                page_record.save()

            elif banner_type_slug :
                banner_rel_model = banner_rel_models_dict[banner_type_slug]
                banner_rel_model_instance  = banner_rel_model.objects.create(config=page_record)
                banner_rel_model_instance.page_chunk = pagechunk_instance
                banner_rel_model_instance.save()
            else:
                try:
                    row_chunk_instance = RowChunk.objects.get(id=row_chunk_id)
                    row_chunk_instance.page_chunk = pagechunk_instance
                    # print(row_chunk_instance.page_chunk.id)
                    row_chunk_instance.save()
                except RowChunk.DoesNotExist:
                    raise AssertionError(" Row Chunk instance does not exists.")
    return pagechunk_instance

# def validate_date_range(pagechunk_form_cleaned_data, pk, fk_model_name ):
#     start = pagechunk_form_cleaned_data.get('start')
#     end = pagechunk_form_cleaned_data.get('end')
#     f = start
#     t = end
#     chunk_type = pagechunk_form_cleaned_data.get('chunk_type')
#     vendor_id = pagechunk_form_cleaned_data.get('vendor_id')
#     category_id = pagechunk_form_cleaned_data.get('category_id')
#     brand_id = pagechunk_form_cleaned_data.get('brand_id')
#     print(fk_model_name)
#     page_chunks_qs = None
#     if fk_model_name:
#         criteria = (Q(page_chunk__start__lte=f) &  Q(page_chunk__end__gte=f) )
#         criteria = criteria | (Q(page_chunk__start__lte=t) &  Q(page_chunk__end__gte=t) )
#         criteria = criteria | (Q(page_chunk__start__gte=f) &  Q(page_chunk__end__lte=t) )
#         criteria = criteria | (Q(page_chunk__start__lte=f) &  Q(page_chunk__end__gte=t) )

#         criteria = criteria & Q(page_chunk__chunk_type=chunk_type)
#         if vendor_id:
#             criteria = criteria & Q(page_chunk__vendor__id=vendor_id)
#         if brand_id:
#             criteria = criteria & Q(page_chunk__brand__id=brand_id)
#         if category_id:
#             criteria = criteria & Q(page_chunk__category__id=category_id)
#         page_chunks_qs = fk_model_name.objects.filter(criteria).select_related('page_chunk__vendor').select_related('page_chunk__brand').select_related('page_chunk__category')
#     # page_chunks_qs = PageChunk.objects.filter(criteria).select_related('vendor').select_related('brand').select_related('category')
#         if pk:
#             page_chunks_qs = page_chunks_qs.exclude(page_chunk__id=pk)
#     else:
#         criteria = (Q(start__lte=f) &  Q(end__gte=f) )
#         criteria = criteria | (Q(start__lte=t) &  Q(end__gte=t) )
#         criteria = criteria | (Q(start__gte=f) &  Q(end__lte=t) )
#         criteria = criteria | (Q(start__lte=f) &  Q(end__gte=t) )

#         criteria = criteria & Q(chunk_type=chunk_type)
#         if vendor_id:
#             criteria = criteria & Q(vendor__id=vendor_id)
#         if brand_id:
#             criteria = criteria & Q(brand__id=brand_id)
#         if category_id:
#             criteria = criteria & Q(category__id=category_id)
#         # page_chunks_qs = fk_model_name.objects.filter(criteria).select_related('vendor').select_related('brand').select_related('category')
#         page_chunks_qs = PageChunk.objects.filter(criteria).select_related('vendor').select_related('brand').select_related('category')
#         if pk:
#             page_chunks_qs = page_chunks_qs.exclude(id=pk)


#     if page_chunks_qs:
#         return False
#     else:
#         return True




def make_page_chunk_object(form_cleaned_data, formset_cleaned_data_list):
    category, brand, vendor = None, None, None
    if form_cleaned_data.get('category_id'):
        category_id = form_cleaned_data.get('category_id')
        category = Category.objects.get(id=category_id)
    if form_cleaned_data.get('brand_id'):
        brand_id = form_cleaned_data.get('brand_id')
        brand = Brand.objects.get(id=brand_id)
    if form_cleaned_data.get('vendor_id'):
        vendor_id = form_cleaned_data.get('vendor_id')
        vendor = Vendor.objects.get(id=vendor_id)
    c_type = form_cleaned_data.get('chunk_type')
    pagechunk_obj = PageChunkObj(
        title = form_cleaned_data.get('title'),
        description = form_cleaned_data.get('description'),
        start = form_cleaned_data.get('start'),
        end = form_cleaned_data.get('end'),
        chunk_type = form_cleaned_data.get('chunk_type'),
        time_interval_in_secs = form_cleaned_data.get('time_interval_in_secs'),
        show_in_app_only = form_cleaned_data.get('show_in_app_only'),
        vendor = vendor,
        category = category,
        # category_id = form_cleaned_data.get('category_id'),
        brand = brand,
        # brand_id = form_cleaned_data.get('brand_id'),
        is_active = form_cleaned_data.get('is_active'),
        limit_to = form_cleaned_data.get('limit_to'),
        created_by = form_cleaned_data.get('created_by'),
        is_bold = form_cleaned_data.get('is_bold'),
        is_center = form_cleaned_data.get('is_center'),
        font_size = form_cleaned_data.get('font_size'),
        page_chunks = []
       )
    for data_dict in formset_cleaned_data_list:

        if not data_dict.get('delete_item') and (data_dict.get('vendor_id') or data_dict.get('vendor_product_id') or data_dict.get('category_name') or data_dict.get('brand_name') or data_dict.get('custom_url')):
            vendor_product = None
            category = None
            brand = None
            vendor = None
            custom_url = None
            if data_dict.get('custom_url'):
                custom_url = data_dict.get('custom_url')
            if data_dict.get('vendor_product_id'):
                vendor_product = VendorProduct.objects.get(id=data_dict.get('vendor_product_id'))
            if data_dict.get('vendor_id'):
                vendor = Vendor.objects.get(id=data_dict.get('vendor_id'))
            if data_dict.get('category_id'):
                category = Category.objects.get(id=data_dict.get('category_id'))
            if data_dict.get('brand_id'):
                brand = Brand.objects.get(id=data_dict.get('brand_id'))
            if c_type not in banner_chunk_types or data_dict.get('banner_type') == 'link_to_custom' or data_dict.get('banner_type') == 'link_to_product' or (c_type in banner_chunk_types and (data_dict.get('image') or data_dict.get('image_url'))):
                pagechunkitemobj = PageChunkItemObj(
                    chunk_item_id = data_dict.get('item_id'),
                    vendor_product_id=data_dict.get('vendor_product_id'),
                    vendor_product=vendor_product,
                    banner_type=data_dict.get('banner_type'),
                    image=data_dict.get('image'),
                    image_url=data_dict.get('image_url'),
                    vendor=vendor,
                    vendor_id=data_dict.get('vendor_id'),
                    category=category,
                    category_id=data_dict.get('category_id'),
                    brand=brand,
                    brand_id=data_dict.get('brand_id'),
                    custom_url=custom_url,
                    )
                pagechunk_obj.page_chunks.append(pagechunkitemobj)
    return pagechunk_obj


@attr.s
class PageChunkObj(object):
    # chunk_id = attr.ib(default=None)
    title = attr.ib(default=None)
    description = attr.ib(default=None)
    start = attr.ib(default=None)
    end = attr.ib(default=None)
    chunk_type = attr.ib(default=None)
    time_interval_in_secs = attr.ib(default=None)
    show_in_app_only = attr.ib(default=None)
    vendor = attr.ib(default=None)
    category = attr.ib(default=None)
    category_id = attr.ib(default=None)
    brand = attr.ib(default=None)
    brand_id = attr.ib(default=None)
    is_active = attr.ib(default=None)
    limit_to = attr.ib(default=None)
    created_by = attr.ib(default=None)
    is_bold = attr.ib(default=None)
    is_center = attr.ib(default=None)
    font_size = attr.ib(default=None)
    page_chunks = attr.ib(default=attr.Factory(list))

@attr.s
class PageChunkItemObj(object):
    chunk_item_id = attr.ib(default=None)
    vendor_product = attr.ib(default=None)
    vendor_product_id = attr.ib(default=None)
    banner_type = attr.ib(default=None)
    image = attr.ib(default=None)
    image_url = attr.ib(default=None)
    vendor = attr.ib(default=None)
    vendor_id = attr.ib(default=None)
    category = attr.ib(default=None)
    category_id = attr.ib(default=None)
    brand = attr.ib(default=None)
    brand_id = attr.ib(default=None)
    custom_url = attr.ib(default=None)

# update_page_chunk
def update_page_chunk(request, page_type_slug, page_id,  pk, template_name="catalog/page_chunk_object_form.html" ):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    instance = get_object_or_404(PageChunk.objects.select_related(), pk=pk)

    chunk_items_dict = {}
    chunk_item_qs = instance.chunk_items.all().select_related('vendor_product').select_related('brand').select_related('category')
    for chunk_item in chunk_item_qs:
        chunk_items_dict[chunk_item.id]=chunk_item

    banner_type_slug, row_id, row_chunk_id=None, None, None
    if request.GET.get('banner_type_slug'):
        banner_type_slug = request.GET.get('banner_type_slug')

    if request.GET.get('row_id'):
        row_id = request.GET.get('row_id')

    if request.GET.get('row_chunk_id'):
        row_chunk_id = request.GET.get('row_chunk_id')

    if not banner_type_slug and not row_chunk_id:
        # save to special pages
        pass

        # raise AssertionError("Please create the parent records")

    fk_rel_model = None
    if banner_type_slug:
        fk_rel_model = banner_rel_models_dict[banner_type_slug]

    page_record = None
    if page_type_slug:
        if not banner_type_slug and not row_chunk_id:
            model = models_dict[page_type_slug]
            if page_id:
                page_record = model.objects.get(id=page_id)
            else:
                raise AssertionError("Page model does not have instance")

        else:
            model, rel_model = get_models_by_page_type(page_type_slug)
            if page_id:
                page_record = model.objects.get(id=page_id)
            else:
                raise AssertionError("Page model does not have instance")
    else:
        raise AssertionError("Which page")

    context = {'page_type_slug':page_type_slug, 'page_id':page_id}
    if instance.category:
        context.update({'category':instance.category})
    else:
        context.update({'category':None})
    if instance.brand:
        context.update({'brand':instance.brand})
    else:
        context.update({'brand':None})
    if instance.vendor:
        context.update({'vendor':instance.vendor})
    else:
        context.update({'vendor':None})


    context.update({
        'page_name':page_name_dict[page_type_slug],
        'banner' :True if not row_id else False,
        'row' :True if row_id else False,


        })


    if request.method == 'POST':
        form = PageChunkForm(request.POST, page_type_slug=page_type_slug)
        formset = PageChunkItemFormset(request.POST, request.FILES, prefix="chunk_item")
        if request.is_ajax():
            if form.is_valid() and formset.is_valid():
                # print(request.FILES)
                # valid_date_range =  validate_date_range(form.cleaned_data, instance.id, fk_rel_model)
                # if  valid_date_range:
                initial_items =[]
                for f in formset:
                    # print(f.cleaned_data.get('image'))
                    data_dict = f.cleaned_data
                    if not data_dict.get('delete_item') and ( data_dict.get('vendor_product_name') or data_dict.get('category_name') or data_dict.get('brand_name') or data_dict.get('banner_type')!='---------------------'):
                        image_url = None
                        image = data_dict.get('image')
                        if image:
                            print(data_dict.get('item_id'))
                            if data_dict.get('item_id'):
                                chunk_item = chunk_items_dict.get(int(data_dict.get('item_id')))
                                it_image_name = chunk_item.image.name
                                if it_image_name == image.name:
                                    image_url = data_dict.get('image_url')
                                else:
                                    tmp_file = os.path.join(settings.MEDIA_ROOT, image.name)
                                    path = default_storage.save(tmp_file, ContentFile(image.read()))
                                    image_url = os.path.join(settings.MEDIA_URL, path)
                            else:
                                tmp_file = os.path.join(settings.MEDIA_ROOT, image.name)
                                path = default_storage.save(tmp_file, ContentFile(image.read()))
                                image_url = os.path.join(settings.MEDIA_URL, path)
                        elif data_dict.get('image_url'):
                            image_url = data_dict.get('image_url')
                        else:
                            pass

                        # if not data_dict.get('image_url'):

                        #     if image:
                        #         # tmp_file = None
                        #         # print(image_url)
                        # else:
                        #     image_url = data_dict.get('image_url')
                        tmp_dict = {
                        'item_id':data_dict.get('item_id'),
                        'vendor_product_name':data_dict.get('vendor_product_name'),
                        'vendor_product_id':data_dict.get('vendor_product_id'),
                        'banner_type':data_dict.get('banner_type'),
                        'image':data_dict.get('image'),
                        'image_url':image_url,
                        'vendor_name':data_dict.get('vendor_name'),
                        'vendor_id':data_dict.get('vendor_id'),
                        'category_name':data_dict.get('category_name'),
                        'category_id':data_dict.get('category_id'),
                        'brand_name':data_dict.get('brand_name'),
                        'brand_id':data_dict.get('brand_id'),
                        'custom_url':data_dict.get('custom_url'),
                        'delete_item':False,
                         }
                        initial_items.append(tmp_dict)
                formset = PageChunkItemFormset(initial=initial_items, prefix="chunk_item")
                formset.extra = 1
                context.update({ 'form':form , 'formset': formset, 'date_invalid':False  })
                tmpl_name = 'catalog/page_chunk_partial_form.html'
                # print("come successfully")
                return render(request, tmpl_name, context)
                # else:
                #     context.update({ 'form':form , 'formset': formset, 'date_invalid':True })
                #     tmpl_name = 'catalog/page_chunk_partial_form.html'
                #     return render(request, tmpl_name, context)

            else:
                # print("come with some error")
                print(formset.errors)
                print(form.errors)
                context.update({ 'form':form , 'formset': formset,})
                tmpl_name = 'catalog/page_chunk_partial_form.html'
                return render(request, tmpl_name, context)
        else:
            if form.is_valid() and formset.is_valid():
                pagechunk_item_list = []
                formset_cleaned_data_list = []
                for f in formset:
                    data_dict = f.cleaned_data
                    formset_cleaned_data_list.append(data_dict)
                if form.cleaned_data.get('title'):
                    page_chunk_object = make_page_chunk_object(form.cleaned_data, formset_cleaned_data_list )
                    page_chunk_inst = save_page_chunk(page_record, page_chunk_object, pk, chunk_items_dict,  page_type_slug, page_id, banner_type_slug, row_id, row_chunk_id)
                    success_sub_url = reverse('detail_page_chunk', kwargs={'page_type_slug':page_type_slug, 'page_id':page_id, 'pk':page_chunk_inst.id})
                    # row_list_url = reverse('row_list',  kwargs={'page_type_slug':page_type_slug, 'page_id':page_id})
                    if not banner_type_slug and not row_chunk_id:
                        success_url =  reverse('special_landing_page_config_list', kwargs={'page_type_slug':page_type_slug,})

                    elif banner_type_slug :
                        extra_params = '?banner_type_slug=%s' % banner_type_slug if banner_type_slug else ''
                        success_url = '%s%s' % (success_sub_url, extra_params)

                    else:
                        extra_params = '?row_id=%s&row_chunk_id=%s' % (row_id if row_id else '' ,row_chunk_id if row_chunk_id else '')
                        success_url = '%s%s' % (success_sub_url, extra_params)
                    return HttpResponseRedirect(success_url)
                else:
                    tmpl_name = 'catalog/page_chunk_partial_form.html'
                    return render(request, tmpl_name, context)
            else:
                print(form.errors)
                print(formset.errors)
                context.update({ 'form':form , 'formset': formset,})
                tmpl_name = 'catalog/page_chunk_partial_form.html'
                return render(request, tmpl_name, context)
    else:

        page_chunk_initials, page_chunk_item_initials =create_pagechunk_initials(instance)
        form = PageChunkForm(page_type_slug=page_type_slug, initial=page_chunk_initials)
        formset = PageChunkItemFormset(initial = page_chunk_item_initials,  prefix="chunk_item")

        context.update({'form': form, 'formset': formset,})
        return render(request, template_name, context)

    context.update({'form': form, 'formset': formset, })
    return render(request, template_name, context)

def create_page_chunk(request, page_type_slug, page_id, template_name="catalog/page_chunk_object_form.html" ):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    # print(request.user)
    banner_type_slug, row_id, row_chunk_id=None, None, None
    if request.GET.get('banner_type_slug'):
        banner_type_slug = request.GET.get('banner_type_slug')

    if request.GET.get('row_id'):
        row_id = request.GET.get('row_id')

    if request.GET.get('row_chunk_id'):
        row_chunk_id = request.GET.get('row_chunk_id')

    if not banner_type_slug and not row_chunk_id:
        # save to special pages
        pass

        # raise AssertionError("Please create the parent records")


    page_record = None
    if page_type_slug:
        if not banner_type_slug and not row_chunk_id:
            model = models_dict[page_type_slug]
            if page_id:
                page_record = model.objects.get(id=page_id)
            else:
                raise AssertionError("Page model does not have instance")

        else:
            model, rel_model = get_models_by_page_type(page_type_slug)
            if page_id:
                page_record = model.objects.get(id=page_id)
            else:
                raise AssertionError("Page model does not have instance")
    else:
        raise AssertionError("Which page")

    context = {'page_type_slug':page_type_slug, 'page_id':page_id,}
    category, brand, vendor = None, None, None
    if page_record:
        try:
            category = page_record.category
            context.update({'category':category})
        except:
            context.update({'category':None})
            # pass
        try:
            brand = page_record.brand
            context.update({'brand':brand})
        except:
            context.update({'brand':None})
            # pass
        try:
            vendor = page_record.vendor
            context.update({'vendor':vendor})
        except:
            context.update({'vendor':None})




    context.update({
        'page_name':page_name_dict[page_type_slug],
        })
    context.update({
        'page_name':page_name_dict[page_type_slug],
        'banner' :True if not row_id else False,
        'row' :True if row_id else False,


        })
    chunk_items_dict = {}
    # page_chunk_daterange_dict = collections.defaultdict(list)
    # page_chunk_qs = PageChunk.objects.all().select_related('chunk_type')
    # for page_chunk in page_chunk_qs:
    #     dates_tuple = (page_chunk.start, page_chunk.end)
    #     page_chunk_daterange_dict[chunk_type].append(dates_tuple)

    # if instance_id:
    #     instance = PageChunk.objects.get(id=instance_id)#.select_related('vendor').select_related('category').select_related('brand')
    #     chunk_item_qs = instance.chunk_items.all().select_related('vendor_product').select_related('brand').select_related('category')
    #     for chunk_item in chunk_item_qs:
    #         chunk_items_dict[chunk_item.id]=chunk_item
    fk_rel_model = None
    if banner_type_slug:
        fk_rel_model = banner_rel_models_dict[banner_type_slug]

    if request.method == 'POST':
        form = PageChunkForm(request.POST, page_type_slug=page_type_slug)
        formset = PageChunkItemFormset(request.POST, request.FILES, prefix="chunk_item")

        if request.is_ajax():# and 'submit' not in request.POST:
            if form.is_valid() and formset.is_valid():

                # valid_date_range =  validate_date_range(form.cleaned_data, None, fk_rel_model)
                # if  valid_date_range:
                initial_items =[]
                for f in formset:
                    # print(f.cleaned_data.get('image'))
                    data_dict = f.cleaned_data
                    if not data_dict.get('delete_item') and ( data_dict.get('vendor_name') or data_dict.get('vendor_product_name') or data_dict.get('category_name') or data_dict.get('brand_name') or data_dict.get('banner_type')!='---------------------'):
                        image_url = None
                        if not data_dict.get('image_url'):

                            image = data_dict.get('image')
                            if image:
                                # tmp_file = None
                                tmp_file = os.path.join(settings.MEDIA_ROOT, image.name)
                                path = default_storage.save(tmp_file, ContentFile(image.read()))
                                image_url = os.path.join(settings.MEDIA_URL, path)
                                # print(image_url)
                        else:
                            image_url = data_dict.get('image_url')
                        tmp_dict = {
                        'item_id':data_dict.get('item_id'),
                        'vendor_product_name':data_dict.get('vendor_product_name'),
                        'vendor_product_id':data_dict.get('vendor_product_id'),
                        'banner_type':data_dict.get('banner_type'),
                        'image':data_dict.get('image'),
                        'image_url':image_url,
                        'vendor_name':data_dict.get('vendor_name'),
                        'vendor_id':data_dict.get('vendor_id'),
                        'category_name':data_dict.get('category_name'),
                        'category_id':data_dict.get('category_id'),
                        'brand_name':data_dict.get('brand_name'),
                        'brand_id':data_dict.get('brand_id'),
                        'custom_url':data_dict.get('custom_url'),
                        'delete_item':False,
                         }
                        initial_items.append(tmp_dict)
                formset = PageChunkItemFormset(initial=initial_items, prefix="chunk_item")
                formset.extra = 1
                context.update({ 'form':form , 'formset': formset, 'date_invalid':False })
                tmpl_name = 'catalog/page_chunk_partial_form.html'
                # print("come successfully")
                return render(request, tmpl_name, context)
                # else:
                #         context.update({ 'form':form , 'formset': formset, 'date_invalid':True })
                #         tmpl_name = 'catalog/page_chunk_partial_form.html'
                #         return render(request, tmpl_name, context)
            else:
                # print("come with some error")
                print(formset.errors)
                print(form.errors)
                context.update({ 'form':form , 'formset': formset,})
                tmpl_name = 'catalog/page_chunk_partial_form.html'
                return render(request, tmpl_name, context)
        else:
            if form.is_valid() and formset.is_valid():
                pagechunk_item_list = []
                formset_cleaned_data_list = []
                for f in formset:
                    data_dict = f.cleaned_data
                    formset_cleaned_data_list.append(data_dict)
                if form.cleaned_data.get('title'):
                    page_chunk_object = make_page_chunk_object(form.cleaned_data, formset_cleaned_data_list )

                    page_chunk_inst = save_page_chunk(page_record, page_chunk_object, None, chunk_items_dict,  page_type_slug, page_id, banner_type_slug, row_id, row_chunk_id)
                    success_sub_url = reverse('detail_page_chunk', kwargs={'page_type_slug':page_type_slug, 'page_id':page_id, 'pk':page_chunk_inst.id})
                    # row_list_url = reverse('row_list',  kwargs={'page_type_slug':page_type_slug, 'page_id':page_id})
                    if not banner_type_slug and not row_chunk_id:
                        success_url =  reverse('special_landing_page_config_list', kwargs={'page_type_slug':page_type_slug,})

                    elif banner_type_slug :
                        extra_params = '?banner_type_slug=%s' % banner_type_slug if banner_type_slug else ''
                        success_url = '%s%s' % (success_sub_url, extra_params)

                    else:
                        extra_params = '?row_id=%s&row_chunk_id=%s' % (row_id if row_id else '' ,row_chunk_id if row_chunk_id else '')
                        success_url = '%s%s' % (success_sub_url, extra_params)
                    return HttpResponseRedirect(success_url)
                else:
                    tmpl_name = 'catalog/page_chunk_partial_form.html'
                    return render(request, tmpl_name, context)
            else:
                print(form.errors)
                print(formset.errors)
                context.update({ 'form':form , 'formset': formset,})

                tmpl_name = 'catalog/page_chunk_partial_form.html'
                return render(request, tmpl_name, context)
    else:
        form = PageChunkForm(page_type_slug=page_type_slug, initial={ 'category':category, 'brand':brand, 'vendor':vendor, 'created_by':request.user,})
        formset = PageChunkItemFormset(prefix="chunk_item")
        context.update({'form': form, 'formset': formset,})
        return render(request, template_name, context)

    context.update({'form': form, 'formset': formset, })
    return render(request, template_name, context)


def create_pagechunk_initials(instance):
    page_chunk_item_initials = []
    page_chunk_initials = {
        'title':instance.title,
        'description':instance.description,
        'start':instance.start,
        'end':instance.end,
        'chunk_type':instance.chunk_type,
        'time_interval_in_secs':instance.time_interval_in_secs,
        'show_in_app_only':instance.show_in_app_only,
        'vendor':instance.vendor,
        'category':instance.category,
        'brand':instance.brand,
        'is_active':instance.is_active,
        'limit_to':instance.limit_to,
        'created_by':instance.created_by,
        'is_bold':instance.is_bold,
        'is_center':instance.is_center,
        'font_size':instance.font_size,
    }
    items = instance.chunk_items.all().select_related('vendor_product').select_related('brand').select_related('category')
    for item in items:
        item_dict = {
            'item_id':item.id,
            'vendor_product_name':item.vendor_product.get_title() if item.vendor_product else None,
            'vendor_product_id':item.vendor_product.id if item.vendor_product else None,
            'banner_type':item.banner_type,
            'image':item.image,
            'image_url':item.image,
            'vendor_name':item.vendor.title if item.vendor else None,
            'vendor_id':item.vendor.id if item.vendor else None,
            'category_name':item.category.name if item.category else None,
            'category_id':item.category.id if item.category else None,
            'brand_name':item.brand.title if item.brand else None,
            'brand_id':item.brand.id if item.brand else None,
            'custom_url':item.custom_url if item.custom_url else None,
            'delete_item':False,
        }
        page_chunk_item_initials.append(item_dict)
    return page_chunk_initials, page_chunk_item_initials


def page_chunk_detail(request, page_type_slug, page_id, pk,  template_name="catalog/page_chunk_detail.html" ):
    # print(pk,"pk is")
    row_id=None
    row_chunk_id=None
    banner_type_slug=None
    page_name, page_name_url = None, None
    row_list_url = None
    page_chunk_list_url = None
    back_url = None
    if page_type_slug not in special_page_list:

        if request.GET.get('row_id'):
            row_id = request.GET.get('row_id')
        if request.GET.get('row_chunk_id'):
            row_chunk_id = request.GET.get('row_chunk_id')
        if request.GET.get('banner_type_slug'):
            banner_type_slug = request.GET.get('banner_type_slug')

        # print("row id is", row_id)
        if not (request.user.is_authenticated and request.user.is_superuser == True):
            return render(request, '404.html')

        success_sub_url = reverse('page_chunk_list', kwargs={'page_type_slug':page_type_slug, 'page_id':page_id})

        if not banner_type_slug and not row_id and not row_chunk_id:
            page_chunk_list_url = success_sub_url
        elif banner_type_slug :
            extra_params = '?banner_type_slug=%s' % banner_type_slug if banner_type_slug else ''
            page_chunk_list_url = '%s%s' % (success_sub_url, extra_params)

        else:
            extra_params = '?row_id=%s&row_chunk_id=%s' % (row_id if row_id else '' ,row_chunk_id if row_chunk_id else '')
            page_chunk_list_url = '%s%s' % (success_sub_url, extra_params)


        if page_type_slug:
            page_name = page_name_dict[page_type_slug]
            page_name_url = page_name_urls_dict[page_type_slug]

        if not banner_type_slug:
            row_list_url = reverse_lazy('row_list',  kwargs={'page_type_slug':page_type_slug, 'page_id':page_id})
    else:

        if page_type_slug:
            page_name = page_name_dict[page_type_slug]
            page_name_url = page_name_urls_dict[page_type_slug]
        back_url = reverse_lazy('special_landing_page_config_list',  kwargs={'page_type_slug':page_type_slug})

    instance = None
    try:
        instance = PageChunk.objects.get(id=pk)
        if instance:
            chunk_items = PageChunkItem.objects.filter(page_chunk=instance).select_related('vendor_product').select_related('category').select_related('brand')
    except PageChunk.DoesNotExist:
        raise Exception("Instance Doesnot exist")

    context={
    'object':instance,
    'row_id':row_id,
    'row_chunk_id':row_chunk_id,
    'chunk_items':chunk_items,
    'page_name':page_name,
    'page_type_slug':page_type_slug,
    'page_id':page_id,
    'page_name_url':page_name_url,
    'banner_type_slug':banner_type_slug,
    'row_list_url':row_list_url,
    'page_chunk_list_url':page_chunk_list_url,
    'back_url':back_url,
    }
    return render(request, template_name, context)



def page_chunk_delete(request, page_type_slug, page_id, pk, template_name="catalog/page_chunk_delete.html" ):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    instance = get_object_or_404(PageChunk.objects.select_related(), pk=pk)
    success_url = None
    success_url = reverse('page_config')
    row_id = None

    row_chunk_id = None

    banner_type_slug = None
    if request.GET.get('row_id'):
        row_id = request.GET.get('row_id')
    if request.GET.get('row_chunk_id'):
        row_chunk_id = request.GET.get('row_chunk_id')
    if request.GET.get('banner_type_slug'):
        banner_type_slug = request.GET.get('banner_type_slug')
    success_sub_url = reverse('page_chunk_list', kwargs={'page_type_slug':page_type_slug, 'page_id':page_id})
    # if not row_id:
    if banner_type_slug :
        extra_params = '?banner_type_slug=%s' % banner_type_slug if banner_type_slug else ''
        success_url = '%s%s' % (success_sub_url, extra_params)

    elif row_chunk_id:
        extra_params = '?row_id=%s&row_chunk_id=%s' % (row_id if row_id else '' ,row_chunk_id if row_chunk_id else '')
        success_url = '%s%s' % (success_sub_url, extra_params)
    else:

        success_url = reverse('special_landing_page_config_list', kwargs={'page_type_slug':page_type_slug,})
    # if this is a POST request we need to process the form data
    if request.method == 'POST':

        with transaction.atomic():
            if banner_type_slug:

                banner_rel_model = banner_rel_models_dict[banner_type_slug]
                banner_inst = banner_rel_model.objects.get(page_chunk__id=pk)
                if banner_inst:

                    banner_inst.delete()
            if row_chunk_id:
                chunk_instance = RowChunk.objects.get(page_chunk__id=pk)

                if chunk_instance:
                    chunk_instance.delete()

            instance.delete()
        # redirect to a new URL:

        return HttpResponseRedirect(success_url)
    else:
        pass
    context = {
        'pk': pk,
        'object': instance,
        'cancel_url': success_url,
        'page_type_slug':page_type_slug,
        'page_id':page_id,
        'banner_type_slug':banner_type_slug,
        'row_id':row_id,
        'row_chunk_id':row_chunk_id,

    }


    return render(request, template_name, context)



#********************* BRAND AND CATEGORY AUTOCOMPLETE METHODS *******************************
def vendor_autocomplete(request):
    if request.is_ajax():
        q=request.GET.get('search')
        queryset = Vendor.objects.filter(title__icontains=q, status='approved')
        vendors = list(queryset[:100])
        vendor_ids=[]
        for vendor in vendors:
            vendor_ids.append(vendor.id)

        result_list = []
        for vendor in vendors:

            result_list.append({"label":vendor.title, "id":vendor.id})
        data = {
            'result_list': result_list,
        }

        return JsonResponse(data)

def brand_autocomplete(request):
    if request.is_ajax():
        print("brand suggestive search")
        q=request.GET.get('search')
        # vendor_id = request.GET.get('vendor_id')
        # print("**************", vendor_id)
        # queryset = VendorProduct.objects.filter(product__brand__icontains=q, vendor__id=int(vendor_id))
        queryset = Brand.objects.filter(title__icontains=q)
        brands = list(queryset[:100])
        brand_ids=[]
        for brand in brands:
            brand_ids.append(brand.id)

        result_list = []
        for brand in brands:
            if settings.ECOMM_COUNTRY == "UK":
                vendor = brand.vendor.title if brand.vendor else None
                brand_vendor = brand.title
                if vendor:
                    brand_vendor = "%s-%s"%(brand.title,vendor)
                result_list.append({
                    "label":brand_vendor,
                     "id":brand.id
                     })
            else:
                result_list.append({"label":brand.title, "id":brand.id})
        
        data = {
            'result_list': result_list,
        }

        return JsonResponse(data)

def categ_autocomplete(request):
    if request.is_ajax():
        print("category suggestive search")
        q=request.GET.get('search')
        # vendor_id = request.GET.get('vendor_id')
        # print("**************", vendor_id)
        queryset = Category.objects.filter(name__icontains=q)
        categorys = list(queryset[:100])
        category_ids=[]
        for category in categorys:
            category_ids.append(category.id)
        result_list = []
        for category in categorys:
            if settings.ECOMM_COUNTRY == "UK":
                vendor = category.vendor.title if category.vendor else None
                cat_vendor = category.name
                if vendor:
                    cat_vendor = "%s-%s"%(category.name,vendor)
                result_list.append({"label":cat_vendor, "id":category.id})
            else:
                result_list.append({"label":category.name, "id":category.id})
        data = {
            'result_list': result_list,
        }
        return JsonResponse(data)





#********************** ROW-CHUNK CREATE, UPDATE, DELETE ***************************
def create_row_chunks(request,  page_type_slug, page_id, row_id, template_name="catalog/add_row_chunk_object_form.html"):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    context = {
        'page_type_slug':page_type_slug,
        'page_id':page_id,
    }
    if request.method == "POST":
        form = RowChunkForm(request.POST)
        if form.is_valid():
            seq_no = form.cleaned_data.get("seq_no")
            cols = form.cleaned_data.get("cols")
            height = form.cleaned_data.get("height")
            mobile_view_height = form.cleaned_data.get("mobile_view_height")
            align = form.cleaned_data.get("align")
            full_width = form.cleaned_data.get("is_full_width")

            with transaction.atomic():
                row_instance = Row.objects.get(id=row_id)
                row_chunk_instance = RowChunk.objects.create(row=row_instance, seq_no=seq_no, cols=cols, height=height, mobile_view_height=mobile_view_height, align=align,is_full_width=full_width)


            success_url = reverse('detail_row', kwargs={'page_type_slug':page_type_slug, 'page_id':page_id, 'pk':row_id})
            # success_url = reverse()
            # success_sub_url = reverse('create_page_chunk', kwargs={'page_type_slug':page_type_slug, 'page_id':page_id})
            # extra_params = '?row_id=%s&row_chunk_id=%s' % (row_id if row_id else '' ,row_chunk_instance.id)
            # success_url = '%s%s' % (success_sub_url, extra_params)
            return HttpResponseRedirect(success_url)
        else:
            print(form.errors)
            context.update({'form':form})
            return render(request, template_name, context)

    else:
        form = RowChunkForm()
        context.update({'form':form})
        return render(request, template_name, context)


def update_row_chunks(request,  page_type_slug, page_id, row_id, pk, template_name="catalog/add_row_chunk_object_form.html"):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    context = {
        # 'page_type_slug':page_type_slug,
        # 'page_id':page_id,
    }
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    instance = get_object_or_404(RowChunk.objects.select_related(), pk=pk)
    success_url = reverse('landing_page_detail', kwargs={'page_type_slug':page_type_slug, 'page_id':page_id})
    if request.method == "POST":
        form = RowChunkForm(request.POST)
        if form.is_valid():
            seq_no = form.cleaned_data.get("seq_no")
            cols = form.cleaned_data.get("cols")
            height = form.cleaned_data.get("height")
            mobile_view_height = form.cleaned_data.get("mobile_view_height")
            align = form.cleaned_data.get("align")
            is_full_width = form.cleaned_data.get("is_full_width")
            # row_instance = Row.objects.get(id=row_id)
            with transaction.atomic():
                instance.seq_no = seq_no
                instance.cols = cols
                instance.height = height
                instance.mobile_view_height = mobile_view_height
                instance.align = align
                instance.is_full_width = is_full_width
                instance.save()

            # success_url = reverse('page_config')
            # row_chunk_instance = RowChunk.objects.create(row=row_instance, seq_no=seq_no, cols=cols, height=height, align=align)
            # success_sub_url = reverse('create_page_chunk', kwargs={'page_type_slug':page_type_slug, 'page_id':page_id})
            # extra_params = '?row_id=%s&row_chunk_id=%s' % (row_id if row_id else '' ,row_chunk_instance.id)
            # success_url = '%s%s' % (success_sub_url, extra_params)
            return HttpResponseRedirect(success_url)
        else:
            print(form.errors)
            context.update({'form':form})
            return render(request, template_name, context)

    else:
        form = RowChunkForm(initial={'seq_no':instance.seq_no, 'cols':instance.cols, 'height':instance.height,'mobile_view_height':instance.mobile_view_height, 'align':instance.align,'is_full_width':instance.is_full_width})
        context.update({'form':form})
        return render(request, template_name, context)

def delete_row_chunks(request,  page_type_slug, page_id, row_id, pk, template_name="catalog/catalog/page_chunk_delete.html"):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    context = {

    }

    instance = get_object_or_404(RowChunk.objects.select_related(), pk=pk)
    # success_url = reverse('page_config')
    success_url = reverse('detail_row', kwargs={'page_type_slug':page_type_slug, 'page_id':page_id, 'pk':row_id})

    if request.method == "POST":
        with transaction.atomic():
            instance.delete()
            # row_chunk_instance = RowChunk.objects.create(row=row_instance, seq_no=seq_no, cols=cols, height=height, align=align)
            # success_sub_url = reverse('create_page_chunk', kwargs={'page_type_slug':page_type_slug, 'page_id':page_id})
            # extra_params = '?row_id=%s&row_chunk_id=%s' % (row_id if row_id else '' ,row_chunk_instance.id)
            # success_url = '%s%s' % (success_sub_url, extra_params)
        return HttpResponseRedirect(success_url)
    else:
        pass
    return render(request, template_name, context)

#************************* ROW CREATE , DELETE , DETAIL ************************
def create_row(request,  page_type_slug, page_id, template_name="catalog/create_row_object_form.html"):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    context = {}
    model, rel_model = None, None
    if page_type_slug:
        model, rel_model = get_models_by_page_type(page_type_slug)

    model_record_instance = model.objects.get(id=page_id)
    cancel_url = reverse('row_list', kwargs={'page_type_slug':page_type_slug, 'page_id':page_id})
    context.update({'cancel_url':cancel_url })
    if request.method == 'POST':
        form = RowForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                new_row_record = Row()
                new_row_record.seq_no = form.cleaned_data.get('sequence_no')
                new_row_record.save()
                new_rel_model_record = rel_model.objects.create(config=model_record_instance, row=new_row_record)
                # success_url =
                success_url = reverse('detail_row', kwargs={'page_type_slug':page_type_slug, 'page_id':page_id, 'pk':new_row_record.id})

                # success_url = reverse('add_row_chunks', kwargs={'page_type_slug':page_type_slug, 'page_id':page_id, 'row_id':new_row_record.id})
                return HttpResponseRedirect(success_url)
        else:
            print(form.errors)
            context.update({'form': form})
            return render(request, template_name, context)
    else:
        form = RowForm()
        context.update({'form': form, 'page_id':page_id})
        return render(request, template_name, context)
    context.update({'form': form, 'page_id':page_id})
    return render(request, template_name, context)


def row_delete(request, page_type_slug, page_id, pk, template_name="catalog/page_chunk_delete.html" ):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    instance = get_object_or_404(Row.objects.select_related(), pk=pk)
    success_url = reverse('page_config')


    if request.method == 'POST':

        with transaction.atomic():
            instance.delete()
        # redirect to a new URL:

        return HttpResponseRedirect(success_url)
    else:
        pass
    context = {
        'pk': pk,
        'object': instance,
        'cancel_url': success_url,
        'page_type_slug':page_type_slug,
        'page_id':page_id,
    }

    return render(request, template_name, context)

def update_row(request, page_type_slug, page_id, pk, template_name="catalog/create_row_object_form.html" ):
    # if not (request.user.is_authenticated and request.user.is_superuser == True):
    #     return render(request, '404.html')
    # instance = None
    # try:
    #     instance = Row.objects.get(id=pk)
    #     # print(instance)
    #     if instance:
    #         row_chunks = RowChunk.objects.filter(row=instance).select_related('page_chunk')
    #         # print(row_chunks)
    #         # for chunk_item in row_chunks:
    #         #     print(chunk_item.page_chunk)
    # except RowChunk.DoesNotExist:
    #     raise Exception("Instance Doesnot exist")
    # page_name = page_name_dict[page_type_slug]
    # page_name_url = page_name_urls_dict[page_type_slug]
    # context={
    # 'object':instance,
    # 'row_chunks':row_chunks,
    # 'page_id':page_id,
    # 'page_name':page_name,
    # 'page_name_url':page_name_url,
    # 'page_type_slug':page_type_slug,


    # }
    # return render(request, template_name, context)
    # def create_row(request,  page_type_slug, page_id, template_name="catalog/create_row_object_form.html"):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    context = {}
    model, rel_model = None, None
    if page_type_slug:
        model, rel_model = get_models_by_page_type(page_type_slug)
    instance = get_object_or_404(Row.objects.select_related(), pk=pk)

    model_record_instance = model.objects.get(id=page_id)
    cancel_url = reverse('row_list', kwargs={'page_type_slug':page_type_slug, 'page_id':page_id})
    context.update({'cancel_url':cancel_url })
    try:
        new_rel_model_record = rel_model.objects.get(row__id=instance.id, config__id=model_record_instance.id)
    except rel_model.DoesNotExist:
        raise Exception("record has been deleted it seems")
    if request.method == 'POST':
        form = RowForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                instance.seq_no = form.cleaned_data.get('sequence_no')
                instance.save()
                # new_rel_model_record = rel_model.objects.create(config=model_record_instance, row=instance)

                # success_url =
                success_url = reverse('detail_row', kwargs={'page_type_slug':page_type_slug, 'page_id':page_id, 'pk':instance.id})

                # success_url = reverse('add_row_chunks', kwargs={'page_type_slug':page_type_slug, 'page_id':page_id, 'row_id':new_row_record.id})
                return HttpResponseRedirect(success_url)
        else:
            print(form.errors)
            context.update({'form': form})
            return render(request, template_name, context)
    else:
        form = RowForm(initial={'sequence_no':instance.seq_no})
        context.update({'form': form, 'page_id':page_id})
        return render(request, template_name, context)
    context.update({'form': form, 'page_id':page_id})
    return render(request, template_name, context)


def row_detail(request, page_type_slug, page_id, pk, template_name="catalog/row_detail.html" ):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    instance = None
    try:
        instance = Row.objects.get(id=pk)
        # print(instance)
        if instance:
            row_chunks = RowChunk.objects.filter(row=instance).select_related('page_chunk')
            # print(row_chunks)
            # for chunk_item in row_chunks:
            #     print(chunk_item.page_chunk)
    except RowChunk.DoesNotExist:
        raise Exception("Instance Doesnot exist")
    page_name = page_name_dict[page_type_slug]
    page_name_url = page_name_urls_dict[page_type_slug]
    context={
    'object':instance,
    'row_chunks':row_chunks,
    'page_id':page_id,
    'page_name':page_name,
    'page_name_url':page_name_url,
    'page_type_slug':page_type_slug,


    }
    return render(request, template_name, context)

def row_list(request, page_type_slug, page_id,  template_name="catalog/row_list.html" ):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    rows_list = []
    model, rel_model = None, None
    rows_qs = None
    if page_type_slug:
        model, rel_model = get_models_by_page_type(page_type_slug)
        rows_qs = rel_model.objects.filter(config__id=page_id)

    create_url = reverse('create_row', kwargs={'page_type_slug':page_type_slug, 'page_id':page_id,})
    page_name = page_name_dict[page_type_slug]
    page_name_url = page_name_urls_dict[page_type_slug]
    context = {
    'page_type_slug':page_type_slug,
    'page_id':page_id,
    'rows_list':rows_qs,
    'page_name':page_name,
    'page_name_url':page_name_url,
    'create_url': create_url,
    }

    return render(request, template_name, context)

#****************** NON HOMEPAGE LANDING PAGE CREATE, LIST, DETAIL ************************************


def create_landing_page_config(request, page_type_slug, template_name="catalog/landing_page_config_object.html"):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    cancel_url = reverse('landing_page_config_list', kwargs={'page_type_slug':page_type_slug,})
    model_name = models_dict[page_type_slug]
    form_name = page_forms_dict[page_type_slug]
    context = {'page_type_slug':page_type_slug, 'cancel_url':cancel_url}
    if request.method == 'POST':
        form = form_name(request.POST)
        if form.is_valid():
            with transaction.atomic():
                vendor= None
                category = None
                brand = None
                if page_type_slug == 'brand-home-page':
                    brand_id= form.cleaned_data['brand_id']
                    brand = Brand.objects.get(id=brand_id)
                    page_inst = model_name.objects.create(brand=brand)

                elif page_type_slug ==  'cat-home-page':
                    category_id = form.cleaned_data['category_id']
                    category = Category.objects.get(id=category_id)
                    page_inst = model_name.objects.create(category=category)

                elif page_type_slug == 'v-home-page':
                    vendor_id= form.cleaned_data['vendor_id']
                    vendor = Vendor.objects.get(id=vendor_id)
                    page_inst = model_name.objects.create(vendor=vendor)

                elif page_type_slug == 'v-brand-home-page':
                    vendor_id= form.cleaned_data['vendor_id']
                    brand_id= form.cleaned_data['brand_id']
                    vendor = Vendor.objects.get(id=vendor_id)
                    brand = Brand.objects.get(id=brand_id)
                    page_inst = model_name.objects.create(vendor=vendor, brand=brand)

                elif page_type_slug == 'v-cat-home-page':
                    vendor_id= form.cleaned_data['vendor_id']
                    vendor = Vendor.objects.get(id=vendor_id)
                    category_id = form.cleaned_data['category_id']
                    category = Category.objects.get(id=category_id)
                    page_inst = model_name.objects.create(vendor=vendor, category=category)
                else:
                    print("Something went wrong")

                success_url = reverse('row_list', kwargs={'page_type_slug':page_type_slug, 'page_id':page_inst.id})
                return HttpResponseRedirect(success_url)
        else:

            print(form.errors)
            context.update({'form':form,})
            return render(request, template_name, context)
    else:
        form = form_name()
        context.update({'form':form,})
        return render(request, template_name, context)


def landing_page_config_list(request, page_type_slug, template_name="catalog/landing_page_config_list.html"):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    configs_list = []
    model, rel_model = None, None
    configs_list = None
    if page_type_slug:
        model, rel_model = get_models_by_page_type(page_type_slug)
        configs_list = model.objects.all()

    create_url = reverse('create_landing_page_config', kwargs={'page_type_slug':page_type_slug,})

    context = {
    'page_type_slug':page_type_slug,
    'configs_list':configs_list,
    'create_url': create_url,
    }


    return render(request, template_name, context)



def landing_page_config_detail(request, page_type_slug, page_id, template_name="catalog/landing_page_detail.html"):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    instance, row_create_url = None, None
    model, rel_model = get_models_by_page_type(page_type_slug)
    try:
        config_instance = model.objects.get(id=page_id)
        # print(config_instance.category)
        # if instance:
        #     row_chunks = RowChunk.objects.filter(row=instance).select_related('page_chunk')
        row_create_url = reverse('create_row', kwargs={'page_type_slug':page_type_slug, 'page_id':config_instance.id,})
    except model.DoesNotExist:
        raise Exception("Instance Doesnot exist")

    context={
    'object':config_instance,
    # 'row_chunks':row_chunks,
    'page_id':page_id,
    'page_type_slug':page_type_slug,
    'row_create_url':row_create_url,

    }
    return render(request, template_name, context)


def landing_page_config_delete(request, page_type_slug, page_id, template_name="catalog/page_chunk_delete.html"):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    instance, row_create_url = None, None
    model, rel_model = get_models_by_page_type(page_type_slug)
    instance = model.objects.get(id=page_id)
    success_url = reverse('landing_page_config_list', kwargs={'page_type_slug':page_type_slug,})
    if request.method == "POST":
        with transaction.atomic():
            instance.delete()
            # row_chunk_instance = RowChunk.objects.create(row=row_instance, seq_no=seq_no, cols=cols, height=height, align=align)
            # success_sub_url = reverse('create_page_chunk', kwargs={'page_type_slug':page_type_slug, 'page_id':page_id})
            # extra_params = '?row_id=%s&row_chunk_id=%s' % (row_id if row_id else '' ,row_chunk_instance.id)
            # success_url = '%s%s' % (success_sub_url, extra_params)
        return HttpResponseRedirect(success_url)
    else:
        pass
    context = {
        'pk': page_id,
        'object': instance,
        'cancel_url': success_url,
        'page_type_slug':page_type_slug,
        # 'page_id':page_id,
    }



    return render(request, template_name, context)



#**************** BRAND VENDOR AND ORDER THANK YOU PAGES CREATE, LIST ****************************

def create_special_landing_page_config(request, page_type_slug,  template_name="catalog/special_page_config_object_form.html"):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    # cancel_url = reverse('landing_page_config_list', kwargs={'page_type_slug':page_type_slug,})
    model_name = models_dict[page_type_slug]
    instance = None
    # create_page_chunk_url = reverse('create_page_chunk', kwargs={'page_type_slug':page_type_slug, 'page_id':page_id})
    # if request.GET.get('instance_id'):
    #     instance_id = request.GET.get('instance_id')
    #     try:
    #         instance = model_name.objects.get(id=instance_id)
    #     except model_name.DoesNotExist:
    #         pass
    # if not instance:


    context = {'page_type_slug':page_type_slug,}
    if request.method == 'POST':
        form = SpecLandingPageForm(request.POST)
        if form.is_valid():
            height = form.cleaned_data['height']
            mobile_view_height = form.cleaned_data['mobile_view_height']
            with transaction.atomic():
                instance = model_name()
                instance.height = height
                instance.mobile_view_height = mobile_view_height
                instance.save()
                success_url = reverse('special_landing_page_config_list', kwargs={'page_type_slug':page_type_slug,})
                # success_url = reverse('create_page_chunk', kwargs={'page_type_slug':page_type_slug, 'page_id':instance.id})
                return HttpResponseRedirect(success_url)
        else:
            print(form.errors)
            context.update({'form':form,})
            return render(request, template_name, context)
    else:
        form = SpecLandingPageForm()
        context.update({'form':form,})
        return render(request, template_name, context)

def update_special_landing_page_config(request, page_type_slug, pk,  template_name="catalog/special_page_config_object_form.html"):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    # cancel_url = reverse('landing_page_config_list', kwargs={'page_type_slug':page_type_slug,})
    model_name = models_dict[page_type_slug]
    instance = None
    # create_page_chunk_url = reverse('create_page_chunk', kwargs={'page_type_slug':page_type_slug, 'page_id':page_id})
    # if request.GET.get('instance_id'):
    #     instance_id = request.GET.get('instance_id')
    instance = get_object_or_404(model_name.objects.select_related(), pk=pk)


    context = {'page_type_slug':page_type_slug,}
    if request.method == 'POST':
        form = SpecLandingPageForm(request.POST)
        if form.is_valid():
            height = form.cleaned_data['height']
            mobile_view_height = form.cleaned_data['mobile_view_height']
            with transaction.atomic():
                instance.height = height
                instance.mobile_view_height = mobile_view_height
                instance.save()
                success_url = reverse('special_landing_page_config_list', kwargs={'page_type_slug':page_type_slug,})
                # success_url = reverse('create_page_chunk', kwargs={'page_type_slug':page_type_slug, 'page_id':instance.id})
                return HttpResponseRedirect(success_url)
        else:
            print(form.errors)
            context.update({'form':form,})
            return render(request, template_name, context)
    else:
        form = SpecLandingPageForm(initial={'height':instance.height,'mobile_view_height':instance.mobile_view_height})
        context.update({'form':form,})
        return render(request, template_name, context)

def delete_special_landing_page_config(request,  page_type_slug,  pk, template_name="catalog/catalog/page_chunk_delete.html"):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    context = {

    }
    model_name = models_dict[page_type_slug]

    instance = None

    instance = get_object_or_404(model_name.objects.select_related(), pk=pk)

    # success_url = reverse('page_config')
    success_url = reverse('special_landing_page_config_list', kwargs={'page_type_slug':page_type_slug})

    if request.method == "POST":
        with transaction.atomic():
            instance.delete()
        return HttpResponseRedirect(success_url)
    else:
        pass
    return render(request, template_name, context)


def special_landing_page_config_list(request, page_type_slug, template_name="catalog/special_landing_page_config_list.html"):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    configs_list = []
    model, rel_model = None, None
    configs_list = None
    if page_type_slug:
        model= models_dict[page_type_slug]
        try:
            configs_list = model.objects.all()
        except model.DoesNotExist():
            configs_list = None
    # for i in configs_list:
    #     print(i.mobile_view_height,"dsfsd",i.height)
    create_url = reverse('create_special_landing_page_config', kwargs={'page_type_slug':page_type_slug,})

    context = {
    'page_type_slug':page_type_slug,
    'record_list':configs_list,
    'create_url': create_url,
    }


    return render(request, template_name, context)


