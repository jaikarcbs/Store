import collections
import datetime
import logging

import phonenumbers
import unicodecsv as csv
from django.contrib import messages
from django.contrib.auth.models import Group, Permission
from django.core.exceptions import ObjectDoesNotExist
from django.http import Http404
from django.http import HttpResponse
from django.shortcuts import render
from phonenumbers import NumberParseException

from catalog.models import Country, StateProvince, VendorProduct, Vendor, ProductStockSummary
# import csv
from catalog.models import Product, VendorAdminUser, ProductCategories, IntraStateTax, InterStateTax
from checkout.models import InvoiceLineItem, OrderItem
from myecommshop.settings import ROBOTS_TXT_PATH, SITEMAP_XML_PATH
from .forms import ImportCategoriesForm, ImportProductsForm, ImportInventoryForm, ImportVendorPriceForm, \
    ImportHsnCodesForm
from accounts.models import CustomerCategoryPricing
from accounts.models import UserProfile

# Create your views here.
# @staff_member_required


def stream_site_map_xml(request):
    xml_content = open(SITEMAP_XML_PATH).read()
    return HttpResponse(xml_content, content_type="text/xml")


def stream_robots_txt(request):
    txt_content = open(ROBOTS_TXT_PATH).read()
    return HttpResponse(txt_content, content_type="text/plain")


def import_categories(request):
    success = None
    if request.method == "POST":
        form = ImportCategoriesForm(request.POST, request.FILES)

        if form.is_valid():
            try:

                form.save()
                success = True
            except Exception as e:
                raise e
                success = False
                # some error occured. log the error

            context = {"form": form, "success": success}
            return render(request, "myutils/csv_import.html", context)
    else:

        form = ImportCategoriesForm()
        context = {"form": form}
        return render(request, "myutils/csv_import.html", context)


def import_products(request):
    success = None
    if request.method == "POST":
        form = ImportProductsForm(request.POST, request.FILES)

        if form.is_valid():
            # try:

            form.save()
            success = True
            # except Exception as e:
            #     raise e
            #     success = False
            #     # some error occured. log the error

            context = {"form": form, "success": success}
            return render(request, "myutils/csv_import.html", context)
    else:

        form = ImportProductsForm()
        context = {"form": form}
        return render(request, "myutils/csv_import.html", context)


def import_hsn_codes(request):
    success = None
    if request.method == "POST":
        form = ImportHsnCodesForm(request.POST, request.FILES)

        if form.is_valid():
            # try:

            form.save()
            success = True
            # except Exception as e:
            #     raise e
            #     success = False
            #     # some error occured. log the error

            context = {"form": form, "success": success}
            return render(request, "myutils/csv_import.html", context)
    else:

        form = ImportHsnCodesForm()
        context = {"form": form}
        return render(request, "myutils/csv_import.html", context)


def import_inventory(request):
    success = None
    if request.method == "POST":
        form = ImportInventoryForm(request.POST, request.FILES)

        if form.is_valid():
            try:

                form.save()
                success = True
            except Exception as e:
                raise e
                success = False
                # some error occured. log the error

            context = {"form": form, "success": success}
            return render(request, "myutils/csv_import.html", context)
    else:

        form = ImportInventoryForm()
        context = {"form": form}
        return render(request, "myutils/csv_import.html", context)


def import_vendor_price(request):
    success = None
    if request.method == "POST":
        form = ImportVendorPriceForm(request.POST, request.FILES)

        if form.is_valid():
            try:

                form.save()
                success = True
            except Exception as e:
                raise e
                success = False
                # some error occured. log the error

            context = {"form": form, "success": success}
            return render(request, "myutils/csv_import.html", context)
    else:

        form = ImportVendorPriceForm()
        context = {"form": form}
        return render(request, "myutils/csv_import.html", context)


def import_vendor_poduct_rank(request):
    success = None
    if request.method == "POST":
        form = ImportVendorProductRankForm(request.POST, request.FILES)

        if form.is_valid():
            try:

                form.save()
                success = True
            except Exception as e:
                raise e
                success = False
                # some error occured. log the error

            context = {"form": form, "success": success}
            return render(request, "myutils/csv_import.html", context)
    else:

        form = ImportVendorProductRankForm()
        context = {"form": form}
        return render(request, "myutils/csv_import.html", context)


def import_country_states(request):
    try:
        Country.objects.get(iso_code='IN')
        return HttpResponse('Country / States info already exists !!!')
    except ObjectDoesNotExist:
        pass

    INDIA_STATES = (('AP', 'Andhra Pradesh'),
                    ('AR', 'Arunachal Pradesh'),
                    ('AS', 'Assam'),
                    ('BR', 'Bihar'),
                    ('CT', 'Chhattisgarh'),
                    ('GA', 'Goa'),
                    ('GJ', 'Gujarat'),
                    ('HR', 'Haryana'),
                    ('HP', 'Himachal Pradesh'),
                    ('JK', 'Jammu and Kashmir'),
                    ('JH', 'Jharkhand'),
                    ('KA', 'Karnataka'),
                    ('KL', 'Kerala'),
                    ('MP', 'Madhya Pradesh'),
                    ('MH', 'Maharashtra'),
                    ('MN', 'Manipur'),
                    ('ML', 'Meghalaya'),
                    ('MZ', 'Mizoram'),
                    ('NL', 'Nagaland'),
                    ('OR', 'Odisha[note 2]'),
                    ('PB', 'Punjab'),
                    ('RJ', 'Rajasthan'),
                    ('SK', 'Sikkim'),
                    ('TN', 'Tamil Nadu'),
                    ('TG', 'Telangana'),
                    ('TR', 'Tripura'),
                    ('UT', 'Uttarakhand'),
                    ('UP', 'Uttar Pradesh'),
                    ('WB', 'West Bengal'),
                    ('AN', 'Andaman and Nicobar Islands'),
                    ('CH', 'Chandigarh'),
                    ('DN', 'Dadra and Nagar Haveli'),
                    ('DD', 'Daman and Diu'),
                    ('DL', 'Delhi'),
                    ('LD', 'Lakshadweep'),
                    ('PY', 'Puducherry'),)

    COUNTRIES = (('IN', 'India'),)

    try:

        for c in COUNTRIES:
            Country.objects.create(iso_code=c[0], name=c[1])

        try:
            india = Country.objects.get(iso_code='IN')
        except Exception as e:
            raise e

        for st in INDIA_STATES:
            StateProvince.objects.create(
                iso_code=st[0], name=st[1], country=india)

    except Exception as e:
        raise e

    return HttpResponse("country and states data imported !")


def create_vendoradmin_group(request):
    try:
        Group.objects.get(name='vendoradmin')
        return HttpResponse('vendoradmin group already exists !!!')
    except ObjectDoesNotExist:
        pass

    try:

        group = Group.objects.create(name='vendoradmin')

        vendoradmin_perms = ['add_category',
                             'change_category',
                             'delete_category',
                             'add_product',
                             'change_product',
                             'delete_product',
                             'change_productreview',
                             'delete_productreview',
                             'add_productstockrecord',
                             'change_productstockrecord',
                             'delete_productstockrecord',
                             'add_order',
                             'change_order',
                             'delete_order',
                             'add_orderitem',
                             'change_orderitem',
                             'delete_orderitem',
                             'change_userprofile',
                             'change_productview',
                             'add_attributeoption',
                             'change_attributeoption',
                             'delete_attributeoption',
                             'add_productattribute',
                             'change_productattribute',
                             'delete_productattribute',
                             'add_productstocksummary',
                             'change_productstocksummary',
                             'delete_productstocksummary',
                             ]

        for perm in vendoradmin_perms:
            grpPerm = Permission.objects.get(codename=perm)
            group.permissions.add(grpPerm)

    except Exception as e:
        raise e

    return HttpResponse("vendoradmin group created !")


# def page_detail (request, slug):
#     return render(request, 'page/' + slug + '.html', {},
#                               )


def export_products(request):
    """
    Please provide the product category, HSN code, and new Tax Class in product export file.
    """

    # permission check *********
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        raise Http404("")
        # return render(request, request, '404.html')

    # Create the HttpResponse object with the appropriate CSV header.
    filename = "products%s.csv" % (str(datetime.datetime.now()))
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="%s"' % (filename)

    writer = csv.writer(response)

    prod_qs = Product.objects.prefetch_related('tax_class').prefetch_related('hsn_code').select_related(
        'base_product').all()

    prod_cats_qs = ProductCategories.objects.select_related('category').all()
    prod_cat_dict = collections.defaultdict(list)
    for prod_cat in prod_cats_qs:
        prod_cat_dict[prod_cat.product_id].append(prod_cat.category.name)

    intra_state_taxes = IntraStateTax.objects.prefetch_related('tax_class').all()
    intra_state_tax_dict = collections.defaultdict(list)
    for tax in intra_state_taxes:
        intra_state_tax_dict[tax.product_id].append(tax.tax_class.title)

    inter_state_taxes = InterStateTax.objects.prefetch_related('tax_class').all()
    inter_state_tax_dict = collections.defaultdict(list)
    for tax in inter_state_taxes:
        inter_state_tax_dict[tax.product_id].append(tax.tax_class.title)

    writer.writerow([u'id',
                     'created',
                     'modified',
                     'title',
                     'description',
                     'detail_description',
                     'is_base_product',
                     'is_a_product_variant',
                     'base_product',
                     'slug',

                     'manufacturer',
                     'brand',
                     'sku',

                     'hsn_code',
                     'categories',
                     'inter_state_taxes',
                     'intra_state_taxes',

                     'is_active',
                     'is_bestseller',
                     'is_featured',
                     'quantity',
                     'meta_keywords',
                     'meta_description',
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
                     'technical_sheet_filepath',
                     'brochure_url',
                     'directions_for_use_url',
                     'stock_alert_threshold_qty',
                     ])
    for prod in prod_qs:

        hsn_code = ""
        if prod.hsn_code:
            hsn_code = prod.hsn_code.title

        cats = ' ,'.join(prod_cat_dict.get(prod.id, []))
        inter_state_tax = ' ,'.join(inter_state_tax_dict.get(prod.id, []))
        intra_state_tax = ' ,'.join(intra_state_tax_dict.get(prod.id, []))

        writer.writerow([

            prod.id,
            prod.created,
            prod.modified,
            prod.title,
            prod.description,
            prod.detail_description,
            prod.is_base_product,
            prod.is_a_product_variant,
            prod.base_product,

            prod.slug,
            prod.manufacturer,
            prod.brand,
            prod.sku,

            hsn_code,

            cats,
            inter_state_tax,
            intra_state_tax,

            prod.is_active,
            prod.is_bestseller,
            prod.is_featured,
            prod.quantity,
            prod.meta_keywords,
            prod.meta_description,
            prod.get_full_image_url(),
            prod.get_full_image2_url(),
            prod.get_full_image3_url(),
            prod.get_full_image4_url(),
            prod.get_full_image_thumbnail_url(),
            prod.get_full_image_thumbnail2_url(),
            prod.get_full_image_thumbnail3_url(),
            prod.get_full_image_thumbnail4_url(),
            prod.image_caption,
            prod.weight_in_grams,
            prod.tax_class,
            prod.technical_sheet_filepath,
            prod.brochure_url,
            prod.directions_for_use_url,
            prod.stock_alert_threshold_qty,
        ])

    return response


def get_vendor_slug_and_title(request, vendor_slug):
    vendor_title = None
    vendor_admin = None

    if request.user.is_superuser:
        assert vendor_slug

        vendor = Vendor.objects.get(status='approved', slug=vendor_slug)
        vendor_title = vendor.title

    elif request.user.is_staff:
        vendor_admin = None
        vendor_title = None
        try:

            vendor_admin = VendorAdminUser.objects.select_related('vendor').get(user=request.user,
                                                                                vendor__slug=vendor_slug,
                                                                                vendor__status='approved')
            vendor_slug = vendor_admin.vendor.slug
            vendor_title = vendor_admin.vendor.title
        except VendorAdminUser.DoesNotExist:
            raise Http404("")
            # return render(request, '404.html')
    else:
        raise Http404("")

    return vendor_slug, vendor_title, vendor_admin


def export_products_vendor(request, vendor_slug=None):
    # print vendor_slug

    # permission check *********
    cust_category = None
    if request.user.is_authenticated and not request.user.is_staff and not request.user.is_superuser:

        cust = UserProfile.objects.select_related('customer_cat').get(user=request.user)
        cust_category = cust.customer_cat

    if not (request.user.is_authenticated and (request.user.is_staff == True or request.user.is_superuser == True)):
        raise Http404("")

    if not vendor_slug:
        raise Http404("")

    #vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    # get_object_or_404(Vendor, slug=vendor_slug, status='approved')

    # if vendor_slug:
    #     try:
    #         Vendor.objects.get(slug=vendor_slug, status='approved')

    #     except Vendor.DoesNotExist:
    #         return HttpResponse('Either vendor slug is incorrect or Vendor does not exist !')
    #     except Exception as e:
    #         raise
    #     else:
    #         pass
    #     finally:
    #         pass

    # else:
    #     return HttpResponse("Vendor slug is required !")

    # Create the HttpResponse object with the appropriate CSV header.
    filename = "products%s.csv" % (str(datetime.datetime.now()))
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="%s"' % (filename)

    writer = csv.writer(response, encoding='utf-8')

    vp_qs = VendorProduct.objects.filter(vendor__slug=vendor_slug) \
        .select_related('vendor') \
        .select_related('product') \
        .select_related('product__hsn_code')

    stock_qs = ProductStockSummary.objects.filter(vendor_product__vendor__slug=vendor_slug)
    stock_dict = dict([(stock.vendor_product_id, stock.quantity) for stock in stock_qs])

    prod_cats_qs = ProductCategories.objects.select_related('category').all()
    prod_cat_dict = collections.defaultdict(list)
    for prod_cat in prod_cats_qs:
        prod_cat_dict[prod_cat.product_id].append(prod_cat.category.name)

    intra_state_taxes = IntraStateTax.objects.prefetch_related('tax_class').all()
    intra_state_tax_dict = collections.defaultdict(list)
    intra_state_tax_obj_dict = collections.defaultdict(list)
    for tax in intra_state_taxes:
        intra_state_tax_dict[tax.product_id].append(tax.tax_class.title)
        intra_state_tax_obj_dict[tax.product_id].append(tax.tax_class)

    inter_state_taxes = InterStateTax.objects.prefetch_related('tax_class').all()
    inter_state_tax_dict = collections.defaultdict(list)
    for tax in inter_state_taxes:
        inter_state_tax_dict[tax.product_id].append(tax.tax_class.title)

    prod_tax_dict = collections.defaultdict(list)
    if vp_qs:

        for vp in vp_qs:
            vp.set_tax_classes(intra_state_tax_obj_dict.get(vp.product_id, []))

        vp_ids = [vp.id for vp in vp_qs]

        # update cust category *****
        if cust_category:
            cust_cat_pricing_qs = CustomerCategoryPricing.objects.filter(vendor_product_id__in=vp_ids, customer_cat=cust_category)
            cust_cat_pricing_dict = {}

            for pricing in cust_cat_pricing_qs:
                cust_cat_pricing_dict[pricing.vendor_product_id] = pricing.discount_percent

            for vp in vp_qs:
                vp.set_customer_category(cust_cat_pricing_dict.get(vp.id, None))

    writer.writerow([u'id',
                     'created',
                     'modified',
                     'title',
                     'is_base_product',
                     'is_a_product_variant',
                     'base_product',
                     'slug',
                     'manufacturer',
                     'brand',
                     'sku',

                     'hsn_code',
                     'categories',
                     'inter_state_taxes',
                     'intra_state_taxes',

                     'is_active',
                     'is_bestseller',
                     'is_featured',
                     'quantity',
                     'meta_keywords',
                     'meta_description',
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
                     'technical_sheet_filepath',
                     'brochure_url',
                     'directions_for_use_url',
                     'stock_alert_threshold_qty',
                     'vendor',
                     'price_excl_tax',
                     'price_incl_tax',

                     'discounted_price',
                     'discounted_price_incl_tax',

                     'discount_percent',
                     'vendor_sku',
                     'inventory',

                     'url',
                     ])

    quantity = 0
    for vp in vp_qs:

        quantity = stock_dict.get(vp.id, 0)

        hsn_code = ""
        if vp.product.hsn_code:
            hsn_code = vp.product.hsn_code.title

        cats = ' ,'.join(prod_cat_dict.get(vp.product.id, []))
        inter_state_tax = ' ,'.join(inter_state_tax_dict.get(vp.product.id, []))
        intra_state_tax = ' ,'.join(intra_state_tax_dict.get(vp.product.id, []))

        writer.writerow([

            vp.product.id,
            vp.product.created,
            vp.product.modified,
            vp.product.title,
            vp.product.is_base_product,
            vp.product.is_a_product_variant,
            vp.product.base_product,
            vp.product.slug,
            vp.product.manufacturer,
            vp.product.brand,
            vp.product.sku,

            hsn_code,  # vp.product.hsn_code.title,
            cats,
            inter_state_tax,
            intra_state_tax,

            vp.product.is_active,
            vp.product.is_bestseller,
            vp.product.is_featured,
            vp.product.quantity,
            vp.product.meta_keywords,
            vp.product.meta_description,
            vp.get_full_image_url(),
            vp.get_full_image2_url(),
            vp.get_full_image3_url(),
            vp.get_full_image4_url(),
            vp.get_full_image_thumbnail_url(),
            vp.get_full_image_thumbnail2_url(),
            vp.get_full_image_thumbnail3_url(),
            vp.get_full_image_thumbnail4_url(),
            vp.product.image_caption,
            vp.product.weight_in_grams,
            vp.product.tax_class,
            vp.product.technical_sheet_filepath,
            vp.product.brochure_url,
            vp.product.directions_for_use_url,
            vp.product.stock_alert_threshold_qty,

            vp.vendor.title,
            vp.price_excl_tax,
            vp.price_incl_tax,

            vp.get_discounted_price_excl_tax(),
            vp.get_discounted_price_incl_tax(),

            vp.get_discount_percent(),
            vp.sku,

            quantity,

            vp.get_full_absolute_url(),

        ])

    return response


def user_profile_export_as_csv_action(description="Export selected objects as CSV file"):

    fields = [
        'user',
        'id',
        'created',
        'modified',
        'registered_year_code',
        'city_soundex_code',
        'nth_customer_in_city',
        'city',
        'email',
        'phone',
        'is_doctor',
        'doctor_registration_no',
        'shipping_name',
        'shipping_address_1',
        'shipping_address_2',
        'shipping_city',
        'shipping_city2',
        'shipping_state',
        'shipping_country',
        'shipping_zip',
        'billing_name',
        'billing_address_1',
        'billing_address_2',
        'billing_city',
        'billing_city2',
        'billing_state',
        'billing_country',
        'billing_zip',
    ]

    def export_as_csv(modeladmin, request, queryset):

        opts = modeladmin.model._meta

        if fields:
            field_names = fields
        else:
            field_names = set([field.name for field in opts.fields])

        # elif exclude:
        #     excludeset = set(exclude)
        #     field_names = field_names - excludeset

        response = HttpResponse(content_type='text/csv')
        filename = "%s_%s.csv" % (str(opts).replace(".", "_"), str(datetime.datetime.now()).replace(".", "_"))
        response['Content-Disposition'] = 'attachment; filename="%s"' % filename.replace(" ", "_")

        writer = csv.writer(response, encoding='utf-8')

        # if header:
        #     writer.writerow(list(field_names))
        if fields:
            writer.writerow(list(field_names))
            for obj in queryset:
                writer.writerow([
                    obj.user,
                    obj.id,
                    obj.created,
                    obj.modified,
                    obj.registered_year_code,
                    obj.city_soundex_code,
                    obj.nth_customer_in_city,
                    obj.city,
                    obj.email,
                    obj.phone,
                    obj.is_doctor,
                    obj.doctor_registration_no,
                    obj.shipping_name,
                    obj.shipping_address_1,
                    obj.shipping_address_2,
                    obj.shipping_city,
                    obj.shipping_city2,
                    obj.shipping_state,
                    obj.shipping_country,
                    obj.shipping_zip,
                    obj.billing_name,
                    obj.billing_address_1,
                    obj.billing_address_2,
                    obj.billing_city,
                    obj.billing_city2,
                    obj.billing_state,
                    obj.billing_country,
                    obj.billing_zip,
                ])
        else:
            for obj in queryset:
                writer.writerow([getattr(obj, field)() if callable(getattr(obj, field)) else getattr(obj, field)
                                 for field in field_names])

        return response

    export_as_csv.short_description = description
    return export_as_csv


def download_invoice_pdf(description="Download Selected Order invoice"):

    def invoice_as_pdf(modeladmin, request, queryset):

        if request.user.is_superuser:

            if len(queryset) > 0:
                queryset = list(queryset)
                invoice_dict = []
                for obj in queryset:
                    # id = obj.id
                    # id = str(id).strip()
                    # invoice = Invoice.objects.get(id=id)
                    line_items = InvoiceLineItem.objects.select_related('invoice').filter(invoice=obj)
                    invoice_dict.append((obj, line_items))

                return render(request, 'custom_admin/order_invoice_download.html', locals())

                # return HttpResponse(template_response)
            else:
                messages.warning(request, 'No items selected...')
        else:
            messages.warning(request, 'You are not Authorized...')

    invoice_as_pdf.short_description = description
    return invoice_as_pdf


def download_order_pdf(description="Download Selected Order Details"):

    def order_as_pdf(modeladmin, request, queryset):

        if request.user.is_superuser:

            if len(queryset) > 0:
                order_qs = list(queryset)
                order_dict = []
                for order in order_qs:
                    order_items = OrderItem.objects.select_related('order').filter(order=order)
                    order_dict.append((order, order_items))

                return render(request, 'custom_admin/order_details_download.html', locals())

                # return HttpResponse(template_response)
            else:
                messages.warning(request, 'No items selected...')
        else:
            messages.warning(request, 'You are not Authorized...')

    order_as_pdf.short_description = description
    return order_as_pdf


def order_export_as_csv_action(description="Export selected objects as CSV file"):

    fields = [
        u'id',
        'email',
        'phone',
        'shipping_name',
        'order_date',
        'user',
    ]

    def order_as_csv(modeladmin, request, queryset):

        opts = modeladmin.model._meta

        if fields:
            field_names = fields
        else:
            field_names = set([field.name for field in opts.fields])

        # elif exclude:
        #     excludeset = set(exclude)
        #     field_names = field_names - excludeset

        response = HttpResponse(content_type='text/csv')
        filename = "Orders_%s_%s.csv" % (str(opts).replace(".", "_"), str(datetime.datetime.now()).replace(".", "_"))
        response['Content-Disposition'] = 'attachment; filename="%s"' % filename.replace(" ", "_")

        writer = csv.writer(response, encoding='utf-8')

        # if header:
        #     writer.writerow(list(field_names))
        if fields:
            writer.writerow(list(field_names))
            for obj in queryset:
                writer.writerow([
                    obj.id,
                    obj.email,
                    obj.phone,
                    obj.shipping_name,
                    obj.order_date,
                    obj.user
                ])
        else:
            for obj in queryset:
                writer.writerow([getattr(obj, field)() if callable(getattr(obj, field)) else getattr(obj, field)
                                 for field in field_names])

        return response

    order_as_csv.short_description = description
    return order_as_csv


def product_stock_summary_export_as_csv_action(description="Export selected objects as CSV file"):

    fields = [
        'vendor_product_id',
        'vendor_product_name',
        'vendor_product_slug',
        'vendor_name',
        'vendor_slug',
        'stock',
    ]

    def export_as_csv(modeladmin, request, queryset):

        opts = modeladmin.model._meta

        if fields:
            field_names = fields
        else:
            field_names = set([field.name for field in opts.fields])

        # elif exclude:
        #     excludeset = set(exclude)
        #     field_names = field_names - excludeset

        response = HttpResponse(content_type='text/csv')
        filename = "%s_%s.csv" % (str(opts).replace(".", "_"), str(datetime.datetime.now()).replace(".", "_"))
        response['Content-Disposition'] = 'attachment; filename="%s"' % filename.replace(" ", "_")

        writer = csv.writer(response, encoding='utf-8')

        # if header:
        #     writer.writerow(list(field_names))
        if fields:
            writer.writerow(list(field_names))
            for obj in queryset:
                vendor_product = obj.vendor_product
                vendor = obj.vendor_product.vendor
                writer.writerow([
                    vendor_product.id,
                    vendor_product.product.title,
                    vendor_product.product.slug,
                    vendor.title,
                    vendor.slug,
                    obj.quantity,
                ])
        else:
            for obj in queryset:
                writer.writerow([getattr(obj, field)() if callable(getattr(obj, field)) else getattr(obj, field)
                                 for field in field_names])

        return response

    export_as_csv.short_description = description
    return export_as_csv


def brand_export_as_csv_action(description="Export selected objects as CSV file"):

    fields = [
        'id',
        'created',
        'modified',
        'title',
        'slug',
        'description',
        'categories',
        'image',
        'is_top_brand',
    ]

    def export_as_csv(modeladmin, request, queryset):

        opts = modeladmin.model._meta

        if fields:
            field_names = fields
        else:
            field_names = set([field.name for field in opts.fields])

        # elif exclude:
        #     excludeset = set(exclude)
        #     field_names = field_names - excludeset

        response = HttpResponse(content_type='text/csv')
        filename = "%s_%s.csv" % (str(opts).replace(".", "_"), str(datetime.datetime.now()).replace(".", "_"))
        response['Content-Disposition'] = 'attachment; filename="%s"' % filename.replace(" ", "_")

        writer = csv.writer(response, encoding='utf-8')

        # if header:
        #     writer.writerow(list(field_names))
        if fields:
            writer.writerow(list(field_names))
            for obj in queryset:
                cats = []
                for cat in obj.categories.all():
                    cats.append(cat.name)
                writer.writerow([
                    obj.id,
                    obj.created,
                    obj.modified,
                    obj.title,
                    obj.slug,
                    obj.description,
                    ', '.join(cats),
                    obj.image,
                    obj.is_top_brand,
                ])
        else:
            for obj in queryset:
                writer.writerow([getattr(obj, field)() if callable(getattr(obj, field)) else getattr(obj, field)
                                 for field in field_names])

        return response

    export_as_csv.short_description = description
    return export_as_csv



def check_username_is_phone_or_not(request):
    user = request.user
    username = user.username

    try:
        if not username.startswith('+91'):
            in_phone = '+91' + username
        else:
            in_phone = username
        z = phonenumbers.parse(in_phone, 'IN')  # phone number must include country code (e.g India '+91')
        # print(z.national_number)
        # print(phonenumbers.format_number(z, phonenumbers.PhoneNumberFormat.NATIONAL))
        if phonenumbers.is_possible_number(z) and phonenumbers.is_valid_number(z):
            return True
        else:
            return False
    except NumberParseException:
        return False


def validate_mobile_phone_number(mobile):
    try:
        if not mobile.startswith('+91'):
            in_phone = '+91' + mobile
        else:
            in_phone = mobile
        z = phonenumbers.parse(in_phone, 'IN')  # phone number must include country code (e.g India '+91')
        # print(z.national_number)
        # print(phonenumbers.format_number(z, phonenumbers.PhoneNumberFormat.NATIONAL))
        if phonenumbers.is_possible_number(z) and phonenumbers.is_valid_number(z):
            return True
        else:
            return False
    except NumberParseException:
        return False


def get_ui_modal(request, template_name='myutils/d_modal_template.html'):
    return render(request, template_name, locals())


def app_download(request, template_name='myutils/application_download.html'):
    return render(request, template_name, locals())

