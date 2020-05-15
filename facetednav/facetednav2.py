from catalog.models import Category, Vendor, AttributeOption, Product, ProductAttribute, VendorProduct
from catalog.models import ProductCategories
from .models import CategorySummary, ProductAttributeSummary
from django.utils.text import slugify
from django.db import transaction
import logging
import uuid
logger = logging.getLogger(__name__)

import datetime


def sync_summary():

    # print "here"

    try:

        with transaction.atomic():
            # clear summaries ********
            # print "clear cat summ", datetime.datetime.now()

            CategorySummary.objects.all().delete()

            # print "clear attr summ", datetime.datetime.now()
            ProductAttributeSummary.objects.all().delete()

            # start building  summaries *******
            categories = Category.objects.filter(is_active=True)
            product_categories = ProductCategories.objects.all()

            attributes = AttributeOption.objects.all()
            # wire up attrbutes dict *****************
            attribute_dict = dict([(attr.id, attr) for attr in attributes])
            #***********************************

            prod_attrs = ProductAttribute.objects.all()
            for prod_attr in prod_attrs:
                prod_attr._slugified_value = slugify(prod_attr.value)

            # wireup prod attrs dict *************************
            attribute_product_dict = {}

            key = None
            prod_list = None
            for pa in prod_attrs:
                key = "%s___%s" % (pa.attribute_id, pa._slugified_value)
                if key in attribute_product_dict:
                    if not pa.product_id in attribute_product_dict[key]:
                        attribute_product_dict[key].append(pa.product_id)
                else:
                    prod_list = []
                    prod_list.append(pa.product_id)
                    attribute_product_dict[key] = prod_list

            #******************************************

            attribute_product_set_dict = {}
            for k, v in attribute_product_dict.items():
                attribute_product_set_dict[k] = set(v)

            # wireup a category dict *******************

            category_dict = dict([(cat.id, cat) for cat in categories])
            #**************************

            # wireup a category products map *****************

            category_product_dict = {}

            prod_list = None
            for pc in product_categories:
                if pc.category_id in category_product_dict:
                    category_product_dict[pc.category_id].append(pc.product_id)
                else:
                    prod_list = []
                    prod_list.append(pc.product_id)
                    category_product_dict[pc.category_id] = prod_list
            #*************************************

            vendor_products = VendorProduct.objects.select_related('product').filter(product__is_active=True, is_active=True)

            # wireup a vendor products map *****************
            vendor_product_dict = {}

            prod_list = None
            for vp in vendor_products:
                if vp.vendor_id in vendor_product_dict:
                    vendor_product_dict[vp.vendor_id].append(vp.product_id)
                else:
                    prod_list = []
                    prod_list.append(vp.product_id)
                    vendor_product_dict[vp.vendor_id] = prod_list
            #*************************************

            vendor_product_set_dict = {}
            for k, v in vendor_product_dict.items():
                vendor_product_set_dict[k] = set(v)

            # slug : CategorySummary
            category_summaries = {}
            key = None
            cat_summ_qs = CategorySummary.objects.all()
            for summ in cat_summ_qs:
                key = "%s-%s" % (summ.vendor_id, summ.category_slug)
                summ.product_count = 0
                summ.product_ids = ""
                summ._products = []
                category_summaries[key] = summ

            cat_summ = None
            vendors = Vendor.objects.filter(status='approved')
            for vendor in vendors:
                if vendor.id in vendor_product_dict:
                    vps = vendor_product_dict[vendor.id]

                    for cat in categories:
                        key = "%s-%s" % (vendor.id, cat.slug)
                        if key in category_summaries:
                            cat_summ = category_summaries[key]
                        else:
                            cat_summ = CategorySummary()
                            cat_summ.key = uuid.uuid1()
                            cat_summ.category_slug = cat.slug
                            cat_summ.product_count = 0
                            cat_summ.product_ids = ""
                            cat_summ.vendor_id = vendor.id
                            cat_summ._products = []
                            category_summaries[key] = cat_summ

                        if cat.id in category_product_dict:
                            cps = category_product_dict[cat.id]

                            for vp in vps:
                                if vp in cps:
                                    cat_summ.product_count += 1
                                    cat_summ._products.append(vp)
                                    # cat_summ.product_ids += vp.product_id

            # save category summary
            category_summary_list = []
            for key, cat_summ in category_summaries.items():
                if cat_summ._products:
                    cat_summ.product_ids = ",".join([str(id) for id in cat_summ._products])

                    # cat_summ.save()
                    category_summary_list.append(cat_summ)

            # print "create cat summ start", datetime.datetime.now()

            CategorySummary.objects.bulk_create(category_summary_list, 500)
            # print "create cat summ end", datetime.datetime.now()

            # product attribute summary**************************************

            prodattr_summaries = {}
            prodattr_summ_qs = ProductAttributeSummary.objects.all()

            key = None
            for summ in prodattr_summ_qs:
                key = "%s-%s-%s" % (summ.vendor_id, summ.attribute_slug, summ.attribute_value_slug)
                summ.product_count = 0
                summ.product_ids = ""
                summ._products = []

                prodattr_summaries[key] = summ

            key = None
            key2 = None
            prodattr_summ = None
            # vendors = Vendor.objects.all()

            prod_attr_summary_list = []
            for vendor in vendors:
                if vendor.id in vendor_product_set_dict:
                    # vps = vendor_product_dict[vendor.id]

                    vendor_prod_set = vendor_product_set_dict[vendor.id]

                    for k, attr_prod_set in attribute_product_set_dict.items():
                        attr_id, attr_value_slug = k.split('___')
                        attr_id = int(attr_id)

                        prod_ids = list(vendor_prod_set & attr_prod_set)

                        if len(prod_ids):

                            prodattr_summ = ProductAttributeSummary()
                            prodattr_summ.key = uuid.uuid1()
                            prodattr_summ.attribute_slug = attribute_dict[attr_id].slug
                            prodattr_summ.attribute_value = attr_value_slug
                            prodattr_summ.attribute_value_slug = attr_value_slug
                            prodattr_summ.product_count = len(prod_ids)
                            prodattr_summ.product_ids = ','.join([str(p_id) for p_id in prod_ids])
                            prodattr_summ.vendor_id = vendor.id

                            prod_attr_summary_list.append(prodattr_summ)
                            # prodattr_summ._products = []

            #         for prod_attr in prod_attrs:
            #             key = "%s-%s-%s" % (vendor.id, attribute_dict[prod_attr.attribute_id].slug, prod_attr._slugified_value)
            #             if key in prodattr_summaries:
            #                 prodattr_summ = prodattr_summaries[key]
            #             else:
            #                 prodattr_summ = ProductAttributeSummary()
            #                 prodattr_summ.attribute_slug = attribute_dict[prod_attr.attribute_id].slug
            #                 prodattr_summ.attribute_value = prod_attr.value
            #                 prodattr_summ.attribute_value_slug = prod_attr._slugified_value
            #                 prodattr_summ.product_count = 0
            #                 prodattr_summ.product_ids = ""
            #                 prodattr_summ.vendor_id = vendor.id
            #                 prodattr_summ._products = []

            #                 prodattr_summaries[key] = prodattr_summ

            #             key2 = "%s-%s" % (prod_attr.attribute_id, prod_attr._slugified_value)
            #             if key2 in attribute_product_dict:
            #                 aps = attribute_product_dict[key2]

            #                 for vp in vps:
            #                     if vp in aps:
            #                         if not vp in prodattr_summ._products:
            #                             prodattr_summ.product_count += 1
            #                             prodattr_summ._products.append(vp)
            #                         # prodattr_summ.product_ids += vp.product_id

            # # save prod attribute summary
            # prod_attr_summary_list = []
            # for key, prodattr_summ in prodattr_summaries.items():
            #     if prodattr_summ._products:
            #         prodattr_summ.product_ids = ",".join([str(id) for id in prodattr_summ._products])
            #     # prodattr_summ.save()

            #     prod_attr_summary_list.append(prodattr_summ)
            # #******************************************************************

            # print "create attr summ start", datetime.datetime.now()
            ProductAttributeSummary.objects.bulk_create(prod_attr_summary_list, 500)
            # print "create attr summ end", datetime.datetime.now()

            # prodattr_summaries = {}
            # prodattr_summ_qs = ProductAttributeSummary.objects.all()

            # key = None
            # for summ in prodattr_summ_qs:
            #     key = "%s-%s-%s" % (summ.vendor_id, summ.attribute_slug, summ.attribute_value_slug)
            #     summ.product_count = 0
            #     summ.product_ids = ""
            #     summ._products = []

            #     prodattr_summaries[key] = summ

            # key = None
            # key2 = None
            # prodattr_summ = None
            # # vendors = Vendor.objects.all()
            # for vendor in vendors:
            #     if vendor.id in vendor_product_dict:
            #         vps = vendor_product_dict[vendor.id]

            #         for prod_attr in prod_attrs:
            #             key = "%s-%s-%s" % (vendor.id, attribute_dict[prod_attr.attribute_id].slug, prod_attr._slugified_value)
            #             if key in prodattr_summaries:
            #                 prodattr_summ = prodattr_summaries[key]
            #             else:
            #                 prodattr_summ = ProductAttributeSummary()
            #                 prodattr_summ.attribute_slug = attribute_dict[prod_attr.attribute_id].slug
            #                 prodattr_summ.attribute_value = prod_attr.value
            #                 prodattr_summ.attribute_value_slug = prod_attr._slugified_value
            #                 prodattr_summ.product_count = 0
            #                 prodattr_summ.product_ids = ""
            #                 prodattr_summ.vendor_id = vendor.id
            #                 prodattr_summ._products = []

            #                 prodattr_summaries[key] = prodattr_summ

            #             key2 = "%s-%s" % (prod_attr.attribute_id, prod_attr._slugified_value)
            #             if key2 in attribute_product_dict:
            #                 aps = attribute_product_dict[key2]

            #                 for vp in vps:
            #                     if vp in aps:
            #                         if not vp in prodattr_summ._products:
            #                             prodattr_summ.product_count += 1
            #                             prodattr_summ._products.append(vp)
            #                         # prodattr_summ.product_ids += vp.product_id

            # # save prod attribute summary
            # prod_attr_summary_list = []
            # for key, prodattr_summ in prodattr_summaries.items():
            #     if prodattr_summ._products:
            #         prodattr_summ.product_ids = ",".join([str(id) for id in prodattr_summ._products])
            #     # prodattr_summ.save()

            #     prod_attr_summary_list.append(prodattr_summ)
            # #******************************************************************

            # print "create attr summ start", datetime.datetime.now()
            # # ProductAttributeSummary.objects.bulk_create(prod_attr_summary_list, 500)
            # print "create attr summ end", datetime.datetime.now()

    except Exception as e:
        # print e
        raise e

    return {'category_summaries': category_summaries, 'prodattr_summaries': prodattr_summaries}
