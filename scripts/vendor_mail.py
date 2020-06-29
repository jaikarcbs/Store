# coding=utf-8
# coding=utf-8
# import collections
# import csv
# import datetime
# import decimal
# import json
# # import the logging library
# import logging
# import math
# import os
# import uuid
# from decimal import *
# from urllib.parse import urlparse, urlunparse

# import attr
# import cart
# from accounts.models import (CustomerCategoryPricing,
#                              CustomerCategoryRewardPoint,
#                              CustomerCategoryRewardPointPercentage,
#                              RewardPointPercentage, UserProfile)
# from cart.cart2 import NotEnoughProductStockWithVendorError, _generate_cart_id
# from cart.models import CartItem
# from catalog import catalog_helper
# from catalog.forms import ProductAddToCartForm, ProductRemoveFromCartForm
# from catalog.models import (Brand, Category, City, GmcOldProduct, GmcProduct,
#                             HomePageConfig, HomePageMainBanner,
#                             HomePageSubBanner1, HomePageSubBanner2,
#                             IntraStateTax, OrderThankYouBanner, PageChunk,
#                             PageChunkItem, Picture, Product, ProductAttribute,
#                             ProductOffer, ProductOfferItem, ProductReview,
#                             ProductReviewSummary, ProductStockRecord,
#                             ProductStockSummary, ProductVariationAttribute,
#                             RowChunk, ShopByBrandBanner, ShopByVendorBanner,
#                             StateProvince, Vendor, VendorProduct,DeliveryOption, ZipCode)
# from myutils.mail_utils import send_mail_util
# from catalog.templatetags.catalog_filters import url_delete
# from checkout import checkout2
# from checkout.models import Order, OrderReturnPolicy
# from company.models import CompanyProfile, JumbotronImage, Quote
# from django.contrib import messages
# from django.contrib.auth.decorators import login_required
# from django.contrib.flatpages.models import FlatPage
# from django.core.exceptions import ObjectDoesNotExist
# from django.db import transaction
# from django.db.models import Avg, Case, Count, Q, When
# from django.http import (Http404, HttpResponse, HttpResponseBadRequest,
#                          HttpResponsePermanentRedirect, HttpResponseRedirect,
#                          JsonResponse, QueryDict)
# from django.shortcuts import get_object_or_404, redirect, render
# from django.template import RequestContext
# from django.template.defaultfilters import striptags
# from django.urls import reverse
# from django.utils.encoding import force_text
# from django.utils.http import urlencode
# from django.utils.text import slugify
# from facetednav.forms import FacetedNavForm
# from google_shopping import Merchant
# from myecommshop import settings
# from myecommshop.settings import (DEFAULT_FALLBACK_CITY, DOMAIN_PREFIX,
#                                   SITE_NAME, SITE_URL,
#                                   NO_IMAGE_PLACEHOLDER_NAME_150x150,
#                                   NO_IMAGE_PLACEHOLDER_NAME_200x100,
#                                   NO_IMAGE_PLACEHOLDER_NAME_250x250)
# from myutils.decimal_utils import round_decimal
# from myutils.preffered_vendors import get_pref_vendors
# from myutils.views import check_username_is_phone_or_not
# from search import search
# from search.search import autosuggest_suggester, autosuggest_terms

# from .forms import (GmcCustomlabelForm, GmcProductForm, ProductReviewForm,
#                     ShoyByVendorForm)
# from .models import (CHUNK_TYPES, BrandLandingPageConfig,
#                      BrandLandingPageConfigRow, CategoryLandingPageConfig,
#                      CategoryLandPageConfigRow, HomePageConfigRow,
#                      VendorBrandPageConfig, VendorBrandPageConfigRow,
#                      VendorCategoryPageConfig, VendorCategoryPageConfigRow,
#                      VendorLandingPageConfig, VendorLandingPageConfigRow)


from catalog.models import ProductStockSummary, VendorProduct
import logging
from myutils.mail_utils import send_mail_util

import schedule
import time

logger = logging.getLogger(__name__)
def pro_notify_to_vendor(request):

    v_eml_without_null_value = [] 
    v_name = []
    v_eml = [] 
    pr_id = []
    pr_price = []
    v_product_img = []
    product_name = []

    a = ProductStockSummary.objects.values('quantity', 'vendor_product', 'vendor_product_id' , 'vendor_product__threshold_qty' ) 

    for k in a: 
     if (k['quantity'] < k['vendor_product__threshold_qty']):
        pr_id.append(k['vendor_product_id']) 

    for pr in pr_id:
        vv = VendorProduct.objects.get(id = pr)
        pr_price.append(vv.price_incl_tax)
        v_eml.append(vv.vendor.email)
        v_name.append(vv.vendor.title)
        product_name.append(vv.title)

        v_product_img.append(vv.product.image)

    v_eml = list(set(v_eml))
    for string in v_eml:
        if (string != ""):
            v_eml_without_null_value.append(string) 
            
    context = {'vender_title': v_name, 'product_img' : v_product_img, 'product_price' :pr_price, 'product_title': product_name}

    try:
        logger.error("product notification to vendor")
        send_mail_util('mailers_inline_css/stock_notify_to_vendor.html', "notify to vendor",[v_eml_without_null_value],
                       request, context)
    except Exception as e:
        # log errors to log file
        logger.exception("error while sending product notification email to vendor.")


# schedule.every(10).minutes.do(pro_notify_to_vendor)

# while (1):
#     schedule.run_pending()
#     time.sleep(1)


def run():
    print('balaaa')
    pro_notify_to_vendor()

