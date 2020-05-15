# -*- coding: utf-8 -*-
from django.contrib import admin
from django import forms
from catalog.models import VendorAdminUser, Vendor

from .models import Banner, BannerItem, VendorBanner, VendorBannerItem, CategoryBanner, CategoryBannerItem, BrandBanner, BrandBannerItem, VendorCategoryBanner, VendorCategoryBannerItem, VendorBrandBanner, VendorBrandBannerItem


class BannerItemAdminInline(admin.TabularInline):
    model = BannerItem
    list_display = (u'id', 'banner', 'image', 'link')
    list_filter = ('banner',)


class BannerForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super(BannerForm, self).__init__(*args, **kwargs)

        self.fields['vendor'].required = True

    def clean(self):
        cleaned_data = super(BannerForm, self).clean()
        category = cleaned_data.get("category")
        brand = cleaned_data.get("brand")
        banner_type = cleaned_data.get("banner_type")
        show_in_app_only = cleaned_data.get("show_in_app_only", False)

        if show_in_app_only:
            if not banner_type:
                self.add_error('banner_type', 'This Field is required.')

            if banner_type == 'link_to_category_catalog':

                if not category:
                    self.add_error('category', 'This Field is required.')
            elif banner_type == 'link_to_brand_catalog':
                if not brand:
                    self.add_error('brand', 'This Field is required.')

        return cleaned_data

    class Meta:
        model = Banner
        fields = '__all__'


class BannerAdmin(admin.ModelAdmin):
    form = BannerForm
    inlines = [BannerItemAdminInline, ]
    list_display = (u'id', 'start', 'end', 'title', 'time_interval_in_secs', 'category', 'vendor', 'brand',)
    list_filter = ('start', 'end')


admin.site.register(Banner, BannerAdmin)


class VendorBannerItemAdminInline(admin.TabularInline):
    model = VendorBannerItem
    list_display = (u'id', 'banner', 'image', 'link')
    list_filter = ('banner',)


class VendorBannerForm(forms.ModelForm):
    class Meta:
        model = VendorBanner
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super(VendorBannerForm, self).__init__(*args, **kwargs)

        self.fields['vendor'].required = True

    def clean(self):
        cleaned_data = super(VendorBannerForm, self).clean()
        category = cleaned_data.get("category")
        brand = cleaned_data.get("brand")
        banner_type = cleaned_data.get("banner_type")
        show_in_app_only = cleaned_data.get("show_in_app_only", False)

        if show_in_app_only:
            if not banner_type:
                self.add_error('banner_type', 'This Field is required.')

            if banner_type == 'link_to_category_catalog':

                if not category:
                    self.add_error('category', 'This Field is required.')

            elif banner_type == 'link_to_brand_catalog':
                if not brand:
                    self.add_error('brand', 'This Field is required.')

        return cleaned_data


class VendorBannerAdmin(admin.ModelAdmin):
    form = VendorBannerForm
    inlines = [VendorBannerItemAdminInline, ]
    list_display = (
        u'id',
        'start',
        'end',
        'title',
        'vendor',
        'time_interval_in_secs', 'category', 'brand',
    )
    list_filter = ('start', 'end',  # 'vendor'
                   )

    def get_queryset(self, request):
        """Limit to vendors's products"""

        qs = super(VendorBannerAdmin, self).get_queryset(request)
        qs = qs.select_related('vendor')

        if request.user.is_superuser:
            return qs

        vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
        return qs.select_related().filter(vendor=vendor_admin_user.vendor)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'vendor':
            if not request.user.is_superuser:
                vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
                kwargs["queryset"] = Vendor.objects.filter(pk=vendor_admin_user.vendor_id)

        return super(VendorBannerAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)


admin.site.register(VendorBanner, VendorBannerAdmin)


class CategoryBannerItemInline(admin.TabularInline):
    '''
    Tabular Inline View for CategoryBannerItem
    '''
    model = CategoryBannerItem
    # min_num = 3
    # max_num = 20
    # extra = 1
    # raw_id_fields = (,)


@admin.register(CategoryBanner)
class CategoryBannerAdmin(admin.ModelAdmin):
    inlines = [CategoryBannerItemInline, ]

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


# @admin.register(CategoryBannerItem)
# class CategoryBannerItemAdmin(admin.ModelAdmin):
#     list_display = (u'id', u'banner', u'image', u'link')
#     list_filter = ('banner',)

class BrandBannerItemInline(admin.TabularInline):
    '''
    Tabular Inline View for BrandBannerItem
    '''
    model = BrandBannerItem
    # min_num = 3
    # max_num = 20
    # extra = 1
    # raw_id_fields = (,)


@admin.register(BrandBanner)
class BrandBannerAdmin(admin.ModelAdmin):
    inlines = [BrandBannerItemInline, ]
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


# @admin.register(BrandBannerItem)
# class BrandBannerItemAdmin(admin.ModelAdmin):
#     list_display = (u'id', u'banner', u'image', u'link')
#     list_filter = ('banner',)

class VendorCategoryBannerItemInline(admin.TabularInline):
    '''
    Tabular Inline View for VendorCategoryBannerItem
    '''
    model = VendorCategoryBannerItem
    # min_num = 3
    # max_num = 20
    # extra = 1
    # raw_id_fields = (,)


@admin.register(VendorCategoryBanner)
class VendorCategoryBannerAdmin(admin.ModelAdmin):
    inlines = [VendorCategoryBannerItemInline, ]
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

    def get_queryset(self, request):
        """Limit to vendors's products"""

        qs = super(VendorCategoryBannerAdmin, self).get_queryset(request)
        qs = qs.select_related('vendor')

        if request.user.is_superuser:
            return qs

        vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
        return qs.select_related().filter(vendor=vendor_admin_user.vendor)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'vendor':
            if not request.user.is_superuser:
                vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
                kwargs["queryset"] = Vendor.objects.filter(pk=vendor_admin_user.vendor_id)

        return super(VendorCategoryBannerAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)

# @admin.register(VendorCategoryBannerItem)
# class VendorCategoryBannerItemAdmin(admin.ModelAdmin):
#     list_display = (u'id', u'banner', u'image', u'link')
#     list_filter = ('banner',)


class VendorBrandBannerItemInline(admin.TabularInline):
    '''
    Tabular Inline View for VendorBrandBannerItem
    '''
    model = VendorBrandBannerItem
    # min_num = 3
    # max_num = 20
    # extra = 1
    # raw_id_fields = (,)


@admin.register(VendorBrandBanner)
class VendorBrandBannerAdmin(admin.ModelAdmin):
    inlines = [VendorBrandBannerItemInline, ]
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

    def get_queryset(self, request):
        """Limit to vendors's products"""

        qs = super(VendorBrandBannerAdmin, self).get_queryset(request)
        qs = qs.select_related('vendor')

        if request.user.is_superuser:
            return qs

        vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
        return qs.select_related().filter(vendor=vendor_admin_user.vendor)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'vendor':
            if not request.user.is_superuser:
                vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
                kwargs["queryset"] = Vendor.objects.filter(pk=vendor_admin_user.vendor_id)

        return super(VendorBrandBannerAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)

# @admin.register(VendorBrandBannerItem)
# class VendorBrandBannerItemAdmin(admin.ModelAdmin):
#     list_display = (u'id', u'banner', u'image', u'link')
#     list_filter = ('banner',)
