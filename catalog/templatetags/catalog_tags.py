from __future__ import unicode_literals
from mptt.utils import previous_current_next, tree_item_iterator
from django import template
from django.contrib.messages.utils import get_level_tags
from django.utils.encoding import force_text

from cart import cart2
register = template.Library()
import collections
import attr

from django.db.models import Sum
from facetednav.models import ProductAttributeSummary, CategorySummary
from catalog.models import Category, Vendor, Brand, Product, ProductCategories, ProductStockSummary
from django.contrib.flatpages.models import FlatPage
from django.core.cache import cache
import logging
logger = logging.getLogger(__name__)
from catalog import catalog_helper
from django.shortcuts import get_object_or_404
from accounts.models import UserProfile
from checkout.models import ProductStockSummary
from myutils.preffered_vendors import get_pref_vendors
from django.conf import settings


@register.inclusion_tag("tags/cart_box.html")
def cart_box(request):
    # vendor_qs = Vendor.objects.filter(status='approved')
    # vendor_dict = dict( [ (str(v.id), v) for v in vendor_qs])

    cart_items = cart2.get_cart_items(request)
    # vendor_carts = cart2.group_cart_by_vendor(cart_items, vendor_dict)
    # cart_total = cart2.get_vendor_carts_total(vendor_carts)
    cart_item_count = cart2.cart_distinct_item_count(cart_items)

    return {'cart_item_count': cart_item_count            # , 'cart_items': cart_items
            # , 'cart_total':cart_total
            # , 'vendor_carts': vendor_carts
            , 'request': request}


@register.inclusion_tag("tags/category_list.html")
def category_list(request, categories, request_path, vendor_slug):

    # this should happen behind the objectmanager #######################
    category_key = "categories"
    categories = None
    if settings.USE_CACHE:
        categories = cache.get(category_key)

    if categories:
        logger.debug("fetching categories from cache")

    if categories is None:
        logger.debug("fetching categories from db")
        categories = Category.objects.filer(is_active=True)
        # store for ever or until cache invalidation(any change in category, we shd delete the cache)
        # we shd also give option of manually  clearing the cache either as a whole
        # or individual chunks
        if settings.USE_CACHE:
            cache.set(category_key, categories, None)

    #######################################################################

    return {
        'active_categories': categories,  # categories, #active_categories,
        'request_path': request_path,
        'vendor_slug': vendor_slug,
        # 'rootnodes' : rootnodes,
    }


@register.inclusion_tag("tags/category_list2.html")
def category_list2(request):

    # this should happen behind the objectmanager #######################
    categories = None

    category_key = "categories"
    categories = None
    if settings.USE_CACHE:
        categories = cache.get(category_key)

    if categories:
        logger.debug("fetching categories from cache")

    if categories is None:
        logger.debug("fetching categories from db")
        categories = Category.objects.filter(is_active=True)
        # store for ever or until cache invalidation(any change in category, we shd delete the cache)
        # we shd also give option of manually  clearing the cache either as a whole
        # or individual chunks
        if settings.USE_CACHE:
            cache.set(category_key, categories, None)

    #######################################################################

    return {
        'active_categories': categories,  # categories, #active_categories,
    }


def split_seq(seq, size):
    newseq = []
    splitsize = 1.0 / size * len(seq)
    for i in range(size):
        newseq.append(seq[int(round(i * splitsize)):int(round((i + 1) * splitsize))])
    return newseq

# @register.inclusion_tag("tags/category_list3.html")


@register.inclusion_tag("tags/category_list_yamm_site.html")
def category_list33(request):

    # if vendor_slug is None:
    #     raise AttributeError("No Vendor specified in url !")

    # vendor = None
    # vendor = get_object_or_404(Vendor, slug=vendor_slug, status=Vendor.VENDOR_STATUSES.approved)

    # category menu ***************************************************

    # category ******** prod ids **********************
    summ_qs = CategorySummary.objects.filter(vendor__status='approved', product_count__gt=0)
    cat_product_ids_dict = {}
    prod_ids = []
    for s in summ_qs:
        prod_ids = [int(prod_id) for prod_id in s.product_ids.split(',') if prod_id]
        cat_product_ids_dict[s.category_slug] = set(prod_ids)

    # brand **** attr prod ids *****************
    attr_summ_qs = ProductAttributeSummary.objects.filter(attribute_slug='product_manufacturer', vendor__status='approved', product_count__gt=0)
    attr_product_ids_dict = {}
    prod_ids = []
    for s in attr_summ_qs:
        prod_ids = [int(prod_id) for prod_id in s.product_ids.split(',') if prod_id]
        attr_product_ids_dict[s.attribute_value_slug] = set(prod_ids)

    category_slugs = [summ.category_slug for summ in summ_qs]

    cat_qs = Category.objects.filter(is_active=True, slug__in=category_slugs)

    cat_and_desc = Category.objects.get_queryset_descendants(cat_qs, True)

    cat_family = Category.objects.get_queryset_ancestors(cat_and_desc, True)

    # for c in cat_family:
    #     print '--' * c.level, c.slug, c.lft, c.rght

    shop_by_cat_hier = build_cat_hier(request, cat_family)
    cat_columns = split_seq(shop_by_cat_hier, 4)

    # brand menu ***********************************************************
    attr_summ_list = [s.attribute_value_slug for s in attr_summ_qs if s.attribute_value_slug]

    brand_qs = Brand.objects.filter(slug__in=attr_summ_list)

    brand_cats = []
    for brand in brand_qs:

        cat_and_desc = Category.objects.get_queryset_descendants(brand.categories.all(), True)

        cat_brand_match = []
        brand_prod_set = set()
        if brand.slug in attr_product_ids_dict:
            brand_prod_set = attr_product_ids_dict.get(brand.slug, set())

        for cat in cat_and_desc:
            if cat.slug in cat_product_ids_dict:
                cat_prod_set = cat_product_ids_dict.get(cat.slug, set())

                tmp_set = brand_prod_set & cat_prod_set

                if tmp_set:
                    cat_brand_match.append(cat)

        slugs = [cat.slug for cat in cat_brand_match]

        cat_and_desc_latest = Category.objects.get_queryset_descendants(Category.objects.filter(slug__in=slugs), True)
        cat_family = Category.objects.get_queryset_ancestors(cat_and_desc_latest, True)
        brand_cats.append((brand, cat_family))

        # print brand
        # for c in cat_family:
        #     print '--' * c.level , c.slug , c.lft , c.rght

    brand_infos = []
    for brand, cat_family in brand_cats:
        # print brand, cat_family

        cat_hier = build_cat_hier2(cat_family)

        if cat_hier:
            # brand_info2 = BrandInfo2(request.build_absolute_uri(reverse('brand-detail', args=[brand.id, ])), brand.created, brand.modified, brand.title, brand.description, brand.slug, "", cat_hier)

            brand_infos.append((brand, cat_hier, True))

    display_columns = []
    if brand_infos:
        display_columns = split_seq(brand_infos, 4)

    # this should happen behind the objectmanager #######################

    # cat_qs = Category.objects.filter(is_active=True)

    # cat_summs_qs_dict = dict(CategorySummary.objects.values_list('category_slug').annotate(prod_count=Sum('product_count')))

    # build category structures****
    # category_tuple = catalog_helper.build_category_structures(cat_qs, cat_summs_qs_dict)
    # cat_dict_by_id, cat_parent_dict, cat_tree, cat_tree_list, partial_cat_tree_dict = category_tuple

    # cat_list = [(slug, cat_list) for slug, cat_list in partial_cat_tree_dict.items() if cat_list[0][2]]
    # cat_columns = split_seq(cat_list, 4)

    # # build brand structure***
    # brands = Brand.objects.all().prefetch_related('categories').order_by('title')

    # brand_list = []
    # brand_has_products = False
    # # brand_count = 0
    # for brand in brands:
    #     brand_cat_list = []
    #     brand_has_products = False
    #     for cat in brand.categories.all():
    #         if cat.slug in partial_cat_tree_dict:
    #             cat_list = partial_cat_tree_dict[cat.slug]
    #             # print cat_list
    #             brand_cat_list.extend(cat_list)

    #             if brand_has_products == False and cat_list:
    #                 if cat_list[0][2] > 0:
    #                     brand_has_products = True
    #     if brand_has_products:
    #         # brand_count += 1
    #         brand_list.append((brand, brand_cat_list, brand_has_products))

    # display_columns = []
    # if brand_list:
    #     display_columns = split_seq(brand_list, 4)

    # build other category structures******

    # cat_qs = Category.objects.filter(is_active=True)
    # cat_summs_qs_dict = dict(CategorySummary.objects.filter(vendor__status='approved').values_list('category_slug', 'product_count'))

    # # # build category structures****
    # category_tuple = catalog_helper.build_category_structures(cat_qs, cat_summs_qs_dict)
    # cat_dict_by_id, cat_parent_dict, cat_tree, cat_tree_list, partial_cat_tree_dict = category_tuple

    # # build other category structures******
    # other_cats = Category.objects.filter(show_in_main_menu=True, is_active=True).order_by('menu_order')

    # other_cat_list = []
    # for cat in other_cats:
    #     if cat.slug in partial_cat_tree_dict:
    #         cat_list = partial_cat_tree_dict[cat.slug]
    #         # print cat_list
    #         other_cat_list.append((cat, cat_list, ))

    # print other_cat_list

    # print shop_by_cat_hier

    other_cat_list = []

    show_in_main_menu = False

    for k, cat_hier_list in shop_by_cat_hier:
        show_in_main_menu = False

        for tup in cat_hier_list:
            c, _, _ = tup
            if c.show_in_main_menu == True:
                show_in_main_menu = True
                break
        if show_in_main_menu:
            other_cat_list.append((cat_hier_list[0][0], cat_hier_list))

    return {
        'brands': brand_infos,  # brand_list,  # categories, #active_categories,
        'other_cats': other_cat_list,
        # 'cats': cat_tree_list,
        # 'partial_cat_tree_dict': partial_cat_tree_dict,
        'display_columns': display_columns,
        'cat_columns': cat_columns,
    }


def build_cat_hier(request, cat_family):

    cat_hier = []
    cats = []

    cat_split = []

    for p, c, n in previous_current_next(cat_family):
        # starting new root
        if c.lft == 1:
            if cats:
                cat_split.append(('placeholder_slug', cats))
            cats = []

        cats.append((c, '-' * (c.level + 1), 1))

        if not n:
            cat_split.append(('placeholder_slug', cats))

    # for cats in cat_split:
    #     print cats
        # cat_hier.append(build_cat_hier_internal(request, cats))
    return cat_split


def build_cat_hier2(cat_family):

    return [(c, '-' * (c.level + 1), 1) for c in cat_family]


@register.inclusion_tag("tags/category_list_yamm.html")
def category_list44(request, vendor_slug):

    if vendor_slug is None:
        raise AttributeError("No Vendor specified in url !")

    vendor = None
    vendor = get_object_or_404(Vendor, slug=vendor_slug, status=Vendor.VENDOR_STATUSES.approved)

    # category menu ***************************************************

    # category ******** prod ids **********************
    summ_qs = CategorySummary.objects.filter(vendor=vendor, product_count__gt=0)
    cat_product_ids_dict = {}
    prod_ids = []
    for s in summ_qs:
        prod_ids = [int(prod_id) for prod_id in s.product_ids.split(',') if prod_id]
        cat_product_ids_dict[s.category_slug] = set(prod_ids)

    # brand **** attr prod ids *****************
    attr_summ_qs = ProductAttributeSummary.objects.filter(attribute_slug='product_manufacturer', vendor=vendor, product_count__gt=0)
    attr_product_ids_dict = {}
    prod_ids = []
    for s in attr_summ_qs:
        prod_ids = [int(prod_id) for prod_id in s.product_ids.split(',') if prod_id]
        attr_product_ids_dict[s.attribute_value_slug] = set(prod_ids)

    category_slugs = [summ.category_slug for summ in summ_qs]

    cat_qs = Category.objects.filter(is_active=True, slug__in=category_slugs)

    cat_and_desc = Category.objects.get_queryset_descendants(cat_qs, True)

    cat_family = Category.objects.get_queryset_ancestors(cat_and_desc, True)

    # for c in cat_family:
    #     print '--' * c.level, c.slug, c.lft, c.rght

    shop_by_cat_hier = build_cat_hier(request, cat_family)
    cat_columns = split_seq(shop_by_cat_hier, 4)

    # brand menu ***********************************************************
    attr_summ_list = [s.attribute_value_slug for s in attr_summ_qs if s.attribute_value_slug]

    brand_qs = Brand.objects.filter(slug__in=attr_summ_list)

    brand_cats = []
    for brand in brand_qs:

        cat_and_desc = Category.objects.get_queryset_descendants(brand.categories.all(), True)

        cat_brand_match = []
        brand_prod_set = set()
        if brand.slug in attr_product_ids_dict:
            brand_prod_set = attr_product_ids_dict.get(brand.slug, set())

        for cat in cat_and_desc:
            if cat.slug in cat_product_ids_dict:
                cat_prod_set = cat_product_ids_dict.get(cat.slug, set())

                tmp_set = brand_prod_set & cat_prod_set

                if tmp_set:
                    cat_brand_match.append(cat)

        slugs = [cat.slug for cat in cat_brand_match]

        cat_and_desc_latest = Category.objects.get_queryset_descendants(Category.objects.filter(slug__in=slugs), True)
        cat_family = Category.objects.get_queryset_ancestors(cat_and_desc_latest, True)
        brand_cats.append((brand, cat_family))

        # print brand
        # for c in cat_family:
        #     print '--' * c.level , c.slug , c.lft , c.rght

    brand_infos = []
    for brand, cat_family in brand_cats:
        # print brand, cat_family

        cat_hier = build_cat_hier2(cat_family)

        if cat_hier:
            # brand_info2 = BrandInfo2(request.build_absolute_uri(reverse('brand-detail', args=[brand.id, ])), brand.created, brand.modified, brand.title, brand.description, brand.slug, "", cat_hier)

            brand_infos.append((brand, cat_hier, True))

    display_columns = []
    if brand_infos:
        display_columns = split_seq(brand_infos, 4)

    # for b in brand_infos:
    #     print b

    # cat_qs = Category.objects.filter(is_active=True)
    # cat_summs_qs_dict = dict(CategorySummary.objects.filter(vendor__slug=vendor_slug).values_list('category_slug', 'product_count'))

    # # # build category structures****
    # category_tuple = catalog_helper.build_category_structures(cat_qs, cat_summs_qs_dict)
    # cat_dict_by_id, cat_parent_dict, cat_tree, cat_tree_list, partial_cat_tree_dict = category_tuple

    # # build other category structures******
    # other_cats = Category.objects.filter(show_in_main_menu=True, is_active=True).order_by('menu_order')

    # other_cat_list = []
    # for cat in other_cats:
    #     if cat.slug in partial_cat_tree_dict:
    #         cat_list = partial_cat_tree_dict[cat.slug]
    #         # print cat_list
    #         other_cat_list.append((cat, cat_list, ))

    # # for c in other_cat_list:
    # #     print c

    other_cat_list = []

    show_in_main_menu = False

    for k, cat_hier_list in shop_by_cat_hier:
        show_in_main_menu = False

        for tup in cat_hier_list:
            c, _, _ = tup
            if c.show_in_main_menu == True:
                show_in_main_menu = True
                break
        if show_in_main_menu:
            other_cat_list.append((cat_hier_list[0][0], cat_hier_list))

    return {
        'brands': brand_infos,  # brand_list,  # categories, #active_categories,
        'other_cats': other_cat_list,
        'vendor_slug': vendor_slug,
        # 'cats': cat_tree_list,
        # 'partial_cat_tree_dict': partial_cat_tree_dict,
        'display_columns': display_columns,
        'cat_columns': cat_columns,
    }


@register.inclusion_tag("tags/footer.html")
def footer_links():
    flatpage_list = FlatPage.objects.all()
    return {'flatpage_list': flatpage_list}

@attr.s
class PCat(object):
    """docstring for PCat"""

    cat = attr.ib()
    children = attr.ib(default=attr.Factory(list))
    has_stock = attr.ib(default=True)


def make_tree(cats, stock_dict, cat_slugs_list = []):
    # dict of parent and child nodes
    parent_child_dict = collections.defaultdict(list)
    for c in cats:
        
        parent_child_dict[c.parent_id].append(c)
    # identify root cats
    root_cats = [c for c in cats if not c.parent ]
    tree = build_tree(root_cats, parent_child_dict, stock_dict, cat_slugs_list)
    return tree


def build_tree(root_cats, parent_child_dict, stock_dict, cat_slugs_list=[]):
    tree=[]
    for root_cat in root_cats:
        if root_cat.id not in parent_child_dict:
            # it is a leaf node
            if stock_dict.get(root_cat.id, None):
                if root_cat.slug in cat_slugs_list:
                # print(root_cat.slug, stock_dict.get(root_cat.id, None))
                    tree.append(PCat(root_cat, []  ))
        else:
            #it must have  child node
            children=parent_child_dict.get(root_cat.id, [])
        # has_stock = stock_dict.get(root_cat.id, None)
            child_tree = build_tree(children, parent_child_dict, stock_dict, cat_slugs_list)
            if child_tree:
                tree.append(PCat(root_cat, child_tree  ))
    return tree

#used need to change
@register.inclusion_tag("tags/category_list_yamm_site.html")
def category_list3(request):
    # print("ahassh")
    vendor_slug = None
    if 'vendor' in request.path:
        print(request.path)
        req_splits = request.path.split('/')
        try:
            # pass
            v_indx = req_splits.index("vendor")
            vendor_slug = req_splits[v_indx+1]
            print(vendor_slug)
        except Exception as e:
            pass
    if not vendor_slug:
        try:
            vendor_slug = request.GET.get('vendor_slug')
        except Exception as e:
            pass
    
    # print(vendor_slug, "vendor_slug")
    show_custom_cart = False
    if request.user.is_authenticated and (not request.user.is_superuser) and (not request.user.is_staff):

        prof = UserProfile.objects.get(user=request.user)

        if prof.customer_cat:
            show_custom_cart = prof.customer_cat.show_custom_cart

    #remove if not required
    preferred_vendors = get_pref_vendors(request)
    preferred_vendors_slug = [v.slug for v in preferred_vendors]
    if vendor_slug:
        preferred_vendors_slug = [vendor_slug]
    else:
        preferred_vendors_slug = [v.slug for v in preferred_vendors]
    # print(preferred_vendors_slug, 'preferred_vendors')
    on_stock_prod_ids = ProductStockSummary.objects.filter(quantity__gt=0, vendor_product__vendor__slug__in=preferred_vendors_slug).values_list('vendor_product__product_id', flat=True)

    # on_stock_prod_ids = ProductStockSummary.objects.filter(quantity__gt=0).values_list('vendor_product__product_id', flat=True)

    on_stock_prod_ids = set(on_stock_prod_ids)

    prod_sum_cat_dict = collections.defaultdict(list)
    # category ******** prod ids **********************
    summ_qs = CategorySummary.objects.filter(vendor__status='approved', product_count__gt=0, vendor__slug__in=preferred_vendors_slug)
    for summ in summ_qs:
        prod_ids = [int(prod_id) for prod_id in summ.product_ids.split(',') if prod_id and int(prod_id) in on_stock_prod_ids]

        prod_sum_cat_dict[summ] = set(prod_ids)
    summs_list = []
    for summ, list_prod_ids in prod_sum_cat_dict.items():
        if len(list_prod_ids) > 0:
            summs_list.append(summ)

    category_slugs = [summ.category_slug for summ in summs_list]
    # print(category_slugs, "category_slugs")

    stock_dict = {}
    all_categories_qs = Category.objects.filter(is_active=True).select_related('parent')
    for cat in all_categories_qs:
        if cat.slug in category_slugs:
            stock_dict[cat.id]=True
        else:
            stock_dict[cat.id]=False
    cats_tree_key = "cats_tree"
    # cache.delete(cats_tree_key)
    if settings.USE_CACHE:
        print("used cache", )
        cats_tree = cache.get(cats_tree_key)
        # print(cats_tree)
    else:
        cats_tree = None
    if cats_tree:
        logger.debug("getting category tree from cache")
        print("getting category tree from cache")

    if not cats_tree:
        logger.debug("constructing category tree")
        print("constructing category tree")
        # store for ever or until cache invalidation(any change in category, we shd delete the cache)
        # we shd also give option of manually  clearing the cache either as a whole
        # or individual chunks
        cats_tree = make_tree(all_categories_qs, stock_dict, category_slugs)
        # print(cats_tree)
        if settings.USE_CACHE:
            cache.set(cats_tree_key, cats_tree, timeout=None)

            # print(sets)


    cat_qs = Category.objects.filter(is_active=True, slug__in=category_slugs).select_related('parent')

    attr_summ_qs = ProductAttributeSummary.objects.filter(attribute_slug='product_manufacturer', vendor__status='approved', product_count__gt=0)

    cat_and_desc = Category.objects.get_queryset_descendants(cat_qs, True)

    cat_family = Category.objects.get_queryset_ancestors(cat_and_desc, True)


    shop_by_cat_hier = build_cat_hier(request, cat_family)
    cat_columns = split_seq(shop_by_cat_hier, 4)

    other_cat_list = []

    show_in_main_menu = False

    for k, cat_hier_list in shop_by_cat_hier:
        show_in_main_menu = False

        for tup in cat_hier_list:
            c, _, _ = tup
            if c.show_in_main_menu == True:
                show_in_main_menu = True
                break
        if show_in_main_menu:
            other_cat_list.append((cat_hier_list[0][0], cat_hier_list))
    # print(cats_tree,"cats_tree")
    return {
        'other_cats': other_cat_list,
        'cat_columns': cat_columns,
        'show_custom_cart': show_custom_cart,
        'cats_tree':cats_tree,
    }


@register.inclusion_tag("tags/category_list_yamm.html")
def category_list4(request, vendor_slug):

    if vendor_slug is None:
        raise AttributeError("No Vendor specified in url !")

    vendor = None
    vendor = get_object_or_404(Vendor, slug=vendor_slug, status=Vendor.VENDOR_STATUSES.approved)

    # category menu ***************************************************

    # category ******** prod ids **********************
    summ_qs = CategorySummary.objects.filter(vendor=vendor, product_count__gt=0)
    cat_product_ids_dict = {}
    prod_ids = []
    for s in summ_qs:
        prod_ids = [int(prod_id) for prod_id in s.product_ids.split(',') if prod_id]
        cat_product_ids_dict[s.category_slug] = set(prod_ids)

    # brand **** attr prod ids *****************
    attr_summ_qs = ProductAttributeSummary.objects.filter(attribute_slug='product_manufacturer', vendor=vendor, product_count__gt=0)
    attr_product_ids_dict = {}
    prod_ids = []
    for s in attr_summ_qs:
        prod_ids = [int(prod_id) for prod_id in s.product_ids.split(',') if prod_id]
        attr_product_ids_dict[s.attribute_value_slug] = set(prod_ids)

    category_slugs = [summ.category_slug for summ in summ_qs]

    cat_qs = Category.objects.filter(is_active=True, slug__in=category_slugs)

    cat_and_desc = Category.objects.get_queryset_descendants(cat_qs, True)

    cat_family = Category.objects.get_queryset_ancestors(cat_and_desc, True)

    roots = Category.objects.add_related_count(Category.objects.root_nodes().filter(is_active=True, id__in=cat_family.values('id')),
                                               ProductCategories, 'category', 'product_counts',
                                               cumulative=True).order_by('name').filter(is_active=True)
    category_tree = []
    category_tree = get_tree(roots)

    # for c in cat_family:
    #     print '--' * c.level, c.slug, c.lft, c.rght

    shop_by_cat_hier = build_cat_hier(request, cat_family)
    cat_columns = split_seq(shop_by_cat_hier, 4)

    # brand menu ***********************************************************
    attr_summ_list = [s.attribute_value_slug for s in attr_summ_qs if s.attribute_value_slug]

    brand_qs = Brand.objects.filter(slug__in=attr_summ_list).order_by('title')

    brand_cats = []
    for brand in brand_qs:

        # cat_and_desc = Category.objects.get_queryset_descendants(brand.categories.all(), True)
        #
        # cat_brand_match = []
        # brand_prod_set = set()
        # if brand.slug in attr_product_ids_dict:
        #     brand_prod_set = attr_product_ids_dict.get(brand.slug, set())
        #
        # for cat in cat_and_desc:
        #     if cat.slug in cat_product_ids_dict:
        #         cat_prod_set = cat_product_ids_dict.get(cat.slug, set())
        #
        #         tmp_set = brand_prod_set & cat_prod_set
        #
        #         if tmp_set:
        #             cat_brand_match.append(cat)
        #
        # slugs = [cat.slug for cat in cat_brand_match]
        #
        # cat_and_desc_latest = Category.objects.get_queryset_descendants(Category.objects.filter(slug__in=slugs), True)
        # cat_family = Category.objects.get_queryset_ancestors(cat_and_desc_latest, True)
        brand_cats.append((brand, []))

        # print brand
        # for c in cat_family:
        #     print '--' * c.level , c.slug , c.lft , c.rght

    brand_infos = []
    for brand, cat_family in brand_cats:
        # print brand, cat_family

        # cat_hier = build_cat_hier2(cat_family)
        #
        # if cat_hier:
        #     # brand_info2 = BrandInfo2(request.build_absolute_uri(reverse('brand-detail', args=[brand.id, ])), brand.created, brand.modified, brand.title, brand.description, brand.slug, "", cat_hier)
        #
        #     brand_infos.append((brand, cat_hier, True))
        brand_infos.append((brand, [], True))

    display_columns = []
    if brand_infos:
        display_columns = split_seq(brand_infos, 4)

    # for b in brand_infos:
    #     print b

    # cat_qs = Category.objects.filter(is_active=True)
    # cat_summs_qs_dict = dict(CategorySummary.objects.filter(vendor__slug=vendor_slug).values_list('category_slug', 'product_count'))

    # # # build category structures****
    # category_tuple = catalog_helper.build_category_structures(cat_qs, cat_summs_qs_dict)
    # cat_dict_by_id, cat_parent_dict, cat_tree, cat_tree_list, partial_cat_tree_dict = category_tuple

    # # build other category structures******
    # other_cats = Category.objects.filter(show_in_main_menu=True, is_active=True).order_by('menu_order')

    # other_cat_list = []
    # for cat in other_cats:
    #     if cat.slug in partial_cat_tree_dict:
    #         cat_list = partial_cat_tree_dict[cat.slug]
    #         # print cat_list
    #         other_cat_list.append((cat, cat_list, ))

    # # for c in other_cat_list:
    # #     print c

    other_cat_list = []

    show_in_main_menu = False

    for k, cat_hier_list in shop_by_cat_hier:
        show_in_main_menu = False

        for tup in cat_hier_list:
            c, _, _ = tup
            if c.show_in_main_menu == True:
                show_in_main_menu = True
                break
        if show_in_main_menu:
            other_cat_list.append((cat_hier_list[0][0], cat_hier_list))

    return {
        'brands': brand_infos,  # brand_list,  # categories, #active_categories,
        'other_cats': other_cat_list,
        'vendor_slug': vendor_slug,
        # 'cats': cat_tree_list,
        # 'partial_cat_tree_dict': partial_cat_tree_dict,
        'display_columns': display_columns,
        'cat_columns': cat_columns,
        'category_tree': category_tree,
    }




#for cloud_360 home page data
# from .templatetags.catalog_tags import category_list3
from django.urls import reverse
from myecommshop import settings
from myecommshop.settings import (DEFAULT_FALLBACK_CITY, DOMAIN_PREFIX,
                                  SITE_NAME, SITE_URL,
                                  NO_IMAGE_PLACEHOLDER_NAME_150x150,
                                  NO_IMAGE_PLACEHOLDER_NAME_200x100,
                                  NO_IMAGE_PLACEHOLDER_NAME_250x250)
from search import search
from catalog.models import AttributeOption,ProductAttribute
from catalog.views import replace_or_delete_query_param,build_products,build_facet,catalog_ranking_sort_order,build_availability_facet,build_sort_facet,build_discount_percent_facet_api,build_new_arrivals_facet_api,build_cod_facet,build_review_rating_facet_api,build_price_range_facet,build_filter_reset_urls
from facetednav.models import ProductAttributeSummary
@register.inclusion_tag("tags/cloud_data.html")
def cloud_homepage(request):
    # homepage_config = cloud_make_homepage_config()
    # page = request.GET.get("page", 1)
    page = 1
    no_of_products = settings.PRODUCTS_PER_PAGE
    MEDIA_URL = settings.MEDIA_URL
    products_found = 0
    cust_category = None
    show_paginator = False
    vendors = []
    categories = []

    site_name = SITE_NAME
    no_image_placeholder_path = NO_IMAGE_PLACEHOLDER_NAME_200x100

    search_categories_tree = None
    show_extra_filters_url = "&exf"

    sort_order = "popularrank"
    instock = "default"
    min_price = "1"
    max_price = "*"
    kwargs = {}
    show_extra_filters = True
    search_url_full_path = request.get_full_path()
    search_url_full_path = replace_or_delete_query_param(search_url_full_path, {'page': ''}, replace=False, delete=True)
    # append if any other parameters required in url
    search_url = reverse('search_products')
    show_extra_filters_url = "&exf"
    search_url_full_path = replace_or_delete_query_param(search_url_full_path, {'exf': ''}, replace=True, delete=False)

    availability_facet = build_availability_facet()
    sort_facet = build_sort_facet()
    discount_percent_facet = build_discount_percent_facet_api()
    new_arrivals_facet = build_new_arrivals_facet_api()
    cod_facet = build_cod_facet()
    review_rating_facet = build_review_rating_facet_api()
    price_range_facet = build_price_range_facet(min_price, max_price)

    reset_urls_dict = build_filter_reset_urls(search_url_full_path)

    # Customer category related discount
    if request.user.is_authenticated and not request.user.is_staff and not request.user.is_superuser:
        cust = UserProfile.objects.select_related(
            'customer_cat').get(user=request.user)
        cust_category = cust.customer_cat

    catalog_rank_sort_order = catalog_ranking_sort_order()
    sorting_list = sort_facet.get(sort_order).get('sort')
    sorting_list.insert(0, catalog_rank_sort_order.get('vendor'))

    kwargs.update({
        "products_per_page": no_of_products,
        "instock": availability_facet.get(instock).get('instock'),
        "sort": sorting_list,
        "min-price": min_price,
        "max-price": max_price,
        "for_api": 'all_products',
        "page" : page ,
    })

    data = search.get_products_solr("*:*", **kwargs)
    response = data.get('response')
    products_found = response.get('numFound')
    products = build_products(request, cust_category, data)

    if products_found > no_of_products:
        show_paginator = True

    vendor_list, categories_list, brand_list, price, discount_percent = build_facet(
        request, search_url_full_path, data, show_extra_filters, categories, [], [])


   
    # right_nav_attr_slugs = []
    # attr_slugs = []

    # prod_attrs_qs = ProductAttributeSummary.objects.all().order_by('attribute_slug', 'attribute_value')
    # # attrs_qs = AttributeOption.objects.filter(show_in_filter=True)
    # attrs_qs = AttributeOption.objects.all()
    # # attribute_title_dict=dict([(attr.slug, attr.title) for attr in attrs_qs])

    # if attrs_qs:
    #     attr_slugs = [attr.slug for attr in attrs_qs if attr.show_in_filter == True]
    #     right_nav_attr_slugs = [attr.slug for attr in attrs_qs if attr.show_in_right_nav == True]
    # browse_prod_set = set()

    # search_prod_attr_summary_dict = catalog_helper.build_product_attribute_summary(prod_attrs_qs, attr_slugs, browse_prod_set,True, None)
    # # ****************************
    # right_nav_summary_dict =catalog_helper.build_rightnav_product_attribute_summary(prod_attrs_qs, right_nav_attr_slugs, browse_prod_set,True)
    # ****************************
    base_product = Product.objects.filter(is_active=True,is_base_product=True)
    cat  = category_list3(request)
    cats_tree = cat.get('cats_tree')
    size = ProductAttribute.objects.all()
    pack_size = set()
    for i in size:
        pack_size.add(i.value)
    products = products[:12]


    # category_slug = request.GET.get('category_slug',None)
    # brand_slug = request.GET.get('brand_slug',None)

    # preferred_vendors = get_pref_vendors(request)
    # q = None
    # new_search_request = None

    # category_slug = None
    # brand_slug = None
    # vendor_slug = None
    # search_text = None
    # action_type = None
    # post_dict = None
    # # q=None

    # action_type = None
    # search_text = None
    # # if request.method == 'GET':
    # action_type = "init"

    # if brand_slug:
    #     action_type = "brand_nav"
    # elif category_slug:
    #     action_type = "category_nav"

    # all_filters_dict, search_cat_summary_dict, \
    # search_prod_attr_summary_dict, right_nav_summary_dict, \
    # vps, vendor_product_review_dict, page, paginator, page_obj, category_tuple = \
    #     catalog_helper.get_all_vendor_products(request, preferred_vendors, category_slug=category_slug,
    #                                            brand_slug=brand_slug, search_text=search_text,
    #                                                action_type=action_type)


    # return  {
    # # "homepage_config":homepage_config,
    # "products":products[:4],
    # "base_product":base_product,
    # "vendor_list":vendor_list,
    # "categories_list":categories_list,
    # 'cats_tree':cats_tree,
    # "brand_list":brand_list,
    # "products_found":products_found,
    # "no_of_products":no_of_products,
    # "show_paginator":show_paginator,
    # "availability_facet":availability_facet,
    # "discount_percent_facet":discount_percent_facet,
    # "new_arrivals_facet":new_arrivals_facet,
    # "review_rating_facet":review_rating_facet,
    # "price_range_facet":price_range_facet,
    # "pack_size":pack_size,
    # }
    # print(context)
    # return render(request,template_name,locals())
    return locals()



from company.models import CompanyProfile

@register.inclusion_tag("tags/logo.html")
def get_comp_logo(request):
    company = CompanyProfile.objects.first()
    return locals()