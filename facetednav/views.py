from django.http import HttpResponse
from django.template import RequestContext, loader
from django.shortcuts import render
from . import facetednav2
from .forms import FacetedNavForm
from .models import CategorySummary, ProductAttributeSummary
from catalog.models import VendorProduct
from django.core.paginator import Paginator, InvalidPage, EmptyPage
from django.conf import settings

# Create your views here.


def navsummary(request):
    summary = facetednav2.sync_summary()

    # View code here...-
    return render(request, 'facetednav/index.html', {'summary': summary})
    # return HttpResponse(summary)


def nav(request, vendor_slug='v1'):
    # vendor_slug= 'v1'

    form = FacetedNavForm(request.POST or None, vendor_slug=vendor_slug)
    if form.is_valid():
        cat_slugs = []
        attr_value_slugs = []
        attribute_slugs = []
        key_arr = []
        for key, value in form.cleaned_data.items():
            if value:
                key_arr = key.split(':', 1)
                if key_arr[0] == "cat":
                    cat_slugs.append(key_arr[1])
                else:
                    attribute_slugs.append(key_arr[0])
                    attr_value_slugs.append(key_arr[1])
        # do_something_with(form.cleaned_data)
        # return redirect("create_user_success")

        cat_summs = CategorySummary.objects.filter(vendor__slug=vendor_slug, category_slug__in=cat_slugs)

        product_ids = []
        tmp_product_ids = []
        for summ in cat_summs:
            tmp_product_ids = summ.product_ids.split(",")
            for pid in tmp_product_ids:
                if pid:
                    if not pid in product_ids:
                        product_ids.append(pid)

        # slugify attribute value as well
        prod_attrs = ProductAttributeSummary.objects.filter(vendor__slug=vendor_slug, attribute_slug__in=attribute_slugs, attribute_value_slug__in=attr_value_slugs)

        tmp_product_ids = []
        for summ in prod_attrs:
            tmp_product_ids = summ.product_ids.split(",")
            for pid in tmp_product_ids:
                if pid:
                    if not pid in product_ids:
                        product_ids.append(pid)

        vps_qs = VendorProduct.objects.prefetch_related('vendor').select_related('product')\
            .filter(vendor__slug=vendor_slug, product_id__in=product_ids, product__is_active=True, is_active=True)

        # print "page", request.POST.get('page')
        # paging  ***************
        try:

            page = int(request.POST.get('page', 1))
        except ValueError:
            page = 1

        paginator = Paginator(vps_qs, settings.PRODUCTS_PER_PAGE)
        try:
            vps = paginator.page(page).object_list
        except (InvalidPage, EmptyPage):
            vps = paginator.page(1).object_list
        #*********************************

    return render(request, "facetednav/nav.html", locals())
