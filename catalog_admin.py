# -*- coding: utf-8 -*-
from django.contrib import admin

from .models import Country, StateProvince, City, Taxclass, EntryTax, ShippingCharges_Slab, DeliveryOption, CompanyType, Vendor, VendorAdminUser, Category, AttributeOption, HsnCode, Product, IntraStateTax, InterStateTax, ProductCategories, VendorProduct, VendorProductHistory, ProductStockRecord, ProductStockSummary, ProductAttribute, Range, RangeItem, VendorRange, VendorRangeItem, ProductReview, ProductReviewSummary, VendorBasedCommission, ProductVariationAttribute, Brand, Picture, CategoryRange, CategoryRangeItem, BrandRange, BrandRangeItem, VendorCategoryRange, VendorCategoryRangeItem, VendorBrandRange, VendorBrandRangeItem, CategoryProductRange, CategoryProductRangeItem, VendorCategoryProductRange, VendorCategoryProductRangeItem, BrandProductRange, BrandProductRangeItem, VendorBrandProductRange, VendorBrandProductRangeItem, CategoryBrandRange, CategoryBrandRangeItem, VendorCategoryBrandRange, VendorCategoryBrandRangeItem, BrandCategoryRange, BrandCategoryRangeItem, VendorBrandCategoryRange, VendorBrandCategoryRangeItem


@admin.register(Country)
class CountryAdmin(admin.ModelAdmin):
    list_display = (u'iso_code', u'name')
    search_fields = (u'name',)


@admin.register(StateProvince)
class StateProvinceAdmin(admin.ModelAdmin):
    list_display = (u'iso_code', u'name', u'country')
    search_fields = (u'name',)


@admin.register(City)
class CityAdmin(admin.ModelAdmin):
    list_display = (u'id', u'name', u'state', u'is_capital', u'soundex_code')
    list_filter = (u'is_capital',)
    raw_id_fields = ('state',)
    search_fields = (u'name',)


@admin.register(Taxclass)
class TaxclassAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'created',
        u'modified',
        u'title',
        u'description',
        u'slug',
        u'tax_percent',
    )
    # list_filter = (u'created', u'modified')
    search_fields = (u'slug',)


@admin.register(EntryTax)
class EntryTaxAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'created',
        u'modified',
        u'title',
        u'description',
        u'slug',
        u'tax_percent',
        u'state_province',
    )
    list_filter = ('state_province',)
    search_fields = (u'slug',)


@admin.register(ShippingCharges_Slab)
class ShippingCharges_SlabAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'created',
        u'modified',
        u'from_grams',
        u'to_grams',
        u'amount',
    )
    # list_filter = (u'created', u'modified')


@admin.register(DeliveryOption)
class DeliveryOptionAdmin(admin.ModelAdmin):
    list_display = (u'id', u'title', u'description', u'percent')


@admin.register(CompanyType)
class CompanyTypeAdmin(admin.ModelAdmin):
    list_display = (u'id', u'name')
    search_fields = (u'name',)


@admin.register(Vendor)
class VendorAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'created',
        u'modified',
        u'title',
        u'description',
        u'slug',
        u'company_type',
        u'year_established',
        u'no_of_employees',
        u'logo',
        u'landing_page_banner',
        u'punch_line',
        u'addressline1',
        u'addressline2',
        u'state',
        u'city',
        u'zipcode',
        u'phone_number',
        u'fax',
        u'email',
        u'contact_person',
        u'contact_person_email',
        u'contact_person_phone',
        u'exact_business_name',
        u'pan_number',
        u'tin',
        u'tan',
        u'cst',
        u'gst_registration_no',
        u'drug_license_number',
        u'drug_license_date',
        u'bank_account_name',
        u'bank_account_no',
        u'bank_ifsc_code',
        u'do_you_sell_online',
        u'no_of_outlets',
        u'product_categories_interested_in',
        u'website',
        u'status',
    )
    list_filter = (
        # u'created',
        # u'modified',
        'company_type',
        'state',
        'city',
        u'drug_license_date',
        u'do_you_sell_online',
    )
    raw_id_fields = ('locations', 'brands')
    search_fields = (u'slug',)


@admin.register(VendorAdminUser)
class VendorAdminUserAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'vendor',
        u'user',
        u'activation_key',
        u'key_expires',
    )
    list_filter = ('vendor', u'key_expires')


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'created',
        u'modified',
        u'name',
        u'slug',
        u'description',
        u'is_active',
        u'meta_keywords',
        u'meta_description',
        u'parent',
        u'commission_percent',
        u'show_in_main_menu',
        u'menu_order',
        u'show_in_faceted_nav',
        u'image',
        u'lft',
        u'rght',
        u'tree_id',
        u'level',
    )
    list_filter = (
        # u'created',
        # u'modified',
        u'is_active',
        'parent',
        u'show_in_main_menu',
        u'show_in_faceted_nav',
    )
    search_fields = (u'name', u'slug')
    prepopulated_fields = {'slug': ['name']}


@admin.register(AttributeOption)
class AttributeOptionAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'created',
        u'modified',
        u'title',
        u'description',
        u'slug',
        u'show_in_filter',
        u'show_in_right_nav',
        u'sort_order',
    )
    list_filter = (
        # u'created',
        # u'modified',
        u'show_in_filter',
        u'show_in_right_nav',
    )
    search_fields = (u'slug',)


@admin.register(HsnCode)
class HsnCodeAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'created',
        u'modified',
        u'chapter',
        u'title',
        u'description',
        u'slug',
    )
    # list_filter = (u'created', u'modified')
    search_fields = (u'slug',)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'created',
        u'modified',
        u'title',
        u'description',
        u'slug',
        u'manufacturer',
        u'brand',
        u'sku',
        u'is_active',
        u'is_bestseller',
        u'is_featured',
        u'quantity',
        u'detail_description',
        u'meta_keywords',
        u'meta_description',
        u'image',
        u'image2',
        u'image3',
        u'image4',
        u'image_thumbnail',
        u'image_thumbnail2',
        u'image_thumbnail3',
        u'image_thumbnail4',
        u'image_caption',
        u'weight_in_grams',
        u'tax_class',
        u'technical_sheet_filepath',
        u'brochure_url',
        u'directions_for_use_url',
        u'stock_alert_threshold_qty',
        u'is_base_product',
        u'is_a_product_variant',
        u'base_product',
        u'hsn_code',
    )
    list_filter = (
        # 
        # u'created',
        # u'modified',
        u'is_active',
        u'is_bestseller',
        u'is_featured',
        u'is_base_product',
        u'is_a_product_variant',
    )
    raw_id_fields = ('tax_class', 'base_product', 'hsn_code')
    search_fields = (u'slug',)


@admin.register(IntraStateTax)
class IntraStateTaxAdmin(admin.ModelAdmin):
    list_display = (u'id', u'created', u'modified', u'product', u'tax_class')
    list_filter = ('tax_class',)


@admin.register(InterStateTax)
class InterStateTaxAdmin(admin.ModelAdmin):
    list_display = (u'id', u'created', u'modified', u'product', u'tax_class')
    list_filter = ('tax_class',)


@admin.register(ProductCategories)
class ProductCategoriesAdmin(admin.ModelAdmin):
    list_display = (u'id', u'product', u'category')
    raw_id_fields = ('product', 'category')


@admin.register(VendorProduct)
class VendorProductAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'created',
        u'modified',
        u'vendor',
        u'product',
        u'price_excl_tax',
        u'discount_percent',
        u'updated_by',
        u'sku',
        u'ranking',
    )
    # list_filter = (u'created', u'modified')
    raw_id_fields = ('vendor', 'product', 'updated_by')


@admin.register(VendorProductHistory)
class VendorProductHistoryAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'created',
        u'modified',
        u'vendor',
        u'product',
        u'price_excl_tax',
        u'discount_percent',
        u'updated_by',
        u'sku',
        u'ranking',
    )
    # list_filter = (u'created', u'modified')
    raw_id_fields = ('vendor', 'product', 'updated_by')


@admin.register(ProductStockRecord)
class ProductStockRecordAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'created',
        u'modified',
        u'vendor_product',
        u'quantity',
        u'allocated_quantity',
        u'batch_number',
        u'expiry_date',
    )
    list_filter = (u'expiry_date')
    raw_id_fields = ('vendor_product',)


@admin.register(ProductStockSummary)
class ProductStockSummaryAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'created',
        u'modified',
        u'vendor_product',
        u'quantity',
    )
    # list_filter = (u'created', u'modified')
    raw_id_fields = ('vendor_product',)


@admin.register(ProductAttribute)
class ProductAttributeAdmin(admin.ModelAdmin):
    list_display = (u'id', u'product', u'attribute', u'value')
    raw_id_fields = ('product', 'attribute')


@admin.register(Range)
class RangeAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'created',
        u'modified',
        u'title',
        u'description',
        u'start',
        u'end',
        u'is_active',
        u'limit_to',
        u'created_by',
    )
    list_filter = (
        # u'created',
        # u'modified',
        u'start',
        u'end',
        u'is_active',
        'created_by',
    )


@admin.register(RangeItem)
class RangeItemAdmin(admin.ModelAdmin):
    list_display = (u'id', u'range', u'vendor_product')
    list_filter = ('range',)


@admin.register(VendorRange)
class VendorRangeAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'created',
        u'modified',
        u'title',
        u'description',
        u'start',
        u'end',
        u'is_active',
        u'vendor',
        u'limit_to',
        u'created_by',
    )
    list_filter = (
        u'created',
        u'modified',
        u'start',
        u'end',
        u'is_active',
        'vendor',
        'created_by',
    )


@admin.register(VendorRangeItem)
class VendorRangeItemAdmin(admin.ModelAdmin):
    list_display = (u'id', u'range', u'vendor_product')
    list_filter = ('range',)


@admin.register(ProductReview)
class ProductReviewAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'vendor_product',
        u'user',
        u'title',
        u'created',
        u'rating',
        u'is_approved',
        u'content',
    )
    list_filter = (u'is_approved')


@admin.register(ProductReviewSummary)
class ProductReviewSummaryAdmin(admin.ModelAdmin):
    list_display = (u'id', u'vendor_product', u'rating', u'number_of_users')
    # list_filter = ('vendor_product',)


@admin.register(VendorBasedCommission)
class VendorBasedCommissionAdmin(admin.ModelAdmin):
    list_display = (u'id', u'category', u'vendor', u'commission_percent')
    list_filter = ('category', 'vendor')


@admin.register(ProductVariationAttribute)
class ProductVariationAttributeAdmin(admin.ModelAdmin):
    list_display = (u'id', u'product', u'attribute')
    list_filter = ('attribute')


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'created',
        u'modified',
        u'title',
        u'description',
        u'slug',
        u'image',
    )
    # list_filter = (u'created', u'modified')
    raw_id_fields = ('categories',)
    search_fields = (u'slug',)


@admin.register(Picture)
class PictureAdmin(admin.ModelAdmin):
    list_display = (u'id', u'file', u'title', u'description', u'slug')
    search_fields = (u'slug',)


@admin.register(CategoryRange)
class CategoryRangeAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'created',
        u'modified',
        u'title',
        u'description',
        u'start',
        u'end',
        u'is_active',
        u'limit_to',
        u'created_by',
    )
    list_filter = (
        # u'created',
        # u'modified',
        u'start',
        u'end',
        u'is_active',
        'created_by',
    )


@admin.register(CategoryRangeItem)
class CategoryRangeItemAdmin(admin.ModelAdmin):
    list_display = (u'id', u'category_range', u'category')
    list_filter = ('category_range', 'category')


@admin.register(BrandRange)
class BrandRangeAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'created',
        u'modified',
        u'title',
        u'description',
        u'start',
        u'end',
        u'is_active',
        u'limit_to',
        u'created_by',
    )
    list_filter = (
        # u'created',
        # u'modified',
        u'start',
        u'end',
        u'is_active',
        'created_by',
    )


@admin.register(BrandRangeItem)
class BrandRangeItemAdmin(admin.ModelAdmin):
    list_display = (u'id', u'brand_range', u'brand')
    list_filter = ('brand_range', 'brand')


@admin.register(VendorCategoryRange)
class VendorCategoryRangeAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'created',
        u'modified',
        u'title',
        u'description',
        u'start',
        u'end',
        u'is_active',
        u'limit_to',
        u'created_by',
        u'vendor',
    )
    list_filter = (
        # u'created',
        # u'modified',
        u'start',
        u'end',
        u'is_active',
        'created_by',
        'vendor',
    )


@admin.register(VendorCategoryRangeItem)
class VendorCategoryRangeItemAdmin(admin.ModelAdmin):
    list_display = (u'id', u'category_range', u'category')
    list_filter = ('category_range', 'category')


@admin.register(VendorBrandRange)
class VendorBrandRangeAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'created',
        u'modified',
        u'title',
        u'description',
        u'start',
        u'end',
        u'is_active',
        u'limit_to',
        u'created_by',
        u'vendor',
    )
    list_filter = (
        # u'created',
        # u'modified',
        u'start',
        u'end',
        u'is_active',
        'created_by',
        'vendor',
    )


@admin.register(VendorBrandRangeItem)
class VendorBrandRangeItemAdmin(admin.ModelAdmin):
    list_display = (u'id', u'brand_range', u'brand')
    list_filter = ('brand_range', 'brand')


@admin.register(CategoryProductRange)
class CategoryProductRangeAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'created',
        u'modified',
        u'title',
        u'description',
        u'start',
        u'end',
        u'is_active',
        u'limit_to',
        u'created_by',
        u'category',
    )
    list_filter = (
        # u'created',
        # u'modified',
        u'start',
        u'end',
        u'is_active',
        'created_by',
        'category',
    )


@admin.register(CategoryProductRangeItem)
class CategoryProductRangeItemAdmin(admin.ModelAdmin):
    list_display = (u'id', u'range', u'vendor_product')
    list_filter = ('range',)


@admin.register(VendorCategoryProductRange)
class VendorCategoryProductRangeAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'created',
        u'modified',
        u'title',
        u'description',
        u'start',
        u'end',
        u'is_active',
        u'limit_to',
        u'created_by',
        u'category',
        u'vendor',
    )
    list_filter = (
        # u'created',
        # u'modified',
        u'start',
        u'end',
        u'is_active',
        'created_by',
        'category',
        'vendor',
    )


@admin.register(VendorCategoryProductRangeItem)
class VendorCategoryProductRangeItemAdmin(admin.ModelAdmin):
    list_display = (u'id', u'range', u'vendor_product')
    list_filter = ('range',)


@admin.register(BrandProductRange)
class BrandProductRangeAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'created',
        u'modified',
        u'title',
        u'description',
        u'start',
        u'end',
        u'is_active',
        u'limit_to',
        u'created_by',
        u'brand',
    )
    list_filter = (
        # u'created',
        # u'modified',
        u'start',
        u'end',
        u'is_active',
        'created_by',
        'brand',
    )


@admin.register(BrandProductRangeItem)
class BrandProductRangeItemAdmin(admin.ModelAdmin):
    list_display = (u'id', u'range', u'vendor_product')
    list_filter = ('range',)


@admin.register(VendorBrandProductRange)
class VendorBrandProductRangeAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'created',
        u'modified',
        u'title',
        u'description',
        u'start',
        u'end',
        u'is_active',
        u'limit_to',
        u'created_by',
        u'brand',
        u'vendor',
    )
    list_filter = (
        # u'created',
        # u'modified',
        u'start',
        u'end',
        u'is_active',
        'created_by',
        'brand',
        'vendor',
    )


@admin.register(VendorBrandProductRangeItem)
class VendorBrandProductRangeItemAdmin(admin.ModelAdmin):
    list_display = (u'id', u'range', u'vendor_product')
    list_filter = ('range',)


@admin.register(CategoryBrandRange)
class CategoryBrandRangeAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'created',
        u'modified',
        u'title',
        u'description',
        u'start',
        u'end',
        u'is_active',
        u'limit_to',
        u'created_by',
        u'category',
    )
    list_filter = (
        # u'created',
        # u'modified',
        u'start',
        u'end',
        u'is_active',
        'created_by',
        'category',
    )


@admin.register(CategoryBrandRangeItem)
class CategoryBrandRangeItemAdmin(admin.ModelAdmin):
    list_display = (u'id', u'range', u'brand')
    list_filter = ('range', 'brand')


@admin.register(VendorCategoryBrandRange)
class VendorCategoryBrandRangeAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'created',
        u'modified',
        u'title',
        u'description',
        u'start',
        u'end',
        u'is_active',
        u'limit_to',
        u'created_by',
        u'category',
        u'vendor',
    )
    list_filter = (
        # u'created',
        # u'modified',
        u'start',
        u'end',
        u'is_active',
        'created_by',
        'category',
        'vendor',
    )


@admin.register(VendorCategoryBrandRangeItem)
class VendorCategoryBrandRangeItemAdmin(admin.ModelAdmin):
    list_display = (u'id', u'range', u'brand')
    list_filter = ('range', 'brand')


@admin.register(BrandCategoryRange)
class BrandCategoryRangeAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'created',
        u'modified',
        u'title',
        u'description',
        u'start',
        u'end',
        u'is_active',
        u'limit_to',
        u'created_by',
        u'brand',
    )
    list_filter = (
        # u'created',
        # u'modified',
        u'start',
        u'end',
        u'is_active',
        'created_by',
        'brand',
    )


@admin.register(BrandCategoryRangeItem)
class BrandCategoryRangeItemAdmin(admin.ModelAdmin):
    list_display = (u'id', u'range', u'category')
    list_filter = ('range', 'category')


@admin.register(VendorBrandCategoryRange)
class VendorBrandCategoryRangeAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'created',
        u'modified',
        u'title',
        u'description',
        u'start',
        u'end',
        u'is_active',
        u'limit_to',
        u'created_by',
        u'brand',
        u'vendor',
    )
    list_filter = (
        # u'created',
        # u'modified',
        u'start',
        u'end',
        u'is_active',
        'created_by',
        'brand',
        'vendor',
    )


@admin.register(VendorBrandCategoryRangeItem)
class VendorBrandCategoryRangeItemAdmin(admin.ModelAdmin):
    list_display = (u'id', u'range', u'category')
    list_filter = ('range', 'category')
