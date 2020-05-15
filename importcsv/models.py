import os
from django.core.files.storage import FileSystemStorage
from django.db import models
from django_extensions.db.models import TimeStampedModel
from django.contrib.auth.models import User
from model_utils.fields import StatusField
from model_utils import Choices
from catalog.models import Vendor
from myecommshop import settings


class ImportCsvFile(TimeStampedModel):
    IMPORT_CSV_STATUS = Choices('success', 'failed')

    user = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True, null=True)
    status = StatusField(choices_name='IMPORT_CSV_STATUS')
    message = models.TextField(blank=True, null=True)

    class Meta:
        abstract = True


class ImportVendorProductRank(ImportCsvFile):

    csvfile = models.FileField(upload_to='importcsv/vp_rank', max_length=1024)

    class Meta:
        verbose_name = "ImportVendorProductRank"
        verbose_name_plural = "ImportVendorProductRanks"


class ImportVendorProductRankError(models.Model):
    import_product_rank = models.ForeignKey(ImportVendorProductRank, on_delete=models.CASCADE)
    error = models.TextField()

    class Meta:
        verbose_name = "ImportVendorProductRankError"
        verbose_name_plural = "ImportVendorProductRankErrors"

class ImportCategory(ImportCsvFile):

    csvfile = models.FileField(upload_to='importcsv/category', max_length=1024)

    class Meta:
        verbose_name = "ImportCategory"
        verbose_name_plural = "ImportCategorys"


class ImportCategoryError(models.Model):
    import_category = models.ForeignKey(ImportCategory, on_delete=models.CASCADE)
    error = models.TextField()

    class Meta:
        verbose_name = "ImportCategoryError"
        verbose_name_plural = "ImportCategoryErrors"


class ImportHsnCodes(ImportCsvFile):

    csvfile = models.FileField(upload_to='importcsv/hsncodes', max_length=1024)

    class Meta:
        verbose_name = "ImportHsnCodes"
        verbose_name_plural = "ImportHsnCodess"


class ImportHsnCodesError(models.Model):
    import_hsn_codes = models.ForeignKey(ImportHsnCodes, on_delete=models.CASCADE)
    error = models.TextField()

    class Meta:
        verbose_name = "ImportHsnCodesError"
        verbose_name_plural = "ImportHsnCodesErrors"


class UpdateGst(ImportCsvFile):

    csvfile = models.FileField(upload_to='importcsv/gst', max_length=1024)

    class Meta:
        verbose_name = "UpdateGst"
        verbose_name_plural = "UpdateGsts"


class UpdateGstError(models.Model):
    update_gst = models.ForeignKey(UpdateGst, on_delete=models.CASCADE)
    error = models.TextField()

    class Meta:
        verbose_name = "UpdateGstError"
        verbose_name_plural = "UpdateGstErrors"


class ImportProduct(ImportCsvFile):
    csvfile = models.FileField(upload_to='importcsv/product', max_length=1024)

    class Meta:
        verbose_name = "ImportProduct"
        verbose_name_plural = "ImportProducts"


class ImportProductError(models.Model):
    import_product = models.ForeignKey(ImportProduct, on_delete=models.CASCADE)
    error = models.TextField()

    class Meta:
        verbose_name = "ImportProductError"
        verbose_name_plural = "ImportProductErrors"


class ImportCustomerCategoryRewardPoint(ImportCsvFile):
    csvfile = models.FileField(upload_to='importcsv/CustomerCategoryRewardPoint', max_length=1024)
    vendor = models.ForeignKey(Vendor, blank=True, null=True, on_delete=models.CASCADE)

    class Meta:
        verbose_name = "ImportCustomerCategoryRewardPoint"
        verbose_name_plural = "ImportCustomerCategoryRewardPoints"


class ImportCustomerCategoryRewardPointError(models.Model):
    import_product = models.ForeignKey(ImportCustomerCategoryRewardPoint, on_delete=models.CASCADE)
    error = models.TextField()

    class Meta:
        verbose_name = "ImportCustomerCategoryRewardPointError"
        verbose_name_plural = "ImportCustomerCategoryRewardPointErrors"


class ImportInventory(ImportCsvFile):

    csvfile = models.FileField(
        upload_to='importcsv/inventory', max_length=1024)
    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE)

    class Meta:
        verbose_name = "ImportInventory"
        verbose_name_plural = "ImportInventorys"


class ImportInventoryError(models.Model):
    import_inventory = models.ForeignKey(ImportInventory, on_delete=models.CASCADE)
    # error = models.CharField(max_length=1024)
    error = models.TextField()

    class Meta:
        verbose_name = "ImportInventoryError"
        verbose_name_plural = "ImportInventoryErrors"


class ImportVendorPrice(ImportCsvFile):
    csvfile = models.FileField(
        upload_to='importcsv/vendorprice', max_length=1024)

    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE)

    class Meta:
        verbose_name = "ImportVendorPrice"
        verbose_name_plural = "ImportVendorPrices"


class ImportVendorPriceError(models.Model):
    import_vendor_price = models.ForeignKey(ImportVendorPrice, on_delete=models.CASCADE)
    error = models.TextField()

    class Meta:
        verbose_name = "ImportVendorPriceError"
        verbose_name_plural = "ImportVendorPriceErrors"


# attribute -capacity does not exist ! ;attribute -flavor does not exist ! ;attribute -type does not exist ! ;attribute -material does not exist ! ;attribute -rating does not exist ! ;attribute -set does not exist ! ;attribute -color does not exist ! ;attribute -accessory-type does not exist ! ;attribute -packaging does not exist ! ;attribute -size does not exist


class ImportZipCode(ImportCsvFile):

    csvfile = models.FileField(upload_to='importcsv/zipcode', max_length=1024)

    class Meta:
        verbose_name = "ImportZipCode"
        verbose_name_plural = "ImportZipCodes"


class ImportZipCodeError(models.Model):
    import_zipcode = models.ForeignKey(ImportZipCode, on_delete=models.CASCADE)
    error = models.TextField()

    class Meta:
        verbose_name = "ImportZipCodeError"
        verbose_name_plural = "ImportZipCodeErrors"


class ImportVendorZipCode(ImportCsvFile):

    csvfile = models.FileField(upload_to='importcsv/vendorzipcode', max_length=1024)
    vendor = models.ForeignKey(Vendor, on_delete=models.CASCADE)

    class Meta:
        verbose_name = "ImportVendorZipCode"
        verbose_name_plural = "ImportVendorZipCodes"


class ImportVendorZipCodeError(models.Model):
    import_vendor_zipcode = models.ForeignKey(ImportVendorZipCode, on_delete=models.CASCADE)
    error = models.TextField()

    class Meta:
        verbose_name = "ImportVendorZipCodeError"
        verbose_name_plural = "ImportVendorZipCodeErrors"


class ImportDistrict(ImportCsvFile):

    csvfile = models.FileField(upload_to='importcsv/district', max_length=1024)

    class Meta:
        verbose_name = "ImportDistrict"
        verbose_name_plural = "ImportDistricts"


class ImportDistrictError(models.Model):
    import_district = models.ForeignKey(ImportDistrict, on_delete=models.CASCADE)
    error = models.TextField()

    class Meta:
        verbose_name = "ImportDistrictError"
        verbose_name_plural = "ImportDistrictErrors"


class ImportCity(ImportCsvFile):

    csvfile = models.FileField(upload_to='importcsv/city', max_length=1024)

    class Meta:
        verbose_name = "ImportCity"
        verbose_name_plural = "ImportCitys"


class ImportCityError(models.Model):
    import_city = models.ForeignKey(ImportCity, on_delete=models.CASCADE)
    error = models.TextField()

    class Meta:
        verbose_name = "ImportCityError"
        verbose_name_plural = "ImportCityErrors"


class ImportVendorProductPolicy(ImportCsvFile):
    csvfile = models.FileField(upload_to='importcsv/policy', max_length=1024)

    class Meta:
        verbose_name = "ImportVendorProductPolicy"
        verbose_name_plural = "ImportVendorProductPolicies"


class ImportVendorProductPolicyError(models.Model):
    import_vp_policy = models.ForeignKey(ImportVendorProductPolicy, on_delete=models.CASCADE)
    error = models.TextField()

    class Meta:
        verbose_name = "ImportVendorProductPolicyError"
        verbose_name_plural = "ImportVendorProductPolicyErrors"
