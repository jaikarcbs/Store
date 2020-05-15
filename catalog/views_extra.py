import collections
# import the logging library
import logging

from django.urls import reverse

from catalog.models import ProductStockSummary, VendorProduct, IntraStateTax, ProductCategories, Vendor

# Get an instance of a logger
logger = logging.getLogger(__name__)

from django.http import HttpResponse
from haystack.query import SearchQuerySet, SQ
from django.template.loader import render_to_string
from accounts.models import UserPreferredVendor, UserProfile
from myecommshop.settings import DEFAULT_FALLBACK_CITY
from myutils.preffered_vendors import get_pref_vendors


def normalize_city(city):
    city_dict = {'Bangalore': 'Bengaluru', }

    if city in city_dict:
        return city_dict[city]
    else:
        return city


# def get_preferred_vendors(request):
#     # get preferred vendors **********************************************
#     city = None
#     # print category_slug, brand_slug
#     default_fallback_city = DEFAULT_FALLBACK_CITY
#     if 'user_pref_city' in request.session:
#         city = request.session['user_pref_city']
#     elif 'user_city_by_ipaddress' in request.session:
#         city = request.session['user_city_by_ipaddress']
#     if not city:
#         city = default_fallback_city
#         request.session['user_pref_city'] = default_fallback_city
#     if city:
#         city = normalize_city(city)
#     preferred_vendors = None
#     if request.user.is_authenticated and request.user.is_staff == False:
#         preferred_vendors_qs = UserPreferredVendor.objects.filter(
#             user_profile__user=request.user, vendor__status='approved').select_related('vendor')
#         if preferred_vendors_qs:
#             preferred_vendors = [
#                 pref_vendor.vendor for pref_vendor in preferred_vendors_qs]
#     else:
#         if city:
#             preferred_vendors = Vendor.objects.filter(
#                 locations__name__iexact=city, status='approved')
#     # *********************************************************
#     if not preferred_vendors:
#         # Currently, there are no vendors in this city. You can purchase from one of the vendors in Bangalore. We are in the process of finding best vendor for your city
#         # messages.add_message(request, messages.ERROR, 'Currently, there are no vendors in this city. You can purchase from one of the vendors in %s. We are in the process of finding best vendor for your city-%s.' % (default_fallback_city,city ))
#         city = default_fallback_city
#         request.session['user_pref_city'] = default_fallback_city
#         # user_pref_city = default_fallback_city
#         preferred_vendors = Vendor.objects.filter(
#             locations__name__iexact=default_fallback_city, status='approved')
#     if not preferred_vendors:
#         raise Http404("No Preferred Vendors found in city- %s." % city)
#     return preferred_vendors

def autocomplete(request):

    # pref_vs = get_preferred_vendors(request)
    # is_anonymous_user = False
    pref_vs = get_pref_vendors(request)
    v_slugs = []
    if pref_vs:
        v_slugs = [v.slug for v in pref_vs]

    # if request.user.is_authenticated and not request.user.is_staff and not request.user.is_superuser:
    #     v_ids = [v.id for v in pref_vs]
    # else:
    #     is_anonymous_user = True

    new_q = request.GET.get('q', '')

    # if not is_anonymous_user:
    #     sqs = SearchQuerySet().filter(product_title_auto=new_q, vendor_slug__in=v_slugs).values_list('vendor_product_id', flat=True)
    # else:
    #     sqs = SearchQuerySet().filter(product_title_auto=new_q).values_list('vendor_product_id', flat=True)

    if v_slugs:

        vps = VendorProduct.visible.get_visible_vps(request.user).filter(product__title__icontains=new_q, vendor__slug__in=v_slugs, is_active=True, product__is_active=True, product__is_base_product=False).select_related('product').select_related('vendor')

    else:
        vps = VendorProduct.visible.get_visible_vps(request.user).filter(product__title__icontains=new_q, is_active=True, product__is_active=True, product__is_base_product=False).select_related('product').select_related('vendor')

    # vps = []
    vps = vps[:200]

    # chunk_size = 200
    # cnt = chunk_size
    # chunk = vps[:cnt]
    available_vps = []

    # vp_ids = [int(vendor_product_id) for result in chunk]
    # vp_ids = chunk

    # print(vp_ids)

    # while vp_ids:
    # if not is_anonymous_user:
    #     vps = VendorProduct.objects.filter(id__in=vp_ids, vendor__id__in=v_ids, is_active=True, product__is_active=True).select_related(
    #         'vendor').select_related('product')
    # else:
    #     vps = VendorProduct.objects.filter(id__in=vp_ids, is_active=True, product__is_active=True).select_related(
    #         'vendor').select_related('product')

    base_prod_vp_dict = dict(
        [("%s-%s" % (vp.product_id, vp.vendor_id), vp.id) for vp in vps if vp.product.is_base_product])

    base_prod_ids = [vp.product_id for vp in vps if vp.product.is_base_product]
    vp_ids = [vp.id for vp in vps]

    variants = VendorProduct.visible.get_visible_vps(request.user).filter(product__base_product_id__in=base_prod_ids, product__is_active=True,
                                            is_active=True)
    base_prod_dict = collections.defaultdict(list)
    for v in variants:
        base_prod_dict["%s-%s" % (v.product.base_product_id, v.vendor_id)].append(v.id)
    variant_ids = [v.id for v in variants]
    vp_ids = vp_ids + variant_ids

    stocksummaries_dict = {}
    if vp_ids:
        try:
            stocksummaries_dict = dict(ProductStockSummary.objects.filter(
                vendor_product_id__in=vp_ids).values_list('vendor_product_id', 'quantity'))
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

    available_vps = [vp for vp in vps if stocksummaries_dict.get(vp.id, 0) > 0]

    # if available_vps:
    #     break

    # chunk = sqs[cnt + 1: cnt + chunk_size]

    # cnt += chunk_size

    # vp_ids = [int(result.vendor_product_id) for result in chunk]

    # while end till here ******8
    cat_pids = [vp.product_id for vp in available_vps]

    show_all_link = False
    if len(available_vps) > 6:
        show_all_link = True

    available_vps = available_vps[:6]

    available_p_ids = [vp.product_id for vp in available_vps]
    prod_tax_dict = collections.defaultdict(list)
    intra_state_taxes = IntraStateTax.objects.filter(product_id__in=available_p_ids).select_related('tax_class')
    for t in intra_state_taxes:
        prod_tax_dict[t.product_id].append(t.tax_class)
    for vp in available_vps:
        vp.set_tax_classes(prod_tax_dict.get(vp.product_id, []))

    prod_cats = ProductCategories.objects.filter(product_id__in=cat_pids).select_related('product').select_related(
        'category')
    cat_set = set([pc.category for pc in prod_cats])
    cats = list(cat_set)[:10]

    vps_list = []

    for vp in available_vps:
        vps_list.append({
            'product_name': vp.product.title,
            'product_url': "%s?vendor_slug=%s" % (
                reverse('catalog_product', kwargs={'product_slug': vp.product.slug, }), vp.vendor.slug),
            'product_brand': vp.product.brand,
            'product_vendor': vp.vendor,
            'product_price': vp.get_price_incl_tax(),
            'product_disc_price': vp.get_discounted_price_incl_tax(),
            'product_image': vp.product.image_thumbnail.url if vp.product.image_thumbnail else "",
        })

    rendered = render_to_string('search_autocomplete_results.html',
                                {'show_all_link': show_all_link, 'vps_list': vps_list, 'cats': cats, 'q': new_q})

    return HttpResponse(rendered)

# def autocomplete(request):
#     # pref_vs = get_preferred_vendors(request)
#     is_anonymous_user = False
#     if request.user.is_authenticated and not request.user.is_staff and not request.user.is_superuser:
#         pref_vs = get_preferred_vendors(request)
#         v_ids = [v.id for v in pref_vs]
#         v_slugs = [v.slug for v in pref_vs]
#     else:
#         is_anonymous_user = True
#     new_q = request.GET.get('q', '')
#     if not is_anonymous_user:
#         sqs = SearchQuerySet().filter(product_title_auto=new_q, vendor_slug__in=v_slugs)
#     else:
#         sqs = SearchQuerySet().filter(product_title_auto=new_q)
#     chunk_size = 100
#     cnt = chunk_size
#     chunk = sqs[:cnt]
#     available_vps = []
#     vp_ids = [int(result.vendor_product_id) for result in chunk]
#     while vp_ids:
#         if not is_anonymous_user:
#             vps = VendorProduct.objects.filter(id__in=vp_ids, vendor__id__in=v_ids, is_active=True, product__is_active=True).select_related(
#                 'vendor').select_related('product')
#         else:
#             vps = VendorProduct.objects.filter(id__in=vp_ids, is_active=True, product__is_active=True).select_related(
#                 'vendor').select_related('product')
#         base_prod_vp_dict = dict(
#             [("%s-%s" % (vp.product_id, vp.vendor_id), vp.id) for vp in vps if vp.product.is_base_product])
#         base_prod_ids = [vp.product_id for vp in vps if vp.product.is_base_product]
#         variants = VendorProduct.objects.filter(product__base_product_id__in=base_prod_ids, product__is_active=True,
#                                                 is_active=True)
#         base_prod_dict = collections.defaultdict(list)
#         for v in variants:
#             base_prod_dict["%s-%s" % (v.product.base_product_id, v.vendor_id)].append(v.id)
#         variant_ids = [v.id for v in variants]
#         vp_ids = vp_ids + variant_ids
#         stocksummaries_dict = {}
#         if vp_ids:
#             try:
#                 stocksummaries_dict = dict(ProductStockSummary.objects.filter(
#                     vendor_product_id__in=vp_ids).values_list('vendor_product_id', 'quantity'))
#             except Exception as e:
#                 logger.exception("error retrieving stock summary")
#         # base prods ****
#         for prod_id_v_id, base_vars in base_prod_dict.items():
#             # base_prod_id, vendor_id=prod_id_v_id.split('-')
#             base_prod_has_stock = False
#             for v in base_vars:
#                 st = stocksummaries_dict.get(v)
#                 if st and st > 0:
#                     base_prod_has_stock = True
#                     break
#             if base_prod_has_stock:
#                 stocksummaries_dict[base_prod_vp_dict.get(prod_id_v_id)] = 1
#             else:
#                 stocksummaries_dict[base_prod_vp_dict.get(prod_id_v_id)] = 0
#         available_vps = [vp for vp in vps if stocksummaries_dict.get(vp.id, 0) > 0]
#         if available_vps:
#             break
#         chunk = sqs[cnt + 1: cnt + chunk_size]
#         cnt += chunk_size
#         vp_ids = [int(result.vendor_product_id) for result in chunk]
#     cat_pids = [vp.product.id for vp in available_vps]
#     show_all_link = False
#     if len(available_vps) > 6:
#         show_all_link = True
#     available_vps = available_vps[:6]
#     available_p_ids = [vp.product.id for vp in available_vps]
#     prod_tax_dict = collections.defaultdict(list)
#     intra_state_taxes = IntraStateTax.objects.filter(product_id__in=available_p_ids).select_related('tax_class')
#     for t in intra_state_taxes:
#         prod_tax_dict[t.product_id].append(t.tax_class)
#     for vp in available_vps:
#         vp.set_tax_classes(prod_tax_dict.get(vp.product.id, []))
#     prod_cats = ProductCategories.objects.filter(product_id__in=cat_pids).select_related('product').select_related(
#         'category')
#     cat_set = set([pc.category for pc in prod_cats])
#     cats = list(cat_set)[:10]
#     vps_list = []
#     for vp in available_vps:
#         vps_list.append({
#             'product_name': vp.product.title,
#             'product_url': "%s?vendor_slug=%s" % (
#                 reverse('catalog_product', kwargs={'product_slug': vp.product.slug, }), vp.vendor.slug),
#             'product_brand': vp.product.brand,
#             'product_vendor': vp.vendor,
#             'product_price': vp.get_price_incl_tax(),
#             'product_disc_price': vp.get_discounted_price_incl_tax(),
#             'product_image': vp.product.image_thumbnail.url if vp.product.image_thumbnail else "",
#         })
#     rendered = render_to_string('search_autocomplete_results.html',
#                                 {'show_all_link': show_all_link, 'vps_list': vps_list, 'cats': cats, 'q': new_q})
#     return HttpResponse(rendered)
