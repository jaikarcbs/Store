from __future__ import unicode_literals

from django.db import models
from catalog.models import Vendor
from model_utils.models import TimeFramedModel
from django.contrib.auth.models import User
from django.utils import timezone

from catalog.models import Category, Product

# Create your models here.

DISCOUNT_TYPES = (
    ('percentage', 'Percentage',),
    ('amount', 'Amount',),
    # ('','',),
    # ('','',),
    # ('','',),
    # ('','',),
)


class Coupon(TimeFramedModel):
    coupon_code = models.CharField(max_length=255, unique=True)
    description = models.CharField(max_length=255, blank=True, null=True)
    min_order_amount = models.DecimalField(max_digits=9, decimal_places=2, default=0.0)

    number_of_usages = models.PositiveSmallIntegerField(default=0)
    number_of_usages_per_customer = models.PositiveSmallIntegerField(default=0)
    discount_type = models.CharField(choices=DISCOUNT_TYPES, max_length=20, blank=True, null=True, default='percentage')
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0.0)
    discount_amount = models.DecimalField(max_digits=9, decimal_places=2, default=0)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True, null=True)

    applicable_vendors = models.ManyToManyField(Vendor)

    categories = models.ManyToManyField(Category, related_name='+', blank=True)
    products = models.ManyToManyField(Product, related_name='+', blank=True)

    class Meta:
        verbose_name = "Coupon"
        verbose_name_plural = "Coupons"

    def __str__(self):
        return self.coupon_code

    @property
    def is_redeemed(self):
        """ Returns true is a coupon is redeemed (completely for all users) otherwise returns false. """
        return self.users.all().count() >= self.number_of_usages

    def is_customer_redeemed(self, user):
        """ Returns true is a coupon is redeemed (completely per customer usage) otherwise returns false. """
        # print "worked %s", self.number_of_usages_per_customer
        # print self.users.all().filter(user=user).count()
        return self.users.filter(user=user).count() >= self.number_of_usages_per_customer

    def campaign_not_started(self):
        return self.start is not None and self.start > timezone.now()

    def expired(self):
        return self.end is not None and self.end < timezone.now()

    def applicable_to_vendor(self, vendor_id):
        for vendor in self.applicable_vendors.all():
            if str(vendor.id) == str(vendor_id):
                return True

        return False

    def applicable_to_categories_products(self, vendor_cart_items):

        applicable_products = self.products.all()
        applicable_categories = self.categories.all()

        if (not applicable_products) and (not applicable_categories):
            return True

        if applicable_products:

            if any([cart_item.get_product().id == product.id for cart_item in vendor_cart_items for product in applicable_products]):
                return True

            # for cart_item in vendor_cart_items:
            #     for product in applicable_products:
            #         if cart_item.get_product().id == product.id:
            #             return True

        categories = None

        if applicable_categories:
            for cart_item in vendor_cart_items:
                categories = cart_item.get_product_categories()
                for prod_cat in categories:
                    for applicable_cat in applicable_categories:
                        if prod_cat.id == applicable_cat.id:
                            return True

        return False


class CouponUser(models.Model):
    coupon = models.ForeignKey(Coupon, related_name='users', on_delete=models.CASCADE)
    redeemed_on = models.DateTimeField()
    user = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True, null=True)

    order_id = models.IntegerField(default=0)

    class Meta:
        verbose_name = "CouponUser"
        verbose_name_plural = "CouponUsers"

    def __str__(self):
        return "%s" % self.id
