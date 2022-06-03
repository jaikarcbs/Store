import decimal
import os
import uuid
from io import StringIO

import django.utils.timezone
from django import forms
from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.exceptions import ObjectDoesNotExist
from django.db import models, transaction
from django.db.models import Q
from django.db.models.signals import m2m_changed, post_delete, post_save
from django.dispatch import receiver
from django.shortcuts import reverse
from django.urls import reverse
from django.utils.encoding import force_text
from django.utils.text import slugify
from django.utils.translation import ugettext_lazy as _
# from django_extensions.db.fields import (
#     AutoSlugField, CreationDateTimeField, ModificationDateTimeField,
# )
from django_extensions.db.fields import AutoSlugField
from django_extensions.db.models import (TimeStampedModel,
                                         TitleDescriptionModel,
                                         TitleSlugDescriptionModel)
from model_utils import Choices
from model_utils.fields import StatusField
from model_utils.models import TimeFramedModel
from mptt.fields import TreeForeignKey, TreeManyToManyField
from mptt.models import MPTTModel
from myecommshop.settings import SITE_URL, PRODUCT_UNIQUE, ECOMM_COUNTRY
from myutils.decimal_utils import round_decimal
from simple_history.models import HistoricalRecords

from multiselectfield import MultiSelectField
from objdict import ObjDict

def get_picture_upload_path(instance, filename):
    return "product/images/pictures/%s" % (filename)


def get_upload_path(instance, filename):
    return "product/images/%s" % (filename)


def get_thumbnail_upload_path(instance, filename):
    return "product/thumbnails/%s" % (filename)

def get_pkg_upload_path(instance, filename):
    return "package/images/%s" % (filename)
def get_pkg_thumbnail_upload_path(instance, filename):
    return "package/thumbnails/%s" % (filename)

class Country(models.Model):
    """Model for countries"""
    iso_code = models.CharField(max_length=2, primary_key=True)
    name = models.CharField(max_length=100, blank=False)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name_plural = "Countries"
        ordering = ["name", "iso_code"]


class StateProvince(models.Model):
    """Model for states and provinces"""
    iso_code = models.CharField(max_length=3, primary_key=True)
    name = models.CharField(max_length=100, blank=False)
    country = models.ForeignKey(Country, to_field="iso_code", on_delete=models.CASCADE)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "State or province"


class District(models.Model):
    code = models.CharField(max_length=4, primary_key=True)
    name = models.CharField(max_length=100)
    state = models.ForeignKey(StateProvince, to_field="iso_code", related_name='districts', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "District"
        verbose_name_plural = "Districts"
        ordering = ['state', 'name']
        unique_together = ('name', 'state')

    def __str__(self):
        return self.name

class CityManager(models.Manager):
    def get_queryset(self):
        return super(CityManager, self).get_queryset().select_related('state')

class City(models.Model):
    # TODO: Define fields here

    name = models.CharField(max_length=100)
    district = models.ForeignKey(District, related_name='cities', on_delete=models.CASCADE)
    state = models.ForeignKey(StateProvince, to_field="iso_code", on_delete=models.CASCADE)
    is_capital = models.BooleanField(default=False)
    objects = CityManager()
    soundex_code = models.CharField(max_length=5, blank=True, null=True)

    class Meta:
        verbose_name = "City"
        verbose_name_plural = "Citys"
        unique_together = ('name', 'state',)

    def __str__(self):
        return "%s - %s" % (self.name, self.state)


class Taxclass(TimeStampedModel, TitleSlugDescriptionModel):
    """
    model for taxclass

    """
    tax_percent = models.DecimalField(
        max_digits=5, decimal_places=2, default=0.0)

    def get_tax_class_title(self):
        return self.title

    def get_tax_percent(self):
        return self.tax_percent

    # Overriding
    def save(self, *args, **kwargs):
        if self.title:
            self.slug = slugify(force_text(self.title))
        super(Taxclass, self).save(*args, **kwargs)

    def __str__(self):
        return self.title

    def clean_tax_percent(self):
        data = self.cleaned_data['tax_percent']

        if data > decimal.Decimal(100.00):
            raise forms.ValidationError("Percentage field cant exceed 100%.")

        # Always return the cleaned data, whether you have changed it or
        # not.
        return data


# remove entry tax


class EntryTax(TimeStampedModel, TitleSlugDescriptionModel):
    """
    model for entrytax

    this is not associated with any model.

    this tax is applicable for a order (on order total)
    if shipping address state is different from vendor address state
    """

    tax_percent = models.DecimalField(max_digits=5, decimal_places=2)
    state_province = models.ForeignKey(StateProvince, to_field="iso_code", on_delete=models.CASCADE)

    def save(self, *args, **kwargs):
        if self.title:
            self.slug = slugify(force_text(self.title))
        super(EntryTax, self).save(*args, **kwargs)

    def __str__(self):
        return self.title

    def clean_tax_percent(self):
        data = self.cleaned_data['tax_percent']

        if data > decimal.Decimal(100.00):
            raise forms.ValidationError("Percentage field cant exceed 100%.")

        # Always return the cleaned data, whether you have changed it or
        # not.
        return data


class DeliveryOption(TitleDescriptionModel):
    """delivery opts

    fixed opt --(-1, 'Standard Delivery')

    optional opt -- (-2, 'Click and Collect')  -- can have a flag in settings py for user to decide to use this opt or not.

    other opts will be created by superadmin and stored in this model


    Extends:
        TitleDescriptionModel

    Variables:
        percent {[type]} -- [description]
    """
    percent = models.DecimalField(max_digits=5, decimal_places=2)

    class Meta:
        verbose_name = "DeliveryOption"
        verbose_name_plural = "DeliveryOptions"

    def __str__(self):
        return "%s" % (self.title)

    def clean_percent(self):
        data = self.cleaned_data['percent']

        if data > decimal.Decimal(100.00):
            raise forms.ValidationError("Percentage field cant exceed 100%.")

        # Always return the cleaned data, whether you have changed it or
        # not.
        return data






class CompanyType(models.Model):
    name = models.CharField(max_length=50)

    class Meta:
        verbose_name = "CompanyType"
        verbose_name_plural = "CompanyTypes"

    def __str__(self):
        return self.name


class Vendor(TimeStampedModel, TitleSlugDescriptionModel):
    """vendor details

    Rules:
    --registration of vendor has to go for a approval.
    --email has to be triggerd to superuser

    If ecomm_country ==”UK”    --- this will apply to all places where we have addresses
        -- city fk – hide  -- not mandatory
        -- state fk – hide  -- not mandatory
        -- county (text fld ) -- new fld  --County
        -- city_name –new fld --  Town
        -- GST registration No. --- Vat No.
        -- zipcode – change to Postcode – validate postcode – postcodes.io api
    else:
        -- city fk – show-- mandatory
        -- state fk – show  -- mandatory
        -- county --hide
        -- city_name --hide
        -- GST registration No. -- label same
        -- zipcode –label same

    Extends:
        TimeStampedModel
        TitleSlugDescriptionModel

    Variables:
        VENDOR_STATUSES {[type]} -- [description]
        company_type {[type]} -- [description]
        year_established {[type]} -- [description]
        no_of_employees {[type]} -- [description]
        logo {[type]} -- [description]
        landing_page_banner {[type]} -- [description]
        signature_seal {[type]} -- [description]
        punch_line {[type]} -- [description]
        addressline1 {[type]} -- [description]
        addressline2 {[type]} -- [description]
        state {[type]} -- [description]
        city {[type]} -- [description]
        city_name {[type]} -- [description]
        zipcode {[type]} -- [description]
        phone_number {[type]} -- [description]
        fax {[type]} -- [description]
        email {[type]} -- [description]
        contact_person {[type]} -- [description]
        contact_person_email {[type]} -- [description]
        contact_person_phone {[type]} -- [description]
        exact_business_name {[type]} -- [description]
        pan_number {[type]} -- [description]
        tin {[type]} -- [description]
        tan {[type]} -- [description]
        cst {[type]} -- [description]
        gst_registration_no {[type]} -- [description]
        drug_license_number {[type]} -- [description]
        drug_license_date {[type]} -- [description]
        bank_account_name {[type]} -- [description]
        bank_account_no {[type]} -- [description]
        bank_ifsc_code {[type]} -- [description]
        do_you_sell_online {[type]} -- [description]
        no_of_outlets {[type]} -- [description]
        product_categories_interested_in {[type]} -- [description]
        website {[type]} -- [description]
        status {[type]} -- [description]
        locations {[type]} -- [description]
        brands {[type]} -- [description]
    """
    VENDOR_STATUSES = Choices('requested', 'approved', 'declined', )

    company_type = models.ForeignKey(CompanyType, on_delete=models.PROTECT)
    year_established = models.PositiveSmallIntegerField(blank=True,null=True)
    no_of_employees = models.PositiveSmallIntegerField(blank=True,null=True)

    logo = models.ImageField(upload_to="vendor/logo", blank=True, null=True)
    landing_page_banner = models.ImageField(upload_to='vendor/banner', blank=True, null=True, help_text="This banner will shows in landing page only.")
    signature_seal = models.ImageField(upload_to="vendor/signature", blank=True, null=True, help_text="This signature is used while invoice generating.")

    punch_line = models.CharField(max_length=255, blank=True, null=True)
    addressline1 = models.CharField(max_length=100)
    addressline2 = models.CharField(max_length=100, blank=True)
    state = models.ForeignKey(

        StateProvince, help_text="Used to determine Inter state Tax.", max_length=20, to_field="iso_code", on_delete=models.PROTECT, blank=True,null=True)
    city = models.ForeignKey(City, on_delete=models.PROTECT, blank=True,null=True)

    city_name = models.CharField( max_length=100, blank=True,null=True)
    county = models.CharField( max_length=100, blank=True,null=True)

    zipcode = models.CharField(max_length=10 )
    phone_number = models.CharField(max_length=15, )
    fax = models.CharField(max_length=15, blank=True)
    email = models.EmailField(max_length=50, blank=True, )

    contact_person = models.CharField(max_length=50, )
    contact_person_email = models.CharField(max_length=255, blank=True)
    contact_person_phone = models.CharField(max_length=30, blank=True)

    # tax details
    exact_business_name = models.CharField(max_length=255)
    pan_number = models.CharField(max_length=30)

    # need to remove tin/tan/cst*****
    tin = models.CharField(verbose_name='VAT / TIN', max_length=30, blank=True, null=True)
    tan = models.CharField(max_length=30, blank=True, null=True)
    cst = models.CharField(verbose_name='CST', max_length=50, blank=True, null=True)

    # used ***
    gst_registration_no = models.CharField(verbose_name='GST Registration No.', max_length=50, blank=True, null=True)

    # to remove
    drug_license_number = models.CharField(verbose_name='Drug License Number', max_length=50, blank=True, null=True)
    # to remove
    drug_license_date = models.DateField(verbose_name='Drug License Date', blank=True, null=True, help_text='Format : mm/dd/yyyy')

    bank_account_name = models.CharField(max_length=100, blank=True,null=True)
    bank_account_no = models.CharField(max_length=30, blank=True,null=True)
    bank_ifsc_code = models.CharField(max_length=30, blank=True,null=True)

    # other details
    do_you_sell_online = models.BooleanField(default=False)
    no_of_outlets = models.PositiveSmallIntegerField(default=0)
    product_categories_interested_in = models.TextField(blank=True,null=True)
    website = models.URLField(max_length=50, blank=True,null=True)

    status = StatusField(choices_name='VENDOR_STATUSES', blank=True)

    locations = models.ManyToManyField(City, related_name='vendor_locations',blank=True, null=True)

    brands = models.ManyToManyField('Brand', related_name='vendor_major_brands', blank=True)
    all_postcode = models.BooleanField(default=False)
    meta_keywords = models.CharField("Meta Keywords", max_length=1024,
                                     help_text='Comma-delimited set of SEO keywords for keywords meta tag', blank=True,
                                     null=True)
    meta_description = models.CharField("Meta Description", max_length=1024,
                                        help_text='Content for description meta tag', blank=True, null=True)

    lat = models.DecimalField( max_digits=15, decimal_places=11,default=0)
    lng = models.DecimalField( max_digits=15, decimal_places=11,default=0)

    def __str__(self):
        return self.title


class VendorAdminUser(models.Model):
    vendor = models.ForeignKey(Vendor, blank=True, null=True, on_delete=models.CASCADE)
    user = models.ForeignKey(User, blank=True, null=True, on_delete=models.CASCADE)
    activation_key = models.CharField(max_length=40, blank=True, null=True)
    key_expires = models.DateTimeField(
        default=django.utils.timezone.now, blank=True, null=True)

    def __str__(self):
        return "%s" % (self.id)


class ActiveCategoryManager(models.Manager):

    def get_query_set(self):
        return super(ActiveCategoryManager, self).get_query_set().filter(is_active=True)


class Category(MPTTModel, TimeStampedModel):
    """ model class containing information about a category in the product catalog """
    name = models.CharField(max_length=255)
    slug = models.SlugField(
        max_length=255, help_text='Unique value for product page URL, created automatically from name.')

    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    meta_keywords = models.CharField(max_length=255,
                                     help_text='Comma-delimited set of SEO keywords for keywords meta tag', blank=True)
    meta_description = models.CharField(max_length=255,
                                        help_text='Content for description meta tag', blank=True)
    parent = TreeForeignKey('self', blank=True, null=True, db_index=True, related_name='children', on_delete=models.CASCADE)

    # objects = models.Manager()
    # active = ActiveCategoryManager()

    commission_percent = models.DecimalField(
        max_digits=5, decimal_places=2, default=0.0, blank=True)

    show_in_main_menu = models.BooleanField(default=False)
    menu_order = models.SmallIntegerField(default=0)

    show_in_faceted_nav = models.BooleanField(default=True)

    image = models.ImageField(upload_to="category/images/", max_length=1024, blank=True, null=True)
    vendor = models.ForeignKey(Vendor,related_name='vendor_categories', on_delete=models.CASCADE,blank=True, null=True)
    image_slug = models.CharField(max_length=200, blank=True, null=True)

    class MPTTMeta:
        order_insertion_by = ['name']

    class Meta:
        db_table = 'categories'
        ordering = ['tree_id', 'lft']
        verbose_name_plural = 'Categories'
        unique_together = (("vendor", "slug"),)


    def save(self, *args, **kwargs):
        if self.vendor:
            slug_str = "%s %s " % (self.name, self.vendor.slug)
        else:
            slug_str = self.name
        self.slug = slugify(force_text(slug_str))
        super(Category, self).save()


    def get_ancestors_qs(self):
        try:
            ancestors = self.get_ancestors(include_self=True)
        except:
            ancestors = []
        return ancestors

    def __str__(self):
        return self.name

    #@models.permalink
    def get_absolute_url(self):
        return ('catalog_category', (), {'category_slug': self.slug})


class ActiveProductManager(models.Manager):

    def get_query_set(self):
        return super(ActiveProductManager, self).get_query_set().filter(is_active=True)


class AttributeOption(TimeStampedModel, TitleDescriptionModel):
    show_in_filter = models.BooleanField(default=True)
    show_in_right_nav = models.BooleanField(default=False)
    slug = models.SlugField(max_length=255)

    sort_order = models.PositiveSmallIntegerField(default=0)
    vendor = models.ForeignKey(Vendor,related_name='vendor_attributes', on_delete=models.CASCADE,blank=True, null=True)


    def __str__(self):
        return self.title

    class Meta:
        unique_together = (("vendor", "slug"),)

    def save(self, *args, **kwargs):
        if self.vendor:
            slug_str = "%s %s " % (self.title, self.vendor)
        else:
            slug_str = self.title
        self.slug = slugify(force_text(slug_str))
        super(AttributeOption, self).save()


# GST chnages ***********************************************************************************************
# We need following changes in order copy/invoice

# 1)
# Change TIN/TAN name to GST Registration No.

# 2)

# Option to add more than one tax class for a product.
# Post GST, we need to show CGST, SGST, etc,.

# 3)

# Need an option for entering HSN Code at the back end for each product + We need to show HSN code in invoice/order copy


# 4) Customer GSTIN

# Need an option to enter GSTIN of customer, similar to "are you a doctor - if yes, enter doctor registration number" we currently have.

# 5) "Are you registered under GST?, Yes OR No, if yes, GST no. The number (if available) must be shown in invoice

# 6) Change tax name for the same product based on sale type: Intra state OR inter state

# If the seller and customer are in same state, then tax would be - CGST & SGST, but if the customer is in other state, then tax would be IGST, instead of CGST/SGST.

# We need to implement them at the earliest possible time.

# Regards,


# https://cleartax.in/s/gst-invoice-details/

# https://sufio.com/articles/shopify/selling/gst-guide-shopify-stores-india/?src=https://ecommerce.shopify.com
# GST chnages ***********************************************************************************************

class HsnCode(TimeStampedModel):
    # title = models.CharField(max_length=100)
    # description = models.CharField(max_length=255, blank=True, null=True)

    chapter = models.CharField(max_length=50, blank=True, null=True)
    title = models.CharField(_('title'), max_length=255)
    description = models.TextField(_('description'), blank=True, null=True)
    # slug = AutoSlugField(_('slug'), populate_from='title')
    slug = models.CharField(_('slug'), max_length=255, blank=True, null=True)

    def save(self, *args, **kwargs):
        self.slug = slugify(self.title)

        super(HsnCode, self).save(*args, **kwargs)

    class Meta:
        verbose_name = "HsnCode"
        verbose_name_plural = "HsnCodes"

        unique_together = (('slug',),)

    def __str__(self):
        return self.title


class Product(TimeStampedModel, TitleDescriptionModel):
    """ model class containing information about a product; instances of this class are what the user
    adds to their shopping cart and can subsequently purchase


    produt variation:
    base products will not have inventory and should not be able to add to cart


    slug
    manufacturer
    brand
    sku
    is_active
    weight_in_grams
    tax_class
    is_base_product
    is_a_product_variant
    base_product
    categories ??

    image
    image2
    image3
    image4
    """
    slug = models.SlugField(max_length=255)
    manufacturer = models.CharField(max_length=50, blank=True, null=True)
    brand = models.CharField(max_length=50, blank=True, null=True)
    vendor = models.ForeignKey(Vendor,related_name='vendor_products', on_delete=models.CASCADE,blank=True, null=True)
    brand_info = models.ForeignKey('Brand', related_name='+', blank=True, null=True, on_delete=models.PROTECT)
    sku = models.CharField(max_length=50, blank=True, null=True)

    is_active = models.BooleanField(default=True)
    is_bestseller = models.BooleanField(default=False)
    is_featured = models.BooleanField(default=False)
    quantity = models.IntegerField(blank=True, null=True)

    detail_description = models.TextField(blank=True, null=True)

    meta_keywords = models.CharField("Meta Keywords", max_length=255,
                                     help_text='Comma-delimited set of SEO keywords for keywords meta tag', blank=True,
                                     null=True)
    meta_description = models.CharField("Meta Description", max_length=255,
                                        help_text='Content for description meta tag', blank=True, null=True)
    categories = TreeManyToManyField(Category, blank=True, through='ProductCategories')

    image = models.ImageField(
        max_length=1024, upload_to=get_upload_path, blank=True, null=True)
    image2 = models.ImageField(max_length=1024,
                               upload_to=get_upload_path, blank=True, null=True)
    image3 = models.ImageField(max_length=1024,
                               upload_to=get_upload_path, blank=True, null=True)
    image4 = models.ImageField(max_length=1024,
                               upload_to=get_upload_path, blank=True, null=True)

    image_thumbnail = models.ImageField(max_length=1024,
                                        upload_to=get_thumbnail_upload_path, blank=True, null=True)
    image_thumbnail2 = models.ImageField(max_length=1024,
                                         upload_to=get_thumbnail_upload_path, blank=True, null=True)
    image_thumbnail3 = models.ImageField(max_length=1024,
                                         upload_to=get_thumbnail_upload_path, blank=True, null=True)
    image_thumbnail4 = models.ImageField(max_length=1024,
                                         upload_to=get_thumbnail_upload_path, blank=True, null=True)

    image_caption = models.CharField(max_length=200, blank=True, null=True)
    image1_slug = models.CharField(max_length=200, blank=True, null=True)
    image2_slug = models.CharField(max_length=200, blank=True, null=True)
    image3_slug = models.CharField(max_length=200, blank=True, null=True)
    image4_slug = models.CharField(max_length=200, blank=True, null=True)

    objects = models.Manager()
    active = ActiveProductManager()

    # 99,99,999.99
    weight_in_grams = models.DecimalField(
        default=0.0, max_digits=9, decimal_places=2, blank=True, null=True)
    tax_class = models.ForeignKey(Taxclass, blank=True, null=True, on_delete=models.PROTECT)

    intra_state_taxes = models.ManyToManyField(Taxclass, related_name='+', through='IntraStateTax')
    inter_state_taxes = models.ManyToManyField(Taxclass, related_name='+', through='InterStateTax')

    technical_sheet_filepath = models.CharField(
        max_length=255, blank=True, null=True)
    brochure_url = models.URLField(max_length=255, blank=True, null=True)
    directions_for_use_url = models.URLField(
        max_length=255, blank=True, null=True)

    stock_alert_threshold_qty = models.PositiveSmallIntegerField(
        default=0, blank=True, null=True)

    # product variation related attrbiutes **************
    # is_base_product and is_a_product_variant are mutually exclusive
    is_base_product = models.BooleanField(default=False)
    cod_not_applicable = models.BooleanField(default=False)

    # for product variations, selecting a base product is compulsory
    is_a_product_variant = models.BooleanField(default=False)
    base_product = models.ForeignKey('self', null=True, blank=True, related_name='variants', on_delete=models.CASCADE)

    hsn_code = models.ForeignKey(HsnCode, related_name='+', blank=True, null=True, on_delete=models.PROTECT)

    reward_points = models.DecimalField(max_digits=9, decimal_places=2, default=0, blank=True, null=True)
    bar_code = models.CharField(max_length=50,blank=True,null=True)

    prod_id =  models.CharField(max_length=50,blank=True,null=True) # unique id might be bar code or something else
    brand_abrv =  models.CharField(max_length=50,blank=True,null=True) # abbreviation of brand name


    def get_weight_in_grams(self):
        return self.weight_in_grams

    def get_hsn_code(self):
        return self.hsn_code

    def get_universal_product_sku(self):
        return self.sku

    def get_product_attributes(self):

        # attrs_qs = self.attributes.all().select_related('attribute')

        # attrs = ["%s_%s" % (a.attribute.slug, slugify(a.value)) for a in attrs_qs]

        # return attrs
        return []

    class Meta:
        db_table = 'products'
        ordering = ['-created']
        unique_together = (('vendor','slug'),)

    def __str__(self):
        return self.title

    def create_thumbnail2(self, uploaded_image):
        if not uploaded_image:
            return None

        from PIL import Image
        from io import BytesIO
        from django.core.files.uploadedfile import SimpleUploadedFile
        import os

        # Set our max thumbnail size in a tuple (max width, max height)
        THUMBNAIL_SIZE = (200, 200)

        fileName, fileExtension = os.path.splitext(uploaded_image.name)

        # Open original photo which we want to thumbnail using PIL's Image
        # image = Image.open(StringIO(uploaded_image.read()))
        image = Image.open(uploaded_image).convert('RGB')

        # We use our PIL Image object to create the thumbnail, which already
        # has a thumbnail() convenience method that contrains proportions.
        # Additionally, we use Image.ANTIALIAS to make the image look better.
        # Without antialiasing the image pattern artifacts may result.
        image.thumbnail(THUMBNAIL_SIZE, Image.ANTIALIAS)

        # Save the thumbnail
        temp_handle = BytesIO()
        image.save(temp_handle, "jpeg")
        temp_handle.seek(0)

        # Save image to a SimpleUploadedFile which can be saved into
        # ImageField
        suf = SimpleUploadedFile(os.path.split(uploaded_image.name)[-1],
                                 temp_handle.read(), content_type="image/jpeg")

        return suf

    def save(self, *args, **kwargs):

        # self.create_thumbnail()
        suf = self.create_thumbnail2(self.image)
        if suf:
            self.image_thumbnail.save(
                '%s_thumbnail.%s' % (
                    os.path.splitext(suf.name)[0], "jpg"),
                suf,
                save=False
            )

        suf = self.create_thumbnail2(self.image2)
        if suf:
            self.image_thumbnail2.save(
                '%s_thumbnail2.%s' % (
                    os.path.splitext(suf.name)[0], "jpg"),
                suf,
                save=False
            )
        suf = self.create_thumbnail2(self.image3)
        if suf:
            self.image_thumbnail3.save(
                '%s_thumbnail3.%s' % (
                    os.path.splitext(suf.name)[0], "jpg"),
                suf,
                save=False
            )
        suf = self.create_thumbnail2(self.image4)
        if suf:
            self.image_thumbnail4.save(
                '%s_thumbnail4.%s' % (
                    os.path.splitext(suf.name)[0], "jpg"),
                suf,
                save=False
            )

        force_update = False

        # If the instance already has been saved, it has an id and we set
        # force_update to True
        if self.id:
            force_update = True

        # print "save called"
        # Force an UPDATE SQL query if we're editing the image to avoid
        # integrity exception
        if self.vendor:
            slug_str = "%s %s " % (self.title, self.vendor.slug)
        else:
            slug_str = self.title

        if PRODUCT_UNIQUE == "PROD_ID":
            # print(self.id)
            slug_str = "%s %s" %(slug_str, self.id)
        self.slug = slugify(force_text(slug_str))
        super(Product, self).save(force_update=force_update)

    #@models.permalink
    def get_absolute_url(self):
        return ('catalog_product', (), {'product_slug': self.slug})

    def get_tax_class_percent(self):
        if self.tax_class:
            return self.tax_class.tax_percent
        return decimal.Decimal('0.0')

    def get_tax_class_title(self):
        if self.tax_class:
            return self.tax_class.title
        return None

    # @property
    # def tax_amount(self):
    #     if self.tax_class:
    #         return round_decimal(self.price * (self.tax_class.tax_percent / decimal.Decimal(100.0)))
    #     else:
    #         return decimal.Decimal(0)

    def cross_sells(self):
        from checkout.models import Order, OrderItem
        orders = Order.objects.filter(orderitem__product=self)
        order_items = OrderItem.objects.filter(
            order__in=orders).exclude(product=self)
        products = Product.active.filter(orderitem__in=order_items).distinct()
        return products

    def cross_sells_user(self):
        from checkout.models import Order, OrderItem
        from django.contrib.auth.models import User
        users = User.objects.filter(order__orderitem__product=self)
        items = OrderItem.objects.filter(
            order__user__in=users).exclude(product=self)
        products = Product.active.filter(orderitem__in=items).distinct()
        return products

    def cross_sells_hybrid(self):
        from checkout.models import Order, OrderItem
        from django.contrib.auth.models import User
        from django.db.models import Q
        orders = Order.objects.filter(orderitem__product=self)
        users = User.objects.filter(order__orderitem__product=self)
        items = OrderItem.objects.filter(Q(order__in=orders) |
                                         Q(order__user__in=users)
                                         ).exclude(product=self)
        products = Product.active.filter(orderitem__in=items).distinct()
        return products

    def get_full_image_url(self):
        if self.image:
            return '%s/media/%s' % (SITE_URL, self.image)
        else:
            return self.image

    def get_full_image2_url(self):
        if self.image2:
            return '%s/media/%s' % (SITE_URL, self.image2)
        else:
            return self.image2

    def get_full_image3_url(self):
        if self.image3:
            return '%s/media/%s' % (SITE_URL, self.image3)
        else:
            return self.image3

    def get_full_image4_url(self):
        if self.image4:
            return '%s/media/%s' % (SITE_URL, self.image4)
        else:
            return self.image4

    def get_full_image_thumbnail_url(self):
        if self.image_thumbnail:
            return '%s/media/%s' % (SITE_URL, self.image_thumbnail)
        else:
            return self.image_thumbnail

    def get_full_image_thumbnail2_url(self):
        if self.image_thumbnail2:
            return '%s/media/%s' % (SITE_URL, self.image_thumbnail2)
        else:
            return self.image_thumbnail2

    def get_full_image_thumbnail3_url(self):
        if self.image_thumbnail3:
            return '%s/media/%s' % (SITE_URL, self.image_thumbnail3)
        else:
            return self.image_thumbnail3

    def get_full_image_thumbnail4_url(self):
        if self.image_thumbnail4:
            return '%s/media/%s' % (SITE_URL, self.image_thumbnail4)
        else:
            return self.image_thumbnail4

    def is_cod_applicable(self):
        if self.cod_not_applicable:
            return False
        else:
            return True


    def get_brand_info(self):
        return self.brand_info

    def get_first_category(self):
        return self.categories.first()

class IntraStateTax(TimeStampedModel):
    product = models.ForeignKey(Product, related_name='+', on_delete=models.CASCADE)
    tax_class = models.ForeignKey(Taxclass, related_name='+', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "IntraStateTax"
        verbose_name_plural = "IntraStateTaxs"
        unique_together = (('product', 'tax_class'),)

    # def __str__(self):
    #     pass


class InterStateTax(TimeStampedModel):
    product = models.ForeignKey(Product, related_name='+', on_delete=models.CASCADE)
    tax_class = models.ForeignKey(Taxclass, related_name='+', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "InterStateTax"
        verbose_name_plural = "InterStateTaxs"
        unique_together = (('product', 'tax_class'),)

    # def __str__(self):
    #     pass


class ProductCategories(models.Model):
    # TODO: Define fields here

    product = models.ForeignKey(Product, related_name='product_categories', on_delete=models.CASCADE)
    category = models.ForeignKey(Category, related_name='+', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "ProductCategories"
        verbose_name_plural = "ProductCategoriess"
        db_table = "products_categories"


class CustomCartVisibleManager(models.Manager):
    def get_visible_vps(self, user):
        if not user.is_authenticated:
            # anonymous user
            return super(CustomCartVisibleManager, self).get_queryset().filter(is_active=True,
                                                                               visible_to_custom_cat=False)
        if user.is_authenticated and (user.is_staff or user.is_superuser):
            return super(CustomCartVisibleManager, self).get_queryset().filter(is_active=True)
        else:
            cust_cat = user.userprofile.customer_cat
            if cust_cat:
                vp_ids = [vp.id for vp in cust_cat.vendor_products.all()]
                print(vp_ids)
                criteria = Q(Q(visible_to_custom_cat=False) | Q(Q(id__in=vp_ids) & Q(visible_to_custom_cat=True)))
                return super(CustomCartVisibleManager, self).get_queryset().filter(criteria, is_active=True)

            else:
                return super(CustomCartVisibleManager, self).get_queryset().filter(visible_to_custom_cat=False,
                                                                                   is_active=True)

class VendorProduct(TimeStampedModel):
    """vendor's products
    """

    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    is_active = models.BooleanField(default=True)
    # this will go ****
    price_excl_tax = models.DecimalField(max_digits=9, decimal_places=2, default=0.0)
    price_incl_tax = models.DecimalField(max_digits=9, decimal_places=2, default=0.0)
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0.0)

    updated_by = models.ForeignKey(User, blank=True, null=True, on_delete=models.SET_NULL)
    sku = models.CharField(max_length=50, blank=True, null=True)

    ranking = models.DecimalField(max_digits=5, decimal_places=2, default=0.0)

    objects = models.Manager()
    active = ActiveProductManager()
    visible = CustomCartVisibleManager()

    vendor_page_rank = models.DecimalField( max_digits=15, decimal_places=2,default=99999)
    cat_page_rank = models.DecimalField( max_digits=15, decimal_places=2,default=99999)
    brand_page_rank = models.DecimalField( max_digits=15, decimal_places=2,default=99999)
    home_cat_page_rank = models.DecimalField( max_digits=15, decimal_places=2,default=99999)
    home_brand_page_rank = models.DecimalField( max_digits=15, decimal_places=2,default=99999)

    visible_to_custom_cat = models.BooleanField(default=False)

    threshold_qty = models.PositiveSmallIntegerField(default=0,blank=True, null=True)

    dealer_price = models.DecimalField(max_digits=9, decimal_places=2, default=0.0) # price from dealer
    cost_price = models.DecimalField(max_digits=9, decimal_places=2, default=0.0) # price of cost
    
    def get_product_attributes(self):
        return self.product.get_product_attributes()

    class Meta:
        verbose_name = "VendorProduct"
        verbose_name_plural = "VendorProducts"

        # unique_together = (('vendor', 'product'),)

    def __str__(self):
        # return "%s" % (self.id)
        if ECOMM_COUNTRY == "UK":
            return "%s-%s" % (self.product, self.vendor)
        else:
            if PRODUCT_UNIQUE == "PROD_ID":
                return "%s  %s-%s" % (self.product.prod_id, self.product, self.product.brand_info)
            else:
                return "%s-%s" % (self.product, self.product.brand_info)
        # return "%s-%s" % (self.product, self.vendor)

    def get_title(self):
        if ECOMM_COUNTRY == "UK":
            return "%s-%s" % (self.product, self.vendor)
        else:
            return "%s-%s" % (self.product, self.product.brand_info)
            

    # def get_discounted_price(self):
    #     discounted_price = self.price_excl_tax
    #     if self.discount_percent > 0:
    #         discounted_price = round_decimal(
    #             self.price_excl_tax -
    #             (self.price_excl_tax * self.discount_percent / decimal.Decimal(100))
    #         )
    #     return discounted_price
    def get_vendor_sku(self):
        return self.sku

    def get_product(self):
        return self.product


    def get_discount_percent(self):
        if self.customer_category:
            return self.customer_category
        return self.discount_percent


    def set_product_on_offer(self, value):
        self.product_on_offer = value

    def is_product_on_offer(self):
        try:
            return self.product_on_offer
        except:
            return False

    def set_offer_items(self, data):
        self.offer_items = data

    def get_offer_items(self):
        try:
            return self.offer_items
        except:
            return []

    def set_intra_state_tax_strategy(self, value):

        if value==True:
            self.set_tax_classes( self.product.intra_state_taxes.all())
        else:
            self.set_tax_classes( self.product.inter_state_taxes.all())


    def set_tax_classes(self, tax_classes):

        if tax_classes:
            self.tax_classes = tax_classes
        else:
            self.tax_classes = []


    def get_tax_amount(self,quantity=decimal.Decimal(1)):

        price_excl_tax= decimal.Decimal(0)
        tax_percent=self.get_total_tax_percent()

        price_excl_tax = round_decimal(self.get_discounted_price_incl_tax() / ( decimal.Decimal(1) + (tax_percent/decimal.Decimal(100))))

        tax_amount = self.get_discounted_price_incl_tax() - price_excl_tax

        return round_decimal(tax_amount * quantity)

    def get_total_tax_percent(self):
        tax_percent=decimal.Decimal(0)
        for tax_class in self.tax_classes:
            tax_percent += tax_class.get_tax_percent()

        return tax_percent


    def get_tax_split(self,quantity):
        tax_amount = self.get_tax_amount(quantity)
        total_tax_percent = self.get_total_tax_percent()
        tax_splits = []
        print(self.tax_classes)
        print(tax_amount)
        for tax_class in self.tax_classes:
            if not tax_amount ==0:
                tax_split_amt = round_decimal(tax_amount * tax_class.get_tax_percent() / total_tax_percent)
                tax_splits.append((tax_class, tax_split_amt) )
            else:
                 tax_splits.append((tax_class, tax_amount) )   

        return tax_splits



    def set_customer_category(self, cat):
        self.customer_category=cat

    def get_customer_category(self):
        return self.customer_category

    def __init__(self, *args, **kwargs):
        super(VendorProduct, self).__init__(*args, **kwargs)
        self.customer_category=None


    def get_price_incl_tax(self):

        return self.price_incl_tax

        # tax_amount = decimal.Decimal(0)
        # for tax_class in self.tax_classes:
        #     tax_amount += round_decimal(
        #         self.price_excl_tax * tax_class.get_tax_percent() / decimal.Decimal(100)
        #     )
        # return round_decimal(self.price_excl_tax + tax_amount)

    def get_discounted_price_incl_tax(self):

        discounted_price = self.price_incl_tax
        if self.get_discount_percent() > 0:
            discounted_price = round_decimal(
                self.price_incl_tax -
                (self.price_incl_tax * self.get_discount_percent() / decimal.Decimal(100))
            )

        return discounted_price

    def get_discounted_price_excl_tax(self):

        price = self.get_price_excl_tax()
        if self.get_discount_percent() > 0:
            return  round_decimal(
                price - (price * self.get_discount_percent() / decimal.Decimal(100))
            )
        else:
            return price



    def get_price(self):

        return self.get_discounted_price_incl_tax()


    def get_price_excl_tax(self):

        """ price_excl_tax = price_incl_tax / (1 + (tax_percent/100)) """

        return round_decimal(self.get_price_incl_tax() / (1  + (decimal.Decimal(self.get_total_tax_percent()) / decimal.Decimal(100)) ))

        # tax_amount = decimal.Decimal(0)
        # for tax_class in self.tax_classes:
        #     tax_amount += round_decimal(
        #         discounted_price * tax_class.get_tax_percent() / decimal.Decimal(100)
        #     )
        # return round_decimal(discounted_price + tax_amount)


    # def get_price_incl_tax(self):

    #     tax_amount = decimal.Decimal(0)
    #     for tax_class in self.tax_classes:
    #         tax_amount += round_decimal(
    #             self.price_excl_tax * tax_class.get_tax_percent() / decimal.Decimal(100)
    #         )
    #     return round_decimal(self.price_excl_tax + tax_amount)

    # def get_discounted_price_incl_tax(self):
    #     discounted_price = self.price_excl_tax
    #     if self.discount_percent > 0:
    #         discounted_price = round_decimal(
    #             self.price_excl_tax -
    #             (self.price_excl_tax * self.discount_percent / decimal.Decimal(100))
    #         )

    #     tax_amount = decimal.Decimal(0)
    #     for tax_class in self.tax_classes:
    #         tax_amount += round_decimal(
    #             discounted_price * tax_class.get_tax_percent() / decimal.Decimal(100)
    #         )
    #     return round_decimal(discounted_price + tax_amount)

    def clean_discount_percent(self):
        data = self.cleaned_data['discount_percent']

        if data > decimal.Decimal(100.00):
            raise forms.ValidationError("Percentage field cant exceed 100%.")

        # Always return the cleaned data, whether you have changed it or
        # not.
        return data

    def get_absolute_url(self):
        return "%s?vendor_slug=%s" % (reverse('catalog_product', args=[self.product.slug]), self.vendor.slug)

    def get_full_absolute_url(self):

        return '%s%s' % (SITE_URL, self.get_absolute_url())

    def get_full_image_url(self):
        if self.product.image:
            return '%s/media/%s' % (SITE_URL, self.product.image)
        else:
            return self.product.image

    def get_full_image2_url(self):
        if self.product.image2:
            return '%s/media/%s' % (SITE_URL, self.product.image2)
        else:
            return self.product.image2

    def get_full_image3_url(self):
        if self.product.image3:
            return '%s/media/%s' % (SITE_URL, self.product.image3)
        else:
            return self.product.image3

    def get_full_image4_url(self):
        if self.product.image4:
            return '%s/media/%s' % (SITE_URL, self.product.image4)
        else:
            return self.product.image4

    def get_full_image_thumbnail_url(self):
        if self.product.image_thumbnail:
            return '%s/media/%s' % (SITE_URL, self.product.image_thumbnail)
        else:
            return self.product.image_thumbnail

    def get_full_image_thumbnail2_url(self):
        if self.product.image_thumbnail2:
            return '%s/media/%s' % (SITE_URL, self.product.image_thumbnail2)
        else:
            return self.product.image_thumbnail2

    def get_full_image_thumbnail3_url(self):
        if self.product.image_thumbnail3:
            return '%s/media/%s' % (SITE_URL, self.product.image_thumbnail3)
        else:
            return self.product.image_thumbnail3

    def get_full_image_thumbnail4_url(self):
        if self.product.image_thumbnail4:
            return '%s/media/%s' % (SITE_URL, self.product.image_thumbnail4)
        else:
            return self.product.image_thumbnail4


    def get_product_weight_in_grams(self):
        return self.product.weight_in_grams


    def get_total_weight_in_grams(self, quantity):
        return round_decimal(self.get_product_weight_in_grams() * quantity)

    def get_item_total(self, quantity):
        return round_decimal(self.get_price() * quantity)

    def get_product_reward_point(self):
        return self.product.reward_points

    def get_product_cod_applicable(self):
        return self.product.is_cod_applicable()

    def get_product_brand(self):
        return self.product.get_brand_info().id

    def get_product_category(self):
        return self.product.get_first_category().id


    def get_vb_commission(self, vendor, brand_id):
        # brand_id = self.get_product_brand()
        try:
            commission_insta = VendorBrandCommission.objects.select_related('vendor').select_related('brand').get(vendor__id=vendor, brand__id=brand_id)
            return commission_insta.commission
        except VendorBrandCommission.DoesNotExist:
            return 0

    def get_vc_commission(self, vendor, category_id):
        # category_id = self.get_product_category()
        try:
            commission_insta = VendorCategoryCommission.objects.select_related('vendor').select_related('category').get(vendor__id=vendor, category__id=category_id)
            return commission_insta.commission
        except VendorCategoryCommission.DoesNotExist:
            return 0

    def get_vp_commission(self):
        try:
            commission_insta = VendorProductCommission.objects.select_related('vendor_product').get(vendor_product__id=self.id)
            return commission_insta.commission
        except VendorProductCommission.DoesNotExist as e:
            return 0

    def get_commission_amount(self):
        vendor_id = self.vendor.id
        try:
            brand_id = self.product.brand_info.id
            vb_commission_percent = self.get_vb_commission(vendor_id,brand_id)
        except Exception as e:
            vb_commission_percent = 0
        try:
            cat_id = self.product.get_first_category().id
            vc_commission_percent = self.get_vc_commission(vendor_id, cat_id)
        except Exception as e:
            vc_commission_percent = 0

        vp_commission_percent = self.get_vp_commission()
        if vb_commission_percent:
            commission_percent = vb_commission_percent
        elif vc_commission_percent:
            commission_percent = vc_commission_percent
        elif vp_commission_percent:
            commission_percent = vp_commission_percent
        else:
            return decimal.Decimal(0)

        if commission_percent:
            # print(commission_percent)
            return  round_decimal(
                self.get_price_incl_tax() * (commission_percent / decimal.Decimal(100))
            )


class VendorProductHistory(VendorProduct):
    pass





class ProductStockRecord(TimeStampedModel):
    vendor_product = models.ForeignKey(VendorProduct, blank=True, null=True, on_delete=models.CASCADE)
    quantity = models.IntegerField(blank=True, null=True, default=0)
    allocated_quantity = models.PositiveSmallIntegerField(
        blank=True, null=True, default=0)

    batch_number = models.CharField(max_length=100, blank=True, null=True)
    expiry_date = models.DateField(blank=True, null=True)

    def __str__(self):
        return str(self.id)

    def get_url(self):
        return reverse('admin:catalog_productstockrecord_change', args=(self.id,))

    def get_vendor(self):
        return self.vendor_product.vendor.title

    def get_product(self):
        return self.vendor_product.product.title

    def save(self, *args, **kwargs):
        # update stock summary
        if self.pk is None:
            try:
                productStockSumm = ProductStockSummary.objects.get(
                    vendor_product_id=self.vendor_product_id)

                if productStockSumm:
                    productStockSumm.quantity += self.quantity
                    productStockSumm.save()

            except ObjectDoesNotExist:
                # insert new record
                ProductStockSummary.objects.create(
                    vendor_product_id=self.vendor_product_id, quantity=self.quantity)
                # ProductStockSummary.objects.create(
                # vendor=self.vendor, product=self.product,
                # quantity=self.quantity)

        super(ProductStockRecord, self).save(*args, **kwargs)


class ProductStockSummary(TimeStampedModel):
    vendor_product = models.ForeignKey(VendorProduct, blank=True, null=True, related_name='stock_summary', on_delete=models.CASCADE)
    # vendor = models.ForeignKey(Vendor, blank=True, null=True, on_delete=models.CASCADE)
    # product = models.ForeignKey(Product, blank=True, null=True, on_delete=models.CASCADE)
    quantity = models.IntegerField(blank=True, null=True)

    def get_vendor(self):
        return self.vendor_product.vendor.title

    def get_product(self):
        return self.vendor_product.product.title


class ProductAttribute(models.Model):
    product = models.ForeignKey(Product, related_name='attributes', on_delete=models.CASCADE)
    attribute = models.ForeignKey(AttributeOption, related_name='+', on_delete=models.CASCADE)

    value = models.CharField(max_length=255, blank=True, null=True)


# part of admin


class Range(TimeFramedModel, TimeStampedModel, TitleDescriptionModel):
    """
    adding range of items to show on home page. we can have as many ranges as we want.
    """
    is_active = models.BooleanField(default=True)
    limit_to = models.PositiveSmallIntegerField(default=10)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True,null=True)

    class Meta:
        verbose_name = "Range"
        verbose_name_plural = "Ranges"

    def __str__(self):
        return "%s" % (self.id)


class RangeItem(models.Model):
    """
    holds a range item
    """

    range = models.ForeignKey(Range, related_name='products', on_delete=models.CASCADE)
    vendor_product = models.ForeignKey(VendorProduct, on_delete=models.CASCADE)

    class Meta:
        verbose_name = "RangeItem"
        verbose_name_plural = "RangeItems"

    def __str__(self):
        return "%s" % (self.id)


# part of admin


class VendorRange(TimeFramedModel, TimeStampedModel, TitleDescriptionModel):
    """
    adding range of items to show on home page. we can have as many ranges as we want.
    """
    is_active = models.BooleanField(default=True)
    vendor = models.ForeignKey(Vendor, related_name='vendor_ranges', on_delete=models.CASCADE)
    limit_to = models.PositiveSmallIntegerField(default=10)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True,null=True)

    class Meta:
        verbose_name = "VendorRange"
        verbose_name_plural = "VendorRanges"

    def __str__(self):
        return "%s" % (self.id)


class VendorRangeItem(models.Model):
    """
    holds a range item
    """

    range = models.ForeignKey(VendorRange, related_name='products', on_delete=models.CASCADE)
    vendor_product = models.ForeignKey(VendorProduct, on_delete=models.CASCADE)

    class Meta:
        verbose_name = "VendorRangeItem"
        verbose_name_plural = "VendorRangeItems"

    def __str__(self):
        return "%s" % (self.id)


class ActiveProductReviewManager(models.Manager):

    def all(self):
        return super(ActiveProductReviewManager, self).all().filter(is_approved=True)


class ProductReview(models.Model):
    RATINGS = ((5, 5), (4, 4), (3, 3), (2, 2), (1, 1),)
    vendor_product = models.ForeignKey(VendorProduct, blank=True, null=True, related_name='reviews', on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True,null=True)
    title = models.CharField(max_length=50, verbose_name="Title of your review")
    created = models.DateTimeField(auto_now_add=True)
    rating = models.PositiveSmallIntegerField(default=5, choices=RATINGS)
    is_approved = models.BooleanField(default=False)
    content = models.TextField(verbose_name="Text of your reviews")

    objects = models.Manager()
    approved = ActiveProductReviewManager()


class ProductReviewSummary(models.Model):
    vendor_product = models.ForeignKey(VendorProduct, blank=True, null=True, related_name='review_summary', on_delete=models.CASCADE)
    rating = models.DecimalField(max_digits=5, decimal_places=2)
    number_of_users = models.IntegerField(default=0)


class VendorBasedCommission(models.Model):
    # TODO: Define fields here
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE)
    commission_percent = models.DecimalField(
        max_digits=5, decimal_places=2, default=0.0)

    class Meta:
        verbose_name = "VendorBasedCommission"
        verbose_name_plural = "VendorBasedCommissions"

    def __str__(self):
        return "%s" % (self.id)


class ProductVariationAttribute(models.Model):
    """ attributes on which product is varying
    """
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    attribute = models.ForeignKey(AttributeOption, on_delete=models.CASCADE)

    class Meta:
        verbose_name = "ProductVariationAttribute"
        verbose_name_plural = "ProductVariationAttributes"

    # def __str__(self):
    #     pass


class Brand(TitleDescriptionModel, TimeStampedModel):
    categories = TreeManyToManyField(Category)
    slug = models.SlugField(max_length=255)
    # categories = TreeManyToManyField(Category, through='BrandCategory')
    image = models.ImageField(upload_to="brand/images/", max_length=1024, blank=True, null=True)
    image_slug = models.CharField(max_length=200, blank=True, null=True)
    is_top_brand = models.BooleanField(default=False)
    vendor = models.ForeignKey(Vendor,related_name='vendor_brands', on_delete=models.CASCADE,blank=True, null=True)
    class Meta:
        verbose_name = "Brand"
        verbose_name_plural = "Brands"
        unique_together = (("vendor", "slug"),)

    def __str__(self):
        return self.title


    def save(self, *args, **kwargs):
        if self.vendor:
            slug_str = "%s %s " % (self.title, self.vendor.slug)
        else:
            slug_str = self.title
        self.slug = slugify(force_text(slug_str))
        super(Brand, self).save()



# class BrandCategory(models.Model):

#     brand = models.ForeignKey(Brand, related_name='+', on_delete=models.CASCADE)
#     category = models.ForeignKey(Category, related_name='+', on_delete=models.CASCADE)

#     class Meta:
#         verbose_name = "BrandCategory"
#         verbose_name_plural = "BrandCategorys"

#     def __str__(self):
#         return str(self.id)


# class BrandCategoryMap(models.Model):


#     brand = models.ForeignKey(Brand, on_delete=models.CASCADE)
#     # category = models.ForeignKey(Category, on_delete=models.CASCADE)
#     category = TreeForeignKey(Category, blank=True, null=True)

#     class Meta:
#         verbose_name = "BrandCategoryMap"
#         verbose_name_plural = "BrandCategoryMaps"

#     def __str__(self):
#         return str(self.id)


class Picture(models.Model):
    """This is a small demo using just two fields. The slug field is really not
    necessary, but makes the code simpler. ImageField depends on PIL or
    pillow (where Pillow is easily installable in a virtualenv. If you have
    problems installing pillow, use a more generic FileField instead.
    """
    file = models.ImageField(
        upload_to="product/images/pictures/", max_length=1024)
    """ TitleDescriptionModel
    An abstract base class model that provides title and description fields.
    """
    title = models.CharField('title', max_length=255)
    description = models.TextField('description', blank=True, null=True)
    """ TitleSlugDescriptionModel
    An abstract base class model that provides title and description fields
    and a self-managed "slug" field that populates from the title.
    """
    slug = AutoSlugField('slug', populate_from='title', max_length=255)
    vendor = models.ForeignKey(Vendor,related_name='vendor_images', on_delete=models.CASCADE,blank=True, null=True)

    def __str__(self):
        return self.title

    #@models.permalink
    def get_absolute_url(self):
        return ('upload-new',)

    def save(self, *args, **kwargs):
        super(Picture, self).save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        """delete -- Remove to leave file."""
        self.file.delete(False)
        super(Picture, self).delete(*args, **kwargs)


class CategoryRange(TimeFramedModel, TimeStampedModel, TitleDescriptionModel):
    """
    adding Categoryrange of items to show on home page. we can have as many Categoryranges as we want.
    """
    is_active = models.BooleanField(default=True)
    limit_to = models.PositiveSmallIntegerField(default=10)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True,null=True)

    class Meta:
        verbose_name = "CategoryRange"
        verbose_name_plural = "CategoryRanges"

    def __str__(self):
        return "%s" % (self.id)


class CategoryRangeItem(models.Model):
    """
    holds a Categoryrange item
    """

    category_range = models.ForeignKey(CategoryRange, related_name='categories', on_delete=models.CASCADE)

    category = models.ForeignKey(Category, related_name='+', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "CategoryRangeItem"
        verbose_name_plural = "CategoryRangeItems"

    def __str__(self):
        return "%s" % (self.id)


class BrandRange(TimeFramedModel, TimeStampedModel, TitleDescriptionModel):
    """
    adding Brandrange of items to show on home page. we can have as many Brandranges as we want.
    """
    is_active = models.BooleanField(default=True)
    limit_to = models.PositiveSmallIntegerField(default=10)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True,null=True)

    class Meta:
        verbose_name = "BrandRange"
        verbose_name_plural = "BrandRanges"

    def __str__(self):
        return "%s" % (self.id)


class BrandRangeItem(models.Model):
    """
    holds a Brandrange item
    """

    brand_range = models.ForeignKey(BrandRange, related_name='brands', on_delete=models.CASCADE)

    brand = models.ForeignKey(Brand, related_name='+', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "BrandRangeItem"
        verbose_name_plural = "BrandRangeItems"

    def __str__(self):
        return "%s" % (self.id)


class VendorCategoryRange(TimeFramedModel, TimeStampedModel, TitleDescriptionModel):
    """
    adding VendorCategoryrange of items to show on home page. we can have as many VendorCategoryranges as we want.
    """
    is_active = models.BooleanField(default=True)
    limit_to = models.PositiveSmallIntegerField(default=10)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True,null=True)
    vendor = models.ForeignKey(Vendor, related_name='vendor_category_ranges', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "VendorCategoryRange"
        verbose_name_plural = "VendorCategoryRanges"

    def __str__(self):
        return "%s" % (self.id)


class VendorCategoryRangeItem(models.Model):
    """
    holds a VendorCategoryrange item
    """

    category_range = models.ForeignKey(VendorCategoryRange, related_name='categories', on_delete=models.CASCADE)

    category = models.ForeignKey(Category, related_name='+', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "VendorCategoryRangeItem"
        verbose_name_plural = "VendorCategoryRangeItems"

    def __str__(self):
        return "%s" % (self.id)


class VendorBrandRange(TimeFramedModel, TimeStampedModel, TitleDescriptionModel):
    """
    adding VendorBrandrange of items to show on home page. we can have as many VendorBrandranges as we want.
    """
    is_active = models.BooleanField(default=True)
    limit_to = models.PositiveSmallIntegerField(default=10)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True,null=True)
    vendor = models.ForeignKey(Vendor, related_name='vendor_brand_ranges', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "VendorBrandRange"
        verbose_name_plural = "VendorBrandRanges"

    def __str__(self):
        return "%s" % (self.id)


class VendorBrandRangeItem(models.Model):
    """
    holds a VendorBrandrange item
    """

    brand_range = models.ForeignKey(VendorBrandRange, related_name='brands', on_delete=models.CASCADE)

    brand = models.ForeignKey(Brand, related_name='+', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "VendorBrandRangeItem"
        verbose_name_plural = "VendorBrandRangeItems"

    def __str__(self):
        return "%s" % (self.id)


# setup range of products for a category **************
class CategoryProductRange(TimeFramedModel, TimeStampedModel, TitleDescriptionModel):
    """
    adding CategoryProductrange of items to show on home page. we can have as many CategoryProductranges as we want.
    """
    is_active = models.BooleanField(default=True)
    limit_to = models.PositiveSmallIntegerField(default=10)
    created_by = models.ForeignKey(User, related_name='+', on_delete=models.SET_NULL, blank=True,null=True)
    category = models.ForeignKey(Category, related_name='+', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "CategoryProductRange"
        verbose_name_plural = "CategoryProductRanges"

    def __str__(self):
        return "%s" % (self.id)


class CategoryProductRangeItem(models.Model):
    """
    holds a range item
    """

    range = models.ForeignKey(CategoryProductRange, related_name='products', on_delete=models.CASCADE)
    vendor_product = models.ForeignKey(VendorProduct, on_delete=models.CASCADE)

    class Meta:
        verbose_name = "CategoryProductRangeItem"
        verbose_name_plural = "CategoryProductRangeItems"

    def __str__(self):
        return "%s" % (self.id)


# setup range of products for a category for a vendor **************
class VendorCategoryProductRange(TimeFramedModel, TimeStampedModel, TitleDescriptionModel):
    """
    adding VendorCategoryProductrange of items to show on home page. we can have as many VendorCategoryProductranges as we want.
    """
    is_active = models.BooleanField(default=True)
    limit_to = models.PositiveSmallIntegerField(default=10)
    created_by = models.ForeignKey(User, related_name='+', on_delete=models.SET_NULL, blank=True,null=True)
    category = models.ForeignKey(Category, related_name='+', on_delete=models.CASCADE)
    vendor = models.ForeignKey(Vendor, related_name='+', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "VendorCategoryProductRange"
        verbose_name_plural = "VendorCategoryProductRanges"

    def __str__(self):
        return "%s" % (self.id)


class VendorCategoryProductRangeItem(models.Model):
    """
    holds a range item
    """

    range = models.ForeignKey(VendorCategoryProductRange, related_name='products', on_delete=models.CASCADE)
    vendor_product = models.ForeignKey(VendorProduct, on_delete=models.CASCADE)

    class Meta:
        verbose_name = "VendorCategoryProductRangeItem"
        verbose_name_plural = "VendorCategoryProductRangeItems"

    def __str__(self):
        return "%s" % (self.id)


# brand related ************************************
# setup range of products for a brand **************


class BrandProductRange(TimeFramedModel, TimeStampedModel, TitleDescriptionModel):
    """
    adding BrandProductrange of items to show on home page. we can have as many BrandProductranges as we want.
    """
    is_active = models.BooleanField(default=True)
    limit_to = models.PositiveSmallIntegerField(default=10)
    created_by = models.ForeignKey(User, related_name='+', on_delete=models.SET_NULL, blank=True,null=True)
    brand = models.ForeignKey(Brand, related_name='+', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "BrandProductRange"
        verbose_name_plural = "BrandProductRanges"

    def __str__(self):
        return "%s" % (self.id)


class BrandProductRangeItem(models.Model):
    """
    holds a range item
    """

    range = models.ForeignKey(BrandProductRange, related_name='products', on_delete=models.CASCADE)
    vendor_product = models.ForeignKey(VendorProduct, on_delete=models.CASCADE)

    class Meta:
        verbose_name = "BrandProductRangeItem"
        verbose_name_plural = "BrandProductRangeItems"

    def __str__(self):
        return "%s" % (self.id)


class VendorBrandProductRange(TimeFramedModel, TimeStampedModel, TitleDescriptionModel):
    """
    adding VendorBrandProductrange of items to show on home page. we can have as many VendorBrandProductranges as we want.
    """
    is_active = models.BooleanField(default=True)
    limit_to = models.PositiveSmallIntegerField(default=10)
    created_by = models.ForeignKey(User, related_name='+', on_delete=models.SET_NULL, blank=True,null=True)
    brand = models.ForeignKey(Brand, related_name='+', on_delete=models.CASCADE)
    vendor = models.ForeignKey(Vendor, related_name='+', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "VendorBrandProductRange"
        verbose_name_plural = "VendorBrandProductRanges"

    def __str__(self):
        return "%s" % (self.id)


class VendorBrandProductRangeItem(models.Model):
    """
    holds a range item
    """

    range = models.ForeignKey(VendorBrandProductRange, related_name='products', on_delete=models.CASCADE)
    vendor_product = models.ForeignKey(VendorProduct, on_delete=models.CASCADE)

    class Meta:
        verbose_name = "VendorBrandProductRangeItem"
        verbose_name_plural = "VendorBrandProductRangeItems"

    def __str__(self):
        return "%s" % (self.id)


# set up a range of brands for a category *****************
class CategoryBrandRange(TimeFramedModel, TimeStampedModel, TitleDescriptionModel):
    """
    adding CategoryBrandrange of items to show on home page. we can have as many CategoryBrandranges as we want.
    """
    is_active = models.BooleanField(default=True)
    limit_to = models.PositiveSmallIntegerField(default=10)
    created_by = models.ForeignKey(User, related_name='+', on_delete=models.SET_NULL, blank=True,null=True)
    category = models.ForeignKey(Category, related_name='+', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "CategoryBrandRange"
        verbose_name_plural = "CategoryBrandRanges"

    def __str__(self):
        return "%s" % (self.id)


class CategoryBrandRangeItem(models.Model):
    """
    holds a range item
    """

    range = models.ForeignKey(CategoryBrandRange, related_name='brands', on_delete=models.CASCADE)
    brand = models.ForeignKey(Brand, related_name='+', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "CategoryBrandRangeItem"
        verbose_name_plural = "CategoryBrandRangeItems"

    def __str__(self):
        return "%s" % (self.id)


# set up a range of brands for a category for a particular vendor *****************


class VendorCategoryBrandRange(TimeFramedModel, TimeStampedModel, TitleDescriptionModel):
    """
    adding VendorCategoryBrandrange of items to show on home page. we can have as many VendorCategoryBrandranges as we want.
    """
    is_active = models.BooleanField(default=True)
    limit_to = models.PositiveSmallIntegerField(default=10)
    created_by = models.ForeignKey(User, related_name='+', on_delete=models.SET_NULL, blank=True,null=True)
    category = models.ForeignKey(Category, related_name='+', on_delete=models.CASCADE)
    vendor = models.ForeignKey(Vendor, related_name='+', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "VendorCategoryBrandRange"
        verbose_name_plural = "VendorCategoryBrandRanges"

    def __str__(self):
        return "%s" % (self.id)


class VendorCategoryBrandRangeItem(models.Model):
    """
    holds a range item
    """

    range = models.ForeignKey(VendorCategoryBrandRange, related_name='brands', on_delete=models.CASCADE)
    brand = models.ForeignKey(Brand, related_name='+', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "VendorCategoryBrandRangeItem"
        verbose_name_plural = "VendorCategoryBrandRangeItems"

    def __str__(self):
        return "%s" % (self.id)


# set up a range of categories for a brand *****************
class BrandCategoryRange(TimeFramedModel, TimeStampedModel, TitleDescriptionModel):
    """
    adding BrandCategoryRange of items to show on home page. we can have as many BrandCategoryRanges as we want.
    """
    is_active = models.BooleanField(default=True)
    limit_to = models.PositiveSmallIntegerField(default=10)
    created_by = models.ForeignKey(User, related_name='+', on_delete=models.SET_NULL, blank=True,null=True)
    brand = models.ForeignKey(Brand, related_name='+', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "BrandCategoryRange"
        verbose_name_plural = "BrandCategoryRanges"

    def __str__(self):
        return "%s" % (self.id)


class BrandCategoryRangeItem(models.Model):
    """
    holds a range item
    """

    range = models.ForeignKey(BrandCategoryRange, related_name='categories', on_delete=models.CASCADE)
    category = models.ForeignKey(Category, related_name='+', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "BrandCategoryRangeItem"
        verbose_name_plural = "BrandCategoryRangeItems"

    def __str__(self):
        return "%s" % (self.id)


# set up a range of categories for a brand for a particular vendor *****************


class VendorBrandCategoryRange(TimeFramedModel, TimeStampedModel, TitleDescriptionModel):
    """
    adding VendorBrandCategoryRange of items to show on home page. we can have as many VendorBrandCategoryRanges as we want.
    """
    is_active = models.BooleanField(default=True)
    limit_to = models.PositiveSmallIntegerField(default=10)
    created_by = models.ForeignKey(User, related_name='+', on_delete=models.SET_NULL, blank=True,null=True)
    brand = models.ForeignKey(Brand, related_name='+', on_delete=models.CASCADE)
    vendor = models.ForeignKey(Vendor, related_name='+', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "VendorBrandCategoryRange"
        verbose_name_plural = "VendorBrandCategoryRanges"

    def __str__(self):
        return "%s" % (self.id)


class VendorBrandCategoryRangeItem(models.Model):
    """
    holds a range item
    """

    range = models.ForeignKey(VendorBrandCategoryRange, related_name='categories', on_delete=models.CASCADE)
    category = models.ForeignKey(Category, related_name='+', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "VendorBrandCategoryRangeItem"
        verbose_name_plural = "VendorBrandCategoryRangeItems"

    def __str__(self):
        return "%s" % (self.id)


class ZipCode(models.Model):
    ENABLED = True
    DISABLED = False
    BOOLEAN_CHOICES = (
        (ENABLED, 'Enabled'),
        (DISABLED, 'Disabled')
    )
    slug = AutoSlugField(populate_from=['country', 'zipcode'], unique=True, null=True, editable=True)
    zipcode = models.CharField(max_length=10)
    serviceable = models.BooleanField(choices=BOOLEAN_CHOICES, default=ENABLED, blank=True)
    cash_on_delivery = models.BooleanField(choices=BOOLEAN_CHOICES, default=DISABLED, blank=True)
    prepaid = models.BooleanField(choices=BOOLEAN_CHOICES, default=ENABLED, blank=True)
    delivery_within_days = models.PositiveSmallIntegerField(default=0, blank=True)
    city_name = models.CharField(max_length=128, blank=True, null=True)
    city = models.ForeignKey(City, blank=True, null=True, related_name='zipcodes', on_delete=models.CASCADE)
    district = models.ForeignKey(District, related_name='zipcodes', on_delete=models.CASCADE)
    state = models.ForeignKey(StateProvince, related_name='+', on_delete=models.CASCADE)
    country = models.ForeignKey(Country, on_delete=models.CASCADE)

    class Meta:
        verbose_name = "ZipCode"
        verbose_name_plural = "ZipCodes"
        ordering = ['state', 'zipcode']
        unique_together = ('zipcode', 'country')

    def __str__(self):
        return "%s" % self.zipcode

    def __str__(self):
        return "%s" % self.zipcode


class VendorZipCode(models.Model):
    vendor = models.ForeignKey(Vendor, related_name='+', on_delete=models.CASCADE)
    zipcode = models.ForeignKey(ZipCode, related_name='+', on_delete=models.CASCADE,blank=True,null=True)
    # uk support ***
    outward_code = models.CharField( max_length=10, blank=True,null=True)  #outward code
    radius = models.DecimalField( max_digits=10, decimal_places=2,default=0)

    delivery_within_days = models.PositiveSmallIntegerField(default=0)

    class Meta:
        verbose_name = 'VendorZipCode'
        verbose_name_plural = 'VendorZipCodes'
        ordering = ['vendor', ]
        #unique_together = ('vendor', 'zipcode')
        unique_together = (('vendor', 'zipcode'),('vendor', 'outward_code'),)

    def __str__(self):
        # postcode here also
        if self.zipcode:
            return '%s - %s' % (self.vendor, self.zipcode)
        else:
            return '%s - %s' % (self.vendor, self.outward_code)

class VendorShippingChargesGroup(TimeStampedModel):
    """
    vendor based shipping charges enable or disable
    """

    PRICE = 'price'
    WEIGHT = 'weight'
    PRICE_WEIGHT = 'price_weight'
    SHIPPING_METHODS = (
        (PRICE, 'Price'),
        (WEIGHT, 'Weight'),
        (PRICE_WEIGHT, 'Price-Weight')
    )

    ENABLED = True
    DISABLED = False
    BOOLEAN_CHOICES = (
        (ENABLED, 'Enabled'),
        (DISABLED, 'Disabled')
    )

    charges_apply_type = models.CharField(choices=SHIPPING_METHODS, max_length=20)
    vendor = models.ForeignKey(Vendor, blank=True, null=True, related_name='vendor_shipping_charges_groups', on_delete=models.CASCADE)
    is_active = models.BooleanField(choices=BOOLEAN_CHOICES, default=ENABLED, blank=True)
    history = HistoricalRecords()

    class Meta:
        verbose_name = 'VendorShippingChargesGroup'
        verbose_name_plural = 'VendorShippingChargesGroups'
        unique_together = ('vendor', 'charges_apply_type')

    def __str__(self):
        return "%s - charges apply type is %s" % (self.vendor, self.charges_apply_type)


class ShippingChargesSlab(TimeStampedModel):
    """
    price based shipping charges slab
    weight based shipping charges slab
    price-weight based shipping charges slab
    """

    shipping_charge_type = models.CharField(choices=VendorShippingChargesGroup.SHIPPING_METHODS, max_length=20)
    vendor_shipping_charges_group = models.ForeignKey(VendorShippingChargesGroup,
                                                      related_name='vendor_ship_charge_slabs', on_delete=models.CASCADE)
    from_grams = models.DecimalField(max_digits=9, decimal_places=2)
    to_grams = models.DecimalField(max_digits=9, decimal_places=2)
    from_price = models.DecimalField(max_digits=9, decimal_places=2)
    to_price = models.DecimalField(max_digits=9, decimal_places=2)
    amount = models.DecimalField(max_digits=9, decimal_places=2)
    history = HistoricalRecords()

    # timestamp


class VendorProductRanking(TimeStampedModel):
    """ obsolete -- need to remove """
    vendor_product = models.ForeignKey(VendorProduct, related_name='+',blank=True,null=True, on_delete=models.CASCADE)
    vendor_page_rank = models.DecimalField( max_digits=15, decimal_places=2,default=0)
    cat_page_rank = models.DecimalField( max_digits=15, decimal_places=2,default=0)
    brand_page_rank = models.DecimalField( max_digits=15, decimal_places=2,default=0)
    home_cat_page_rank = models.DecimalField( max_digits=15, decimal_places=2,default=0)
    home_brand_page_rank = models.DecimalField( max_digits=15, decimal_places=2,default=0)

    class Meta:
        verbose_name = "VendorProductRanking"
        verbose_name_plural = "VendorProductRankings"


class ProductOffer(TimeFramedModel, TimeStampedModel):
    """admin formset"""
    vendor = models.ForeignKey(Vendor, related_name='offers', blank=True, null=True, on_delete=models.CASCADE)
    is_active = models.BooleanField(default=True)
    offer_text = models.CharField(max_length=20, default="Special Price")
    offer_details = models.CharField(max_length=80, null=True, blank=True)
    terms_and_conditions = models.TextField(null=True, blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True,null=True)

    class Meta:
        verbose_name = "ProductOffer"
        verbose_name_plural = "ProductOffers"


class ProductOfferItem(TimeStampedModel):
    product_offer = models.ForeignKey(ProductOffer, related_name='offer_items', on_delete=models.CASCADE)
    vendor_product = models.ForeignKey(VendorProduct, related_name='+', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "ProductOfferItem"
        verbose_name_plural = "ProductOfferItems"

# consolidate banner , prod range, cat range, brand range ***
# home page redesign *******


CHUNK_TYPES = (
     ('banner', 'Banner',  'home-page'),
     ('custom-banner', 'Custom Banner',  'home-page'),
     ('brand-banner', 'Brand Banner',  'brand-home-page'),
     ('custom-banner', 'Custom Banner',  'brand-home-page'),
     ('brand-cat-range', 'Brand Category Range',  'brand-home-page'),
     ('brand-prod-range', 'Brand Product Range',  'brand-home-page'),
     ('brand-range', 'Brand Range',  'home-page'),
     ('cat-banner', 'Category Banner',  'cat-home-page'),
     ('custom-banner', 'Custom Banner',  'cat-home-page'),
     ('cat-brand-range', 'Category Brand Range',  'cat-home-page'),
     ('cat-prod-range', 'Category Product Range',  'cat-home-page'),
     ('cat-range', 'Category Range',  'home-page'),
     ('prod-range', 'Product Range',  'home-page'),
     ('vendor-range', 'Vendor Range',  'home-page'),
     ('vendor-banner', 'Vendor Banner',  'v-home-page'),
     ('custom-banner', 'Custom Banner',  'v-home-page'),
     ('vendor-brand-banner', 'Vendor Brand Banner',  'v-brand-home-page'),
     ('vendor-brand-cat-range', 'Vendor Brand Category Range',  'v-brand-home-page'),
     ('vendor-brand-prod-range', 'Vendor Brand Product Range',  'v-brand-home-page'),
     ('vendor-brand-range', 'Vendor Brand Range',  'v-home-page'),
     ('vendor-cat-banner', 'Vendor Category Banner',  'v-cat-home-page'),
     ('custom-banner', 'Custom Banner',  'v-cat-home-page'),
     ('vendor-cat-brand-range', 'Vendor Category Brand Range',  'v-cat-home-page'),
     ('vendor-cat-prod-range', 'Vendor Category Product Range',  'v-cat-home-page'),
     ('vendor-cat-range', 'Vendor Category Range',  'v-home-page'),
     ('vendor-prod-range', 'Vendor Product Range',  'v-home-page'),
     ('sbb-banner', 'Shop by Brand Banner',  'shop-by-brand'),
     ('sbv-banner', 'Shop by Vendor Banner',  'shop-by-vendor'),
     ('order-thank-you-banner', 'Order Thank You Banner',  'order-thank-you-banner'),
     )


CHUNK_LAYOUT_TYPES = (
    ('1-col', 'One Column'),
    ('2-col', 'Two Columns'),
    ('3-col', 'Three Columns'),
    ('4-col', 'Four Columns'),
    # ('5-col', 'Five Columns'),
    # ('6-col', 'Six Columns'),
    # ('7-col', 'Seven Columns'),
    # ('8-col', 'Eight Columns'),
    # ('9-col', 'Nine Columns'),
    # ('10-col', 'Ten Columns'),
    # ('11-col', 'Eleven Columns'),
    # ('12-col', 'Twelve Columns'),

    )

BANNER_TYPES = (
    ('---------------------','----------------'),
    ('link_to_category_catalog', 'Link To Category Catalog',),
    ('link_to_brand_catalog', 'Link To Brand Catalog',),
    ('link_to_product', 'Link To Product',),
    ('link_to_vendor_catalog', 'Link To Vendor Catalog',),
    ('link_to_custom', 'Link To Custom',),
    # ('other', 'Other',),
    # ('','',),

)


def get_avail_chunk_types(page_type_slug):
    return sorted([ (k,label) for k,label,page in CHUNK_TYPES if page==page_type_slug], key =lambda t: t[0])


def get_chunk_types():
    return sorted([ (k,label) for k,label,page in CHUNK_TYPES], key =lambda t: t[0])


class  PageChunk(TimeFramedModel, TimeStampedModel, TitleDescriptionModel):
    """
    adding pagechunk of items to show on home page. we can have as many PageChunks as we want.
    """
    # chunk_type = models.CharField(choices=sorted(CHUNK_TYPES,key=lambda t: t[0]), max_length=50)
    # chunk_layout_type = models.CharField(choices=CHUNK_LAYOUT_TYPES, max_length=50)
    # seq = models.DecimalField(max_digits=5, decimal_places=2,default=0)
    # banner related **
    chunk_type = models.CharField(choices=get_chunk_types(), max_length=50)
    time_interval_in_secs = models.IntegerField(default=10)
    show_in_app_only = models.BooleanField(default=False)
    # needs to be moved to banner item
    vendor = models.ForeignKey(Vendor, related_name='+', blank=True, null=True, on_delete=models.CASCADE)
    # banner_type = models.CharField(choices=BANNER_TYPES, max_length=50, blank=True, null=True)
    category = models.ForeignKey(Category, related_name='+', blank=True, null=True, on_delete=models.CASCADE)
    brand = models.ForeignKey(Brand, related_name='+', blank=True, null=True, on_delete=models.CASCADE)
    is_active = models.BooleanField(default=True)
    limit_to = models.PositiveSmallIntegerField(default=10)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True,null=True)
    is_bold = models.BooleanField(default=True)
    is_center = models.BooleanField(default=True)
    font_size = models.PositiveSmallIntegerField(default=16)

    class Meta:
        verbose_name = "PageChunk"
        verbose_name_plural = "PageChunks"

    def __str__(self):
        return "%s" % (self.title)


class PageChunkItem(models.Model):
    """j
    holds a PageChunk item
    """
    page_chunk = models.ForeignKey(PageChunk, related_name='chunk_items', on_delete=models.CASCADE)
    # prod range item
    vendor_product = models.ForeignKey(VendorProduct,related_name='+', blank=True,null=True, on_delete=models.CASCADE)
    # banner item
    banner_type = models.CharField(choices=BANNER_TYPES, max_length=50, blank=True, null=True)
    image = models.FileField(upload_to='page_chunk/banner',blank=True,null=True)
    vendor = models.ForeignKey(Vendor, related_name='+',blank=True,null=True, on_delete=models.CASCADE)
    category = models.ForeignKey(Category, related_name='+',blank=True,null=True, on_delete=models.CASCADE)
    brand = models.ForeignKey(Brand, related_name='+',blank=True,null=True, on_delete=models.CASCADE)
    custom_url = models.CharField(blank=True,null=True,max_length=500)

    class Meta:
        verbose_name = "PageChunkItem"
        verbose_name_plural = "PageChunkItems"
    # def __str__(self):
    #     return "%s" % (self.id)


# class HomePageChunk(PageChunk):
#     class Meta:
#         proxy=True

# class CategoryLandingPageChunk(PageChunk):
#     class Meta:
#         proxy=True

# class BrandLandingPageChunk(PageChunk):
#     class Meta:
#         proxy=True

# class VendorLandingPageChunk(PageChunk):
#     class Meta:
#         proxy=True

# class VendorCategoryPageChunk(PageChunk):
#     class Meta:
#         proxy=True

# class VendorBrandPageChunk(PageChunk):
#     class Meta:
#         proxy=True


class Row(TimeStampedModel):
    seq_no = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    class Meta:
        verbose_name = "Row"
        verbose_name_plural = "Rows"

    def __str__(self):
        return "%s" % (self.seq_no)


ALIGNMENT_CHOICES = (
    ('vertical', 'Vertical'),
    ('horizontal', 'Horizonal'),

    )


class RowChunk(TimeStampedModel):
    row = models.ForeignKey(Row, related_name='row_chunks',  on_delete=models.CASCADE)
    page_chunk= models.ForeignKey(PageChunk,related_name='+',  blank=True,null=True, on_delete=models.CASCADE)
    seq_no= models.DecimalField( max_digits=5, decimal_places=2,default=0)
    cols = models.CharField(choices=CHUNK_LAYOUT_TYPES, max_length=50)
    height= models.DecimalField(verbose_name='Height of Page Chunk in px', max_digits=15, decimal_places=2,default=0)
    mobile_view_height= models.DecimalField(verbose_name='Mobile View Height of Page Chunk in px', max_digits=15, decimal_places=2,default=0)

    align = models.CharField(choices=ALIGNMENT_CHOICES, max_length=20,blank=True,null=True,default='horizontal')
    is_full_width = models.BooleanField(default=False)
    class Meta:
        verbose_name = "RowChunk"
        verbose_name_plural = "RowChunks"

    def __str__(self):
        return "%s" % (self.row)


# review: only one home page config allowed in whole site
class HomePageConfig(TimeStampedModel):

    # main_banner = models.ForeignKey(PageChunk,related_name='+', on_delete=models.SET_NULL,blank=True,null=True, on_delete=models.CASCADE)
    # sub_banner1 = models.ForeignKey(PageChunk,related_name='+', on_delete=models.SET_NULL,blank=True,null=True, on_delete=models.CASCADE)
    # sub_banner2 = models.ForeignKey(PageChunk,related_name='+', on_delete=models.SET_NULL,blank=True,null=True, on_delete=models.CASCADE)
    height= models.DecimalField(verbose_name='Height of Page Chunk in px', max_digits=15, decimal_places=2,default=300)
    mobile_view_height= models.DecimalField(verbose_name='Mobile View Height of Page Chunk in px', max_digits=15, decimal_places=2,default=300)
    sub_banner1_height= models.DecimalField(verbose_name='Height of Sub Banner1 in px', max_digits=15, decimal_places=2,default=200)
    mobile_view_sub_banner1_height= models.DecimalField(verbose_name='Mobile View Height of Sub Banner1 in px', max_digits=15, decimal_places=2,default=200)
    sub_banner2_height= models.DecimalField(verbose_name='Height of Sub Banner2 in px', max_digits=15, decimal_places=2,default=100)
    mobile_view_sub_banner2_height= models.DecimalField(verbose_name='Mobile View Height of Sub Banner2 in px', max_digits=15, decimal_places=2,default=100)
    main_banner_cols = models.CharField(choices=CHUNK_LAYOUT_TYPES, max_length=15,default='3-col')
    sub_banner_cols = models.CharField(choices=CHUNK_LAYOUT_TYPES, max_length=15,default='1-col')
    is_full_width = models.BooleanField(default=False)

    class Meta:
        verbose_name = "HomePageConfig"
        verbose_name_plural = "HomePageConfigs"


class HomePageConfigRow(TimeStampedModel):
    config = models.ForeignKey(HomePageConfig,related_name='config_rows' ,  on_delete=models.CASCADE)
    row = models.ForeignKey(Row,related_name='+' ,  on_delete=models.CASCADE)

    class Meta:
        verbose_name = "HomePageConfigRow"
        verbose_name_plural = "HomePageConfigRows"

    def __str__(self):
        return "%s" % (self.row)


class HomePageMainBanner(TimeStampedModel):
    config = models.ForeignKey(HomePageConfig,related_name='main_banners' ,  on_delete=models.CASCADE)
    page_chunk = models.ForeignKey(PageChunk,related_name='+', on_delete=models.SET_NULL,blank=True,null=True)

    class Meta:
        verbose_name = "HomePageMainBanner"
        verbose_name_plural = "HomePageMainBanners"


class HomePageSubBanner1(TimeStampedModel):
    config = models.ForeignKey(HomePageConfig,related_name='sub_banner1s' ,  on_delete=models.CASCADE)
    page_chunk = models.ForeignKey(PageChunk,related_name='+', on_delete=models.SET_NULL,blank=True,null=True)

    class Meta:
        verbose_name = "HomePageSubBanner1"
        verbose_name_plural = "HomePageSubBanner1s"


class HomePageSubBanner2(TimeStampedModel):
    config = models.ForeignKey(HomePageConfig,related_name='sub_banner2s' ,  on_delete=models.CASCADE)
    page_chunk = models.ForeignKey(PageChunk,related_name='+', on_delete=models.SET_NULL,blank=True,null=True)

    class Meta:
        verbose_name = "HomePageSubBanner2"
        verbose_name_plural = "HomePageSubBanner2s"


class CategoryLandingPageConfig(TimeStampedModel):
    category = models.ForeignKey(Category, related_name='+',blank=True,null=True, on_delete=models.CASCADE)

    class Meta:
        verbose_name = "CategoryLandingPageConfig"
        verbose_name_plural = "CategoryLandingPageConfigs"

    def __str__(self):
        return self.category.name


class CategoryLandPageConfigRow(TimeStampedModel):
    config = models.ForeignKey(CategoryLandingPageConfig,related_name='config_rows' , on_delete=models.CASCADE)
    row = models.ForeignKey(Row,related_name='+' , on_delete=models.CASCADE)

    class Meta:
        verbose_name = "CategoryLandPageConfigRow"
        verbose_name_plural = "CategoryLandPageConfigRows"


class BrandLandingPageConfig(TimeStampedModel):
    brand = models.ForeignKey(Brand, related_name='+',blank=True,null=True, on_delete=models.CASCADE)

    class Meta:
        verbose_name = "BrandLandingPageConfig"
        verbose_name_plural = "BrandLandingPageConfigs"

    def __str__(self):
        return self.brand.title


class BrandLandingPageConfigRow(TimeStampedModel):
    config = models.ForeignKey(BrandLandingPageConfig,related_name='config_rows' ,  on_delete=models.CASCADE)
    row = models.ForeignKey(Row,related_name='+' ,  on_delete=models.CASCADE)

    class Meta:
        verbose_name = "BrandLandingPageConfigRow"
        verbose_name_plural = "BrandLandingPageConfigRows"


class VendorLandingPageConfig(TimeStampedModel):
    vendor = models.ForeignKey(Vendor, related_name='+', blank=True, null=True, on_delete=models.CASCADE)

    class Meta:
        verbose_name = "VendorLandingPageConfig"
        verbose_name_plural = "VendorLandingPageConfigs"

    def __str__(self):
        return self.vendor.title


class VendorLandingPageConfigRow(TimeStampedModel):
    config = models.ForeignKey(VendorLandingPageConfig,related_name='config_rows' ,  on_delete=models.CASCADE)
    row = models.ForeignKey(Row,related_name='+' ,  on_delete=models.CASCADE)

    class Meta:
        verbose_name = "VendorLandingPageConfigRow"
        verbose_name_plural = "VendorLandingPageConfigRows"


class VendorCategoryPageConfig(TimeStampedModel):
    vendor = models.ForeignKey(Vendor, related_name='+', blank=True, null=True, on_delete=models.CASCADE)
    category = models.ForeignKey(Category, related_name='+',blank=True,null=True, on_delete=models.CASCADE)

    class Meta:
        verbose_name = "VendorCategoryPageConfig"
        verbose_name_plural = "VendorCategoryPageConfigs"

    def __str__(self):
        return "%s-%s" %(self.vendor.title, self.category.name)


class VendorCategoryPageConfigRow(TimeStampedModel):
    config = models.ForeignKey(VendorCategoryPageConfig,related_name='config_rows' ,  on_delete=models.CASCADE)
    row = models.ForeignKey(Row,related_name='+' ,  on_delete=models.CASCADE)

    class Meta:
        verbose_name = "VendorCategoryPageConfigRow"
        verbose_name_plural = "VendorCategoryPageConfigRows"


class VendorBrandPageConfig(TimeStampedModel):
    vendor = models.ForeignKey(Vendor, related_name='+', blank=True, null=True, on_delete=models.CASCADE)
    brand = models.ForeignKey(Brand, related_name='+',blank=True,null=True, on_delete=models.CASCADE)

    class Meta:
        verbose_name = "VendorBrandPageConfig"
        verbose_name_plural = "VendorBrandPageConfigs"

    def __str__(self):
        return "%s-%s" %(self.vendor.title, self.brand.title)


class VendorBrandPageConfigRow(TimeStampedModel):
    config = models.ForeignKey(VendorBrandPageConfig,related_name='config_rows' ,  on_delete=models.CASCADE)
    row = models.ForeignKey(Row,related_name='+' ,  on_delete=models.CASCADE)

    class Meta:
        verbose_name = "VendorBrandPageConfigRow"
        verbose_name_plural = "VendorBrandPageConfigRows"


class ShopByBrandBanner(TimeStampedModel):
    page_chunk = models.ForeignKey(PageChunk,related_name='+', on_delete=models.SET_NULL,blank=True,null=True)

    height= models.DecimalField(verbose_name='Height of Page Chunk in px', max_digits=15, decimal_places=2,default=300)
    mobile_view_height= models.DecimalField(verbose_name='Mobile View Height of Page Chunk in px', max_digits=15, decimal_places=2,default=300)

    class Meta:
        verbose_name = "ShopByBrandBanner"
        verbose_name_plural = "ShopByBrandBanners"


class ShopByVendorBanner(TimeStampedModel):
    page_chunk = models.ForeignKey(PageChunk,related_name='+', on_delete=models.SET_NULL,blank=True,null=True)

    height= models.DecimalField(verbose_name='Height of Page Chunk in px', max_digits=15, decimal_places=2,default=300)
    mobile_view_height= models.DecimalField(verbose_name='Mobile View Height of Page Chunk in px', max_digits=15, decimal_places=2,default=300)

    class Meta:
        verbose_name = "ShopByVendorBanner"
        verbose_name_plural = "ShopByVendorBanners"


class OrderThankYouBanner(TimeStampedModel):
    page_chunk = models.ForeignKey(PageChunk,related_name='+', on_delete=models.SET_NULL,blank=True,null=True)
    height = models.DecimalField(verbose_name='Height of Page Chunk in px', max_digits=15, decimal_places=2,default=300)
    mobile_view_height= models.DecimalField(verbose_name='Mobile View Height of Page Chunk in px', max_digits=15, decimal_places=2,default=300)

    class Meta:
        verbose_name = "OrderThankYouBanner"
        verbose_name_plural = "OrderThankYouBanners"


# def clear_products_cache():
#     cache.delete('products')


def add_solr_doc(vendor_products, multiple):
    from search.search import add_document_solr
    add_document_solr(vendor_products, multiple=multiple)


def update_solr_doc(vendor_products, multiple):
    from search.search import update_document_solr
    update_document_solr(vendor_products, multiple=multiple)


def remove_solr_doc(vendor_products, multiple):
    from search.search import delete_document_solr
    delete_document_solr(vendor_products, multiple=multiple)


# @receiver(post_delete, sender=Product)
# def product_post_delete_handler(sender, instance, **kwargs):
#     print("clear_products_cache")
#     clear_products_cache()

#     if instance:
#         remove_solr_doc(VendorProduct.objects.filter(product__id=instance.id), multiple=True)


def on_transaction_commit(func):
    def inner(*args, **kwargs):
        transaction.on_commit(lambda: func(*args, **kwargs))

    return inner


# @receiver(post_save, sender=Product)
# @on_transaction_commit
# def product_post_save_handler(sender, instance, created, **kwargs):
#     print( instance)
#     # if kwargs['created']:
#     print("clear_products_cache")
#     clear_products_cache()

#     if created:
#         add_solr_doc(VendorProduct.objects.filter(product__id=instance.id), multiple=True)
#     else:
#         update_solr_doc(VendorProduct.objects.filter(product__id=instance.id), multiple=True)


# @receiver(post_delete, sender=VendorProduct)
# def vendor_product_post_delete_handler(sender, instance, **kwargs):
#     print( instance)
#     if instance:
#         remove_solr_doc(instance, multiple=False)


# @receiver(post_save, sender=VendorProduct)
# def vendor_product_post_save_handler(sender, instance, created, **kwargs):
#     print( instance)
#     if created:
#         add_solr_doc(instance, multiple=False)
#     else:
#         update_solr_doc(instance, multiple=False)


# @receiver(post_delete, sender=Vendor)
# def vendor_product_post_delete_handler(sender, instance, **kwargs):
#     print( instance)
#     if instance:
#         vproducts = VendorProduct.objects.filter(vendor__id=instance.id)
#         remove_solr_doc(vproducts, multiple=True)


# @receiver(post_save, sender=Vendor)
# def vendor_product_post_save_handler(sender, instance, created, **kwargs):
#     print( instance)
#     if created:
#         vproducts = VendorProduct.objects.filter(vendor__id=instance.id)
#         add_solr_doc(vproducts, multiple=True)
#     else:
#         vproducts = VendorProduct.objects.filter(vendor__id=instance.id)
#         update_solr_doc(vproducts, multiple=True)


# @receiver(post_save) # instead of @receiver(post_save, sender=Rebel)
# def set_winner(sender, instance=None, created=False, **kwargs):
#     list_of_models = ('Rebel', 'Stormtrooper', 'Battleground')
#     if sender.__name__ in list_of_models: # this is the dynamic part you want
#         if created: # only run when object is first created
#             ... set the winner ...


# @receiver(post_save, sender=ProductStockRecord)
# @receiver(post_save, sender=ProductStockSummary)
# @receiver(post_save, sender=ProductReviewSummary)
# @receiver(post_delete, sender=ProductStockRecord)
# @receiver(post_delete, sender=ProductStockSummary)
# @receiver(post_delete, sender=ProductReviewSummary)
# def product_stock_review_summary_post_save_delete_handler(sender, instance, *args, **kwargs):
#     if instance:
#         update_solr_doc(instance, multiple=False)


# @receiver(m2m_changed, sender=Product.categories.through)
# def product_category_action_handler(sender, instance, **kwargs):
#     print"-----------------------------------------------------------"
#     print "product_category_action_handler"
#     print( instance)
#     print "--------End---------"
#     print"-----------------------------------------------------------"
#     # if instance:
#     #     update_solr_doc(instance.vendor_product, multiple=False)


# -----------------------CATS TREE CACHE DELETE---------------------
# def clear_cats_tree_cache():
#     cache.delete('cats_tree')


# @receiver(post_delete, sender=Category)
# @receiver(post_save, sender=Category)
# def cats_tree_post_save_delete_handler(sender, **kwargs):
#     # if kwargs['created']:
#     print("clear_cats_tree_cache")
#     clear_cats_tree_cache()


class NoCancellationPolicy(models.Model):
    vendor_product = models.OneToOneField(VendorProduct, primary_key=True, on_delete=models.CASCADE)
    applied = models.BooleanField(default=False)
    details = models.TextField(null=True, blank=True)

    class Meta:
        verbose_name = "NoCancellationPolicy"
        verbose_name_plural = "NoCancellationPolicies"

    def __str__(self):
        return "%s" % self.vendor_product


class UsualShippingTime(models.Model):
    vendor_product = models.OneToOneField(VendorProduct, primary_key=True, on_delete=models.CASCADE)
    from_days = models.PositiveSmallIntegerField(default=0)
    to_days = models.PositiveSmallIntegerField(default=1)

    class Meta:
        verbose_name = "UsualShippingTime"
        verbose_name_plural = "UsualShippingTimes"

    def __str__(self):
        return "%s" % self.vendor_product


class WarrantyPolicy(models.Model):
    MANUFACTURE = "manufacture"
    SELLER = "seller"

    WARRANTY_TYPE_CHOICES = (
        (MANUFACTURE, "Manufacture"),
        (SELLER, "Seller")
    )

    vendor_product = models.OneToOneField(VendorProduct, primary_key=True, on_delete=models.CASCADE)
    warranty_type = models.CharField(max_length=32, choices=WARRANTY_TYPE_CHOICES, default=MANUFACTURE)
    warranty_period_months = models.PositiveSmallIntegerField(default=0, blank=True)
    warranty_details = models.TextField(null=True, blank=True)

    class Meta:
        verbose_name = "WarrantyPolicy"
        verbose_name_plural = "WarrantyPolicies"

    def __str__(self):
        return "%s" % self.vendor_product


class VendorCategoryCommission(TimeStampedModel):
    """
    Description: Model Description
    """
    vendor = models.ForeignKey(Vendor, related_name='+', on_delete=models.CASCADE)
    category = models.ForeignKey(Category, related_name='+', on_delete=models.CASCADE)

    commission =  models.DecimalField(
        max_digits=10, decimal_places=2, default=0.0)



    class Meta:
        verbose_name = "Vendor Category Commission"
        verbose_name_plural = "Vendor Category Commissions"

    def vendor_category(self):
        return "%s - %s" %(self.vendor, self.category)

class VendorBrandCommission(TimeStampedModel):
    """
    Description: Model Description
    """
    vendor = models.ForeignKey(Vendor, related_name='+', on_delete=models.CASCADE)
    brand = models.ForeignKey(Brand, related_name='+',  on_delete=models.CASCADE)

    commission =  models.DecimalField(
        max_digits=10, decimal_places=2, default=0.0)

    class Meta:
        verbose_name = "Vendor Brand Commission"
        verbose_name_plural = "Vendor Brand Commissions"

    def vendor_brand(self):
        return "%s - %s" %(self.vendor, self.brand)


class VendorProductCommission(TimeStampedModel):
    """
    Description: Model Description
    """
    vendor_product = models.ForeignKey(VendorProduct, related_name='+', blank=True, null=True, on_delete=models.CASCADE)
    commission =  models.DecimalField(
        max_digits=10, decimal_places=2, default=0.0)

    class Meta:
        verbose_name = "Vendor Product Commission"
        verbose_name_plural = "Vendor Product Commissions"

    def __str__(self):
        return "%s - %s" %(self.vendor_product, self.commission)


class PayableToVendor(TimeStampedModel):
    """
    Description: Model Description
    """

    NET_BANKING_PAYMENT = 'net_banking'
    CREDIT_DEBIT_CARD_PAYMENT = 'credit_or_debit_card'
    CASH = 'cash'
    CHEQUE = 'cheque'

    SUBMITTED = 1
    COMPLETED = 2
    PAYMENT_STATUSES = ((SUBMITTED, 'Submitted'), (COMPLETED, 'Completed'))

    PAYMENT_METHODS = ((NET_BANKING_PAYMENT, 'Net Banking'),
                       (CREDIT_DEBIT_CARD_PAYMENT, 'Credit / Debit Card'),
                       (CASH, 'Cash'),
                       (CHEQUE, 'Cheque'),)
    vendor = models.ForeignKey(Vendor, blank=True, null=True, on_delete=models.CASCADE)
    from_date = models.DateField()
    thru_date = models.DateField()
    commission = models.DecimalField(
        max_digits=10, decimal_places=2, default=0.0)
    payable_amt = models.DecimalField(
        max_digits=10, decimal_places=2, default=0.0)
    paid_amt = models.CharField(max_length=255, blank=True, null=True)
    paid_date = models.DateField(blank=True, null=True)
    payment_txnid = models.CharField(max_length=255, blank=True, null=True)
    payment_method = models.CharField(
        choices=PAYMENT_METHODS, max_length=20, blank=True, null=True)
    status = models.PositiveSmallIntegerField(
        choices=PAYMENT_STATUSES, blank=True, null=True)

    class Meta:
        verbose_name = "Payable To Vendor"
        verbose_name_plural = "Payable To Vendors"

class PayableToVendorDetail(TimeStampedModel):
    """
    Description: Model Description
    """
    # item_line =
    from checkout.models import OrderItem
    payable_to_vendor = models.ForeignKey(PayableToVendor, related_name='payable_details', on_delete=models.CASCADE)
    item_line = models.ForeignKey(OrderItem, related_name='+', on_delete=models.CASCADE)
    item_line_total =  models.DecimalField(max_digits=10, decimal_places=2, default=0.0)
    amount_incl_tax =  models.DecimalField(max_digits=10, decimal_places=2, default=0.0)
    tax_amount =  models.DecimalField(max_digits=10, decimal_places=2, default=0.0)
    commission =  models.DecimalField(max_digits=10, decimal_places=2, default=0.0)
    payable_amt =  models.DecimalField(max_digits=10, decimal_places=2, default=0.0)

    class Meta:
        verbose_name = "Payable To Vendor Detail"
        verbose_name_plural = "Payable To Vendor Details"


FIELD_CHOICES= [
    (None, '----------'),
    # ('vp__vendor', 'vp__vendor'),
    # ('vp__product', 'vp__product'),
    ('vp__is_active', 'vp__is_active'),
    ('vp__price_excl_tax', 'vp__price_excl_tax'),
    ('vp__price_incl_tax', 'vp__price_incl_tax'),
    ('vp__discount_percent', 'vp__discount_percent'),
    # ('vp__updated_by', 'vp__updated_by'),
    ('vp__sku', 'vp__sku'),
    ('vp__ranking', 'vp__ranking'),
    # ('vp__objects', 'vp__objects'),
    ('vp__active', 'vp__active'),
    ('vp__vendor_page_rank', 'vp__vendor_page_rank'),
    ('vp__cat_page_rank', 'vp__cat_page_rank'),
    ('vp__brand_page_rank', 'vp__brand_page_rank'),
    ('vp__home_cat_page_rank', 'vp__home_cat_page_rank'),
    ('vp__home_brand_page_rank', 'vp__home_brand_page_rank'),
    ('vp__visible_to_custom_cat', 'vp__visible_to_custom_cat'),

    ('v__title', 'v__title'),
    ('v__description', 'v__description'),
    ('v__slug', 'v__slug'),
    # ('v__logo', 'v__logo'),
    # ('v__state', 'v__state'),
    ('v__year_established', 'v__year_established'),
    ('v__no_of_employees', 'v__no_of_employees'),
    ('v__landing_page_banner', 'v__landing_page_banner'),
    ('v__signature_seal', 'v__signature_seal'),
    ('v__punch_line', 'v__punch_line'),
    ('v__addressline1', 'v__addressline1'),
    ('v__addressline2', 'v__addressline2'),
    ('v__phone_number', 'v__phone_number'),
    # ('v__city', 'v__city'),
    ('v__zipcode', 'v__zipcode'),
    ('v__email', 'v__email'),
    ('v__contact_person', 'v__contact_person'),
    ('v__contact_person_email', 'v__contact_person_email'),
    ('v__contact_person_phone', 'v__contact_person_phone'),
    ('v__exact_business_name', 'v__exact_business_name'),
    ('v__pan_number', 'v__pan_number'),
    ('v__tin', 'v__tin'),
    ('v__tan', 'v__tan'),
    ('v__cst', 'v__cst'),
    ('v__gst_registration_no', 'v__gst_registration_no'),
    ('v__drug_license_number', 'v__drug_license_number'),
    ('v__drug_license_date', 'v__drug_license_date'),
    ('v__bank_account_name', 'v__bank_account_name'),
    ('v__bank_account_no', 'v__bank_account_no'),
    ('v__bank_ifsc_code', 'v__bank_ifsc_code'),
    ('v__do_you_sell_online', 'v__do_you_sell_online'),
    ('v__no_of_outlets', 'v__no_of_outlets'),
    ('v__product_categories_interested_in', 'v__product_categories_interested_in'),
    ('v__website', 'v__website'),
    # ('v__brands', 'v__brands'),

    ('p__title', 'p__title'),
    ('p__description', 'p__description'),
    ('p__slug', 'p__slug'),
    ('p__manufacturer', 'p__manufacturer'),
    ('p__brand', 'p__brand'),
    # ('p__brand_info', 'p__brand_info'),
    ('p__sku', 'p__sku'),
    ('p__is_active', 'p__is_active'),
    ('p__is_bestseller', 'p__is_bestseller'),
    ('p__is_featured', 'p__is_featured'),
    ('p__quantity', 'p__quantity'),
    ('p__detail_description', 'p__detail_description'),
    ('p__meta_keywords', 'p__meta_keywords'),
    ('p__meta_description', 'p__meta_description'),
    # ('p__categories', 'p__categories'),
    # ('p__image', 'p__image'),
    # ('p__image2', 'p__image2'),
    # ('p__image3', 'p__image3'),
    # ('p__image4', 'p__image4'),
    # ('p__image_thumbnail', 'p__image_thumbnail'),
    # ('p__image_thumbnail2', 'p__image_thumbnail2'),
    # ('p__image_thumbnail3', 'p__image_thumbnail3'),
    # ('p__image_thumbnail4', 'p__image_thumbnail4'),
    # ('p__image_caption', 'p__image_caption'),
    ('p__objects', 'p__objects'),
    ('p__active', 'p__active'),
    ('p__weight_in_grams', 'p__weight_in_grams'),
    # ('p__tax_class', 'p__tax_class'),
    # ('p__intra_state_taxes', 'p__intra_state_taxes'),
    # ('p__inter_state_taxes', 'p__inter_state_taxes'),
    ('p__technical_sheet_filepath', 'p__technical_sheet_filepath'),
    ('p__brochure_url', 'p__brochure_url'),
    ('p__directions_for_use_url', 'p__directions_for_use_url'),
    ('p__stock_alert_threshold_qty', 'p__stock_alert_threshold_qty'),
    ('p__is_base_product', 'p__is_base_product'),
    ('p__cod_not_applicable', 'p__cod_not_applicable'),
    ('p__is_a_product_variant', 'p__is_a_product_variant'),
    # ('p__base_product', 'p__base_product'),
    # ('p__hsn_code', 'p__hsn_code'),
    ('p__reward_points', 'p__reward_points'),


    ('cat__name', 'cat__name'),
    ('cat__slug', 'cat__slug'),
    ('cat__description', 'cat__description'),
    # ('cat__is_active', 'cat__is_active'),
    ('cat__meta_keywords', 'cat__meta_keywords'),
    ('cat__meta_description', 'cat__meta_description'),
    # ('cat__parent', 'cat__parent'),
    # ('cat__commission_percent', 'cat__commission_percent'),
    # ('cat__show_in_main_menu', 'cat__show_in_main_menu'),
    # ('cat__menu_order', 'cat__menu_order'),
    # ('cat__show_in_faceted_nav', 'cat__show_in_faceted_nav'),
    # ('cat__image', 'cat__image'),
]



class GmcProduct(models.Model):
    vendor_product = models.ForeignKey(VendorProduct, related_name='+', unique=True, blank=True, on_delete=models.CASCADE ,null=True)
    publish = models.BooleanField(default=False)
    offer_id = models.CharField(max_length=255,unique=True, default=uuid.uuid4,blank=True)
    cust_lbl0 = models.CharField(max_length=255,blank=True, null=True)
    cust_lbl1 = models.CharField(max_length=255,blank=True, null=True)
    cust_lbl2 = models.CharField(max_length=255,blank=True, null=True)
    cust_lbl3 = models.CharField(max_length=255,blank=True, null=True)
    cust_lbl4 = models.CharField(max_length=255,blank=True, null=True)

    cust_lbl0_from_fld = models.CharField(choices=FIELD_CHOICES,max_length=255,blank=True, null=True)
    cust_lbl1_from_fld = models.CharField(choices=FIELD_CHOICES,max_length=255,blank=True, null=True)
    cust_lbl2_from_fld = models.CharField(choices=FIELD_CHOICES,max_length=255,blank=True, null=True)
    cust_lbl3_from_fld = models.CharField(choices=FIELD_CHOICES,max_length=255,blank=True, null=True)
    cust_lbl4_from_fld = models.CharField(choices=FIELD_CHOICES,max_length=255,blank=True, null=True)

    class Meta:
        verbose_name = "Gmc Product"
        verbose_name_plural = "Gmc Products"

    def __str__(self):
        return "%s -- %s" % (self.vendor_product,self.offer_id)

class FreeShippingOrderValue(TimeStampedModel):
    """order value over which shipping will be free at platform level

    if no timeframe is specified
         promotion is in effect for all days
    else:
        only during the timeframe

    active -- prmotion is active or not

    ord val -- if zero then applicable for all ords
                elif > zero: only for ords whose val >= ord val.

    multiple records can be created.

    history needs to be maintained.

    Extends:
        TimeStampedModel

    Variables:
        free_shipping_ordervalue {[type]} -- [description]
        start {[type]} -- [description]
        end {[type]} -- [description]
    """
    free_shipping_ordervalue =  models.DecimalField(max_digits=9, decimal_places=2, default=0, blank=True, null=True)

    # timeframe for running promotions
    start = models.DateTimeField(blank=True,null=True)
    end = models.DateTimeField(blank=True,null=True)

    active = models.BooleanField(default=False)
    history = HistoricalRecords()

    class Meta:
        verbose_name = "Free Shipping Order Value"
        verbose_name_plural = "Free Shipping Order Values"

    def __str__(self):
        return "%s" %(self.free_shipping_ordervalue)

class VenFreeShpOrdVal( TimeStampedModel):
    """ord val over which shp is free at vendor level

    if no timeframe is specified
         promotion is in effect for all days
    else:
        only during the timeframe

    active -- prmotion is active or not

    ord val -- if zero then applicable for all ords
                elif > zero: only for ords whose val >= ord val.

    multiple records can be created.

    history needs to be maintained.

    Extends:
        TimeStampedModel

    Variables:
        vendor {[type]} -- [description]
        start {[type]} -- [description]
        end {[type]} -- [description]
        active {[type]} -- [description]
    """
    vendor = models.ForeignKey(Vendor, related_name='+', on_delete=models.CASCADE)
    start = models.DateTimeField(blank=True,null=True)
    end = models.DateTimeField(blank=True,null=True)
    active = models.BooleanField(default=False)

    ord_val =  models.DecimalField(max_digits=9, decimal_places=2, default=0, blank=True, null=True)
    history = HistoricalRecords()

    class Meta:
        verbose_name = "VenFreeShpOrdVal"
        verbose_name_plural = "VenFreeShpOrdVals"


    def __str__(self):
        return "%s-%s" % (self.vendor,self.ord_val)


class GmcOldProduct(models.Model):
    # vendor_product = models.ForeignKey(VendorProduct, related_name='+', unique=True, on_delete=models.CASCADE blank=True, null=True)
    old_offer_id = models.CharField(max_length=255,unique=True,blank=True)
    old_name = models.CharField(max_length=255, blank=True, null=True)
    title = models.CharField(max_length=255, blank=True, null=True)
    cust_label1 = models.CharField(max_length=255, blank=True, null=True)


    class Meta:
        verbose_name = "Gmc old Product"
        verbose_name_plural = "Gmc old Products"

    def __str__(self):
        return "%s" % (self.old_offer_id)



# platform commission
class VendorOrderComm(TimeStampedModel):
    """
    Description: Model Description
    """
    vendor = models.ForeignKey(Vendor, related_name='+', blank=True, null=True, on_delete=models.CASCADE)
    commission =  models.DecimalField(
        max_digits=10, decimal_places=2, default=0.0)

    class Meta:
        verbose_name = "Vendor Order Commission"
        verbose_name_plural = "Vendor Order Commission"

    def __str__(self):
        return "%s - %s" %(self.vendor, self.commission)



class BackInStkNotify(TimeStampedModel):
    vendor_product = models.ForeignKey(VendorProduct, related_name='+', on_delete=models.CASCADE)
    date = models.DateField()
    cust_email = models.CharField( max_length=255)
    notified = models.BooleanField(default=False)

    class Meta:
        verbose_name = "BackInStkNotify"
        verbose_name_plural = "BackInStkNotifys"

class Package(TitleSlugDescriptionModel, TimeStampedModel):
    """
    Description: Model Description
    """
    DAILY = 'daily'
    WEEKLY = 'weekly'
    CUSTOM_DAY = 'custom_day'
    FORTNIGHTLY = 'fortnightly'
    MONTHLY = 'monthly'
    FREQ_CHOICES = (
        (DAILY, 'Daily'),
        (WEEKLY, 'Weekly'),
        (CUSTOM_DAY, 'Custom weekdays'),
        (FORTNIGHTLY, 'Fortnightly'),
        (MONTHLY, 'Monthly'),
        )

    SU = 'sunday'
    MO = 'monday'
    TU = 'tuesday'
    WE = 'wednesday'
    TH = 'thursday'
    FR = 'friday'
    SA = 'saturday'

    DAY_CHOICES = (
        (SU, 'Sunday'),
        (MO, 'Monday'),
        (TU, 'Tuesday'),
        (WE, 'Wednesday'),
        (TH, 'Thursday'),
        (FR, 'Friday'),
        (SA, 'Saturday'),

        )
    image = models.ImageField(max_length=1024, upload_to=get_pkg_upload_path, blank=True, null=True)
    avail_weekdays = MultiSelectField(choices=DAY_CHOICES, blank=True, null=True)
    avail_frequencies = MultiSelectField(choices=FREQ_CHOICES, blank=True, null=True)
    # avail_frequency = models.CharField(choices=FREQ_CHOICES, max_length=12, blank=True, null=True)
    vendor = models.ForeignKey(Vendor,related_name="+", blank=True, null=True, on_delete=models.CASCADE)
    prod_ids = models.TextField(blank=True,null=True) # comma seperated product ids
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0.0)
    is_active = models.BooleanField(default=True)
    # avail_week_days = models.CharField(max_length=255,blank=True, null=True) #"su, mo, tu, we, th, fr,sa" a string field for weekly or multiple-weekdays
    cancel_del_before = models.IntegerField(default=0,blank=True, null=True)
    
    class Meta:
        verbose_name = "Package"
        verbose_name_plural = "Packages"

    def get_prod_ids(self):
        # convert to list from string and read each value and assign to a list and send
        prod_ids_string = self.prod_ids
        prod_ids_list = list(prod_ids_string.split(",")) 
        return prod_ids_list 

    def get_product_names(self):
        prod_ids_list = self.get_prod_ids()
        products_list = []
        vps = VendorProduct.objects.filter(id__in =  prod_ids_list).select_related('product').select_related('product__brand_info')
        for v in vps:
            products_list.append("%s by %s" %(v.product.title, v.product.brand_info.title))
        return products_list

    def get_product_pids(self):
        prod_ids_list = self.get_prod_ids()
        products_list = []
        vps = VendorProduct.objects.filter(id__in =  prod_ids_list).select_related('product').select_related('product__brand_info')
        for v in vps:
            products_list.append(v.product.prod_id)
        return products_list

    def get_product_name_pids(self):
        prod_ids_list = self.get_prod_ids()
        products_list = []
        vps = VendorProduct.objects.filter(id__in =  prod_ids_list).select_related('product').select_related('product__brand_info')
        for v in vps:
            products_list.append("%s  %s" %(v.product.prod_id, v.product.title))
        return products_list

    def get_products_qs(self):
        prod_ids_list = self.get_prod_ids()
        vps = VendorProduct.objects.filter(id__in =  prod_ids_list).select_related('product').select_related('product__brand_info')
        
        return vps

    def __str__(self):
        return self.title

    def get_pkg_product(self, p_id):
        vp = VendorProduct.objects.get(id=p_id)
        return vp

    def get_price_excl_tax_pkg(self, p_id):
        vp = self.get_pkg_product(p_id)
        vp.set_tax_classes( vp.product.intra_state_taxes.all())

        return vp.get_price_excl_tax()

    def get_discount_percent_pkg(self, p_id):
        if self.discount_percent > 0:
            return self.discount_percent
        else:
            vp = self.get_pkg_product(p_id)
            return vp.get_discount_percent()

    def get_discounted_price_pkg(self, p_id):

        vp = self.get_pkg_product(p_id)
        vp.set_tax_classes( vp.product.intra_state_taxes.all())
        if self.discount_percent > 0:
            price = vp.price_incl_tax
            disc_price = round_decimal(
                price - (price * self.discount_percent / decimal.Decimal(100))
            )
            # print(disc_price,"disc_price", price)
            return  disc_price
        else:
            return vp.get_discounted_price_excl_tax()

    def get_tax_amount_pkg(self, p_id, qty):
        vp = self.get_pkg_product(p_id)
        vp.set_tax_classes( vp.product.intra_state_taxes.all())
        return vp.get_tax_amount(qty)

    def get_item_total_pkg(self, p_id, qty):
        vp = self.get_pkg_product(p_id)
        price = vp.get_price()
        return round_decimal(qty * price)

    def get_total_weight_in_grams_pkg(self, p_id, qty):
        vp = self.get_pkg_product(p_id)
        return round_decimal(vp.product.weight_in_grams * qty)

    def get_universal_product_sku_pkg(self, p_id):
        vp = self.get_pkg_product(p_id)
        return vp.product.get_universal_product_sku()

    def get_vendor_sku_pkg(self, p_id):
        vp = self.get_pkg_product(p_id)
        return vp.get_vendor_sku()

    def get_hsn_code_pkg(self, p_id):
        vp = self.get_pkg_product(p_id)
        return vp.product.get_hsn_code()

    def get_hsn_code_title_pkg(self, p_id):
        vp = self.get_pkg_product(p_id)
        if vp.product.hsn_code:
            return vp.product.hsn_code.title
        return None

    def get_tax_amount_split_pkg(self, p_id, qty):
        vp = self.get_pkg_product(p_id)
        vp.set_tax_classes( vp.product.intra_state_taxes.all())
        return vp.get_tax_split(qty)


    def get_discounted_price_pkg_item(self, p_id, qty):
        disc_price = self.get_discounted_price_pkg(p_id)
        return disc_price * qty


    def get_products_prices(self):
        products_qs = self.get_products_qs()
        product_dict = []
        discount_percent = self.discount_percent
        for product in products_qs:
            disc_price = self.get_discounted_price_pkg_item(product.id, 1)
            # product_dict[product.id]={'title': product.product.title,  'price':product.get_price(), 'disc_price':disc_price}
            if product.product.image:
                product_dict.append({'title': product.product.title,'brand': product.product.brand, 'image' : product.product.image.url, 'price':product.get_price(), 'disc_price':disc_price})
            else:
                product_dict.append({'title': product.product.title,'brand': product.product.brand, 'image': None,'price':product.get_price(), 'disc_price':disc_price})

        return product_dict

    def get_products_prices_object(self):

        products_qs = self.get_products_qs()
        product_dict = []
        discount_percent = self.discount_percent
        for product in products_qs:
            prod_obj = ObjDict()
            disc_price = self.get_discounted_price_pkg_item(product.id, 1)
            # product_dict[product.id]={'title': product.product.title,  'price':product.get_price(), 'disc_price':disc_price}

            prod_obj.title =  product.product.title
            prod_obj.brand =  product.product.brand
            prod_obj.image = product.product.image.url if product.product.image else None
            prod_obj.price = product.get_price()
            prod_obj.disc_price = disc_price
            product_dict.append(prod_obj)

        return product_dict

    def get_package_total_price(self):
        products_price = decimal.Decimal(0)
        products_data_list = self.get_products_prices()
        for prod in products_data_list:
            products_price += prod.get("price")
        return products_price

    def get_package_disc_price(self):
        products_price = decimal.Decimal(0)
        products_data_list = self.get_products_prices()
        for prod in products_data_list:
            products_price += prod.get("disc_price")
        return products_price

    
    def get_product(self):
        prod_ids_list = self.get_prod_ids()
        # products_list = []
        vps = VendorProduct.objects.filter(id__in =  prod_ids_list)

        return vps



   


from accounts.models import UserAddress
from checkout.models import DelChoice,ServiceCode,DelSlot
class Subscription(TimeStampedModel):
    """
    Description: Model Description
    subscription can be deactivated if notified before 24 hours.
    based on user get all his subscribed items and its frquency.
    can delete each record

    save this model only if he opted for subscribe
   
    """
    NET_BANKING_PAYMENT = 'net_banking'
    CREDIT_DEBIT_CARD_PAYMENT = 'credit_or_debit_card'
    CASH_ON_DELIVERY = 'cod'
    STORE_CREDIT = 'store_credit'
    PAYTM_WALLET = 'paytm_wallet'
    PAYPAL_CHECKOUT = 'paypal_checkout'
    PAYPAL_CREDIT_DEBIT_CARD = 'paypal_debit_or_credit'


    PAYMENT_METHODS = (
        (STORE_CREDIT, 'Customer Credit'),
        (NET_BANKING_PAYMENT, 'Net Banking'),
        (CREDIT_DEBIT_CARD_PAYMENT, 'Credit / Debit Card'),
        (CASH_ON_DELIVERY, 'Cash on Delivery'),
        (PAYPAL_CHECKOUT, 'Paypal Checkout'),
        (PAYPAL_CREDIT_DEBIT_CARD, 'Paypal Credit / Debit Card'), )
    
    DAILY = 'daily'
    WEEKLY = 'weekly'
    CUSTOM_DAY = 'custom_day'
    FORTNIGHTLY = 'fortnightly'
    MONTHLY = 'monthly'
    FREQ_CHOICES = (
        (DAILY, 'Daily'),
        (WEEKLY, 'Weekly'),
        (CUSTOM_DAY, 'Custom weekdays'),
        (FORTNIGHTLY, 'Fortnightly'),
        (MONTHLY, 'Monthly'),
        )
    SU = 'sunday'
    MO = 'monday'
    TU = 'tuesday'
    WE = 'wednesday'
    TH = 'thursday'
    FR = 'friday'
    SA = 'saturday'

    DAY_CHOICES = (
        (SU, 'Sunday'),
        (MO, 'Monday'),
        (TU, 'Tuesday'),
        (WE, 'Wednesday'),
        (TH, 'Thursday'),
        (FR, 'Friday'),
        (SA, 'Saturday'),

        )
    
    user = models.ForeignKey(User,related_name='+', on_delete=models.CASCADE, blank=True,null=True)
    package =  models.ForeignKey(Package, related_name='subscribed_packages',on_delete=models.CASCADE, blank=True, null=True)
    quantity = models.IntegerField(default=0,blank=True, null=True)
    active = models.BooleanField(default=False)#-- present in subscription list or not skip for next

    frequency = models.CharField(choices=FREQ_CHOICES, max_length=12)
    on_date = models.DateField(blank=True, null=True)
    weekdays = MultiSelectField(choices=DAY_CHOICES, blank=True, null=True)


    time_st = models.TimeField(blank=True, null=True)
    time_end = models.TimeField(blank=True, null=True)
    
    shipping_address = models.ForeignKey(UserAddress,related_name='+', on_delete=models.CASCADE, blank=True,null=True)
    billing_address = models.ForeignKey(UserAddress,related_name='+', on_delete=models.CASCADE, blank=True,null=True)
    skip_up_del = models.IntegerField(default=0,blank=True, null=True)
    skip_dates = models.TextField(blank=True,null=True) # comma seperated dates "01-01-21, 02-01-21, 05-01-21"

    payment_method = models.CharField(choices=PAYMENT_METHODS, max_length=50, blank=True, null=True)
    del_choice = models.ForeignKey(DelChoice,related_name='+', blank=True, null=True, on_delete=models.SET_NULL)
    svc_code = models.ForeignKey(ServiceCode,related_name='+', blank=True, null=True, on_delete=models.SET_NULL)
    del_slot = models.ForeignKey(DelSlot, related_name='+', on_delete=models.CASCADE, blank=True, null=True)

    def get_weekdays(self):
        
        return self.weekdays

    def get_weekdays_names(self):
        # convert to list from string and read each value and assign to a list and send
        weekday_dict = {
        'su':"Sunday",
        'mo':"Monday",
        'tu':"Tuesday",
        'we':"Wednesday",
        'th':"Thursday",
        'fr':"Friday",
        'sa':"Saturday",

        }
        weekdays_list = self.get_weekdays()
        weekdays_names_list = []
        if weekdays_list:
            for week_day in weekdays_list:
                weekdays_names_list.append(weekday_dict.get(week_day))
        return weekdays_names_list 

    class Meta:
        verbose_name = "Subscription"
        verbose_name_plural = "Subscriptions"
    
