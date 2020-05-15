from django import forms
from django.contrib import admin
from django.contrib.auth.models import User
from django.db.models import Q

from catalog.admin import NonSuperUserSavePermissionDeniedAdminMixin, AdminFormNonSuperUserSavePermissionDeniedMixin, \
    AdminFormWithRequestMixin
from catalog.models import VendorProduct, Category, Brand
from checkout.models import Order
from executive.models import Executive, ExecutiveCustomer, Payment, Resource, OfferBanner, BannerItem, \
    CommissionSlab, CommissionAgainstOrder, PaymentLine, CommissionSlabApplicableItem, ExecutiveCollectedOffer


class ExecutiveCustomerInline(admin.StackedInline):
    model = ExecutiveCustomer
    extra = 0


class ExecutiveAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        fields = '__all__'
        model = Executive


@admin.register(Executive)
class ExecutiveAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin, admin.ModelAdmin):
    form = ExecutiveAdminForm
    inlines = [ExecutiveCustomerInline]
    list_display = (
        u'id',
        'user',
        'created',
        'modified',
        'nth_executive_in_city',
        'email',
        'phone',
        'alternate_phone',
        'area_of_operation',
        'bank_name',
        'account_holder_name',
        'account_no',
        'ifsc_code',
        'bank_branch',
        'name',
        'address_1',
        'address_2',
        'city',
        'city_name',
        'state',
        'country',
        'zip',
        'is_employee',
        'company_name',

    )
    list_filter = ['is_employee', 'user__is_active', ('state', admin.RelatedOnlyFieldListFilter), ]

    list_select_related = ('area_of_operation', 'city__district', 'state')

    search_fields = ('user__username', 'user__email', 'user__first_name', 'user__last_name', 'area_of_operation__name',
                     'city__name', 'state__name', 'company_name')

    # readonly_fields = ('user',)


class PaymentLineInline(admin.StackedInline):
    model = PaymentLine
    extra = 1

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "commission_against_order":
            kwargs["queryset"] = CommissionAgainstOrder.objects.filter(is_payment_done=False).select_related()
        return super(PaymentLineInline, self).formfield_for_foreignkey(db_field, request, **kwargs)


class PaymentAdmin(admin.ModelAdmin):
    inlines = [PaymentLineInline]
    list_display = (
        u'id',
        'executive',
        'amount',
        'account_name',
        'account_no',
        'account_ifsc_code',
        'account_bank_name',
        'account_branch',
        'transaction_ref_no',
        'executive_confirmed',
        'payment_by'
    )

    list_filter = [
        ('payment_by', admin.RelatedOnlyFieldListFilter),
        'executive'
    ]

    search_fields = ('transaction_ref_no', 'account_no', 'executive__user__username')

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == 'payment_by':
            kwargs["queryset"] = User.objects.filter(Q(is_superuser=True) | Q(is_staff=True))

        return super(PaymentAdmin, self).formfield_for_foreignkey(db_field, request, **kwargs)

    def save_model(self, request, obj, form, change):
        user = request.user

        obj.payment_by = user

        return super(PaymentAdmin, self).save_model(request, obj, form, change)


admin.site.register(Payment, PaymentAdmin)


class CommissionSlabApplicableItemInline(admin.StackedInline):
    model = CommissionSlabApplicableItem
    extra = 0

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "commission_slab":
            kwargs["queryset"] = CommissionSlab.objects.filter().select_related()
        if db_field.name == "category":
            kwargs["queryset"] = Category.objects.filter().select_related()
        if db_field.name == "brand":
            kwargs["queryset"] = Brand.objects.filter().select_related()
        if db_field.name == "vendor_product":
            kwargs["queryset"] = VendorProduct.objects.filter().select_related()
        return super(CommissionSlabApplicableItemInline, self).formfield_for_foreignkey(db_field, request, **kwargs)


@admin.register(CommissionSlab)
class CommissionSlabAdmin(admin.ModelAdmin):
    inlines = [CommissionSlabApplicableItemInline, ]
    list_display = (
        u'id',
        'title',
        'description',
        'commission_type',
        'commission_apply_for',
        'percent',
        'max_amount_limit',
        'amount',
        'term_and_conditions',
        'created_by'
    )

    list_filter = ('commission_type', 'commission_apply_for')

    search_fields = ('title',)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == 'created_by':
            kwargs["queryset"] = User.objects.filter(Q(is_superuser=True) | Q(is_staff=True))

        return super(CommissionSlabAdmin, self).formfield_for_foreignkey(db_field, request, **kwargs)


@admin.register(ExecutiveCollectedOffer)
class ExecutiveCollectedOfferAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'executive',
        'commission_slab',
        'is_collected'
    )

    search_fields = ('executive__user__username', 'commission_slab__title')

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "executive_user":
            kwargs["queryset"] = User.objects.filter().select_related()
        if db_field.name == "commission_slab":
            kwargs["queryset"] = CommissionSlab.timeframed.select_related()
        return super(ExecutiveCollectedOfferAdmin, self).formfield_for_foreignkey(db_field, request, **kwargs)


class CommissionAgainstOrderAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        fields = '__all__'
        model = CommissionAgainstOrder


@admin.register(CommissionAgainstOrder)
class CommissionAgainstOrderAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin,
                                  admin.ModelAdmin):
    form = CommissionAgainstOrderAdminForm
    list_display = (
        u'id',
        'created',
        'status',
        'order',
        'executive',
        'commission_slab',
        'slab_item',
        'commission_amount',
        'is_payment_done'
    )

    list_filter = ('status',)

    search_fields = ('order_id', 'executive__user__username', 'is_payment_done')

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == 'order':
            kwargs["queryset"] = Order.objects.all().select_related().order_by('-id')

        return super(CommissionAgainstOrderAdmin, self).formfield_for_foreignkey(db_field, request, **kwargs)


class ResourceAdmin(admin.ModelAdmin):
    list_display = (
        u'id',
        'title',
        'description',
        'document',
        'url_ref',
    )


admin.site.register(Resource, ResourceAdmin)


class BannerItemInline(admin.StackedInline):
    model = BannerItem
    list_display = (u'id', 'offer_banner', 'image', 'link', 'coupon_code')
    list_filter = ('offer_banner',)
    extra = 0


class OfferBannerAdmin(admin.ModelAdmin):
    inlines = [BannerItemInline]
    list_display = (
        u'id',
        'created',
        'modified',
        'title',
        'time_interval_in_secs'
    )


admin.site.register(OfferBanner, OfferBannerAdmin)
