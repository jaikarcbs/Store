# -*- coding: utf-8 -*-
from django.contrib import admin

from .models import Banner, BannerItem, VendorBanner, VendorBannerItem, CategoryBanner, CategoryBannerItem, BrandBanner, BrandBannerItem, VendorCategoryBanner, VendorCategoryBannerItem, VendorBrandBanner, VendorBrandBannerItem


@admin.register(Banner)
class BannerAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'start',
        u'end',
        u'title',
        u'time_interval_in_secs',
        u'show_in_app_only',
        u'banner_type',
        u'category',
        u'brand',
        u'vendor',
    )
    list_filter = (
        u'start',
        u'end',
        u'show_in_app_only',
        'category',
        'brand',
        'vendor',
    )


@admin.register(BannerItem)
class BannerItemAdmin(admin.ModelAdmin):
    list_display = (u'id', u'banner', u'image', u'link', u'api_link')
    list_filter = ('banner',)


@admin.register(VendorBanner)
class VendorBannerAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'start',
        u'end',
        u'title',
        u'time_interval_in_secs',
        u'show_in_app_only',
        u'banner_type',
        u'category',
        u'brand',
        u'vendor',
    )
    list_filter = (
        u'start',
        u'end',
        u'show_in_app_only',
        'category',
        'brand',
        'vendor',
    )


@admin.register(VendorBannerItem)
class VendorBannerItemAdmin(admin.ModelAdmin):
    list_display = (u'id', u'banner', u'image', u'link', u'api_link')
    list_filter = ('banner',)


@admin.register(CategoryBanner)
class CategoryBannerAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'start',
        u'end',
        u'title',
        u'time_interval_in_secs',
        u'show_in_app_only',
        u'category',
    )
    list_filter = (u'start', u'end', u'show_in_app_only', 'category')


@admin.register(CategoryBannerItem)
class CategoryBannerItemAdmin(admin.ModelAdmin):
    list_display = (u'id', u'banner', u'image', u'link')
    list_filter = ('banner',)


@admin.register(BrandBanner)
class BrandBannerAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'start',
        u'end',
        u'title',
        u'time_interval_in_secs',
        u'show_in_app_only',
        u'brand',
    )
    list_filter = (u'start', u'end', u'show_in_app_only', 'brand')


@admin.register(BrandBannerItem)
class BrandBannerItemAdmin(admin.ModelAdmin):
    list_display = (u'id', u'banner', u'image', u'link')
    list_filter = ('banner',)


@admin.register(VendorCategoryBanner)
class VendorCategoryBannerAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'start',
        u'end',
        u'title',
        u'time_interval_in_secs',
        u'show_in_app_only',
        u'category',
        u'vendor',
    )
    list_filter = (
        u'start',
        u'end',
        u'show_in_app_only',
        'category',
        'vendor',
    )


@admin.register(VendorCategoryBannerItem)
class VendorCategoryBannerItemAdmin(admin.ModelAdmin):
    list_display = (u'id', u'banner', u'image', u'link')
    list_filter = ('banner',)


@admin.register(VendorBrandBanner)
class VendorBrandBannerAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'start',
        u'end',
        u'title',
        u'time_interval_in_secs',
        u'show_in_app_only',
        u'brand',
        u'vendor',
    )
    list_filter = (u'start', u'end', u'show_in_app_only', 'brand', 'vendor')


@admin.register(VendorBrandBannerItem)
class VendorBrandBannerItemAdmin(admin.ModelAdmin):
    list_display = (u'id', u'banner', u'image', u'link')
    list_filter = ('banner',)
