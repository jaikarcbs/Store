import decimal
import locale
import re
import string
from urllib.parse import urlparse, urlunparse

import simplejson
from django import template
from django.conf import settings
from django.contrib import messages
from django.core.serializers import serialize
from django.db.models import QuerySet
from django.http import QueryDict
from django.template import Library
from django.utils.html import conditional_escape
from django.utils.safestring import mark_safe

register = template.Library()
from myutils.decimal_utils import round_decimal


# @register.filter(name='currency')
# def currency(value):
#     # if value=='':
#     #     value=0


#   # try:
#   #   locale.setlocale(locale.LC_ALL,'en_US.UTF-8')
#   # except:
#   locale.setlocale(locale.LC_ALL,'')
#   loc = locale.localeconv()
#   return locale.currency(value, loc['currency_symbol'], grouping=True)

class_re = re.compile(r'(?<=class=["\'])(.*)(?=["\'])')


register = template.Library()


@register.filter()
def currency(value):
    """format currency amount

    [description]

    Decorators:
        register.filter

    Arguments:
        value {[type]} -- [description]
    """
    if value:
        value = decimal.Decimal(value)

        symbol = '$'
        thousand_sep = ''
        decimal_sep = ''
        # try to use settings if set
        try:
            symbol = settings.CURRENCY_SYMBOL
        except AttributeError:
            pass

        try:
            thousand_sep = settings.THOUSAND_SEPARATOR
            decimal_sep = settings.DECIMAL_SEPARATOR
        except AttributeError:
            thousand_sep = ','
            decimal_sep = '.'

        intstr = str(int(value))
        f = lambda x, n, acc=[]: f(x[:-n], n, [(x[-n:])] + acc) if x else acc
        intpart = thousand_sep.join(f(intstr, 3))
        return "%s%s%s%s" % (symbol, intpart, decimal_sep, ("%0.2f" % value)[-2:])


@register.filter
def add_class(value, css_class):
    string = str(value)
    match = class_re.search(string)
    if match:
        m = re.search(r'^%s$|^%s\s|\s%s\s|\s%s$' % (css_class, css_class,
                                                    css_class, css_class), match.group(1))
        # print match.group(1)
        if not m:
            return mark_safe(class_re.sub(match.group(1) + " " + css_class,
                                          string))
    else:
        return mark_safe(string.replace('>', ' class="%s">' % css_class))
    return value


@register.filter()
def add_decimal(value, second_num):

    return decimal.Decimal(value) + decimal.Decimal(second_num)


@register.filter()
def replace_hypen_with_space(value):

    return mark_safe(str.replace(value, "-", "&#160;"))


@register.filter
def replace_underscore_with_space(value):
    return value.replace("_", " ")


# from django import template

# register = template.Library()


@register.simple_tag
def get_bootstrap_alert_msg_css_name(tags):

    message_tag_to_css_name_dict = {

        'debug': 'info',
        'info': 'info',
        'success': 'success',
        'warning': 'warning',
        'error': 'danger',

    }

    return message_tag_to_css_name_dict.get(tags, "info")


@register.filter()
def remove_startswith_hyphen(value):
    flag = True
    value = str(value)
    while flag:
        if value.startswith('-'):
            value = value[1:]
            if not value.startswith('-'):
                flag = False
    return value


@register.filter()
def jsonify(obj):
    if isinstance(obj, QuerySet):
        return mark_safe(serialize('json', obj))
    return mark_safe(simplejson.dumps(obj))


jsonify.is_safe = True


@register.filter()
def get_item(dictionary, key):
    return dictionary.get(key)


@register.filter()
def join_list(obj_list, char=""):
    if not obj_list:
        return ""
    if len(obj_list) == 1:
        return "%s" % obj_list[0]
    else:
        return char.join(str(obj) for obj in obj_list)


@register.simple_tag
def url_replace(url, key, value):
    """
    :param url:
    :param key:
    :param value:
    :return:
    Use as
    <a href="{% url_replace url 'key' value %}">
    """
    (scheme, netloc, path, params, query, fragment) = urlparse(url)
    query_dict = QueryDict(query).copy()

    query_dict[key] = value

    query = query_dict.urlencode()
    return urlunparse((scheme, netloc, path, params, query, fragment)).replace("=&", "&")


@register.simple_tag
def url_delete(url, key):
    """
    :param url:
    :param key:
    :return:
    Use as
    <a href="{% url_delete url 'key' %}">
    """
    (scheme, netloc, path, params, query, fragment) = urlparse(url)
    query_dict = QueryDict(query).copy()

    try:
        del query_dict[key]
    except KeyError:
        pass

    query = query_dict.urlencode()
    return urlunparse((scheme, netloc, path, params, query, fragment)).replace("=&", "&")


@register.filter()
def get_css_class(value):
    if value == '1-col':
        return 'col-md-3'
    elif value == '2-col':
        return 'col-md-6'
    elif value == '3-col':
        return 'col-md-9'
    else:
        return 'col-md-12'


@register.simple_tag
def html_header_title_build(site_name, q, category, brand):
    """
    :param site_name:
    :param q:
    :param category:
    :param brand:
    :return:
    """

    title = "Buy Products  at %s.com" % site_name
    try:
        if q:
            title = "%s - Buy Products  at - %s.com" \
                    % (q, site_name)
        if category:
            title = '%s - Buy %s  - %s.com' % (category.name, category.name, site_name)
        if brand:
            title = '%s - Buy %s  - %s.com' % (brand.title, brand.title, site_name)
    except:
        pass

    return title

@register.simple_tag
def html_header_store_title_build(site_name, q,vendor_slug, category, brand):
    """
    :param site_name:
    :param q:
    :param category:
    :param brand:
    :return:
    """
    title = "Buy Products at %s.com" % (site_name)
    if vendor_slug:
        vendor = Vendor.objects.get(slug=vendor_slug)
        title = "Buy Products at %s at %s.com" % (vendor,site_name)
        try:
            if q:
                title = "%s - Buy Products at %s at - %s.com" \
                        % (q,vendor,site_name)
            if category:
                if vendor:
                    title = '%s - Buy %s %s - %s.com' % (category.name,vendor.title, category.name, site_name)
                else:
                    title = '%s - Buy  %s - %s.com' % (category.name,category.name, site_name)
            if brand:
                if vendor:
                    title = '%s - Buy %s %s - %s.com' % (brand.title,brand.title, site_name)
                else:
                    title = '%s - Buy  %s - %s.com' % (brand.title,vendor.title, brand.title, site_name)
        except:
            pass

    return title


@register.simple_tag
def get_bootstrap_alert_msg_css_name(tags):
    return 'danger' if tags == 'error' else tags

from cart.models import CartItem
from catalog.models import VendorProduct,Category,Brand,ProductStockSummary
from cart import cart2

@register.inclusion_tag("tags/cart_product_count.html")
def get_cart_product_count(request,product_slug,vendor_id):
    # vendor_product = get_object_or_404(VendorProduct,produ=vp_id)
    cart_item_count = 0
    vendor_product = None
    v_prod_id = None
    try:
        vendor_product = VendorProduct.objects.get(product__slug=product_slug,vendor__id=vendor_id)
    except:
        pass
    # vendor_qs = Vendor.objects.(status='approved')
    if vendor_product:
        v_prod_id = "%s-%s" %(product_slug,vendor_product.vendor.id)
        cart_items= CartItem.objects.filter(cart_id=cart2._cart_id(request),vendor_product=vendor_product)
        for cart_item in cart_items:
            cart_item_count += cart_item.quantity 

    return locals()



@register.inclusion_tag("tags/left_facet_vendor_name.html")
def get_vendor_name(request,cat_slug):
    vendor_title = None
    category = Category.objects.get(slug=cat_slug)
    if category.vendor:
        vendor_title = category.vendor.title

    return locals()


@register.inclusion_tag("tags/left_facet_vendor_name.html")
def get_brand_vendor_name(request,brand_slug):
    vendor_title = None
    brand = Brand.objects.get(slug=brand_slug)
    if brand.vendor:
        vendor_title = brand.vendor.title

    return locals()


@register.inclusion_tag("tags/product_stock.html")
def check_product_stock(request,vp_id,qty):
    vendor_product = VendorProduct.objects.get(id=vp_id)
    balance_stock = None
    stock = False
    # try:
        # stock = ProductStockSummary.objects.get(vendor_product=vendor_product,quantity__gte=qty)
    stock_qs = vendor_product.stock_summary.all()
    if stock_qs[0].quantity > 0:
        stock = True
    # except:
    #     stock_qty = ProductStockSummary.objects.get(vendor_product=vendor_product)
    #     balance_stock = stock_qty.quantity
    #     stock = None
    
    return locals()


@register.filter
def get_item_total_for_ord(ord_tot,ship_tot):
    item_total = decimal.Decimal('0.00')
    item_total = currency(round_decimal(ord_tot - ship_tot))

    return item_total