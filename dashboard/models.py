from catalog.models import VendorAdminUser
from django.db import models
from django_extensions.db.models import (TimeStampedModel,
                                         TitleDescriptionModel,
                                         TitleSlugDescriptionModel)

# Create your models here.


class VendorAdminDashboardPref(TimeStampedModel):
    # TODO: Define fields here

    # from_date = models.DateField()
    # thru_date = models.DateField()
    daywise_from_date = models.DateField(blank=True, null=True)
    daywise_thru_date = models.DateField(blank=True, null=True)
    monthwise_from_date = models.DateField(blank=True, null=True)
    monthwise_thru_date = models.DateField(blank=True, null=True)

    vendor_admin = models.ForeignKey(VendorAdminUser, related_name='+', blank=True, null=True, on_delete=models.SET_NULL)

    class Meta:

        verbose_name = "VendorAdminDashboardPref"
        verbose_name_plural = "VendorAdminDashboardPrefs"

    # def __str__(self):
    #     pass

    # def save(self):
    #     pass

    #@models.permalink
    def get_absolute_url(self):
        return ('')

    # TODO: Define custom methods here


class SuperAdminDashboardPref(TimeStampedModel):
    # TODO: Define fields here

    # from_date = models.DateField()
    # thru_date = models.DateField()

    daywise_from_date = models.DateField(blank=True, null=True)
    daywise_thru_date = models.DateField(blank=True, null=True)
    monthwise_from_date = models.DateField(blank=True, null=True)
    monthwise_thru_date = models.DateField(blank=True, null=True)

    class Meta:
        verbose_name = "SuperAdminDashboardPref"
        verbose_name_plural = "SuperAdminDashboardPrefs"

    # def __str__(self):
    #     pass

    # def save(self):
    #     pass

    #@models.permalink
    def get_absolute_url(self):
        return ('')

    # TODO: Define custom methods here
