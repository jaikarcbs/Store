from django.db import models
from catalog.models import StateProvince
from django_extensions.db.models import TimeStampedModel, TitleDescriptionModel
from catalog.models import Category, Brand


def get_upload_path(instance, filename):
    return "product/images/%s" % (filename)


class CompanyProfile(TimeStampedModel, TitleDescriptionModel):

    """
    company details to show in home page
    should have only one companyprofile record
    """

    # contact details
    email = models.EmailField(max_length=50, )
    phone_1 = models.CharField(max_length=20)
    phone_2 = models.CharField(max_length=20, blank=True, null=True)
    phone_3 = models.CharField(max_length=20, blank=True, null=True)
    fax = models.CharField(max_length=20, blank=True, null=True)
    vat_number = models.CharField(max_length=50, blank=True, null=True)

    # address info
    address_1 = models.CharField(max_length=50, )
    address_2 = models.CharField(max_length=50, blank=True, null=True)
    city = models.CharField(max_length=50, )
    state = models.ForeignKey(
        StateProvince, related_name='+', max_length=3, to_field="iso_code", blank=True, null=True, on_delete=models.PROTECT)
    country = models.CharField(max_length=50, )
    zip = models.CharField(max_length=10, )

    # about us
    about_us = models.CharField(max_length=1024, blank=True, null=True)

    facebook_url = models.URLField(blank=True, null=True)
    twitter_url = models.URLField(blank=True, null=True)
    linkedin_url = models.URLField(blank=True, null=True)
    instagram_url = models.URLField(blank=True, null=True)
    pinterest_url = models.URLField(blank=True, null=True)

    time_interval_in_secs = models.IntegerField(default=10)

    hide_mainmenu_banner = models.BooleanField(default=False)

    meta_keywords = models.CharField("Meta Keywords", max_length=1024,
                                     help_text='Comma-delimited set of SEO keywords for keywords meta tag', blank=True, null=True)
    meta_description = models.CharField("Meta Description", max_length=1024,
                                        help_text='Content for description meta tag', blank=True, null=True)
    seo_description_content = models.TextField(max_length=10240, blank=True, null=True)
    logo = models.FileField(max_length=1024, upload_to=get_upload_path, blank=True, null=True)
    site_url = models.URLField(blank=True, null=True)
    support_email = models.EmailField(max_length=50,blank=True, null=True)

    class Meta:
        verbose_name = "CompanyProfile"
        verbose_name_plural = "CompanyProfiles"

    def __str__(self):
        return self.title


class JumbotronImage(models.Model):
    # TODO: Define fields here

    image = models.ImageField(upload_to='company/jumbotronimage')
    companyprofile = models.ForeignKey(CompanyProfile, on_delete=models.CASCADE)

    class Meta:
        verbose_name = "JumbotronImage"
        verbose_name_plural = "JumbotronImages"

    def __str__(self):
        return str(self.id)


class Quote(models.Model):
    companyprofile = models.ForeignKey(CompanyProfile, blank=True, null=True, on_delete=models.CASCADE)

    quote_text = models.CharField(max_length=255)
    author = models.CharField(max_length=50, blank=True)
    source_title = models.CharField(max_length=50, blank=True)

    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Quote"
        verbose_name_plural = "Quotes"

    def __str__(self):
        return self.quote_text


# SeoCategory
class SeoCategory(models.Model):
    class Meta:
        verbose_name = 'SeoCategory'
        verbose_name_plural = 'SeoCategorys'

    # title
    title = models.CharField(max_length=100)
    # is_active
    is_active = models.BooleanField(default=False)

    def __str__(self):
        return self.title

# SeoCategoryItem


class SeoCategoryItem(models.Model):
    class Meta:
        verbose_name = 'SeoCategoryItem'
        verbose_name_plural = 'SeoCategoryItems'

    # seo_category
    seo_category = models.ForeignKey(SeoCategory, related_name='+', on_delete=models.CASCADE)

    category_item_type = models.CharField(max_length=20, choices=(('category', 'category'), ('brand', 'brand')),
                                          blank=True, null=True)
    # item
    item = models.CharField(max_length=100)

    brand = models.ForeignKey(Brand, related_name='+', blank=True, null=True, on_delete=models.CASCADE)

    category = models.ForeignKey(Category, related_name='+', blank=True, null=True, on_delete=models.CASCADE)

    def __str__(self):
        return self.item
