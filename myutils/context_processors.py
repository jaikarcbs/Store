from myecommshop import settings
from catalog.models import Category
from company.models import CompanyProfile
from myecommshop.settings import NO_IMAGE_PLACEHOLDER_NAME_250x250

def myecommshop(request):
    """ context processor for the site templates """
    company_profile=CompanyProfile.objects.first()
    no_image_placeholder_path = NO_IMAGE_PLACEHOLDER_NAME_250x250
    return {
        # 'active_categories': Category.objects.filter(is_active=True),
        'site_name': settings.SITE_NAME,
        'meta_keywords': settings.META_KEYWORDS,
        'meta_description': settings.META_DESCRIPTION,
        # 'analytics_tracking_id': settings.ANALYTICS_TRACKING_ID,
        'request': request,
        'company_profile': company_profile,
        'no_image_placeholder_path' : no_image_placeholder_path, 
        'use_shared_catalog': settings.USE_SHARED_CATALOG,
        'show_product_image' : settings.SHOW_PRODUCT_IMAGE,
        'show_pincode_availablity' : settings.SHOW_PINCODE_AVAILABLITY,
    }
