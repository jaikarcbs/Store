# -*- coding: utf-8 -*-
from django.contrib import admin

from .models import FreeShippingStrategy, BuySomeGetSomeFreeStrategy, DiscountStrategy, ProductBundleStrategy, BundleItem, Promotion
from catalog.models import VendorAdminUser, Vendor


class FreeShippingStrategyAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        'based_on',
        'vendor_product',
        'min_order_total',
        'vendor',
    )
    # list_filter = ('vendor',)
    raw_id_fields = ('vendor_product',)
    
    def get_queryset(self, request):
        """Limit to current vendor's orders."""
        qs = super(FreeShippingStrategyAdmin, self).get_queryset(request)
        if request.user.is_superuser:
            # It is mine, all mine. Just return everything.
            return qs

        vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
        return qs.filter(vendor=vendor_admin_user.vendor)   
    
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'vendor':
            if not request.user.is_superuser:
                vendor_admin_user = VendorAdminUser.objects.get(
                    user=request.user)
                kwargs["queryset"] = Vendor.objects.filter(
                    pk=vendor_admin_user.vendor.id)
                
        return super(FreeShippingStrategyAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)   
    
admin.site.register(FreeShippingStrategy, FreeShippingStrategyAdmin)


class BuySomeGetSomeFreeStrategyAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        'based_on',
        'vendor',
        'min_purchase_qty',
        'free_qty',
        'vendor_product',
        'free_vendor_product',
    )
    # list_filter = ('vendor',)
    raw_id_fields = ('vendor_product', 'free_vendor_product')
    
    def get_queryset(self, request):
        """Limit to current vendor's orders."""
        qs = super(BuySomeGetSomeFreeStrategyAdmin, self).get_queryset(request)
        if request.user.is_superuser:
            # It is mine, all mine. Just return everything.
            return qs

        vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
        return qs.filter(vendor=vendor_admin_user.vendor) 
    
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'vendor':
            if not request.user.is_superuser:
                vendor_admin_user = VendorAdminUser.objects.get(
                    user=request.user)
                kwargs["queryset"] = Vendor.objects.filter(
                    pk=vendor_admin_user.vendor.id)
                
        return super(BuySomeGetSomeFreeStrategyAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)      
    
admin.site.register(BuySomeGetSomeFreeStrategy, BuySomeGetSomeFreeStrategyAdmin)


class DiscountStrategyAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        'based_on',
        'vendor',
        'vendor_product',
        'discount_percent',
        'discounted_vendor_product',
        'min_order_total',
    )
    # list_filter = ('vendor',)
    raw_id_fields = ('vendor_product', 'discounted_vendor_product')
    
    def get_queryset(self, request):
        """Limit to current vendor's orders."""
        qs = super(DiscountStrategyAdmin, self).get_queryset(request)
        if request.user.is_superuser:
            # It is mine, all mine. Just return everything.
            return qs

        vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
        return qs.filter(vendor=vendor_admin_user.vendor) 
    
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'vendor':
            if not request.user.is_superuser:
                vendor_admin_user = VendorAdminUser.objects.get(
                    user=request.user)
                kwargs["queryset"] = Vendor.objects.filter(
                    pk=vendor_admin_user.vendor.id)
                
        return super(DiscountStrategyAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)   
    
admin.site.register(DiscountStrategy, DiscountStrategyAdmin)


class ProductBundleStrategyAdmin(admin.ModelAdmin):
    list_display = (u'id', 'title', 'vendor')
    # list_filter = ('vendor',)
    
    def get_queryset(self, request):
        """Limit to current vendor's orders."""
        qs = super(ProductBundleStrategyAdmin, self).get_queryset(request)
        if request.user.is_superuser:
            # It is mine, all mine. Just return everything.
            return qs

        vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
        return qs.filter(vendor=vendor_admin_user.vendor)
    
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'vendor':
            if not request.user.is_superuser:
                vendor_admin_user = VendorAdminUser.objects.get(
                    user=request.user)
                kwargs["queryset"] = Vendor.objects.filter(
                    pk=vendor_admin_user.vendor.id)
                
        return super(ProductBundleStrategyAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)   
        
        
admin.site.register(ProductBundleStrategy, ProductBundleStrategyAdmin)


class BundleItemAdmin(admin.ModelAdmin):
    list_display = (u'id', 'vendor', 'vendor_product', 'bundle_price')
    # list_filter = ('vendor',)
    raw_id_fields = ('vendor_product',)
    
    def get_queryset(self, request):
        """Limit to current vendor's orders."""
        qs = super(BundleItemAdmin, self).get_queryset(request)
        if request.user.is_superuser:
            # It is mine, all mine. Just return everything.
            return qs

        vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
        return qs.filter(vendor=vendor_admin_user.vendor) 
    
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'vendor':
            if not request.user.is_superuser:
                vendor_admin_user = VendorAdminUser.objects.get(
                    user=request.user)
                kwargs["queryset"] = Vendor.objects.filter(
                    pk=vendor_admin_user.vendor.id)
                
        return super(BundleItemAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)   
    
admin.site.register(BundleItem, BundleItemAdmin)


class PromotionAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        'title',
        'description',
        'slug',
        'start',
        'end',
        'strategy',
        'free_shipping_strategy',
        'buy_some_get_some_free_strategy',
        'discount_strategy',
        'product_bundle_strategy',
    )
    list_filter = (
        'start',
        'end',
        'free_shipping_strategy',
        'buy_some_get_some_free_strategy',
        'discount_strategy',
        'product_bundle_strategy',
    )
    search_fields = ('slug',)
    
    def get_queryset(self, request):
        """Limit to current vendor's orders."""
        qs = super(PromotionAdmin, self).get_queryset(request)
        if request.user.is_superuser:
            # It is mine, all mine. Just return everything.
            return qs

        vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
        return qs.filter(vendor=vendor_admin_user.vendor)
    
    
admin.site.register(Promotion, PromotionAdmin)

