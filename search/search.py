import json
import logging

import pysolr
import requests
from catalog.models import (Category, Product, ProductAttribute,
                            ProductCategories, ProductReviewSummary,
                            ProductStockSummary, Vendor, VendorProduct,VendorZipCode)
from django.core.serializers.json import DjangoJSONEncoder
from django.db.models import Q
from django.shortcuts import get_object_or_404
from myecommshop import settings
from myecommshop.settings import (DEFAULT_FALLBACK_CITY, HAYSTACK_CONNECTIONS,
                                  SOLR_PASS, SOLR_USER)
from stats import stats as stats2

from .models import SearchTerm
from accounts.models import UserProfile
logger = logging.getLogger(__name__)


def normalize_city(city):
    city_dict = {'Bangalore': 'Bengaluru', }

    if city in city_dict:
        return city_dict[city]
    else:
        return city


# from myutils.preffered_vendors import get_preferred_vendors


STRIP_WORDS = ['a', 'an', 'and', 'by', 'for', 'from', 'in',
               'no', 'not', 'of', 'on', 'or', 'that', 'the', 'to', 'with']


# store the search text in the database


def store(request, q):
    # if search term is at least three chars long, store in db
    if len(q) > 2:
        term = SearchTerm()
        term.q = q
        term.ip_address = request.META.get('REMOTE_ADDR')
        term.tracking_id = stats2.tracking_id(request)
        term.user = None
        if request.user.is_authenticated:
            term.user = request.user
            term.save()


# get products matching the search text


def products3_solr(request, preferred_vendor_ids, search_text, page=1, products_per_page=1):
    # def products3_solr(request, search_text, vendor_slug):
    # assert preferred_vendor_ids
    # vendors = Vendor.objects.filter(id__in=preferred_vendor_ids, status='approved')
    # look up all vendors *************
    url_dict = HAYSTACK_CONNECTIONS.get('default')
    url = url_dict.get('URL')
    vendors = Vendor.objects.filter(status='approved')
    # vendor_filter = ' OR '.join(['"%s"' % v.title for v in vendors])
    vendor_filter = ' OR '.join(['(vendor_id:%s)' % v.id for v in vendors])
    vendor_filter = '(%s)' % (vendor_filter,)
    filter_params = "(%s AND %s AND %s AND %s)" % (vendor_filter, 'instock:true', 'visible_to_custom_cat:false',
                                                   '(product_is_active:true AND product_is_base_product:false)')

    # filter_dict = {
    #     'fl': 'vendor_product_id,vendor_id,product_id',
    #     'fq': filter_params,
    #     "mm":"2",
    #     "defType":"edismax",
    #     # "indent":"on",
    #     "qf":"product_title^1.5",
    #     "pf":"product_title",
    #     "rows": "500",
    #     # "debugQuery": "on",'http://localhost:8983/solr/dmp2/'
    # }
    # solr = pysolr.Solr(url, search_handler='/select', timeout=100)
    # results = solr.search(search_text, **filter_dict)

    params = {
        "q": search_text,
        'fl': 'vendor_product_id,vendor_id,product_id',
        'fq': filter_params,
        "defType": "edismax",
        "mm": "2",
        "qf": "product_title",
        "stopwords": "true",
        "rows": "50000",
        'indent': 'true',
        'wt': 'json',
        'omitHeader': 'true',
    }

    terms_url = '/select'
    full_url = url + terms_url

    headers = {'content-type': "application/json"}

    response = requests.get(full_url, params=params, headers=headers)

    # response = requests.get(full_url, params=params, headers=headers, auth=(SOLR_USER, SOLR_PASS))
    if response.status_code == 200:
        # print("authorised access")
        pass
    else:
        logger.error("unauthorised access")

    data = json.loads(response.content)

    if page > 1:
        params.update({'rows': products_per_page, 'start': products_per_page * (page - 1)})

    if len(data.get('response').get('docs', [])) < 1:
        if "spellcheck" in data:
            if not data.get('spellcheck').get('correctlySpelled'):
                if len(data.get('spellcheck').get('collations')) > 0 \
                        and "collationQuery" in data.get('spellcheck').get('collations')[1]:
                    search_text = data.get('spellcheck').get('collations')[1].get('collationQuery')
                    params.update({'q': search_text})

                    response = requests.get(full_url, params=params, headers=headers)
# print(response)
                    # response = requests.get(full_url, params=params, headers=headers, auth=(SOLR_USER, SOLR_PASS))
                    if response.status_code == 200:
                        # print("authorised access")
                        pass
                    else:
                        logger.error("unauthorised access")

                    data = json.loads(response.content)
                elif len(data.get('spellcheck').get('suggestions')) > 0 \
                        and "collationQuery" in data.get('spellcheck').get('suggestions')[1]:
                    search_text = data.get('spellcheck').get('collations')[1].get('suggestion')[0].get("word")
                    params.update({'q': search_text})

                    response = requests.get(full_url, params=params, headers=headers)
# print(response)
                    # response = requests.get(full_url, params=params, headers=headers, auth=(SOLR_USER, SOLR_PASS))
                    if response.status_code == 200:
                        # print("authorised access")
                        pass
                    else:
                        logger.error("unauthorised access")

                    data = json.loads(response.content)

    results = data.get('response').get('docs', [])

    # print '*********************************'
    # print "Total solr search results for '%s' : %s", (search_text, len(results))
    # print '*********************************'

    vp_ids = [int(r.get('vendor_product_id')[0]) for r in results if r.get('vendor_product_id')]
    prod_ids = [int(r.get('product_id')[0]) for r in results if r.get('product_id')]
    return results, prod_ids, vp_ids
    # print preferred_vendor_ids
    # sqs = SearchQuerySet()
    # print(type(sqs))
    # sqs = sqs.narrow('vendor_exact: ( %s )' % vendor_filter)
    # sqs = sqs.narrow('vendor_exact:"%s"' % vendor.title)
    # if category2:
    #     sqs = sqs.narrow('product_categories_exact:"%s"' % category2)
    # pref_vndr_ids = ""
    # for pref_vendor in preferred_vendor_ids:
    # if preferred_vendor_ids:
    #     pref_vndr_ids = ' or '.join([str(v_id) for v_id in preferred_vendor_ids])
    #  # = ''
    #  #    pref_vndr_ids += '%s' pref_vndr_ids
    # print(pref_vndr_ids)
    # if brand2:
    #     sqs = sqs.narrow('product_attributes_exact:product_manufacturer_%s' % brand2)
    # results[start_offset:start_offset + results_per_page]
    # sqs = sqs.filter(content=AutoQuery(search_text))
    # vp_ids = [int(r.vendor_product_id) for r in sqs]
    # prod_ids = [int(r.product_id) for r in sqs]
    # sqs = sqs.filter(content=AutoQuery(search_text)).load_all()
    # "vendor_id: pref_vndr_ids" pending
    # "q":"text:product",
    # print(results.__dict__)


# http://127.0.0.1:8983/solr/dmp2/select?fq=((vendor_id:1)%20OR%20(vendor_id:2))&indent=on&q=*:*&rows=400&wt=json
# print(results.docs)
# print(results, type(results))
# print(results.__dict__)
# http://localhost:8983/solr/dmp2/select?debugQuery=on&fq=product_is_active:true&fq=product_is_base_product:false&fq=((vendor_id:1) OR (vendor_id:2))&indent=on&q=*:*&wt=json
# print sqs
# sqs= VendorProduct.objects.filter(id__in=vp_ids)
# # for s in sqs[:20]:
#     print s.object
#     for k, v in s.__dict__.items():
#         print k, v
#     break
#     print s.__dict__
#     print s.vendor_product_id
# search_set_list = [int(r.vendor_product_id) for r in sqs[start_offset: start_offset + results_per_page]]
# # print search_set_list
# results = {}
# results['products'] = []
# products = VendorProduct.objects.filter(vendor__id__in=preferred_vendor_ids, product__is_active=True, is_active=True, id__in=search_set_list)\
#     .select_related('product').prefetch_related('vendor')
# results['products'] = products
# start_offset = (page_no - 1) * results_per_page
# results = [s.object for s in sqs[start_offset: start_offset + results_per_page]]
# return results, prod_ids, vp_ids


def products_solr(request, search_text, vendor_slug):
    url_dict = HAYSTACK_CONNECTIONS.get('default')
    url = url_dict.get('URL')
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_filter = 'vendor_id:%s' % vendor.id
    filter_params = "(%s AND %s)" % (vendor_filter, ' (product_is_active:true AND product_is_base_product:false)')

    filter_dict = {
        'fl': 'vendor_product_id,vendor_id,product_id',
        'fq': filter_params,
        "mm": "2",
        "defType": "edismax",
        # "indent":"on",
        "qf": "product_title^1.5",
        "pf": "product_title",
        "rows": "500",
    }
    # review: get from settings
    solr = pysolr.Solr(url, timeout=100)
    results = solr.search(search_text, **filter_dict)
    vp_ids = [int(r.get('vendor_product_id')) for r in results if r.get('vendor_product_id')]
    prod_ids = [int(r.get('product_id')) for r in results if r.get('product_id')]

    return results.docs, prod_ids, vp_ids
    # sqs = SearchQuerySet()
    # sqs = sqs.narrow('vendor_exact:"%s"' % vendor.title)
    # if category2:
    #     sqs = sqs.narrow('product_categories_exact:"%s"' % category2)
    # if brand2:
    #     sqs = sqs.narrow('product_attributes_exact:product_manufacturer_%s' % brand2)
    # sqs = sqs.filter(content=AutoQuery(search_text))
    # vp_ids = [int(r.vendor_product_id) for r in sqs]
    # prod_ids = [int(r.product_id) for r in sqs]
    # sqs = sqs.filter(content=AutoQuery(search_text)).load_all()
    # print sqs
    # for s in sqs:
    #     print s.vendor_product_id
    # search_set_list = [int(r.vendor_product_id) for r in sqs[start_offset: start_offset + results_per_page]]
    # # print search_set_list
    # results = {}
    # results['products'] = []
    # products = VendorProduct.objects.filter(vendor__slug=vendor_slug, product__is_active=True, is_active=True, id__in=search_set_list)\
    #     .select_related('product').prefetch_related('vendor')
    # results['products'] = products
    # start_offset = (page_no - 1) * results_per_page
    # results = [s.object for s in sqs[start_offset: start_offset + results_per_page]]
    # return results, prod_ids, vp_ids


def products(request, search_text, vendor_slug):

    words = _prepare_words(search_text)

    results = {}
    results['products'] = []

    # cat set ******************************************
    cat_q = Q()
    for word in words:
        cat_q |= Q(name__icontains=word)
    categories = Category.objects.filter(cat_q, is_active=True)

    prod_cats = ProductCategories.objects.filter(category__in=categories)

    cat_set = set()
    if prod_cats:
        prod_ids = [prod_cat.product_id for prod_cat in prod_cats]
        cat_set = set(prod_ids)

    # brand set ***********************************************
    brand_q = Q()
    for word in words:
        brand_q |= Q(value__icontains=word)

    prod_attrs = ProductAttribute.objects.filter(brand_q, attribute__slug='product_manufacturer')
    brand_set = set()
    if prod_attrs:
        prod_ids = [prod_attr.product_id for prod_attr in prod_attrs]
        brand_set = set(prod_ids)

    # prod set ************************************************

    prod_q = Q()
    for word in words:
        prod_q |= Q(title__icontains=word)

    prod_qs = Product.objects.filter(prod_q)
    prod_set = set()
    if prod_qs:
        prod_ids = [prod.id for prod in prod_qs]
        prod_set = set(prod_ids)

    # print cat_set
    # print brand_set
    # print prod_set

    # search set **************************************************
    and_search_set = prod_set

    if and_search_set:
        if brand_set:
            and_search_set &= brand_set

    else:
        and_search_set = brand_set

    if and_search_set:
        if cat_set:
            and_search_set &= cat_set
    else:
        and_search_set = cat_set

    # print and_search_set

    or_search_set = prod_set | brand_set | cat_set

    search_set_list = list(and_search_set)
    # search_set_list.extend(list(or_search_set))

    products = VendorProduct.objects.filter(vendor__slug=vendor_slug, product__is_active=True, is_active=True,
                                            product__id__in=search_set_list) \
        .select_related('product').prefetch_related('vendor')

    # print products.query
    results['products'] = products
    return results


def products2(request, search_text):

    city = None
    default_fallback_city = DEFAULT_FALLBACK_CITY
    if 'user_pref_city' in request.session:
        city = request.session['user_pref_city']
    elif 'user_city_by_ipaddress' in request.session:
        city = request.session['user_city_by_ipaddress']

    if not city:
        city = default_fallback_city
        request.session['user_pref_city'] = default_fallback_city

    if city:
        city = normalize_city(city)

    preferred_vendors = None
    words = _prepare_words(search_text)

    results = {}
    results['products'] = []

    # cat set ******************************************
    cat_q = Q()
    for word in words:
        cat_q |= Q(name__icontains=word)
    categories = Category.objects.filter(cat_q, is_active=True)

    prod_cats = ProductCategories.objects.filter(category__in=categories)

    cat_set = set()
    if prod_cats:
        prod_ids = [prod_cat.product_id for prod_cat in prod_cats]
        cat_set = set(prod_ids)

    # brand set ***********************************************
    brand_q = Q()
    for word in words:
        brand_q |= Q(value__icontains=word)

    prod_attrs = ProductAttribute.objects.filter(brand_q, attribute__slug='product_manufacturer')
    brand_set = set()
    if prod_attrs:
        prod_ids = [prod_attr.product_id for prod_attr in prod_attrs]
        brand_set = set(prod_ids)

    # prod set ************************************************

    prod_q = Q()
    for word in words:
        prod_q |= Q(title__icontains=word)

    prod_qs = Product.objects.filter(prod_q)
    prod_set = set()
    if prod_qs:
        prod_ids = [prod.id for prod in prod_qs]
        prod_set = set(prod_ids)

    # print cat_set
    # print brand_set
    # print prod_set

    # search set **************************************************
    # search set **************************************************
    and_search_set = prod_set

    if and_search_set:
        if brand_set:
            and_search_set &= brand_set

    else:
        and_search_set = brand_set

    if and_search_set:
        if cat_set:
            and_search_set &= cat_set
    else:
        and_search_set = cat_set

    # print and_search_set

    or_search_set = prod_set | brand_set | cat_set

    search_set_list = list(and_search_set)
    # search_set_list.extend(list(or_search_set))
    # print search_set

    if not request.user.is_authenticated:
        user_pref_city = None
        user_city_by_ipaddress = None
        if 'user_pref_city' in request.session and request.session['user_pref_city']:
            user_pref_city = request.session['user_pref_city']
            preferred_vendors_qs = Vendor.objects.filter(
                locations__name__iexact=user_pref_city, status='approved')

        elif 'user_city_by_ipaddress' in request.session and request.session['user_city_by_ipaddress']:
            user_city_by_ipaddress = request.session['user_city_by_ipaddress']
            preferred_vendors_qs = Vendor.objects.filter(
                locations__name__iexact=user_city_by_ipaddress, status='approved')
        else:
            pass
            # raise error saying select a city
        preferred_vendor_ids = [
            pref_vendor.id for pref_vendor in preferred_vendors_qs]
    else:
        # preferred_vendors = get_preferred_vendors(request)
        if city:
            preferred_vendors_qs = Vendor.objects.filter(
                locations__name__iexact=city, status='approved')
        # preferred_vendors_qs = UserPreferredVendor.objects.filter(user_profile__user=request.user,
        #                                                           vendor__status='approved')
        preferred_vendor_ids = [
            pref_vendor.id for pref_vendor in preferred_vendors_qs]

    products = VendorProduct.objects.select_related('product').prefetch_related(
        'vendor').filter(vendor_id__in=preferred_vendor_ids, product__is_active=True, is_active=True,
                         product__id__in=search_set_list)

    results['products'] = products
    return results


def products3(request, preferred_vendor_ids, search_text):
    words = _prepare_words(search_text)

    results = {}
    results['products'] = []

    # cat set ******************************************
    cat_q = Q()
    for word in words:
        cat_q |= Q(name__icontains=word)
    categories = Category.objects.filter(cat_q, is_active=True)

    prod_cats = ProductCategories.objects.filter(category__in=categories)

    cat_set = set()
    if prod_cats:
        prod_ids = [prod_cat.product_id for prod_cat in prod_cats]
        cat_set = set(prod_ids)

    # brand set ***********************************************
    brand_q = Q()
    for word in words:
        brand_q |= Q(value__icontains=word)

    prod_attrs = ProductAttribute.objects.filter(brand_q, attribute__slug='product_manufacturer')
    brand_set = set()
    if prod_attrs:
        prod_ids = [prod_attr.product_id for prod_attr in prod_attrs]
        brand_set = set(prod_ids)

    # prod set ************************************************

    prod_q = Q()
    for word in words:
        prod_q |= Q(title__icontains=word)

    prod_qs = Product.objects.filter(prod_q)
    prod_set = set()
    if prod_qs:
        prod_ids = [prod.id for prod in prod_qs]
        prod_set = set(prod_ids)

    # print cat_set
    # print brand_set
    # print prod_set

    # search set **************************************************
    and_search_set = prod_set

    if and_search_set:
        if brand_set:
            and_search_set &= brand_set

    else:
        and_search_set = brand_set

    if and_search_set:
        if cat_set:
            and_search_set &= cat_set
    else:
        and_search_set = cat_set

    # print and_search_set

    or_search_set = prod_set | brand_set | cat_set

    search_set_list = list(and_search_set)
    # search_set_list.extend(list(or_search_set))
    # print search_set

    products = VendorProduct.objects.select_related('product').prefetch_related(
        'vendor').filter(vendor_id__in=preferred_vendor_ids, product__is_active=True, is_active=True,
                         product__id__in=search_set_list)

    results['products'] = products

    # print results

    return results


# strip out common words, limit to 5 words


def _prepare_words(search_text):
    words = search_text.split()
    for common in STRIP_WORDS:
        if common in words:
            words.remove(common)
    return words[0:5]

def listToString(s):
    str1 = ""
    for ele in s:
        str1 += ele
    return str1

STRIP_SEARCH_WORDS = ['&','{','}','(',')']

def _1prepare_words(search_text):
    words = list(str(search_text))
    for common in STRIP_SEARCH_WORDS:
        if common in words:
            words.remove(common)
    return words[0:]

def autosuggest_suggester(q):
    splited_q=_1prepare_words(q)
    q = listToString(splited_q)
    """
    URL: 'http://127.0.0.1:8983/solr/dmp_live/suggest?suggest=true&suggest.buildOnStartup=true&
    suggest.q=mani+k+files&spellcheck.onlyMorePopular=true&suggest.count=5'
    """
    suggestions = []

    url_dict = HAYSTACK_CONNECTIONS.get('default')
    url = url_dict.get('URL')

    suggestions_url = '/suggest'
    full_url = url + suggestions_url

    filter_query = ['visible_to_custom_cat:false',
                    'product_is_active:true',
                    'vp_is_active:true',
                    'product_is_base_product:true',
                    'vendor_status:%s' % Vendor.VENDOR_STATUSES.approved,
                    'price:[1 TO *]',
                    'instock:true'
                    ]

    params = {
        'suggest.q': q,
        'suggest': 'true',
        'suggest.buildOnStartup': 'true',
        'suggest.count': 6,

        "defType": "edismax",
        "mm": "3",
        "qf": "product_title^4.3 product_categories^2.4 product_brand^1.4 text",
        "pf": "popularity",
        "boost": "true",

        'fq': filter_query,
        'wt': 'json'
    }

    headers = {'content-type': "application/json"}

    response = requests.get(full_url, params=params, headers=headers)
# print(response)
    # response = requests.get(full_url, params=params, headers=headers, auth=(SOLR_USER, SOLR_PASS))
    if response.status_code == 200:
        # print("authorised access")
        pass
    else:
        logger.error("unauthorised access")

    # print(response.text)

    data = response.json()
    # data = json.loads(response.content)
    suggest = data.get('suggest', None)

    try:
        if suggest:
            q_suggestions = []

            main_suggester = suggest.get('mainSuggester')
            blend_infix_suggester = suggest.get('BlendedInfixSuggester')
            alt_suggester = suggest.get('altSuggester')

            if main_suggester.get(q).get('suggestions'):
                q_suggestions += main_suggester.get(q).get('suggestions')
            if blend_infix_suggester.get(q).get('suggestions'):
                q_suggestions += blend_infix_suggester.get(q).get('suggestions')
            if alt_suggester.get(q).get('suggestions'):
                if len(q_suggestions) < 6:
                    q_suggestions += alt_suggester.get(q).get('suggestions')

            for s in q_suggestions:
                suggestions.append({
                    'term': s.get('term'), 'category': s.get('payload'),
                    'url': "/search/?q=" + s.get('term') + "&searchText=" + q + "&di=" + s.get('payload')
                })
    except Exception as e:
        logger.error("%s" % e)
        pass

    return suggestions


def get_user_pref_postcode(request):
    user_pref_pincode = None
    serviceable_list = []
    serviceable = []
    if 'user_pref_pincode' in request.session:
        user_pref_pincode = request.session['user_pref_pincode']
    
    if request.user.is_authenticated and not (request.user.is_staff == True or request.user.is_superuser == True):
        postcode = None
        try:
            user_profile = UserProfile.objects.get(user=request.user)
            postcode = user_profile.shipping_zip
        except UserProfile.DoesNotExist:
            pass

        postcodes_split = None
        if user_pref_pincode:
            postcodes_split = str(user_pref_pincode).split(" ")
        elif postcode:
            postcodes_split = str(postcode).split(" ")
        if postcodes_split:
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




def ck360_autosuggest_suggester(request,q,vendor_slug=None):
    splited_q=_1prepare_words(q)
    q = listToString(splited_q)
    """
    URL: 'http://127.0.0.1:8983/solr/dmp_live/suggest?suggest=true&suggest.buildOnStartup=true&
    suggest.q=mani+k+files&spellcheck.onlyMorePopular=true&suggest.count=5'
    """
    suggestions = []

    url_dict = HAYSTACK_CONNECTIONS.get('default')
    url = url_dict.get('URL')

    suggestions_url = '/suggest'
    full_url = url + suggestions_url
    # serviceable_list = get_user_pref_postcode(request)
    # if serviceable_list:
    #     # vendor_list = tuple(serviceable_list) 
    #     vendor_list = (" ".join(map(str, serviceable_list))) 
    #     filter_query = ['visible_to_custom_cat:false',
    #                 'product_is_active:true',
    #                 'vp_is_active:true',
    #                 'product_is_base_product:true',
    #                 'vendor_id:'+(vendor_list),
    #                 'price:[1 TO *]',
    #                 'instock:true'
    #                 ]
    # else:
    filter_query = ['visible_to_custom_cat:false',
                    'product_is_active:true',
                    'vp_is_active:true',
                    'product_is_base_product:true',
                    'price:[1 TO *]',
                    'instock:true'
                    ]

    if vendor_slug:
        try:
            vendors = Vendor.objects.get(slug=vendor_slug)
            # vendor_filter = ','.join(['exists(query(vendor_id:%s))' % vendors.id])
            # filter_query.append("(%s)" % vendor_filter)
            filter_query.append("vendor_id:%s" % vendors.id)
        except:
                    # 'vendor_status:%s' % Vendor.VENDOR_STATUSES.approved,
            pass
    

    
    params = {
        'suggest.q': q,
        'suggest': 'true',
        "spellcheck.collate":'true',
        "spellcheck.collateExtendedResults":'false',
        'suggest.buildOnStartup': 'true',
        'suggest.count': 6,

        "defType": "edismax",
        "mm": "3",
        "qf": "product_title^4.3 product_categories^2.4 product_brand^1.4 text",
        "pf": "popularity",
        "boost": "true",

        'fq': filter_query,
        'wt': 'json'
    }
    if vendor_slug:
        try:
            vendors = Vendor.objects.get(slug=vendor_slug)
            params.update({
            'suggest.cfq':"true"
            })
            # vendor_filter = ','.join(['exists(query(vendor_id:%s))' % vendors.id])
            # filter_query.append("(%s)" % vendor_filter)
            # filter_query.append("vendor_id:%s" % vendors.id)
        except:
                    # 'vendor_status:%s' % Vendor.VENDOR_STATUSES.approved,
            pass
    
    print(params,'params')

    headers = {'content-type': "application/json"}

    response = requests.get(full_url, params=params, headers=headers)
# print(response)
    # response = requests.get(full_url, params=params, headers=headers, auth=(SOLR_USER, SOLR_PASS))
    if response.status_code == 200:
        # print("authorised access")
        pass
    else:
        logger.error("unauthorised access")

    # print(response.text)

    data = response.json()
    # data = json.loads(response.content)
    suggest = data.get('suggest', None)

    try:
        if suggest:
            q_suggestions = []

            main_suggester = suggest.get('mainSuggester')
            blend_infix_suggester = suggest.get('BlendedInfixSuggester')
            alt_suggester = suggest.get('altSuggester')

            if main_suggester.get(q).get('suggestions'):
                q_suggestions += main_suggester.get(q).get('suggestions')
            if blend_infix_suggester.get(q).get('suggestions'):
                q_suggestions += blend_infix_suggester.get(q).get('suggestions')
            if alt_suggester.get(q).get('suggestions'):
                if len(q_suggestions) < 6:
                    q_suggestions += alt_suggester.get(q).get('suggestions')

            for s in q_suggestions:
                suggestions.append({
                    'term': s.get('term'), 'category': s.get('payload'),
                    'url': "/search/?q=" + s.get('term') + "&searchText=" + q + "&di=" + s.get('payload')
                })
    except Exception as e:
        logger.error("%s" % e)
        pass

    return suggestions



def autosuggest_terms(q):
    """
    URL : 'http://localhost:8983/solr/dmp_live/terms?terms=true&terms.fl=product_title&terms.regex=pri.*
    &terms.regex.flag=case_insensitive'
    """

    terms = []

    url_dict = HAYSTACK_CONNECTIONS.get('default')
    url = url_dict.get('URL')

    terms_url = '/terms'
    full_url = url + terms_url

    field = 'product_title'

    params = {
        'terms': 'true',
        'terms.fl': field,
        'terms.limit': 10,
        'terms.regex': str('.*' + q + '.*').replace(' ', '.*'),
        'terms.regx.flag': 'case_insensitive',
        'terms.raw': 'true',
        'terms.sort': 'count',  # index
        'omitHeader': 'true',
        'indent': 'true',
        'wt': 'json',
        # 'q': q,
        # 'terms.prefix': q,
        # 'terms.list': '',
        # 'terms.ttf': 'true',
        # 'terms.mincount': 1,
        # 'terms.maxcount': 100,
        # 'terms.stats': 'true',
        # 'terms.lower': q,
        # 'terms.lower.incl': 'true',
        # 'terms.upper': q,
        # 'terms.upper.incl': 'true',
    }

    headers = {'content-type': "application/json"}
    response = requests.get(full_url, params=params, headers=headers)
# print(response)
    # response = requests.get(full_url, params=params, headers=headers, auth=(SOLR_USER, SOLR_PASS))
    if response.status_code == 200:
        # print("authorised access")
        pass
    else:
        logger.error("unauthorised access")

    data = response.json()
    # data = json.loads(response.content)
    resp_terms = data.get('terms', None)

    try:
        if resp_terms:
            if field in resp_terms:
                q_terms = resp_terms.get(field)

                for t in q_terms:
                    if not str(t).isdigit():
                        terms.append({
                            'term': t, 'category': '', 'url': "/search/?q=" + t + "&searchText=" + q
                        })
    except Exception as e:
        logger.error("%s" % e)
        pass

    return terms


def add_document_solr(vendor_products, multiple=False):
    """
    URL : http://127.0.0.1:8983/solr/dmp_live/update?_=&commitWithin=100&overwrite=true&wt=json
    :param : {
            "_":""
            "commitWithin":100
            "overwrite":"true"
            "wt":"json"
            }

    :return: response
    """

    if vendor_products:
        try:
            data = []
            if multiple:
                for vendor_product in vendor_products:
                    data.append(build_dict_for_solr_add_doc(vendor_product))
            else:
                data.append(build_dict_for_solr_add_doc(vendor_products))

            url_dict = HAYSTACK_CONNECTIONS.get('default')
            url = url_dict.get('URL')

            request_url = '/update'
            full_url = url + request_url

            params = {
                "_": "",
                "commitWithin": 100,
                "overwrite": "true",
                "version": "true",
                # Takes time to respond
                # "commit": "true",
                "wt": "json"
            }

            headers = {'content-type': "application/json"}

            response = requests.post(full_url, data=json.dumps(data, cls=DjangoJSONEncoder), params=params,
                                     headers=headers)

            data = json.loads(response.content)
        except Exception as e:
            logger.error("Solr add doc api error\n%s" % e)


def update_document_solr(vendor_products, multiple=False):
    """
    URL : http://127.0.0.1:8983/solr/dmp_live/update?_=&commitWithin=100&overwrite=true&wt=json
    :param : {
            "_":""
            "commitWithin":100
            "overwrite":"true"
            "wt":"json"
            }

    data : [{
        "id":"catalog.vendorproduct.18215",
        "instock":{"set":true},
        "popularity":{"inc":20}
        }]

    Automic Update
    --------------
    set, add, add-distinct, remove, removeregex, inc

    :return: response
    """

    if vendor_products:
        try:
            data = []
            if multiple:
                for vendor_product in vendor_products:
                    data.append(build_dict_for_solr_update_doc(vendor_product))
            else:
                data.append(build_dict_for_solr_update_doc(vendor_products))

            url_dict = HAYSTACK_CONNECTIONS.get('default')
            url = url_dict.get('URL')

            request_url = '/update'
            full_url = url + request_url

            params = {
                "_": "",
                "commitWithin": 100,
                "overwrite": "true",
                "version": "true",
                "wt": "json"
            }

            headers = {'content-type': "application/json"}

            response = requests.post(full_url, data=json.dumps(data, cls=DjangoJSONEncoder), params=params,
                                     headers=headers)

            data = json.loads(response.content)

        except Exception as e:
            logger.error("Solr update doc api error\n%s" % e)


def build_dict_for_solr_add_doc(vendor_product):
    """
    :param vendor_product:

    data = [
        {
            "id": "catalog.vendorproduct.%s" % vendor_product.id,
            "django_ct": "catalog.vendorproduct",
            "django_id": vendor_product.id,
            "product_id": vendor_product.product_id,
            "vendor_product_id": vendor_product.id,
            "text": vendor_product.product.title,
            "product_title": vendor_product.product.title,
            "product_title_auto": vendor_product.product.title,
            "product_slug": vendor_product.product.slug,
            "product_created": vendor_product.product.created,
            "product_modified": vendor_product.product.modified,
            "vp_product_created": vendor_product.created,
            "vp_product_modified": vendor_product.modified,
            "vendor_id": vendor_product.vendor_id,
            "vendor": vendor_product.vendor.title,
            "vendor_exact": vendor_product.vendor.title,
            "vendor_slug": vendor_product.vendor.slug,
            "vendor_status": vendor_product.vendor.status,
            "product_description": vendor_product.product.description,
            "product_detail_description": vendor_product.product.detail_description,
            "product_meta_keywords": vendor_product.product.meta_keywords,
            "product_meta_description": vendor_product.product.meta_description,
            "instock": True,
            "weight_in_grams": vendor_product.product.weight_in_grams,
            "product_sku": vendor_product.product.sku,
            "sku": vendor_product.sku,
            "product_hsn_code": vendor_product.product.hsn_code.title,
            "price": vendor_product.price_incl_tax,
            "price_exact": vendor_product.price_incl_tax,
            "price_incl_tax": vendor_product.price_incl_tax,
            "price_excl_tax": vendor_product.price_excl_tax,
            "discount_percent": "{0:.2}".format(vendor_product.discount_percent),
            "discount_percent_exact": "{0:.2}".format(vendor_product.discount_percent),
            "product_is_active": vendor_product.product.is_active,
            "vp_is_active": vendor_product.is_active,
            "product_is_base_product": vendor_product.product.is_base_product,
            "product_is_a_product_variant": vendor_product.product.is_a_product_variant,
            "ranking": vendor_product.ranking,
            "popularity": 0,
            "vp_rating": 0.0,
            "vp_number_of_users": 0,
            "product_brand_id": vendor_product.product.brand_info_id,
            "product_brand": vendor_product.product.brand_info.title,
            "product_brand_exact": vendor_product.product.brand_info.title,
            "product_manufacturer": vendor_product.product.manufacturer,
            "product_categories_ids": [],
            "product_categories": [],
            "product_categories_exact": [],
            "product_attributes": [],
            "product_attributes_exact": [],
            "home_cat_page_rank": vendor_product.home_cat_page_rank,
            "home_brand_page_rank": vendor_product.home_brand_page_rank,
            "brand_page_rank": vendor_product.brand_page_rank,
            "cat_page_rank": vendor_product.cat_page_rank,
            "vendor_page_rank": vendor_product.vendor_page_rank,
            "is_bestseller": vendor_product.product.is_bestseller,
            "is_featured": vendor_product.product.is_featured,
            "cod_not_applicable": vendor_product.product.cod_not_applicable,
            "visible_to_custom_cat": vendor_product.visible_to_custom_cat,
            "url": vendor_product.get_absolute_url(),
            "image": "",
            "image2": "",
            "image3": "",
            "image4": "",
            "image_thumbnail": "",
            "image_thumbnail2": "",
            "image_thumbnail3": "",
            "image_thumbnail4": "",
            "image_caption": "",
            "product_technical_sheet_filepath": "",
            "product_brochure_url": "",
            "product_directions_for_use_url": ""
        }
    ]

    :return data:
    """

    data = {}
    if vendor_product:
        try:
            data = {
                "id": "catalog.vendorproduct.%s" % vendor_product.id,
                "django_ct": "catalog.vendorproduct",
                "django_id": vendor_product.id,
                "product_id": vendor_product.product_id,
                "vendor_product_id": vendor_product.id,
                "text": vendor_product.product.title,
                "product_title": vendor_product.product.title,
                "product_title_auto": vendor_product.product.title,
                "product_slug": vendor_product.product.slug,
                "product_created": vendor_product.product.created,
                "product_modified": vendor_product.product.modified,
                "vp_product_created": vendor_product.created,
                "vp_product_modified": vendor_product.modified,
                "vendor_id": vendor_product.vendor_id,
                "vendor": vendor_product.vendor.title,
                "vendor_exact": vendor_product.vendor.title,
                "vendor_slug": vendor_product.vendor.slug,
                "vendor_status": vendor_product.vendor.status,
                "product_description": vendor_product.product.description,
                "product_detail_description": vendor_product.product.detail_description,
                "product_meta_keywords": vendor_product.product.meta_keywords,
                "product_meta_description": vendor_product.product.meta_description,
                "instock": True,
                "weight_in_grams": vendor_product.product.weight_in_grams,
                "product_sku": vendor_product.product.sku,
                "sku": vendor_product.sku,
                "product_hsn_code": "",
                "price": vendor_product.price_incl_tax,
                "price_exact": vendor_product.price_incl_tax,
                "price_incl_tax": vendor_product.price_incl_tax,
                "price_excl_tax": vendor_product.price_excl_tax,
                "discount_percent": "{0:.2}".format(vendor_product.discount_percent),
                "discount_percent_exact": "{0:.2}".format(vendor_product.discount_percent),
                "product_is_active": vendor_product.product.is_active,
                "vp_is_active": vendor_product.is_active,
                "product_is_base_product": vendor_product.product.is_base_product,
                "product_is_a_product_variant": vendor_product.product.is_a_product_variant,
                "ranking": vendor_product.ranking,

                # this we need achieve in solr itself by implementing code and configuration
                "popularity": 0.0,

                "vp_rating": 0.0,
                "vp_number_of_users": 0,
                "product_brand_id": vendor_product.product.brand_info_id,
                "product_brand": "",
                "product_brand_exact": "",
                "product_manufacturer": vendor_product.product.manufacturer,
                "product_categories_ids": [],
                "product_categories": [],
                "product_categories_exact": [],
                "product_attributes": [],
                "product_attributes_exact": [],
                "home_cat_page_rank": vendor_product.home_cat_page_rank,
                "home_brand_page_rank": vendor_product.home_brand_page_rank,
                "brand_page_rank": vendor_product.brand_page_rank,
                "cat_page_rank": vendor_product.cat_page_rank,
                "vendor_page_rank": vendor_product.vendor_page_rank,
                "is_bestseller": vendor_product.product.is_bestseller,
                "is_featured": vendor_product.product.is_featured,
                "cod_not_applicable": vendor_product.product.cod_not_applicable,
                "visible_to_custom_cat": vendor_product.visible_to_custom_cat,
                "url": vendor_product.get_absolute_url(),
                "image": "",
                "image2": "",
                "image3": "",
                "image4": "",
                "image_thumbnail": "",
                "image_thumbnail2": "",
                "image_thumbnail3": "",
                "image_thumbnail4": "",
                "image_caption": "",
                "product_technical_sheet_filepath": "",
                "product_brochure_url": "",
                "product_directions_for_use_url": ""
            }

            prod_attribs = []
            prod_cats = []
            prod_cats_id = []

            for a in ProductAttribute.objects.all().filter(product_id=vendor_product.product_id):
                prod_attribs.append(a.value)

            cats = vendor_product.product.categories.all()
            if cats:
                prod_cats.append(cats.first().name)
                prod_cats_id.append(cats.first().id)

            data.update({"product_categories": prod_cats, "product_categories_exact": prod_cats,
                         "product_categories_ids": prod_cats_id, "product_attributes": prod_attribs,
                         "product_attributes_exact": prod_attribs})

            ss = ProductStockSummary.objects.filter(vendor_product_id=vendor_product.id)
            if ss:
                if ss.first().quantity < 1:
                    data.update({"instock": False})
            else:
                data.update({"instock": False})

            review_summary = ProductReviewSummary.objects.filter(vendor_product_id=vendor_product.id)
            if review_summary:
                if review_summary.count() > 0:
                    data['vp_rating'] = review_summary.first().rating
                    data['vp_number_of_users'] = review_summary.first().number_of_users

            product = vendor_product.product
            if product.hsn_code:
                data.update({"product_hsn_code": product.hsn_code.title})
            if product.brand_info:
                data.update({"product_brand": product.brand_info.title})
                data.update({"product_brand_exact": product.brand_info.title})
            if product.image:
                data.update({"image": '%s' % product.image})
            if product.image2:
                data.update({"image2": '%s' % product.image2})
            if product.image3:
                data.update({"image3": '%s' % product.image3})
            if product.image4:
                data.update({"image4": '%s' % product.image4})
            if product.image_thumbnail:
                data.update({"image_thumbnail": '%s' % product.image_thumbnail})
            if product.image_thumbnail2:
                data.update({"image_thumbnail2": '%s' % product.image_thumbnail2})
            if product.image_thumbnail3:
                data.update({"image_thumbnail3": '%s' % product.image_thumbnail3})
            if product.image_thumbnail4:
                data.update({"image_thumbnail4": '%s' % product.image_thumbnail4})
            if product.image_caption:
                data.update({"image_caption": product.image_caption})
            if product.technical_sheet_filepath:
                data.update({"product_technical_sheet_filepath": product.technical_sheet_filepath})
            if product.brochure_url:
                data.update({"product_brochure_url": product.brochure_url})
            if product.directions_for_use_url:
                data.update({"product_directions_for_use_url": product.directions_for_use_url})

            text = data.get("text")
            text += "\n" + data.get("vendor") + "\n" + data.get("product_manufacturer") + "\n" + \
                    data.get("product_brand") + "\n" + data.get("product_description") + "\n" + \
                    data.get("product_detail_description") + "\n" + data.get("product_meta_keywords") + "\n" + \
                    data.get("product_meta_description") + "\n" + "".join(data.get("product_categories")) + "\n" + \
                    "".join(data.get("product_attributes")) + "\n" + data.get("product_sku") + "\n" + \
                    data.get("product_hsn_code")

            data.update({"text": text})

        except Exception as e:
            logger.error("Solr doc build for add dict error\n%s" % e)

    return data


def build_dict_for_solr_update_doc(vendor_product):
    """
    :param vendor_product:

    field_list = [
            # this is uniq primary key you should pass without using automic update operation
            # "id",
            "django_ct",
            "django_id",
            "product_id",
            "vendor_product_id",
            "text",
            "product_title",
            "product_title_auto",
            "product_slug",
            "product_created",
            "product_modified",
            "vp_product_created",
            "vp_product_modified",
            "vendor_id",
            "vendor",
            "vendor_exact",
            "vendor_slug",
            "product_description",
            "product_detail_description",
            "product_meta_keywords",
            "product_meta_description",
            "instock",
            "weight_in_grams",
            "product_sku",
            "sku",
            "product_hsn_code",
            "price",
            "price_exact",
            "price_incl_tax",
            "price_excl_tax",
            "discount_percent",
            "discount_percent_exact",
            "product_is_active",
            "vp_is_active",
            "product_is_base_product",
            "product_is_a_product_variant",
            "ranking",
            "popularity",
            "vp_rating",
            "vp_number_of_users",
            "product_brand_id",
            "product_brand",
            "product_brand_exact",
            "product_manufacturer",
            "product_categories_ids",
            "product_categories",
            "product_categories_exact",
            "product_attributes",
            "product_attributes_exact",
            "home_cat_page_rank",
            "home_brand_page_rank",
            "brand_page_rank",
            "cat_page_rank",
            "vendor_page_rank",
            "is_bestseller",
            "is_featured",
            "cod_not_applicable",
            "visible_to_custom_cat",
            "url",
            "image",
            "image2",
            "image3",
            "image4",
            "image_thumbnail",
            "image_thumbnail2",
            "image_thumbnail3",
            "image_thumbnail4",
            "image_caption",
            "product_technical_sheet_filepath",
            "product_brochure_url",
            "product_directions_for_use_url",
    ]

    Automic Update
    --------------
    set, add, add-distinct, remove, removeregex, inc

    :return update_dict:
    """

    data = []

    if vendor_product:
        try:
            data_dict = build_dict_for_solr_add_doc(vendor_product)

            field_list = [
                # this is uniq primary key you should pass without using automic update operation
                # "id",

                # these fields cannot change by default so no need to pass
                # "django_ct",
                # "django_id",
                # "product_id",
                # "vendor_product_id",
                "text",
                "product_title",
                "product_title_auto",
                # "product_slug",
                # "product_created",
                "product_modified",
                # "vp_product_created",
                "vp_product_modified",
                # "vendor_id",
                "vendor",
                "vendor_exact",
                # "vendor_slug",
                "vendor_status",
                "product_description",
                "product_detail_description",
                "product_meta_keywords",
                "product_meta_description",
                "instock",
                "weight_in_grams",
                "product_sku",
                "sku",
                "product_hsn_code",
                "price",
                "price_exact",
                "price_incl_tax",
                "price_excl_tax",
                "discount_percent",
                "discount_percent_exact",
                "product_is_active",
                "vp_is_active",
                "product_is_base_product",
                "product_is_a_product_variant",
                "ranking",
                # "popularity",
                "vp_rating",
                "vp_number_of_users",
                "product_brand_id",
                "product_brand",
                "product_brand_exact",
                "product_manufacturer",
                "product_categories_ids",
                "product_categories",
                "product_categories_exact",
                "product_attributes",
                "product_attributes_exact",
                "home_cat_page_rank",
                "home_brand_page_rank",
                "brand_page_rank",
                "cat_page_rank",
                "vendor_page_rank",
                "is_bestseller",
                "is_featured",
                "cod_not_applicable",
                "visible_to_custom_cat",
                "url",
                "image",
                "image2",
                "image3",
                "image4",
                "image_thumbnail",
                "image_thumbnail2",
                "image_thumbnail3",
                "image_thumbnail4",
                "image_caption",
                "product_technical_sheet_filepath",
                "product_brochure_url",
                "product_directions_for_use_url",
            ]

            data = {
                "id": data_dict.get("id"),
            }

            for field in field_list:
                if field in data_dict:
                    data[field] = {"set": data_dict.get(field)}
        except Exception as e:
            logger.error("Solr build update dict error\n%s" % e)

    return data


def delete_document_solr(vendor_products, multiple=False):
    """
    URL : http://127.0.0.1:8983/solr/dmp_live/update?_=&commitWithin=100&overwrite=true&wt=json
    method: POST
    :param : {
            "_":""
            "commitWithin":100
            "overwrite":"true"
            "wt":"json"
            }
    data = {
            "delete": {
                "id": "catalog.vendorproduct.%s" % vendor_product.id
            }
        }
    :return: response
    """

    if vendor_products:
        if not multiple:
            vendor_products = [vendor_products, ]
        for vendor_product in vendor_products:
            try:
                data = {
                    "delete": {
                        "id": "catalog.vendorproduct.%s" % vendor_product.id
                    }
                }

                url_dict = HAYSTACK_CONNECTIONS.get('default')
                url = url_dict.get('URL')

                request_url = '/update'
                full_url = url + request_url

                params = {
                    "_": "",
                    "commitWithin": 100,
                    "overwrite": "true",
                    "version": "true",
                    # takes time to respond
                    # "commit": "true",
                    "wt": "json"
                }

                headers = {'content-type': "application/json"}

                response = requests.post(full_url, data=json.dumps(data, cls=DjangoJSONEncoder), params=params,
                                         headers=headers)

                data = json.loads(response.content)
            except Exception as e:
                logger.error("Solr delete doc api error\n%s" % e)


def get_document_solr(vp_id=None, vp_ids=None):
    """
    URL : http://127.0.0.1:8983/solr/dmp_live/get?wt=json&id=catalog.vendorproduct.18215
    method: GET
    :param : {
        "wt": "json",
        "id": "catalog.vendorproduct.18215",
        "ids": "catalog.vendorproduct.18215, catalog.vendorproduct.2000"
    }
    :return: response
    """
    if vp_ids is None:
        vp_ids = []
    data = {}

    if vp_id or vp_ids:
        try:
            url_dict = HAYSTACK_CONNECTIONS.get('default')
            url = url_dict.get('URL')

            request_url = '/get'
            full_url = url + request_url

            params = {
                "wt": "json",
            }

            if vp_id:
                vp_id = "catalog.vendorproduct.%s" % vp_id
                params.update({"id": vp_id})

            if vp_ids:
                ids_list = ""
                for id in vp_ids:
                    if ids_list == "":
                        ids_list = "catalog.vendorproduct.%s" % id
                    else:
                        ids_list += ", catalog.vendorproduct.%s" % id
                params.update({"ids": ids_list})

            headers = {'content-type': "application/json"}

            response = requests.get(full_url, params=params, headers=headers)
# print(response)
            # response = requests.get(full_url, params=params, headers=headers, auth=(SOLR_USER, SOLR_PASS))
            if response.status_code == 200:
                # print("authorised access")
                pass
            else:
                logger.error("unauthorised access")

            data = json.loads(response.content)
        except Exception as e:
            logger.error("Solr delete doc api error\n%s" % e)

    return data


def solr_default_params(for_api=None):
    filter_query = ["(%s AND %s AND %s AND %s AND %s)" % ('visible_to_custom_cat:false', 'product_is_active:true',
                                                          'vp_is_active:true', 'product_is_base_product:false',
                                                          'vendor_status:%s' % Vendor.VENDOR_STATUSES.approved)]
    # if need changes for params update dict after getting default dict
    if for_api:
        rows=100000
    else:
        rows=settings.PRODUCTS_PER_PAGE
    params = {
        "q": "*:*",
        # must specify required fields only to improve performance
        "fl": "product_title, product_slug, product_id, vendor_product_id, vendor_slug, vendor, vendor_id, instock, "
              "price, product_categories, price_excl_tax, discount_percent, vp_rating, vp_number_of_users, "
              "is_bestseller, cod_not_applicable, url, image, image_thumbnail, image_caption, sku, product_categories, "
              "product_brand, product_is_base_product, score",
        'fq': filter_query,
        "stopwords": "true",
        "start": 0,
        "rows": rows,
        'indent': 'true',
        'wt': 'json',
        'omitHeader': 'true'
    }
    return params


def solr_query_parms_build(q, **kwargs):
    page = kwargs.get('page')
    products_per_page = kwargs.get('products_per_page')
    query_dept = kwargs.get("query_dept", None)
    categories = kwargs.get("categories", None)
    brands = kwargs.get("brands", None)
    vendors = kwargs.get("vendors", None)
    instock = kwargs.get('instock', None)
    sort = kwargs.get('sort', None)
    rating = kwargs.get('rating', None)
    arrival = kwargs.get('arrival', None)
    min_price = kwargs.get('min-price', None)
    max_price = kwargs.get('max-price', None)
    discount = kwargs.get('discount', None)
    for_api = kwargs.get('for_api', None)
    if for_api:
        params = solr_default_params(for_api)
    else:
        params = solr_default_params(for_api)
        
    params.update({
        "q": q,
        "defType": "edismax",
        "mm": "3",
        "qf": "product_title^4.3 product_categories^2.4 product_brand^1.4 text",
        "pf": "popularity",
        # "bq": "vp_product_created:[NOW/DAY-1YEAR TO NOW/DAY]",
        # "bf": "recip(rord(date),1,1000,1000)",
        "boost": "true",

        "stats": "true",
        "stats.field": ['price', 'discount_percent'],
        "facet": "on",
        "facet.field": ["product_categories_ids", "product_brand_id", "vendor_id"],
        "facet.mincount": 1,
    })

    if settings.ECOMM_COUNTRY =="UK":
        params.update({"qf": "product_title^4.3 product_categories^2.4 product_brand^1.4",})
    
    filter_query = params.get('fq')
# print(filter_query)

    if instock and instock == 'true':
        filter_query.append("instock:true")

    if min_price and max_price and min_price != "" and max_price != "":
        filter_query.append("price:[%s TO %s]" % (min_price, max_price))
    else:
        filter_query.append("price:[1 TO *]")

    if discount and discount != "":
        filter_query.append(discount)

    if query_dept and query_dept != "":
        # filter_query += " AND (product_categories:%s)" % query_dept
        params.update({'q': q + " AND " + "product_categories:%s" % query_dept})

    if categories and len(categories) > 0:
        categories_filter = ','.join(['exists(query(product_categories_ids:%s))' % c for c in categories])
        filter_query.append("(%s)" % categories_filter)

    if brands and len(brands) > 0:
        if settings.ECOMM_COUNTRY == "UK":
            brands_filter = ','.join(['exists(query(product_brand_id:%s))' % b for b in brands])
        else:
            brands_filter = ','.join(['exists(query(product_brand:%s))' % b for b in brands])
        filter_query.append("(%s)" % brands_filter)

    if vendors and len(vendors) > 0:
        vendor_filter = ','.join(['exists(query(vendor_id:%s))' % v for v in vendors])
        filter_query.append("(%s)" % vendor_filter)

    if rating and rating != "":
        filter_query.append(rating)

    if arrival and arrival != "":
        filter_query.append(arrival)

    if sort and len(sort) > 0:
        sort_q = ', '.join(sort)
        params.update({'sort': sort_q})

    params.update({'fq': filter_query})
    if int(page) > 1:
        params.update({'start': products_per_page * (int(page) - 1)})
# print("params",params)

    return params


def solr_get_request(full_url, params):
    data = {}
    try:
        headers = {'content-type': "application/json"}
        response = requests.get(full_url, params=params, headers=headers)

        # print("solr get req----",response.text)
        # print("solr get req----",response.json())



        # response = requests.get(full_url, params=params, headers=headers, auth=(SOLR_USER, SOLR_PASS))
        if response.status_code == 200:
            # print("authorised access")
            pass
        else:
            logger.error("unauthorised access")
        # data = json.loads(response.content)
        data = response.json()

# print("resp content", response)

        if 'error' in data:
            logger.error("******* get_products_solr *********\n %s \n********* end error *********" % data)
            data.update({
                "response": {
                    "numFound": 0,
                    "start": 0,
                    "docs": []
                }
            })

        elif not data:
            data = {
                "response": {
                    "numFound": 0,
                    "start": 0,
                    "docs": []
                }
            }

    except Exception as e:
        logger.error("******* get_products_solr *********\n %s \n********* end error *********" % data)
        data = {
                "response": {
                    "numFound": 0,
                    "start": 0,
                    "docs": []
                }
            }

    return data


def get_products_solr(q, **kwargs):
    url_dict = HAYSTACK_CONNECTIONS.get('default')
    url = url_dict.get('URL')
    path_url = '/select'
    full_url = url + path_url

    if not q or q == '':
        q = '*:*'

    params = solr_query_parms_build(q, **kwargs)

    data = solr_get_request(full_url, params)
# print(params,data)

    # TODO if brand or category matches the q need to search in particular brand or category
    try:
        response = data.get('response')
        num_found = response.get('numFound')
        spellcheck = data.get('spellcheck')

        if num_found < 1:
            if spellcheck:
                if not spellcheck.get('correctlySpelled'):
                    if len(spellcheck.get('collations')) > 0 \
                            and "collationQuery" in spellcheck.get('collations')[1]:
                        q = spellcheck.get('collations')[1].get('collationQuery')
                        params.update({'q': q})

                        data = solr_get_request(full_url, params)

                    elif len(spellcheck.get('suggestions')) > 0 \
                            and "collationQuery" in spellcheck.get('suggestions')[1]:
                        q = spellcheck.get('collations')[1].get('suggestion')[0].get("word")
                        params.update({'q': q})

                        data = solr_get_request(full_url, params)

    except Exception as e:
        logger.error("******* get_products_solr *********\n %s \n********* end error *********" % e)

    return data


def get_more_like_this_products_solr(q, **kwargs):
    url_dict = HAYSTACK_CONNECTIONS.get('default')
    url = url_dict.get('URL')
    path_url = '/mlt'
    full_url = url + path_url

    category = kwargs.get('category', None)
    mlt_field_list = kwargs.get('mlt_field_list', None)
    exclude_product_fq = kwargs.get('exclude_product_fq', None)
    for_api =None
    params = solr_default_params(for_api)
    filter_query = params.get('fq')

    filter_query.append("instock:true")

    if not mlt_field_list or mlt_field_list == '':
        mlt_field_list = 'product_title,product_categories,price,score'

    if category and category != '':
        filter_query.append(category)

    if exclude_product_fq and exclude_product_fq != '':
        filter_query.append(exclude_product_fq)

    params.update({
        'q': q,
        'mlt': 'true',
        "mlt.fl": mlt_field_list,
        'fq': filter_query,
        'mlt.qf': filter_query,

        'sort': 'score asc, ranking asc, id asc',

        'mlt.mindf': 1,
        'mlt.mintf': 0,
        'mlt.count': 100,
        'rows': 100,
        'spellcheck': 'off',
        # 'mlt.match.include':'true'
        'mlt.boost': 'true',

        "defType": "edismax",
        "mm": "3",
        "qf": "product_title^3.3 product_categories^0.6",
        "pf": "popularity",
        'boost': 2.0,
    })

    data = solr_get_request(full_url, params)

    return data
