from django.db import models
from model_utils.models import TimeFramedModel
# Create your models here.
from django_extensions.db.models import TitleSlugDescriptionModel
from catalog.models import VendorProduct, Vendor


class FreeShippingStrategy(models.Model):
    # TODO: Define fields here
    BASED_ON_CHOICES = ((1, 'Based on Product'), (2, 'Based on Order Total'),)

    based_on = models.PositiveSmallIntegerField(choices=BASED_ON_CHOICES)

    vendor_product = models.ForeignKey(VendorProduct, blank=True, null=True)
    min_order_total = models.DecimalField(
        max_digits=9, decimal_places=2, blank=True, null=True)

    vendor = models.ForeignKey(Vendor)

    class Meta:
        verbose_name = "FreeShippingStrategy"
        verbose_name_plural = "FreeShippingStrategys"

    def __str__(self):
        return "%s" % (self.id)


class BuySomeGetSomeFreeStrategy(models.Model):
    # TODO: Define fields here

    BASED_ON_CHOICES = (
        (1, 'Based on Same Product'), (2, 'Based on Different Product'),)

    based_on = models.PositiveSmallIntegerField(choices=BASED_ON_CHOICES)

    vendor = models.ForeignKey(Vendor)
    min_purchase_qty = models.PositiveSmallIntegerField()
    free_qty = models.PositiveSmallIntegerField()
    vendor_product = models.ForeignKey(VendorProduct, related_name='+')

    free_vendor_product = models.ForeignKey(
        VendorProduct, blank=True, null=True, related_name='+')

    class Meta:
        verbose_name = "BuySomeGetSomeFreeStrategy"
        verbose_name_plural = "BuySomeGetSomeFreeStrategys"

    def __str__(self):
        return "%s" % (self.id)


class DiscountStrategy(models.Model):
    # TODO: Define fields here

    BASED_ON_CHOICES = ((1, 'Discount on Product'),
                        (2, 'Discount on different Product'), (3, 'Discount on order total'),)

    based_on = models.PositiveSmallIntegerField(choices=BASED_ON_CHOICES)

    vendor = models.ForeignKey(Vendor)
    vendor_product = models.ForeignKey(
        VendorProduct, blank=True, null=True, related_name='+')
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2)

    discounted_vendor_product = models.ForeignKey(
        VendorProduct, blank=True, null=True, related_name='+')
    min_order_total = models.DecimalField(
        max_digits=9, decimal_places=2, blank=True, null=True)

    def clean_discount_percent(self):
        data = self.cleaned_data['discount_percent']
        if data > decimal.Decimal(100.00):
            raise forms.ValidationError("Percentage field cant exceed 100%.")
        return data

    class Meta:
        verbose_name = "DiscountStrategy"
        verbose_name_plural = "DiscountStrategys"

    def __str__(self):
        return "%s" % (self.id)


class ProductBundleStrategy(models.Model):
    # TODO: Define fields here

    title = models.CharField(max_length=50)
    vendor = models.ForeignKey(Vendor)

    class Meta:
        verbose_name = "ProductBundleStrategy"
        verbose_name_plural = "ProductBundleStrategys"

    def __str__(self):
        return "%s" % (self.id)


class BundleItem(models.Model):
    # TODO: Define fields here
    vendor = models.ForeignKey(Vendor)
    vendor_product = models.ForeignKey(VendorProduct)

    bundle_price = models.DecimalField(max_digits=5, decimal_places=2)

    class Meta:
        verbose_name = "BundleItem"
        verbose_name_plural = "BundleItems"

    def __str__(self):
        return "%s" % (self.id)


class Promotion(TimeFramedModel, TitleSlugDescriptionModel):
    # TODO: Define fields here

    FREE_SHIPPING = 1
    BUY_1_PLUS_GET_1_PLUS_FREE = 2
    DISCOUNT = 3
    PRODUCT_BUNDLING = 4

    STRATEGY_CHOICES = ((FREE_SHIPPING, 'Free Shipping'), (BUY_1_PLUS_GET_1_PLUS_FREE,
                                                           'Buy 1+ Get 1+ Free'), (DISCOUNT, 'Discount'), (PRODUCT_BUNDLING, 'Product Bundling'),)

    strategy = models.PositiveSmallIntegerField(choices=STRATEGY_CHOICES)

    free_shipping_strategy = models.ForeignKey(
        FreeShippingStrategy, blank=True, null=True)
    buy_some_get_some_free_strategy = models.ForeignKey(
        BuySomeGetSomeFreeStrategy, blank=True, null=True)
    discount_strategy = models.ForeignKey(
        DiscountStrategy, blank=True, null=True)
    product_bundle_strategy = models.ForeignKey(
        ProductBundleStrategy, blank=True, null=True)

    class Meta:
        verbose_name = "Promotion"
        verbose_name_plural = "Promotions"

    def __str__(self):
        return "%s" % (self.id)
