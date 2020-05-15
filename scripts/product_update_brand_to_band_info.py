from django.db.models import Q

from catalog.models import Brand, Product
from executive.models import Executive
from facetednav.models import ProductAttributeSummary
from django.db import transaction
import collections
from django.utils.text import slugify

def run():
    brand_qs = Brand.objects.all()
    brand_dict = {}
    for brand in brand_qs:
        brand_dict[slugify(brand.title)]=brand
    product_qs = Product.objects.filter(is_active=True, brand_info=None)
    with transaction.atomic():
        for product in product_qs:

            if slugify(str(product.brand)) in brand_dict.keys():
                try:
                    brand_inst = brand_dict[slugify(str(product.brand))]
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
                    import traceback; traceback.print_exc();
                    print(e)
                    raise e
            else:
                pass
                print(slugify(str(product.brand)))
