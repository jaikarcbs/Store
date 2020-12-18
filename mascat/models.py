import decimal
import os
import uuid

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
from myecommshop.settings import SITE_URL, PRODUCT_UNIQUE
from myutils.decimal_utils import round_decimal
from io import StringIO
from catalog.models import Vendor

def get_picture_upload_path(instance, filename):
    return "product/images/pictures/%s" % (filename)


def get_upload_path(instance, filename):
    return "product/images/%s" % (filename)


def get_thumbnail_upload_path(instance, filename):
    return "product/thumbnails/%s" % (filename)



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


class ActiveCategoryManager(models.Manager):

    def get_query_set(self):
        return super(ActiveCategoryManager, self).get_query_set().filter(is_active=True)


class Category(MPTTModel, TimeStampedModel):
    """ model class containing information about a category in the product catalog """
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, help_text='Unique value for product page URL, created automatically from name.')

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
    image_slug = models.CharField(max_length=200, blank=True, null=True)

    class MPTTMeta:
        order_insertion_by = ['name']

    # def save(self, *args, **kwargs):
    #     self.slug = slugify(self.title)

    #     super(HsnCode, self).save(*args, **kwargs)


    class Meta:
        # db_table = 'categories'
        ordering = ['tree_id', 'lft']
        verbose_name_plural = 'Categories'
        # unique_together = (("vendor", "slug"),)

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


class AttributeOption(TimeStampedModel, TitleSlugDescriptionModel):
    show_in_filter = models.BooleanField(default=True)
    show_in_right_nav = models.BooleanField(default=False)

    sort_order = models.PositiveSmallIntegerField(default=0)

    def __str__(self):
        return self.title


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


class Brand(TitleSlugDescriptionModel, TimeStampedModel):
    categories = TreeManyToManyField(Category)

    # categories = TreeManyToManyField(Category, through='BrandCategory')
    image = models.ImageField(upload_to="brand/images/", max_length=1024, blank=True, null=True)
    is_top_brand = models.BooleanField(default=False)
    image_slug = models.CharField(max_length=200, blank=True, null=True)

    class Meta:
        verbose_name = "Brand"
        verbose_name_plural = "Brands"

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
    slug = AutoSlugField(populate_from='title', max_length=255)
    manufacturer = models.CharField(max_length=50, blank=True, null=True)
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

    bar_code = models.CharField(max_length=50, blank=True, null=True)
    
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
        # db_table = 'products'
        ordering = ['-created']
        # unique_together = (('vendor','slug'),)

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

        if PRODUCT_UNIQUE == "PROD_ID":
            # print(self.id)
            slug_str = "%s %s" %(self.title, self.id)

            self.slug = slugify(force_text(slug_str))
        # print "save called"
        # Force an UPDATE SQL query if we're editing the image to avoid
        # integrity exception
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
        # db_table = "products_categories"

class ProductAttribute(models.Model):
    product = models.ForeignKey(Product, related_name='attributes', on_delete=models.CASCADE)
    attribute = models.ForeignKey(AttributeOption, related_name='+', on_delete=models.CASCADE)

    value = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return self.attribute.title

class ProductVariationAttribute(models.Model):
    """ attributes on which product is varying
    """
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    attribute = models.ForeignKey(AttributeOption, on_delete=models.CASCADE)

    class Meta:
        verbose_name = "ProductVariationAttribute"
        verbose_name_plural = "ProductVariationAttributes"

    def __str__(self):
        return self.product.title


