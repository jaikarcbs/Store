import datetime

import django.utils.timezone
from catalog.models import (City, Product, ProductStockRecord, StateProvince,
                            Vendor, VendorProduct)
from django.contrib.auth.models import User
from django.db import models
# from checkout.models import Order, OrderItem
from django_extensions.db.models import (TimeStampedModel,
                                         TitleSlugDescriptionModel)
from model_utils import Choices
from model_utils.fields import StatusField

# one time populate for existing customers


class RegisteredYearCode(TimeStampedModel):
    # TODO: Define fields here

    year = models.PositiveSmallIntegerField(default=2015)

    code = models.CharField(max_length=3)

    class Meta:
        verbose_name = "RegisteredYearCode"
        verbose_name_plural = "RegisteredYearCodes"

    def __str__(self):
        return "year - %s; code - %s" % (self.year, self.code)

    # def save(self):
    #     pass

    #@models.permalink
    def get_absolute_url(self):
        return ('')

    # TODO: Define custom methods here

    # RegisteredYearCode.objects.create(code='A', year=   2015)
    # RegisteredYearCode.objects.create(code='B', year=   2016)
    # RegisteredYearCode.objects.create(code='C', year=   2017)
    # RegisteredYearCode.objects.create(code='D', year=   2018)
    # RegisteredYearCode.objects.create(code='E', year=   2019)
    # RegisteredYearCode.objects.create(code='F', year=   2020)
    # RegisteredYearCode.objects.create(code='G', year=   2021)
    # RegisteredYearCode.objects.create(code='H', year=   2022)
    # RegisteredYearCode.objects.create(code='I', year=   2023)
    # RegisteredYearCode.objects.create(code='J', year=   2024)
    # RegisteredYearCode.objects.create(code='K', year=   2025)
    # RegisteredYearCode.objects.create(code='L', year=   2026)
    # RegisteredYearCode.objects.create(code='M', year=   2027)
    # RegisteredYearCode.objects.create(code='N', year=   2028)
    # RegisteredYearCode.objects.create(code='O', year=   2029)
    # RegisteredYearCode.objects.create(code='P', year=   2030)
    # RegisteredYearCode.objects.create(code='Q', year=   2031)
    # RegisteredYearCode.objects.create(code='R', year=   2032)
    # RegisteredYearCode.objects.create(code='S', year=   2033)
    # RegisteredYearCode.objects.create(code='T', year=   2034)
    # RegisteredYearCode.objects.create(code='U', year=   2035)
    # RegisteredYearCode.objects.create(code='V', year=   2036)
    # RegisteredYearCode.objects.create(code='W', year=   2037)
    # RegisteredYearCode.objects.create(code='X', year=   2038)
    # RegisteredYearCode.objects.create(code='Y', year=   2039)
    # RegisteredYearCode.objects.create(code='Z', year=   2040)


class CustomerSummary(TimeStampedModel):

    state_id = models.CharField(max_length=5, blank=True, null=True)
    city_soundex_code = models.CharField(max_length=5)
    last_customer_num = models.PositiveSmallIntegerField(default=0)

    class Meta:
        verbose_name = "CustomerSummary"
        verbose_name_plural = "CustomerSummarys"

    def __str__(self):
        return "state_id - %s; city-soundex-code - %s; last_customer_num - %s" % (self.state_id, self.city_soundex_code, self.last_customer_num)


class CustomerCategory(TitleSlugDescriptionModel, TimeStampedModel):
    """
    -- platinum customer req
        -- customer cat -- admin -- super admin ??
        -- userprofile/cust -- ref to customer cat
        -- platinum cust config -- to identify platinum cust category
        -- pricing per customer cat
            -- only discount percent
            -- price import changes
            -- changes to vendor product model to accomodate cust category discount percent
        -- landing page
            -- link to platinum cust landing page
        -- platinum cust landing page
            --options
                -- cart text description
                -- cart items
        -- backend
            -- list all platinum cust cart descriptions
                -- create cart
        -- access to only example-store team
    """

    show_custom_cart = models.BooleanField(default=False)

    vendor_products = models.ManyToManyField(VendorProduct, related_name='vendor_products', blank=True)

    class Meta:
        verbose_name = "CustomerCategory"
        verbose_name_plural = "CustomerCategorys"

    def __str__(self):
        return self.title


class UserProfile(TimeStampedModel):
    activation_key = models.CharField(max_length=40, blank=True, null=True)
    key_expires = models.DateTimeField(default=django.utils.timezone.now, blank=True, null=True)

    email = models.EmailField(max_length=255, blank=True, null=True)
    phone = models.CharField(max_length=20)

    # one time selection ******
    city = models.ForeignKey(City, related_name='+', help_text='required to present list of preferred vendors.', blank=True, null=True, on_delete=models.PROTECT)

    # one time populate for existing customers
    city_soundex_code = models.CharField(max_length=5, blank=True, null=True)

    # one time populate for existing customers from timestamp
    # A-2016, B-2017, etc....
    registered_year_code = models.CharField(max_length=2, blank=True, null=True)

    is_doctor = models.NullBooleanField(default=True)
    doctor_registration_no = models.CharField(verbose_name='Doctor Registration No.', max_length=50, blank=True, null=True)

    registered_under_gst = models.NullBooleanField(verbose_name='Reg. under GST', default=False)
    gst_no = models.CharField(verbose_name='GST No.', max_length=50, blank=True, null=True)

    # shipping information
    shipping_name = models.CharField(max_length=100, blank=True, null=True)
    shipping_address_1 = models.CharField(max_length=255, blank=True, null=True)
    shipping_address_2 = models.CharField(max_length=255, blank=True, null=True)
    shipping_state = models.ForeignKey(
        StateProvince, related_name='+', max_length=3, to_field="iso_code", blank=True, null=True, on_delete=models.PROTECT)
    shipping_county = models.CharField(max_length=100, blank=True, null=True)
    shipping_city = models.ForeignKey(City, blank=True, null=True, related_name='+', on_delete=models.PROTECT)
    shipping_city2 = models.CharField(max_length=255, blank=True, null=True, verbose_name='Shipping City')
    shipping_country = models.CharField(max_length=50, blank=True, null=True)
    shipping_city_name = models.CharField(max_length=100, blank=True, null=True)
    shipping_zip = models.CharField(max_length=10, blank=True, null=True)

    # billing information
    billing_name = models.CharField(max_length=100, blank=True, null=True)
    billing_address_1 = models.CharField(max_length=255, blank=True, null=True)
    billing_address_2 = models.CharField(max_length=255, blank=True, null=True)

    billing_state = models.ForeignKey(
        StateProvince, related_name='+', max_length=3, to_field="iso_code", blank=True, null=True, on_delete=models.PROTECT)
    billing_city = models.ForeignKey(City, blank=True, null=True, related_name='+', on_delete=models.PROTECT)
    billing_city2 = models.CharField(max_length=255, blank=True, null=True, verbose_name='Billing City')
    billing_country = models.CharField(max_length=50, blank=True, null=True)
    billing_county = models.CharField(max_length=100, blank=True, null=True)
    billing_city_name = models.CharField(max_length=100, blank=True, null=True)
    billing_zip = models.CharField(max_length=10, blank=True, null=True)

    user = models.OneToOneField(User, on_delete=models.PROTECT)

    # one time populate for existing customers
    nth_customer_in_city = models.PositiveSmallIntegerField(default=0)

    # store user only have access to create and print invoice on store shopping
    is_store_emp = models.BooleanField(default=False)

    # vendor = models.ForeignKey(Vendor, blank=True, null=True)
    customer_cat = models.ForeignKey(CustomerCategory, related_name='+', blank=True, null=True, on_delete=models.SET_NULL)

    def __str__(self):
        return 'User Profile for: ' + self.user.username


class PlatinumCustomerConfig(TimeStampedModel):
    """docstring for PlatinumCustomerConfig
    -- only one record *********
    -- admin
    """

    platinum_cust_cat = models.ForeignKey(CustomerCategory, related_name='+', blank=True, null=True, on_delete=models.SET_NULL)

    class Meta:
        verbose_name = "Platinum Customer Config"
        verbose_name_plural = "Platinum Customer Config"


class UserPreferredVendor(models.Model):

    user_profile = models.ForeignKey(UserProfile, related_name='preferred_vendors', on_delete=models.CASCADE)
    vendor = models.ForeignKey(Vendor, related_name='+', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "UserPreferredVendor"
        verbose_name_plural = "UserPreferredVendors"

    def __str__(self):
        return str(self.id)


# class OrderReturn(TimeStampedModel):

#     """
#     what is the return policy?

#     how do we record damaged goods
#     how do we refund amount

#     when a orderreturn  is approved, entry should be logged in returnproductstockrecord
#     have to override save to accomplish this
#     """
#     SUBMITTED = 1
#     APPROVED = 2
#     DECLINED = 3
#     ORDER_RETURN_STATUSES = ((SUBMITTED, 'Submitted'), (APPROVED, 'Approved'), (DECLINED, 'Declined'),)

#     vendor = models.ForeignKey(Vendor)
#     customer = models.ForeignKey(User)
#     order = models.ForeignKey(Order)

#     comments = models.CharField(max_length=255, blank=True, null=True)

#     # only seen by  vendoradmin in admin app
#     # once he approves, record should be posted into returnproductstockrecord
#     status = models.PositiveSmallIntegerField(
#         choices=ORDER_RETURN_STATUSES,  blank=True, null=True)

#     class Meta:
#         verbose_name = "Return"
#         verbose_name_plural = "Returns"

#     #@models.permalink
#     def get_absolute_url(self):
#         return ('return_detail_partial', (), {'order_return_id': self.id})

#     def __str__(self):
#         return "customer-%s raising a return for order-%s" % (self.customer, self.order)


# class OrderReturnItem(TimeStampedModel):

#     """
#     once a product has been returned ,
#     vendoradmin has to add a stockrecord entry to add it back to the stock.

#     should order return status be on orderreturn or orderreturnitem

#     """

#     order_return = models.ForeignKey(OrderReturn, null=True)
#     order = models.ForeignKey(Order, null=True)
#     order_line = models.ForeignKey(OrderItem, null=True)
#     vendor_product =  models.ForeignKey(VendorProduct, blank=True, null=True)
#     quantity = models.PositiveSmallIntegerField(null=True)
#     stock_record = models.ForeignKey(ProductStockRecord, null=True)

#     class Meta:
#         verbose_name = "ReturnItem"
#         verbose_name_plural = "ReturnItems"

#     def __str__(self):
#         return "returning product-%s quantity-%s" % (self.vendor_product.product, self.quantity)


# class ReturnProductStockRecord(TimeStampedModel):

#     order_return = models.ForeignKey(OrderReturn)
#     order_return_item = models.ForeignKey(OrderReturnItem)
#     order = models.ForeignKey(Order, null=True)
#     vendor_product =  models.ForeignKey(VendorProduct,blank=True,null=True)
#     quantity = models.IntegerField(blank=True, null=True, default=0)
#     moved_to_main_stock = models.BooleanField(default=False)

#     class Meta:
#         verbose_name = "ReturnProductStockRecord"
#         verbose_name_plural = "ReturnProductStockRecords"

#     def __str__(self):
#         return "returned product-%s quantity-%s" % (self.vendor_product.product, self.quantity)

class CustomerCartDesc(TimeStampedModel):
    """option 1"""
    user_profile = models.ForeignKey(UserProfile, related_name='+', on_delete=models.SET_NULL, blank=True, null=True)
    order_date = models.DateField()
    cart_text = models.TextField()

    cart_id = models.CharField(max_length=50, blank=True, null=True)

    class Meta:
        verbose_name = "CustomerCartDesc"
        verbose_name_plural = "CustomerCartDescs"


class CustomerCart(TimeStampedModel):
    """option 2"""
    user_profile = models.ForeignKey(UserProfile, related_name='+', on_delete=models.SET_NULL, blank=True, null=True)
    order_date = models.DateField()

    cart_id = models.CharField(max_length=50, blank=True, null=True)

    class Meta:
        verbose_name = "CustomerCart"
        verbose_name_plural = "CustomerCarts"


class CustomerCartItem(TimeStampedModel):
    cust_cart = models.ForeignKey(CustomerCart, related_name='cart_items', on_delete=models.CASCADE)
    item = models.CharField(max_length=255)
    quantity = models.DecimalField(max_digits=5, decimal_places=0, default=0)

    class Meta:
        verbose_name = "CustomerCartItem"
        verbose_name_plural = "CustomerCartItems"


class CustomerCategoryPricing(TimeStampedModel):
    vendor_product = models.ForeignKey(VendorProduct, related_name='+', on_delete=models.SET_NULL, blank=True, null=True)
    customer_cat = models.ForeignKey(CustomerCategory, related_name='+', on_delete=models.SET_NULL, blank=True, null=True)
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0.0)

    class Meta:
        verbose_name = "CustomerCategoryPricing"
        verbose_name_plural = "CustomerCategoryPricings"


class EmailSubscriber(models.Model):
    SUBSCRIBED = 'subscribed'
    UNSUBSCRIBED = 'unsubscribed'

    STATUS_CHOICES = Choices(SUBSCRIBED, UNSUBSCRIBED)

    subscribed_on = models.DateTimeField(auto_now_add=True)
    email = models.EmailField(max_length=50)
    status = StatusField(choices_name='STATUS_CHOICES', default=SUBSCRIBED, blank=True)


class CustomerCategoryRewardPoint(TimeStampedModel):
    vendor_product = models.ForeignKey(VendorProduct, on_delete=models.CASCADE, blank=True, null=True)
    customer_category = models.ForeignKey(CustomerCategory, on_delete=models.CASCADE, blank=True, null=True)
    reward_points = models.DecimalField(max_digits=9, decimal_places=2, default=0, blank=True, null=True)

    class Meta:
        verbose_name = "CustomerCategory Reward Point"
        verbose_name_plural = "CustomerCategory Reward Points"
        unique_together = (('vendor_product', 'customer_category'),)


class CustomerCategoryRewardPointPercentage(TimeStampedModel):
    customer_category = models.ForeignKey(CustomerCategory, on_delete=models.CASCADE, blank=True, null=True)
    reward_point_percentage = models.DecimalField(max_digits=9, decimal_places=2, default=0, blank=True, null=True)

    class Meta:
        verbose_name = "CustomerCategory Reward Point Percentage"
        verbose_name_plural = "CustomerCategory Reward Point Percentages"


class RewardPointPercentage(TimeStampedModel):
    reward_point_percentage = models.DecimalField(max_digits=9, decimal_places=2, default=0, blank=True, null=True)

    class Meta:
        verbose_name = "Default Reward Point Percentage"
        verbose_name_plural = "Default Reward Points Percentages"


class UserAddress(TimeStampedModel):
    ADDRESS_TYPES = (
        ('shipping_information', 'Shipping Information'),
        ('billing_information', 'Billing Information'),
    )
    user_name = models.ForeignKey(UserProfile, blank=True, null=True, related_name='+', on_delete=models.CASCADE)
    address_type = models.CharField(choices=ADDRESS_TYPES, max_length=50, blank=True, null=True)
    name = models.CharField(max_length=255, blank=True, null=True)
    phone_no = models.CharField(max_length=20)
    address_1 = models.CharField(max_length=255, blank=True, null=True)
    address_2 = models.CharField(max_length=255, blank=True, null=True)
    state = models.ForeignKey(
        StateProvince, related_name='+', max_length=3, to_field="iso_code", blank=True, null=True, on_delete=models.PROTECT)
    city = models.CharField(max_length=255, blank=True, null=True, verbose_name='City')
    county = models.CharField(max_length=100, blank=True, null=True)
    country = models.CharField(max_length=50, blank=True, null=True)
    pincode = models.CharField(max_length=10, blank=True, null=True)
    city_name = models.CharField(max_length=100, blank=True, null=True)
    set_default_address = models.BooleanField(default=False)
    
    lat = models.DecimalField( max_digits=15, decimal_places=11,default=0)
    lng = models.DecimalField( max_digits=15, decimal_places=11,default=0)

class SmsConfig(TimeStampedModel):
    """docstring for SmsConfig"""
 
    sms_api_name = models.CharField(max_length=255)
    is_active = models.BooleanField(default=False)

    class Meta:
        verbose_name = "SmsConfig"
        verbose_name_plural = "SmsConfigs"

    def __str__(self):
        return self.sms_api_name

class SmsConfigParam(TimeStampedModel):
    """docstring for SmsConfigParam"""
    sms_config = models.ForeignKey(SmsConfig, related_name='sms_params', on_delete=models.CASCADE)
    key = models.CharField(max_length=255,blank=True,null=True)
    value = models.CharField(max_length=255,blank=True,null=True)


    class Meta:
        verbose_name = "SmsConfigParam"
        verbose_name_plural = "SmsConfigParams"


    def __str__(self):
        return "%s-%s" % (self.sms_config,self.key)


class MobileOTP(TimeStampedModel):
    """
    Description: Model Description
    """
    phone = models.CharField(max_length=20)
    otp = models.IntegerField(max_length=6)
    
    class Meta:
        verbose_name = "Mobile OTP"
        verbose_name_plural = "Mobile OTPs"