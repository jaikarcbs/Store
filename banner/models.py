from django.db import models
from model_utils.models import TimeFramedModel
from catalog.models import Vendor, Category, Brand

BANNER_TYPES = (
    ('link_to_category_catalog', 'Link To Category Catalog',),
    ('link_to_brand_catalog', 'Link To Brand Catalog',),
    # ('link_to_product', 'Link To Product',),
    # ('other', 'Other',),
    # ('','',),

)

# Create your models here.


class Banner(TimeFramedModel):
    title = models.CharField(max_length=50)
    time_interval_in_secs = models.IntegerField(default=10)
    show_in_app_only = models.BooleanField(default=False)

    # needs to be moved to banner item
    banner_type = models.CharField(choices=BANNER_TYPES, max_length=50, blank=True, null=True)

    category = models.ForeignKey(Category, related_name='+', blank=True, null=True, on_delete=models.CASCADE)
    brand = models.ForeignKey(Brand, related_name='+', blank=True, null=True, on_delete=models.CASCADE)
    vendor = models.ForeignKey(Vendor, related_name='+', blank=True, null=True, on_delete=models.CASCADE)

    class Meta:
        verbose_name = "Banner"
        verbose_name_plural = "Banners"

    def __str__(self):
        return "%s" % (self.id)


class BannerItem(models.Model):

    banner = models.ForeignKey(Banner, related_name='banner_items', on_delete=models.CASCADE)
    image = models.ImageField(upload_to='banner')
    link = models.URLField()

    # needs to be removed
    api_link = models.URLField(blank=True, null=True)

    class Meta:
        verbose_name = "BannerItem"
        verbose_name_plural = "BannerItems"

    def __str__(self):
        return "%s" % (self.id)


class VendorBanner(TimeFramedModel):
    title = models.CharField(max_length=50)
    vendor = models.ForeignKey(Vendor, related_name='vendor_banners', on_delete=models.CASCADE)
    time_interval_in_secs = models.IntegerField(default=10)

    show_in_app_only = models.BooleanField(default=False)

    banner_type = models.CharField(choices=BANNER_TYPES, max_length=50, blank=True, null=True)

    category = models.ForeignKey(Category, related_name='+', blank=True, null=True, on_delete=models.CASCADE)
    brand = models.ForeignKey(Brand, related_name='+', blank=True, null=True, on_delete=models.CASCADE)
    vendor = models.ForeignKey(Vendor, related_name='+', blank=True, null=True, on_delete=models.CASCADE)

    class Meta:
        verbose_name = "VendorBanner"
        verbose_name_plural = "VendorBanners"

    def __str__(self):
        return "%s" % (self.id)


class VendorBannerItem(models.Model):

    banner = models.ForeignKey(VendorBanner, related_name='banner_items', on_delete=models.CASCADE)
    image = models.ImageField(upload_to='vendor/banner')
    link = models.URLField()

    api_link = models.URLField(blank=True, null=True)

    class Meta:
        verbose_name = "VendorBannerItem"
        verbose_name_plural = "VendorBannerItems"

    def __str__(self):
        return "%s" % (self.id)

# setup banners for a category


class CategoryBanner(TimeFramedModel):
    title = models.CharField(max_length=50)
    time_interval_in_secs = models.IntegerField(default=10)
    show_in_app_only = models.BooleanField(default=False)

    category = models.ForeignKey(Category, related_name='+', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "CategoryBanner"
        verbose_name_plural = "CategoryBanners"

    def __str__(self):
        return "%s" % (self.id)


class CategoryBannerItem(models.Model):

    banner = models.ForeignKey(CategoryBanner, related_name='banner_items', on_delete=models.CASCADE)
    image = models.ImageField(upload_to='category_banner')
    link = models.URLField()

    class Meta:
        verbose_name = "CategoryBannerItem"
        verbose_name_plural = "CategoryBannerItems"

    def __str__(self):
        return "%s" % (self.id)


# setup banners for a brand
class BrandBanner(TimeFramedModel):
    title = models.CharField(max_length=50)
    time_interval_in_secs = models.IntegerField(default=10)
    show_in_app_only = models.BooleanField(default=False)

    brand = models.ForeignKey(Brand, related_name='+', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "BrandBanner"
        verbose_name_plural = "BrandBanners"

    def __str__(self):
        return "%s" % (self.id)


class BrandBannerItem(models.Model):

    banner = models.ForeignKey(BrandBanner, related_name='banner_items', on_delete=models.CASCADE)
    image = models.ImageField(upload_to='brand_banner')
    link = models.URLField()

    class Meta:
        verbose_name = "BrandBannerItem"
        verbose_name_plural = "BrandBannerItems"

    def __str__(self):
        return "%s" % (self.id)


# setup banners for a category for a specific vendor
class VendorCategoryBanner(TimeFramedModel):
    title = models.CharField(max_length=50)
    time_interval_in_secs = models.IntegerField(default=10)
    show_in_app_only = models.BooleanField(default=False)

    category = models.ForeignKey(Category, related_name='+', on_delete=models.CASCADE)
    vendor = models.ForeignKey(Vendor, related_name='+', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "VendorCategoryBanner"
        verbose_name_plural = "VendorCategoryBanners"

    def __str__(self):
        return "%s" % (self.id)


class VendorCategoryBannerItem(models.Model):

    banner = models.ForeignKey(VendorCategoryBanner, related_name='banner_items', on_delete=models.CASCADE)
    image = models.ImageField(upload_to='vendor_category_banner')
    link = models.URLField()

    class Meta:
        verbose_name = "VendorCategoryBannerItem"
        verbose_name_plural = "VendorCategoryBannerItems"

    def __str__(self):
        return "%s" % (self.id)


# setup banners for a brand for a specific vendor
class VendorBrandBanner(TimeFramedModel):
    title = models.CharField(max_length=50)
    time_interval_in_secs = models.IntegerField(default=10)
    show_in_app_only = models.BooleanField(default=False)

    brand = models.ForeignKey(Brand, related_name='+', on_delete=models.CASCADE)
    vendor = models.ForeignKey(Vendor, related_name='+', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "VendorBrandBanner"
        verbose_name_plural = "VendorBrandBanners"

    def __str__(self):
        return "%s" % (self.id)


class VendorBrandBannerItem(models.Model):

    banner = models.ForeignKey(VendorBrandBanner, related_name='banner_items', on_delete=models.CASCADE)
    image = models.ImageField(upload_to='vendor_brand_banner')
    link = models.URLField()

    class Meta:
        verbose_name = "VendorBrandBannerItem"
        verbose_name_plural = "VendorBrandBannerItems"

    def __str__(self):
        return "%s" % (self.id)
