from django.shortcuts import render
from django.test import TestCase

# Create your tests here.
from catalog.models import Category, ProductCategories, Product
from facetednav.models import CategorySummary, ProductAttributeSummary


def categories(request, template_name="test_output_results.html"):
    summ_qs = CategorySummary.objects.filter(vendor__status='approved', product_count__gt=0)
    cat_product_ids_dict = {}
    prod_ids = []
    for s in summ_qs:
        prod_ids = [int(prod_id) for prod_id in s.product_ids.split(',') if prod_id]
        cat_product_ids_dict[s.category_slug] = set(prod_ids)

    # brand **** attr prod ids *****************
    attr_summ_qs = ProductAttributeSummary.objects.filter(attribute_slug='product_manufacturer',
                                                          vendor__status='approved', product_count__gt=0)
    attr_product_ids_dict = {}
    prod_ids = []
    for s in attr_summ_qs:
        prod_ids = [int(prod_id) for prod_id in s.product_ids.split(',') if prod_id]
        attr_product_ids_dict[s.attribute_value_slug] = set(prod_ids)

    category_slugs = [summ.category_slug for summ in summ_qs]

    cat_qs = Category.objects.filter(is_active=True, slug__in=category_slugs)

    cat_and_desc = Category.objects.get_queryset_descendants(cat_qs, True)

    cat_family = Category.objects.get_queryset_ancestors(cat_and_desc, True).values('id')

    roots = Category.objects.add_related_count(Category.objects.root_nodes().filter(is_active=True, id__in=cat_family),
                                               ProductCategories, 'category', 'product_counts',
                                               cumulative=True).order_by('name').filter(is_active=True)
    category_tree = []
    category_tree = get_tree(roots)

    return render(request, template_name, locals())


def get_tree(roots):
    children = []
    prd_count = 0
    prd_cat_count = 0
    for node in roots:
        child = Category.objects.add_related_count(node.get_children(), ProductCategories, 'category',
                                                   'product_counts').filter(is_active=True)
        prd_count = Product.objects.all().filter(categories=node).count()
        # prd_cat_count = ProductCategories.objects.filter(category=node).count()
        child_tree = get_tree(child)
        children.append((node, child_tree, prd_count))
    return children
