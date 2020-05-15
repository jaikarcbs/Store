# -*- coding: utf-8 -*-
import logging
import threading

from catalog.admin import (AdminFormNonSuperUserSavePermissionDeniedMixin,
                           AdminFormWithRequestMixin,
                           NonSuperUserSavePermissionDeniedAdminMixin)
from catalog.models import VendorAdminUser
from django import forms
from django.contrib import admin
from django.db import transaction
from facetednav import facetednav2

from .models import CategorySummary, ProductAttributeSummary, SyncSummary

# Get an instance of a logger
logger = logging.getLogger(__name__)


class CategorySummaryAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        fields = '__all__'
        model = CategorySummary


class CategorySummaryAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin, admin.ModelAdmin):
    form = CategorySummaryAdminForm

    list_display = (
        u'key',
        u'category_slug',
        u'product_count',
        u'vendor',
        u'created',
        u'modified',
        # u'product_ids',
    )
    list_filter = ('vendor',)

    def get_queryset(self, request):
        """Limit to current vendor's orders."""
        qs = super(CategorySummaryAdmin, self).get_queryset(request)
        if request.user.is_superuser:
            # It is mine, all mine. Just return everything.
            return qs

        vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
        return qs.filter(vendor_id=vendor_admin_user.vendor_id)


admin.site.register(CategorySummary, CategorySummaryAdmin)


class ProductAttributeSummaryAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        fields = '__all__'
        model = ProductAttributeSummary


class ProductAttributeSummaryAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin, admin.ModelAdmin):
    form = ProductAttributeSummaryAdminForm

    list_display = (
        u'key',
        'attribute_slug',
        'attribute_value',
        'vendor',
        'product_count',
        'created',
        'modified',
        # 'product_ids',
    )
    list_filter = ('vendor', 'attribute_slug',)



    def get_queryset(self, request):
        """Limit to current vendor's orders."""
        qs = super(ProductAttributeSummaryAdmin, self).get_queryset(request)
        if request.user.is_superuser:
            # It is mine, all mine. Just return everything.
            return qs

        vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
        return qs.filter(vendor_id=vendor_admin_user.vendor_id)


admin.site.register(ProductAttributeSummary, ProductAttributeSummaryAdmin)


class SyncSummaryThread(threading.Thread):
    # Override Thread’s __init__ method to accept the parameters needed:
    def __init__(self, sync_summary_id):

        self.sync_summary_id = sync_summary_id
        threading.Thread.__init__(self)

    def run(self):
        summ = SyncSummary.objects.get(pk=self.sync_summary_id)
        try:
            summary_result = facetednav2.sync_summary()

            summ.message = "summary was updated successfully."
            summ.status = 'completed'
            summ.save()
        except Exception as e:
            logger.exception("error occurred while generating summary.")
            summ.status = 'failed'
            summ.message = "error occurred while generating summary."
            summ.save()


class SyncSummaryAdmin(admin.ModelAdmin):
    list_display = (u'id', 'created', 'modified', 'status', 'message')
    list_filter = ('status',)
    readonly_fields = ('message',)
    fields = ()

    def save_model(self, request, obj, form, change):

        try:
            # with transaction.atomic():
            summary = facetednav2.sync_summary()

            obj.message = "summary was updated successfully."
        except Exception as e:
            obj.message = "error occurred while generating summary."
            logger.exception(obj.message)

        obj.save()

        # try:
        #     SyncSummaryThread(obj.id).start()
        # except Exception as e:
        #     raise
        # else:
        #     pass
        # finally:
        #     pass

        # errors = None
        # message = None
        # try:
        #     errors, message = import_categories(obj.csvfile)
        #     obj.status = 'success'
        # except Exception as e:
        #     obj.status = 'failed'
        #     logger.exception(
        #         "error while importing categories from csv file -%s !" % obj.csvfile)

        # with transaction.atomic():
        #     obj.message = message
        #     obj.user = request.user
        #     obj.save()

        #     if errors and len(errors) > 0:
        #         for err in errors:
        #             ImportCategoryError.objects.create(
        #                 import_category=obj, error=err)


admin.site.register(SyncSummary, SyncSummaryAdmin)
