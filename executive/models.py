import datetime
import hashlib
import random
import string

from catalog.models import (Brand, Category, City, Product, StateProvince,
                            VendorProduct)
from checkout.models import Order, OrderItem
from django.contrib.auth.models import User
from django.db import models
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.utils import timezone
from django_extensions.db.models import TimeStampedModel, TitleDescriptionModel
from model_utils.models import TimeFramedModel
from myutils.utils import unique_id_generator


class Executive(TimeStampedModel):
    activation_key = models.CharField(max_length=40, blank=True, null=True)
    key_expires = models.DateTimeField(default=timezone.now, blank=True, null=True)

    unique_code = models.CharField(max_length=32, blank=True, null=True)

    email = models.EmailField(max_length=255, blank=True, null=True)
    phone = models.CharField(max_length=20)
    alternate_phone = models.CharField(max_length=20, blank=True, null=True)

    area_of_operation = models.ForeignKey(City, blank=True, null=True, related_name='+', on_delete=models.PROTECT)

    # bank details
    bank_name = models.CharField(max_length=255, blank=True, null=True)
    account_holder_name = models.CharField(max_length=100, blank=True, null=True)
    account_no = models.CharField(max_length=64, blank=True, null=True)
    ifsc_code = models.CharField(max_length=32, blank=True, null=True)
    bank_branch = models.CharField(max_length=100, blank=True, null=True)

    # address information
    name = models.CharField(max_length=100, blank=True, null=True)
    address_1 = models.CharField(max_length=255, blank=True, null=True)
    address_2 = models.CharField(max_length=255, blank=True, null=True)
    city_name = models.CharField(max_length=100, blank=True, null=True)
    city = models.ForeignKey(City, blank=True, null=True, related_name='+', on_delete=models.PROTECT)
    state = models.ForeignKey(StateProvince, related_name='+', max_length=3, to_field="iso_code", blank=True, null=True, on_delete=models.PROTECT)
    country = models.CharField(max_length=50, blank=True, null=True)
    zip = models.CharField(max_length=10, blank=True, null=True)

    # executive employment details
    is_employee = models.NullBooleanField(default=True)
    company_name = models.CharField(max_length=255, blank=True, null=True)

    user = models.OneToOneField(User, on_delete=models.CASCADE)

    nth_executive_in_city = models.PositiveSmallIntegerField(default=0)

    def __str__(self):
        return '%s' % self.user.username


def pre_save_create_executive_profile(sender, instance, *args, **kwargs):
    email = instance.email

    salt = hashlib.sha1(str(random.random()).encode('utf-8')).hexdigest()[:5]
    activation_key = hashlib.sha1(str(salt + email).encode('utf-8')).hexdigest()
    key_expires = datetime.datetime.today() + datetime.timedelta(30)

    instance.activation_key = activation_key
    instance.key_expires = key_expires

    if not instance.unique_code:
        instance.unique_code = unique_id_generator(instance, 'unique_code', size=8,
                                                   chars=string.ascii_uppercase + string.digits)


pre_save.connect(pre_save_create_executive_profile, sender=Executive)


class ExecutiveCustomer(TimeStampedModel):
    executive = models.ForeignKey(Executive, on_delete=models.CASCADE)
    customer = models.ForeignKey(User, related_name="executive_customers", on_delete=models.CASCADE)
    is_linked = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = "ExecutiveCustomers"

    def __str__(self):
        return "%s - %s" % (self.executive, self.customer)


class Payment(TimeStampedModel):
    executive = models.ForeignKey(Executive, on_delete=models.CASCADE)
    amount = models.FloatField(default=0.0)
    account_name = models.CharField(max_length=100, blank=True, null=True)
    account_no = models.CharField(max_length=64, blank=True, null=True)
    account_ifsc_code = models.CharField(max_length=32, blank=True, null=True)
    account_bank_name = models.CharField(max_length=255, blank=True, null=True)
    account_branch = models.CharField(max_length=100, blank=True, null=True)
    transaction_ref_no = models.CharField(max_length=128)
    executive_confirmed = models.BooleanField(default=False)
    payment_by = models.ForeignKey(User, blank=True, null=True, on_delete=models.CASCADE)

    class Meta:
        verbose_name_plural = "Payments"

    def __str__(self):
        return "%s" % self.transaction_ref_no


class CommissionSlab(TitleDescriptionModel, TimeFramedModel, TimeStampedModel):
    PERCENTAGE = 'percentage'
    AMOUNT = 'amount'
    PERCENTAGE_WITH_LIMIT_AMOUNT = 'percentage_amount'

    COMMISSION_TYPES = (
        (PERCENTAGE, 'Percentage'),
        (AMOUNT, 'Amount'),
        (PERCENTAGE_WITH_LIMIT_AMOUNT, 'Percentage With Limit Amount')
    )

    PRODUCT = 'product'  # Priority 1st
    BRAND = 'brand'  # Priority 2nd
    CATEGORY = 'category'  # Priority 3rd
    TOTAL_VALUE = 'total_value'  # Priority add on for all if this exist

    COMMISSION_APPLY_TYPES = (
        (PRODUCT, 'Product'),

        (BRAND, 'Brand'),
        (CATEGORY, 'Category'),
        (TOTAL_VALUE, 'Total Value'),
    )

    commission_type = models.CharField(max_length=80, choices=COMMISSION_TYPES, default=PERCENTAGE)
    commission_apply_for = models.CharField(max_length=80, choices=COMMISSION_APPLY_TYPES, default=TOTAL_VALUE)
    percent = models.DecimalField(default=0.0, max_digits=9, decimal_places=2, blank=True, null=True)
    max_amount_limit = models.DecimalField(default=0.0, max_digits=9, decimal_places=2, blank=True, null=True)
    amount = models.DecimalField(default=0.0, max_digits=9, decimal_places=2, blank=True, null=True)
    term_and_conditions = models.TextField(max_length=10240, blank=True, null=True)
    created_by = models.ForeignKey(User, blank=True, null=True, on_delete=models.SET_NULL)

    class Meta:
        verbose_name_plural = "CommissionSlabs"

    def __str__(self):
        return "%s" % self.title


class CommissionSlabApplicableItem(models.Model):
    commission_slab = models.ForeignKey(CommissionSlab, related_name='commission_slab_items', on_delete=models.CASCADE)
    vendor_product = models.ForeignKey(VendorProduct, related_name="commission_products", blank=True, null=True, on_delete=models.CASCADE)
    brand = models.ForeignKey(Brand, related_name="commission_brands", blank=True, null=True, on_delete=models.CASCADE)
    category = models.ForeignKey(Category, related_name="commission_categories", blank=True, null=True, on_delete=models.CASCADE)
    total_value = models.DecimalField(default=0.0, max_digits=9, decimal_places=2, blank=True, null=True)

    class Meta:
        verbose_name_plural = "CommissionSlabApplicableItems"

    def __str__(self):
        return "%s" % self.id


class ExecutiveCollectedOffer(TimeStampedModel):
    executive = models.ForeignKey(Executive, related_name='collected_offers', on_delete=models.CASCADE)
    commission_slab = models.ForeignKey(CommissionSlab, on_delete=models.CASCADE)
    is_collected = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = "ExecutiveCollectedOffers"

    def __str__(self):
        return "%s - %s" % (self.executive, self.commission_slab)


class CommissionAgainstOrder(TimeStampedModel):
    PENDING = 'pending'
    CANCELLED = 'cancelled'
    COMPLETED = 'completed'

    STATUSES = (
        (PENDING, 'Pending'),
        (CANCELLED, 'Cancelled'),
        (COMPLETED, 'Completed')
    )

    status = models.CharField(max_length=32, choices=STATUSES, default=PENDING)
    executive = models.ForeignKey(Executive, related_name="executive_commissions", on_delete=models.CASCADE)
    order = models.ForeignKey(Order, related_name="order_commissions", on_delete=models.CASCADE)
    order_item = models.ForeignKey(OrderItem, null=True, blank=True, on_delete=models.CASCADE)
    commission_slab = models.ForeignKey(CommissionSlab, on_delete=models.CASCADE)
    slab_item = models.ForeignKey(CommissionSlabApplicableItem, null=True, blank=True, on_delete=models.CASCADE)
    commission_amount = models.DecimalField(default=0.0, max_digits=9, decimal_places=2, blank=True, null=True)
    is_payment_done = models.BooleanField(default=False)

    class Meta:
        verbose_name_plural = "CommissionAgainstOrders"

    def __str__(self):
        return "%s - %s - %s" % (self.order_id, self.commission_slab, self.commission_amount)


class PaymentLine(TimeStampedModel):
    payment = models.ForeignKey(Payment, related_name="payments", on_delete=models.CASCADE)
    commission_against_order = models.ForeignKey(CommissionAgainstOrder, related_name="commission_against_orders", on_delete=models.CASCADE)

    class Meta:
        verbose_name_plural = "PaymentLines"

    def __str__(self):
        return "%s" % self.id


@receiver(post_save, sender=PaymentLine)
def post_save_update_payment_done_against_order(sender, instance, *args, **kwargs):
    if instance.commission_against_order:
        instance.commission_against_order.is_payment_done = True
        instance.commission_against_order.save()


# post_save.connect(post_save_update_payment_done_against_order, sender=PaymentLine)


class Resource(TimeStampedModel, TitleDescriptionModel):
    document = models.FileField(upload_to='executive/resource', blank=True, null=True)
    url_ref = models.URLField(blank=True, null=True)

    class Meta:
        verbose_name_plural = "Resources"

    def __str__(self):
        return "%s" % self.title


class OfferBanner(TimeFramedModel, TimeStampedModel):
    title = models.CharField(max_length=50)
    time_interval_in_secs = models.IntegerField(default=10)

    class Meta:
        verbose_name = "OfferBanner"
        verbose_name_plural = "OfferBanners"

    def __str__(self):
        return "%s" % self.title


class BannerItem(models.Model):
    offer_banner = models.ForeignKey(OfferBanner, related_name='offer_banner_items', on_delete=models.CASCADE)
    image = models.ImageField(upload_to='executive/banner')
    link = models.URLField()
    coupon_code = models.CharField(max_length=32, blank=True, null=True)

    class Meta:
        verbose_name = "BannerItem"
        verbose_name_plural = "BannerItems"

    def __str__(self):
        return "%s" % self.id
