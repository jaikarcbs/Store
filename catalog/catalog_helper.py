from django.db.models import Sum
from banner.models import VendorBanner, VendorBannerItem, Banner, BannerItem
from .models import VendorProduct, VendorRange, VendorRangeItem, ProductReviewSummary, \
    AttributeOption, Category, CategoryRange, CategoryRangeItem,\
    BrandRange, BrandRangeItem, VendorBrandRange, VendorBrandRangeItem, \
    VendorCategoryRange, VendorCategoryRangeItem, Brand, ProductStockSummary , \
    InterStateTax, IntraStateTax, Product, ProductOfferItem, ProductOffer

from facetednav.models import CategorySummary, ProductAttributeSummary
from .catalog_helper_models import RangeDisplay
import collections
from django.core.paginator import Paginator, InvalidPage, EmptyPage
from django.conf import settings
from search import search as search2
from catalog.models import Range, RangeItem
import logging

from django.core.cache import caches, cache

from django.utils.text import slugify

from accounts.models import UserProfile,CustomerCategoryPricing
from banner.models import VendorCategoryBanner , VendorCategoryBannerItem,  VendorBrandBanner, VendorBrandBannerItem
from .models import VendorCategoryProductRange, VendorCategoryProductRangeItem, VendorBrandProductRange, VendorBrandProductRangeItem,   VendorCategoryBrandRange, VendorCategoryBrandRangeItem, VendorBrandCategoryRange, VendorBrandCategoryRangeItem


from banner.models import CategoryBanner , CategoryBannerItem,  BrandBanner, BrandBannerItem
from .models import CategoryProductRange, CategoryProductRangeItem, BrandProductRange, BrandProductRangeItem,   CategoryBrandRange, CategoryBrandRangeItem, BrandCategoryRange, BrandCategoryRangeItem

logger = logging.getLogger(__name__)

#not used
# def get_site_banners():
#     banner_items = None
#     banners = None
#     banners = Banner.timeframed.filter(show_in_app_only=False)
#     banner_item_dict = {}
#     if banners:
#         banner_items = BannerItem.objects.filter(banner__in=banners)

#         items = []
#         for item in banner_items:
#             if item.banner_id in banner_item_dict:
#                 items = banner_item_dict[item.banner_id]
#                 items.append(item)
#             else:
#                 items = []
#                 items.append(item)
#                 banner_item_dict[item.banner_id] = items

#     return banner_item_dict

#not used
# def get_site_ranges():
#     ranges = Range.timeframed.all()
#     rangeitems = RangeItem.objects.filter(range__in=ranges).select_related('vendor_product')

#     return make_product_range(ranges,rangeitems)
# ----------
    # # fetch vendor products
    # vps = [item.vendor_product_id for item in rangeitems]
    # range_vps = [(item.vendor_product_id, item.range_id)
    #              for item in rangeitems]
    # vendor_products = VendorProduct.objects.select_related('product').select_related('vendor').filter(id__in=vps, is_active=True, product__is_active=True)
    # vendor_product_dict = dict([(vp.id, vp) for vp in vendor_products])

    # # for calucating price, we need taxes in place ****************************
    # prod_tax_dict = collections.defaultdict(list)
    # if vendor_products:

    #     p_ids = [ item.vendor_product.product_id for item in rangeitems]

    #     intra_state_taxes =IntraStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')
    #     for t in intra_state_taxes:
    #         prod_tax_dict[t.product_id].append( t.tax_class )

    #     for vp in vendor_products:
    #         vp.set_tax_classes( prod_tax_dict.get(vp.product_id, []) )

    # stocksummaries_dict = {}
    # if range_vps:
    #     try:
    #         stocksummaries_dict = dict( ProductStockSummary.objects.filter(
    #             vendor_product_id__in=vps).values_list('vendor_product_id', 'quantity') )

    #     except Exception as e:
    #         logger.exception("error retrieving stock summary")

    # # vps = [ (vp, stocksummaries_dict.get(vp.id, 0)) for vp in vps]

    # range_product_dict = {}
    # for item in rangeitems:
    #     if item.vendor_product_id in vendor_product_dict:
    #         range_product_dict.setdefault(item.range_id, []).append(
    #             (vendor_product_dict[item.vendor_product_id], stocksummaries_dict.get(item.vendor_product_id, 0)) )

    # rangeDisplays = []

    # # filter out of stock products **********************
    # for range in ranges:
    #     if range.id in range_product_dict:
    #         lst=range_product_dict[range.id]
    #         updated_lst = [(vp,stock) for vp, stock in lst if stock > 0]
    #         if updated_lst:
    #             rangeDisplays.append(
    #                 RangeDisplay(range, updated_lst))
    #                 # RangeDisplay(range, range_product_dict[range.id]))

    # # range_product_dict = {}
    # # for item in rangeitems:
    # #     if item.vendor_product_id in vendor_product_dict:
    # #         range_product_dict.setdefault(item.range_id, []).append(
    # #             vendor_product_dict[item.vendor_product_id])

    # # rangeDisplays = []
    # # for range in ranges:
    # #     if range.id in range_product_dict:
    # #         rangeDisplays.append(
    # #             RangeDisplay(range, range_product_dict[range.id]))

    # return (rangeDisplays, None)

#not used
# def get_site_category_ranges():
#     ranges = CategoryRange.timeframed.all()
#     rangeitems = CategoryRangeItem.objects.filter(category_range__in=ranges).select_related('category')

#     # fetch vendor products
#     cat_ids = [item.category_id for item in rangeitems]
#     # range_vps = [(item.category_id, item.category_range_id)
#     #              for item in rangeitems]
#     categories = Category.objects.select_related().filter(id__in=cat_ids , is_active=True)
#     category_dict = dict([(cat.id, cat) for cat in categories])

#     range_category_dict = {}
#     for item in rangeitems:
#         if item.category_id in category_dict:
#             range_category_dict.setdefault(item.category_range_id, []).append(
#                 category_dict[item.category_id])

#     cat_ranges = []
#     for range in ranges:
#         if range.id in range_category_dict:
#             cat_ranges.append((range, range_category_dict[range.id]))

#     return (cat_ranges, None)

# not used
# def get_site_brand_ranges():
#     ranges = BrandRange.timeframed.all()
#     rangeitems = BrandRangeItem.objects.filter(brand_range__in=ranges).select_related('brand')

#     # fetch vendor products
#     brand_ids = [item.brand_id for item in rangeitems]
#     range_vps = [(item.brand_id, item.brand_range_id)
#                  for item in rangeitems]
#     brands = Brand.objects.select_related().filter(id__in=brand_ids )
#     brand_dict = dict([(brand.id, brand) for brand in brands])

#     range_brand_dict = {}
#     for item in rangeitems:
#         if item.brand_id in brand_dict:
#             range_brand_dict.setdefault(item.brand_range_id, []).append(
#                 brand_dict[item.brand_id])

#     brand_ranges = []
#     for range in ranges:
#         if range.id in range_brand_dict:
#             brand_ranges.append((range, range_brand_dict[range.id]))

#     return (brand_ranges, None)

# vendor *************
def get_vendor_category_ranges(vendor, category_slug=None):
    ranges = VendorCategoryRange.timeframed.filter(vendor_id = vendor.id)
    if category_slug:
        rangeitems = VendorCategoryRangeItem.objects.filter(category_range__in=ranges, category__slug=category_slug).select_related('category')
    else:
        rangeitems = VendorCategoryRangeItem.objects.filter(category_range__in=ranges).select_related('category')

    cat_ranges = []
    if rangeitems:

        range_dict = {}

        for item in rangeitems:
            if item.category_range_id in range_dict:
                pass
            else:
                range_dict[item.category_range_id] = item.category_range_id


        # fetch vendor products
        cat_ids = [item.category_id for item in rangeitems]
        range_vps = [(item.category_id, item.category_range_id)
                     for item in rangeitems]
        categories = Category.objects.select_related().filter(id__in=cat_ids , is_active=True)
        category_dict = dict([(cat.id, cat) for cat in categories])

        range_category_dict = {}
        for item in rangeitems:
            if item.category_id in category_dict:
                range_category_dict.setdefault(item.category_range_id, []).append(
                    category_dict[item.category_id])

        cat_ranges = []
        for range in ranges:
            if range.id in range_dict:
                if range.id in range_category_dict:
                    cat_ranges.append((range, range_category_dict[range.id]))

    return (cat_ranges, None)

def get_vendor_brand_ranges(vendor, brand_slug=None):
    ranges = VendorBrandRange.timeframed.filter(vendor_id = vendor.id)
    if brand_slug:
        rangeitems = VendorBrandRangeItem.objects.filter(brand_range__in=ranges, brand__slug=brand_slug).select_related('brand')
    else:
        rangeitems = VendorBrandRangeItem.objects.filter(brand_range__in=ranges).select_related('brand')

    brand_ranges = []
    if rangeitems:

        range_dict = {}

        for item in rangeitems:
            if item.brand_range_id in range_dict:
                pass
            else:
                range_dict[item.brand_range_id] = item.brand_range_id

        # fetch vendor products
        brand_ids = [item.brand_id for item in rangeitems]
        range_vps = [(item.brand_id, item.brand_range_id)
                     for item in rangeitems]
        brands = Brand.objects.select_related().filter(id__in=brand_ids )
        brand_dict = dict([(brand.id, brand) for brand in brands])

        range_brand_dict = {}
        for item in rangeitems:
            if item.brand_id in brand_dict:
                range_brand_dict.setdefault(item.brand_range_id, []).append(
                    brand_dict[item.brand_id])

        for range in ranges:
            if range.id in range_dict:
                if range.id in range_brand_dict:
                    brand_ranges.append((range, range_brand_dict[range.id]))

    return (brand_ranges, None)

def get_vendor_banners(vendor):

    banner_items = None
    banners = None
    banners = VendorBanner.timeframed.filter(vendor_id=vendor.id , show_in_app_only=False)
    banner_item_dict = {}
    if banners:
        banner_items = VendorBannerItem.objects.filter(banner__in=banners)

        items = []
        for item in banner_items:
            if item.banner_id in banner_item_dict:
                items = banner_item_dict[item.banner_id]
                items.append(item)
            else:
                items = []
                items.append(item)
                banner_item_dict[item.banner_id] = items

    return banner_item_dict



def get_vendor_ranges(vendor):



    # fetch range produccts **************************************
    ranges = VendorRange.timeframed.filter(vendor_id=vendor.id)
    rangeitems = VendorRangeItem.objects.filter(range__in=ranges).select_related('vendor_product')

    return make_product_range(ranges,rangeitems)

    # # print(ranges)

    # # fetch vendor products
    # range_vps = [item.vendor_product_id for item in rangeitems]
    # range_vp_tuples = [(item.vendor_product_id, item.range_id)
    #                    for item in rangeitems]

    # # print(range_vps)

    # vendor_products = VendorProduct.objects.select_related('product').select_related('vendor').filter(id__in=range_vps, product__is_active=True, is_active=True)

    # vendor_product_dict = dict([(vp.id, vp) for vp in vendor_products])

    # # print(vendor_products)

    # # print vp_ids
    # stocksummaries_dict = {}
    # if range_vps:
    #     try:
    #         stocksummaries_dict = dict( ProductStockSummary.objects.filter(
    #             vendor_product_id__in=range_vps).values_list('vendor_product_id', 'quantity') )

    #     except Exception as e:
    #         logger.exception("error retrieving stock summary")

    # # vps = [ (vp, stocksummaries_dict.get(vp.id, 0)) for vp in vps]

    # range_product_dict = {}
    # for item in rangeitems:
    #     if item.vendor_product_id in vendor_product_dict:
    #         range_product_dict.setdefault(item.range_id, []).append(
    #             (vendor_product_dict[item.vendor_product_id], stocksummaries_dict.get(item.vendor_product_id, 0)) )

    # rangeDisplays = []


    # # filter out of stock products **********************
    # for range in ranges:
    #     if range.id in range_product_dict:
    #         lst=range_product_dict[range.id]
    #         updated_lst = [(vp,stock) for vp, stock in lst if stock > 0]
    #         if updated_lst:
    #             rangeDisplays.append(
    #                 RangeDisplay(range, updated_lst))
    #                 # RangeDisplay(range, range_product_dict[range.id]))


    # # for calucating price, we need taxes in place ****************************
    # prod_tax_dict = collections.defaultdict(list)
    # if vendor_products and rangeDisplays:

    #     p_ids = [ item.vendor_product.product_id for item in rangeitems]

    #     intra_state_taxes =IntraStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')
    #     # inter_state_taxes =InterStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')

    #     for t in intra_state_taxes:
    #         prod_tax_dict[t.product_id].append( t.tax_class )

    #     for vp in vendor_products:
    #         vp.set_tax_classes( prod_tax_dict.get(vp.product_id, []) )


    # return (rangeDisplays, None,)



#site category related *******************************
# not used
# def get_site_category_banners( category_slug):
#     banner_items = None
#     banners = None
#     banners = CategoryBanner.timeframed.filter( show_in_app_only=False, category__slug=category_slug)
#     banner_item_dict = {}
#     if banners:
#         banner_items = CategoryBannerItem.objects.filter(banner__in=banners)

#         items = []
#         for item in banner_items:
#             if item.banner_id in banner_item_dict:
#                 items = banner_item_dict[item.banner_id]
#                 items.append(item)
#             else:
#                 items = []
#                 items.append(item)
#                 banner_item_dict[item.banner_id] = items

#     return banner_item_dict

#not used
# def get_site_category_product_ranges( category_slug):
#     # fetch range produccts **************************************
#     ranges = CategoryProductRange.timeframed.filter( category__slug= category_slug)
#     rangeitems = CategoryProductRangeItem.objects.filter(range__in=ranges).select_related('vendor_product')

#     return make_product_range(ranges,rangeitems)
# --------

    # # fetch vendor products
    # range_vps = [item.vendor_product_id for item in rangeitems]
    # range_vp_tuples = [(item.vendor_product_id, item.range_id)
    #                    for item in rangeitems]
    # vendor_products = VendorProduct.objects.select_related('product').select_related('vendor').filter(id__in=range_vps, \
    #     product__is_active=True, is_active=True)
    # vendor_product_dict = dict([(vp.id, vp) for vp in vendor_products])

    # # print vp_ids
    # stocksummaries_dict = {}
    # if range_vps:
    #     try:
    #         stocksummaries_dict = dict( ProductStockSummary.objects.filter(
    #             vendor_product_id__in=range_vps).values_list('vendor_product_id', 'quantity') )

    #     except Exception as e:
    #         logger.exception("error retrieving stock summary")

    # # vps = [ (vp, stocksummaries_dict.get(vp.id, 0)) for vp in vps]

    # range_product_dict = {}
    # for item in rangeitems:
    #     if item.vendor_product_id in vendor_product_dict:
    #         range_product_dict.setdefault(item.range_id, []).append(
    #             (vendor_product_dict[item.vendor_product_id], stocksummaries_dict.get(item.vendor_product_id, 0)) )

    # rangeDisplays = []

    # for range in ranges:
    #     if range.id in range_product_dict:
    #         lst=range_product_dict[range.id]
    #         updated_lst = [(vp,stock) for vp, stock in lst if stock > 0]
    #         if updated_lst:
    #             rangeDisplays.append(
    #                 RangeDisplay(range, updated_lst))


    # # for calucating price, we need taxes in place ****************************
    # prod_tax_dict = collections.defaultdict(list)
    # if vendor_products and rangeDisplays:

    #     p_ids = [ item.vendor_product.product_id for item in rangeitems]

    #     intra_state_taxes =IntraStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')
    #     # inter_state_taxes =InterStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')

    #     for t in intra_state_taxes:
    #         prod_tax_dict[t.product_id].append( t.tax_class )

    #     for vp in vendor_products:
    #         vp.set_tax_classes( prod_tax_dict.get(vp.product_id, []) )


    # return (rangeDisplays, None,)

# not used
# def get_site_category_brand_ranges( category_slug):
#     ranges = CategoryBrandRange.timeframed.filter( category__slug=category_slug)
#     rangeitems = CategoryBrandRangeItem.objects.filter(range__in=ranges).select_related('brand')

#     brand_ranges = []
#     if rangeitems:

#         # fetch vendor products
#         brand_ids = [item.brand_id for item in rangeitems]
#         range_vps = [(item.brand_id, item.range_id)
#                      for item in rangeitems]
#         brands = Brand.objects.select_related().filter(id__in=brand_ids )
#         brand_dict = dict([(brand.id, brand) for brand in brands])

#         range_brand_dict = {}
#         for item in rangeitems:
#             if item.brand_id in brand_dict:
#                 range_brand_dict.setdefault(item.range_id, []).append(
#                     brand_dict[item.brand_id])

#         for range in ranges:
#             if range.id in range_brand_dict:
#                 brand_ranges.append((range, range_brand_dict[range.id]))

#     return (brand_ranges, None)




# vendor category related **************************************
def get_vendor_category_banners(vendor, category_slug):
    banner_items = None
    banners = None
    banners = VendorCategoryBanner.timeframed.filter(vendor_id=vendor.id , show_in_app_only=False, category__slug=category_slug)
    banner_item_dict = {}
    if banners:
        banner_items = VendorCategoryBannerItem.objects.filter(banner__in=banners)

        items = []
        for item in banner_items:
            if item.banner_id in banner_item_dict:
                items = banner_item_dict[item.banner_id]
                items.append(item)
            else:
                items = []
                items.append(item)
                banner_item_dict[item.banner_id] = items

    return banner_item_dict

def get_vendor_category_product_ranges(vendor, category_slug):
    # fetch range produccts **************************************
    ranges = VendorCategoryProductRange.timeframed.filter(vendor_id=vendor.id, category__slug= category_slug)
    rangeitems = VendorCategoryProductRangeItem.objects.filter(range__in=ranges).select_related('vendor_product')

    return make_product_range(ranges,rangeitems)

    # # fetch vendor products
    # range_vps = [item.vendor_product_id for item in rangeitems]
    # range_vp_tuples = [(item.vendor_product_id, item.range_id)
    #                    for item in rangeitems]
    # vendor_products = VendorProduct.objects.select_related('product').select_related('vendor').filter(id__in=range_vps, \
    #     product__is_active=True, is_active=True)
    # vendor_product_dict = dict([(vp.id, vp) for vp in vendor_products])

    # # print vp_ids
    # stocksummaries_dict = {}
    # if range_vps:
    #     try:
    #         stocksummaries_dict = dict( ProductStockSummary.objects.filter(
    #             vendor_product_id__in=range_vps).values_list('vendor_product_id', 'quantity') )

    #     except Exception as e:
    #         logger.exception("error retrieving stock summary")

    # # vps = [ (vp, stocksummaries_dict.get(vp.id, 0)) for vp in vps]

    # range_product_dict = {}
    # for item in rangeitems:
    #     if item.vendor_product_id in vendor_product_dict:
    #         range_product_dict.setdefault(item.range_id, []).append(
    #             (vendor_product_dict[item.vendor_product_id], stocksummaries_dict.get(item.vendor_product_id, 0)) )

    # rangeDisplays = []

    # for range in ranges:
    #     if range.id in range_product_dict:
    #         lst=range_product_dict[range.id]
    #         updated_lst = [(vp,stock) for vp, stock in lst if stock > 0]
    #         if updated_lst:
    #             rangeDisplays.append(
    #                 RangeDisplay(range, updated_lst))


    # # for calucating price, we need taxes in place ****************************
    # prod_tax_dict = collections.defaultdict(list)
    # if vendor_products and rangeDisplays:
    #     p_ids = [ item.vendor_product.product_id for item in rangeitems]

    #     intra_state_taxes =IntraStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')
    #     # inter_state_taxes =InterStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')

    #     for t in intra_state_taxes:
    #         prod_tax_dict[t.product_id].append( t.tax_class )

    #     for vp in vendor_products:
    #         vp.set_tax_classes( prod_tax_dict.get(vp.product_id, []) )


    # return (rangeDisplays, None,)


def get_vendor_category_brand_ranges(vendor, category_slug):

    ranges = VendorCategoryBrandRange.timeframed.filter(vendor_id = vendor.id, category__slug=category_slug)
    rangeitems = VendorCategoryBrandRangeItem.objects.filter(range__in=ranges).select_related('brand')

    brand_ranges = []
    if rangeitems:

        # fetch vendor products
        brand_ids = [item.brand_id for item in rangeitems]
        range_vps = [(item.brand_id, item.range_id)
                     for item in rangeitems]
        brands = Brand.objects.select_related().filter(id__in=brand_ids )
        brand_dict = dict([(brand.id, brand) for brand in brands])

        range_brand_dict = {}
        for item in rangeitems:
            if item.brand_id in brand_dict:
                range_brand_dict.setdefault(item.range_id, []).append(
                    brand_dict[item.brand_id])

        for range in ranges:
            if range.id in range_brand_dict:
                brand_ranges.append((range, range_brand_dict[range.id]))

    return (brand_ranges, None)

# site brand related **********************
# not used
# def get_site_brand_banners( brand_slug):

#     banner_items = None
#     banners = None
#     banners = BrandBanner.timeframed.filter( show_in_app_only=False, brand__slug=brand_slug)
#     banner_item_dict = {}
#     if banners:
#         banner_items = BrandBannerItem.objects.filter(banner__in=banners)

#         items = []
#         for item in banner_items:
#             if item.banner_id in banner_item_dict:
#                 items = banner_item_dict[item.banner_id]
#                 items.append(item)
#             else:
#                 items = []
#                 items.append(item)
#                 banner_item_dict[item.banner_id] = items

#     return banner_item_dict

# not used
# def get_site_brand_product_ranges( brand_slug):
#     # fetch range produccts **************************************
#     ranges = BrandProductRange.timeframed.filter( brand__slug=brand_slug)
#     rangeitems = BrandProductRangeItem.objects.filter(range__in=ranges).select_related('vendor_product')

#     return make_product_range(ranges,rangeitems)
# -----------

    # # fetch vendor products
    # range_vps = [item.vendor_product_id for item in rangeitems]
    # range_vp_tuples = [(item.vendor_product_id, item.range_id)
    #                    for item in rangeitems]
    # vendor_products = VendorProduct.objects.select_related('product').select_related('vendor').filter(id__in=range_vps, \
    #     product__is_active=True, is_active=True)
    # vendor_product_dict = dict([(vp.id, vp) for vp in vendor_products])

    # # print vp_ids
    # stocksummaries_dict = {}
    # if range_vps:
    #     try:
    #         stocksummaries_dict = dict( ProductStockSummary.objects.filter(
    #             vendor_product_id__in=range_vps).values_list('vendor_product_id', 'quantity') )

    #     except Exception as e:
    #         logger.exception("error retrieving stock summary")

    # # vps = [ (vp, stocksummaries_dict.get(vp.id, 0)) for vp in vps]

    # range_product_dict = {}
    # for item in rangeitems:
    #     if item.vendor_product_id in vendor_product_dict:
    #         range_product_dict.setdefault(item.range_id, []).append(
    #             (vendor_product_dict[item.vendor_product_id], stocksummaries_dict.get(item.vendor_product_id, 0)) )

    # rangeDisplays = []

    # for range in ranges:
    #     if range.id in range_product_dict:
    #         lst=range_product_dict[range.id]
    #         updated_lst = [(vp,stock) for vp, stock in lst if stock > 0]
    #         if updated_lst:
    #             rangeDisplays.append(
    #                 RangeDisplay(range, updated_lst))


    # # for calucating price, we need taxes in place ****************************
    # prod_tax_dict = collections.defaultdict(list)
    # if vendor_products and rangeDisplays:

    #     p_ids = [ item.vendor_product.product_id for item in rangeitems]

    #     intra_state_taxes =IntraStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')
    #     # inter_state_taxes =InterStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')

    #     for t in intra_state_taxes:
    #         prod_tax_dict[t.product_id].append( t.tax_class )

    #     for vp in vendor_products:
    #         vp.set_tax_classes( prod_tax_dict.get(vp.product_id, []) )


    # return (rangeDisplays, None,)

# not used
# def get_site_brand_category_ranges( brand_slug):
#     ranges = BrandCategoryRange.timeframed.filter( brand__slug=brand_slug)
#     rangeitems = BrandCategoryRangeItem.objects.filter(range__in=ranges).select_related('category')

#     cat_ranges = []
#     if rangeitems:

#         # fetch vendor products
#         cat_ids = [item.category_id for item in rangeitems]
#         range_vps = [(item.category_id, item.range_id)
#                      for item in rangeitems]
#         categories = Category.objects.select_related().filter(id__in=cat_ids , is_active=True)
#         category_dict = dict([(cat.id, cat) for cat in categories])

#         range_category_dict = {}
#         for item in rangeitems:
#             if item.category_id in category_dict:
#                 range_category_dict.setdefault(item.range_id, []).append(
#                     category_dict[item.category_id])

#         cat_ranges = []
#         for range in ranges:
#             if range.id in range_category_dict:
#                 cat_ranges.append((range, range_category_dict[range.id]))

#     return (cat_ranges, None)



# vendor brand related ************************************************
def get_vendor_brand_banners(vendor, brand_slug):
    banner_items = None
    banners = None
    banners = VendorBrandBanner.timeframed.filter(vendor_id=vendor.id , show_in_app_only=False, brand__slug=brand_slug)
    banner_item_dict = {}
    if banners:
        banner_items = VendorBrandBannerItem.objects.filter(banner__in=banners)

        items = []
        for item in banner_items:
            if item.banner_id in banner_item_dict:
                items = banner_item_dict[item.banner_id]
                items.append(item)
            else:
                items = []
                items.append(item)
                banner_item_dict[item.banner_id] = items

    return banner_item_dict



def make_product_range(ranges, rangeitems):
    # fetch vendor products
    range_vps = [item.vendor_product_id for item in rangeitems]
    range_vp_tuples = [(item.vendor_product_id, item.range_id) for item in rangeitems]
    vendor_products = VendorProduct.objects.select_related('product').select_related('vendor').filter(id__in=range_vps, \
        product__is_active=True, is_active=True)
    vendor_product_dict = dict([(vp.id, vp) for vp in vendor_products])

    # take care of base products -- only show if any variants have stock
    base_prod_vp_dict = dict([("%s-%s" % (vp.product_id, vp.vendor_id), vp.id) for vp in vendor_products if vp.product.is_base_product])
    base_prod_ids= [vp.product_id for vp in vendor_products if vp.product.is_base_product]
    variants=VendorProduct.objects.filter(product__base_product_id__in=base_prod_ids, product__is_active=True, is_active=True)
    base_prod_dict = collections.defaultdict(list)
    for v in variants:
        base_prod_dict["%s-%s" % (v.product.base_product_id, v.vendor_id)].append(v.id)
    variant_ids=[v.id for v in variants]
    range_vps = range_vps + variant_ids

    # print vp_ids
    stocksummaries_dict = {}
    if range_vps:
        try:
            stocksummaries_dict = dict( ProductStockSummary.objects.filter(
                vendor_product_id__in=range_vps).values_list('vendor_product_id', 'quantity') )
        except Exception as e:
            logger.exception("error retrieving stock summary")

    # base prods ****
    for prod_id_v_id, base_vars in base_prod_dict.items():
        # base_prod_id, vendor_id=prod_id_v_id.split('-')
        base_prod_has_stock=False
        for v in base_vars:
            st=stocksummaries_dict.get(v)
            if st and st > 0:
                base_prod_has_stock=True
                break
        if base_prod_has_stock:
            stocksummaries_dict[base_prod_vp_dict.get(prod_id_v_id)] = 1
        else:
            stocksummaries_dict[base_prod_vp_dict.get(prod_id_v_id)] = 0

    range_product_dict = {}
    for item in rangeitems:
        if item.vendor_product_id in vendor_product_dict:
            range_product_dict.setdefault(item.range_id, []).append(
                (vendor_product_dict[item.vendor_product_id], stocksummaries_dict.get(item.vendor_product_id, 0)) )

    rangeDisplays = []
    for rng in ranges:
        if rng.id in range_product_dict:
            lst=range_product_dict[rng.id]
            updated_lst = [(vp,stock) for vp, stock in lst if stock > 0]
            # updated_lst = [(vp,stock) for vp, stock in lst]
            if updated_lst:
                rangeDisplays.append(RangeDisplay(rng, updated_lst))

                # for vp,s in updated_lst:
                #     print(vp,s)

    # for calucating price, we need taxes in place ****************************
    prod_tax_dict = collections.defaultdict(list)
    if vendor_products and rangeDisplays:
        p_ids = [ item.vendor_product.product_id for item in rangeitems]
        intra_state_taxes =IntraStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')
        for t in intra_state_taxes:
            prod_tax_dict[t.product_id].append( t.tax_class )
        for vp in vendor_products:
            vp.set_tax_classes( prod_tax_dict.get(vp.product_id, []) )



    # for rD in rangeDisplays:

    #     print(rD.range,rD.vendor_products)

    return (rangeDisplays, None)


def get_vendor_brand_product_ranges(vendor, brand_slug) :

    # fetch range produccts **************************************
    ranges = VendorBrandProductRange.timeframed.filter(vendor_id=vendor.id, brand__slug=brand_slug)
    rangeitems = VendorBrandProductRangeItem.objects.filter(range__in=ranges).select_related('vendor_product')

    return make_product_range(ranges, rangeitems)

    # # fetch vendor products
    # range_vps = [item.vendor_product_id for item in rangeitems]
    # range_vp_tuples = [(item.vendor_product_id, item.range_id)
    #                    for item in rangeitems]
    # vendor_products = VendorProduct.objects.select_related('product').select_related('vendor').filter(id__in=range_vps, \
    #     product__is_active=True, is_active=True)
    # vendor_product_dict = dict([(vp.id, vp) for vp in vendor_products])

    # # print vp_ids
    # stocksummaries_dict = {}
    # if range_vps:
    #     try:
    #         stocksummaries_dict = dict( ProductStockSummary.objects.filter(
    #             vendor_product_id__in=range_vps).values_list('vendor_product_id', 'quantity') )

    #     except Exception as e:
    #         logger.exception("error retrieving stock summary")

    # # vps = [ (vp, stocksummaries_dict.get(vp.id, 0)) for vp in vps]

    # range_product_dict = {}
    # for item in rangeitems:
    #     if item.vendor_product_id in vendor_product_dict:
    #         range_product_dict.setdefault(item.range_id, []).append(
    #             (vendor_product_dict[item.vendor_product_id], stocksummaries_dict.get(item.vendor_product_id, 0)) )

    # rangeDisplays = []

    # for range in ranges:
    #     if range.id in range_product_dict:
    #         lst=range_product_dict[range.id]
    #         updated_lst = [(vp,stock) for vp, stock in lst if stock > 0]
    #         if updated_lst:
    #             rangeDisplays.append(
    #                 RangeDisplay(range, updated_lst))


    # # for calucating price, we need taxes in place ****************************
    # prod_tax_dict = collections.defaultdict(list)
    # if vendor_products and rangeDisplays:

    #     p_ids = [ item.vendor_product.product_id for item in rangeitems]

    #     intra_state_taxes =IntraStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')
    #     # inter_state_taxes =InterStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')

    #     for t in intra_state_taxes:
    #         prod_tax_dict[t.product_id].append( t.tax_class )

    #     for vp in vendor_products:
    #         vp.set_tax_classes( prod_tax_dict.get(vp.product_id, []) )

    # return (rangeDisplays, None,)

def get_vendor_brand_category_ranges(vendor, brand_slug):
    ranges = VendorBrandCategoryRange.timeframed.filter(vendor_id = vendor.id, brand__slug=brand_slug)
    rangeitems = VendorBrandCategoryRangeItem.objects.filter(range__in=ranges).select_related('category')

    cat_ranges = []
    if rangeitems:

        # fetch vendor products
        cat_ids = [item.category_id for item in rangeitems]
        range_vps = [(item.category_id, item.range_id)
                     for item in rangeitems]
        categories = Category.objects.select_related().filter(id__in=cat_ids , is_active=True)
        category_dict = dict([(cat.id, cat) for cat in categories])

        range_category_dict = {}
        for item in rangeitems:
            if item.category_id in category_dict:
                range_category_dict.setdefault(item.range_id, []).append(
                    category_dict[item.category_id])

        cat_ranges = []
        for range in ranges:
            if range.id in range_category_dict:
                cat_ranges.append((range, range_category_dict[range.id]))

    return (cat_ranges, None)




# *****************************************************************************************
def build_category_summary(cat_summs_qs, category_title_dict):
    search_cat_summary_dict = collections.OrderedDict()

    cat_set = set()
    cat_title=None
    for summ in cat_summs_qs:
        cat_title=None
        product_ids = []
        tmp_product_ids = []
        tmp_product_ids.extend(summ.product_ids.split(","))
        product_ids = [prod_id for prod_id in tmp_product_ids if prod_id]

        cat_set = set(product_ids)
        if summ.category_slug in category_title_dict:
            cat_title=category_title_dict[summ.category_slug]

        search_cat_summary_dict[summ.category_slug] = (
            cat_set, len(cat_set), summ.category_slug, cat_title)

    return search_cat_summary_dict

def build_category_summary2(cat_summs_qs, category_title_dict, cat_tree_list, browse_prod_set, do_filter):
    # print cat_tree_list
    search_cat_summary_dict = collections.OrderedDict()

    cat_set = set()
    cat_title=None

    # cat_summ_dict = dict([ ("%s$%s" % (summ.vendor_id,summ.category_slug), summ) for summ in cat_summs_qs])

    cat_summ_dict = dict()
    summ_list=[]
    for summ in cat_summs_qs:
        if summ.category_slug in cat_summ_dict:
            summ_list = cat_summ_dict[summ.category_slug]
            summ_list.append(summ)
        else:
            summ_list=[]
            summ_list.append(summ)
            cat_summ_dict[summ.category_slug] = summ_list

    # if category_slug:
    #   if category_slug in partial_cat_tree_dict:
    #       partial_cat_list = partial_cat_tree_dict[category_slug]

    #       for cat,indent in partial_cat_list:

    #           if cat.slug in cat_summ_dict:

    #               summ = cat_summ_dict[cat.slug]

    #               cat_title=None
    #               product_ids = []
    #               tmp_product_ids = []
    #               tmp_product_ids.extend(summ.product_ids.split(","))
    #               product_ids = [prod_id for prod_id in tmp_product_ids if prod_id]

    #               cat_set = set(product_ids)
    #               if summ.category_slug in category_title_dict:
    #                   cat_title=category_title_dict[summ.category_slug]

    #               search_cat_summary_dict[summ.category_slug] = (
    #                   cat_set, len(cat_set), summ.category_slug, "%s%s" % (indent,cat_title))
    # else:

    # for summ in cat_summs_qs:
    # browse_cat_set = set()
    for cat,indent,_ in cat_tree_list:

        if cat.slug in cat_summ_dict:

            summs = cat_summ_dict[cat.slug]

            tmp_set= set()
            tmp_set_len = 0
            cat_title=None
            product_ids = []
            cat_set = set()
            for summ in summs:
                tmp_product_ids = []
                tmp_product_ids.extend(summ.product_ids.split(","))

                product_ids = [int(prod_id) for prod_id in tmp_product_ids if prod_id]

                if do_filter:
                    tmp_set = set(product_ids) & browse_prod_set
                else:
                    tmp_set = set(product_ids)

                cat_set |= tmp_set
                tmp_set_len += len(tmp_set)

            # browse_cat_set |= cat_set
            if cat.slug in category_title_dict:
                cat_title=category_title_dict[cat.slug]

            search_cat_summary_dict[cat.slug] = (
                cat_set, tmp_set_len, cat.slug, "%s%s" % (indent,cat_title))

    # print search_cat_summary_dict

    return search_cat_summary_dict


def build_product_attribute_summary(prod_attrs_qs, attr_slugs, browse_prod_set, do_filter, brand_slug):


    summ_dict = collections.OrderedDict()
    summ_list=[]
    for summ in prod_attrs_qs:
        k =  "%s$%s" % (summ.attribute_slug, summ.attribute_value_slug )
        if k in summ_dict:
            summ_list = summ_dict[k]
            summ_list.append(summ)
        else:
            summ_list=[]
            summ_list.append(summ)
            summ_dict[k] = summ_list


    search_prod_attr_summary_dict = collections.OrderedDict()
    # attropt_title=None
    # for summ in prod_attrs_qs:

    for slug, summ_list2 in summ_dict.items():

        attr_set = set()
        tmp_set=set()
        tmp_set_len = 0

        parts = slug.split('$')
        if parts[0] in attr_slugs:
            for summ in summ_list2:

                # attropt_title=None
                if ( summ.attribute_slug == "product_manufacturer" and brand_slug == None ) \
                    or (summ.attribute_slug == "product_manufacturer" and brand_slug and summ.attribute_value_slug == brand_slug) \
                    or (summ.attribute_slug != "product_manufacturer"):

                    product_ids = []
                    tmp_product_ids = []
                    tmp_product_ids.extend(summ.product_ids.split(","))
                    product_ids = [int(prod_id) for prod_id in tmp_product_ids if prod_id]

                    # if summ.attribute_slug in attribute_title_dict:
                    #     attropt_title= attribute_title_dict[summ.attribute_slug]
                    if do_filter:
                        tmp_set = set(product_ids) & browse_prod_set
                    else:
                        tmp_set = set(product_ids)

                    # if browse_cat_set:
                    #   attr_set &= browse_cat_set
                    attr_set |= tmp_set

                    tmp_set_len += len(tmp_set)

            summ2 = summ_list2[0]
            search_prod_attr_summary_dict[ "%s-%s" % (summ2.attribute_slug, summ2.attribute_value_slug )] \
                = (attr_set, tmp_set_len, summ2.attribute_slug, summ2.attribute_value_slug, summ2.attribute_value )

    return search_prod_attr_summary_dict



def build_rightnav_product_attribute_summary(prod_attrs_qs, right_nav_attr_slugs, browse_prod_set, do_filter):
    summ_dict = collections.OrderedDict()
    summ_list=[]
    for summ in prod_attrs_qs:
        k =  "%s$%s" % (summ.attribute_slug, summ.attribute_value_slug )
        if k in summ_dict:
            summ_list = summ_dict[k]
            summ_list.append(summ)
        else:
            summ_list=[]
            summ_list.append(summ)
            summ_dict[k] = summ_list


    right_nav_summary_dict = collections.OrderedDict()
    # attropt_title=None
    # for summ in prod_attrs_qs:
    for slug, summ_list2 in summ_dict.items():
        right_nav_attr_set = set()
        # attr_set = set()
        tmp_set=set()
        tmp_set_len = 0
        parts = slug.split('$')
        if parts[0] in right_nav_attr_slugs:

            for summ in summ_list2:

                # attropt_title=None
                product_ids = []
                tmp_product_ids = []
                tmp_product_ids.extend(summ.product_ids.split(","))
                product_ids = [int(prod_id) for prod_id in tmp_product_ids if prod_id]

                # if summ.attribute_slug in attribute_title_dict:
                #     attropt_title= attribute_title_dict[summ.attribute_slug]

                if do_filter:
                    tmp_set = set(product_ids) & browse_prod_set
                else:
                    tmp_set = set(product_ids)

                right_nav_attr_set |= tmp_set
                tmp_set_len += len(tmp_set)
                # if browse_cat_set:
                #   right_nav_attr_set &= browse_cat_set

            summ2 = summ_list2[0]

            right_nav_summary_dict[ "%s-%s" % (summ2.attribute_slug, summ2.attribute_value_slug )] \
                = (right_nav_attr_set, tmp_set_len, summ2.attribute_slug, summ2.attribute_value_slug, summ2.attribute_value, )

    return right_nav_summary_dict

def round_of_rating(number):
    """Round a number to the closest half integer.
    >>> round_of_rating(1.3)
    1.5
    >>> round_of_rating(2.6)
    2.5
    >>> round_of_rating(3.0)
    3.0
    >>> round_of_rating(4.1)
    4.0"""

    return round(number * 2) / 2

def get_product_ratings(vp_ids, vps):
    prod_review_summaries_dict = {}
    # prod_review_summaries = ProductReviewSummary.objects.filter(
    #     vendor_product__in=vp_ids)
    prod_review_summaries = ProductReviewSummary.objects.filter(vendor_product_id__in=vp_ids)
    if prod_review_summaries:
        for prod_review in prod_review_summaries:
            if prod_review.vendor_product_id in prod_review_summaries_dict:
                pass
            else:
                # rating starts from 0-9
                # minus 1 is for correcting this
                # product_rating = int(prod_review.rating * 2) - 1
                product_rating = round_of_rating(prod_review.rating)
                prod_review_summaries_dict[
                    prod_review.vendor_product_id] = product_rating
    # #print prod_review_summaries_dict
    # #print vps
    vendor_product_review_dict = {}
    for vp in vps:
        if vp.id in prod_review_summaries_dict:
            vendor_product_review_dict[
                vp.id] = prod_review_summaries_dict[vp.id]
        else:
            vendor_product_review_dict[vp.id] = None


    return vendor_product_review_dict


def build_cat_tree(parent_id, cat_qs, cat_dict, cat_summs_qs_dict):

    cat_tree=[]
    product_count=0
    # child_cat_tree=[]
    # for cat in cat_qs:
    #   if cat.parent_id== parent_id:
    if parent_id in cat_dict:
        children = cat_dict[parent_id]

        # child_cat_tree=[]
        for child in children:

            child_tree,  child_prod_count =build_cat_tree(child.id, cat_qs, cat_dict, cat_summs_qs_dict)
            if child.slug in cat_summs_qs_dict:
                child_prod_count += cat_summs_qs_dict[child.slug]

                cat_summs_qs_dict[child.slug] = child_prod_count

            product_count += child_prod_count
            cat_tree.append( ( child , child_tree  ) )


    # cat_tree.append((cat, child_cat_tree))
    # print "product_count", cat_tree, product_count
    return (cat_tree, product_count )


def build_cat_tree_list(cat_tree, cat_tree_list, indent, cat_summs_qs_dict):

    product_count=0
    for cat, children in cat_tree:
        product_count=0
        if cat.slug in cat_summs_qs_dict:
            product_count= cat_summs_qs_dict[cat.slug]

        cat_tree_list.append( (cat, indent, product_count))
        build_cat_tree_list( children, cat_tree_list, "%s-" % indent , cat_summs_qs_dict)


def build_partial_cat_tree(cat_tree_list, partial_cat_tree_dict, indent):

    max_tree_depth = 0
    for cat in cat_tree_list:
        if len(cat[1]) > max_tree_depth:
            max_tree_depth = len(cat[1])

    # print "max_tree_depth", max_tree_depth

    indent= ""
    for count in range(max_tree_depth):
        indent += '-'
        part_cat_list=[]
        for cat in cat_tree_list:
            if cat[1] == indent :
                # if len(part_cat_list) > 0:
                #   build_partial_cat_tree(part_cat_list, partial_cat_tree_dict, "%s-" % indent )

                part_cat_list=[]
                partial_cat_tree_dict[cat[0].slug] = part_cat_list

            if len(cat[1]) >= len(indent):
                part_cat_list.append( cat )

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


def build_category_structures(cat_qs,cat_summs_qs_dict):

    # build category  dict by id********
    cat_dict_by_id = dict([ (cat.id, cat) for cat in cat_qs])

    # build category parent dict by cat_slug**********
    cat_parent_dict = {}
    for cat in cat_qs:
        if cat.parent_id in cat_dict_by_id:
            cat_parent_dict[cat.slug] = (cat, cat_dict_by_id[cat.parent_id])
        else:
            # handle root catergories***
            cat_parent_dict[cat.slug] = (cat, None)

    # build category tree********
    cat_tree=[]

    cat_children_dict={}
    children=[]
    for cat in cat_qs:
        if cat.parent_id in cat_children_dict:
            children = cat_children_dict[cat.parent_id]
            children.append(cat)
        else:
            children=[]
            children.append(cat)
            cat_children_dict[cat.parent_id] = children

    # cat_plain_dict = dict([(cat.id, cat)   for cat in cat_qs  ])
    # print "cat_children_dict", cat_children_dict
    cat_tree, _=build_cat_tree(None, cat_qs, cat_children_dict, cat_summs_qs_dict)

    # print cat_tree
    # build category tree as a list ***********
    cat_tree_list=[]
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

    # for k,v in partial_cat_tree_dict.items():
    #   print k,v


    category_tuple = (cat_dict_by_id,cat_parent_dict,cat_tree,cat_tree_list, partial_cat_tree_dict)
    return category_tuple




def get_matching_category_hierarchy(cat_slug_to_match, cat_list, partial_cat_tree_dict):

    matching_cats=[]

    if cat_list:

        for cat in cat_list:

            if cat.slug in partial_cat_tree_dict:
                partial_cat_list = partial_cat_tree_dict[cat.slug]

                for k,v,_ in partial_cat_list:
                    if k.slug == cat_slug_to_match:
                        matching_cats.append(k.slug)

                        cat_hierarchy=partial_cat_tree_dict.get(k.slug, None)
                        if cat_hierarchy:
                            for kk,vv,_ in cat_hierarchy:
                                matching_cats.append(kk.slug)

    return matching_cats


def get_vendor_products(request, vendor_slug, category_slug=None, brand_slug=None, search_text=None, action_type=None, post_dict=None, page_no=None):
    # request.user -- get cusomter category
    cust_category=None
    if request.user.is_authenticated and (not request.user.is_staff) and (not request.user.is_superuser):
        cust=UserProfile.objects.select_related('customer_cat').get(user=request.user)

        cust_category=cust.customer_cat

    vps = None
    vps_qs = None
    page = None
    # product_key = "products"
    product_key = "products"

    if settings.USE_CACHE:
        print("use cached")
        products = cache.get(product_key)
    else:
        # print("no memcached")
        products = None
    # print(products)

    if products:
        logger.debug("fetching products from cache")
        print("fetching products from cache")

    if products is None:
        logger.debug("fetching products from db")
        print("fetching products from db")
        products = Product.objects.filter(is_active=True).select_related('brand_info').select_related('hsn_code')
        # store for ever or until cache invalidation(any change in category, we shd delete the cache)
        # we shd also give option of manually  clearing the cache either as a whole
        # or individual chunks
        if settings.USE_CACHE:
            cache.set(product_key, products, timeout=None)

    # print(products)



    brand_slug_dict = {}
    brandwise_products_dict = collections.defaultdict(list)


    for product in products:
        # print("---------------------")
         if product.brand_info:
             # print(product.brand_info)
             brand_slug_dict[product.brand_info.slug]=product.brand_info
             brandwise_products_dict[product.brand_info.slug].append(product)
        # print(product.brand)

        # print(product.categories)
    # build facetednav summary **************
    # this dict needs to be passed to FacetedNavForm
    # override this for search results, since it varies based on search results
    #
    # for brand, products in brandwise_products_dict.items():
    #     print(brand, products)

    # print "vendor_slug",vendor_slug
    # print "category_slug",category_slug

    right_nav_attr_slugs = []
    attr_slugs = []
    # attrs_qs = AttributeOption.objects.filter(show_in_filter=True)
    attrs_qs = AttributeOption.objects.all()
    # attribute_title_dict=dict([(attr.slug, attr.title) for attr in attrs_qs])

    if attrs_qs:
        attr_slugs = [
            attr.slug for attr in attrs_qs if attr.show_in_filter == True]
        right_nav_attr_slugs = [
            attr.slug for attr in attrs_qs if attr.show_in_right_nav == True]

    cat_qs = Category.objects.filter(is_active=True).order_by('name')

    # print "cat_qs",cat_qs

    # build category  dict by id********

    cat_summs_qs_dict = dict(CategorySummary.objects.filter(vendor__slug=vendor_slug)
                             .values_list('category_slug', 'product_count').order_by('category_slug',))
    category_tuple = build_category_structures(cat_qs, cat_summs_qs_dict)
    cat_dict_by_id,cat_parent_dict,cat_tree,cat_tree_list, partial_cat_tree_dict = category_tuple

    # print "cat_dict_by_id", cat_dict_by_id
    # print "cat_parent_dict", cat_parent_dict
    # print "cat_tree", cat_tree
    # print "cat_tree_list", cat_tree_list
    # print "partial_cat_tree_dict",partial_cat_tree_dict
    # for k,v in partial_cat_tree_dict.items():
    #   print k,v

    # print "category_tuple",category_tuple
    filterable_cats = Category.objects.filter(show_in_faceted_nav=True, is_active=True).order_by('name')
    filterable_cat_slugs = [cat.slug for cat in filterable_cats]

    # print "filterable_cat_slugs", filterable_cat_slugs
    category_title_dict=dict([(cat.slug, cat.name) for cat in filterable_cats])

    # cat_summs_qs = CategorySummary.objects.filter(vendor__in=preferred_vendors, category_slug__in=filterable_cat_slugs )
    browse_cat_set = set()
    browse_cat_list=[]
    partial_cat_list = []

    if brand_slug:


        brand=None
        brand_cats = None
         # brand=Brand.objects.get(slug=brand_slug)
        try:
            # brand=Brand.objects.get(slug=brand_slug)
            if brand_slug in brand_slug_dict.keys():
                brand=brand_slug_dict[brand_slug]

                brand_cats=brand.categories.all()
                print("brand_cats", brand_cats)
            # brand = brand_slug_dict[brand_slug]

            # brand_cats=brand.categories.all()
            # print(brand_cats)
        except Brand.DoesNotExist:
            # raise
            pass
        else:
            pass
        finally:
            pass


        if category_slug:

            if category_slug in partial_cat_tree_dict:
                partial_cat_list = partial_cat_tree_dict[category_slug]
                # print "partial_cat_list", partial_cat_list

                for k,v,_ in partial_cat_list:
                    if k.slug in filterable_cat_slugs:
                        browse_cat_list.append(k.slug)
        else:
            if brand_cats:
                for cat in brand_cats:

                    if cat.slug in partial_cat_tree_dict:
                        partial_cat_list = partial_cat_tree_dict[cat.slug]
                        # print "partial_cat_list", partial_cat_list

                        for k,v,_ in partial_cat_list:
                            if k.slug in filterable_cat_slugs:
                                browse_cat_list.append(k.slug)


        # print "browse_cat_list", browse_cat_list
        cat_summs_qs = CategorySummary.objects.filter(vendor__slug=vendor_slug,
                                                      category_slug__in=browse_cat_list).order_by('category_slug',)

        cat_set = set()

        for summ in cat_summs_qs:

            product_ids = []
            tmp_product_ids = []
            tmp_product_ids.extend(summ.product_ids.split(","))
            product_ids = [ int(prod_id) for prod_id in tmp_product_ids if prod_id]

            cat_set = set(product_ids)

            browse_cat_set |= cat_set

    elif category_slug:

        # print category_slug in partial_cat_tree_dict

        if category_slug in partial_cat_tree_dict:
            partial_cat_list = partial_cat_tree_dict[category_slug]
            # print "partial_cat_list", partial_cat_list

            for k,v,_ in partial_cat_list:
                if k.slug in filterable_cat_slugs:
                    browse_cat_list.append(k.slug)

        # print "browse_cat_list", browse_cat_list
        cat_summs_qs = CategorySummary.objects.filter(vendor__slug=vendor_slug,
                                                      category_slug__in=browse_cat_list).order_by('category_slug',)

        cat_set = set()

        for summ in cat_summs_qs:

            product_ids = []
            tmp_product_ids = []
            tmp_product_ids.extend(summ.product_ids.split(","))
            product_ids = [ int(prod_id) for prod_id in tmp_product_ids if prod_id]

            cat_set = set(product_ids)

            browse_cat_set |= cat_set

    else:
        cat_summs_qs = CategorySummary.objects.filter(vendor__slug=vendor_slug,
                                                      category_slug__in=filterable_cat_slugs).order_by('category_slug',)



    prod_attrs_qs = ProductAttributeSummary.objects.filter(
        vendor__slug=vendor_slug).order_by('attribute_slug', 'attribute_value')

    browse_brand_set = set()
    if brand_slug:
        # brand_attrs_qs = ProductAttributeSummary.objects.filter(
            # vendor__slug=vendor_slug, attribute_slug='product_manufacturer').order_by('attribute_slug',
            #                                                                           'attribute_value')

        cat_set = set()
        # for summ in brand_attrs_qs:
        for b_slug, products in brandwise_products_dict.items():

            # product_ids = []
            # tmp_product_ids = []
            # tmp_product_ids.extend(summ.product_ids.split(","))
            product_ids = [ product.id for product in products ]

            # product_ids = []
            # tmp_product_ids = []
            # tmp_product_ids.extend(summ.product_ids.split(","))
            # product_ids = [ int(prod_id) for prod_id in tmp_product_ids if prod_id]

            cat_set = set(product_ids)

            browse_brand_set |= cat_set

    # print "browse_cat_set", browse_cat_set
    # print "browse_brand_set", browse_brand_set

    browse_prod_set = set()
    if brand_slug and category_slug:
        browse_prod_set = browse_cat_set & browse_brand_set
    elif brand_slug == None and category_slug:
        browse_prod_set = browse_cat_set
    elif brand_slug and category_slug == None:
        browse_prod_set = browse_brand_set



    # check for product stock *************************
    stock_summ=ProductStockSummary.objects.filter(vendor_product__vendor__slug=vendor_slug,
                vendor_product__product_id__in=list(browse_prod_set), quantity__gt=0).select_related('vendor_product')


    stock_summ_set = set([ int(s.vendor_product.product_id) for s in stock_summ])

    browse_prod_set = browse_prod_set & stock_summ_set
    # check for product stock *************************


    # print "browse_prod_set",browse_prod_set

    # prod_attrs_qs = ProductAttributeSummary.objects.filter(
    # vendor__slug=vendor_slug,
    # attribute_slug__in=attr_slugs).order_by('attribute_slug',)

    # ***********

    # search_cat_summary_dict = build_category_summary(cat_summs_qs,category_title_dict)
    do_filter = (brand_slug != None or category_slug != None)

    search_cat_summary_dict = build_category_summary2(cat_summs_qs,category_title_dict, cat_tree_list, browse_prod_set, do_filter)

    # print "search_cat_summary_dict",search_cat_summary_dict
    # **********
    # print "browse_cat_set", browse_cat_set
    search_prod_attr_summary_dict = build_product_attribute_summary(prod_attrs_qs, attr_slugs, browse_prod_set, do_filter, brand_slug)
    # ****************************
    # print search_prod_attr_summary_dict


    right_nav_summary_dict = build_rightnav_product_attribute_summary(prod_attrs_qs, right_nav_attr_slugs, browse_prod_set, do_filter)
    # ****************************
    # print right_nav_summary_dict



    # # search *******************************************
    #
    search_stock_dict = dict()
    if search_text:
        # import pdb; pdb.set_trace()
        # q = request.POST.get("q")
        q = search_text
        # print "asdf"
        # retrieve the matching products
        page=1
        try:

            page = int(post_dict.get('page', 1))
        except ValueError:
            page = 1

        sqs , prod_ids_all, vp_ids_all= search2.products_solr(request, q, vendor_slug)

        stock_summ=ProductStockSummary.objects.filter(vendor_product__vendor__slug=vendor_slug,
                   quantity__gt=0, vendor_product_id__in= vp_ids_all).select_related('vendor_product')

        stock_summ_set = set([ int(s.vendor_product.product_id) for s in stock_summ])

        search_stock_dict = dict([ (s.vendor_product_id, s.quantity) for s in stock_summ])

        # # print vps_qs.query
        # # build faceted nav from search results
        # prod_id_values = vps_qs.values('product_id')

        # # print "**********"
        # # print prod_id_values

        # prod_ids = [dictt['product_id']
        #             for dictt in prod_id_values if dictt['product_id']]

        search_prod_id_set = set(prod_ids_all)

        search_prod_id_set = search_prod_id_set & stock_summ_set

        search_cat_summary_dict = build_category_summary2(cat_summs_qs,category_title_dict, cat_tree_list, search_prod_id_set, True)

        search_prod_attr_summary_dict = build_product_attribute_summary(prod_attrs_qs, attr_slugs, search_prod_id_set, True, None)

        # ****************************
        right_nav_summary_dict = build_rightnav_product_attribute_summary(prod_attrs_qs, right_nav_attr_slugs, search_prod_id_set, True)

        #
        # vps_qs = vps_qs.select_related(
        #     'product').prefetch_related('vendor')
    else:

        # filter for products having stock

        stock_summ=ProductStockSummary.objects.filter(vendor_product__vendor__slug=vendor_slug,
                   quantity__gt=0)
        stock_summ_list = [ int(s.vendor_product_id) for s in stock_summ]

        if category_slug == None and brand_slug == None:
            # vps_qs = VendorProduct.objects.prefetch_related( \
            #     'vendor').select_related('product').filter(vendor__slug=vendor_slug, is_active=True, \
            #     product__is_active=True, product__is_base_product=False, id__in= stock_summ_list)
            vps_qs = VendorProduct.visible.get_visible_vps(request.user).prefetch_related( \
                'vendor').select_related('product').filter(vendor__slug=vendor_slug, is_active=True, \
                product__is_active=True, product__is_base_product=False, id__in= stock_summ_list)
        else:
            product_ids = list(browse_prod_set)
            # vps_qs = VendorProduct.objects.prefetch_related( \
            #     'vendor').select_related('product').filter(vendor__slug=vendor_slug, is_active=True, \
            #     product__is_active=True, product__is_base_product=False, id__in= stock_summ_list)
            vps_qs = VendorProduct.visible.get_visible_vps(request.user).prefetch_related( \
                'vendor').select_related('product').filter(vendor__slug=vendor_slug, is_active=True, \
                product__is_active=True, product__is_base_product=False, id__in= stock_summ_list)
            # vps_qs = vps_qs.filter(product_id__in=product_ids)
    # setup faceted_nav_filters************************


    all_filters_dict = {}

    attrs = AttributeOption.objects.filter(show_in_filter=True)

    brand_cats=None

    # category_nav
    # pagination
    # new_search
    # faceted_nav
    if action_type == "category_nav" :

        if category_slug:
            # select the  current category
            all_filters_dict["cat:%s" % (category_slug)] = True

            if category_slug in partial_cat_tree_dict:
                partial_cat_list = partial_cat_tree_dict[category_slug]
                # print "partial_cat_list", partial_cat_list

                for k,v,_ in partial_cat_list:
                    all_filters_dict["cat:%s" % (k.slug)] = True



        # cat_slugs = []
        # cat_slugs.append(category_slug)

        # attribute_slugs = []
        # attr_value_slugs = []

        all_filters_dict["right_nav:all_values"] = True

        all_filters_dict["product_manufacturer:all_values"] = True
        if brand_slug:
            all_filters_dict["product_manufacturer:%s" % brand_slug] = True
            all_filters_dict["product_manufacturer:all_values"] = False
            # attribute_slugs.append("product_manufacturer")
            # attr_value_slugs.append(brand_slug)

        for attr in attrs:
            key = "%s:all_values" % attr.slug
            if key in all_filters_dict:
                pass
            else:
                all_filters_dict[key] = True

        # clear search
        all_filters_dict["search_key_word"] = ''

    elif action_type == "brand_nav" :

        all_filters_dict = {'right_nav:all_values':True,}

        # **********add all brand categories *********
        brand=None
        brand_cats = None



        try:
            if brand_slug in brand_slug_dict.keys():
                brand = brand_slug_dict[brand_slug]
                # brand=Brand.objects.get(slug=brand_slug)

                brand_cats=brand.categories.all()
                # print("-------------------",brand_cats)
                # print "brand_cats",brand_cats
        except Brand.DoesNotExist:
            # raise
            pass
        else:
            pass
        finally:
            pass


        all_filters_dict['cat:all_values']= True
        if category_slug:

            if brand_cats:
                matching_cat_slugs=get_matching_category_hierarchy(category_slug,  brand_cats, partial_cat_tree_dict)
                if matching_cat_slugs:
                    all_filters_dict['cat:all_values']= False
                    for matching_cat_slug in matching_cat_slugs:
                        all_filters_dict['cat:%s' % matching_cat_slug ]= True


        # print all_filters_dict
        # **********************


        if brand_slug:
            all_filters_dict["product_manufacturer:%s" % brand_slug] = True
            all_filters_dict["product_manufacturer:all_values"] = False


        for attr in attrs:
            key = "%s:all_values" % attr.slug
            if key in all_filters_dict:
                pass
            else:
                all_filters_dict[key] = True

        # clear search
        all_filters_dict["search_key_word"] = ''



    elif action_type == "faceted_nav" :
        all_filters_dict= post_dict


    elif action_type == "new_search" :

        all_filters_dict = {'cat:all_values': True, 'right_nav:all_values':True}
        # all_filters_dict["right_nav:all_values"] = True
        for attr in attrs:
            key = "%s:all_values" % attr.slug
            if key in all_filters_dict:
                pass
            else:
                all_filters_dict[key] = True
        # clear search
        all_filters_dict["search_key_word"] = search_text

    elif action_type == "pagination" :
        all_filters_dict = post_dict

    elif action_type == "init" :
        # default ******
        all_filters_dict = {'cat:all_values': True, 'right_nav:all_values':True}
        # all_filters_dict["right_nav:all_values"] = True
        for attr in attrs:
            key = "%s:all_values" % attr.slug
            if key in all_filters_dict:
                pass
            else:
                all_filters_dict[key] = True
        # clear search
        all_filters_dict["search_key_word"] = ''

    else:
        # shd not come here at all *********
        #print "else case", post_dict

        all_filters_dict = post_dict



    # *******************************

    # fetch products based on filters***********

    # attribute_slugs = []
    # attr_value_slugs = []
    # cat_slugs = []

    # figure out the list of filters from all_filters_dict****


    cat_slugs = []
    attr_value_slugs = []
    attribute_slugs = []
    key_arr = []
    sort_order = None
    # #print form.cleaned_data

    # apply_filter = False
    # print form.cleaned_data.items()
    for key, value in all_filters_dict.items():
        key_arr = key.split(':', 1)
        # if key != "sort_order":
        #     if key_arr[0] == "cat" and key_arr[1] == "all_values" and value == False:
        #         apply_filter = True
        #     elif key_arr[0] != "cat" and key_arr[1] == "all_values" and value == False:
        #         apply_filter = True

        if key == "sort_order":
            if value:
                sort_order = value
        elif (value == "on" or value== True ) and len(key_arr)==2 and key_arr[1] != "all_values":

            # key_arr=key.split(':',1)

            if key_arr[0] == "cat":
                cat_slugs.append(key_arr[1])
            else:
                attribute_slugs.append(key_arr[0])
                attr_value_slugs.append(key_arr[1])


    # print "cat slugs", cat_slugs
    # print "attr slugs" , attribute_slugs
    # print "attr val slugs", attr_value_slugs

    # if category_slug:
    #   cat_slugs.append(category_slug)

    # if brand_slug:
    #     attribute_slugs.append("product_manufacturer")
    #     attr_value_slugs.append(brand_slug)

    attribute_slug_dict = {}

    if len(cat_slugs) > 0:

        # for each category, get all descendents as well*******
        tmp_cat_slugs=[]
        partial_cat_tree_list=[]
        for slug in cat_slugs:
            if slug in partial_cat_tree_dict:
                partial_cat_tree_list= partial_cat_tree_dict[slug]

                # print "partial_cat_tree_list", partial_cat_tree_list

                for cat in partial_cat_tree_list:
                    tmp_cat_slugs.append(cat[0].slug)

        # update cat_slugs with extra categories ***
        for slug in tmp_cat_slugs:
            if slug in cat_slugs:
                pass
            else:
                cat_slugs.append(slug)
        # **********************************************************
        tmp_cat_set = set()
        for slug in cat_slugs:
            if slug in search_cat_summary_dict:
                prod_id_set, product_count, category_slug, cat_title = search_cat_summary_dict[
                    slug]
                tmp_cat_set = tmp_cat_set | prod_id_set

        attribute_slug_dict["cat"] = tmp_cat_set


    if len(attribute_slugs) > 0 :
        for slug in attribute_slugs:
            if slug in attribute_slug_dict:
                pass
            else:
                attribute_slug_dict[slug] = set()

        tmp_attr_set = set()
        for attr_slug in attribute_slugs:
            for attr_value_slug in attr_value_slugs:
                key = "%s-%s" % (attr_slug, attr_value_slug)
                if key in search_prod_attr_summary_dict:
                    tmp_attr_set = attribute_slug_dict[attr_slug]
                    prod_id_set, product_count, attribute_slug, \
                        attribute_value_slug, attribute_value = search_prod_attr_summary_dict[
                            key]
                    tmp_attr_set = tmp_attr_set | prod_id_set
                    attribute_slug_dict[attr_slug] = tmp_attr_set

                if key in right_nav_summary_dict:
                    tmp_attr_set = attribute_slug_dict[attr_slug]
                    prod_id_set, product_count, attribute_slug, \
                        attribute_value_slug, attribute_value = right_nav_summary_dict[
                            key]
                    tmp_attr_set = tmp_attr_set | prod_id_set
                    attribute_slug_dict[attr_slug] = tmp_attr_set

    # print "attribute_slug_dict", attribute_slug_dict
    intersection_set = None
    product_ids = []
    if len(attribute_slug_dict) > 0 or len(cat_slugs) > 0:
        for key, attr_set in attribute_slug_dict.items():
            # print key,attr_set
            if intersection_set == None:
                intersection_set = attr_set
            else:
                intersection_set = intersection_set & attr_set

        # print "intersection_set",intersection_set

        # print "interscetion set",intersection_set
        product_ids = list(intersection_set)
        # ****************************************




    # apply filter *****
    vps_tmp_qs = None
    # sqs_tmp=[]
    if (len(attribute_slug_dict) > 0 or len(cat_slugs) > 0):
        # and len(product_ids) > 0:
        # print "in filter"
        # vps_qs = vps_qs.filter(product_id__in=product_ids)
        if not search_text:
            vps_qs = vps_qs.filter(product_id__in=product_ids)
        else:
            sqs = [s for s in sqs if int(s.get('product_id')) in product_ids]

            # sqs_docs = sqs.docs
            # for s in sqs_docs:
            #     if s.get('product_id') and s.get('product_id') in product_ids:
            #         sqs_tmp.append(s.get('vendor_product_id'))
            # sqs= sqs_tmp


    # sorting *****
    vp_ids_rating = []
    if not search_text:
        if sort_order and sort_order == "price":
            vps_qs = vps_qs.order_by('product__is_base_product', 'price_incl_tax',)
        if sort_order and sort_order == "-price":
            vps_qs = vps_qs.order_by('product__is_base_product', '-price_incl_tax',)
        elif sort_order and sort_order == "discount":
            vps_qs = vps_qs.order_by('-discount_percent')

        else:
            # if vps_qs:
            if action_type == 'brand_nav':
                vps_qs = vps_qs.order_by('brand_page_rank')
            elif action_type == 'category_nav':
                vps_qs = vps_qs.order_by('cat_page_rank')
            else:
                vps_qs = vps_qs.order_by('vendor_page_rank')
            # vps_qs = vps_qs.order_by('-ranking', '-product__modified')


        page = None
        page_obj = None
        # paging  ***************
        try:

            page = int(all_filters_dict.get('page', 1))
        except ValueError:
            page = 1

        paginator = Paginator(vps_qs, settings.PRODUCTS_PER_PAGE)
        try:
            page_obj = paginator.page(page)
            vps = page_obj.object_list
        except (InvalidPage, EmptyPage):
            page_obj = paginator.page(1)
            vps = page_obj.object_list
        #*********************************

        # product ratings ***************************************


        # vendor_product_review_dict = get_product_ratings([vp.id for vp in vps_qs], vps)
        # #print vendor_product_review_dict
        # *************************************************
    else:
        page = None
        page_obj = None
        # paging  ***************
        try:

            page = int(all_filters_dict.get('page', 1))
        except ValueError:
            page = 1

        vp_ids_tmp = []
        # start=0
        # row_length=500
        # print(len(sqs.docs), type(sqs.docs))

        # check vendor prod has stock ?
        if sqs:
            for s in sqs:
                if s.get('vendor_product_id') and int(s.get('vendor_product_id')) in search_stock_dict:
                    vp_ids_tmp.append(int(s.get('vendor_product_id')))
        # if sqs_tmp:
        #     for vp_id in sqs_tmp:
        #         if vp_id and vp_id in search_stock_dict:
        #             vp_ids_tmp.append(vp_id)
        # else:
        #     sqs_docs = sqs.docs
        #     for s in sqs_docs:
        #         if s.get('vendor_product_id') and s.get('vendor_product_id') in search_stock_dict:
        #             vp_ids_tmp.append(s.get('vendor_product_id'))

        vps=[]
        if vp_ids_tmp:
            vps_tmp_qs = VendorProduct.objects.filter(id__in=vp_ids_tmp)
            # paging
            paginator = Paginator(vps_tmp_qs, settings.PRODUCTS_PER_PAGE)
            try:
                page_obj = paginator.page(page)
                vps = paginator.page(page).object_list

            except (InvalidPage, EmptyPage):
                page_obj = paginator.page(1)
                vps = paginator.page(1).object_list


        vp_ids_rating=vp_ids_all

        # vendor_product_review_dict = get_product_ratings(vp_ids_all, vps)

    vps= list(vps)

    if  not search_text:
        vp_ids_rating= [vp.id for vp in vps]

    vendor_product_review_dict = get_product_ratings(vp_ids_rating, vps)


    prod_tax_dict = collections.defaultdict(list)
    if vps:
        p_ids = [ vp.product_id for vp in vps]

        intra_state_taxes =IntraStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')
        # inter_state_taxes =InterStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')

        for t in intra_state_taxes:
            prod_tax_dict[t.product_id].append( t.tax_class )

        for vp in vps:
            vp.set_tax_classes( prod_tax_dict.get(vp.product_id, []) )

        vp_ids=[vp.id for vp in vps]

        # update cust category *****
        if cust_category:
            cust_cat_pricing_qs=CustomerCategoryPricing.objects.filter(vendor_product_id__in=vp_ids, customer_cat=cust_category)
            cust_cat_pricing_dict={}

            for pricing in cust_cat_pricing_qs:
                cust_cat_pricing_dict[pricing.vendor_product_id]=pricing.discount_percent

            for vp in vps:
                vp.set_customer_category( cust_cat_pricing_dict.get(vp.id,None) )

        # product offer ***
        prod_off_ranges = ProductOffer.timeframed.all()
        prod_off_qs = ProductOfferItem.objects.select_related('vendor_product').filter(
            product_offer__in=prod_off_ranges)
        prod_off_vid = prod_off_qs.values_list("vendor_product_id", flat=True)
        for vp in vps:
            if vp.id in prod_off_vid:
                vp.set_product_on_offer(True)
                vp.set_offer_items(prod_off_qs.filter(vendor_product=vp))

    vp_ids = [vp.id for vp in vps]
    stocksummaries_dict = {}
    if vp_ids:
        # print "in"
        try:
            stocksummaries_dict = dict(ProductStockSummary.objects.filter(vendor_product_id__in=vp_ids)
                                       .values_list('vendor_product_id', 'quantity'))
        except Exception as e:
            logger.exception("error retrieving stock summary")

    products_review_qs = ProductReviewSummary.objects.filter(vendor_product_id__in=vp_ids)
    products_rating_summary = dict(products_review_qs.values_list('vendor_product_id', 'rating'))
    products_users_summary = dict(products_review_qs.values_list('vendor_product_id', 'number_of_users'))
    vps_temp = vps
    vps = []

    for vp in vps_temp:
        vps.append((vp, stocksummaries_dict.get(vp.id, 0), products_rating_summary.get(vp.id, 0),
                    products_users_summary.get(vp.id, 0)))

    return (all_filters_dict, search_cat_summary_dict, search_prod_attr_summary_dict, right_nav_summary_dict, vps,
            vendor_product_review_dict, page, paginator, page_obj, category_tuple)


def get_all_vendor_products(request, preferred_vendors, category_slug=None, brand_slug=None, search_text=None, action_type=None, post_dict=None, page_no=None):

    paginator = None
    cust_category=None
    if request.user.is_authenticated and (not request.user.is_staff) and (not request.user.is_superuser):
        cust=UserProfile.objects.select_related('customer_cat').get(user=request.user)
        cust_category=cust.customer_cat

    preferred_vendors = [v for v in preferred_vendors]

    vps = None
    vps_qs = None
    page = None

    # build facetednav summary **************
    # this dict needs to be passed to FacetedNavForm
    # override this for search results, since it varies based on search results
    product_key = "products"
    products = None
    if settings.USE_CACHE:
        products = cache.get(product_key)
    if products:
        logger.debug("fetching products from cache")
        print("fetching products from cache")

    if products is None:
        logger.debug("fetching products from db")
        print("fetching products from db")
        products = Product.objects.filter(is_active=True).select_related('brand_info').select_related('hsn_code')
        # store for ever or until cache invalidation(any change in category, we shd delete the cache)
        # we shd also give option of manually  clearing the cache either as a whole
        # or individual chunks
        # cache.delete(product_key)
        if settings.USE_CACHE:
            cache.set(product_key, products, timeout=None)

    # print(products)


    brand_slug_dict = {}
    brandwise_products_dict = collections.defaultdict(list)
    for product in products:

        # print("---------------------")
        if product.brand_info:
            # print(product.brand_info)
            brand_slug_dict[product.brand_info.slug]=product.brand_info
            brandwise_products_dict[product.brand_info.slug].append(product)
    # for brand, products in brandwise_products_dict.items():
    #     print(brand, products)

    cat_qs = Category.objects.filter(is_active=True).order_by('name')
    # print "cat_qs",cat_qs

    # build category  dict by id********

    cat_summs_qs_dict = dict(CategorySummary.objects.values_list('category_slug')
                             .annotate(prod_count=Sum('product_count')).order_by('category_slug',))
    category_tuple = build_category_structures(cat_qs, cat_summs_qs_dict)
    cat_dict_by_id,cat_parent_dict,cat_tree,cat_tree_list, partial_cat_tree_dict = category_tuple

    right_nav_attr_slugs = []
    attr_slugs = []
    # attrs_qs = AttributeOption.objects.filter(show_in_filter=True)
    attrs_qs = AttributeOption.objects.all()
    # attribute_title_dict=dict([(attr.slug, attr.title) for attr in attrs_qs])

    if attrs_qs:
        attr_slugs = [
            attr.slug for attr in attrs_qs if attr.show_in_filter == True]
        right_nav_attr_slugs = [
            attr.slug for attr in attrs_qs if attr.show_in_right_nav == True]

    filterable_cats = Category.objects.filter(show_in_faceted_nav=True, is_active=True).order_by('name')
    filterable_cat_slugs = [cat.slug for cat in filterable_cats]

    category_title_dict=dict([(cat.slug, cat.name) for cat in filterable_cats])

    # cat_summs_qs = CategorySummary.objects.filter(vendor__in=preferred_vendors, category_slug__in=filterable_cat_slugs )

    # print "right_nav_attr_slugs",right_nav_attr_slugs
    browse_cat_set = set()
    browse_cat_list=[]
    partial_cat_list = []

    if brand_slug:

        brand=None
        brand_cats = None
        try:
            # brand=Brand.objects.get(slug=brand_slug)
            if brand_slug in brand_slug_dict.keys():
                brand=brand_slug_dict[brand_slug]

                brand_cats=brand.categories.all()
                print("brand_cats", brand_cats)
            # print brand_cats
        except Brand.DoesNotExist:
            # raise
            pass
        else:
            pass
        finally:
            pass


        if category_slug:

            if category_slug in partial_cat_tree_dict:
                partial_cat_list = partial_cat_tree_dict[category_slug]
                # print "partial_cat_list", partial_cat_list

                for k,v,_ in partial_cat_list:
                    if k.slug in filterable_cat_slugs:
                        browse_cat_list.append(k.slug)
        else:
            if brand_cats:
                for cat in brand_cats:

                    if cat.slug in partial_cat_tree_dict:
                        partial_cat_list = partial_cat_tree_dict[cat.slug]
                        # print "partial_cat_list", partial_cat_list

                        for k,v,_ in partial_cat_list:
                            if k.slug in filterable_cat_slugs:
                                browse_cat_list.append(k.slug)


        # print "browse_cat_list", browse_cat_list
        cat_summs_qs = CategorySummary.objects.filter(vendor__in=preferred_vendors,
                                                      category_slug__in=browse_cat_list).order_by('category_slug',)

        cat_set = set()

        for summ in cat_summs_qs:

            product_ids = []
            tmp_product_ids = []
            tmp_product_ids.extend(summ.product_ids.split(","))
            product_ids = [ int(prod_id) for prod_id in tmp_product_ids if prod_id]

            cat_set = set(product_ids)

            browse_cat_set |= cat_set

    elif category_slug:

        # print category_slug in partial_cat_tree_dict

        if category_slug in partial_cat_tree_dict:
            partial_cat_list = partial_cat_tree_dict[category_slug]
            # print "partial_cat_list", partial_cat_list

            for k,v,_ in partial_cat_list:
                if k.slug in filterable_cat_slugs:
                    browse_cat_list.append(k.slug)

        # print "browse_cat_list", browse_cat_list
        cat_summs_qs = CategorySummary.objects.filter(vendor__in=preferred_vendors,
                                                      category_slug__in=browse_cat_list).order_by('category_slug',)


        cat_set = set()

        for summ in cat_summs_qs:

            product_ids = []
            tmp_product_ids = []
            tmp_product_ids.extend(summ.product_ids.split(","))
            product_ids = [ int(prod_id) for prod_id in tmp_product_ids if prod_id]

            cat_set = set(product_ids)

            browse_cat_set |= cat_set
    else:
        cat_summs_qs = CategorySummary.objects.filter(vendor__in=preferred_vendors,
                                                      category_slug__in=filterable_cat_slugs).order_by('category_slug',)
    # print "preferred_vendors", preferred_vendors
    # print "cat_summs_qs",cat_summs_qs

    prod_attrs_qs = ProductAttributeSummary.objects.filter(
        vendor__in=preferred_vendors).order_by('attribute_slug', 'attribute_value')

    browse_brand_set = set()
    if brand_slug:
        # brand_attrs_qs = ProductAttributeSummary.objects.filter(
        #     vendor__in=preferred_vendors, attribute_slug='product_manufacturer').order_by('attribute_slug',
        #                                                                                   'attribute_value')

        cat_set = set()
        # for summ in brand_attrs_qs:
        for b_slug, products in brandwise_products_dict.items():

            # product_ids = []
            # tmp_product_ids = []
            # tmp_product_ids.extend(summ.product_ids.split(","))
            product_ids = [ product.id for product in products ]
            cat_set = set(product_ids)

            browse_brand_set |= cat_set

    browse_prod_set = set()
    if brand_slug and category_slug:
        browse_prod_set = browse_cat_set & browse_brand_set
    elif brand_slug == None and category_slug:
        browse_prod_set = browse_cat_set
    elif brand_slug and category_slug == None:
        browse_prod_set = browse_brand_set



    # check for product stock *************************
    stock_summ=ProductStockSummary.objects.filter(vendor_product__vendor__in=preferred_vendors,
                vendor_product__product_id__in=list(browse_prod_set), quantity__gt=0).select_related('vendor_product')


    stock_summ_set = set([ int(s.vendor_product.product_id) for s in stock_summ])

    browse_prod_set = browse_prod_set & stock_summ_set
    # check for product stock *************************

    # print "browse_prod_set",browse_prod_set

    # prod_attrs_qs = ProductAttributeSummary.objects.filter(
    # vendor__slug=vendor_slug,
    # attribute_slug__in=attr_slugs).order_by('attribute_slug',)

    # ***********

    do_filter = (brand_slug != None or category_slug != None)

    # search_cat_summary_dict = build_category_summary(cat_summs_qs,category_title_dict)
    search_cat_summary_dict = build_category_summary2(cat_summs_qs,category_title_dict, cat_tree_list, browse_prod_set, do_filter)
    # **********
    # print "search_cat_summary_dict", search_cat_summary_dict

    search_prod_attr_summary_dict = build_product_attribute_summary(prod_attrs_qs, attr_slugs, browse_prod_set,do_filter, brand_slug)
    # ****************************
    # print search_prod_attr_summary_dict

    right_nav_summary_dict = build_rightnav_product_attribute_summary(prod_attrs_qs, right_nav_attr_slugs, browse_prod_set,do_filter)
    # ****************************
    # print right_nav_summary_dict



    # # search *******************************************
    #

    search_stock_dict = dict()
    if search_text:
        # import pdb; pdb.set_trace()
        # q = request.POST.get("q")
        q = search_text
        # print "asdf"
        # retrieve the matching products
        #
        preferred_vendor_ids = [
            pref_vendor.id for pref_vendor in preferred_vendors]


        page=1
        try:

            page = int(post_dict.get('page', 1))
        except ValueError:
            page = 1


        sqs , prod_ids_all, vp_ids_all = search2.products3_solr(request, preferred_vendor_ids ,q )



        # sqs_vp_ids=[int(s.get('vendor_product_id')) for s in sqs.docs]

        # print(sqs.docs)
        stock_summ=ProductStockSummary.objects.filter(vendor_product__vendor__in=preferred_vendors,
                   quantity__gt=0, vendor_product_id__in= vp_ids_all).select_related('vendor_product')

        stock_summ_set = set([ int(s.vendor_product.product_id) for s in stock_summ])

        search_stock_dict = dict([ (s.vendor_product_id, s.quantity) for s in stock_summ])



        # vps_qs = search2.products3(
        #     request, preferred_vendor_ids ,q).get('products')

        # # print vps_qs.query
        # # build faceted nav from search results
        # prod_id_values = vps_qs.values('product_id')

        # # print "**********"
        # # print prod_id_values

        # prod_ids = [dictt['product_id']
        #             for dictt in prod_id_values if dictt['product_id']]

        search_prod_id_set = set(prod_ids_all)

        search_prod_id_set = search_prod_id_set & stock_summ_set

        # print "search_prod_id_set", search_prod_id_set
        # group prod ids by categories
        # search_cat_summary_dict = collections.OrderedDict()

        # # print search_prod_id_set

        search_cat_summary_dict = build_category_summary2(cat_summs_qs,category_title_dict, cat_tree_list, search_prod_id_set, True)
        # **********
        # print "search_cat_summary_dict", search_cat_summary_dict

        search_prod_attr_summary_dict = build_product_attribute_summary(prod_attrs_qs, attr_slugs, search_prod_id_set,True, None)
        # ****************************

        right_nav_summary_dict = build_rightnav_product_attribute_summary(prod_attrs_qs, right_nav_attr_slugs, search_prod_id_set,True)

        # vps_qs = vps_qs.select_related(
        #     'product').prefetch_related('vendor')
    else:

        # filter for products having stock

        stock_summ=ProductStockSummary.objects.filter(vendor_product__vendor__in=preferred_vendors,
                   quantity__gt=0)
        stock_summ_list = [ int(s.vendor_product_id) for s in stock_summ]

        if category_slug == None and brand_slug == None:


            # vps_qs = VendorProduct.objects.prefetch_related(
            #     'vendor').select_related('product').filter(vendor__in=preferred_vendors, product__is_active=True, is_active=True, product__is_base_product=False , id__in= stock_summ_list)
             vps_qs = VendorProduct.visible.get_visible_vps(request.user).prefetch_related(
                'vendor').select_related('product').filter(vendor__in=preferred_vendors, product__is_active=True, is_active=True, product__is_base_product=False , id__in= stock_summ_list)
        else:
            product_ids = list(browse_prod_set)
            # vps_qs = VendorProduct.objects.prefetch_related(
            #     'vendor').select_related('product').filter(vendor__in=preferred_vendors, product__is_active=True, is_active=True, product__is_base_product=False , id__in = stock_summ_list)
            vps_qs = VendorProduct.visible.get_visible_vps(request.user).prefetch_related(
                'vendor').select_related('product').filter(vendor__in=preferred_vendors, product__is_active=True, is_active=True, product__is_base_product=False , id__in = stock_summ_list)
            # vps_qs = vps_qs.filter(product_id__in=product_ids)

    # setup faceted_nav_filters************************


    all_filters_dict = {}

    attrs = AttributeOption.objects.filter(show_in_filter=True)

    brand_cats=None

    # category_nav
    # pagination
    # new_search
    # faceted_nav
    if action_type == "category_nav" :

        if category_slug:
            # select the  current category
            all_filters_dict["cat:%s" % (category_slug)] = True

            if category_slug in partial_cat_tree_dict:
                partial_cat_list = partial_cat_tree_dict[category_slug]
                # print "partial_cat_list", partial_cat_list

                for k,v,_ in partial_cat_list:
                    all_filters_dict["cat:%s" % (k.slug)] = True



        # cat_slugs = []
        # cat_slugs.append(category_slug)

        # attribute_slugs = []
        # attr_value_slugs = []

        all_filters_dict["right_nav:all_values"] = True

        all_filters_dict["product_manufacturer:all_values"] = True
        if brand_slug:
            all_filters_dict["product_manufacturer:%s" % brand_slug] = True
            all_filters_dict["product_manufacturer:all_values"] = False
            # attribute_slugs.append("product_manufacturer")
            # attr_value_slugs.append(brand_slug)

        for attr in attrs:
            key = "%s:all_values" % attr.slug
            if key in all_filters_dict:
                pass
            else:
                all_filters_dict[key] = True

        # clear search
        all_filters_dict["search_key_word"] = ''

    elif action_type == "brand_nav" :

        all_filters_dict = {'right_nav:all_values':True,}

        # **********add all brand categories *********
        brand=None
        brand_cats = None
        try:
            # brand=Brand.objects.get(slug=brand_slug)
            if brand_slug in brand_slug_dict.keys():
                brand = brand_slug_dict[brand_slug]

                brand_cats=brand.categories.all()
            # print "brand_cats",brand_cats
        except Brand.DoesNotExist:
            # raise
            pass
        else:
            pass
        finally:
            pass


        all_filters_dict['cat:all_values']= True
        if category_slug:

            if brand_cats:
                matching_cat_slugs=get_matching_category_hierarchy(category_slug,  brand_cats, partial_cat_tree_dict)
                if matching_cat_slugs:
                    all_filters_dict['cat:all_values']= False
                    for matching_cat_slug in matching_cat_slugs:
                        all_filters_dict['cat:%s' % matching_cat_slug ]= True


        # print all_filters_dict
        # **********************


        if brand_slug:
            all_filters_dict["product_manufacturer:%s" % brand_slug] = True
            all_filters_dict["product_manufacturer:all_values"] = False


        for attr in attrs:
            key = "%s:all_values" % attr.slug
            if key in all_filters_dict:
                pass
            else:
                all_filters_dict[key] = True

        # clear search
        all_filters_dict["search_key_word"] = ''



    elif action_type == "faceted_nav" :
        # print "faceted nav"
        all_filters_dict= post_dict


    elif action_type == "new_search" :

        all_filters_dict = {'cat:all_values': True, 'right_nav:all_values':True}
        # all_filters_dict["right_nav:all_values"] = True
        for attr in attrs:
            key = "%s:all_values" % attr.slug
            if key in all_filters_dict:
                pass
            else:
                all_filters_dict[key] = True
        # clear search
        all_filters_dict["search_key_word"] = search_text

    elif action_type == "pagination" :
        all_filters_dict = post_dict

    elif action_type == "init" :
        # default ******
        all_filters_dict = {'cat:all_values': True, 'right_nav:all_values':True}
        # all_filters_dict["right_nav:all_values"] = True
        for attr in attrs:
            key = "%s:all_values" % attr.slug
            if key in all_filters_dict:
                pass
            else:
                all_filters_dict[key] = True
        # clear search
        all_filters_dict["search_key_word"] = ''

    else:
        # shd not come here at all *********
        # print "else case", post_dict

        all_filters_dict = post_dict



    # *******************************

    # fetch products based on filters***********

    # attribute_slugs = []
    # attr_value_slugs = []
    # cat_slugs = []

    # figure out the list of filters from all_filters_dict****


    cat_slugs = []
    attr_value_slugs = []
    attribute_slugs = []
    key_arr = []
    sort_order = None
    # #print form.cleaned_data

    # apply_filter = False
    # print form.cleaned_data.items()
    for key, value in all_filters_dict.items():
        key_arr = key.split(':', 1)
        # if key != "sort_order":
        #     if key_arr[0] == "cat" and key_arr[1] == "all_values" and value == False:
        #         apply_filter = True
        #     elif key_arr[0] != "cat" and key_arr[1] == "all_values" and value == False:
        #         apply_filter = True

        if key == "sort_order":
            if value:
                sort_order = value
        elif (value == "on" or value== True ) and len(key_arr)==2 and key_arr[1] != "all_values":

            # key_arr=key.split(':',1)

            if key_arr[0] == "cat":
                cat_slugs.append(key_arr[1])
            else:
                attribute_slugs.append(key_arr[0])
                attr_value_slugs.append(key_arr[1])


    # print "cat slugs", cat_slugs
    # print "attr slugs" , attribute_slugs
    # print "attr val slugs", attr_value_slugs

    # if category_slug:
    #   cat_slugs.append(category_slug)

    # if brand_slug:
    #     attribute_slugs.append("product_manufacturer")
    #     attr_value_slugs.append(brand_slug)

    attribute_slug_dict = {}

    if len(cat_slugs) > 0:
        # for each category, get all descendents as well*******
        tmp_cat_slugs=[]
        partial_cat_tree_list=[]
        for slug in cat_slugs:
            if slug in partial_cat_tree_dict:
                partial_cat_tree_list= partial_cat_tree_dict[slug]

                # print "partial_cat_tree_list", partial_cat_tree_list

                for cat in partial_cat_tree_list:
                    tmp_cat_slugs.append(cat[0].slug)

        # update cat_slugs with extra categories ***
        for slug in tmp_cat_slugs:
            if slug in cat_slugs:
                pass
            else:
                cat_slugs.append(slug)
        # **********************************************************
        tmp_cat_set = set()
        for slug in cat_slugs:
            if slug in search_cat_summary_dict:
                prod_id_set, product_count, category_slug, cat_title = search_cat_summary_dict[
                    slug]
                tmp_cat_set = tmp_cat_set | prod_id_set

        attribute_slug_dict["cat"] = tmp_cat_set
        #**********************

    if len(attribute_slugs) > 0 :
        for slug in attribute_slugs:
            if slug in attribute_slug_dict:
                pass
            else:
                attribute_slug_dict[slug] = set()

        tmp_attr_set = set()
        for attr_slug in attribute_slugs:
            for attr_value_slug in attr_value_slugs:
                key = "%s-%s" % (attr_slug, attr_value_slug)
                if key in search_prod_attr_summary_dict:
                    tmp_attr_set = attribute_slug_dict[attr_slug]
                    prod_id_set, product_count, attribute_slug, \
                        attribute_value_slug, attribute_value = search_prod_attr_summary_dict[
                            key]
                    tmp_attr_set = tmp_attr_set | prod_id_set
                    attribute_slug_dict[attr_slug] = tmp_attr_set

                if key in right_nav_summary_dict:
                    tmp_attr_set = attribute_slug_dict[attr_slug]
                    prod_id_set, product_count, attribute_slug, \
                        attribute_value_slug, attribute_value = right_nav_summary_dict[
                            key]
                    tmp_attr_set = tmp_attr_set | prod_id_set
                    attribute_slug_dict[attr_slug] = tmp_attr_set

    # print "attribute_slug_dict", attribute_slug_dict
    intersection_set = None
    product_ids = []
    if len(attribute_slug_dict) > 0 or len(cat_slugs) > 0:
        for key, attr_set in attribute_slug_dict.items():
            # print key,attr_set
            if intersection_set == None:
                intersection_set = attr_set
            else:
                intersection_set = intersection_set & attr_set

        # print "intersection_set",intersection_set
#

        # print "interscetion set",intersection_set
        product_ids = intersection_set
        # ****************************************

    # apply filter *****
    # print(product_ids)
    if (len(attribute_slug_dict) > 0 or len(cat_slugs) > 0):
        # and len(product_ids) > 0:
        # print "in filter"
        # vps_qs = vps_qs.filter(product_id__in=product_ids)
        if not search_text:
            vps_qs = vps_qs.filter(product_id__in=product_ids)
        else:
            sqs = [s for s in sqs if int(s.get('product_id')[0]) in product_ids]
            # sqs_tmp=[]

            # sqs_docs = sqs.docs
            # for s in sqs_docs:
            #     if s.get('product_id') and s.get('product_id') in product_ids:
            #         sqs_tmp.append(s.get('vendor_product_id'))



            # sqs= sqs_tmp
    # print("sqs_tmp", sqs_tmp)
    # sorting *****

    vp_ids_rating = []

    if not search_text:
        if sort_order and sort_order == "price":
            vps_qs = vps_qs.order_by('product__is_base_product', 'price_incl_tax',)
        if sort_order and sort_order == "-price":
            vps_qs = vps_qs.order_by('product__is_base_product', '-price_incl_tax',)
        elif sort_order and sort_order == "discount":
            vps_qs = vps_qs.order_by('-discount_percent')

        else:
            # if vps_qs.exists():
            if action_type == 'brand_nav':
                vps_qs = vps_qs.order_by('home_brand_page_rank')
            elif action_type == 'category_nav':
                vps_qs = vps_qs.order_by('home_cat_page_rank')
            else:
                vps_qs = vps_qs.order_by('vendor_page_rank')

            # vps_qs = vps_qs.order_by('-ranking', '-product__modified')

        page = None
        page_obj = None
        # paging  ***************
        try:

            page = int(all_filters_dict.get('page', 1))
        except ValueError:
            page = 1

        paginator = Paginator(vps_qs, settings.PRODUCTS_PER_PAGE)
        try:
            page_obj = paginator.page(page)
            vps = page_obj.object_list
        except (InvalidPage, EmptyPage):
            page_obj = paginator.page(1)
            vps = page_obj.object_list
        #*********************************

        # vp_ids_rating=[vp.id for vp in vps_qs]

        # product ratings ***************************************
        # vendor_product_review_dict = get_product_ratings([vp.id for vp in vps_qs], vps)
        # #print vendor_product_review_dict
        # *************************************************
    else:
        page = None
        page_obj = None
        # paging  ***************
        try:

            page = int(all_filters_dict.get('page', 1))
        except ValueError:
            page = 1


        vp_ids_tmp = []


        # check vendor prod has stock ?
        if sqs:
            for s in sqs:
                if s.get('vendor_product_id') and int(s.get('vendor_product_id')[0]) in search_stock_dict:
                    vp_ids_tmp.append(int(s.get('vendor_product_id')[0]))
        # else:
        #     sqs_docs = sqs.docs
        #     for s in sqs_docs:
        #         if s.get('vendor_product_id') and s.get('vendor_product_id') in search_stock_dict:
        #             vp_ids_tmp.append(s.get('vendor_product_id'))

        vps=[]
        if vp_ids_tmp:
            vps_tmp_qs = VendorProduct.objects.filter(id__in=vp_ids_tmp)
            # paging
            paginator = Paginator(vps_tmp_qs, settings.PRODUCTS_PER_PAGE)
            try:
                page_obj = paginator.page(page)
                vps = paginator.page(page).object_list

            except (InvalidPage, EmptyPage):
                page_obj = paginator.page(1)
                vps = paginator.page(1).object_list

        vp_ids_rating=vp_ids_all

    # vps = list(vps)
    vdr_pdct_ids = [vp.id for vp in vps]
    if not search_text:
        vp_ids_rating=vdr_pdct_ids
        # vp_ids_rating=[vp.id for vp in vps]
    vendor_product_review_dict = get_product_ratings(vp_ids_rating, vps)

    prod_tax_dict = collections.defaultdict(list)
    if vps:

        p_ids = [ vp.product_id for vp in vps]

        intra_state_taxes =IntraStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')
        # inter_state_taxes =InterStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')

        for t in intra_state_taxes:
            prod_tax_dict[t.product_id].append( t.tax_class )

        for vp in vps:
            vp.set_tax_classes( prod_tax_dict.get(vp.product_id, []) )

        vp_ids=vdr_pdct_ids
        # vp_ids=[vp.id for vp in vps]

        # update cust category *****
        if cust_category:
            cust_cat_pricing_qs=CustomerCategoryPricing.objects.filter(vendor_product_id__in=vp_ids, customer_cat=cust_category)
            cust_cat_pricing_dict={}

            for pricing in cust_cat_pricing_qs:
                cust_cat_pricing_dict[pricing.vendor_product_id]=pricing.discount_percent

            for vp in vps:
                vp.set_customer_category( cust_cat_pricing_dict.get(vp.id,None) )

        # set prod on offer ******
        prod_off_ranges = ProductOffer.timeframed.all()
        prod_off_qs = ProductOfferItem.objects.select_related('vendor_product').filter(
            product_offer__in=prod_off_ranges)
        prod_off_vid = prod_off_qs.values_list("vendor_product_id", flat=True)
        for vp in vps:
            if vp.id in prod_off_vid:
                vp.set_product_on_offer(True)
                vp.set_offer_items(prod_off_qs.filter(vendor_product=vp))

    vp_ids = vdr_pdct_ids
    # vp_ids=[vp.id for vp in vps]

    # print vp_ids
    stocksummaries_dict = {}

    if vp_ids:
        # print "in"
        try:
            stocksummaries_dict = dict(ProductStockSummary.objects.filter(vendor_product_id__in=vp_ids)
                                       .values_list('vendor_product_id', 'quantity'))
        except Exception as e:
            logger.exception("error retrieving stock summary")

    products_review_qs = ProductReviewSummary.objects.filter(vendor_product_id__in=vp_ids)
    products_rating_summary = dict(products_review_qs.values_list('vendor_product_id', 'rating'))
    products_users_summary = dict(products_review_qs.values_list('vendor_product_id', 'number_of_users'))
    vps_temp = vps
    vps = []

    for vp in vps_temp:
        vps.append((vp, stocksummaries_dict.get(vp.id, 0), products_rating_summary.get(vp.id, 0),
                    products_users_summary.get(vp.id, 0)))

    return (all_filters_dict, search_cat_summary_dict, search_prod_attr_summary_dict, right_nav_summary_dict, vps,
            vendor_product_review_dict, page, paginator, page_obj, category_tuple)
