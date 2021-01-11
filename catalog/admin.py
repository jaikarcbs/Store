from dal import autocomplete
from django.contrib import admin

from myutils.views import product_stock_summary_export_as_csv_action, brand_export_as_csv_action
from .models import Country, StateProvince, Taxclass, EntryTax, \
    ShippingChargesSlab, Vendor, VendorAdminUser, Category, AttributeOption, \
    Product, ProductReview, ProductStockRecord, ProductStockSummary, \
    ProductAttribute, Range, RangeItem, VendorProduct, CompanyType, \
    VendorRange, VendorRangeItem, ProductCategories, City, \
    VendorBasedCommission, DeliveryOption, ProductVariationAttribute, \
    ProductReviewSummary, Brand, Picture, CategoryRange, CategoryRangeItem, \
    BrandRange, BrandRangeItem, VendorCategoryRange, VendorCategoryRangeItem, \
    VendorBrandRange, VendorBrandRangeItem, ZipCode, VendorZipCode, VendorShippingChargesGroup, District, \
    NoCancellationPolicy, NoCancellationPolicy, UsualShippingTime, WarrantyPolicy,FreeShippingOrderValue

from .models import CategoryProductRange, CategoryProductRangeItem, \
    VendorCategoryProductRange, VendorCategoryProductRangeItem, BrandProductRange, \
    BrandProductRangeItem, VendorBrandProductRange, VendorBrandProductRangeItem, \
    CategoryBrandRange, CategoryBrandRangeItem, VendorCategoryBrandRange, \
    VendorCategoryBrandRangeItem, BrandCategoryRange, BrandCategoryRangeItem, \
    VendorBrandCategoryRange, VendorBrandCategoryRangeItem, ProductOffer, ProductOfferItem, \
    PageChunk, PageChunkItem, Row, RowChunk, HomePageConfig, \
    HomePageConfigRow,CategoryLandingPageConfig,CategoryLandPageConfigRow,BrandLandingPageConfig,BrandLandingPageConfigRow, \
    VendorLandingPageConfig,VendorLandingPageConfigRow,VendorCategoryPageConfig,VendorCategoryPageConfigRow, \
    VendorBrandPageConfig,VendorBrandPageConfigRow,HomePageMainBanner,HomePageSubBanner1,HomePageSubBanner2,ShopByBrandBanner, \
    ShopByVendorBanner,OrderThankYouBanner, VendorCategoryCommission, VendorBrandCommission, VendorProductCommission, \
    PayableToVendor, PayableToVendorDetail,GmcProduct,GmcOldProduct,VendorOrderComm
from . import models

from mptt.admin import MPTTModelAdmin
from django import forms
from django.contrib.auth.models import User

from django.contrib.flatpages.admin import FlatpageForm, FlatPageAdmin
from django.contrib.flatpages.models import FlatPage
from tinymce.widgets import TinyMCE

from django.core.exceptions import ValidationError
from django.contrib import messages

from django.db.models import Q, Avg, Count
from django.db import transaction
from easy_select2 import select2_modelform
from .catalog_autocomplete_helpers import VendorProductChoiceField

from mptt.admin import MPTTModelAdmin
from ajax_select import make_ajax_form
from ajax_select.admin import AjaxSelectAdmin

from ajax_select.helpers import make_ajax_field
from ajax_select.fields import AutoCompleteSelectField, AutoCompleteSelectMultipleField
from .forms import PackageAdminForm
from .models import Package
# from catalog.models import Category as category2


# mixins *************************************
class AdminFormNonSuperUserSavePermissionDeniedMixin(object):

    def save_model(self, request, obj, form, change):
        # custom stuff here
        if not request.user.is_superuser:
            try:
                vendor_admin = VendorAdminUser.objects.get(user=request.user)
                # messages.error(request, "you do not have permission to make changes !")
                if vendor_admin is not None:
                    raise ValidationError(
                        "you do not have permission to make changes !")
            except VendorAdminUser.DoesNotExist:
                obj.save()
        else:
            obj.save()


class AdminFormWithRequestMixin(object):

    def get_form(self, request, obj=None, **kwargs):

        AdminForm = super(AdminFormWithRequestMixin, self).get_form(
            request, obj, **kwargs)

        class AdminFormWithRequest(AdminForm):

            def __new__(cls, *args, **kwargs):
                # kwargs['request'] = request
                return AdminForm(*args, **kwargs)

        return AdminFormWithRequest


class NonSuperUserSavePermissionDeniedAdminMixin(object):

    # def clean(self):
    #     if not self.request.user.is_superuser:
    #         raise ValidationError(
    #             "you do not have permission to make changes !")

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop('request', None)
        # Voila, now you can access request anywhere in your form methods by
        # using self.request!
        super(NonSuperUserSavePermissionDeniedAdminMixin, self).__init__(
            *args, **kwargs)

# *****************************
class PageForm(FlatpageForm):

    class Meta:
        fields = '__all__'
        model = FlatPage
        widgets = {
            'content': TinyMCE(attrs={'cols': 100, 'rows': 15}),
        }


class PageAdmin(FlatPageAdmin):

    """
    Page Admin
    """
    form = PageForm

admin.site.unregister(FlatPage)
admin.site.register(FlatPage, PageAdmin)


class CountryAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):

    class Meta:
        fields= '__all__'
        model = Country


class CountryAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin, admin.ModelAdmin):
    form = CountryAdminForm
    list_display = ('iso_code', 'name')
    search_fields = ('name',)
admin.site.register(Country, CountryAdmin)


class StateProvinceAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):

    class Meta:
        fields= '__all__'
        model = StateProvince


class StateProvinceAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin, admin.ModelAdmin):
    # class StateProvinceAdmin(admin.ModelAdmin):
    form = StateProvinceAdminForm
    list_display = ('iso_code', 'name', 'country')
    list_filter = ('country',)
    search_fields = ('name',)
    list_select_related =  ('country',)
admin.site.register(StateProvince, StateProvinceAdmin)


class DistrictAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        fields = '__all__'
        model = District


class DistrictAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin, admin.ModelAdmin):
    form = DistrictAdminForm
    list_display = (u'code', 'name', 'state')
    search_fields = ('name', 'state__name')
    list_filter = ('state',)
    list_select_related = ('state',)


admin.site.register(District, DistrictAdmin)


class CityAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        fields= '__all__'
        model = City

class CityAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin, admin.ModelAdmin):
# class CityAdmin(admin.ModelAdmin):
    form = CityAdminForm
    list_display = (u'id', 'name', 'district', 'state', 'is_capital', 'soundex_code',)
    list_filter = ('is_capital',)
    search_fields = ('name',)
    list_select_related = ('state',)
admin.site.register(City, CityAdmin)

class TaxclassAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        fields= '__all__'
        model = Taxclass

class TaxclassAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin, admin.ModelAdmin):
    form = TaxclassAdminForm

    list_display = (
        u'id',
        'created',
        'modified',
        'title',
        'description',
        'slug',
        'tax_percent',
    )
    #list_filter = ('created', 'modified')
    search_fields = ('slug',)
admin.site.register(Taxclass, TaxclassAdmin)


class EntryTaxAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        fields= '__all__'
        model = EntryTax

class EntryTaxAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin, admin.ModelAdmin):
    form = EntryTaxAdminForm
    list_display = (
        u'id',
        'created',
        'modified',
        'title',
        'description',
        'slug',
        'tax_percent',
        'state_province',
    )
    list_filter = ('state_province',)
    list_select_related = ('state_province',)
    search_fields = ('slug',)


admin.site.register(EntryTax, EntryTaxAdmin)


class VendorShippingChargesGroupForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        fields = '__all__'
        model = VendorShippingChargesGroup

    def clean(self):
        charges_apply_type = self.cleaned_data.get("charges_apply_type")
        vendor = self.cleaned_data.get("vendor")
        is_active = self.cleaned_data.get("is_active")

        qs = VendorShippingChargesGroup.objects.filter(charges_apply_type=charges_apply_type, vendor=vendor)

        if self.instance:
            qs = qs.exclude(id=self.instance.id)

        if qs.count() > 0:
            raise forms.ValidationError("This group is overlapping with another group. overlapping is not allowed !")

        if vendor is None:
            qs = VendorShippingChargesGroup.objects.filter(
                charges_apply_type=charges_apply_type, vendor__isnull=True,
                is_active=VendorShippingChargesGroup.ENABLED)
        else:
            qs = VendorShippingChargesGroup.objects.filter(
                charges_apply_type=charges_apply_type, vendor=vendor, is_active=VendorShippingChargesGroup.ENABLED)

        if self.instance:
            qs = qs.exclude(id=self.instance.id)

        if qs.count() > 0:
            raise forms.ValidationError(
                "This group is overlapping with another Active group. overlapping is not allowed !")

        return self.cleaned_data


class VendorShippingChargesGroupAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin,
                                      admin.ModelAdmin):
    form = VendorShippingChargesGroupForm

    list_display = (
        u'id',
        'created',
        'modified',
        'charges_apply_type',
        'vendor',
        'is_active'
    )

    list_filter = ('is_active', 'charges_apply_type', 'vendor')


admin.site.register(VendorShippingChargesGroup, VendorShippingChargesGroupAdmin)


class ShippingChargesSlabForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        fields = '__all__'
        model = ShippingChargesSlab

    def clean(self):
        shipping_charge_type = self.cleaned_data.get("shipping_charge_type")
        vendor_shipping_charges_group = self.cleaned_data.get("vendor_shipping_charges_group")
        from_grams = self.cleaned_data.get("from_grams")
        to_grams = self.cleaned_data.get("to_grams")
        from_price = self.cleaned_data.get("from_price")
        to_price = self.cleaned_data.get("to_price")

        qs = dict()
        if shipping_charge_type == VendorShippingChargesGroup.PRICE:
            if from_price >= to_price:
                raise forms.ValidationError("From slab should be less than To slab !")
            qs = ShippingChargesSlab.objects.filter(
                Q(shipping_charge_type=shipping_charge_type,
                  vendor_shipping_charges_group=vendor_shipping_charges_group) &
                ((Q(from_price__lte=from_price) & Q(to_price__gte=from_price)) |
                 (Q(from_price__lte=to_price) & Q(to_price__gte=to_price))))
        elif shipping_charge_type == VendorShippingChargesGroup.WEIGHT:
            if from_grams >= to_grams:
                raise forms.ValidationError("From slab should be less than To slab !")
            qs = ShippingChargesSlab.objects.filter(
                Q(shipping_charge_type=shipping_charge_type,
                  vendor_shipping_charges_group=vendor_shipping_charges_group) &
                ((Q(from_grams__lte=from_grams) & Q(to_grams__gte=from_grams)) |
                 (Q(from_grams__lte=to_grams) & Q(to_grams__gte=to_grams))))
        elif shipping_charge_type == VendorShippingChargesGroup.PRICE_WEIGHT:
            if from_grams >= to_grams or from_price >= to_price:
                raise forms.ValidationError("From slab should be less than To slab !")
            qs = ShippingChargesSlab.objects.filter(
                Q(shipping_charge_type=shipping_charge_type,
                  vendor_shipping_charges_group=vendor_shipping_charges_group) &
                (((Q(from_grams__lte=from_grams) & Q(to_grams__gte=from_grams)) |
                  (Q(from_grams__lte=to_grams) & Q(to_grams__gte=to_grams))) &
                 ((Q(from_price__lte=from_price) & Q(to_price__gte=from_price)) |
                  (Q(from_price__lte=to_price) & Q(to_price__gte=to_price)))))

        if self.instance:
            qs = qs.exclude(id=self.instance.id)

        if qs.count() > 0:
            raise forms.ValidationError("This slab is overlapping with another slab. overlapping is not allowed !")

        return self.cleaned_data


class ShippingChargesSlabAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin, admin.ModelAdmin):
    form = ShippingChargesSlabForm

    list_display = (
        u'id',
        'created',
        'modified',
        'shipping_charge_type',
        'vendor_shipping_charges_group',
        'from_grams',
        'to_grams',
        'from_price',
        'to_price',
        'amount',
    )
    list_filter = ('shipping_charge_type',)


admin.site.register(ShippingChargesSlab, ShippingChargesSlabAdmin)

admin.site.register(VendorAdminUser)


# making  vendor admin user inline to vendoradmin *****************************


class VendorAdminUserInline(admin.TabularInline):
    model = VendorAdminUser
    form = make_ajax_form(VendorAdminUser, {
        'user': 'staff_users',

    })

    list_display = (u'id', 'vendor', 'user')
    # list_filter = ('vendor', 'user')
    fields= ( 'vendor', 'user')
    def get_queryset(self, request):
        """Limit to current vendor's adminusers. """
        qs = super(VendorAdminUserInline, self).get_queryset(request)
        qs = qs.select_related('vendor').select_related('user')

        if request.user.is_superuser:
            return qs

        vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
        return qs.filter(vendor_id=vendor_admin_user.vendor_id)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'vendor':
            if not request.user.is_superuser:
                vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
                kwargs["queryset"] = Vendor.objects.filter(pk=vendor_admin_user.vendor_id)

        if db_field.name == 'user':
            if not request.user.is_superuser:
                vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
                vendor_admin_users_qs = VendorAdminUser.objects.filter(vendor_id=vendor_admin_user.vendor_id)
                user_ids = [vendor_admin.user_id for vendor_admin in vendor_admin_users_qs]

                kwargs["queryset"] = User.objects.filter(pk__in=user_ids, is_staff=True)
            else:
                kwargs["queryset"] = User.objects.filter(is_staff=True)


        return super(VendorAdminUserInline, self).formfield_for_foreignkey(
            db_field, request, **kwargs)

VendorForm = select2_modelform(Vendor, attrs={'width': '250px'})

class VendorAdmin(admin.ModelAdmin):
    # form = VendorForm
    form = make_ajax_form(Vendor, {
        'brands': 'brand',
        'locations': 'location',

    })

    inlines = [VendorAdminUserInline, ]
    list_display = (
        u'id',
        'created',
        'modified',
        'title',
        'description',
        'slug',
        'company_type',
        'year_established',
        'no_of_employees',
        'logo',
        'landing_page_banner',
        'signature_seal',
        'punch_line',
        'meta_keywords',
        'meta_description',
        'addressline1',
        'addressline2',
        'city',
        'state',
        'zipcode',
        'phone_number',
        'fax',
        'email',
        'contact_person',
        'contact_person_email',
        'contact_person_phone',
        'exact_business_name',
        'pan_number',
        'tin',
        # 'tan',
        'cst',
        'drug_license_number',
        'drug_license_date',
        'bank_account_name',
        'bank_account_no',
        'bank_ifsc_code',
        'do_you_sell_online',
        'no_of_outlets',
        'product_categories_interested_in',
        'website',
        'status',
        'all_postcode',
    )
    list_filter = ('state', 'company_type',)
    search_fields = ('slug',)

    exclude = ('tan' ,)
    list_select_related = ( 'city', 'state', 'company_type',)

    def get_queryset(self, request):
        """Limit to current vendor's adminusers. """
        qs = super(VendorAdmin, self).get_queryset(request)
        if request.user.is_superuser:
            return qs

        vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
        return qs.filter(pk=vendor_admin_user.vendor_id)


admin.site.register(Vendor, VendorAdmin)

# *********************************


class CategoryAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        fields = '__all__'
        model = Category

class CategoryAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin, admin.ModelAdmin):
    form = CategoryAdminForm

    list_display = (
        u'id',
        'created',
        'modified',
        'name',
        'slug',
        'vendor',
        'description',
        'is_active',
        'meta_keywords',
        'meta_description',
        'parent',
        'commission_percent',
        'show_in_main_menu',
        'menu_order',
        u'lft',
        u'rght',
        u'tree_id',
        u'level',
    )
    list_filter = ('is_active', 'parent' , 'show_in_main_menu', )
    prepopulated_fields = {'slug': ['name']}

    list_display_links = ('name',)
    list_per_page = 20
    search_fields = [
        'slug', 'name', 'description', 'meta_keywords', 'meta_description']
    exclude = ('created', 'modified',)

    list_select_related = ('parent', )
admin.site.register(Category, CategoryAdmin)
# admin.site.register(Category, MPTTModelAdmin)

# *****************************************
class AttributeOptionAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        fields = '__all__'
        model = AttributeOption

class AttributeOptionAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin, admin.ModelAdmin):
    form = AttributeOptionAdminForm

    list_display = (
        u'id',
        'created',
        'modified',
        'title',
        'description',
        'slug',
        'sort_order',
        'show_in_filter',
        'show_in_right_nav',
    )
    # list_filter = ('created', 'modified')
    search_fields = ('slug',)
admin.site.register(AttributeOption, AttributeOptionAdmin)


class ProductCategoriesAdminInline(admin.TabularInline):
    model = ProductCategories
    # list_display = (u'id', 'product', 'category')
    # list_filter = ('category',)
    # raw_id_fields = ('product',)
    form = make_ajax_form(ProductCategories, {
        # 'title': 'vendor_products',
        'category': 'category',
          })

    def get_queryset(self, request):
        """Limit to current vendor's context. """
        qs = super(ProductCategoriesAdminInline, self).get_queryset(request)

        qs = qs.select_related('category')

        return qs


class ProductAttributeAdminInline(admin.TabularInline):
    model = ProductAttribute
    # list_display = (u'id', 'product', 'attribute', 'value')
    # list_filter = ('attribute',)
    # raw_id_fields = ('product',)

    # form = make_ajax_form(ProductAttribute, {
    #     'product': 'products',
    #       })

    def get_queryset(self, request):
        """Limit to current vendor's context. """
        qs = super(ProductAttributeAdminInline, self).get_queryset(request)

        qs = qs.select_related('attribute')

        return qs


class ProductVariationAttributeInline(admin.TabularInline):
    '''
    Tabular Inline View for ProductVariationAttribute
    '''
    model = ProductVariationAttribute
    # min_num = 3
    # max_num = 20
    extra = 1
    # raw_id_fields = ('product',)
    def get_queryset(self, request):
        """Limit to current vendor's context. """
        qs = super(ProductVariationAttributeInline, self).get_queryset(request)

        qs = qs.select_related('attribute').select_related('product')

        return qs


class ProductAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        fields = '__all__'
        model = Product
        # widgets = {'base_product' : autocomplete.ModelSelect2(url='product-autocomplete'),}


    def clean(self):
        is_base_product = self.cleaned_data.get("is_base_product")
        is_a_product_variant = self.cleaned_data.get("is_a_product_variant")
        base_product = self.cleaned_data.get("base_product")

        # import pdb; pdb.set_trace()
        if is_base_product == True and is_a_product_variant==True:
            raise forms.ValidationError(
                "A Product cannot be a base product and a variant product at the same time !" )

        if is_a_product_variant == True and not base_product:
            raise forms.ValidationError(
                "Please select a base product !" )

        if is_base_product == True and base_product:
            raise forms.ValidationError(
                "Please de select base product. A base product cannot have a base product !" )
        return self.cleaned_data





class IntraStateTaxInline(admin.TabularInline):
    '''
    Tabular Inline View for IntraStateTax
    '''
    model = models.IntraStateTax
    # min_num = 3
    # max_num = 20
    # extra = 1
    # raw_id_fields = (,)

@admin.register( models.IntraStateTax)
class IntraStateTaxAdmin(AjaxSelectAdmin):
    form = make_ajax_form(models.IntraStateTax, {
        'product': 'products',
    })
    list_display = (
        u'product',
    )

class InterStateTaxInline(admin.TabularInline):
    '''
    Tabular Inline View for InterStateTax
    '''
    model = models.InterStateTax
    # form = make_ajax_form(models.InterStateTax, {
    #     'product': 'products',
    # })
    # min_num = 3
    # max_num = 20
    # extra = 1
    # raw_id_fields = (,)
@admin.register(models.InterStateTax)
class InterStateTaxAdmin(AjaxSelectAdmin):
    form = make_ajax_form(models.InterStateTax, {
        'product': 'products',
    })
    list_display = (
        u'product',
    )

class ProductAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin, admin.ModelAdmin,):
    form = ProductAdminForm
    inlines = [ProductAttributeAdminInline, ProductCategoriesAdminInline, ProductVariationAttributeInline, InterStateTaxInline, IntraStateTaxInline]
    list_display = (
        u'id',
        'created',
        'modified',
        'title',
        'is_base_product',
        'is_a_product_variant',
        'base_product',
        'slug',
        'manufacturer',
        'brand',
        'sku',
        'is_active',
        'is_bestseller',
        'is_featured',
        'quantity',
        'cod_not_applicable',
        'meta_keywords',
        'meta_description',
        'image',
        'image2',
        'image3',
        'image4',
        'image_thumbnail',
        'image_thumbnail2',
        'image_thumbnail3',
        'image_thumbnail4',
        'image_caption',
        'weight_in_grams',
        'tax_class',
        'technical_sheet_filepath',
        'brochure_url',
        'directions_for_use_url',
        'stock_alert_threshold_qty',
    )
    list_filter = (
        # 'created',
        # 'modified',
        'is_active',
        'is_bestseller',
        'is_featured',
        'tax_class',
        'is_base_product',
        'is_a_product_variant',
        'cod_not_applicable',
    )
    exclude = ('categories',)
    # raw_id_fields = ('categories','base_product')
    search_fields = ('title',)

    # list_select_related = ('base_product', 'tax_class',)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == 'base_product':
            kwargs["queryset"] = Product.objects.filter(is_base_product = True, is_active=True)


        return super(ProductAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)

admin.site.register(Product, ProductAdmin)


# review : product review --autocomplete
class ProductReviewAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        fields = '__all__'
        model = ProductReview
        # widgets =  {'vendor_product' : autocomplete.ModelSelect2(url='vendorproduct-autocomplete'),}
        # form = make_ajax_form(ProductReview,{
        #     'vendor_product': 'vendor_products',
        #     'user':'staff_users',
        #   })



    vendor_product = AutoCompleteSelectField('vendor_products', required=True, help_text=None)
    user = AutoCompleteSelectField('cust_users', required=True, help_text=None)



class ProductReviewAdmin(AdminFormWithRequestMixin,admin.ModelAdmin):
    form = ProductReviewAdminForm
    # form =make_ajax_form(ProductReview,{
    #     # 'title': 'vendor_products',
    #     'vendor_product': 'vendor_products',
    #     'user':'staff_users',

    #       })

    # print(request)
    list_display = (
        u'id',
        'vendor_product',
        'user',
        'title',
        'created',
        'rating',
        'is_approved',
        'content',
    )
    list_filter = ('is_approved',)
    ordering = ['created']
    search_fields = ['user', 'content', 'title']
    # # raw_id_fields = ('vendor_product',)
    # readonly_fields = ('user',)
    list_select_related = ('vendor_product__vendor', 'vendor_product__product', 'user',)

    def get_queryset(self, request):
        """Limit to current vendor's context. """
        qs = super(ProductReviewAdmin, self).get_queryset(request)
        qs = qs.select_related('vendor_product__product')\
            .select_related('vendor_product__vendor')\
            .select_related('user')

        if request.user.is_superuser:
            return qs

        vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
        return qs.filter(vendor_product__vendor_id=vendor_admin_user.vendor_id)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == 'vendor_product':
            kwargs["queryset"] = VendorProduct.objects.all().\
                select_related('vendor').\
                select_related('product')


        return super(ProductReviewAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)

    def save_model(self, request, obj, form, change):
        if request.user.is_superuser:
            with transaction.atomic():
                obj.save()

                # create or update summary
                rating_dict=ProductReview.objects.filter(vendor_product=obj.vendor_product, is_approved=True).aggregate(Avg('rating'), Count('rating'))
                # print rating_dict

                try:
                    review_summary=ProductReviewSummary.objects.get(vendor_product= obj.vendor_product)
                    review_summary.rating = rating_dict['rating__avg']
                    review_summary.number_of_users = rating_dict['rating__count']
                    review_summary.save()

                except Exception as e:
                    ProductReviewSummary.objects.create(vendor_product=obj.vendor_product, rating= rating_dict["rating__avg"], number_of_users=rating_dict["rating__count"] )

        else:
            raise ValidationError("you do not have permission to make changes !")

admin.site.register(ProductReview, ProductReviewAdmin)



# @admin.register(ProductReview)
# class ProductReview(AjaxSelectAdmin):
#     form = make_ajax_form(ProductReview, {
#         'vendor_product': 'vendor_products',
#         'user':'staff_users',
#            })

#     list_display = (
#         u'product',
#         'user',
#     )
# # @admin.register(Product, ProductAdmin)
# class ProductAdmin(AjaxSelectAdmin):
#     form = make_ajax_form(Product, {
#         'categories': 'category',
#     })
#     list_display = (
#         u'categories',
#     )


# class ProductReviewSummaryForm(forms.ModelForm):
#     class Meta:
#         model = ProductReviewSummary
#         fields = '__all__'
#         # widgets = {'vendor_product': autocomplete.ModelSelect2(url='vendorproduct-autocomplete'),}

class ProductReviewSummaryAdmin(admin.ModelAdmin):
    # form = ProductReviewSummaryForm
    form = make_ajax_form(ProductReviewSummary, {
        # 'title': 'vendor_products',
        'vendor_product':'vendor_products',
          })

    list_display = (u'id', 'vendor_product', 'rating', 'number_of_users')
    list_select_related = ('vendor_product__product', 'vendor_product__vendor',)
    # raw_id_fields = ('vendor_product',)

    def get_queryset(self, request):
        """Limit to current vendor's context. """
        qs = super(ProductReviewSummaryAdmin, self).get_queryset(request)
        qs = qs.select_related('vendor_product__product')\
            .select_related('vendor_product__vendor')

        if request.user.is_superuser:
            return qs

        vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
        return qs.filter(vendor_product__vendor_id=vendor_admin_user.vendor_id)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == 'vendor_product':
            kwargs["queryset"] = VendorProduct.objects.all().\
                select_related('vendor').\
                select_related('product')


        return super(ProductReviewSummaryAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)
admin.site.register(ProductReviewSummary, ProductReviewSummaryAdmin)



# class ProductStockRecordAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
#     # vendor_product = VendorProductChoiceField(queryset=VendorProduct.objects.all(), \
#     #     widget=autocomplete.ModelSelect2(url='vendorproduct-autocomplete'))
#     class Meta:
#         fields = '__all__'
#         model = ProductStockRecord
#         widgets= {
#             'vendor_product': autocomplete.ModelSelect2(url='vendorproduct-autocomplete')
#             }

class ProductStockRecordAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin, admin.ModelAdmin):
    # form = ProductStockRecordAdminForm
    form = make_ajax_form(ProductStockRecord,{
        # 'title': 'vendor_products',
        'vendor_product':'vendor_products',
          })



    list_display = (
        u'id',
        'created',
        'modified',
        'get_vendor',
        'get_product',
        'quantity',
        'allocated_quantity',
    )
    # list_filter = ('created', 'modified')
    # raw_id_fields = ('vendor_product',)
    # search_fields = ('vendor_product__product__title',)


    # def get_readonly_fields(self, request, obj=None):
    #     if obj:  # editing an existing object
    #         return self.readonly_fields + ('vendor_product', 'quantity', 'allocated_quantity', 'created', 'modified',)
    #     return self.readonly_fields

    def get_queryset(self, request):
        """Limit Pages to those that belong to the request's user."""

        qs = super(ProductStockRecordAdmin, self).get_queryset(request)
        qs = qs.select_related('vendor_product').select_related('vendor_product__vendor').\
            select_related('vendor_product__product')
        if request.user.is_superuser:
            # It is mine, all mine. Just return everything.
            return qs

        vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
        return qs.filter(vendor_product__vendor_id=vendor_admin_user.vendor_id)

    # def formfield_for_foreignkey(self, db_field, request, **kwargs):
    #     """Limit choices to only your vendor."""

    #     if db_field.name == 'vendor_product':
    #         if not request.user.is_superuser:
    #             vendor_admin_user = VendorAdminUser.objects.get(
    #                 user=request.user)
    #             kwargs["queryset"] = VendorProduct.objects.filter(
    #                 vendor_id=vendor_admin_user.vendor_id, product__is_active=True, is_active=True)

    #     return super(ProductStockRecordAdmin, self).formfield_for_foreignkey(
    #         db_field, request, **kwargs)

admin.site.register(ProductStockRecord, ProductStockRecordAdmin)

class ProductStockSummaryAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        fields = '__all__'
        model = ProductStockSummary

class ProductStockSummaryAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin, admin.ModelAdmin):
    form = ProductStockSummaryAdminForm

    list_display = (
        u'id',
        'created',
        'modified',
        'vendor_product',
        'get_product',
        'get_vendor',
        'quantity',
    )
    # list_filter = ('created', 'modified')
    # raw_id_fields = ('vendor_product',)
    search_fields = ('vendor_product__product__title',)

    actions = [product_stock_summary_export_as_csv_action('Export selected PrdStkSmr as CSV file')]

    def get_actions(self, request):
        actions = super(ProductStockSummaryAdmin, self).get_actions(request)

        if not request.user.is_superuser:
            if 'Export selected PrdStkSmr as CSV file' in actions:
                del actions['Export selected PrdStkSmr as CSV file']
        return actions

    def get_queryset(self, request):
        """Limit Pages to those that belong to the request's user."""

        qs = super(ProductStockSummaryAdmin, self).get_queryset(request)
        qs = qs.select_related('vendor_product__product').select_related('vendor_product__vendor')
        if request.user.is_superuser:
            # It is mine, all mine. Just return everything.
            return qs

        vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
        return qs.filter(vendor_product__vendor_id=vendor_admin_user.vendor_id)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'vendor_product':
            if not request.user.is_superuser:
                vendor_admin_user = VendorAdminUser.objects.get(
                    user=request.user)
                kwargs["queryset"] = VendorProduct.objects\
                    .filter(vendor_id=vendor_admin_user.vendor_id, \
                    product__is_active=True, is_active=True).select_related('product').\
                    prefetch_related('vendor')
            else:
                kwargs["queryset"] = VendorProduct.objects\
                    .filter( product__is_active=True, is_active=True).select_related('product').\
                    prefetch_related('vendor')


        return super(ProductStockSummaryAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)

admin.site.register(ProductStockSummary, ProductStockSummaryAdmin)



class RangeItemForm( forms.ModelForm):
    # vendor_product = VendorProductChoiceField(queryset=VendorProduct.objects.all(), \
    #     widget=autocomplete.ModelSelect2(url='vendorproduct-autocomplete'))
    class Meta:
        fields = '__all__'
        model = RangeItem
        widgets= {
            'vendor_product': autocomplete.ModelSelect2(url='vendorproduct-autocomplete')
            }

class RangeItemAdminInline(admin.TabularInline):
    form = RangeItemForm
    model = RangeItem
    list_display = (u'id', 'range', 'vendor_product')
    list_filter = ('range',)
    list_select_related = ('vendor_product__product', 'vendor_product__vendor',)
    raw_id_fields = ['vendor_product',]

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        # if db_field.name == 'created_by':
        #     if not request.user.is_superuser:
        #         kwargs["queryset"] = User.objects.filter(
        #             pk=request.user.id)

        if db_field.name == 'vendor_product':
            if not request.user.is_superuser:
                vendor_admin_user = VendorAdminUser.objects.get(
                    user=request.user)
                kwargs["queryset"] = VendorProduct.objects\
                    .filter(vendor_id=vendor_admin_user.vendor_id, \
                    product__is_active=True, is_active=True).select_related('product').\
                    select_related('vendor')
            else:
                kwargs["queryset"] = VendorProduct.objects\
                    .filter( product__is_active=True, is_active=True).select_related('product').\
                    select_related('vendor')

        # return super(RangeItemAdminInline, self).formfield_for_foreignkey(
        #     db_field, request, **kwargs)

        formfield = super(RangeItemAdminInline, self).formfield_for_foreignkey(db_field, request, **kwargs)
        if db_field.name == 'vendor_product':
            choices = getattr(request, '_vendor_product_choices_cache', None)
            if choices is None:
                request._vendor_product_choices_cache = choices = list(formfield.choices)
            formfield.choices = choices

        return formfield



class RangeAdmin(admin.ModelAdmin):
    inlines = [RangeItemAdminInline, ]
    list_display = (
        u'id',
        'created',
        'modified',
        'title',
        'description',
        'start',
        'end',
        'is_active',
        'limit_to',
        'created_by',
    )
    list_filter = (
        # 'created',
        # 'modified',
        'start',
        'end',
        'is_active',
        'created_by',
    )

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'created_by':
            if not request.user.is_superuser:
                kwargs["queryset"] = User.objects.filter(
                    pk=request.user.id , is_staff = True)
            else:
                kwargs["queryset"] = User.objects.filter(is_staff = True)


        # elif db_field.name == 'vendor_product':
        #     if not request.user.is_superuser:
        #         vendor_admin_user = VendorAdminUser.objects.get(
        #             user=request.user)
        #         kwargs["queryset"] = VendorProduct.objects\
        #             .filter(vendor_id=vendor_admin_user.vendor_id, \
        #             product__is_active=True, is_active=True).select_related('product').\
        #             prefetch_related('vendor')
        #     else:
        #         kwargs["queryset"] = VendorProduct.objects\
        #             .filter( product__is_active=True, is_active=True).select_related('product').\
        #             prefetch_related('vendor')


        return super(RangeAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)
admin.site.register(Range, RangeAdmin)

# ****************************************


class NoCancellationPolicyInline(admin.TabularInline):
    model = NoCancellationPolicy
    raw_id_fields = ('vendor_product',)


class UsualShippingTimeInline(admin.TabularInline):
    model = UsualShippingTime
    raw_id_fields = ('vendor_product',)


class WarrantyPolicyInline(admin.TabularInline):
    model = WarrantyPolicy
    raw_id_fields = ('vendor_product',)


class VendorProductForm(forms.ModelForm):

        class Meta:
            model = VendorProduct
            fields = '__all__'
            widgets =  {'product' : autocomplete.ModelSelect2(url='product-autocomplete')}


class VendorProductAdmin(admin.ModelAdmin):
    inlines = [NoCancellationPolicyInline, UsualShippingTimeInline, WarrantyPolicyInline]

    form = VendorProductForm

    list_display = (
        u'id',
        'created',
        'modified',
        'get_title',
        'vendor',
        'product',
        'price_incl_tax',
        'price_excl_tax',
        'discount_percent',
        'updated_by',
        'sku',
        'vendor_page_rank' ,
        'cat_page_rank' ,
        'brand_page_rank' ,
        'home_cat_page_rank' ,
        'home_brand_page_rank'
    )
    list_filter = ('vendor', 'updated_by')
    # raw_id_fields = ('product',)
    search_fields = ('product__title',)
    list_select_related = ('vendor', 'product', 'updated_by',)
    exclude = ('updated_by',)

    def save_model(self, request, obj, form, change):
        obj.updated_by = request.user
        obj.save()

    def get_queryset(self, request):
        """Limit to vendors's products"""

        qs = super(VendorProductAdmin, self).get_queryset(request)
        qs = qs.select_related('vendor').select_related('product').select_related('updated_by')
        if request.user.is_superuser:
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
                    pk=vendor_admin_user.vendor_id)

        return super(VendorProductAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)
admin.site.register(VendorProduct, VendorProductAdmin)

#  ********************************************
class CompanyTypeAdmin(admin.ModelAdmin):
    list_display = (u'id', 'name')
    search_fields = ('name',)
admin.site.register(CompanyType, CompanyTypeAdmin)


# making vendor range items inline to vendor range************************
class VendorRangeItemForm(forms.ModelForm):
    class Meta:
        model = VendorRangeItem
        fields = '__all__'
        widgets = {'vendor_product': autocomplete.ModelSelect2(url= 'vendorproduct-autocomplete'),}

class VendorRangeItemAdminInline(admin.TabularInline):
    form = VendorRangeItemForm
    model = VendorRangeItem
    list_display = (u'id', 'range', 'vendor_product')
    list_filter = ('range',)
    list_select_related = ('vendor_product__product', 'vendor_product__vendor', )
    raw_id_fields = ['vendor_product',]
    def get_queryset(self, request):
        """Limit to vendors's products"""

        qs = super(VendorRangeItemAdminInline, self).get_queryset(request)
        qs = qs.select_related('vendor_product__vendor').select_related('vendor_product__product')

        if request.user.is_superuser:
            return qs

        vendor_admin_user = VendorAdminUser.objects.select_related('vendor').get(user=request.user)
        return qs.filter(vendor=vendor_admin_user.vendor)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'vendor_product':
            if not request.user.is_superuser:
                vendor_admin_user = VendorAdminUser.objects.get(
                    user=request.user)
                kwargs["queryset"] = VendorProduct.objects.filter(
                    pk=vendor_admin_user.vendor_id).select_related('vendor').\
                    select_related('product')

            else:
                kwargs["queryset"] = VendorProduct.objects.all().select_related('vendor').\
                    select_related('product')

        # return super(VendorRangeItemAdminInline, self).formfield_for_foreignkey(
        #     db_field, request, **kwargs)

        formfield = super(VendorRangeItemAdminInline, self).formfield_for_foreignkey(db_field, request, **kwargs)
        if db_field.name == 'vendor_product':
            choices = getattr(request, '_vendor_product_choices_cache', None)
            if choices is None:
                request._vendor_product_choices_cache = choices = list(formfield.choices)
            formfield.choices = choices

        return formfield

class VendorRangeAdmin(admin.ModelAdmin):
    inlines = [VendorRangeItemAdminInline, ]
    list_display = (
        u'id',
        'created',
        'modified',
        'title',
        'description',
        'start',
        'end',
        'is_active',
        'vendor',
        'limit_to',
        'created_by',
    )
    list_filter = (
        # 'created',
        # 'modified',
        'start',
        'end',
        'is_active',
        'vendor',
        'created_by',
    )

    list_select_related = ('vendor', 'created_by',)

    def get_queryset(self, request):
        """Limit to vendors's products"""

        qs = super(VendorRangeAdmin, self).get_queryset(request)
        qs = qs.select_related('vendor').select_related('created_by')

        if request.user.is_superuser:
            return qs

        vendor_admin_user = VendorAdminUser.objects.select_related('vendor').get(user=request.user)
        return qs.filter(vendor=vendor_admin_user.vendor)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'vendor':
            if not request.user.is_superuser:
                vendor_admin_user = VendorAdminUser.objects.get(
                    user=request.user)
                kwargs["queryset"] = Vendor.objects.filter(
                    pk=vendor_admin_user.vendor_id)

            else:
                kwargs["queryset"] = Vendor.objects.all()

        return super(VendorRangeAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)

    add_exclude = ('created_by', )
    edit_exclude = ('created_by',)

    def add_view(self, *args, **kwargs):
        self.exclude = getattr(self, 'add_exclude', ())
        return super(VendorRangeAdmin, self).add_view(*args, **kwargs)

    def change_view(self, *args, **kwargs):
        self.exclude = getattr(self, 'edit_exclude', ())
        return super(VendorRangeAdmin, self).change_view(*args, **kwargs)

    def save_model(self, request, obj, form, change):
        # custom stuff here
        obj.created_by = request.user
        obj.save()

admin.site.register(VendorRange, VendorRangeAdmin)

class VendorBasedCommissionAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        fields = '__all__'
        model = VendorBasedCommission

class VendorBasedCommissionAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin, admin.ModelAdmin):
    form = VendorBasedCommissionAdminForm

    list_display = (u'id', 'category', 'vendor', 'commission_percent')
    list_filter = ('category',)# 'vendor')

    list_select_related = ('category', 'vendor',)
    def get_queryset(self, request):
        """Limit to current vendor's adminusers. """
        qs = super(VendorBasedCommissionAdmin, self).get_queryset(request)

        qs = qs.select_related('category').select_related('vendor')

        if request.user.is_superuser:
            return qs

        vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
        return qs.filter(vendor_id=vendor_admin_user.vendor_id)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'vendor':
            if not request.user.is_superuser:
                vendor_admin_user = VendorAdminUser.objects.get(
                    user=request.user)
                kwargs["queryset"] = Vendor.objects.filter(
                    pk=vendor_admin_user.vendor_id)

        return super(VendorBasedCommissionAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)

admin.site.register(VendorBasedCommission, VendorBasedCommissionAdmin)

class DeliveryOptionAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        fields = '__all__'
        model = DeliveryOption

class DeliveryOptionAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin, admin.ModelAdmin):
    form = DeliveryOptionAdminForm

    list_display = (u'id', 'title', 'description', 'percent')
admin.site.register(DeliveryOption, DeliveryOptionAdmin)

# class BrandCategoryMapInline(admin.TabularInline):
#     '''
#     Tabular Inline View for BrandCategoryMap
#     '''
#     model = BrandCategoryMap
#     # min_num = 3
#     # max_num = 20
#     extra = 1
#     # raw_id_fields = (,)

#     list_display = (u'id', 'brand', 'category')
#     list_filter = ('brand', 'category')


BrandForm = select2_modelform(Brand, attrs={'width': '250px'})


class BrandAdmin(admin.ModelAdmin):

    form = BrandForm
    list_display = (
        u'id',
        'created',
        'modified',
        'title',
        'description',
        'slug',
    )

    actions = [brand_export_as_csv_action("Export selected Brand's as CSV file")]

    # list_filter = ('created', 'modified')
    # raw_id_fields = ('categories',)
    search_fields = ('slug',)
admin.site.register(Brand, BrandAdmin)

# class BrandCategoryMapAdmin(admin.ModelAdmin):
#     list_display = (u'id', 'brand', 'category')
#     list_filter = ('brand', 'category')
# admin.site.register(BrandCategoryMap, BrandCategoryMapAdmin)



class PictureAdmin(admin.ModelAdmin):
    list_display = (u'id', 'title', 'description', 'slug', 'file')
    search_fields = ('slug',)
admin.site.register(Picture, PictureAdmin)





class CategoryRangeItemAdminInline(admin.TabularInline):
    model = CategoryRangeItem
    list_display = (u'id', 'category_range', 'category')
    list_filter = ('category_range',)
    list_select_related = ('category',)
    raw_id_fields = ['category',]


class CategoryRangeAdmin(admin.ModelAdmin):
    inlines = [CategoryRangeItemAdminInline, ]
    list_display = (
        u'id',
        'created',
        'modified',
        'title',
        'description',
        'start',
        'end',
        'is_active',
        'limit_to',
        'created_by',
    )
    list_filter = (
        # 'created',
        # 'modified',
        'start',
        'end',
        'is_active',
        'created_by',
    )

    list_select_related = ('created_by',)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'created_by':
            if not request.user.is_superuser:
                kwargs["queryset"] = User.objects.filter(
                    pk=request.user.id, is_staff=True)
            else:
                kwargs["queryset"] = User.objects.filter(is_staff=True)

        return super(CategoryRangeAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)
admin.site.register(CategoryRange, CategoryRangeAdmin)

class BrandRangeItemAdminInline(admin.TabularInline):
    model = BrandRangeItem
    list_display = (u'id', 'brand_range', 'brand')
    list_filter = ('brand_range',)
    raw_id_fields = ['brand',]
    list_select_related = ('brand',)


class BrandRangeAdmin(admin.ModelAdmin):
    inlines = [BrandRangeItemAdminInline, ]
    list_display = (
        u'id',
        'created',
        'modified',
        'title',
        'description',
        'start',
        'end',
        'is_active',
        'limit_to',
        'created_by',
    )
    list_filter = (
        # 'created',
        # 'modified',
        'start',
        'end',
        'is_active',
        'created_by',
    )

    list_select_related = ('created_by',)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'created_by':
            if not request.user.is_superuser:
                kwargs["queryset"] = User.objects.filter(
                    pk=request.user.id, is_staff=True)
            else:
                kwargs["queryset"] = User.objects.filter(is_staff=True)

        return super(BrandRangeAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)
admin.site.register(BrandRange, BrandRangeAdmin)



class VendorCategoryRangeItemAdminInline(admin.TabularInline):
    model = VendorCategoryRangeItem
    list_display = (u'id', 'category_range', 'category')
    list_filter = ('category_range',)
    raw_id_fields = ['category',]
    list_select_related = ('category',)

class VendorCategoryRangeAdmin(admin.ModelAdmin):
    inlines = [VendorCategoryRangeItemAdminInline, ]
    list_display = (
        u'id',
        'created',
        'modified',
        'title',
        'description',
        'start',
        'end',
        'is_active',
        'vendor',
        'limit_to',
        'created_by',
    )
    list_filter = (
        # 'created',
        # 'modified',
        'start',
        'end',
        'is_active',
        'vendor',
        'created_by',
    )

    list_select_related = ('vendor', 'created_by',)

    def get_queryset(self, request):
        """Limit to vendors's products"""

        qs = super(VendorCategoryRangeAdmin, self).get_queryset(request)
        qs = qs.select_related('created_by').select_related('vendor')

        if request.user.is_superuser:

            return qs

        vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
        return qs.select_related().filter(vendor=vendor_admin_user.vendor)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'vendor':
            if not request.user.is_superuser:
                vendor_admin_user = VendorAdminUser.objects.get(
                    user=request.user)
                kwargs["queryset"] = Vendor.objects.filter(
                    pk=vendor_admin_user.vendor_id)

        elif db_field.name == 'created_by':
            if not request.user.is_superuser:
                kwargs["queryset"] = User.objects.filter(
                    pk=request.user.id, is_staff=True)
            else:
                kwargs["queryset"] = User.objects.filter(is_staff=True)

        return super(VendorCategoryRangeAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)

    add_exclude = ('created_by', )
    edit_exclude = ('created_by',)

    def add_view(self, *args, **kwargs):
        self.exclude = getattr(self, 'add_exclude', ())
        return super(VendorCategoryRangeAdmin, self).add_view(*args, **kwargs)

    def change_view(self, *args, **kwargs):
        self.exclude = getattr(self, 'edit_exclude', ())
        return super(VendorCategoryRangeAdmin, self).change_view(*args, **kwargs)

    def save_model(self, request, obj, form, change):
        # custom stuff here
        obj.created_by = request.user
        obj.save()

admin.site.register(VendorCategoryRange, VendorCategoryRangeAdmin)

class VendorBrandRangeItemAdminInline(admin.TabularInline):
    model = VendorBrandRangeItem
    list_display = (u'id', 'brand_range', 'brand')
    list_filter = ('brand_range',)
    raw_id_fields = ['brand',]
    list_select_related = ('brand',)

class VendorBrandRangeAdmin(admin.ModelAdmin):
    inlines = [VendorBrandRangeItemAdminInline, ]
    list_display = (
        u'id',
        'created',
        'modified',
        'title',
        'description',
        'start',
        'end',
        'is_active',
        'vendor',
        'limit_to',
        'created_by',
    )
    list_filter = (
        # 'created',
        # 'modified',
        'start',
        'end',
        'is_active',
        'vendor',
        'created_by',
    )

    list_select_related = ('vendor', 'created_by',)

    def get_queryset(self, request):
        """Limit to vendors's products"""

        qs = super(VendorBrandRangeAdmin, self).get_queryset(request)
        qs = qs.select_related('vendor').select_related('created_by')

        if request.user.is_superuser:
            return qs

        vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
        return qs.select_related().filter(vendor=vendor_admin_user.vendor)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'vendor':
            if not request.user.is_superuser:
                vendor_admin_user = VendorAdminUser.objects.get(
                    user=request.user)
                kwargs["queryset"] = Vendor.objects.filter(
                    pk=vendor_admin_user.vendor_id)

        elif db_field.name == 'created_by':
            if not request.user.is_superuser:
                kwargs["queryset"] = User.objects.filter(
                    pk=request.user.id, is_staff=True)
            else:
                kwargs["queryset"] = User.objects.filter(is_staff=True)

        return super(VendorBrandRangeAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)

    add_exclude = ('created_by', )
    edit_exclude = ('created_by',)

    def add_view(self, *args, **kwargs):
        self.exclude = getattr(self, 'add_exclude', ())
        return super(VendorBrandRangeAdmin, self).add_view(*args, **kwargs)

    def change_view(self, *args, **kwargs):
        self.exclude = getattr(self, 'edit_exclude', ())
        return super(VendorBrandRangeAdmin, self).change_view(*args, **kwargs)

    def save_model(self, request, obj, form, change):
        # custom stuff here
        obj.created_by = request.user
        obj.save()

admin.site.register(VendorBrandRange, VendorBrandRangeAdmin)


class HsnCodeAdmin(admin.ModelAdmin):
    '''
        Admin View for HsnCode
    '''
    list_display = ('chapter' , 'title' , 'slug', 'description' ,)

    # list_filter = ('',)
    # inlines = [
    #     Inline,
    # ]
    # raw_id_fields = ('',)
    # readonly_fields = ('',)
    # search_fields = ('',)

admin.site.register(models.HsnCode, HsnCodeAdmin)

# admin.site.register(models.IntraStateTax)
# admin.site.register(models.InterStateTax)




# product ranges for brand, cat ************************************

class CategoryProductRangeItemForm( forms.ModelForm):
    # vendor_product = VendorProductChoiceField(queryset=VendorProduct.objects.all(), \
    #     widget=autocomplete.ModelSelect2(url='vendorproduct-autocomplete'))
    class Meta:
        fields = '__all__'
        model = CategoryProductRangeItem
        widgets= {
            'vendor_product': autocomplete.ModelSelect2(url='product-autocomplete')
            }

class CategoryProductRangeItemInline(admin.TabularInline):
    '''
    Tabular Inline View for CategoryProductRangeItem
    '''
    form =  CategoryProductRangeItemForm
    model = CategoryProductRangeItem
    list_select_related = ('vendor_product__product', 'vendor_product__vendor',)
    # min_num = 3
    # max_num = 20
    # extra = 1
    raw_id_fields = ['vendor_product',]
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'vendor_product':

            if not request.user.is_superuser:
                vendor_admin_user = VendorAdminUser.objects.get(
                    user=request.user)
                kwargs["queryset"] = VendorProduct.objects\
                    .filter(vendor_id=vendor_admin_user.vendor_id, \
                    product__is_active=True, is_active=True).select_related('product').\
                    select_related('vendor')
            else:
                kwargs["queryset"] = VendorProduct.objects\
                    .filter( product__is_active=True, is_active=True).select_related('product').\
                    select_related('vendor')


        return super(CategoryProductRangeItemInline, self).formfield_for_foreignkey(
            db_field, request, **kwargs)



@admin.register(CategoryProductRange)
class CategoryProductRangeAdmin(admin.ModelAdmin):
    inlines=[CategoryProductRangeItemInline,]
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
        # 'created_by',
        'category',
    )


# @admin.register(CategoryProductRangeItem)
# class CategoryProductRangeItemAdmin(admin.ModelAdmin):
#     list_display = (u'id', u'range', u'vendor_product')
#     list_filter = ('range', 'vendor_product')


class VendorCategoryProductRangeItemForm( forms.ModelForm):
    # vendor_product = VendorProductChoiceField(queryset=VendorProduct.objects.all(), \
    #     widget=autocomplete.ModelSelect2(url='vendorproduct-autocomplete'))
    class Meta:
        fields = '__all__'
        model = VendorCategoryProductRangeItem
        widgets= {
            'vendor_product': autocomplete.ModelSelect2(url='vendorproduct-autocomplete')
            }

class VendorCategoryProductRangeItemInline(admin.TabularInline):
    '''
    Tabular Inline View for VendorCategoryProductRangeItem
    '''
    form = VendorCategoryProductRangeItemForm
    model = VendorCategoryProductRangeItem
    # min_num = 3
    # max_num = 20
    # extra = 1
    # raw_id_fields = (,)
    list_select_related = ('vendor_product__product', 'vendor_product__vendor', )
    raw_id_fields = ['vendor_product',]
    def get_queryset(self, request):
        """Limit to vendors's products"""

        qs = super(VendorCategoryProductRangeItemInline, self).get_queryset(request)
        qs = qs.select_related('vendor_product__vendor').select_related('vendor_product__product')

        if request.user.is_superuser:
            return qs

        vendor_admin_user = VendorAdminUser.objects.select_related('vendor').get(user=request.user)
        return qs.filter(vendor=vendor_admin_user.vendor)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'vendor_product':
            if not request.user.is_superuser:
                vendor_admin_user = VendorAdminUser.objects.get(
                    user=request.user)
                kwargs["queryset"] = VendorProduct.objects.filter(
                    pk=vendor_admin_user.vendor_id).select_related('vendor').\
                    select_related('product')

            else:
                kwargs["queryset"] = VendorProduct.objects.all().select_related('vendor').\
                    select_related('product')

        return super(VendorCategoryProductRangeItemInline, self).formfield_for_foreignkey(
            db_field, request, **kwargs)


@admin.register(VendorCategoryProductRange)
class VendorCategoryProductRangeAdmin(admin.ModelAdmin):
    inlines=[VendorCategoryProductRangeItemInline,]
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
        # 'created_by',
        'category',
        # 'vendor',
    )

    def get_queryset(self, request):
        """Limit to vendors's products"""

        qs = super(VendorCategoryProductRangeAdmin, self).get_queryset(request)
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

        if db_field.name == 'created_by':

            # if not request.user.is_superuser:
            kwargs["queryset"] = User.objects.filter(pk=request.user.id)

        return super(VendorCategoryProductRangeAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)


# @admin.register(VendorCategoryProductRangeItem)
# class VendorCategoryProductRangeItemAdmin(admin.ModelAdmin):
#     list_display = (u'id', u'range', u'vendor_product')
#     list_filter = ('range', 'vendor_product')

class BrandProductRangeItemForm( forms.ModelForm):
    # vendor_product = VendorProductChoiceField(queryset=VendorProduct.objects.all(), \
    #     widget=autocomplete.ModelSelect2(url='vendorproduct-autocomplete'))
    class Meta:
        fields = '__all__'
        model = BrandProductRangeItem
        widgets= {
            'vendor_product': autocomplete.ModelSelect2(url='product-autocomplete')
            }

class BrandProductRangeItemInline(admin.TabularInline):
    '''
    Tabular Inline View for BrandProductRangeItem
    '''
    form = BrandProductRangeItemForm
    model = BrandProductRangeItem
    # min_num = 3
    # max_num = 20
    # extra = 1
    raw_id_fields = ('vendor_product',)
    list_select_related = ('vendor_product__product', 'vendor_product__vendor',)
    # min_num = 3
    # max_num = 20
    # extra = 1
    # raw_id_fields = (,)
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'vendor_product':

            if not request.user.is_superuser:
                vendor_admin_user = VendorAdminUser.objects.get(
                    user=request.user)
                kwargs["queryset"] = VendorProduct.objects\
                    .filter(vendor_id=vendor_admin_user.vendor_id, \
                    product__is_active=True, is_active=True).select_related('product').\
                    select_related('vendor')
            else:
                kwargs["queryset"] = VendorProduct.objects\
                    .filter( product__is_active=True, is_active=True).select_related('product').\
                    select_related('vendor')


        return super(BrandProductRangeItemInline, self).formfield_for_foreignkey(
            db_field, request, **kwargs)


@admin.register(BrandProductRange)
class BrandProductRangeAdmin(admin.ModelAdmin):
    inlines=[BrandProductRangeItemInline,]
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
        # 'created_by',
        'brand',
    )


# @admin.register(BrandProductRangeItem)
# class BrandProductRangeItemAdmin(admin.ModelAdmin):
#     list_display = (u'id', u'range', u'vendor_product')
#     list_filter = ('range', 'vendor_product')

class VendorBrandProductRangeItemForm( forms.ModelForm):
    # vendor_product = VendorProductChoiceField(queryset=VendorProduct.objects.all(), \
    #     widget=autocomplete.ModelSelect2(url='vendorproduct-autocomplete'))
    class Meta:
        fields = '__all__'
        model = VendorBrandProductRangeItem
        widgets= {
            'vendor_product': autocomplete.ModelSelect2(url='vendorproduct-autocomplete')
            }

class VendorBrandProductRangeItemInline(admin.TabularInline):
    '''
    Tabular Inline View for VendorBrandProductRangeItem
    '''
    form = VendorBrandProductRangeItemForm
    model = VendorBrandProductRangeItem
    # min_num = 3
    # max_num = 20
    # extra = 1
    # raw_id_fields = (,)

    list_select_related = ('vendor_product__product', 'vendor_product__vendor', )
    raw_id_fields = ['vendor_product',]
    def get_queryset(self, request):
        """Limit to vendors's products"""

        qs = super(VendorBrandProductRangeItemInline, self).get_queryset(request)
        qs = qs.select_related('vendor_product__vendor').select_related('vendor_product__product')

        if request.user.is_superuser:
            return qs

        vendor_admin_user = VendorAdminUser.objects.select_related('vendor').get(user=request.user)
        return qs.filter(vendor=vendor_admin_user.vendor)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'vendor_product':
            if not request.user.is_superuser:
                vendor_admin_user = VendorAdminUser.objects.get(
                    user=request.user)
                kwargs["queryset"] = VendorProduct.objects.filter(
                    pk=vendor_admin_user.vendor_id).select_related('vendor').\
                    select_related('product')

            else:
                kwargs["queryset"] = VendorProduct.objects.all().select_related('vendor').\
                    select_related('product')

        return super(VendorBrandProductRangeItemInline, self).formfield_for_foreignkey(
            db_field, request, **kwargs)


@admin.register(VendorBrandProductRange)
class VendorBrandProductRangeAdmin(admin.ModelAdmin):
    inlines=[VendorBrandProductRangeItemInline,]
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
        # 'created_by',
        'brand',
        # 'vendor',
    )
    def get_queryset(self, request):
        """Limit to vendors's products"""

        qs = super(VendorBrandProductRangeAdmin, self).get_queryset(request)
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
        if db_field.name == 'created_by':
            # if not request.user.is_superuser:
            kwargs["queryset"] = User.objects.filter(pk=request.user.id)

        return super(VendorBrandProductRangeAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)


# @admin.register(VendorBrandProductRangeItem)
# class VendorBrandProductRangeItemAdmin(admin.ModelAdmin):
#     list_display = (u'id', u'range', u'vendor_product')
#     list_filter = ('range', 'vendor_product')

class CategoryBrandRangeItemInline(admin.TabularInline):
    '''
    Tabular Inline View for CategoryBrandRangeItem
    '''
    model = CategoryBrandRangeItem
    # min_num = 3
    # max_num = 20
    # extra = 1
    raw_id_fields = ('range',)


@admin.register(CategoryBrandRange)
class CategoryBrandRangeAdmin(admin.ModelAdmin):
    inlines=[CategoryBrandRangeItemInline,]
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
        # 'created_by',
        'category',
    )


# @admin.register(CategoryBrandRangeItem)
# class CategoryBrandRangeItemAdmin(admin.ModelAdmin):
#     list_display = (u'id', u'range', u'brand')
#     list_filter = ('range', 'brand')


class VendorCategoryBrandRangeItemInline(admin.TabularInline):
    '''
    Tabular Inline View for VendorCategoryBrandRangeItem
    '''
    model = VendorCategoryBrandRangeItem
    # min_num = 3
    # max_num = 20
    # extra = 1
    raw_id_fields = ('range',)

@admin.register(VendorCategoryBrandRange)
class VendorCategoryBrandRangeAdmin(admin.ModelAdmin):
    inlines=[VendorCategoryBrandRangeItemInline,]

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
        # 'created_by',
        'category',
        # 'vendor',
    )

    def get_queryset(self, request):
        """Limit to vendors's products"""

        qs = super(VendorCategoryBrandRangeAdmin, self).get_queryset(request)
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

        if db_field.name == 'created_by':
            # if not request.user.is_superuser:
            kwargs["queryset"] = User.objects.filter(pk=request.user.id)

        return super(VendorCategoryBrandRangeAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)

# @admin.register(VendorCategoryBrandRangeItem)
# class VendorCategoryBrandRangeItemAdmin(admin.ModelAdmin):
#     list_display = (u'id', u'range', u'brand')
#     list_filter = ('range', 'brand')


class BrandCategoryRangeItemInline(admin.TabularInline):
    '''
    Tabular Inline View for BrandCategoryRangeItem
    '''
    model = BrandCategoryRangeItem
    # min_num = 3
    # max_num = 20
    # extra = 1
    raw_id_fields = ('range',)


@admin.register(BrandCategoryRange)
class BrandCategoryRangeAdmin(admin.ModelAdmin):
    inlines=[BrandCategoryRangeItemInline,]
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
        # 'created_by',
        'brand',
    )


# @admin.register(BrandCategoryRangeItem)
# class BrandCategoryRangeItemAdmin(admin.ModelAdmin):
#     list_display = (u'id', u'range', u'category')
#     list_filter = ('range', 'category')

class VendorBrandCategoryRangeItemInline(admin.TabularInline):
    '''
    Tabular Inline View for VendorBrandCategoryRangeItem
    '''
    model = VendorBrandCategoryRangeItem
    # min_num = 3
    # max_num = 20
    # extra = 1
    raw_id_fields = ('range',)


@admin.register(VendorBrandCategoryRange)
class VendorBrandCategoryRangeAdmin(admin.ModelAdmin):
    inlines=[VendorBrandCategoryRangeItemInline,]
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
        # 'created_by',
        'brand',
        # 'vendor',
    )

    def get_queryset(self, request):
        """Limit to vendors's products"""

        qs = super(VendorBrandCategoryRangeAdmin, self).get_queryset(request)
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

        if db_field.name == 'created_by':
            # if not request.user.is_superuser:
            # vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
            kwargs["queryset"] = User.objects.filter(pk=request.user.id)

        return super(VendorBrandCategoryRangeAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)


# @admin.register(VendorBrandCategoryRangeItem)
# class VendorBrandCategoryRangeItemAdmin(admin.ModelAdmin):
#     list_display = (u'id', u'range', u'category')
#     list_filter = ('range', 'category')


class ZipCodeAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        u'slug',
        u'zipcode',
        u'serviceable',
        u'cash_on_delivery',
        u'prepaid',
        u'delivery_within_days',
        u'city_name',
        u'city',
        u'district',
        u'state',
        u'country'
    )
    list_filter = (
        u'country',
        u'serviceable',
        u'cash_on_delivery',
        u'state',
    )

    readonly_fields = (u'slug', )

    fieldsets = (
        ('ZipCode Details', {'fields': (u'slug', u'zipcode', u'serviceable', u'cash_on_delivery', u'prepaid',
                                        u'delivery_within_days',)}),
        ('Location Details', {'fields': (u'city_name', u'city', u'district', u'state', u'country', )})
    )

    def get_readonly_fields(self, request, obj=None):
        # editing an existing object
        if obj:
            return self.readonly_fields + (u'zipcode', u'country')
        return self.readonly_fields


admin.site.register(ZipCode, ZipCodeAdmin)

from myecommshop import settings

class VendorZipCodeAdmin(admin.ModelAdmin):
    if settings.ECOMM_COUNTRY == "UK":
        list_display = (
            u'id',
            u'vendor',
            u'outward_code',
            u'radius',
            u'delivery_within_days',
        )
    else:
        list_display = (
            u'id',
            u'vendor',
            u'zipcode',
            u'delivery_within_days'
        )
        
    list_filter = (
        u'vendor',
        u'delivery_within_days'
    )


admin.site.register(VendorZipCode, VendorZipCodeAdmin)



class ProductOfferItemInline(admin.TabularInline):
    '''
        Tabular Inline View for ProductOfferItem
    '''
    model = ProductOfferItem
    raw_id_fields = ('vendor_product',)

class ProductOfferAdmin(admin.ModelAdmin):
    inlines =[ProductOfferItemInline,]
    list_display = (
        'vendor',
        'is_active',
        'offer_text',
        'created_by' ,
        )
    # list_filter = ('vendor', 'is_active')
admin.site.register(ProductOffer, ProductOfferAdmin)



class PageChunkItemInline(admin.TabularInline):
    '''
        Tabular Inline View for PageChunkItem
    '''
    model = PageChunkItem

    form = make_ajax_form(PageChunkItem, {
        # fieldname: channel_name
        'vendor_product': 'vendor_products',
        'category': 'category',
        'brand': 'brand',
    })


    # min_num = 3
    # max_num = 20
    # extra = 1
    # raw_id_fields = ('vendor_product',)


# class PageChunkModelForm( forms.ModelForm ):
#     def clean(self):
#         cleaned_data = self.cleaned_data
#         # print(cleaned_data.get("title"))
#         # if cleaned_data.get("title")  and not cleaned_data.get('description'):
#         #     error_text = 'Description field mandatory '
#         #     raise forms.ValidationError(error_text)
#         return cleaned_data

# @admin.register(PageChunk)
class PageChunkAdmin(admin.ModelAdmin):
    # form = PageChunkModelForm

    form = make_ajax_form(PageChunk, {
        # fieldname: channel_name
        'created_by': 'staff_users',
        'category': 'category',
        'brand': 'brand',
    })

    inlines=[PageChunkItemInline,]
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
        u'chunk_type',
        u'time_interval_in_secs',
        u'show_in_app_only',
        u'category',
        u'brand',
        u'vendor',
    )
    list_filter = (
        u'title',
        # u'modified',
        # u'start',
        # u'end',
        # u'is_active',
        'created_by',
        # u'show_in_app_only',
        'category',
        'brand',
        'vendor',
    )

admin.site.register(PageChunk, PageChunkAdmin)


class RowChunkInline(admin.TabularInline):
    '''
        Tabular Inline View for RowChunk
    '''
    model = RowChunk
    # min_num = 3
    # max_num = 20
    # extra = 1
    raw_id_fields = ('row','page_chunk',)


# class RowModelForm( forms.ModelForm ):
#     def clean(self):
#         cleaned_data = self.cleaned_data
#         # print(cleaned_data.get("title"))
#         # if cleaned_data.get("title")  and not cleaned_data.get('description'):
#         #     error_text = 'Description field mandatory '
#         #     raise forms.ValidationError(error_text)
#         return cleaned_data

class RowAdmin(admin.ModelAdmin):
    # form = RowModelForm
    inlines=[RowChunkInline,]
    list_display = (
        u'id',
        u'created',
        u'modified',
        u'seq_no',
    )
    list_filter = (
    )

admin.site.register(Row, RowAdmin)

class HomePageConfigRowInline(admin.TabularInline):
    '''
        Tabular Inline View for HomePageConfigRow
    '''
    model = HomePageConfigRow
    # min_num = 3
    # max_num = 20
    # extra = 1
    # raw_id_fields = ('row','page_chunk',)

class HomePageConfigModelForm( forms.ModelForm ):
    def clean(self):
        cleaned_data = self.cleaned_data
        # print(cleaned_data.get("main_banner"))
        # if cleaned_data.get("main_banner"):
        #     home_page_config = HomePageConfig.objects.first()
        #     # if home_page_config:
        #     #     raise forms.ValidationError("Only One Record allowed with site.")

        return cleaned_data

class HomePageConfigAdmin(admin.ModelAdmin):
    form = HomePageConfigModelForm
    inlines=[HomePageConfigRowInline,]
    list_display = (
        u'id',
        u'created',
        u'modified',
        # u'main_banner',
        # u'sub_banner1',
        # u'sub_banner2',
        u'height',
        u'main_banner_cols',
        u'sub_banner_cols',
    )
    list_filter = (
    )

admin.site.register(HomePageConfig, HomePageConfigAdmin)
admin.site.register(HomePageConfigRow)

# # @admin.register(PageChunkItem)
# # class PageChunkItemAdmin(admin.ModelAdmin):
# #     list_display = (
# #         u'id',
# #         u'page_chunk',
# #         u'vendor_product',
# #         u'image',
# #         u'category',
# #         u'brand',
# #     )
# #     list_filter = ('page_chunk', 'category', 'brand')

# class CategoryLandingPageChunkModelForm( forms.ModelForm ):
#     def clean(self):
#         cleaned_data = self.cleaned_data
#         # print(cleaned_data.get("title"))
#         # if cleaned_data.get("title")  and not cleaned_data.get('description'):
#         #     error_text = 'Description field mandatory '
#         #     raise forms.ValidationError(error_text)
#         return cleaned_data

# @admin.register(CategoryLandingPageChunk)
# class CategoryLandingPageChunkAdmin(admin.ModelAdmin):
#     form = CategoryLandingPageChunkModelForm
#     inlines=[PageChunkItemInline,]
#     list_display = (
#         u'id',
#         u'created',
#         u'modified',
#         u'title',
#         u'description',
#         u'start',
#         u'end',
#         u'is_active',
#         u'limit_to',
#         u'created_by',
#         u'chunk_type',
#         u'chunk_layout_type',
#         u'seq',
#         u'time_interval_in_secs',
#         u'show_in_app_only',
#         u'banner_type',
#         u'category',
#         u'brand',
#         u'vendor',
#     )
#     list_filter = (
#         # u'created',
#         # u'modified',
#         # u'start',
#         # u'end',
#         # u'is_active',
#         # 'created_by',
#         # u'show_in_app_only',
#         'category',
#         'brand',
#         'vendor',
#     )

#     def get_queryset(self, request):
#         return self.model.objects.filter(chunk_type__in=['cat-banner', 'cat-range', 'cat-prod-range', 'cat-brand-range',])

# class BrandLandingPageChunkModelForm( forms.ModelForm ):
#     def clean(self):
#         cleaned_data = self.cleaned_data
#         # print(cleaned_data.get("title"))
#         # if cleaned_data.get("title")  and not cleaned_data.get('description'):
#         #     error_text = 'Description field mandatory '
#         #     raise forms.ValidationError(error_text)
#         return cleaned_data

# @admin.register(BrandLandingPageChunk)
# class BrandLandingPageChunkAdmin(admin.ModelAdmin):
#     form = BrandLandingPageChunkModelForm
#     inlines=[PageChunkItemInline,]
#     list_display = (
#         u'id',
#         u'created',
#         u'modified',
#         u'title',
#         u'description',
#         u'start',
#         u'end',
#         u'is_active',
#         u'limit_to',
#         u'created_by',
#         u'chunk_type',
#         u'chunk_layout_type',
#         u'seq',
#         u'time_interval_in_secs',
#         u'show_in_app_only',
#         u'banner_type',
#         u'category',
#         u'brand',
#         u'vendor',
#     )
#     list_filter = (
#         # u'created',
#         # u'modified',
#         # u'start',
#         # u'end',
#         # u'is_active',
#         # 'created_by',
#         # u'show_in_app_only',
#         'category',
#         'brand',
#         'vendor',
#     )

#     def get_queryset(self, request):
#         return self.model.objects.filter(chunk_type__in=['brand-banner', 'brand-range', 'brand-prod-range', 'brand-cat-range',])

# class VendorCategoryPageChunkModelForm( forms.ModelForm ):
#     def clean(self):
#         cleaned_data = self.cleaned_data
#         # print(cleaned_data.get("title"))
#         # if cleaned_data.get("title")  and not cleaned_data.get('description'):
#         #     error_text = 'Description field mandatory '
#         #     raise forms.ValidationError(error_text)
#         return cleaned_data

# @admin.register(VendorCategoryPageChunk)
# class VendorCategoryPageChunkAdmin(admin.ModelAdmin):
#     form = VendorCategoryPageChunkModelForm
#     inlines=[PageChunkItemInline,]
#     list_display = (
#         u'id',
#         u'created',
#         u'modified',
#         u'title',
#         u'description',
#         u'start',
#         u'end',
#         u'is_active',
#         u'limit_to',
#         u'created_by',
#         u'chunk_type',
#         u'chunk_layout_type',
#         u'seq',
#         u'time_interval_in_secs',
#         u'show_in_app_only',
#         u'banner_type',
#         u'category',
#         u'brand',
#         u'vendor',
#     )
#     list_filter = (
#         # u'created',
#         # u'modified',
#         # u'start',
#         # u'end',
#         # u'is_active',
#         # 'created_by',
#         # u'show_in_app_only',
#         'category',
#         'brand',
#         'vendor',
#     )

#     def get_queryset(self, request):
#         return self.model.objects.filter(chunk_type__in=['vendor-cat-banner', 'vendor-cat-range', 'vendor-cat-prod-range', 'vendor-cat-brand-range',])

# class VendorBrandPageChunkModelForm( forms.ModelForm ):
#     def clean(self):
#         cleaned_data = self.cleaned_data
#         # print(cleaned_data.get("title"))
#         # if cleaned_data.get("title")  and not cleaned_data.get('description'):
#         #     error_text = 'Description field mandatory '
#         #     raise forms.ValidationError(error_text)
#         return cleaned_data

# @admin.register(VendorBrandPageChunk)
# class VendorBrandPageChunkAdmin(admin.ModelAdmin):
#     form = VendorBrandPageChunkModelForm
#     inlines=[PageChunkItemInline,]
#     list_display = (
#         u'id',
#         u'created',
#         u'modified',
#         u'title',
#         u'description',
#         u'start',
#         u'end',
#         u'is_active',
#         u'limit_to',
#         u'created_by',
#         u'chunk_type',
#         u'chunk_layout_type',
#         u'seq',
#         u'time_interval_in_secs',
#         u'show_in_app_only',
#         u'banner_type',
#         u'category',
#         u'brand',
#         u'vendor',
#     )
#     list_filter = (
#         # u'created',
#         # u'modified',
#         # u'start',
#         # u'end',
#         # u'is_active',
#         # 'created_by',
#         # u'show_in_app_only',
#         'category',
#         'brand',
#         'vendor',
#     )

#     def get_queryset(self, request):
#         return self.model.objects.filter(chunk_type__in=['vendor-brand-banner', 'vendor-brand-range', 'vendor-brand-prod-range', 'vendor-brand-cat-range',])

# class VendorLandingPageChunkModelForm( forms.ModelForm ):
#     def clean(self):
#         cleaned_data = self.cleaned_data
#         # print(cleaned_data.get("title"))
#         # if cleaned_data.get("title")  and not cleaned_data.get('description'):
#         #     error_text = 'Description field mandatory '
#         #     raise forms.ValidationError(error_text)
#         return cleaned_data

# @admin.register(VendorLandingPageChunk)
# class VendorLandingPageChunkAdmin(admin.ModelAdmin):
#     form = VendorLandingPageChunkModelForm
#     inlines=[PageChunkItemInline,]
#     list_display = (
#         u'id',
#         u'created',
#         u'modified',
#         u'title',
#         u'description',
#         u'start',
#         u'end',
#         u'is_active',
#         u'limit_to',
#         u'created_by',
#         u'chunk_type',
#         u'chunk_layout_type',
#         u'seq',
#         u'time_interval_in_secs',
#         u'show_in_app_only',
#         u'banner_type',
#         u'category',
#         u'brand',
#         u'vendor',
#     )
#     list_filter = (
#         # u'created',
#         # u'modified',
#         # u'start',
#         # u'end',
#         # u'is_active',
#         # 'created_by',
#         # u'show_in_app_only',
#         'category',
#         'brand',
#         'vendor',
#     )

#     def get_queryset(self, request):
#         return self.model.objects.filter(chunk_type__in=['vendor-brand-banner', 'vendor-brand-range', 'vendor-brand-prod-range', 'vendor-brand-cat-range',])

# admin.site.register(HomePageChunk)
# admin.site.register(CategoryLandingPageChunk)
# admin.site.register(BrandLandingPageChunk)
# admin.site.register(VendorCategoryPageChunk)
# admin.site.register(VendorBrandPageChunk)
# admin.site.register(RowChunk)
# admin.site.register(PageChunk)
# admin.site.register(HomePageConfig)
# admin.site.register(HomePageConfigRow)
admin.site.register(CategoryLandingPageConfig)
admin.site.register(CategoryLandPageConfigRow)
admin.site.register(BrandLandingPageConfig)
admin.site.register(BrandLandingPageConfigRow)
admin.site.register(VendorLandingPageConfig)
admin.site.register(VendorLandingPageConfigRow)
admin.site.register(VendorCategoryPageConfig)
admin.site.register(VendorCategoryPageConfigRow)
admin.site.register(VendorBrandPageConfig)
admin.site.register(VendorBrandPageConfigRow)
admin.site.register(HomePageMainBanner)
admin.site.register(HomePageSubBanner1)
admin.site.register(HomePageSubBanner2)
admin.site.register(ShopByBrandBanner)
admin.site.register(ShopByVendorBanner)
admin.site.register(OrderThankYouBanner)
# admin.site.register(VendorCategoryCommission)
# admin.site.register(VendorBrandCommission)
admin.site.register(VendorOrderComm)

@admin.register(VendorProductCommission)
class VendorProductCommissionAdmin(AjaxSelectAdmin):
    form = make_ajax_form(VendorProductCommission, {

        'vendor_product': 'vendor_products'
    })
    list_display = (
        'id',
        'created',
        'modified',
        'vendor_product',
        u'commission',

    )

@admin.register(VendorCategoryCommission)
class VendorCategoryCommissionAdmin(AjaxSelectAdmin):
    form = make_ajax_form(VendorCategoryCommission, {

        'vendor': 'vendors',
        'category': 'category'
    })
    list_display = (
        'id',
        'created',
        'modified',
        'vendor_category',
        u'commission',

    )

@admin.register(VendorBrandCommission)
class VendorBrandCommissionAdmin(AjaxSelectAdmin):
    form = make_ajax_form(VendorBrandCommission, {
        'vendor': 'vendors',
        'brand': 'brand'
    })
    list_display = (
        'id',
        'created',
        'modified',

       'vendor_brand',
        # 'brand',
        u'commission',

    )


admin.site.register(PayableToVendor)
admin.site.register(PayableToVendorDetail)




#     vendor_product = AutoCompleteSelectField('vendor_products', required=True, help_text=None)



#     form = GmcProductAdminForm

admin.site.register(FreeShippingOrderValue)
class GmcProductAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        fields = '__all__'
        model = GmcProduct

class GmcProductAdmin(AdminFormWithRequestMixin,admin.ModelAdmin):
    form = GmcProductAdminForm
    list_display = (
        u'id',
        'vendor_product',
        'offer_id',
        'publish',
        'cust_lbl0',
        'cust_lbl1',
        'cust_lbl2',
        'cust_lbl3',
        'cust_lbl4',
    )
    list_filter = ('vendor_product',)
    search_fields = ['offer_id', 'vendor_product',]
    list_select_related = ('vendor_product', )

admin.site.register(GmcProduct,GmcProductAdmin)

class GmcOldProductAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        fields = '__all__'
        model = GmcOldProduct

class GmcOldProductAdmin(AdminFormWithRequestMixin,admin.ModelAdmin):
    form = GmcOldProductAdminForm
    list_display = (
        u'id',
        'old_offer_id',
        'old_name',
        'title',
        'cust_label1',

    )
    list_filter = ('old_name','title')
    search_fields = ['old_offer_id', 'old_name','title','cust_label1']

admin.site.register(GmcOldProduct,GmcOldProductAdmin)





from django.contrib.flatpages.admin import FlatPageAdmin
from django.contrib.flatpages.models import FlatPage
from django.utils.translation import gettext_lazy as _

# Define a new FlatPageAdmin
class FlatPageAdmin(FlatPageAdmin):
    fieldsets = (
        (None, {'fields': ('url', 'title', 'content', 'sites')}),
        (_('Advanced options'), {
            'classes': ('collapse',),
            'fields': (
                'enable_comments',
                'registration_required',
                'template_name',
            ),
        }),
    )

# Re-register FlatPageAdmin
admin.site.unregister(FlatPage)
admin.site.register(FlatPage, FlatPageAdmin)

@admin.register(Package)
class PackageAdmin(admin.ModelAdmin):
    form = PackageAdminForm
    list_display = (
        u'id',
        'title',
        'discount_percent',
        'prod_ids',
    )
    list_filter = ('title',)
    search_fields = ['title', ]

