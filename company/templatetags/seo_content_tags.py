from django.template import Library
from company.models import SeoCategory, SeoCategoryItem
import collections

register = Library()


@register.simple_tag(takes_context=True)
def seo_categories(context):
    cat_qs = SeoCategory.objects.filter(is_active=True)

    cat_items_qs = SeoCategoryItem.objects.filter(seo_category__in=cat_qs).select_related('brand')

    cat_dict = collections.defaultdict(list)

    for item in cat_items_qs:
        cat_dict[item.seo_category_id].append(item)

    cats = []

    for cat in cat_qs:
        cats.append((cat, cat_dict.get(cat.id, [])))

    return ({'categories': cats, })
