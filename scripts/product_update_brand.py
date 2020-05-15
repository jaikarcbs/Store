from django.db.models import Q

from catalog.models import Brand, Product
from executive.models import Executive
from facetednav.models import ProductAttributeSummary
from django.db import transaction
import collections
from django.utils.text import slugify

# from django_mysql.models import SetF

def run():

    pas = ProductAttributeSummary.objects.filter(attribute_slug='product_manufacturer').order_by('attribute_slug','attribute_value')
    brand_product_dict = {}
    brand_qs = Brand.objects.all()
    brand_dict = {}

    product_qs = Product.objects.filter(is_active=True)

    prod_brand_dict = collections.defaultdict(list)
    product_dict = {}
    for product in product_qs:
        product_dict[product.id]=product
        if product.brand:
            prod_brand_dict[slugify(str(product.brand))].append(product.id)

    for brand_slug, prod_ids in prod_brand_dict.items():
        brand_product_dict[brand_slug] = prod_ids
    for brand in brand_qs:
        brand_dict[brand.slug]=brand 

    # assert False
    for p in pas:
        tmp_product_ids = p.product_ids.split(",")
        product_ids = [ int(prod_id) for prod_id in tmp_product_ids if prod_id]
        brand_product_dict[str(p.attribute_value)] = product_ids
        

    with transaction.atomic():
        for brand_slug , product_id_list in brand_product_dict.items():
            brand_inst = None
            if brand_slug in brand_dict.keys():
                brand_inst = brand_dict[brand_slug]
            for product_id in product_id_list:
                if product_id in product_dict.keys():
                    # print(product_id)
                    try:
                        product = product_dict[product_id]
                        product.brand_info = brand_inst
                        # product.image = None
                        # product.image2 = None
                        # product.image3 = None
                        # product.image4 = None
                        # product.image_thumbnail = None
                        # product.image_thumbnail2 = None
                        # product.image_thumbnail3 = None
                        # product.image_thumbnail4 = None
                        product.save()
                        
                    except Exception as e:
                        print(e)
                        raise e
            # print(brand_inst, product_id_list)



