# -*- coding: utf-8 -*-
import csv
# import the logging library
import logging

from accounts.models import CustomerCategoryPricing
from catalog.admin import AdminFormWithRequestMixin
from catalog.models import Vendor, VendorAdminUser
from django import forms
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.db import transaction
from myutils.import_csv import (import_categories, import_citys,
                                import_CustomerCategoryRewardPoint,
                                import_districts, import_hsn_codes,
                                import_inventory, import_products,
                                import_vendor_price,
                                import_vendor_product_policy,
                                import_vendor_product_rank,
                                import_vendor_zipcodes, import_zipcodes,
                                update_gst)

from .models import (ImportCategory, ImportCategoryError, ImportCity,
                     ImportCityError, ImportCustomerCategoryRewardPoint,
                     ImportCustomerCategoryRewardPointError, ImportDistrict,
                     ImportDistrictError, ImportHsnCodes, ImportHsnCodesError,
                     ImportInventory, ImportInventoryError, ImportProduct,
                     ImportProductError, ImportVendorPrice,
                     ImportVendorPriceError, ImportVendorProductPolicy,
                     ImportVendorProductPolicyError, ImportVendorProductRank,
                     ImportVendorProductRankError, ImportVendorZipCode,
                     ImportVendorZipCodeError, ImportZipCode,
                     ImportZipCodeError, UpdateGst, UpdateGstError)

from mascat import models as mascat_models
from catalog import models as catalog_models
# Get an instance of a logger
logger = logging.getLogger(__name__)


class ImportCategoryErrorInline(admin.TabularInline):

    '''
    Tabular Inline View for ImportCategoryError
    '''
    model = ImportCategoryError
    readonly_fields = ('error',)
    # min_num = 3
    # max_num = 20
    extra = 0
    # raw_id_fields = (,)


class ImportCategoryAdmin(admin.ModelAdmin):
    inlines = (ImportCategoryErrorInline,)
    list_display = (u'id', 'created', 'modified', 'user', 'status')
    # list_filter = ('created', 'modified')
    fields = ('csvfile', 'message')
    readonly_fields = ('message',)

    list_select_related = ('user',)

    def save_model(self, request, obj, form, change):

        errors = None
        message = None
        try:
            errors, message = import_categories(obj.csvfile,catalog_models,vendor=None)
            obj.status = 'success'
        except Exception as e:
            obj.status = 'failed'
            logger.exception(
                "error while importing categories from csv file -%s !" % obj.csvfile)

        try:
            # with transaction.atomic():
            obj.message = message
            obj.user = request.user
            obj.save()

            if errors and len(errors) > 0:
                for err in errors:
                    ImportCategoryError.objects.create(
                        import_category=obj, error=err)
        except Exception as e:
            raise e

admin.site.register(ImportCategory, ImportCategoryAdmin)


class ImportHsnCodesErrorInline(admin.TabularInline):

    '''
    Tabular Inline View for ImportHsnCodesError
    '''
    model = ImportHsnCodesError
    readonly_fields = ('error',)
    # min_num = 3
    # max_num = 20
    extra = 0
    # raw_id_fields = (,)


class ImportHsnCodesAdmin(admin.ModelAdmin):
    inlines = (ImportHsnCodesErrorInline,)
    list_display = (u'id', 'created', 'modified', 'user', 'status')
    # list_filter = ('created', 'modified')
    fields = ('csvfile', 'message')
    readonly_fields = ('message',)

    list_select_related = ('user',)

    def save_model(self, request, obj, form, change):

        errors = None
        message = None
        try:
            errors, message = import_hsn_codes(obj.csvfile,catalog_models)
            obj.status = 'success'
        except Exception as e:
            obj.status = 'failed'
            logger.exception(
                "error while importing hsn codes from csv file -%s !" % obj.csvfile)

        try:
            # with transaction.atomic():
            obj.message = message
            obj.user = request.user
            obj.save()

            if errors and len(errors) > 0:
                for err in errors:
                    ImportHsnCodesError.objects.create(
                        import_hsn_codes=obj, error=err)
        except Exception as e:
            raise e

admin.site.register(ImportHsnCodes, ImportHsnCodesAdmin)


class UpdateGstErrorInline(admin.TabularInline):

    '''
    Tabular Inline View for UpdateGstError
    '''
    model = UpdateGstError
    readonly_fields = ('error',)
    # min_num = 3
    # max_num = 20
    extra = 0
    # raw_id_fields = (,)


class UpdateGstAdmin(admin.ModelAdmin):
    inlines = (UpdateGstErrorInline,)
    list_display = (u'id', 'created', 'modified', 'user', 'status')
    # list_filter = ('created', 'modified')
    fields = ('csvfile', 'message')
    readonly_fields = ('message',)

    list_select_related = ('user',)

    def save_model(self, request, obj, form, change):

        errors = None
        message = None
        try:
            errors, message = update_gst(obj.csvfile)
            obj.status = 'success'
        except Exception as e:
            obj.status = 'failed'
            logger.exception(
                "error while updating gst, hsncode info in products from csv file -%s !" % obj.csvfile)

        try:
            # with transaction.atomic():
            obj.message = message
            obj.user = request.user
            obj.save()

            if errors and len(errors) > 0:
                for err in errors:
                    UpdateGstError.objects.create(update_gst=obj, error=err)
        except Exception as e:
            raise e

admin.site.register(UpdateGst, UpdateGstAdmin)


class ImportProductErrorInline(admin.TabularInline):

    '''
    Tabular Inline View for ImportProductError
    '''
    model = ImportProductError
    readonly_fields = ('error',)
    # min_num = 3
    # max_num = 20
    extra = 0
    # raw_id_fields = (,)


class ImportProductAdmin(admin.ModelAdmin):
    inlines = (ImportProductErrorInline,)
    list_display = (u'id', 'created', 'modified', 'user', 'status')
    # list_filter = ('created', 'modified')
    fields = ('csvfile', 'message',)
    readonly_fields = ('message',)

    list_select_related = ('user',)

    def save_model(self, request, obj, form, change):

        errors = None
        message = None
        try:
            errors, message = import_products(obj.csvfile,catalog_models)
            obj.status = 'success'
        except Exception as e:
            obj.status = 'failed'
            logger.exception(
                "error while importing products from csv file -%s !" % obj.csvfile)

        with transaction.atomic():
            obj.message = message
            obj.user = request.user
            obj.save()

            if errors and len(errors) > 0:
                error_list = []
                for err in errors:
                    error_list.append(ImportProductError(import_product=obj, error=err))
                    # ImportProductError.objects.create(
                    #     import_product=obj, error=err)

                ImportProductError.objects.bulk_create(error_list)

admin.site.register(ImportProduct, ImportProductAdmin)

class ImportCustomerCategoryRewardPointErrorInline(admin.TabularInline):

    '''
    Tabular Inline View for ImportProductError
    '''
    model = ImportCustomerCategoryRewardPointError
    readonly_fields = ('error',)
    # min_num = 3
    # max_num = 20
    extra = 0
    # raw_id_fields = (,)

class ImportCustomerCategoryRewardPointAdmin(admin.ModelAdmin):
    inlines = (ImportCustomerCategoryRewardPointErrorInline,)
    list_display = (u'id', 'created', 'modified', 'user', 'status')
    # list_filter = ('created', 'modified')
    fields = ('csvfile', 'message','vendor',)
    readonly_fields = ('message',)

    list_select_related = ('user',)

    def save_model(self, request, obj, form, change):

        errors = None
        message = None
        try:
            errors, message = import_CustomerCategoryRewardPoint(obj.csvfile, obj.vendor)
            obj.status = 'success'
        except Exception as e:
            obj.status = 'failed'
            logger.exception(
                "error while importing products from csv file -%s !" % obj.csvfile)

        with transaction.atomic():
            obj.message = message
            obj.user = request.user
            obj.save()

            if errors and len(errors) > 0:
                error_list = []
                for err in errors:
                    error_list.append(ImportCustomerCategoryRewardPointError(import_product=obj, error=err))
                    # ImportCustomerCategoryRewardPointError.objects.create(
                    #     import_product=obj, error=err)

                ImportCustomerCategoryRewardPointError.objects.bulk_create(error_list)

admin.site.register(ImportCustomerCategoryRewardPoint, ImportCustomerCategoryRewardPointAdmin)


class ImportInventoryErrorInline(admin.TabularInline):

    '''
    Tabular Inline View for ImportInventoryError
    '''
    model = ImportInventoryError
    readonly_fields = ('error',)
    extra = 0


class ImportInventoryAdmin(admin.ModelAdmin):
    inlines = (ImportInventoryErrorInline,)
    list_display = (
        u'id', 'created', 'modified', 'user', 'status', 'vendor')
    # list_filter = ('created', 'modified')
    fields = ('csvfile', 'message', 'vendor')
    readonly_fields = ('message',)

    list_select_related = ('user', 'vendor', )

    def save_model(self, request, obj, form, change):

        errors = None
        message = None
        try:
            errors, message = import_inventory(obj.csvfile, obj.vendor)
            obj.status = 'success'
        except Exception as e:
            obj.status = 'failed'
            logger.exception(
                "error while importing products from csv file -%s !" % obj.csvfile)

        with transaction.atomic():
            obj.message = message
            obj.user = request.user
            obj.save()

            if errors and len(errors) > 0:
                error_list = []
                for err in errors:
                    error_list.append(ImportInventoryError(import_inventory=obj, error=err))

                    # ImportInventoryError.objects.create(
                    #     import_inventory=obj, error=err)
                ImportInventoryError.objects.bulk_create(error_list)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'vendor':
            if request.user.is_superuser:
                kwargs["queryset"] = Vendor.objects.filter(status='approved')
            else:
                vendor_admin_user = VendorAdminUser.objects.get(
                    user=request.user)
                kwargs["queryset"] = Vendor.objects.filter(
                    pk=vendor_admin_user.vendor.id, status='approved')

        return super(ImportInventoryAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)

admin.site.register(ImportInventory, ImportInventoryAdmin)


class ImportVendorPriceErrorInline(admin.TabularInline):

    '''
    Tabular Inline View for ImportVendorPriceError
    '''
    model = ImportVendorPriceError
    readonly_fields = ('error',)
    extra = 0


class ImportVendorPriceAdmin(admin.ModelAdmin):
    inlines = (ImportVendorPriceErrorInline,)
    list_display = (
        u'id', 'created', 'modified', 'user', 'status', 'vendor')
    # list_filter = ('created', 'modified')
    fields = ('csvfile', 'message', 'vendor')
    readonly_fields = ('message',)

    list_select_related = ('user', 'vendor', )

    def save_model(self, request, obj, form, change):

        errors = None
        message = None
        try:
            errors, message = import_vendor_price(obj.csvfile, obj.vendor)
            obj.status = 'success'
        except Exception as e:
            obj.status = 'failed'
            logger.exception(
                "error while importing products from csv file -%s !" % obj.csvfile)

        with transaction.atomic():
            obj.message = message
            obj.user = request.user
            obj.save()

            if errors and len(errors) > 0:
                error_list = []
                for err in errors:
                    error_list.append(ImportVendorPriceError(import_vendor_price=obj, error=err))
                    # ImportVendorPriceError.objects.create(
                    #     import_vendor_price=obj, error=err)

                ImportVendorPriceError.objects.bulk_create(error_list)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'vendor':
            if request.user.is_superuser:
                kwargs["queryset"] = Vendor.objects.filter(status='approved')

            else:
                vendor_admin_user = VendorAdminUser.objects.get(
                    user=request.user)
                kwargs["queryset"] = Vendor.objects.filter(
                    pk=vendor_admin_user.vendor.id, status='approved')


        return super(ImportVendorPriceAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)


admin.site.register(ImportVendorPrice, ImportVendorPriceAdmin)



class ImportZipCodeErrorInline(admin.TabularInline):

    """
    Tabular Inline View for ImportZipCodeErrorInline
    """
    model = ImportZipCodeError
    readonly_fields = ('error',)
    extra = 0


class ImportZipCodeAdmin(admin.ModelAdmin):
    inlines = (ImportZipCodeErrorInline,)
    list_display = (u'id', 'created', 'modified', 'user', 'status')
    # list_filter = ('created', 'modified')
    fields = ('csvfile', 'message',)
    readonly_fields = ('message',)

    list_select_related = ('user',)

    def save_model(self, request, obj, form, change):

        errors = None
        message = None
        try:
            errors, message = import_zipcodes(obj.csvfile)
            obj.status = 'success'
        except Exception as e:
            obj.status = 'failed'
            logger.exception(
                "error while importing zipcodes from csv file -%s !" % obj.csvfile)

        with transaction.atomic():
            obj.message = message
            obj.user = request.user
            obj.save()

            if errors and len(errors) > 0:
                error_list = []
                for err in errors:
                    error_list.append(ImportZipCodeError(import_zipcode=obj, error=err))

                ImportZipCodeError.objects.bulk_create(error_list)


admin.site.register(ImportZipCode, ImportZipCodeAdmin)


class ImportVendorZipCodeErrorInline(admin.TabularInline):

    """
    Tabular Inline View for ImportVendorZipCodeErrorInline
    """
    model = ImportVendorZipCodeError
    readonly_fields = ('error',)
    extra = 0


class ImportVendorZipCodeAdmin(admin.ModelAdmin):
    inlines = (ImportVendorZipCodeErrorInline,)
    list_display = ( u'id', 'created', 'modified', 'user', 'status', 'vendor')
    # list_filter = ('created', 'modified')
    fields = ('csvfile', 'message', 'vendor')
    readonly_fields = ('message',)

    list_select_related = ('user', 'vendor',)

    def save_model(self, request, obj, form, change):

        errors = None
        message = None
        try:
            errors, message = import_vendor_zipcodes(obj.csvfile, obj.vendor)
            obj.status = 'success'
        except Exception as e:
            obj.status = 'failed'
            logger.exception(
                "error while importing vendor zipcodes from csv file -%s !" % obj.csvfile)

        with transaction.atomic():
            obj.message = message
            obj.user = request.user
            obj.save()

            if errors and len(errors) > 0:
                error_list = []
                for err in errors:
                    error_list.append(ImportVendorZipCodeError(import_vendor_zipcode=obj, error=err))

                ImportVendorZipCodeError.objects.bulk_create(error_list)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'vendor':
            if request.user.is_superuser:
                kwargs["queryset"] = Vendor.objects.filter(status='approved')
            else:
                vendor_admin_user = VendorAdminUser.objects.get(
                    user=request.user)
                kwargs["queryset"] = Vendor.objects.filter(
                    pk=vendor_admin_user.vendor.id, status='approved')

        return super(ImportVendorZipCodeAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)


admin.site.register(ImportVendorZipCode, ImportVendorZipCodeAdmin)


class ImportDistrictErrorInline(admin.TabularInline):
    """
    Tabular Inline View for ImportDistrictErrorInline
    """
    model = ImportDistrictError
    readonly_fields = ('error',)
    extra = 0


class ImportDistrictAdmin(admin.ModelAdmin):
    inlines = (ImportDistrictErrorInline,)
    list_display = (u'id', 'created', 'modified', 'user', 'status')
    # list_filter = ('created', 'modified')
    fields = ('csvfile', 'message',)
    readonly_fields = ('message',)

    list_select_related = ('user',)

    def save_model(self, request, obj, form, change):

        errors = None
        message = None
        try:
            errors, message = import_districts(obj.csvfile)
            obj.status = 'success'
        except Exception as e:
            obj.status = 'failed'
            logger.exception(
                "error while importing district's from csv file -%s !" % obj.csvfile)

        with transaction.atomic():
            obj.message = message
            obj.user = request.user
            obj.save()

            if errors and len(errors) > 0:
                error_list = []
                for err in errors:
                    error_list.append(ImportDistrictError(import_district=obj, error=err))

                ImportDistrictError.objects.bulk_create(error_list)


admin.site.register(ImportDistrict, ImportDistrictAdmin)


class ImportCityErrorInline(admin.TabularInline):
    """
    Tabular Inline View for ImportCityErrorInline
    """
    model = ImportCityError
    readonly_fields = ('error',)
    extra = 0


class ImportCityAdmin(admin.ModelAdmin):
    inlines = (ImportCityErrorInline,)
    list_display = (u'id', 'created', 'modified', 'user', 'status')
    # list_filter = ('created', 'modified')
    fields = ('csvfile', 'message',)
    readonly_fields = ('message',)

    list_select_related = ('user',)

    def save_model(self, request, obj, form, change):

        errors = None
        message = None
        try:
            errors, message = import_citys(obj.csvfile)
            obj.status = 'success'
        except Exception as e:
            obj.status = 'failed'
            logger.exception(
                "error while importing city's from csv file -%s !" % obj.csvfile)

        with transaction.atomic():
            obj.message = message
            obj.user = request.user
            obj.save()

            if errors and len(errors) > 0:
                error_list = []
                for err in errors:
                    error_list.append(ImportCityError(import_city=obj, error=err))

                ImportCityError.objects.bulk_create(error_list)


admin.site.register(ImportCity, ImportCityAdmin)


class ImportVendorProductRankErrorInline(admin.TabularInline):

    '''
    Tabular Inline View for ImportVendorPriceError
    '''
    model = ImportVendorProductRankError
    readonly_fields = ('error',)
    extra = 0


class ImportVendorProductRankAdmin(admin.ModelAdmin):
    inlines = (ImportVendorProductRankErrorInline,)
    list_display = (
        u'id', 'created', 'modified', 'user', 'status',)
    # list_filter = ('created', 'modified',)
    fields = ('csvfile', 'message',)
    readonly_fields = ('message',)

    list_select_related = ('user',)

    def save_model(self, request, obj, form, change):

        errors = None
        message = None
        try:
            errors, message = import_vendor_product_rank(obj.csvfile)
            obj.status = 'success'
        except Exception as e:
            obj.status = 'failed'
            logger.exception(
                "error while importing products from csv file -%s !" % obj.csvfile)

        with transaction.atomic():
            obj.message = message
            obj.user = request.user
            obj.save()

            if errors and len(errors) > 0:
                error_list = []
                for err in errors:
                    error_list.append(ImportVendorProductRankError(import_product_rank=obj, error=err))
                    # ImportVendorPriceError.objects.create(
                    #     import_vendor_price=obj, error=err)

                ImportVendorProductRankError.objects.bulk_create(error_list)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        # if db_field.name == 'vendor':
        #     if request.user.is_superuser:
        #         kwargs["queryset"] = Vendor.objects.filter(status='approved')
        #     else:
        #         vendor_admin_user = VendorAdminUser.objects.get(
        #             user=request.user)
        #         kwargs["queryset"] = Vendor.objects.filter(
        #             pk=vendor_admin_user.vendor.id, status='approved')

        return super(ImportVendorProductRankAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)


admin.site.register(ImportVendorProductRank, ImportVendorProductRankAdmin)


class ImportVendorProductPolicyErrorInline(admin.TabularInline):
    """
    Tabular Inline View for ImportVendorProductPolicyErrorInline
    """
    model = ImportVendorProductPolicyError
    readonly_fields = ('error',)
    extra = 0


class ImportVendorProductPolicyAdmin(admin.ModelAdmin):
    inlines = (ImportVendorProductPolicyErrorInline,)
    list_display = (u'id', 'created', 'modified', 'user', 'status')
    # list_filter = ('created', 'modified')
    fields = ('csvfile', 'message',)
    readonly_fields = ('message',)

    list_select_related = ('user',)

    def save_model(self, request, obj, form, change):

        errors = None
        message = None
        try:
            errors, message = import_vendor_product_policy(obj.csvfile)
            obj.status = 'success'
        except Exception as e:
            obj.status = 'failed'
            logger.exception(
                "error while importing vendor product policies from csv file -%s !" % obj.csvfile)

        with transaction.atomic():
            obj.message = message
            obj.user = request.user
            obj.save()

            if errors and len(errors) > 0:
                error_list = []
                for err in errors:
                    error_list.append(ImportVendorProductPolicyError(import_vp_policy=obj, error=err))

                ImportVendorProductPolicyError.objects.bulk_create(error_list)


admin.site.register(ImportVendorProductPolicy, ImportVendorProductPolicyAdmin)
