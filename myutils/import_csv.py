import csv
import datetime
import decimal
import logging

import requests
from django import forms
from django.core import validators
from django.core.exceptions import ObjectDoesNotExist
from django.core.exceptions import ValidationError
from django.core.files import File
from django.core.files.temp import NamedTemporaryFile
from django.db import transaction
from django.db.models import F, Q
from django.template.defaultfilters import striptags
from django.utils.encoding import force_text
from django.utils.text import slugify

from accounts.models import CustomerCategory, CustomerCategoryPricing, CustomerCategoryRewardPoint
from catalog.models import (AttributeOption, Category, Picture, Product,
                            ProductAttribute, ProductCategories,
                            ProductStockRecord, ProductStockSummary, Taxclass,
                            Vendor, VendorProduct, HsnCode, IntraStateTax, InterStateTax, ZipCode, City, StateProvince,
                            Country, VendorZipCode, District, NoCancellationPolicy, UsualShippingTime, WarrantyPolicy,
                            Brand,Picture)
from checkout.models import VendorProductOrderReturnPolicy
from myecommshop.settings import DOMAIN_PREFIX, PRODUCT_UNIQUE
from myutils.decimal_utils import round_decimal
from django.conf import settings
from mascat import models as mascat_models
from catalog import models as catalog_models
import myutils.postcodes  as postcodes


api  = postcodes.Api(debug_http=True)
# import collections

# from .forms import UpdateGstForm

logger = logging.getLogger(__name__)

import io

# TODO: filter out invalid unicode characters**************


# If you want to use grep, you can do:

# grep -axv '.*' file
# in UTF-8 locales to get the lines that have at least an invalid UTF-8 sequence (this works with GNU Grep at least).

# **************************************

# I think you probably want iconv. It's for converting between codesets and supports an absurd number of formats. For example, to strip anything not valid in UTF-8 you could use:

# iconv -c -t UTF-8 < input.txt > output.txt

# Without the -c option it'll report problems in converting to stderr, so with process direction could you save a list of these. Another way would be to strip the non-UTF8 stuff and then

# diff input.txt output.txt

# for a list of where changes were made.

# ****************************************

# Python has had a built-in unicode function since version 2.0.

# #!/usr/bin/env python2
# import sys
# for line in sys.stdin:
#     try:
#         str(line, 'utf-8')
#     except UnicodeDecodeError:
#         sys.stdout.write(line)
# In Python 3, unicode has been folded into str. It needs to be passed a bytes-like object, here the underlying buffer objects for the standard descriptors.

# #!/usr/bin/env python3
# import sys
# for line in sys.stdin.buffer:
#     try:
#         str(line, 'utf-8')
#     except UnicodeDecodeError:
#         sys.stdout.buffer.write(line)
# ***************************************************************
def import_CustomerCategoryRewardPoint(file, vendor):
    # this tuple will be returned
    errors = []
    objects_added_modified = 0
    message = None
    # ******************

    # reader = csv.reader(file)
    csvfile = file.read().decode('utf-8')
    reader = csv.reader(io.StringIO(csvfile), delimiter=',')

    vendor_prod_qs = VendorProduct.objects.select_related('product').filter(vendor=vendor)
    vendor_prod_dict = dict([(vendor_prod.product.slug, vendor_prod) for vendor_prod in vendor_prod_qs])

    customercat_qs = CustomerCategory.objects.all()
    customercat_dict = dict([(cc.slug, cc) for cc in customercat_qs])

    prod_qs = Product.objects.all()
    prod_dict = dict([(prod.slug, prod) for prod in prod_qs])
    columnDict = {}
    for row in reader:
        index = 0

        record_error = ''
        error_in_row = False

        if row[0] == "header_row":
            # row contains header

            # build a column-index dictionary
            for column in row:
                # ignore first column
                if index == 0:
                    pass
                else:
                    columnDict[column] = index

                index += 1

        else:
            # rows contain products
            if vendor:
                # read a row
                dataDict = {}
                for data in row:
                    # ignore first column
                    if index == 0:
                        pass
                    else:
                        dataDict[index] = data

                    index += 1

                vendor_product = None
                base_product = None
                customer_category = None
                reward_points = None
                customercategory=None
                product = None
                for field, index in columnDict.items():
                    value = dataDict[index]

                    # read category
                    if field == "product":
                        if value:

                            vendor_product = None
                            product_slug = None
                            product_slug = slugify(force_text(value))

                            if product_slug in prod_dict:
                                base_product = prod_dict[product_slug]

                                if base_product.slug in vendor_prod_dict:
                                    vendor_product = vendor_prod_dict[base_product.slug]

                            else:
                                record_error += "product -%s does not exist ! ;" % product_slug
                                errors.append(record_error)
                                error_in_row = True

                    elif field == "customer_category":
                        if value:
                            CustomerCategory_slug = slugify(force_text(value))
                            if CustomerCategory_slug in customercat_dict:
                                customercategory = customercat_dict[CustomerCategory_slug]
                            else:
                                record_error += "customer_category -%s does not exist ! ;" % CustomerCategory_slug
                                errors.append(record_error)
                                error_in_row = True

                            customer_category = value
                    elif field == "reward_points":
                        if value:
                            reward_points = value
                if not error_in_row:
                    try:
                        product = CustomerCategoryRewardPoint.objects.get(
                            vendor_product=vendor_product)
                        if product:
                            product.customer_category=customercategory
                            product.reward_points=reward_points
                            product.save()
                            objects_added_modified += 1
                    except ObjectDoesNotExist:
                        objects_added_modified += 1
                        product = CustomerCategoryRewardPoint.objects.create(
                                vendor_product=vendor_product,customer_category=customercategory,reward_points=reward_points)


    message = "%s records added." % objects_added_modified
    return (errors, message)


def import_categories(file,app,vendor=None):
    # this tuple will be returned
    errors = []
    objects_added_modified = 0
    message = None
    # ******************
    csvfile = file.read().decode('utf-8')
    readcsv = csv.reader(io.StringIO(csvfile), delimiter=',')
 
    # icsvfile  = open(file, "r")
    # readcsv = csv.reader(icsvfile)
    
    # reader = csv.reader(file)
    mydict = {}

    my_category_cache = {}
    rows=[]
    # for row in readcsv:
    #     rows.append(row)

    for row in readcsv:
        index = 0

        if row[0] == "header_row":
            # row contains header, ignore
            pass

        else:
            # rows contain categories

            category_slug = None

            category = None
            parent_category = None

            for column in row:
                if index == 0:
                    pass
                    # ignore first column
                else:
                    if column:
                        if vendor and app==catalog_models:
                            slug_str = "%s %s " % (column,vendor.slug)
                            category_slug = slugify(force_text(slug_str))
                        else:
                            category_slug = slugify(force_text(column))
                        # print category_slug

                        if category_slug in my_category_cache:
                            category = my_category_cache[category_slug]
                        else:
                            try:
                                if vendor and app == catalog_models:
                                    category = app.Category.objects.get(slug=category_slug,vendor__slug=vendor.slug)
                                else:
                                    category = app.Category.objects.get(slug=category_slug)
                            except ObjectDoesNotExist:
                                objects_added_modified += 1
                                if vendor and app == catalog_models:
                                    if parent_category:
                                        category = app.Category.objects.create(
                                            slug=category_slug, name=column, description=column, parent=parent_category,vendor=vendor)
                                    else:
                                        category = app.Category.objects.create(
                                            slug=category_slug, name=column, description=column,vendor=vendor)
                                else:
                                    if parent_category:
                                        category = app.Category.objects.create(
                                            slug=category_slug, name=column, description=column, parent=parent_category)
                                    else:
                                        category = app.Category.objects.create(
                                            slug=category_slug, name=column, description=column)
                            # add category to cache
                            my_category_cache[category_slug] = category

                        parent_category = category

                index += 1

    message = "%s records added." % objects_added_modified
    return (errors, message)


def import_products(file,app):
    """



    Hi Hemanth,

    Below are the details required in export/import excel

    1. Import Option:

    - HSN Code (If balck field it should accept)
    - GST TAX Slots( IGST,CGST,SGST)
    - Category and Subcategory
    - Meta tag and Meta Description (Optional)

    2. Export Products Options: (Vendor Export)

    - Product title
    - Product description
    - Brand
    - Parent Category, Sub cat1, Sub Cat2
    - Product Slug
    - Stock
    - Price (Without Tax)
    - Price (With Tax)
    - Price (MRP)
    - GST Slots
    - HSN Code
    - Image Links
    - Image Slugs
    - Product Link

    """

    # this tuple will be returned
    errors = []
    message = None
    record_error = ''
    error_in_row = False
    objects_added_modified = 0
    # ******************

    picture_qs = Picture.objects.all()
    picture_dict = dict([(pict.slug, pict) for pict in picture_qs])


    pic_dict = {}
    for i in picture_qs:
        # print((i.title).split("."))
        data = (i.title).split(".")
        # print(data[0])
        pic_dict[data[0]] = i.file
        # data = picture.append(data[0])
    # print(pic_dict.keys())


    prod_qs = app.Product.objects.all()
    prod_dict = dict([(prod.slug, prod) for prod in prod_qs])
    prod_id_dict = dict([(prod.prod_id, prod) for prod in prod_qs])

    brand_qs = app.Brand.objects.all()
    brand_dict = dict([(brand.slug, brand) for brand in brand_qs])

    cat_qs = app.Category.objects.all()
    my_category_cache = dict([(str(cat.slug), cat) for cat in cat_qs])

    tax_class_qs = app.Taxclass.objects.all()
    tax_class_cache = dict([(tax_cls.slug, tax_cls) for tax_cls in tax_class_qs])

    hsn_code_qs = app.HsnCode.objects.all()
    hsn_code_cache = dict([(code.slug, code) for code in hsn_code_qs])

    attr_opt_qs = app.AttributeOption.objects.all()
    attr_cache = dict([(attr_opt.slug, attr_opt) for attr_opt in attr_opt_qs])

    # reader = csv.reader(file)
    mydict = {}
    vendor = None
    columnDict = {}

    # store dict of productslug, product object
    # product_saved_dict={}

    # my_category_cache ={}
    # attr_cache={}
    # tax_class_cache={}
    # print file
    # print reader
    csvfile = file.read().decode('utf-8')
    reader = csv.reader(io.StringIO(csvfile), delimiter=',')
    logger.error("Uploading Product Catalog")

    current_prod_id_list = []
    for row in reader:
        # print row
        index = 0
        record_error = ''
        error_in_row = False
        if row[0] == "header_row":
            # row contains header

            # build a column-index dictionary

            for column in row:
                if index == 0:
                    pass
                    # ignore first column
                else:
                    columnDict[column] = index

                index += 1

        else:
            # rows contain products
            # if vendor:

            # read a row
            dataDict = {}
            for data in row:
                if index == 0:
                    pass
                else:
                    dataDict[index] = data

                index += 1

            # product info
            name = None
            category = None
            slug = None
            bar_code = None
            manufacturer = None
            brand = None
            brand_info = None
            sku = None
            description = None
            detail_description = None

            technical_sheet_filepath = None
            brochure_url = None
            directions_for_use_url = None
            image_url = None
            image_url2 = None
            image_url3 = None
            image_url4 = None

            img_temp = None
            img_temp2 = None
            img_temp3 = None
            img_temp4 = None

            image_url_slug = None
            image_url2_slug = None
            image_url3_slug = None
            image_url4_slug = None

            price = decimal.Decimal('0.0')
            tax_class = None
            weight_in_grams = 0

            is_base_product = None
            is_a_product_variant = None
            base_product = None
            cod_not_applicable = None
            base_product_slug = None

            # product attributes info
            attributes = []
            product_attributes = []

            hsn_code = None
            intra_state_taxes = []
            inter_state_taxes = []
            product_attr_list = []

            meta_keywords = None
            meta_description = None
            prod_id = None
            brand_abrv = None

            cats = []

            # save that row
            for field, index in columnDict.items():

                value = dataDict[index]

                # read category
                if field == "category":
                    # if value:
                    #     category_slug = None

                    #     # category=None
                    #     category_slug = slugify(force_text(value))

                    #     if category_slug in my_category_cache and my_category_cache[category_slug]:
                    #         category = my_category_cache[category_slug]
                    #     else:
                    #         error_in_row = True
                    #         record_error += "category -%s does not exist ! ;" % category_slug

                    #         my_category_cache[category_slug] = category

                    if value:
                        cats = []
                        tmp_cats = value.split(',')
                        tmp_cats = [slugify(force_text(cat)) for cat in tmp_cats if cat]

                        for cat in tmp_cats:
                            if cat in my_category_cache and my_category_cache[cat]:
                                cats.append(my_category_cache[cat])
                            else:
                                error_in_row = True
                                record_error += "category -%s does not exist ! ;" % cat

                # read brand_info
                elif field == "brand_info":
                    value = slugify(force_text(value))
                    # print(value,brand_dict,'llllllllllll')
                    if value:
                        if value in brand_dict:
                            brand_info = brand_dict[value]
                        else:
                            error_in_row = True
                            record_error += "Brand key -%s does not exist ! ;" % value

                elif field == "title":
                    name = value
                    slug = slugify(force_text(value))

                elif field == "hsn_code":

                    if value:
                        hsn_code = None
                        hsn_code_slug = slugify(force_text(value))

                        if hsn_code_slug in hsn_code_cache and hsn_code_cache[hsn_code_slug]:
                            hsn_code = hsn_code_cache[hsn_code_slug]
                        else:
                            error_in_row = True
                            record_error += "hsn_code -%s does not exist ! ;" % hsn_code_slug

                elif field == "intra_state_taxes":

                    if value:
                        intra_state_taxes = []
                        tmp_taxes = value.split(',')
                        tmp_taxes = [slugify(force_text(t)) for t in tmp_taxes if t]

                        for t in tmp_taxes:
                            if t in tax_class_cache and tax_class_cache[t]:
                                intra_state_taxes.append(tax_class_cache[t])
                            else:
                                error_in_row = True
                                record_error += "tax class -%s does not exist ! ;" % t

                elif field == "inter_state_taxes":

                    if value:
                        inter_state_taxes = []
                        tmp_taxes = value.split(',')
                        tmp_taxes = [slugify(force_text(t)) for t in tmp_taxes if t]

                        for t in tmp_taxes:
                            if t in tax_class_cache and tax_class_cache[t]:
                                inter_state_taxes.append(tax_class_cache[t])
                            else:
                                error_in_row = True
                                record_error += "tax class -%s does not exist ! ;" % t

                elif field == "meta_description":

                    if value:
                        meta_description = value

                elif field == "bar_code":

                    if value:
                        bar_code = value

                elif field == "meta_keywords":
                    if value:
                        meta_keywords = value

                elif field == "description":
                    description = value

                elif field == "detail_description":
                    detail_description = value

                elif field == "manufacturer":
                    manufacturer = value

                elif field == "sku":
                    sku = value

                elif field == "brand":
                    brand = value

                elif field == "technical_sheet_filepath":
                    technical_sheet_filepath = value

                elif field == "brochure_url":
                    brochure_url = value

                elif field == "directions_for_use_url":
                    directions_for_use_url = value

                elif field == "weight_in_grams":
                    if value:
                        weight_in_grams = value
                    else:
                        error_in_row = True
                        record_error += "Please Enter weight_in_grams ! ;"


                # variants******************
                elif field == "is_base_product":
                    if value:
                        try:
                            value = (int(value) == 1)
                        except Exception as e:
                            value = False
                            raise e

                        is_base_product = value

                elif field == "cod_not_applicable":
                    if value:
                        try:
                            value = (int(value) == 1)
                        except Exception as e:
                            value = False
                            raise e

                        cod_not_applicable = value


                elif field == "is_a_product_variant":
                    if value:
                        try:
                            value = (int(value) == 1)
                        except Exception as e:
                            value = False
                            raise e

                        is_a_product_variant = value

                elif field == "base_product":
                    if value:
                        base_product_slug = slugify(force_text(value))

                        if base_product_slug in prod_dict:
                            base_product = prod_dict[base_product_slug]
                        else:
                            # log error saying base product does not exist!
                            error_in_row = True
                            record_error += "base_product -%s does not exist ! ;" % value

                # variants******************

                elif field == "tax_class":
                    if value:
                        tax_class_slug = slugify(force_text(value))
                        if tax_class_slug in tax_class_cache and tax_class_cache[tax_class_slug]:
                            tax_class = tax_class_cache[tax_class_slug]
                        else:
                            error_in_row = True
                            record_error += "tax class -%s does not exist ! ;" % tax_class_slug

                            # add to cache
                            tax_class_cache[tax_class_slug] = None

                elif field == "image_url":

                    image_url_slug = None
                    image_url = None
                    img_temp = None
                    fetch_image = False

                    if value and not error_in_row:
                        # TODO: images will be in filesystem
                        # read image from filesystem and save upload
                        # instead of from the internet
                        image_url_slug = value
                        if slug in prod_dict:
                            product = prod_dict[slug]
                            if product and image_url_slug != product.image1_slug:
                                fetch_image = True
                        else:
                            fetch_image = True

                        if fetch_image and image_url_slug in picture_dict and picture_dict[image_url_slug]:

                            picture = None
                            picture = picture_dict[image_url_slug]

                            try:
                                # print image_url_slug

                                image_url = "%s%s" % (DOMAIN_PREFIX, picture.file.url)

                                # result = requests.get(image_url)

                                # img_temp = NamedTemporaryFile(delete=True)
                                # img_temp.write(result.content)
                                # img_temp.flush()
                                img_temp = picture.file
                            except Exception as e:
                                # print e
                                logger.exception("error fetching file -%s" % image_url)
                                # pass
                                # raise e
                                # not able to fetch image from url

                elif field == "image_url2":
                    image_url2_slug = None
                    image_url2 = None
                    img_temp2 = None
                    fetch_image2 = False

                    if value and not error_in_row:
                        # TODO: images will be in filesystem
                        # read image from filesystem and save upload
                        # instead of from the internet
                        image_url2_slug = value
                        if slug in prod_dict:
                            product = prod_dict[slug]
                            if product and image_url2_slug != product.image2_slug:
                                fetch_image2 = True
                        else:
                            fetch_image2 = True

                        if fetch_image2 and image_url2_slug in picture_dict and picture_dict[image_url2_slug]:

                            picture = None
                            picture = picture_dict[image_url2_slug]

                            try:
                                # print image_url2_slug

                                image_url2 = "%s%s" % (DOMAIN_PREFIX, picture.file.url)

                                # result = requests.get(image_url2)

                                # img_temp2 = NamedTemporaryFile(delete=True)
                                # img_temp2.write(result.content)
                                # img_temp2.flush()
                                img_temp2 = picture.file
                            except Exception as e:
                                # print e
                                logger.exception("error fetching file -%s" % image_url2)
                                # pass
                                # raise e
                                # not able to fetch image from url

                elif field == "image_url3":

                    image_url3_slug = None
                    image_url3 = None
                    img_temp3 = None
                    fetch_image3 =False

                    if value and not error_in_row:
                        # TODO: images will be in filesystem
                        # read image from filesystem and save upload
                        # instead of from the internet
                        image_url3_slug = value
                        if slug in prod_dict:
                            product = prod_dict[slug]
                            if product and image_url3_slug != product.image3_slug:
                                fetch_image3 = True
                        else:
                            fetch_image3 = True
                        if fetch_image3 and image_url3_slug in picture_dict and picture_dict[image_url3_slug]:

                            picture = None
                            picture = picture_dict[image_url3_slug]

                            try:
                                # print image_url3_slug

                                image_url3 = "%s%s" % (DOMAIN_PREFIX, picture.file.url)

                                # result = requests.get(image_url3)

                                # img_temp3 = NamedTemporaryFile(delete=True)
                                # img_temp3.write(result.content)
                                # img_temp3.flush()
                                img_temp3 = picture.file
                            except Exception as e:
                                # print e
                                logger.exception("error fetching file -%s" % image_url3)
                                # pass
                                # raise e
                                # not able to fetch image from url

                elif field == "image_url4":
                    image_url4_slug = None
                    image_url4 = None
                    img_temp4 = None
                    fetch_image4 = False

                    if value and not error_in_row:
                        # TODO: images will be in filesystem
                        # read image from filesystem and save upload
                        # instead of from the internet
                        image_url4_slug = value
                        if slug in prod_dict:
                            product = prod_dict[slug]
                            if product and image_url4_slug != product.image4_slug :
                                fetch_image4 = True
                        else:
                            fetch_image4 = True

                        if fetch_image4 and image_url4_slug in picture_dict and picture_dict[image_url4_slug]:
                            picture = None
                            picture = picture_dict[image_url4_slug]

                            try:
                                # print image_url4_slug

                                image_url4 = "%s%s" % (DOMAIN_PREFIX, picture.file.url)

                                # result = requests.get(image_url4)

                                # img_temp4 = NamedTemporaryFile(delete=True)
                                # img_temp4.write(result.content)
                                # img_temp4.flush()
                                img_temp4 = picture.file
                            except Exception as e:
                                # print e
                                logger.exception("error fetching file -%s" % image_url4)
                                # pass
                                # raise e
                                # not able to fetch image from url
                


                elif field == "prod_id":
                    if value:
                        # pic = Picture.objects.all()

                        # picture = []
                        # for i in pic:
                        #     print((i.title).split("."))
                        #     data = (i.title).split(".")
                        #     print(data[0])
                        #     data = picture.append(data[0])




                        prod_id = value
                        # print(prod_id, "uuuuuuuu")
                        # if str(prod_id) in picture:
                        #     data = Picture.objects.get(title__startswith=prod_id) 
                        #     pro = Product.objects.filter(prod_id=prod_id)
                        #     pro.image = data.file
                            
                        #     pro.save()
                        #     print('successfully saved image ')
                        #     print(pro.image, pro.id, pro.prod_id)


                                # if settimgs.PRODUCT_UNIQUE == "PROD_ID":
                                #     prod_id = prod_id
                                #     print(prod_id,"kkkkk")
                                #     if str(prod_id) in pic_dict.keys():
                                #         img_file = pic_dict.get(str(prod_id), None)
                                #         product.image = img_file
                                #     # elif "%s_1" %(prod_id) in pic_dict.keys():
                                #     #     img_file = pic_dict.get("%s_1" %(prod_id), None)
                                #     #     product.image = img_file
                                #     elif "%s_2" %(prod_id) in pic_dict.keys():
                                #         img_file = pic_dict.get("%s_2" %(prod_id), None)
                                #         print(img_file,"iii")
                                #         product.image2 = img_file
                                #     elif "%s_3" %(prod_id) in pic_dict.keys():
                                #         img_file = pic_dict.get("%s_3" %(prod_id), None)
                                #         product.image3 = img_file
                                #     elif "%s_4" %(prod_id) in pic_dict.keys():
                                #         img_file = pic_dict.get("%s_4" %(prod_id), None)
                                #         product.image4 = img_file
                                #     else:
                                #         pass
                                #     product.save()



                    else:
                        if settings.PRODUCT_UNIQUE == "PROD_ID":
                            error_in_row = True
                            record_error += "Please Enter Product Id ! ;"
                            

                elif field == "brand_abrv":
                    brand_abrv = value

                else:

                    attr_slug = None
                    attr = None
                    prod_attr = None
                    # field
                    # treat rest as product attributes
                    attr_slug = slugify(force_text(field))
                    if attr_slug in attr_cache and attr_cache[attr_slug]:
                        attr = attr_cache[attr_slug]
                    else:

                        error_in_row = True
                        record_error += "attribute -%s does not exist ! ;" % attr_slug

                        attr_cache[attr_slug] = attr

                    if value and attr:
                        prod_attr = app.ProductAttribute(attribute=attr, value=value)
                        product_attributes.append(prod_attr)
                        product_attr_list.append({'attr':attr,'value':value})

            if name and not error_in_row:
                try:

                    # import pdb; pdb.set_trace()
                    # TODO:
                    # if product already exists update it
                    # else create it
                    if PRODUCT_UNIQUE == "PROD_ID" and prod_id in prod_id_dict:
                        current_prod_id_list.append(prod_id)
                         # update only image details as of now *********
                        # now update takes some other fields (description, detail_description, manufacturer, brand,
                        # technical_sheet_filepath, brochure_url, directions_for_use_url, tax_class, weight_in_grams,
                        # is_base_product, is_a_product_variant, base_product, sku, hsn_code, meta_keywords,
                        # meta_description, and categories, intra_state_taxes, inter_state_taxes)
                        logger.error("updating Product with PROD_ID")
                        print("updating Product with PROD_ID")
                        category_updated = False
                        inter_state_taxes_updated = False
                        intra_state_taxes_updated = False
                        product = prod_id_dict[prod_id]
                        if product:
                            update_fields = []

                            if name:
                                print(name)
                                product.title = name
                                update_fields.append('title')

                            if description:
                                product.description = description
                                update_fields.append('description')
                            if bar_code:
                                product.bar_code = bar_code
                                update_fields.append('bar_code')

                            if detail_description:
                                product.detail_description = detail_description
                                update_fields.append('detail_description')
                            if manufacturer:
                                product.manufacturer = manufacturer
                                update_fields.append('manufacturer')
                            if brand_info:
                                product.brand_info = brand_info
                                update_fields.append('brand_info')
                            if brand:
                                product.brand = brand
                                update_fields.append('brand')
                            if technical_sheet_filepath:
                                product.technical_sheet_filepath = technical_sheet_filepath
                                update_fields.append('technical_sheet_filepath')
                            if brochure_url:
                                product.brochure_url = brochure_url
                                update_fields.append('brochure_url')
                            if directions_for_use_url:
                                product.directions_for_use_url = directions_for_use_url
                                update_fields.append('directions_for_use_url')
                            if tax_class:
                                product.tax_class = tax_class
                                update_fields.append('tax_class')
                            if weight_in_grams:
                                product.weight_in_grams = weight_in_grams
                                update_fields.append('weight_in_grams')
                            if is_base_product:
                                product.is_base_product = is_base_product
                                update_fields.append('is_base_product')
                            if cod_not_applicable:
                                product.cod_not_applicable = cod_not_applicable
                                update_fields.append('cod_not_applicable')
                            else:
                                product.cod_not_applicable = cod_not_applicable
                                update_fields.append('cod_not_applicable')
                            if is_a_product_variant:
                                product.is_a_product_variant = is_a_product_variant
                                update_fields.append('is_a_product_variant')
                            if base_product:
                                product.base_product = base_product
                                update_fields.append('base_product')
                            if sku:
                                product.sku = sku
                                update_fields.append('sku')
                            if hsn_code:
                                product.hsn_code = hsn_code
                                update_fields.append('hsn_code')
                            if meta_keywords:
                                product.meta_keywords = meta_keywords
                                update_fields.append('meta_keywords')
                            if meta_description:
                                product.meta_description = meta_description
                                update_fields.append('meta_description')
                            if image_url_slug:
                                product.image1_slug = image_url_slug
                                update_fields.append('image1_slug')
                            if image_url2_slug:
                                product.image2_slug = image_url2_slug
                                update_fields.append('image2_slug')
                            if image_url3_slug:
                                product.image3_slug = image_url3_slug
                                update_fields.append('image3_slug')
                            if image_url4_slug:
                                product.image4_slug = image_url4_slug
                                update_fields.append('image4_slug')

                            if cats:
                                ecats = []
                                nonecats = []
                                objs = app.ProductCategories.objects.filter(product=product).filter(Q(category__in=cats))
                                for c in cats:
                                    if objs:
                                        if objs.filter(category=c).exists():
                                            ecats.append(c)
                                        else:
                                            nonecats.append(c)
                                    else:
                                        nonecats.append(c)
                                # print "Existing cats : ", ecats

                                notexistcats =app.ProductCategories.objects.filter(product=product).filter(
                                    ~Q(category__in=cats))
                                if notexistcats:
                                    # print "Not-Exist in cats : ", notexistcats
                                    notexistcats.delete()
                                    category_updated = True
                                for c in nonecats:
                                    # print "Non-Exist Category : ", c
                                    app.ProductCategories.objects.create(product=product, category=c)
                                    category_updated = True

                            if intra_state_taxes:
                                etaxes = []
                                nonetaxes = []
                                objs = app.IntraStateTax.objects.filter(product=product).filter(
                                    Q(tax_class__in=intra_state_taxes))
                                for t in intra_state_taxes:
                                    if objs:
                                        if objs.filter(tax_class=t).exists():
                                            etaxes.append(t)
                                        else:
                                            nonetaxes.append(t)
                                    else:
                                        nonetaxes.append(t)
                                # print "Existing taxes : ", etaxes

                                notexisttaxes = app.IntraStateTax.objects.filter(product=product).filter(
                                    ~Q(tax_class__in=intra_state_taxes))
                                if notexisttaxes:
                                    # print "Not-Exist in taxes : ", notexisttaxes
                                    notexisttaxes.delete()
                                    intra_state_taxes_updated = True
                                for t in nonetaxes:
                                    # print "Non-Exist Category : ", t
                                    app.IntraStateTax.objects.create(product=product, tax_class=t)
                                    intra_state_taxes_updated = True

                            if inter_state_taxes:
                                etaxes = []
                                nonetaxes = []
                                objs = app.InterStateTax.objects.filter(product=product).filter(
                                    Q(tax_class__in=inter_state_taxes))
                                for t in inter_state_taxes:
                                    if objs:
                                        if objs.filter(tax_class=t).exists():
                                            etaxes.append(t)
                                        else:
                                            nonetaxes.append(t)
                                    else:
                                        nonetaxes.append(t)
                                # print "Existing taxes : ", etaxes

                                notexisttaxes = app.InterStateTax.objects.filter(product=product).filter(
                                    ~Q(tax_class__in=inter_state_taxes))
                                if notexisttaxes:
                                    # print "Not-Exist in taxes : ", notexisttaxes
                                    notexisttaxes.delete()
                                    inter_state_taxes_updated = True
                                for t in nonetaxes:
                                    # print "Non-Exist Category : ", t
                                    app.InterStateTax.objects.create(product=product, tax_class=t)
                                    inter_state_taxes_updated = True

                            if len(product_attr_list) > 0:
                                eattr = []
                                noneattr = []
                                notexistattrs = None
                                for c in product_attr_list:
                                    objs = app.ProductAttribute.objects.filter(product=product,attribute=c.get('attr'))
                                    if objs:
                                        if objs.filter(attribute=c.get('attr')).exists():
                                            objs.update(value=c.get('value'))
                                            eattr.append(c)
                                        else:
                                            noneattr.append(c)
                                    else:
                                        noneattr.append(c)
                                # print "Existing product_attributes : ", eattr

                                    notexistattrs =app.ProductAttribute.objects.filter(product=product).filter(
                                        ~Q(attribute=c.get('attr')))
                                if notexistattrs:
                                    # print "Not-Exist in product_attr_list : ", notexistattrs
                                    notexistattrs.delete()
                                    attribute_updated = True
                                # print(noneattr,'noneattr')
                                for c in noneattr:
                                    # print "Non-Exist attribute : ", c
                                    app.ProductAttribute.objects.create(product=product, attribute=c.get('attr'),value=c.get('value'))
                                    attribute_updated = True

                            if image_url and img_temp:
                                product.image.save(
                                    "image.jpg", File(img_temp), save=True)
                                # update_fields.append('image')

                            if image_url2 and img_temp2:
                                product.image2.save(
                                    "image2.jpg", File(img_temp2), save=True)
                                # update_fields.append('image2')

                            if image_url3 and img_temp3:
                                product.image3.save(
                                    "image3.jpg", File(img_temp3), save=True)
                                # update_fields.append('image3')

                            if image_url4 and img_temp4:
                                product.image4.save(
                                    "image4.jpg", File(img_temp4), save=True)
                                # update_fields.append('image4')
                            if prod_id:
                                product.prod_id = prod_id
                                update_fields.append('prod_id')

                                if settings.PRODUCT_UNIQUE == "PROD_ID":
                                    prod_id = prod_id
                                    # print(prod_id,"kkkkk")
                                    if str(prod_id) in pic_dict.keys():
                                        img_file = pic_dict.get(str(prod_id), None)
                                        product.image = img_file
                                    # elif "%s_1" %(prod_id) in pic_dict.keys():
                                    #     img_file = pic_dict.get("%s_1" %(prod_id), None)
                                    #     product.image = img_file
                                    if "%s_2" %(prod_id) in pic_dict.keys():
                                        # print('balaaaaa')
                                        img_file = pic_dict.get("%s_2" %(prod_id), None)
                                        # print(img_file,"iii")
                                        product.image2 = img_file
                                    if "%s_3" %(prod_id) in pic_dict.keys():
                                        img_file = pic_dict.get("%s_3" %(prod_id), None)
                                        product.image3 = img_file
                                    if "%s_4" %(prod_id) in pic_dict.keys():
                                        img_file = pic_dict.get("%s_4" %(prod_id), None)
                                        product.image4 = img_file
                                    else:
                                        pass
                                    product.save()






                            if sku:
                                product.brand_abrv = brand_abrv
                                update_fields.append('brand_abrv')


                            if description or detail_description or manufacturer or brand or technical_sheet_filepath \
                                    or brochure_url or directions_for_use_url or tax_class or weight_in_grams\
                                    or is_base_product or cod_not_applicable or is_a_product_variant or base_product \
                                    or sku or hsn_code or meta_keywords or meta_description or brand_info \
                                    or category_updated or inter_state_taxes_updated or intra_state_taxes_updated \
                                    or img_temp or img_temp2 or img_temp3 or img_temp4 or prod_id or brand_abrv:
                                product.save(update_fields=update_fields)
                                objects_added_modified += 1

                    elif PRODUCT_UNIQUE == "PRODUCT" and slug in prod_dict:
                        # update only image details as of now *********
                        # now update takes some other fields (description, detail_description, manufacturer, brand,
                        # technical_sheet_filepath, brochure_url, directions_for_use_url, tax_class, weight_in_grams,
                        # is_base_product, is_a_product_variant, base_product, sku, hsn_code, meta_keywords,
                        # meta_description, and categories, intra_state_taxes, inter_state_taxes)
                        logger.error("updating Product with PRODUCT TITLE")
                        category_updated = False
                        inter_state_taxes_updated = False
                        intra_state_taxes_updated = False
                        product = prod_dict[slug]
                        if product:
                            update_fields = []

                            if description:
                                product.description = description
                                update_fields.append('description')
                            if bar_code:
                                product.bar_code = bar_code
                                update_fields.append('bar_code')

                            if detail_description:
                                product.detail_description = detail_description
                                update_fields.append('detail_description')
                            if manufacturer:
                                product.manufacturer = manufacturer
                                update_fields.append('manufacturer')
                            if brand_info:
                                product.brand_info = brand_info
                                update_fields.append('brand_info')
                            if brand:
                                product.brand = brand
                                update_fields.append('brand')
                            if technical_sheet_filepath:
                                product.technical_sheet_filepath = technical_sheet_filepath
                                update_fields.append('technical_sheet_filepath')
                            if brochure_url:
                                product.brochure_url = brochure_url
                                update_fields.append('brochure_url')
                            if directions_for_use_url:
                                product.directions_for_use_url = directions_for_use_url
                                update_fields.append('directions_for_use_url')
                            if tax_class:
                                product.tax_class = tax_class
                                update_fields.append('tax_class')
                            if weight_in_grams:
                                product.weight_in_grams = weight_in_grams
                                update_fields.append('weight_in_grams')
                            if is_base_product:
                                product.is_base_product = is_base_product
                                update_fields.append('is_base_product')
                            if cod_not_applicable:
                                product.cod_not_applicable = cod_not_applicable
                                update_fields.append('cod_not_applicable')
                            else:
                                product.cod_not_applicable = cod_not_applicable
                                update_fields.append('cod_not_applicable')
                            if is_a_product_variant:
                                product.is_a_product_variant = is_a_product_variant
                                update_fields.append('is_a_product_variant')
                            if base_product:
                                product.base_product = base_product
                                update_fields.append('base_product')
                            if sku:
                                product.sku = sku
                                update_fields.append('sku')
                            if hsn_code:
                                product.hsn_code = hsn_code
                                update_fields.append('hsn_code')
                            if meta_keywords:
                                product.meta_keywords = meta_keywords
                                update_fields.append('meta_keywords')
                            if meta_description:
                                product.meta_description = meta_description
                                update_fields.append('meta_description')
                            if image_url_slug:
                                product.image1_slug = image_url_slug
                                update_fields.append('image1_slug')
                            if image_url2_slug:
                                product.image2_slug = image_url2_slug
                                update_fields.append('image2_slug')
                            if image_url3_slug:
                                product.image3_slug = image_url3_slug
                                update_fields.append('image3_slug')
                            if image_url4_slug:
                                product.image4_slug = image_url4_slug
                                update_fields.append('image4_slug')

                            if cats:
                                ecats = []
                                nonecats = []
                                objs = app.ProductCategories.objects.filter(product=product).filter(Q(category__in=cats))
                                for c in cats:
                                    if objs:
                                        if objs.filter(category=c).exists():
                                            ecats.append(c)
                                        else:
                                            nonecats.append(c)
                                    else:
                                        nonecats.append(c)
                                # print "Existing cats : ", ecats

                                notexistcats =app.ProductCategories.objects.filter(product=product).filter(
                                    ~Q(category__in=cats))
                                if notexistcats:
                                    # print "Not-Exist in cats : ", notexistcats
                                    notexistcats.delete()
                                    category_updated = True
                                for c in nonecats:
                                    # print "Non-Exist Category : ", c
                                    app.ProductCategories.objects.create(product=product, category=c)
                                    category_updated = True

                            if intra_state_taxes:
                                etaxes = []
                                nonetaxes = []
                                objs = app.IntraStateTax.objects.filter(product=product).filter(
                                    Q(tax_class__in=intra_state_taxes))
                                for t in intra_state_taxes:
                                    if objs:
                                        if objs.filter(tax_class=t).exists():
                                            etaxes.append(t)
                                        else:
                                            nonetaxes.append(t)
                                    else:
                                        nonetaxes.append(t)
                                # print "Existing taxes : ", etaxes

                                notexisttaxes = app.IntraStateTax.objects.filter(product=product).filter(
                                    ~Q(tax_class__in=intra_state_taxes))
                                if notexisttaxes:
                                    # print "Not-Exist in taxes : ", notexisttaxes
                                    notexisttaxes.delete()
                                    intra_state_taxes_updated = True
                                for t in nonetaxes:
                                    # print "Non-Exist Category : ", t
                                    app.IntraStateTax.objects.create(product=product, tax_class=t)
                                    intra_state_taxes_updated = True

                            if inter_state_taxes:
                                etaxes = []
                                nonetaxes = []
                                objs = app.InterStateTax.objects.filter(product=product).filter(
                                    Q(tax_class__in=inter_state_taxes))
                                for t in inter_state_taxes:
                                    if objs:
                                        if objs.filter(tax_class=t).exists():
                                            etaxes.append(t)
                                        else:
                                            nonetaxes.append(t)
                                    else:
                                        nonetaxes.append(t)
                                # print "Existing taxes : ", etaxes

                                notexisttaxes = app.InterStateTax.objects.filter(product=product).filter(
                                    ~Q(tax_class__in=inter_state_taxes))
                                if notexisttaxes:
                                    # print "Not-Exist in taxes : ", notexisttaxes
                                    notexisttaxes.delete()
                                    inter_state_taxes_updated = True
                                for t in nonetaxes:
                                    # print "Non-Exist Category : ", t
                                    app.InterStateTax.objects.create(product=product, tax_class=t)
                                    inter_state_taxes_updated = True

                            if len(product_attr_list) > 0:
                                eattr = []
                                noneattr = []
                                notexistattrs = None
                                for c in product_attr_list:
                                    objs = app.ProductAttribute.objects.filter(product=product,attribute=c.get('attr'))
                                    if objs:
                                        if objs.filter(attribute=c.get('attr')).exists():
                                            objs.update(value=c.get('value'))
                                            eattr.append(c)
                                        else:
                                            noneattr.append(c)
                                    else:
                                        noneattr.append(c)
                                # print "Existing product_attributes : ", eattr

                                    notexistattrs =app.ProductAttribute.objects.filter(product=product).filter(
                                        ~Q(attribute=c.get('attr')))
                                if notexistattrs:
                                    # print "Not-Exist in product_attr_list : ", notexistattrs
                                    notexistattrs.delete()
                                    attribute_updated = True
                                # print(noneattr,'noneattr')
                                for c in noneattr:
                                    # print "Non-Exist attribute : ", c
                                    app.ProductAttribute.objects.create(product=product, attribute=c.get('attr'),value=c.get('value'))
                                    attribute_updated = True

                            if image_url and img_temp:
                                product.image.save(
                                    "image.jpg", File(img_temp), save=True)
                                # update_fields.append('image')

                            if image_url2 and img_temp2:
                                product.image2.save(
                                    "image2.jpg", File(img_temp2), save=True)
                                # update_fields.append('image2')

                            if image_url3 and img_temp3:
                                product.image3.save(
                                    "image3.jpg", File(img_temp3), save=True)
                                # update_fields.append('image3')

                            if image_url4 and img_temp4:
                                product.image4.save(
                                    "image4.jpg", File(img_temp4), save=True)
                                # update_fields.append('image4')
                            if prod_id:
                                product.prod_id = prod_id
                                update_fields.append('prod_id')

                                if settings.PRODUCT_UNIQUE == "PROD_ID":
                                    prod_id = prod_id
                                    # print(prod_id,"kkkkk")
                                    if str(prod_id) in pic_dict.keys():
                                        img_file = pic_dict.get(str(prod_id), None)
                                        product.image = img_file
                                    # elif "%s_1" %(prod_id) in pic_dict.keys():
                                    #     img_file = pic_dict.get("%s_1" %(prod_id), None)
                                    #     product.image = img_file
                                    if "%s_2" %(prod_id) in pic_dict.keys():
                                        # print('balaaaaa')
                                        img_file = pic_dict.get("%s_2" %(prod_id), None)
                                        # print(img_file,"iii")
                                        product.image2 = img_file
                                    if "%s_3" %(prod_id) in pic_dict.keys():
                                        img_file = pic_dict.get("%s_3" %(prod_id), None)
                                        product.image3 = img_file
                                    if "%s_4" %(prod_id) in pic_dict.keys():
                                        img_file = pic_dict.get("%s_4" %(prod_id), None)
                                        product.image4 = img_file
                                    else:
                                        pass
                                    product.save()






                            if sku:
                                product.brand_abrv = brand_abrv
                                update_fields.append('brand_abrv')


                            if description or detail_description or manufacturer or brand or technical_sheet_filepath \
                                    or brochure_url or directions_for_use_url or tax_class or weight_in_grams\
                                    or is_base_product or cod_not_applicable or is_a_product_variant or base_product \
                                    or sku or hsn_code or meta_keywords or meta_description or brand_info \
                                    or category_updated or inter_state_taxes_updated or intra_state_taxes_updated \
                                    or img_temp or img_temp2 or img_temp3 or img_temp4 or prod_id or brand_abrv:
                                product.save(update_fields=update_fields)
                                objects_added_modified += 1
                    else:




                        with transaction.atomic():
                            # print slug

                            # manufacturer # brand # sku # is_active # is_bestseller # is_featured
                            # quantity # detail_description # meta_keywords # meta_description
                            # image # image2 # image3 # image4
                            # image_thumbnail # image_thumbnail2 # image_thumbnail3 # image_thumbnail4
                            # image_caption # weight_in_grams # tax_class # intra_state_taxes # inter_state_taxes
                            # technical_sheet_filepath # brochure_url # directions_for_use_url
                            # stock_alert_threshold_qty # is_base_product # is_a_product_variant
                            # base_product # hsn_code
                            logger.error("Adding Product")
                            if prod_id and prod_id in current_prod_id_list:
                                # print("i came here")
                                record_error += "prod id - %s already created for %s" % (prod_id, row)
                                logger.error(record_error)
                                errors.append(record_error)
                            else:
                                product = app.Product.objects.create(
                                    title=name, slug=slug, bar_code=bar_code, description=description, detail_description=detail_description,
                                    manufacturer=manufacturer, brand_info=brand_info,
                                    technical_sheet_filepath=technical_sheet_filepath, brochure_url=brochure_url,
                                    directions_for_use_url=directions_for_use_url, tax_class=tax_class,
                                    weight_in_grams=weight_in_grams, is_base_product=is_base_product,
                                    cod_not_applicable=cod_not_applicable, is_a_product_variant=is_a_product_variant,
                                    base_product=base_product, sku=sku, hsn_code=hsn_code, meta_keywords=meta_keywords,
                                    meta_description=meta_description,image1_slug=image_url_slug,image2_slug=image_url2_slug,
                                    image3_slug=image_url3_slug,image4_slug=image_url4_slug,prod_id=prod_id,brand_abrv=brand_abrv)
                                if prod_id:
                                    # print("added [prod", prod_id)
                                    current_prod_id_list.append(prod_id)
                                if settings.PRODUCT_UNIQUE == "PROD_ID":
                                    prod_id = product.prod_id
                                    if str(prod_id) in pic_dict.keys():
                                        img_file = pic_dict.get(str(prod_id), None)
                                        product.image = img_file
                                    # elif "%s_1" %(prod_id) in pic_dict.keys():
                                    #     img_file = pic_dict.get("%s_1" %(prod_id), None)
                                    #     product.image = img_file
                                    if "%s_2" %(prod_id) in pic_dict.keys():
                                        img_file = pic_dict.get("%s_2" %(prod_id), None)
                                        product.image2 = img_file
                                    if "%s_3" %(prod_id) in pic_dict.keys():
                                        img_file = pic_dict.get("%s_3" %(prod_id), None)
                                        product.image3 = img_file
                                    if "%s_4" %(prod_id) in pic_dict.keys():
                                        img_file = pic_dict.get("%s_4" %(prod_id), None)
                                        product.image4 = img_file
                                    else:
                                        pass
                                    product.save()




                                for cat in cats:
                                    app.ProductCategories.objects.create(product=product, category=cat)

                                for t in intra_state_taxes:
                                    app.IntraStateTax.objects.create(product=product, tax_class=t)
                                for t in inter_state_taxes:
                                    app.InterStateTax.objects.create(product=product, tax_class=t)


                                if image_url and img_temp:
                                    product.image.save(
                                        "image.jpg", File(img_temp), save=True)
                                    # product.save()
                                if image_url2 and img_temp2:
                                    product.image2.save(
                                        "image2.jpg", File(img_temp2), save=True)
                                    # product.save()
                                if image_url3 and img_temp3:
                                    product.image3.save(
                                        "image3.jpg", File(img_temp3), save=True)
                                    # product.save()
                                if image_url4 and img_temp4:
                                    product.image4.save(
                                        "image4.jpg", File(img_temp4), save=True)
                                    # product.save()

                                if img_temp or img_temp2 or img_temp3 or img_temp4:
                                    product.save()

                                # attach product
                                if len(product_attributes) > 0:
                                    for prodattr in product_attributes:
                                        # print product
                                   
                                        product.attributes.add(prodattr, bulk=False)
                                        # product.productattribute_set.add(prodattr, bulk=False)
                                # if field == "prod_id":
                                #     if value:
                                #         prod_id = value
                                #         print(prod_id, "tttttt")
                                #         pic = Picture.objects.all()

                                #         picture = []
                                #         for i in pic:
                                #             print((i.title).split("."))
                                #             data = (i.title).split(".")
                                #             print(data[0])
                                #             data = picture.append(data[0])




                                #         prod_id = value
                                #         print(prod_id, "uuuuuuuu")
                                #         if str(prod_id) in picture:
                                #             data = Picture.objects.get(title__startswith=prod_id) 
                                #             pro = Product.objects.filter(prod_id=prod_id)
                                #             pro.image = data.file
                                            
                                #             pro.save()
                                #             print('successfully saved image ')
                                #             print(pro.image, pro.id, pro.prod_id)




                                objects_added_modified += 1

                                prod_dict[slug] = product
                                # if slug in product_saved_dict:
                                #     pass
                                # else:
                                #     product_saved_dict[slug] = product

                except Exception as e:
                    # record_error +=  "error -%s while importing record-%s" % (e,  json.dumps(row))
                    record_error += "error -%s while importing record-%s" % (e, row)
                    errors.append(record_error)

            else:
                # record_error +=  "not able to import record - %s" % json.dumps(row)
                record_error += "not able to import record - %s" % row
                errors.append(record_error)

    message = "%s records added / updated." % objects_added_modified

    return (errors, message)


def import_inventory(file, vendor):
    # import pdb; pdb.set_trace()
    # this tuple will be returned
    errors = []
    message = None
    record_error = ''
    error_in_row = False
    objects_added_modified = 0
    # ******************

    # reader = csv.reader(file)
    csvfile = file.read().decode('utf-8')
    reader = csv.reader(io.StringIO(csvfile), delimiter=',')

    # build a dictionary of products by slug
    if settings.ECOMM_COUNTRY == "UK":
        prod_qs = Product.objects.filter(vendor__slug=vendor.slug)
    else:
        prod_qs = Product.objects.all()
    prod_dict = dict([(prod.slug, prod) for prod in prod_qs])
    prod_id_dict = dict([(prod.prod_id, prod) for prod in prod_qs])

    # build a dictionary of current vendors products by product slug
    vendor_prod_qs = VendorProduct.objects.select_related('product').filter(vendor__slug=vendor.slug)
    vendor_prod_dict = dict([(vendor_prod.product.slug, vendor_prod) for vendor_prod in vendor_prod_qs])
    vendor_prod_id_dict = dict([(vendor_prod.product.prod_id, vendor_prod) for vendor_prod in vendor_prod_qs])

    # build vendor product vp_stock_dict *****
    stock_qs = ProductStockRecord.objects.filter(
        vendor_product__vendor__slug=vendor.slug, quantity__gt=F('allocated_quantity')) \
        .order_by('vendor_product_id', '-created')

    vp_stock_dict = {}
    stock_records = []
    vp_id = ""
    for stock in stock_qs:
        vp_id = str(stock.vendor_product_id)
        if vp_id in vp_stock_dict:
            stock_records = vp_stock_dict[vp_id]
            stock_records.append(stock)

        else:
            stock_records = []
            stock_records.append(stock)
            vp_stock_dict[vp_id] = stock_records

    columnDict = {}
    mydict = {}
    for row in reader:
        index = 0

        record_error = ''
        error_in_row = False

        if row[0] == "header_row":
            # row contains header

            # build a column-index dictionary
            for column in row:
                # ignore first column
                if index == 0:
                    pass
                else:
                    columnDict[column] = index

                index += 1

        else:
            # rows contain products
            if vendor:

                # read a row
                dataDict = {}
                for data in row:
                    # ignore first column
                    if index == 0:
                        pass
                    else:
                        dataDict[index] = data

                    index += 1

                vendor_product = None
                product = None
                qty = None
                batch_number = None
                expiry_date = None
                for field, index in columnDict.items():

                    value = dataDict[index]

                    # read category
                    if field == "product":
                        if value:
                            if settings.PRODUCT_UNIQUE == "PROD_ID":
                            # enter product id in product column
                                prod_id = value
                                print(prod_id)
                                if prod_id in prod_id_dict:
                                    try:
                                        product = prod_id_dict[prod_id]
                                    except:
                                        product = prod_id_dict[prod_id]

                                    if product.prod_id in vendor_prod_id_dict:
                                        vendor_product = vendor_prod_id_dict[product.prod_id]
                                    else:
                                        pass
                                        # vendor_product= VendorProduct.objects.create(vendor=vendor, product=product)

                                else:
                                    # we shd not be creating a product here
                                    # product=Product.objects.create(slug=product_slug, name= value, vendor=vendor, description= value)
                                    record_error += "product with product id -%s does not exist ! ;" % prod_id
                                    error_in_row = True
                                
                            else:
                            # enter product title in product column

                                vendor_product = None
                                product_slug = None
                                product_slug = slugify(force_text(value))

                                slug_str = "%s %s " % (value,vendor.slug)
                                p_slug = slugify(force_text(slug_str))

                                if product_slug in prod_dict or p_slug in prod_dict:
                                    try:
                                        product = prod_dict[p_slug]
                                    except:
                                        product = prod_dict[product_slug]

                                    if product.slug in vendor_prod_dict:
                                        vendor_product = vendor_prod_dict[product.slug]
                                    else:
                                        vendor_product = VendorProduct.objects.create(vendor=vendor, product=product)
                                        vendor_prod_dict[product.slug] = vendor_product
                                else:
                                    # we shd not be creating a product here
                                    # product=Product.objects.create(slug=product_slug, name= value, vendor=vendor, description= value)
                                    record_error += "product -%s does not exist ! ;" % product_slug
                                    error_in_row = True

                    elif field == "qty":
                        if value:
                            qty = value
                    elif field == "batch_number":
                        if value:
                            batch_number = value
                    elif field == "expiry_date":
                        if value:
                            try:
                                # datetime.datetime.strptime(value, "%Y-%m-%d").date()
                                expiry_date = datetime.datetime.strptime(value, "%Y-%m-%d").date()
                            except Exception as e:
                                record_error += "expiry_date -%s is not in format - yyyy-mm-dd ! ;" % value
                                error_in_row = True

                if qty and vendor_product and not error_in_row:
                    try:

                        if str(vendor_product.id) in vp_stock_dict:
                            # update stock summary ****

                            ProductStockSummary.objects.filter(vendor_product_id=vendor_product.id) \
                                .update(quantity=int(qty))

                            # stock records are existing, so update ****
                            stock_records = vp_stock_dict[str(vendor_product.id)]

                            first_rec = stock_records[0]

                            # update first record***
                            if first_rec:
                                first_rec.quantity = int(qty)
                                first_rec.allocated_quantity = 0
                                first_rec.batch_number = batch_number
                                first_rec.expiry_date = expiry_date
                                first_rec.save()

                            # zero out other records ****
                            if len(stock_records) > 1:

                                for stock_rec in stock_records[1:]:
                                    stock_rec.quantity = 0
                                    stock_rec.allocated_quantity = 0
                                    stock_rec.save()

                        else:
                            # no stock records at all,so create new records
                            ProductStockRecord.objects.create(
                                vendor_product=vendor_product, quantity=int(qty),
                                batch_number=batch_number, expiry_date=expiry_date)

                        objects_added_modified += 1
                    except Exception as e:
                        # raise e
                        # record_error +=  "error -%s while importing record-%s" % (e,  json.dumps(row))
                        record_error += "error -%s while importing record-%s" % (e, row)
                        errors.append(record_error)

                else:
                    record_error += "not able to import record - %s" % row
                    errors.append(record_error)

    message = "%s records added." % objects_added_modified
    return (errors, message)


def import_vendor_price(file, vendor):
    # this tuple will be returned -( errors, message)
    errors = []
    message = None
    record_error = ''
    error_in_row = False
    objects_added_modified = 0
    # ******************

    # build a dictionary of products by slug
    # prod_qs = Product.objects.all()
    if settings.ECOMM_COUNTRY == "UK":
        prod_qs = Product.objects.filter(vendor__slug=vendor.slug)
    else:
        prod_qs = Product.objects.all()

    prod_dict = dict([(prod.slug, prod) for prod in prod_qs])
    prod_id_dict = dict([(prod.prod_id, prod) for prod in prod_qs])

    # build a dictionary of current vendors products by product slug
    # pr = Product.objects.filter(vendor=vendor).delete()
    # raise Exception('delete')
    vendor_prod_qs = VendorProduct.objects.select_related('product').filter(vendor__slug=vendor.slug)
    vendor_prod_dict = dict([(vendor_prod.product.slug, vendor_prod) for vendor_prod in vendor_prod_qs])
    vendor_prod_id_dict = dict([(vendor_prod.product.prod_id, vendor_prod) for vendor_prod in vendor_prod_qs])

    # customer category pricing ***
    cust_cats = CustomerCategory.objects.all()
    cust_cat_dict = dict([(c.slug, c) for c in cust_cats])
    cust_cat_pricing_qs = CustomerCategoryPricing.objects.all().select_related('vendor_product')
    cust_cat_pricing_dict_ex = {}
    for p in cust_cat_pricing_qs:
        cust_cat_pricing_dict_ex[p.vendor_product.id] = p

    # reader = csv.reader(file)
    csvfile = file.read().decode('utf-8')
    reader = csv.reader(io.StringIO(csvfile), delimiter=',')

    mydict = {}
    columnDict = {}
    for row in reader:
        index = 0

        record_error = ''
        error_in_row = False

        if row[0] == "header_row":
            # row contains header

            # build a column-index dictionary
            for column in row:
                if index == 0:
                    pass
                    # ignore first column
                else:
                    columnDict[column] = index

                index += 1

        else:
            # rows contain products
            if vendor:

                # read a row
                dataDict = {}
                for data in row:
                    if index == 0:
                        pass
                    else:
                        dataDict[index] = data

                    index += 1

                product = None
                price_incl_tax = decimal.Decimal(0)
                price_excl_tax = decimal.Decimal(0)
                discount_percent = decimal.Decimal(0)
                vendor_product = None
                sku = None
                threshold_qty = None
                cust_cat_pricing_dict = {}
                for field, index in columnDict.items():

                    value = dataDict[index]

                    # read product
                    if field == "product":
                        # print(product)
                        if value:
                            if settings.PRODUCT_UNIQUE == "PROD_ID":
                            # enter product id in product column
                                prod_id = value
                                print(prod_id)
                                if prod_id in prod_id_dict:
                                    try:
                                        product = prod_id_dict[prod_id]
                                    except:
                                        product = prod_id_dict[prod_id]

                                    if product.prod_id in vendor_prod_id_dict:
                                        vendor_product = vendor_prod_id_dict[product.prod_id]
                                    else:
                                        pass
                                        # vendor_product= VendorProduct.objects.create(vendor=vendor, product=product)

                                else:
                                    # we shd not be creating a product here
                                    # product=Product.objects.create(slug=product_slug, name= value, vendor=vendor, description= value)
                                    record_error += "product with product id -%s does not exist ! ;" % prod_id
                                    error_in_row = True

                            else:
                            # enter product title in product column

                                product_slug = None
                                product_slug = slugify(force_text(value))
                                slug_str = "%s %s " % (value,vendor.slug)
                                p_slug = slugify(force_text(slug_str))
                                if product_slug in prod_dict or p_slug in prod_dict:
                                    try:
                                        product = prod_dict[p_slug]
                                    except:
                                        product = prod_dict[product_slug]

                                    if product.slug in vendor_prod_dict:
                                        vendor_product = vendor_prod_dict[product.slug]
                                    else:
                                        pass
                                        # vendor_product= VendorProduct.objects.create(vendor=vendor, product=product)

                                else:
                                    # we shd not be creating a product here
                                    # product=Product.objects.create(slug=product_slug, name= value, vendor=vendor, description= value)
                                    record_error += "product -%s does not exist ! ;" % product_slug
                                    error_in_row = True

                    elif field == "discount_percent":
                        if value:
                            discount_percent = round_decimal(decimal.Decimal(value))

                    elif field == "price_incl_tax":
                        if value:
                            price_incl_tax = round_decimal(decimal.Decimal(value))

                    elif field == "sku":
                        if value:
                            sku = value

                    elif field == "threshold_qty":
                        if value:
                            threshold_qty = value


                    elif field == "dealer_price":
                        if value:
                            dealer_price = value
                            
                    elif field == "cost_price":
                        if value:
                            cost_price = value

                    else:
                        # customer catergory pricing ***
                        
                        cust_cat_slug = cust_cat_dict.get(field, None)
                        if cust_cat_slug:
                            if value:
                                discount_percent = round_decimal(decimal.Decimal(value))
                                cust_cat_pricing_dict[cust_cat_slug.slug] = discount_percent

                        else:
                            # we shd not be creating a product here
                            # product=Product.objects.create(slug=product_slug, name= value, vendor=vendor, description= value)
                            record_error += "customer category -%s does not exist ! ;" % cust_cat_slug
                            error_in_row = True

                if product and not error_in_row:

                    try:

                        if discount_percent is None:
                            discount_percent = decimal.Decimal(0)

                        if price_incl_tax is None:
                            price_incl_tax = decimal.Decimal(0)

                        # update vendor price if it  already exists ***********
                        # else create it
                        vp_slug = None
                        with transaction.atomic():
                            if vendor_product:
                                vp_slug = vendor_product.id
                                vendor_product.discount_percent = discount_percent
                                vendor_product.price_incl_tax = price_incl_tax
                                vendor_product.price_excl_tax = decimal.Decimal(0)
                                vendor_product.sku = sku
                                vendor_product.threshold_qty = threshold_qty
                                vendor_product.dealer_price = dealer_price
                                vendor_product.cost_price = cost_price
                                vendor_product.save()
                            else:

                                vendor_product = VendorProduct.objects.create(vendor=vendor, product=product,
                                                                              discount_percent=discount_percent,
                                                                              price_excl_tax=price_excl_tax,
                                                                              price_incl_tax=price_incl_tax, sku=sku,
                                                                              threshold_qty=threshold_qty, 
                                                                              dealer_price=dealer_price,cost_price=cost_price)
                                vp_slug = vendor_product.id
                        
                        # update cust cat pricing ***
                        if cust_cat_pricing_dict:
                            for cust_cat_slug, cat_disc_percent in cust_cat_pricing_dict.items():
                                if cat_disc_percent > decimal.Decimal(0):
                                    p = cust_cat_pricing_dict_ex.get(vp_slug, None)
                                    if p:
                                        p.discount_percent = cat_disc_percent
                                        p.save()
                                    else:
                                        assert cust_cat_dict.get(cust_cat_slug, None)
                                        p = CustomerCategoryPricing.objects.create(vendor_product=vendor_product,
                                                                                   discount_percent=cat_disc_percent,
                                                                                   customer_cat=cust_cat_dict.get(
                                                                                       cust_cat_slug, None))
                                        p.save()
                                else:
                                    p = cust_cat_pricing_dict_ex.get(vp_slug, None)
                                    if p:
                                        p.discount_percent = cat_disc_percent
                                        p.save()
                                #         p.delete()

                        objects_added_modified += 1

                    except Exception as e:
                        # raise e
                        # record_error +=  "error -%s while importing record-%s" % (e,  json.dumps(row))
                        record_error += "error -%s vds while importing record-%s" % (e, row)
                        errors.append(record_error)

                else:
                    # record_error +=  "not able to import record - %s" % json.dumps(row)
                    record_error += "not able to import record - %s" % row
                    errors.append(record_error)

    message = "%s records added." % objects_added_modified
    return (errors, message)


# --------------------
def import_vendor_product_rank(file):
    # this tuple will be returned -( errors, message)
    errors = []
    message = None
    record_error = ''
    error_in_row = False
    objects_added_modified = 0
    # ******************

    # build a dictionary of products by slug
    prod_qs = Product.objects.all()
    prod_dict = dict([(prod.slug, prod) for prod in prod_qs])

    vendor_qs = Vendor.objects.all()
    vendor_dict = dict([(vendor.slug, vendor) for vendor in vendor_qs])

    # build a dictionary of current vendors products by product slug
    vendor_prod_qs = VendorProduct.objects.select_related('product').select_related('vendor').all()
    vendor_prod_dict = dict(
        [("%s-%s" % (vendor_prod.product.slug, vendor_prod.vendor.slug), vendor_prod) for vendor_prod in
         vendor_prod_qs])

    # reader = csv.reader(file)
    csvfile = file.read().decode('utf-8')
    reader = csv.reader(io.StringIO(csvfile), delimiter=',')

    mydict = {}
    columnDict = {}
    for row in reader:
        index = 0

        record_error = ''
        error_in_row = False

        if row[0] == "header_row":
            # row contains header

            # build a column-index dictionary
            for column in row:

                if index == 0:
                    pass
                    # ignore first column
                else:

                    columnDict[column] = index

                index += 1

        else:
            # rows contain products

            # read a row
            dataDict = {}
            for data in row:
                if index == 0:
                    pass
                else:
                    dataDict[index] = data

                index += 1

            product = None
            vendor = None
            vendor_product = None
            vendor_page_rank = decimal.Decimal(0)
            cat_page_rank = decimal.Decimal(0)
            brand_page_rank = decimal.Decimal(0)
            home_cat_page_rank = decimal.Decimal(0)
            home_brand_page_rank = decimal.Decimal(0)

            for field, index in columnDict.items():

                value = dataDict[index]
                if field == "vendor":

                    if value:

                        vendor_slug = None
                        vendor_slug = slugify(force_text(value))
                        vendor = vendor_dict.get(vendor_slug)

                        if vendor_slug in vendor_dict:
                            pass

                        else:
                            record_error += "vendor -%s does not exist ! ;" % vendor_slug
                            error_in_row = True
                # read product
                elif field == "product":

                    if value:

                        product_slug = None
                        product_slug = slugify(force_text(value))
                        vp_slug = slugify(force_text("%s %s" % (value, vendor_slug)))
                        if product_slug in prod_dict or vp_slug in prod_dict:
                            if product_slug in prod_dict:
                                product = prod_dict.get(product_slug)
                            else:
                                product = prod_dict.get(vp_slug)

                        else:
                            record_error += "product -%s does not exist ! ;" % product_slug
                            error_in_row = True
                
                elif field == "vendor_page_rank":
                    if value:
                        vendor_page_rank = round_decimal(decimal.Decimal(value))

                elif field == "cat_page_rank":
                    if value:
                        cat_page_rank = round_decimal(decimal.Decimal(value))

                elif field == "brand_page_rank":
                    if value:
                        brand_page_rank = round_decimal(decimal.Decimal(value))

                elif field == "home_cat_page_rank":
                    if value:
                        home_cat_page_rank = round_decimal(decimal.Decimal(value))

                elif field == "home_brand_page_rank":
                    if value:
                        home_brand_page_rank = round_decimal(decimal.Decimal(value))

            if product and vendor and not error_in_row:
                try:

                    vp_rank_rec = vendor_prod_dict.get("%s-%s" % (product.slug, vendor_slug))
                    # update vendor product  rank ***********
                    if vp_rank_rec:

                        vp_rank_rec.vendor_page_rank = vendor_page_rank
                        vp_rank_rec.cat_page_rank = cat_page_rank
                        vp_rank_rec.brand_page_rank = brand_page_rank
                        vp_rank_rec.home_cat_page_rank = home_cat_page_rank
                        vp_rank_rec.home_brand_page_rank = home_brand_page_rank
                        vp_rank_rec.save()
                        objects_added_modified += 1
                    else:
                        VendorProduct.objects.create(vendor=vendor,product=product)
                        objects_added_modified += 1
                        # pass
                except Exception as e:
                    # raise e
                    # record_error +=  "error -%s while importing record-%s" % (e,  json.dumps(row))
                    record_error += "error -%s while importing record-%s" % (e, row)
                    errors.append(record_error)

            else:
                # record_error +=  "not able to import record - %s" % json.dumps(row)
                record_error += "not able to import record - %s" % row
                errors.append(record_error)

    message = "%s records modified." % objects_added_modified
    return (errors, message)


class HsnCodeForm(forms.ModelForm):
    class Meta:
        model = HsnCode
        fields = ('chapter', 'title', 'description',)

    def __init__(self, *args, **kwargs):
        super(HsnCodeForm, self).__init__(*args, **kwargs)

        self.fields['chapter'].required = False
        self.fields['title'].required = True
        self.fields['description'].required = False


def import_hsn_codes(file,app):
    # this tuple will be returned
    errors = []
    objects_added_modified = 0
    message = None

    # ******************
    # reader = csv.DictReader(file)
    csvfile = file.read().decode('utf-8')
    reader = csv.reader(io.StringIO(csvfile), delimiter=',')

    hsns = app.HsnCode.objects.all()
    hsn_code_dict = dict([(h.slug, h) for h in hsns])

    errors_present = False
    columnDict = {}
    for row in reader:
        index = 0

        record_error = ''
        error_in_row = False

        if row[0] == "header_row":
            # row contains header

            # build a column-index dictionary
            for column in row:
                # ignore first column
                if index == 0:
                    pass
                else:
                    columnDict[column] = index

                index += 1

        else:
            # rows contain products
            # if vendor:
                # read a row
            dataDict = {}
            for data in row:
                # ignore first column
                if index == 0:
                    pass
                else:
                    dataDict[index] = data

                index += 1

            chapter = None
            title = None
            description = None
            slug = None
            for field, index in columnDict.items():
                value = dataDict[index]
                if field == "chapter":
                    if value:
                        chapter = value
                    # else:
                    #     error_in_row = True

                if field == "title":
                    if value:
                        title = value
                        slug = slugify(force_text(value))
                    else:
                        error_in_row = True


                if field == "description":
                    if value:
                        description = value

            if title and not error_in_row:
                try:
                    hsn_code = hsn_code_dict.get(slug)
                    if hsn_code:
                        hsn_code.chapter = chapter
                        hsn_code.description = description
                        hsn_code.save()
                        objects_added_modified += 1
                    else:
                        app.HsnCode.objects.create(title=title,slug=slug,chapter=chapter,description=description)
                        objects_added_modified += 1
                        # pass
                except Exception as e:
                    # raise e
                    # record_error +=  "error -%s while importing record-%s" % (e,  json.dumps(row))
                    record_error += "error -%s while importing record-%s" % (e, row)
                    errors.append(record_error)

            # if errors_present:
            #     raise Exception("Errors present in uploaded data.")

            else:
                errors.append("not able to import record- %s" % (row))

    message = "%s records added." % objects_added_modified
    return (errors, message)


class MinLengthValidator(validators.MinLengthValidator):
    message = 'Ensure this value has at least %(limit_value)d elements (it has %(show_value)d).'


class MaxLengthValidator(validators.MaxLengthValidator):
    message = 'Ensure this value has at most %(limit_value)d elements (it has %(show_value)d).'


class CommaSeparatedCharField(forms.Field):
    def __init__(self, dedup=True, max_length=None, min_length=None, *args, **kwargs):
        self.dedup, self.max_length, self.min_length = dedup, max_length, min_length
        super(CommaSeparatedCharField, self).__init__(*args, **kwargs)
        if min_length is not None:
            self.validators.append(MinLengthValidator(min_length))
        if max_length is not None:
            self.validators.append(MaxLengthValidator(max_length))

    def to_python(self, value):
        if value in validators.EMPTY_VALUES:
            return []

        value = [item.strip() for item in value.split(',') if item.strip()]
        if self.dedup:
            value = list(set(value))

        return value

    def clean(self, value):
        value = self.to_python(value)
        self.validate(value)
        self.run_validators(value)
        return value


class CommaSeparatedIntegerField(forms.Field):
    default_error_messages = {
        'invalid': 'Enter comma separated numbers only.',
    }

    def __init__(self, dedup=True, max_length=None, min_length=None, *args, **kwargs):
        self.dedup, self.max_length, self.min_length = dedup, max_length, min_length
        super(CommaSeparatedIntegerField, self).__init__(*args, **kwargs)
        if min_length is not None:
            self.validators.append(MinLengthValidator(min_length))
        if max_length is not None:
            self.validators.append(MaxLengthValidator(max_length))

    def to_python(self, value):
        if value in validators.EMPTY_VALUES:
            return []

        try:
            value = [int(item.strip()) for item in value.split(',') if item.strip()]
            if self.dedup:
                value = list(set(value))
        except (ValueError, TypeError):
            raise ValidationError(self.error_messages['invalid'])

        return value

    def clean(self, value):
        value = self.to_python(value)
        self.validate(value)
        self.run_validators(value)
        return value


class UpdateGstForm(forms.Form):
    hsn_code = forms.CharField(max_length=100, required=False)

    intra_state_taxes = CommaSeparatedCharField(required=True)
    inter_state_taxes = CommaSeparatedCharField(required=True)

    product_slug = forms.CharField(max_length=1024, required=True)

    def __init__(self, *args, **kwargs):

        self.hsn_code_dict = kwargs.pop('hsn_code_dict')
        self.product_dict = kwargs.pop('product_dict')
        self.tax_class_dict = kwargs.pop('tax_class_dict')

        super(UpdateGstForm, self).__init__(*args, **kwargs)

    def clean_product_slug(self):
        product_slug = self.cleaned_data['product_slug']

        product_slug = product_slug.lower()

        if product_slug not in self.product_dict:
            raise forms.ValidationError('This product does not exist !')

        # if "fred@example.com" not in data:
        #     raise forms.ValidationError("You have forgotten about Fred!")

        # # Always return a value to use as the new cleaned data, even if
        # # this method didn't change it.
        # return data
        return product_slug

    def clean_hsn_code(self):
        hsn_code = self.cleaned_data['hsn_code']

        if hsn_code:
            hsn_code = hsn_code.lower()
            if hsn_code not in self.hsn_code_dict:
                raise forms.ValidationError('This Hsn code does not exist !')

        return hsn_code

    def clean_intra_state_taxes(self):
        intra_state_taxes = self.cleaned_data['intra_state_taxes']

        # print intra_state_taxes

        # intra_state_taxes = intra_state_taxes.lower()

        # taxes = intra_state_taxes.split(',')

        invalid_taxes = []

        for t in intra_state_taxes:

            if t.lower() not in self.tax_class_dict:
                invalid_taxes.append(t.lower())

        if invalid_taxes:
            raise forms.ValidationError('The following tax classes does not exist - %s' % (', '.join(invalid_taxes)))

        # if "fred@example.com" not in data:
        #     raise forms.ValidationError("You have forgotten about Fred!")

        # # Always return a value to use as the new cleaned data, even if
        # # this method didn't change it.
        # return data
        return intra_state_taxes

    def clean_inter_state_taxes(self):
        inter_state_taxes = self.cleaned_data['inter_state_taxes']

        # print inter_state_taxes

        # inter_state_taxes = inter_state_taxes.lower()
        # taxes = inter_state_taxes.split(',')

        invalid_taxes = []

        for t in inter_state_taxes:

            if t.lower() not in self.tax_class_dict:
                invalid_taxes.append(t.lower())

        if invalid_taxes:
            raise forms.ValidationError('The following tax classes does not exist - %s' % (', '.join(invalid_taxes)))
        # if "fred@example.com" not in data:
        #     raise forms.ValidationError("You have forgotten about Fred!")

        # # Always return a value to use as the new cleaned data, even if
        # # this method didn't change it.
        # return data
        return inter_state_taxes


def update_gst(file):
    hsns = HsnCode.objects.all()
    hsn_code_dict = dict([(h.slug, h) for h in hsns])

    ps = Product.objects.all()
    product_dict = dict([(p.slug, p) for p in ps])

    ts = Taxclass.objects.all()
    tax_class_dict = dict([(t.slug, t) for t in ts])

    # this tuple will be returned
    errors = []
    objects_added_modified = 0
    message = None

    # ******************
    reader = csv.DictReader(file)

    errors_present = False

    try:
        with transaction.atomic():

            for row in reader:
                form = UpdateGstForm(row, hsn_code_dict=hsn_code_dict, product_dict=product_dict,
                                     tax_class_dict=tax_class_dict)
                if form.is_valid():
                    # form.save()

                    cleaned_data = form.cleaned_data

                    product_slug = cleaned_data.get('product_slug', None)
                    hsn_code = cleaned_data.get('hsn_code', None)
                    intra_state_taxes = cleaned_data.get('intra_state_taxes', None)
                    inter_state_taxes = cleaned_data.get('inter_state_taxes', None)

                    prod = product_dict.get(product_slug, None)
                    if hsn_code:
                        prod.hsn_code = hsn_code_dict.get(hsn_code, None)
                        prod.save()

                    tax_obj = None
                    for tax in intra_state_taxes:
                        tax_obj = tax_class_dict.get(tax.lower(), None)
                        if tax_obj:
                            try:
                                # prod.intra_state_taxes.add( tax_obj)
                                IntraStateTax.objects.create(product=prod, tax_class=tax_obj)

                            # except IntegrityError as e2:
                            #     pass
                            except Exception as e:
                                # print e
                                raise e

                    tax_obj = None
                    for tax in inter_state_taxes:
                        tax_obj = tax_class_dict.get(tax.lower(), None)
                        if tax_obj:
                            try:
                                # prod.inter_state_taxes.add( tax_obj)
                                InterStateTax.objects.create(product=prod, tax_class=tax_obj)
                            except Exception as e:
                                # print e
                                raise e

                    objects_added_modified += 1
                else:

                    errors.append("error -%s while importing csv row - %s" % (striptags(form.errors), row))
                    errors_present = True

            if errors_present:
                raise Exception("Errors present in uploaded data.")

    except Exception as e:
        objects_added_modified = 0
        errors.append("error -%s while importing csv row - %s" % (e, row))

    message = "%s records added." % objects_added_modified
    return (errors, message)


def import_zipcodes(file):
    zipcode_qs = ZipCode.objects.all()
    zipcode_dict = dict([(zipcode.slug, zipcode) for zipcode in zipcode_qs])

    city_qs = City.objects.all()
    city_dict = dict([('-'.join((slugify(city.state_id), slugify(city.district_id), slugify(city.name))), city)
                      for city in city_qs])

    district_qs = District.objects.all()
    district_dict = dict([(district.code, district) for district in district_qs])

    state_qs = StateProvince.objects.all()
    state_dict = dict([(state.iso_code, state) for state in state_qs])

    country_qs = Country.objects.all()
    country_dict = dict([(c.iso_code, c) for c in country_qs])

    errors = []
    objects_total = 0
    objects_added = 0
    objects_modified = 0
    objects_error = 0
    message = None

    # reader = csv.reader(file)
    csvfile = file.read().decode('utf-8')
    reader = csv.reader(io.StringIO(csvfile), delimiter=',')
    columnDict = {}

    for row in reader:
        index = 0
        record_error = ''
        error_in_row = False
        if row[0] == "header_row":
            for column in row:
                if index == 0:
                    pass
                else:
                    columnDict[column] = index

                index += 1

        else:
            objects_total += 1
            dataDict = {}
            for data in row:
                if index == 0:
                    pass
                else:
                    dataDict[index] = data

                index += 1

            slug = None
            zipcode = None
            serviceable = None
            cash_on_delivery = None
            prepaid = None
            delivery_within_days = None
            city_name = None
            city = None
            district = None
            state = None
            country = None

            for field, index in columnDict.items():

                value = dataDict[index]

                if field == 'zipcode':
                    if value:
                        zipcode = value
                elif field == 'serviceable':
                    if value:
                        try:
                            value = (int(value) == 1)
                        except Exception as e:
                            value = False
                            raise e
                        serviceable = value
                elif field == 'cash_on_delivery':
                    if value:
                        try:
                            value = (int(value) == 1)
                        except Exception as e:
                            value = False
                            raise e
                        cash_on_delivery = value
                elif field == 'prepaid':
                    if value:
                        try:
                            value = (int(value) == 1)
                        except Exception as e:
                            value = False
                            raise e
                        prepaid = value
                elif field == 'delivery_within_days':
                    if value:
                        try:
                            value = int(value)
                        except Exception as e:
                            value = 0
                            raise e
                        delivery_within_days = value
                elif field == 'city_name':
                    if value:
                        city_name = str(value).title()
                # elif field == 'city':
                #     if value:
                #         if value in city_dict:
                #             city = city_dict[value]
                #         else:
                #             error_in_row = True
                #             record_error += "city -%s does not exist ! ;" % value
                elif field == 'district':
                    if value:
                        if value in district_dict:
                            district = district_dict[value]
                        else:
                            error_in_row = True
                            record_error += "district - %s does not exist!;" % value
                elif field == 'state':
                    if value:
                        if value in state_dict:
                            state = state_dict[value]
                        else:
                            error_in_row = True
                            record_error += "state -%s does not exist ! ;" % value
                elif field == 'country':
                    if value:
                        if value in country_dict:
                            country = country_dict[value]
                        else:
                            error_in_row = True
                            record_error += "country -%s does not exist ! ;" % value

            if zipcode and country:
                slug = '-'.join((slugify(country), slugify(zipcode)))

            if city_name and district and state:
                city_slug = '-'.join((slugify(state.iso_code), slugify(district.code), slugify(city_name)))
                if city_slug in city_dict:
                    city = city_dict[city_slug]

            if zipcode and not error_in_row:
                try:

                    if slug in zipcode_dict:
                        zipcode = zipcode_dict[slug]
                        if zipcode:
                            update_fields = []
                            update_required = False

                            # zipcode and country fields are unique_together, these fields should not update.

                            # if zipcode:
                            #     zipcode.zipcode = zipcode
                            #     update_fields.append('zipcode')
                            # if country:
                            #     zipcode.country = country
                            #     update_fields.append('country')

                            if serviceable != zipcode.serviceable:
                                zipcode.serviceable = serviceable
                                update_fields.append('serviceable')
                                update_required = True
                            if cash_on_delivery != zipcode.cash_on_delivery:
                                zipcode.cash_on_delivery = cash_on_delivery
                                update_fields.append('cash_on_delivery')
                                update_required = True
                            if prepaid != zipcode.prepaid:
                                zipcode.prepaid = prepaid
                                update_fields.append('prepaid')
                                update_required = True
                            if delivery_within_days != zipcode.delivery_within_days:
                                zipcode.delivery_within_days = delivery_within_days
                                update_fields.append('delivery_within_days')
                                update_required = True
                            if city_name != zipcode.city_name:
                                zipcode.city_name = city_name
                                update_fields.append('city_name')
                                update_required = True
                            if city != zipcode.city:
                                zipcode.city = city
                                update_fields.append('city')
                                update_required = True
                            if district != zipcode.district:
                                zipcode.district = district
                                update_fields.append('district')
                                update_required = True
                            if state != zipcode.state:
                                zipcode.state = state
                                update_fields.append('state')
                                update_required = True

                            if update_required:
                                zipcode.save(update_fields=update_fields)
                                objects_modified += 1
                    else:
                        with transaction.atomic():
                            zipcode = ZipCode.objects.create(zipcode=zipcode, serviceable=serviceable, state=state,
                                                             cash_on_delivery=cash_on_delivery, prepaid=prepaid,
                                                             delivery_within_days=delivery_within_days, country=country,
                                                             city_name=city_name, city=city, district=district, )
                            zipcode_dict[slug] = zipcode
                            objects_added += 1
                except Exception as e:
                    record_error += "error -%s while importing record-%s" % (e, row)
                    errors.append(record_error)
                    objects_error += 1

            else:
                record_error += "not able to import record - %s" % row
                errors.append(record_error)
                objects_error += 1

    message = "%s records added / %s updated / %s error of %s fields." % \
              (objects_added, objects_modified, objects_error, objects_total)
    return (errors, message)



def import_vendor_zipcodes(file, vendor):
    zipcode_qs = ZipCode.objects.all()
    zipcode_dict = dict([(zipcode.slug, zipcode) for zipcode in zipcode_qs])

    country_qs = Country.objects.all()
    country_dict = dict([(c.iso_code, c) for c in country_qs])

    vendor_zipcode_qs = VendorZipCode.objects.select_related('zipcode').filter(vendor=vendor)
    if settings.ECOMM_COUNTRY == "UK":
        vendor_zipcode_dict = dict([(slugify(vendor_zipcode.outward_code), vendor_zipcode) for vendor_zipcode in vendor_zipcode_qs])
    else:
        vendor_zipcode_dict = dict([(vendor_zipcode.zipcode.slug, vendor_zipcode) for vendor_zipcode in vendor_zipcode_qs])

    errors = []
    objects_added_modified = 0
    message = None

    # reader = csv.reader(file)
    csvfile = file.read().decode('utf-8')
    reader = csv.reader(io.StringIO(csvfile), delimiter=',')
    columnDict = {}

    for row in reader:
        index = 0
        record_error = ''
        error_in_row = False
        if row[0] == "header_row":
            for column in row:
                if index == 0:
                    pass
                else:
                    columnDict[column] = index

                index += 1

        else:
            dataDict = {}
            for data in row:
                if index == 0:
                    pass
                else:
                    dataDict[index] = data

                index += 1

            slug = None
            zipcode = None
            vendor_zipcode = None
            delivery_within_days = None
            country = None
            outward_code = None
            radius = decimal.Decimal(0)

            for field, index in columnDict.items():

                value = dataDict[index]

                if field == 'zipcode':
                    if value:
                        zipcode = value
                elif field == 'country':
                    if value:
                        if value in country_dict:
                            country = country_dict[value]
                        else:
                            error_in_row = True
                            record_error += "country -% does not exist ! ;" % value
                
                elif field == 'delivery_within_days':
                    if value:
                        try:
                            value = int(value)
                        except Exception as e:
                            value = 0
                            raise e
                        delivery_within_days = value

                elif field == 'outward_code':
                    if value:
                        try:
                            value = value
                        except Exception as e:
                            value = 0
                            raise e
                        outward_code = value

                elif field == 'radius':
                    if value:
                        try:
                            value = value
                        except Exception as e:
                            value = 0
                            raise e
                        radius = value
            if settings.ECOMM_COUNTRY == "UK":
                if outward_code:
                    slug = slugify(outward_code)
                    code = outward_code.split(' ')
                    data = api.get_outcode(code[0])
                    status = data.get('status')
                    if status != 200:
                        error_in_row = True
                        record_error += "Outward Code -%s is not Valid ! ;" % outward_code

            else:
                if zipcode and country:
                    slug = '-'.join((slugify(country), slugify(zipcode)))
                    if slug in zipcode_dict:
                        zipcode = zipcode_dict[slug]
                    else:
                        error_in_row = True
                        record_error += "ZipCode -% does not exist ! ;" % zipcode

            if (zipcode or outward_code) and not error_in_row:
                try:
                    if slug in vendor_zipcode_dict:
                        vendor_zipcode = vendor_zipcode_dict[slug]
                        if vendor_zipcode:
                            if delivery_within_days:
                                vendor_zipcode.delivery_within_days = delivery_within_days
                                vendor_zipcode.outward_code = outward_code
                                vendor_zipcode.radius = radius
                                vendor_zipcode.save()
                                objects_added_modified += 1
                    else:
                        with transaction.atomic():
                            vendor_zipcode = VendorZipCode.objects.create(vendor=vendor, zipcode=zipcode,outward_code=outward_code,radius=radius,
                                                                          delivery_within_days=delivery_within_days)
                            vendor_zipcode_dict[slug] = vendor_zipcode
                            objects_added_modified += 1
                except Exception as e:
                    record_error += "error -%s while importing record-%s" % (e, row)
                    errors.append(record_error)

            else:
                record_error += "not able to import record - %s" % row
                errors.append(record_error)

    message = "%s records added / updated." % objects_added_modified
    return (errors, message)


def import_districts(csv_file):
    district_qs = District.objects.all()
    district_dict = dict([(district.code, district) for district in district_qs])

    state_qs = StateProvince.objects.all()
    state_dict = dict([(state.iso_code, state) for state in state_qs])

    errors = []
    objects_total = 0
    objects_added = 0
    objects_modified = 0
    objects_error = 0
    message = None

    # reader = csv.reader(csv_file)
    csvfile = file.read().decode('utf-8')
    reader = csv.reader(io.StringIO(csvfile), delimiter=',')
    columnDict = {}

    for row in reader:
        index = 0
        record_error = ''
        error_in_row = False
        if row[0] == "header_row":
            for column in row:
                if index == 0:
                    pass
                else:
                    columnDict[column] = index

                index += 1

        else:
            objects_total += 1
            dataDict = {}
            for data in row:
                if index == 0:
                    pass
                else:
                    dataDict[index] = data

                index += 1

            code = None
            name = None
            state = None

            for field, index in columnDict.items():

                value = dataDict[index]

                if field == 'code':
                    if value:
                        code = value
                if field == 'name':
                    if value:
                        name = str(value).capitalize()
                elif field == 'state':
                    if value:
                        if value in state_dict:
                            state = state_dict[value]
                        else:
                            error_in_row = True
                            record_error += "state -%s does not exist ! ;" % value

            if state and not error_in_row:
                try:
                    if code in district_dict:
                        district = district_dict.get(code)
                        if district:
                            update_fields = []
                            update_required = False

                            if name != district.name:
                                district.name = name
                                update_fields.append('name')
                                update_required = True
                            if state != district.state:
                                district.state = state
                                update_fields.append('state')
                                update_required = True

                            if update_required:
                                district.save(update_fields=update_fields)
                                objects_modified += 1
                        else:
                            pass
                    else:
                        with transaction.atomic():
                            district = District.objects.create(code=code, name=name, state=state)
                            district_dict[name] = district
                            objects_added += 1
                except Exception as e:
                    record_error += "error -%s while importing record-%s" % (e, row)
                    errors.append(record_error)
                    objects_error += 1

            else:
                record_error += "not able to import record - %s" % row
                errors.append(record_error)
                objects_error += 1

    message = "%s records added / %s updated / %s error of %s fields." % \
              (objects_added, objects_modified, objects_error, objects_total)
    return (errors, message)


def import_citys(file):
    city_qs = City.objects.all()
    city_dict = dict([('-'.join((slugify(city.state_id), slugify(city.name))), city) for city in city_qs])

    district_qs = District.objects.all()
    district_dict = dict([(district.code, district) for district in district_qs])

    state_qs = StateProvince.objects.all()
    state_dict = dict([(state.iso_code, state) for state in state_qs])

    errors = []
    objects_total = 0
    objects_added = 0
    objects_modified = 0
    objects_error = 0
    message = None

    # reader = csv.reader(file)
    csvfile = file.read().decode('utf-8')
    reader = csv.reader(io.StringIO(csvfile), delimiter=',')
    columnDict = {}

    for row in reader:
        index = 0
        record_error = ''
        error_in_row = False
        if row[0] == "header_row":
            for column in row:
                if index == 0:
                    pass
                else:
                    columnDict[column] = index

                index += 1

        else:
            objects_total += 1
            dataDict = {}
            for data in row:
                if index == 0:
                    pass
                else:
                    dataDict[index] = data

                index += 1

            id = None
            name = None
            state = None
            is_capital = None
            district = None
            soundex_code = None

            for field, index in columnDict.items():

                value = dataDict[index]

                if field == 'name':
                    if value:
                        name = str(value).title()
                elif field == 'district':
                    if value:
                        if value in district_dict:
                            district = district_dict[value]
                        else:
                            error_in_row = True
                            record_error += "district -%s does not exist!;" % value
                elif field == 'state':
                    if value:
                        if value in state_dict:
                            state = state_dict[value]
                        else:
                            error_in_row = True
                            record_error += "state -%s does not exist!;" % value
                elif field == 'is_capital':
                    if value:
                        try:
                            value = (int(value) == 1)
                        except Exception as e:
                            value = False
                            raise e
                        is_capital = value
                elif field == 'soundex_code':
                    if value:
                        soundex_code = value

            if state and district and not error_in_row:
                try:
                    slug = '-'.join((slugify(state.iso_code), slugify(name)))
                    if slug in city_dict:
                        city = city_dict[slug]
                        if city:
                            update_fields = []
                            update_required = False

                            if name != city.name:
                                city.name = name
                                update_fields.append('name')
                                update_required = True
                            if district != city.district:
                                city.district = district
                                update_fields.append('district')
                                update_required = True
                            # if state != city.state:
                            #     city.state = state
                            #     update_fields.append('state')
                            #     update_required = True
                            if is_capital != city.is_capital:
                                city.is_capital = is_capital
                                update_fields.append('is_capital')
                                update_required = True
                            if soundex_code != city.soundex_code:
                                city.soundex_code = soundex_code
                                update_fields.append('soundex_code')
                                update_required = True

                            if update_required:
                                city.save(update_fields=update_fields)
                                objects_modified += 1
                        else:
                            pass
                    else:
                        with transaction.atomic():
                            city_new = City.objects.create(name=name, state=state, is_capital=is_capital,
                                                           district=district, soundex_code=soundex_code)
                            city_dict[slug] = city_new
                            objects_added += 1
                except Exception as e:
                    record_error += "error -%s while importing record-%s" % (e, row)
                    errors.append(record_error)
                    objects_error += 1

            else:
                record_error += "not able to import record - %s" % row
                errors.append(record_error)
                objects_error += 1

    message = "%s records added / %s updated / %s error of %s fields." % \
              (objects_added, objects_modified, objects_error, objects_total)
    return errors, message


def import_vendor_product_policy(file):
    no_cancellation_qs = NoCancellationPolicy.objects.all()
    no_cancellation_dict = dict([(int(nc.vendor_product_id), nc) for nc in no_cancellation_qs])
    usual_shipping_qs = UsualShippingTime.objects.all()
    usual_shipping_dict = dict([(int(us.vendor_product_id), us) for us in usual_shipping_qs])
    warranty_qs = WarrantyPolicy.objects.all()
    warranty_dict = dict([(int(warranty.vendor_product_id), warranty) for warranty in warranty_qs])
    vpor_qs = VendorProductOrderReturnPolicy.objects.all()
    vpor_dict = dict([(int(vpor.vendor_product_id), vpor) for vpor in vpor_qs])

    errors = []
    objects_total = 0
    objects_added = 0
    objects_modified = 0
    objects_error = 0

    # reader = csv.reader(file)
    csvfile = file.read().decode('utf-8')
    reader = csv.reader(io.StringIO(csvfile), delimiter=',')
    column_dict = {}

    for row in reader:
        index = 0
        record_error = ''
        error_in_row = False
        if row[0] == "header_row":
            for column in row:
                if index == 0:
                    pass
                else:
                    column_dict[column] = index
                index += 1
        else:
            objects_total += 1
            data_dict = {}
            for data in row:
                if index == 0:
                    pass
                else:
                    data_dict[index] = data
                index += 1

            vendor_product_id = None
            applied = None
            details = None
            from_days = None
            to_days = None
            warranty_type = None
            warranty_period_months = None
            warranty_details = None
            return_window = None
            policy_details = None

            create_no_cancellation = False
            create_usual_shipping = False
            create_warranty = False
            create_vp_order_return = False

            for field, index in column_dict.items():
                value = data_dict[index]

                if field == 'vendor_product_id':
                    if value:
                        vendor_product_id = int(value)
                elif field == 'applied':
                    if value:
                        try:
                            applied = (int(value) == 1)
                            create_no_cancellation = True
                        except:
                            applied = False
                            error_in_row = True
                elif field == 'details':
                    if value:
                        details = value
                elif field == 'from_days':
                    if value:
                        from_days = value
                elif field == 'to_days':
                    if value:
                        to_days = value
                        create_usual_shipping = True
                elif field == 'warranty_type':
                    if value:
                        warranty_type = value
                elif field == 'warranty_period_months':
                    if value:
                        warranty_period_months = value
                        create_warranty = True
                elif field == 'warranty_details':
                    if value:
                        warranty_details = value
                elif field == 'return_window':
                    if value:
                        return_window = value
                        create_vp_order_return = True
                elif field == 'policy_details':
                    if value:
                        policy_details = value

            if create_no_cancellation and not error_in_row:
                try:
                    if vendor_product_id in no_cancellation_dict:
                        no_cancellation = no_cancellation_dict[vendor_product_id]
                        if no_cancellation:
                            update_fields = []
                            update_required = False

                            if applied != no_cancellation.applied:
                                no_cancellation.applied = applied
                                update_fields.append('applied')
                                update_required = True
                            if details != no_cancellation.details:
                                no_cancellation.details = details
                                update_fields.append('details')
                                update_required = True

                            if update_required:
                                no_cancellation.save(update_fields=update_fields)
                                objects_modified += 1
                        else:
                            pass
                    else:
                        with transaction.atomic():
                            no_cancellation = NoCancellationPolicy.objects.create(vendor_product_id=vendor_product_id,
                                                                                  applied=applied, details=details)
                            no_cancellation_dict[vendor_product_id] = no_cancellation
                            objects_added += 1
                except Exception as e:
                    record_error += "error -%s while importing record for NoCancellationPolicy -%s\n" % (e, row)
                    objects_error += 1

            if create_usual_shipping and not error_in_row:
                try:
                    if vendor_product_id in usual_shipping_dict:
                        usual_shipping = usual_shipping_dict[vendor_product_id]
                        if usual_shipping:
                            update_fields = []
                            update_required = False

                            if int(from_days) != int(usual_shipping.from_days):
                                usual_shipping.from_days = from_days
                                update_fields.append('from_days')
                                update_required = True
                            if int(to_days) != int(usual_shipping.to_days):
                                usual_shipping.to_days = to_days
                                update_fields.append('to_days')
                                update_required = True

                            if update_required:
                                usual_shipping.save(update_fields=update_fields)
                                objects_modified += 1
                        else:
                            pass
                    else:
                        with transaction.atomic():
                            usual_shipping = UsualShippingTime.objects.create(vendor_product_id=vendor_product_id,
                                                                              from_days=from_days, to_days=to_days)
                            usual_shipping_dict[vendor_product_id] = usual_shipping
                            objects_added += 1
                except Exception as e:
                    record_error += "error -%s while importing record for UsualShippingTime -%s\n" % (e, row)
                    objects_error += 1

            if create_warranty and not error_in_row:
                try:
                    if vendor_product_id in warranty_dict:
                        warranty = warranty_dict[vendor_product_id]
                        if warranty:
                            update_fields = []
                            update_required = False

                            if str(warranty_type) != str(warranty.warranty_type):
                                warranty.warranty_type = warranty_type
                                update_fields.append('warranty_type')
                                update_required = True
                            if int(warranty_period_months) != int(warranty.warranty_period_months):
                                warranty.warranty_period_months = warranty_period_months
                                update_fields.append('warranty_period_months')
                                update_required = True
                            if warranty_details != warranty.warranty_details:
                                warranty.warranty_details = warranty_details
                                update_fields.append('warranty_details')
                                update_required = True

                            if update_required:
                                warranty.save(update_fields=update_fields)
                                objects_modified += 1
                        else:
                            pass
                    else:
                        with transaction.atomic():
                            warranty = WarrantyPolicy.objects.create(
                                vendor_product_id=vendor_product_id, warranty_period_months=warranty_period_months,
                                warranty_details=warranty_details)
                            warranty_dict[vendor_product_id] = warranty
                            objects_added += 1
                except Exception as e:
                    record_error += "error -%s while importing record for WarrantyPolicy -%s\n" % (e, row)
                    objects_error += 1

            if create_vp_order_return and not error_in_row:
                try:
                    if vendor_product_id in vpor_dict:
                        vpor = vpor_dict[vendor_product_id]
                        if vpor:
                            update_fields = []
                            update_required = False

                            if int(return_window) != int(vpor.return_window):
                                vpor.return_window = return_window
                                update_fields.append('return_window')
                                update_required = True
                            if policy_details != vpor.policy_details:
                                vpor.policy_details = policy_details
                                update_fields.append('policy_details')
                                update_required = True

                            if update_required:
                                vpor.save(update_fields=update_fields)
                                objects_modified += 1
                        else:
                            pass
                    else:
                        with transaction.atomic():
                            vpor = VendorProductOrderReturnPolicy.objects.create(
                                vendor_product_id=vendor_product_id, return_window=return_window,
                                policy_details=policy_details)
                            vpor_dict[vendor_product_id] = vpor
                            objects_added += 1
                except Exception as e:
                    record_error += "error -%s while importing record for VendorProductOrderReturnPolicy -%s\n" %\
                                    (e, row)
                    objects_error += 1

            if error_in_row:
                record_error += "not able to import record for NoCancellationPolicy, UsualShippingTime," \
                                " WarrantyPolicy, VendorProductOrderReturnPolicy - %s\n" % row
                objects_error += 1

        if record_error != '':
            errors.append(record_error)

    message = "%s records added / %s updated / %s error of %s fields." % \
              (objects_added, objects_modified, objects_error, objects_total)
    return errors, message


#--brand --
def import_brands(file,app,vendor=None):
    # this tuple will be returned
    errors = []
    objects_added_modified = 0
    message = None
    # ******************

    # reader = csv.reader(file)
    csvfile = file.read().decode('utf-8')
    reader = csv.reader(io.StringIO(csvfile), delimiter=',')


    if vendor and app==catalog_models:
        picture_qs = Picture.objects.filter(vendor__slug=vendor.slug)
        cat_qs = app.Category.objects.filter(vendor__slug=vendor.slug)
        brand_qs = app.Brand.objects.filter(vendor__slug=vendor.slug)
    else:
        picture_qs = Picture.objects.all()
        cat_qs = app.Category.objects.all()
        brand_qs = app.Brand.objects.all()
    my_category_cache = dict([(str(cat.slug), cat) for cat in cat_qs])

    picture_dict = dict([(pict.slug, pict) for pict in picture_qs])
    brand_dict = dict([(brand.slug, brand) for brand in brand_qs])
    columnDict = {}
    for row in reader:
        index = 0

        record_error = ''
        error_in_row = False

        if row[0] == "header_row":
            # row contains header

            # build a column-index dictionary
            for column in row:
                # ignore first column
                if index == 0:
                    pass
                else:
                    columnDict[column] = index

                index += 1

        else:
            # rows contain products
                # read a row
            dataDict = {}
            for data in row:
                # ignore first column
                if index == 0:
                    pass
                else:
                    dataDict[index] = data

                index += 1

            name=None
            slug = None
            category = None
            image_url = None
            img_temp = None
            is_top_brand = None
            description = None

            for field, index in columnDict.items():
                value = dataDict[index]

                # read category
                if field == "category":
                    if value:
                        # print category_slug
                        category_slug = None
                        if vendor and app==catalog_models:
                            category_slug = slugify(force_text("%s %s " % (value,vendor.slug)))
                            # tmp_cats = [slugify(force_text("%s %s " % (cat,vendor))) for cat in tmp_cats if cat]
                        else:
                            category_slug = slugify(force_text(value))
                            # tmp_cats = [slugify(force_text(cat)) for cat in tmp_cats if cat]
                        if category_slug in my_category_cache:
                            category = my_category_cache[category_slug]
                        else:
                            error_in_row = True
                            record_error += "category -%s does not exist ! ;" % category_slug


                elif field == "title":
                    name = value
                    if vendor and app==catalog_models:
                        slug_str = "%s %s " % (value,vendor.slug)
                    else:
                        slug_str = value

                    slug = slugify(force_text(slug_str))

                elif field == "description":
                    description = value

                elif field == "image":
                    image_url_slug = None
                    image_url = None
                    img_temp = None
                    fetch_image = False

                    if value and not error_in_row:
                        # TODO: images will be in filesystem
                        # read image from filesystem and save upload
                        # instead of from the internet
                        image_url_slug = value
                        if slug in brand_dict:
                            brand = brand_dict[slug]
                            if brand and image_url_slug != brand.image_slug:
                                fetch_image = True
                        else:
                            fetch_image = True

                        if fetch_image and image_url_slug in picture_dict and picture_dict[image_url_slug]:

                            picture = None
                            picture = picture_dict[image_url_slug]

                            try:
                                # print image_url_slug

                                image_url = "%s%s" % (DOMAIN_PREFIX, picture.file.url)

                                # result = requests.get(image_url)

                                # img_temp = NamedTemporaryFile(delete=True)
                                # img_temp.write(result.content)
                                # img_temp.flush()
                                img_temp = picture.file
                            except Exception as e:
                                # print e
                                logger.exception("error fetching file -%s" % image_url)
                                # pass
                                # raise e
                                # not able to fetch image from url

                elif field == "is_top_brand":
                    if value:
                        is_top_brand = value

            if name and not error_in_row:
                try:
                    if slug in brand_dict:
                        brand = app.Brand.objects.get(slug=slug)
                        if brand:
                            logger.error("updating Brand")
                            # brand.categories=category
                            brand.description=description
                            # brand.image=image_url
                            brand.is_top_brand=is_top_brand
                            if image_url and img_temp:
                                brand.image.save(
                                    "image.jpg", File(img_temp), save=True)
                                brand.image_slug=image_url_slug
                                # brand.image = File(img_temp, img_temp.name)
                                # brand.image = img_temp
                            brand.save()
                            if category:
                                brand.categories.add(category)

                            objects_added_modified += 1
                    else:
                        with transaction.atomic():
                            logger.error("Adding Brand")
                            if vendor and app == catalog_models:
                                brand = app.Brand.objects.create(
                                    title=name,slug=slug,vendor=vendor,description=description,is_top_brand=is_top_brand)
                            else:
                                brand = app.Brand.objects.create(
                                    title=name,slug=slug,description=description,is_top_brand=is_top_brand)
                            
                            if image_url and img_temp:
                                brand.image.save(
                                    "image.jpg", File(img_temp), save=True)
                            if img_temp:
                                brand.image_slug=image_url_slug
                                brand.save()
                            if category:
                                brand.categories.add(category)
                            objects_added_modified += 1


                except Exception as e:
                    # record_error +=  "error -%s while importing record-%s" % (e,  json.dumps(row))
                    record_error += "error -%s while importing record-%s" % (e, row)
                    errors.append(record_error)

    message = "%s records added/modified." % objects_added_modified
    return (errors, message)




#vendor specific------------
def vendor_import_products(file,vendor):
  
    # this tuple will be returned
    errors = []
    message = None
    record_error = ''
    error_in_row = False
    objects_added_modified = 0
    # ******************

    picture_qs = Picture.objects.filter(vendor__slug=vendor.slug)
    picture_dict = dict([(pict.slug, pict) for pict in picture_qs])

    prod_qs = Product.objects.filter(vendor__slug=vendor.slug)
    prod_dict = dict([(prod.slug, prod) for prod in prod_qs])

    brand_qs = Brand.objects.filter(vendor__slug=vendor.slug)
    brand_dict = dict([(brand.slug, brand) for brand in brand_qs])

    cat_qs = Category.objects.filter(vendor__slug=vendor.slug)
    my_category_cache = dict([(str(cat.slug), cat) for cat in cat_qs])

    tax_class_qs = Taxclass.objects.all()
    tax_class_cache = dict([(tax_cls.slug, tax_cls) for tax_cls in tax_class_qs])

    hsn_code_qs = HsnCode.objects.all()
    hsn_code_cache = dict([(code.slug, code) for code in hsn_code_qs])

    attr_opt_qs = AttributeOption.objects.filter(vendor__slug=vendor.slug)
    attr_cache = dict([(attr_opt.slug, attr_opt) for attr_opt in attr_opt_qs])

    # reader = csv.reader(file)
    mydict = {}
    # vendor = None
    columnDict = {}

    # store dict of productslug, product object
    # product_saved_dict={}

    # my_category_cache ={}
    # attr_cache={}
    # tax_class_cache={}
    # print file
    # print reader
    logger.error("Uploading Product Catalog")
    csvfile = file.read().decode('utf-8')
    reader = csv.reader(io.StringIO(csvfile), delimiter=',')
 

    for row in reader:
        # print row
        index = 0
        record_error = ''
        error_in_row = False
        if row[0] == "header_row":
            # row contains header

            # build a column-index dictionary

            for column in row:
                if index == 0:
                    pass
                    # ignore first column
                else:
                    columnDict[column] = index

                index += 1

        else:
            # rows contain products
            # if vendor:

            # read a row
            dataDict = {}
            for data in row:
                if index == 0:
                    pass
                else:
                    dataDict[index] = data

                index += 1

            # product info
            name = None
            category = None
            bar_code = None
            slug = None
            manufacturer = None
            brand = None
            brand_info = None
            sku = None
            description = None
            detail_description = None

            technical_sheet_filepath = None
            brochure_url = None
            directions_for_use_url = None
            image_url = None
            image_url2 = None
            image_url3 = None
            image_url4 = None

            img_temp = None
            img_temp2 = None
            img_temp3 = None
            img_temp4 = None

            image_url_slug = None
            image_url2_slug = None
            image_url3_slug = None
            image_url4_slug = None

            price = decimal.Decimal('0.0')
            tax_class = None
            weight_in_grams = 0

            is_base_product = None
            is_a_product_variant = None
            base_product = None
            cod_not_applicable = None
            base_product_slug = None

            # product attributes info
            attributes = []
            product_attributes = []

            hsn_code = None
            intra_state_taxes = []
            inter_state_taxes = []
            product_attr_list = []
            meta_keywords = None
            meta_description = None

            cats = []

            # save that row
            for field, index in columnDict.items():

                value = dataDict[index]

                # read category
                if field == "category":
                   
                    if value:
                        cats = []
                        tmp_cats = value.split(',')
                        tmp_cats = [slugify(force_text("%s %s " % (cat,vendor.slug))) for cat in tmp_cats if cat]
                        for cat in tmp_cats:
                            if cat in my_category_cache and my_category_cache[cat]:
                                cats.append(my_category_cache[cat])
                            else:
                                error_in_row = True
                                record_error += "category -%s does not exist ! ;" % cat

                # read brand_info
                elif field == "brand_info":
                    if value:
                        slug_str = "%s %s " % (value,vendor.slug)
                        value = slugify(force_text(slug_str))
                        if value in brand_dict:
                            brand_info = brand_dict[value]
                        else:
                            error_in_row = True
                            record_error += "Brand key -%s does not exist ! ;" % value

                elif field == "title":
                    name = value
                    slug_str = "%s %s " % (value,vendor.slug)
                    slug = slugify(force_text(slug_str))

                elif field == "hsn_code":

                    if value:
                        hsn_code = None
                        hsn_code_slug = slugify(force_text(value))

                        if hsn_code_slug in hsn_code_cache and hsn_code_cache[hsn_code_slug]:
                            hsn_code = hsn_code_cache[hsn_code_slug]
                        else:
                            error_in_row = True
                            record_error += "hsn_code -%s does not exist ! ;" % hsn_code_slug

                elif field == "intra_state_taxes":

                    if value:
                        intra_state_taxes = []
                        tmp_taxes = value.split(',')
                        tmp_taxes = [slugify(force_text(t)) for t in tmp_taxes if t]

                        for t in tmp_taxes:
                            if t in tax_class_cache and tax_class_cache[t]:
                                intra_state_taxes.append(tax_class_cache[t])
                            else:
                                error_in_row = True
                                record_error += "tax class -%s does not exist ! ;" % t

                elif field == "inter_state_taxes":

                    if value:
                        inter_state_taxes = []
                        tmp_taxes = value.split(',')
                        tmp_taxes = [slugify(force_text(t)) for t in tmp_taxes if t]

                        for t in tmp_taxes:
                            if t in tax_class_cache and tax_class_cache[t]:
                                inter_state_taxes.append(tax_class_cache[t])
                            else:
                                error_in_row = True
                                record_error += "tax class -%s does not exist ! ;" % t

                elif field == "meta_description":

                    if value:
                        meta_description = value

                elif field == "bar_code":

                    if value:
                        bar_code = value

                elif field == "meta_keywords":
                    if value:
                        meta_keywords = value

                elif field == "description":
                    description = value

                elif field == "detail_description":
                    detail_description = value

                elif field == "manufacturer":
                    manufacturer = value

                elif field == "sku":
                    sku = value

                elif field == "brand":
                    brand = value

                elif field == "technical_sheet_filepath":
                    technical_sheet_filepath = value

                elif field == "brochure_url":
                    brochure_url = value

                elif field == "directions_for_use_url":
                    directions_for_use_url = value

                elif field == "weight_in_grams":
                    if value:
                        weight_in_grams = value
                    else:
                        error_in_row = True
                        record_error += "Please Enter weight_in_grams ! ;"


                # variants******************
                elif field == "is_base_product":
                    if value:
                        try:
                            value = (int(value) == 1)
                        except Exception as e:
                            value = False
                            raise e

                        is_base_product = value

                elif field == "cod_not_applicable":
                    if value:
                        try:
                            value = (int(value) == 1)
                        except Exception as e:
                            value = False
                            raise e

                        cod_not_applicable = value


                elif field == "is_a_product_variant":
                    if value:
                        try:
                            value = (int(value) == 1)
                        except Exception as e:
                            value = False
                            raise e

                        is_a_product_variant = value

                elif field == "base_product":
                    if value:
                        slug_str = "%s %s " % (value,vendor.slug)
                        base_product_slug = slugify(force_text(slug_str))
                        if base_product_slug in prod_dict:
                            base_product = prod_dict[base_product_slug]
                        else:
                            # log error saying base product does not exist!
                            error_in_row = True
                            record_error += "base_product -%s does not exist ! ;" % value

                # variants******************

                elif field == "tax_class":
                    if value:
                        tax_class_slug = slugify(force_text(value))
                        if tax_class_slug in tax_class_cache and tax_class_cache[tax_class_slug]:
                            tax_class = tax_class_cache[tax_class_slug]
                        else:
                            error_in_row = True
                            record_error += "tax class -%s does not exist ! ;" % tax_class_slug

                            # add to cache
                            tax_class_cache[tax_class_slug] = None

                elif field == "image_url":

                    image_url_slug = None
                    image_url = None
                    img_temp = None
                    fetch_image = False

                    if value and not error_in_row:
                        # TODO: images will be in filesystem
                        # read image from filesystem and save upload
                        # instead of from the internet
                        image_url_slug = value
                        if slug in prod_dict:
                            product = prod_dict[slug]
                            if product and image_url_slug != product.image1_slug:
                                fetch_image = True
                        else:
                            fetch_image = True

                        if fetch_image and image_url_slug in picture_dict and picture_dict[image_url_slug]:

                            picture = None
                            picture = picture_dict[image_url_slug]

                            try:
                                # print image_url_slug

                                image_url = "%s%s" % (DOMAIN_PREFIX, picture.file.url)

                                # result = requests.get(image_url)

                                # img_temp = NamedTemporaryFile(delete=True)
                                # img_temp.write(result.content)
                                # img_temp.flush()
                                img_temp = picture.file
                            except Exception as e:
                                # print e
                                logger.exception("error fetching file -%s" % image_url)
                                # pass
                                # raise e
                                # not able to fetch image from url

                elif field == "image_url2":
                    image_url2_slug = None
                    image_url2 = None
                    img_temp2 = None
                    fetch_image2 = False

                    if value and not error_in_row:
                        # TODO: images will be in filesystem
                        # read image from filesystem and save upload
                        # instead of from the internet
                        image_url2_slug = value
                        if slug in prod_dict:
                            product = prod_dict[slug]
                            if product and image_url2_slug != product.image2_slug:
                                fetch_image2 = True
                        else:
                            fetch_image2 = True

                        if fetch_image2 and image_url2_slug in picture_dict and picture_dict[image_url2_slug]:

                            picture = None
                            picture = picture_dict[image_url2_slug]

                            try:
                                # print image_url2_slug

                                image_url2 = "%s%s" % (DOMAIN_PREFIX, picture.file.url)

                                # result = requests.get(image_url2)

                                # img_temp2 = NamedTemporaryFile(delete=True)
                                # img_temp2.write(result.content)
                                # img_temp2.flush()
                                img_temp2 = picture.file
                            except Exception as e:
                                # print e
                                logger.exception("error fetching file -%s" % image_url2)
                                # pass
                                # raise e
                                # not able to fetch image from url

                elif field == "image_url3":

                    image_url3_slug = None
                    image_url3 = None
                    img_temp3 = None
                    fetch_image3 = False

                    if value and not error_in_row:
                        # TODO: images will be in filesystem
                        # read image from filesystem and save upload
                        # instead of from the internet
                        image_url3_slug = value
                        if slug in prod_dict:
                            product = prod_dict[slug]
                            if product and image_url3_slug != product.image3_slug:
                                fetch_image3 = True
                        else:
                            fetch_image3 = True

                        if fetch_image3  and image_url3_slug in picture_dict and picture_dict[image_url3_slug]:

                            picture = None
                            picture = picture_dict[image_url3_slug]

                            try:
                                # print image_url3_slug

                                image_url3 = "%s%s" % (DOMAIN_PREFIX, picture.file.url)

                                # result = requests.get(image_url3)

                                # img_temp3 = NamedTemporaryFile(delete=True)
                                # img_temp3.write(result.content)
                                # img_temp3.flush()
                                img_temp3 = picture.file
                            except Exception as e:
                                # print e
                                logger.exception("error fetching file -%s" % image_url3)
                                # pass
                                # raise e
                                # not able to fetch image from url

                elif field == "image_url4":
                    image_url4_slug = None
                    image_url4 = None
                    img_temp4 = None
                    fetch_image4 = False

                    if value and not error_in_row:
                        # TODO: images will be in filesystem
                        # read image from filesystem and save upload
                        # instead of from the internet
                        image_url4_slug = value
                        if slug in prod_dict:
                            product = prod_dict[slug]
                            if product and image_url4_slug != product.image4_slug:
                                fetch_image4 = True
                        else:
                            fetch_image4 = True

                        if fetch_image4 and image_url4_slug in picture_dict and picture_dict[image_url4_slug]:

                            picture = None
                            picture = picture_dict[image_url4_slug]

                            try:
                                # print image_url4_slug

                                image_url4 = "%s%s" % (DOMAIN_PREFIX, picture.file.url)

                                # result = requests.get(image_url4)

                                # img_temp4 = NamedTemporaryFile(delete=True)
                                # img_temp4.write(result.content)
                                # img_temp4.flush()
                                img_temp4 = picture.file
                            except Exception as e:
                                # print e
                                logger.exception("error fetching file -%s" % image_url4)
                                # pass
                                # raise e
                                # not able to fetch image from url

                else:

                    attr_slug = None
                    attr = None
                    prod_attr = None
                    # field
                    # treat rest as product attributes
                    slug_str = "%s %s " % (field,vendor.slug)
                    attr_slug = slugify(force_text(slug_str))
                    if attr_slug in attr_cache and attr_cache[attr_slug]:
                        attr = attr_cache[attr_slug]
                    else:

                        error_in_row = True
                        record_error += "attribute -%s does not exist ! ;" % attr_slug

                        attr_cache[attr_slug] = attr

                    if value and attr:
                        prod_attr = ProductAttribute(attribute=attr, value=value)
                        product_attributes.append(prod_attr)
                        product_attr_list.append({'attr':attr,'value':value})

            if name and not error_in_row:
                try:

                    # import pdb; pdb.set_trace()
                    # TODO:
                    # if product already exists update it
                    # else create it
                    if slug in prod_dict:
                        # update only image details as of now *********
                        # now update takes some other fields (description, detail_description, manufacturer, brand,
                        # technical_sheet_filepath, brochure_url, directions_for_use_url, tax_class, weight_in_grams,
                        # is_base_product, is_a_product_variant, base_product, sku, hsn_code, meta_keywords,
                        # meta_description, and categories, intra_state_taxes, inter_state_taxes)
                        logger.error("updating Product")
                        category_updated = False
                        inter_state_taxes_updated = False
                        intra_state_taxes_updated = False
                        product = prod_dict[slug]
                        if product:
                            update_fields = []

                            if description:
                                product.description = description
                                update_fields.append('description')
                            if bar_code:
                                product.bar_code = bar_code
                                update_fields.append('bar_code')
                            if detail_description:
                                product.detail_description = detail_description
                                update_fields.append('detail_description')
                            if manufacturer:
                                product.manufacturer = manufacturer
                                update_fields.append('manufacturer')
                            if brand_info:
                                product.brand_info = brand_info
                                update_fields.append('brand_info')
                            if brand:
                                product.brand = brand
                                update_fields.append('brand')
                            if technical_sheet_filepath:
                                product.technical_sheet_filepath = technical_sheet_filepath
                                update_fields.append('technical_sheet_filepath')
                            if brochure_url:
                                product.brochure_url = brochure_url
                                update_fields.append('brochure_url')
                            if directions_for_use_url:
                                product.directions_for_use_url = directions_for_use_url
                                update_fields.append('directions_for_use_url')
                            if tax_class:
                                product.tax_class = tax_class
                                update_fields.append('tax_class')
                            if weight_in_grams:
                                product.weight_in_grams = weight_in_grams
                                update_fields.append('weight_in_grams')
                            if is_base_product:
                                product.is_base_product = is_base_product
                                update_fields.append('is_base_product')
                            if cod_not_applicable:
                                product.cod_not_applicable = cod_not_applicable
                                update_fields.append('cod_not_applicable')
                            else:
                                product.cod_not_applicable = cod_not_applicable
                                update_fields.append('cod_not_applicable')
                            if is_a_product_variant:
                                product.is_a_product_variant = is_a_product_variant
                                update_fields.append('is_a_product_variant')
                            if base_product:
                                product.base_product = base_product
                                update_fields.append('base_product')
                            if sku:
                                product.sku = sku
                                update_fields.append('sku')
                            if hsn_code:
                                product.hsn_code = hsn_code
                                update_fields.append('hsn_code')
                            if meta_keywords:
                                product.meta_keywords = meta_keywords
                                update_fields.append('meta_keywords')
                            if meta_description:
                                product.meta_description = meta_description
                                update_fields.append('meta_description')
                            

                            if cats:
                                ecats = []
                                nonecats = []
                                objs = ProductCategories.objects.filter(product=product).filter(Q(category__in=cats))
                                for c in cats:
                                    if objs:
                                        if objs.filter(category=c).exists():
                                            ecats.append(c)
                                        else:
                                            nonecats.append(c)
                                    else:
                                        nonecats.append(c)
                                # print "Existing cats : ", ecats

                                notexistcats =ProductCategories.objects.filter(product=product).filter(
                                    ~Q(category__in=cats))
                                if notexistcats:
                                    # print "Not-Exist in cats : ", notexistcats
                                    notexistcats.delete()
                                    category_updated = True
                                for c in nonecats:
                                    # print "Non-Exist Category : ", c
                                    ProductCategories.objects.create(product=product, category=c)
                                    category_updated = True

                            if intra_state_taxes:
                                etaxes = []
                                nonetaxes = []
                                objs = IntraStateTax.objects.filter(product=product).filter(
                                    Q(tax_class__in=intra_state_taxes))
                                for t in intra_state_taxes:
                                    if objs:
                                        if objs.filter(tax_class=t).exists():
                                            etaxes.append(t)
                                        else:
                                            nonetaxes.append(t)
                                    else:
                                        nonetaxes.append(t)
                                # print "Existing taxes : ", etaxes

                                notexisttaxes = IntraStateTax.objects.filter(product=product).filter(
                                    ~Q(tax_class__in=intra_state_taxes))
                                if notexisttaxes:
                                    # print "Not-Exist in taxes : ", notexisttaxes
                                    notexisttaxes.delete()
                                    intra_state_taxes_updated = True
                                for t in nonetaxes:
                                    # print "Non-Exist Category : ", t
                                    IntraStateTax.objects.create(product=product, tax_class=t)
                                    intra_state_taxes_updated = True

                            if inter_state_taxes:
                                etaxes = []
                                nonetaxes = []
                                objs = InterStateTax.objects.filter(product=product).filter(
                                    Q(tax_class__in=inter_state_taxes))
                                for t in inter_state_taxes:
                                    if objs:
                                        if objs.filter(tax_class=t).exists():
                                            etaxes.append(t)
                                        else:
                                            nonetaxes.append(t)
                                    else:
                                        nonetaxes.append(t)
                                # print "Existing taxes : ", etaxes

                                notexisttaxes = InterStateTax.objects.filter(product=product).filter(
                                    ~Q(tax_class__in=inter_state_taxes))
                                if notexisttaxes:
                                    # print "Not-Exist in taxes : ", notexisttaxes
                                    notexisttaxes.delete()
                                    inter_state_taxes_updated = True
                                for t in nonetaxes:
                                    # print "Non-Exist Category : ", t
                                    InterStateTax.objects.create(product=product, tax_class=t)
                                    inter_state_taxes_updated = True

                            if len(product_attr_list) > 0:
                                eattr = []
                                noneattr = []
                                notexistattrs = None
                                for c in product_attr_list:
                                    objs = ProductAttribute.objects.filter(product=product,attribute=c.get('attr'))
                                    if objs:
                                        if objs.filter(attribute=c.get('attr')).exists():
                                            objs.update(value=c.get('value'))
                                            eattr.append(c)
                                        else:
                                            noneattr.append(c)
                                    else:
                                        noneattr.append(c)
                                # print "Existing product_attributes : ", eattr

                                    notexistattrs =ProductAttribute.objects.filter(product=product).filter(
                                        ~Q(attribute=c.get('attr')))
                                if notexistattrs:
                                    # print "Not-Exist in product_attr_list : ", notexistattrs
                                    notexistattrs.delete()
                                    attribute_updated = True
                                # print(noneattr,'noneattr')
                                for c in noneattr:
                                    # print "Non-Exist attribute : ", c
                                    ProductAttribute.objects.create(product=product, attribute=c.get('attr'),value=c.get('value'))
                                    attribute_updated = True

                            if image_url and img_temp:
                                product.image.save(
                                    "image.jpg", File(img_temp), save=True)
                                # update_fields.append('image')
                                if image_url_slug:
                                    product.image1_slug = image_url_slug
                                    update_fields.append('image1_slug')

                            if image_url2 and img_temp2:
                                product.image2.save(
                                    "image2.jpg", File(img_temp2), save=True)
                                if image_url2_slug:
                                    product.image2_slug = image_url2_slug
                                    update_fields.append('image2_slug')
                                # update_fields.append('image2')

                            if image_url3 and img_temp3:
                                product.image3.save(
                                    "image3.jpg", File(img_temp3), save=True)
                                # update_fields.append('image3')
                                if image_url3_slug:
                                    product.image3_slug = image_url3_slug
                                    update_fields.append('image3_slug')

                            if image_url4 and img_temp4:
                                product.image4.save(
                                    "image4.jpg", File(img_temp4), save=True)
                                # update_fields.append('image4')
                                if image_url4_slug:
                                    product.image4_slug = image_url4_slug
                                    update_fields.append('image4_slug')

                            if description or detail_description or manufacturer or brand or technical_sheet_filepath \
                                    or brochure_url or directions_for_use_url or tax_class or weight_in_grams\
                                    or is_base_product or cod_not_applicable or is_a_product_variant or base_product \
                                    or sku or hsn_code or meta_keywords or meta_description or brand_info \
                                    or category_updated or inter_state_taxes_updated or intra_state_taxes_updated \
                                    or img_temp or img_temp2 or img_temp3 or img_temp4:
                                product.save(update_fields=update_fields)
                                objects_added_modified += 1
                    else:
                        with transaction.atomic():
                            # print slug

                            # manufacturer # brand # sku # is_active # is_bestseller # is_featured
                            # quantity # detail_description # meta_keywords # meta_description
                            # image # image2 # image3 # image4
                            # image_thumbnail # image_thumbnail2 # image_thumbnail3 # image_thumbnail4
                            # image_caption # weight_in_grams # tax_class # intra_state_taxes # inter_state_taxes
                            # technical_sheet_filepath # brochure_url # directions_for_use_url
                            # stock_alert_threshold_qty # is_base_product # is_a_product_variant
                            # base_product # hsn_code
                            logger.error("Adding Product")

                            product = Product.objects.create(
                                title=name, slug=slug, bar_code=bar_code, vendor=vendor, description=description, detail_description=detail_description,
                                manufacturer=manufacturer, brand_info=brand_info,
                                technical_sheet_filepath=technical_sheet_filepath, brochure_url=brochure_url,
                                directions_for_use_url=directions_for_use_url, tax_class=tax_class,
                                weight_in_grams=weight_in_grams, is_base_product=is_base_product,
                                cod_not_applicable=cod_not_applicable, is_a_product_variant=is_a_product_variant,
                                base_product=base_product, sku=sku, hsn_code=hsn_code, meta_keywords=meta_keywords,
                                meta_description=meta_description)

                            for cat in cats:
                                ProductCategories.objects.create(product=product, category=cat)

                            for t in intra_state_taxes:
                                IntraStateTax.objects.create(product=product, tax_class=t)
                            for t in inter_state_taxes:
                                InterStateTax.objects.create(product=product, tax_class=t)

                            if image_url and img_temp:
                                product.image.save(
                                    "image.jpg", File(img_temp), save=True)
                                # product.save()
                                product.image1_slug=image_url_slug
                            if image_url2 and img_temp2:
                                product.image2.save(
                                    "image2.jpg", File(img_temp2), save=True)
                                # product.save()
                                product.image2_slug=image_url2_slug
                            if image_url3 and img_temp3:
                                product.image3.save(
                                    "image3.jpg", File(img_temp3), save=True)
                                # product.save()
                                product.image3_slug=image_url3_slug
                            if image_url4 and img_temp4:
                                product.image4.save(
                                    "image4.jpg", File(img_temp4), save=True)
                                # product.save()
                                product.image4_slug=image_url4_slug

                            if img_temp or img_temp2 or img_temp3 or img_temp4:
                                product.save()

                            if image_url_slug or image_url2_slug or image_url3_slug or image_url4_slug:
                                product.save()

                            # attach product
                            if len(product_attributes) > 0:
                                for prodattr in product_attributes:
                                    # print product
                                    product.attributes.add(prodattr, bulk=False)
                                    # product.productattribute_set.add(prodattr, bulk=False)

                            objects_added_modified += 1

                            prod_dict[slug] = product
                            # if slug in product_saved_dict:
                            #     pass
                            # else:
                            #     product_saved_dict[slug] = product

                except Exception as e:
                    # record_error +=  "error -%s while importing record-%s" % (e,  json.dumps(row))
                    record_error += "error -%s while importing record-%s" % (e, row)
                    errors.append(record_error)

            else:
                # record_error +=  "not able to import record - %s" % json.dumps(row)
                record_error += "not able to import record - %s" % row
                errors.append(record_error)

    message = "%s records added / updated." % objects_added_modified

    return (errors, message)