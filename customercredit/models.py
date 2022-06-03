from accounts.models import UserProfile
from catalog.models import Vendor
from checkout.models import Order
from django.contrib.auth.models import User
from django.db import models
from django_extensions.db.models import TimeStampedModel


class CustomerCredit(TimeStampedModel):

    """1.Vendor will give credit from his side to a customer
    2. It has to be approved by super admin. Super admin can also edit the cases received
    3. Super admin will have list of all the credit per customer across vendors
    4. Super admin will have all the rights to add or delete or edit credit of a customer.
    5. Customer can use only the credit given by that vendor in that vendor store  only. Eg: vendor1 has given 10 Rs as credit for customer abc, vendor2 have given 20 Rs credit for customer abc. Then customer abc can buy only Rs 20 from vendor 2 and 10 from vendor1.

    We as a super admin will see how much credit a customer is getting from different vendors and approve or diaapprove the cases
    """
    SUBMITTED = 1
    APPROVED = 2
    DECLINED = 3

    CUSTOMER_CREDIT_CHOICES = (
        (SUBMITTED, 'Submitted'), (APPROVED, 'Approved'), (DECLINED, 'Declined'),)
    status = models.PositiveSmallIntegerField(
        choices=CUSTOMER_CREDIT_CHOICES, default=SUBMITTED)

    # vendor = models.ForeignKey(Vendor, blank=True, null=True)
    vendors = models.ManyToManyField(Vendor, related_name='vendors', blank=True)

    customer = models.ForeignKey(User, related_name='+', on_delete=models.CASCADE)
    # 9999999.99
    amount = models.DecimalField(max_digits=9, decimal_places=2)
    # this will be given by vendor admin
    given_by_user = models.ForeignKey(
        User, related_name='+', blank=True, null=True, on_delete=models.SET_NULL)
    # created_date = models.DateTimeField(auto_now_add=True)

    # def save(self):
    # super(CustomerCredit, self).save(*args, **kwargs) # Call the "real"
    # save() method.

    #     pass

    class Meta:
        verbose_name = "CustomerCredit"
        verbose_name_plural = "CustomerCredits"
        # unique_together = ('vendor', 'customer')

    def __str__(self):
        return "%s %s" % (self.customer, self.amount)


class CreditReconciliation(TimeStampedModel):
    # vendor = models.ForeignKey(Vendor, blank=True, null=True)
    vendors = models.ManyToManyField(Vendor, related_name='reconciliation_for_vendors', blank=True)

    customer = models.ForeignKey(User, related_name='+', on_delete=models.CASCADE)
    # 9999999.99
    amount = models.DecimalField(max_digits=9, decimal_places=2)
    updated_by_user = models.ForeignKey(User, related_name='+', on_delete=models.SET_NULL, blank=True, null=True)
    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    # created_date = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "CreditReconciliation"
        verbose_name_plural = "CreditReconciliations"
        # unique_together= ('vendor','customer')

    def __str__(self):
        return "%s %s" % (self.customer, self.amount)


class CreditReconciliationSummary(TimeStampedModel):

    # vendor = models.ForeignKey(Vendor, blank=True, null=True)
    vendors = models.ManyToManyField(Vendor, related_name='summ_reconciliation_for_vendors', blank=True)

    customer = models.ForeignKey(User, related_name='+', on_delete=models.CASCADE)
    # 9999999.99
    amount = models.DecimalField(max_digits=9, decimal_places=2)
    last_updated_by_user = models.ForeignKey(User, blank=True, null=True, on_delete=models.SET_NULL)

    SUBMITTED = 1
    APPROVED = 2
    DECLINED = 3

    CUSTOMER_CREDIT_CHOICES = (
        (SUBMITTED, 'Submitted'), (APPROVED, 'Approved'), (DECLINED, 'Declined'),)
    status = models.PositiveSmallIntegerField(
        choices=CUSTOMER_CREDIT_CHOICES, default=SUBMITTED)
    # last_modified_date = models.DateTimeField(auto_now=True)
    # created_date = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "CreditReconciliationSummary"
        verbose_name_plural = "CreditReconciliationSummarys"
        # unique_together = ('vendor', 'customer')

    def __str__(self):
        return "%s %s" % (self.customer, self.amount)


class CustCredLimit(TimeStampedModel):
    SUBMITTED = 1
    APPROVED = 2
    DECLINED = 3

    CUSTOMER_CREDIT_CHOICES = (
        (SUBMITTED, 'Submitted'), (APPROVED, 'Approved'), (DECLINED, 'Declined'),)
    status = models.PositiveSmallIntegerField(
        choices=CUSTOMER_CREDIT_CHOICES, default=SUBMITTED)

    vendor = models.ForeignKey(Vendor, related_name='+', on_delete=models.CASCADE)

    customer = models.ForeignKey(User, related_name='+', on_delete=models.CASCADE)
    # 9999999.99
    cred_limit = models.DecimalField(max_digits=9, decimal_places=2)
    cred_availed = models.DecimalField(max_digits=9, decimal_places=2)
    cred_repayed = models.DecimalField(max_digits=9, decimal_places=2)
    # cred_available = cred_limit - cred_availed + cred_repayed
    # this will be given by vendor admin
    given_by_user = models.ForeignKey(
        User, related_name='+', blank=True, null=True, on_delete=models.SET_NULL)
    
    class Meta:
        verbose_name = "CustCredLimit"
        verbose_name_plural = "CustCredLimits"

   
class CustCredAvail(TimeStampedModel):
    custcredlimit = models.ForeignKey(CustCredLimit, related_name='cred_avails', on_delete=models.CASCADE)
    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    avail_amount = models.DecimalField(max_digits=9, decimal_places=2)

    class Meta:
        verbose_name = "CustCredAvail"
        verbose_name_plural = "CustCredAvails"

class CustCredRepay(TimeStampedModel):
    custcredlimit = models.ForeignKey(CustCredLimit, related_name='cred_repays', on_delete=models.CASCADE)
    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    repay_amount = models.DecimalField(max_digits=9, decimal_places=2)
    collected_by_user = models.ForeignKey(
        User, related_name='+', blank=True, null=True, on_delete=models.SET_NULL)
    
    class Meta:
        verbose_name = "CustCredRepay"
        verbose_name_plural = "CustCredRepays"
    