import collections
import json
import logging
import urllib
from datetime import datetime

import requests
from django.core.serializers.json import DjangoJSONEncoder
from django.http import HttpResponseRedirect
from django.shortcuts import render, reverse, get_object_or_404
from haystack.generic_views import FacetedSearchView
from haystack.inputs import AutoQuery
from haystack.query import SearchQuerySet

from catalog.models import Vendor
from myecommshop.settings import HAYSTACK_CONNECTIONS,SOLR_ADMIN,SOLR_ADMIN_PASS
from . import forms


logger = logging.getLogger(__name__)


class MyFacetedNavSearchView(FacetedSearchView):
    """My custom search view."""

    # template_name = "search/search.html"
    form_class = forms.MyFacetedNavSearchForm

    template_name = 'search/facetednav_search.html'

    facet_fields = ['vendor', 'product_categories', 'product_attributes', ]

    def get_context_data(self, **kwargs):
        context = super(MyFacetedNavSearchView, self).get_context_data(**kwargs)

        vendors = Vendor.objects.filter(status='approved')
        context.update({'vendors': vendors, })

        return context


def get_menu(vendor2):

    menu_category = None
    menu_brand = None

    sqs = SearchQuerySet()

    if vendor2:
        sqs = sqs.narrow('vendor_exact:"%s"' % vendor2)

    # if category2:
    #     sqs = sqs.narrow('product_categories_exact:"%s"' % category2)

    # if brand2:
    #     sqs = sqs.narrow('product_manufacturer_exact:"%s"' % brand2)

    # if query:
    #     sqs = sqs.filter(content=AutoQuery(query))
    # else:
    #     sqs = sqs.all()

    # print sqs

    sqs = sqs.facet('product_categories', mincount=1).facet('product_attributes', mincount=1)

    facet_dict = sqs.facet_counts()
    # print facet_dict

    # object_list = sqs[:20]

    facet_dict_refined_items = []
    facet_dict_refined = collections.defaultdict(list)
    if facet_dict:
        for facet_key, lst in facet_dict.get('fields').items():

            if facet_key == 'product_attributes':

                for facet_value, facet_count in lst:

                    if facet_value.startswith('product_manufacturer_'):
                        facet_value = facet_value.replace('product_manufacturer_', '')
                        facet_dict_refined['product_manufacturer'].append((facet_value, facet_count,))

                    elif facet_value.startswith('product_brand_'):
                        facet_value = facet_value.replace('product_brand_', '')
                        facet_dict_refined['product_brand'].append((facet_value, facet_count,))

                    else:

                        facet_value_array = facet_value.split('_')
                        facet_dict_refined[facet_value_array[0]].append((facet_value, facet_count,))

            if facet_key == 'product_categories':
                facet_dict_refined['product_categories'].extend(lst)

        # for k, v in facet_dict_refined.items():
        #     print k, v

        facet_dict_refined_items = facet_dict_refined.items()

        menu_category = None
        menu_brand = None
        # menus = []
        if facet_dict_refined:
            cats = facet_dict_refined.get('product_categories', None)
            if cats:
                menu_category = ('product_categories', cats, vendor2)

            brands = facet_dict_refined.get('product_manufacturer', None)
            if brands:
                menu_brand = ('product_manufacturer', brands, vendor2)

    return menu_category, menu_brand


def get_search_query_set(vendor2, category2, brand2, query):
    sqs = SearchQuerySet()

    if vendor2:
        sqs = sqs.narrow('vendor_exact:"%s"' % vendor2)

    if category2:
        sqs = sqs.narrow('product_categories_exact:"%s"' % category2)

    if brand2:
        sqs = sqs.narrow('product_attributes_exact:product_manufacturer_%s' % brand2)

    if query:
        sqs = sqs.filter(content=AutoQuery(query))
    else:
        sqs = sqs.all()

    # print sqs

    sqs = sqs.facet('product_categories', mincount=1).facet('product_attributes', mincount=1)

    facet_dict = sqs.facet_counts()
    # print facet_dict

    object_list = sqs[:20]

    menu_category = None
    menu_brand = None
    facet_dict_refined_items = []
    facet_dict_refined = collections.defaultdict(list)
    if facet_dict:
        for facet_key, lst in facet_dict.get('fields').items():

            if facet_key == 'product_attributes':

                for facet_value, facet_count in lst:

                    if facet_value.startswith('product_manufacturer_'):
                        facet_value = facet_value.replace('product_manufacturer_', '')
                        facet_dict_refined['product_manufacturer'].append((facet_value, facet_count,))

                    elif facet_value.startswith('product_brand_'):
                        facet_value = facet_value.replace('product_brand_', '')
                        facet_dict_refined['product_brand'].append((facet_value, facet_count,))

                    else:

                        facet_value_array = facet_value.split('_')
                        facet_dict_refined[facet_value_array[0]].append((facet_value, facet_count,))

            if facet_key == 'product_categories':
                facet_dict_refined['product_categories'].extend(lst)

        # for k, v in facet_dict_refined.items():
        #     print k, v

        facet_dict_refined_items = facet_dict_refined.items()

        # menus = []
        if facet_dict_refined:
            cats = facet_dict_refined.get('product_categories', None)
            if cats:
                menu_category = ('product_categories', cats, vendor2)

            brands = facet_dict_refined.get('product_manufacturer', None)
            if brands:
                menu_brand = ('product_manufacturer', brands, vendor2)

    return object_list, facet_dict_refined_items, menu_category, menu_brand


def my_facetednav_search(request, vendor=None, category=None, brand=None, template_name='search/facetednav_search.html'):

    # validate vendor, category, brand *************

    vendor_obj = None
    if vendor:
        vendor = urllib.unquote_plus(vendor)
        vendor_obj = get_object_or_404(Vendor, title=vendor, status='approved')

    if category:
        category = urllib.unquote_plus(category)

    # if this is a POST request we need to process the form data
    if request.method == 'POST':
        # create a form instance and populate it with data from the request:

        nav_type = request.POST.get('nav_type', None)

        if nav_type == 'init_nav':

            form = forms.MyFacetedNavSearchForm(request.POST)

            # check whether it's valid:
            if form.is_valid():

                query = form.cleaned_data.get('q')
                vendor2 = form.cleaned_data.get('vendor')
                category2 = form.cleaned_data.get('category')
                brand2 = form.cleaned_data.get('brand')

                vendor_title = None
                if vendor2:
                    vendor_title = vendor2.title

                url_name = ""
                url = ""

                url_name = "new_facetednav_view"
                kwargs = {}

                if vendor_title:
                    url_name = "%s_vendor" % (url_name)
                    kwargs.update({'vendor': vendor_title, })
                # if category2:
                #     url_name = "%s_category" % (url_name)
                #     kwargs.update({'category': category2, })
                # if brand2:
                #     url_name = "%s_brand" % (url_name)
                #     kwargs.update({'brand': brand2, })

                url = reverse(url_name, kwargs=kwargs)
                url = "%s?q=%s" % (url, query)

                return HttpResponseRedirect(url)

                # process the data in form.cleaned_data as required
                # ...
                # redirect to a new URL:
                # return HttpResponseRedirect('/thanks/')
            else:
                pass
                # print form.errors

        elif nav_type == "apply_filter":
            form = forms.MyFacetedNavSearchForm(initial={'vendor': vendor_obj, 'category': category, 'brand': brand, 'nav_type': 'init_nav'})
            object_list, facet_dict_refined_items, menu_category, menu_brand = get_search_query_set(vendor, category, brand, query=request.GET.get('q', None))
            menu_category, menu_brand = get_menu(vendor)

            # print facet_dict_refined_items

            # print request.POST
            cats_or = []
            attrs_or = []
            for key, _ in facet_dict_refined_items:
                if key in request.POST:
                    sel_items = request.POST.getlist(key, None)
                    # print key
                    # print sel_items
                    # print request.POST[key]

                    if key.startswith('product_categories'):
                        # cats_or.extend(sel_items)
                        cats_or.extend(['"%s"' % (item) for item in sel_items])

                    elif key.startswith('product_manufacturer'):
                        # sel_items =
                        attrs_or.extend(['"product_manufacturer_%s"' % (item) for item in sel_items])
                    elif key.startswith('product_brand'):
                        # sel_items =
                        attrs_or.extend(['"product_brand_%s"' % (item) for item in sel_items])
                    else:
                        attrs_or.extend(sel_items)

            # print cats_or
            # print attrs_or

            sqs = SearchQuerySet()
            if vendor:
                sqs = sqs.narrow('vendor_exact:"%s"' % vendor)

            if category:
                sqs = sqs.narrow('product_categories_exact:"%s"' % category)

            if brand:
                sqs = sqs.narrow('product_attributes_exact:product_manufacturer_%s' % brand)

            cats_or_str = ""
            if cats_or:
                cats_or_str = ' OR '.join(cats_or)

            attrs_or_str = ""
            if attrs_or:
                attrs_or_str = ' OR '.join(attrs_or)

            # print cats_or_str
            # print attrs_or_str

            if cats_or:
                sqs = sqs.narrow('product_categories_exact: ( %s ) ' % cats_or_str)

            if attrs_or:
                sqs = sqs.narrow('product_attributes_exact: ( %s ) ' % attrs_or_str)

            query = request.GET.get('q', None)
            if query:
                sqs = sqs.filter(content=AutoQuery(query))
            else:
                sqs = sqs.all()

            object_list = sqs[:20]

            # print request.POST

    # if a GET (or any other method) we'll create a blank form
    else:
        # print vendor
        form = forms.MyFacetedNavSearchForm(initial={'vendor': vendor_obj, 'category': category, 'brand': brand, 'nav_type': 'init_nav'})
        object_list, facet_dict_refined_items, menu_category, menu_brand = get_search_query_set(vendor, category, brand, query=request.GET.get('q', None))
        menu_category, menu_brand = get_menu(vendor)

        # facet_form = forms.MyFacetForm(facets=facet_dict_refined_items)

    return render(request, template_name, locals())


def solr_index(request, template_name='search/solr_index.html'):
    is_authenticated = False
    if request.user.is_authenticated and (request.user.is_staff or request.user.is_superuser):
        is_authenticated = True
        req_data = request.GET
        data = {}
        command = "status"
        if 'command' in req_data:
            command = req_data.get('command')

        if not command:
            command = 'status'

        if command == 'status':
            data = solr_dataimport_status(request)

        if command == 'dataimport':
            data = solr_dataimport_request(request)

        data = json.dumps(data)

    return render(request, template_name, locals())


def solr_dataimport_request(request):
    now = datetime.now()
    date_time = now.strftime("%m/%d/%Y - %H:%M:%S")
    data = {}
    try:

        data = {
            "command": "full-import",
            "verbose": "false",
            "clean": "false",
            "commit": "true",
            # don't use debug, it takes more time to respond
            # "debug":"true",
            "core": "dmp_live",
            "entity": "vendor_product",
            # no need these two parameters
            # "start":0,
            # "rows":100000,
            "commitwithin": "100",  # provide in milliseconds
            "name": "dataimport"
        }

        url_dict = HAYSTACK_CONNECTIONS.get('default')
        url = url_dict.get('URL')
        request_url = '/dataimport'
        # full_url = "http://127.0.0.1:8983/solr/dmp_live/dataimport?command=full-import&commit=true&commitwithin=100"
        full_url = url + request_url

        params = {
            "_": "",
            "indent": "on",
            "wt": "json"
        }

        headers = {'content-type': "application/json"}
        # response = requests.post(full_url, data=json.dumps(data, cls=DjangoJSONEncoder), params=params, headers=headers)
        response = requests.get(full_url, params=data, headers=headers,auth=(SOLR_ADMIN,SOLR_ADMIN_PASS))
        data = json.loads(response.content)
        logger.info("SolrDataImport %s: dataimport request... \n%s" % (date_time, data))

    except Exception as e:
        logger.error("SolrError %s: dataimport request... \n%s" % (date_time, e))

    return data


def solr_dataimport_status(request):
    now = datetime.now()
    date_time = now.strftime("%m/%d/%Y - %H:%M:%S")
    data = {}
    try:

        url_dict = HAYSTACK_CONNECTIONS.get('default')
        url = url_dict.get('URL')
        request_url = '/dataimport'
        # status_url = "http://127.0.0.1:8983/solr/dmp_live/dataimport?_=&command=status&indent=on&wt=json"
        full_url = url + request_url
        status_url = full_url

        status_params = {
            "_": "",
            "indent": "on",
            "command": "status",
            "wt": "json"
        }

        headers = {'content-type': "application/json"}
        response = requests.get(status_url, params=status_params, headers=headers, auth=(SOLR_ADMIN,SOLR_ADMIN_PASS))
        data = json.loads(response.content)

        logger.info("SolrDataImport %s: status... \n%s" % (date_time, data))
    except Exception as e:
        logger.error("SolrError %s: status... \n%s" % (date_time, e))

    return data
