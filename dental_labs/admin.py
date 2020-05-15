# -*- coding: utf-8 -*-
from __future__ import unicode_literals

from dal import autocomplete
from dental_labs.models import (Certificate, ChatMessage, ChatRoom, Lab,
                                LabAdminUser, LabReviewSummary, LabService,
                                MaterialBrand, Order, OrderCancelReason,
                                OrderItem, RatingReview, Service,
                                ServiceReviewSummary)
from django import forms
from django.contrib import admin
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models.aggregates import Avg, Count
from django.db.models.query_utils import Q


# mixins *************************************
class AdminFormNonSuperUserSavePermissionDeniedMixin(object):

    def save_model(self, request, obj, form, change):
        # custom stuff here
        if request.user.is_superuser:
            obj.save()
        else:
            # messages.error(request, "you do not have permission to make changes !")
            raise ValidationError(
                "you do not have permission to make changes !")


class AdminFormWithRequestMixin(object):

    def get_form(self, request, obj=None, **kwargs):

        AdminForm = super(AdminFormWithRequestMixin, self).get_form(
            request, obj, **kwargs)

        class AdminFormWithRequest(AdminForm):

            def __new__(cls, *args, **kwargs):
                kwargs['request'] = request
                return AdminForm(*args, **kwargs)

        return AdminFormWithRequest


class NonSuperUserSavePermissionDeniedAdminMixin(object):

    def clean(self):
        if not self.request.user.is_superuser:
            raise ValidationError(
                "you do not have permission to make changes !")

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop('request', None)
        # Voila, now you can access request anywhere in your form methods by
        # using self.request!
        super(NonSuperUserSavePermissionDeniedAdminMixin, self).__init__(*args, **kwargs)

# *****************************


class LabAdminUserInline(admin.TabularInline):
    model = LabAdminUser
    extra = 1

    list_display = (u'id', 'lab', 'user')
    # list_filter = ('lab', 'user')
    fields = ('lab', 'user')

    def get_queryset(self, request):
        """Limit to current dental lab's adminusers. """
        qs = super(LabAdminUserInline, self).get_queryset(request)
        qs = qs.select_related('lab').select_related('user')

        if request.user.is_superuser:
            return qs

        lab_admin_user = LabAdminUser.objects.get(user=request.user)
        return qs.filter(lab_id=lab_admin_user.lab_id)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your dental lab."""

        if db_field.name == 'lab':
            if not request.user.is_superuser:
                lab_admin_user = LabAdminUser.objects.get(user=request.user)
                kwargs["queryset"] = Lab.objects.filter(pk=lab_admin_user.lab_id)

        if db_field.name == 'user':
            if not request.user.is_superuser:
                lab_admin_user = LabAdminUser.objects.get(user=request.user)
                lab_admin_users_qs = LabAdminUser.objects.filter(lab_id=lab_admin_user.lab_id)
                user_ids = [lab_admin.user_id for lab_admin in lab_admin_users_qs]

                kwargs["queryset"] = User.objects.filter(pk__in=user_ids, is_staff=True)
            else:
                kwargs["queryset"] = User.objects.filter(is_staff=True)

        return super(LabAdminUserInline, self).formfield_for_foreignkey(db_field, request, **kwargs)


class LabAdmin(admin.ModelAdmin):
    # form = Lab
    inlines = [LabAdminUserInline, ]
    list_display = (
        u'id',
        'created',
        'modified',
        'title',
        'description',
        'slug',
        'year_established',
        'years_of_experience',
        'logo',
        'banner',
        'address_line1',
        'address_line2',
        'city',
        'state',
        'zipcode',
        'phone_number',
        'email',
        'contact_person',
        'contact_person_email',
        'contact_person_phone',
        'gst_registration_no',
        'pan_number',
        'bank_account_name',
        'bank_account_no',
        'bank_ifsc_code',
        'status',
    )
    list_filter = ('state',)
    search_fields = ('slug',)
    list_select_related = ('city', 'state', )
    readonly_fields = (u'id', 'created', 'modified', 'slug', )

    fieldsets = (
        # ('Basic', {'fields': (u'id', 'created', 'modified', 'slug', )}),
        ('Status', {'fields': ('status', )}),
        ('Lab Details', {'fields': ('title', 'description', 'year_established', 'years_of_experience', 'logo', 'banner',
                                    'certificates', 'services', 'material_brands', )}),
        ('Address', {'fields': ('address_line1', 'address_line2', 'city', 'state', 'zipcode', )}),
        ('Geo Position Map Service', {'fields': ('latitude', 'longitude', )}),
        ('Contact Details', {'fields': ('phone_number', 'email', )}),
        ('Contact Person', {'fields': ('contact_person', 'contact_person_phone', 'contact_person_email', )}),
        ('Tax Details', {'fields': ('gst_registration_no', 'pan_number', )}),
        ('Bank Details', {'fields': ('bank_account_name', 'bank_account_no', 'bank_ifsc_code', )}),
        ('Cities', {'fields': ('locations', )}),
    )

    def get_queryset(self, request):
        """Limit to current dental lab's adminusers. """
        qs = super(LabAdmin, self).get_queryset(request)
        if request.user.is_superuser:
            return qs

        lab_admin_user = LabAdminUser.objects.get(user=request.user)
        return qs.filter(pk=lab_admin_user.lab_id)


admin.site.register(Lab, LabAdmin)


class CertificateForm(forms.ModelForm):
    class Meta:
        model = Certificate
        fields = '__all__'


class CertificateAdmin(admin.ModelAdmin):
    form = CertificateForm
    list_display = (u'id', 'name', )
    list_filter = ('name',)
    search_fields = ('name',)


admin.site.register(Certificate, CertificateAdmin)


class ServiceForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        model = Service
        fields = '__all__'
        widgets = {'service': autocomplete.ModelSelect2(url='service-autocomplete'), }


class ServiceAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin, admin.ModelAdmin):
    form = ServiceForm
    list_display = (u'id', 'title', 'created', 'modified', 'slug', 'tax_percent', 'description', )
    list_filter = ('title', )
    search_fields = ('title', )


admin.site.register(Service, ServiceAdmin)


class MaterialBrandForm(forms.ModelForm):
    class Meta:
        model = MaterialBrand
        fields = '__all__'


class MaterialBrandAdmin(admin.ModelAdmin):
    form = MaterialBrandForm
    list_display = (u'id', 'title', 'created', 'modified', 'slug', 'description', )
    list_filter = ('title', )
    search_fields = ('title', )


admin.site.register(MaterialBrand, MaterialBrandAdmin)


class OrderItemForm(forms.ModelForm):
    class Meta:
        model = OrderItem
        fields = '__all__'
        widgets = {'labservice': autocomplete.ModelSelect2(url='labservice-autocomplete'), }


class OrderItemInline(admin.TabularInline):
    form = OrderItemForm

    model = OrderItem
    extra = 0
    list_display = (u'id', 'created', 'modified', 'title', 'lab_service', 'order', )
    list_filter = ('order',)
    # raw_id_fields = ('lab_service',)

    list_select_related = ('order', 'lab_service__service', 'lab_service__lab',)

    def get_queryset(self, request):
        """Limit to current lab's orders."""
        qs = super(OrderItemInline, self).get_queryset(request)
        qs = qs.select_related('lab_service__lab', 'lab_service__service',)

        if request.user.is_superuser:
            # It is mine, all mine. Just return everything.
            return qs

        lab_admin_user = LabAdminUser.objects.get(user=request.user)
        return qs.filter(order__lab=lab_admin_user.lab)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your lab."""

        if db_field.name == 'lab_service':
            if not request.user.is_superuser:
                lab_admin_user = LabAdminUser.objects.get(user=request.user)
                kwargs["queryset"] = LabService.objects.filter(lab=lab_admin_user.lab).select_related('lab')\
                    .select_related('service')
            else:
                kwargs["queryset"] = LabService.objects.all().select_related('lab').select_related('service')

        return super(OrderItemInline, self).formfield_for_foreignkey(db_field, request, **kwargs)

    def get_readonly_fields(self, request, obj=None):
        skips = (u'id', 'created', 'modified', 'title', 'lab_service', 'order', )
        fields = super(OrderItemInline, self).get_readonly_fields(request, obj)

        if not request.user.is_superuser:
            return fields + skips
        return fields


class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = '__all__'


class OrderAdmin(admin.ModelAdmin):
    form = OrderForm
    list_select_related = ('shipping_city', 'shipping_state', 'billing_city', 'billing_state', 'user', 'lab', )
    list_display = (
        u'id',
        'created',
        'modified',
        'email',
        'phone',
        'shipping_name',
        'shipping_address_1',
        'shipping_address_2',
        'shipping_city',
        'shipping_city_name',
        'shipping_state_name',
        'shipping_state',
        'shipping_country',
        'shipping_zip',
        'billing_name',
        'billing_address_1',
        'billing_address_2',
        'billing_city',
        'billing_city_name',
        'billing_state_name',
        'billing_state',
        'billing_country',
        'billing_zip',
        'order_date',
        'status',
        'ip_address',
        'user',
        'transaction_id',
        'lab',
        'lab_title',
        'lab_state_id',
    )
    list_filter = ('order_date', 'patient_name', 'lab', )
    search_fields = ('email', 'shipping_name', 'billing_name', 'patient_name', 'id', 'transaction_id')
    inlines = [OrderItemInline, ]

    fieldsets = (
        ('Basics', {'fields': ('status', 'user', 'email', 'phone')}),
        ('Lab', {'fields': ('lab', 'lab_title', 'lab_state_id')}),
        ('Patient', {'fields': ('patient_name', 'patient_age', 'patient_gender', 'due_date')}),
        ('Instructions', {'fields': (
            ('shade', 'material', 'pontic_design'),
            ('teeth', 'cervical', 'middle', 'incisal_occlusal'),
            ('upper_left', 'upper_right', 'lower_left', 'lower_right'),
            ('fpd_upper_lower', ),
        )}),
        ('Shipping', {'fields': ('shipping_name', 'shipping_address_1', 'shipping_address_2', 'shipping_city',
                                 'shipping_city_name', 'shipping_state', 'shipping_state_name', 'shipping_zip',
                                 'shipping_country')}),
        ('Billing', {'fields': ('billing_name', 'billing_address_1', 'billing_address_2', 'billing_city',
                                'billing_city_name', 'billing_state', 'billing_state_name', 'billing_zip',
                                'billing_country')}),
        ('Others', {'fields': ('ip_address', 'transaction_id')}),
        ('If Order Cancelled, Reasons', {'fields': ('cancel_reason', 'cancel_comments', )}),
    )

    def get_readonly_fields(self, request, obj=None):
        skips = (u'id',
                 'created',
                 'modified',
                 'email',
                 'phone',
                 'shipping_name',
                 'shipping_address_1',
                 'shipping_address_2',
                 'shipping_city',
                 'shipping_city_name',
                 'shipping_state_name',
                 'shipping_state',
                 'shipping_country',
                 'shipping_zip',
                 'billing_name',
                 'billing_address_1',
                 'billing_address_2',
                 'billing_city',
                 'billing_city_name',
                 'billing_state_name',
                 'billing_state',
                 'billing_country',
                 'billing_zip',
                 'order_date',
                 # 'status',
                 'ip_address',
                 'user',
                 'transaction_id',
                 'lab',
                 'lab_title',
                 'lab_state_id', )

        fields = super(OrderAdmin, self).get_readonly_fields(request, obj)

        if not request.user.is_superuser:
            return fields + skips
        return fields

    def get_queryset(self, request):
        """Limit to current lab's orders."""
        qs = super(OrderAdmin, self).get_queryset(request)

        qs = qs.select_related('user').select_related('lab').select_related('shipping_city')\
            .select_related('shipping_state').select_related('billing_city').select_related('billing_state')

        if request.user.is_superuser:
            return qs

        lab_admin_user = LabAdminUser.objects.get(user=request.user)
        return qs.filter(lab=lab_admin_user.lab)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your lab."""
        if db_field.name == 'user':
            kwargs["queryset"] = User.objects.filter(is_staff=False)

        return super(OrderAdmin, self).formfield_for_foreignkey(db_field, request, **kwargs)


admin.site.register(Order, OrderAdmin)


class LabServiceForm(forms.ModelForm):
    class Meta:
        model = LabService
        fields = (
            # u'id',
            # 'created',
            # 'modified',
            'lab',
            'service',
            'price_excl_tax',
            'discount_percent',
            'updated_by'
            # '__all__'
        )


class LabServiceAdmin(admin.ModelAdmin):
    form = LabServiceForm
    list_display = (
        u'id',
        'created',
        'modified',
        'title',
        'lab',
        'service',
        'price_excl_tax',
        'discount_percent',
        'updated_by',
    )
    list_filter = ('lab', 'updated_by')
    # raw_id_fields = ('service',)
    search_fields = ('service__title',)
    list_select_related = ('lab', 'service', 'updated_by',)
    exclude = ('updated_by',)

    def save_model(self, request, obj, form, change):
        obj.updated_by = request.user
        obj.save()

    def get_queryset(self, request):
        """Limit to lab's services"""

        qs = super(LabServiceAdmin, self).get_queryset(request)
        qs = qs.select_related('lab').select_related('service').select_related('updated_by')
        if request.user.is_superuser:
            return qs

        lab_admin_user = LabAdminUser.objects.get(user=request.user)
        return qs.filter(lab=lab_admin_user.lab)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your lab."""

        if db_field.name == 'lab':
            if not request.user.is_superuser:
                lab_admin_user = LabAdminUser.objects.get(
                    user=request.user)
                kwargs["queryset"] = Lab.objects.filter(
                    pk=lab_admin_user.lab_id)

        return super(LabServiceAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)


admin.site.register(LabService, LabServiceAdmin)
admin.site.register(OrderCancelReason)


class ChatMessageForm(forms.ModelForm):
    class Meta:
        model = ChatMessage
        fields = '__all__'


class ChatMessageInline(admin.TabularInline):
    form = ChatMessageForm
    model = ChatMessage
    extra = 1

    display_fields = (
        u'id',
        'created',
        'user',
        'username',
        'room',
        'message',
        'image',
        'video',
        'document'
        'status',
    )

    def get_readonly_fields(self, request, obj=None):
        skips = (u'id',
                 'created',
                 'modified',
                 'user',
                 'username',
                 'room',
                 # 'message',
                 # 'image',
                 # 'video',
                 # 'document',
                 'status',
                 )
        fields = super(ChatMessageInline, self).get_readonly_fields(request, obj)

        if not request.user.is_superuser:
            return fields + skips
        return fields

    # def get_extra(self, request, obj=None, **kwargs):
    #     extra = super(ChatMessageInline, self).get_extra(request, obj, **kwargs)
    #     if obj.user_set.count():
    #         return 0
    #     else:
    #         return extra

    def get_queryset(self, request):
        """Limit to current chat room . """
        qs = super(ChatMessageInline, self).get_queryset(request)
        qs = qs.select_related('room__order').select_related('room__lab').select_related('room__user')

        if request.user.is_superuser:
            return qs

        lab_admin_user = LabAdminUser.objects.get(user=request.user)
        return qs.filter(room__lab=lab_admin_user.lab)


class ChatRoomAdmin(admin.ModelAdmin):
    inlines = [ChatMessageInline, ]
    list_display = (
        u'id',
        'order',
        'lab',
        'user',
        'status'
    )
    list_filter = (
        'order',
        'lab',
        'status',
    )
    readonly_fields = (
        u'id',
        'order',
        'lab',
        'user',
    )

    def get_queryset(self, request):
        """Limit to current chat room . """
        qs = super(ChatRoomAdmin, self).get_queryset(request)
        qs = qs.select_related('order').select_related('lab').select_related('user')

        if request.user.is_superuser:
            return qs

        lab_admin_user = LabAdminUser.objects.get(user=request.user)
        return qs.filter(order__lab=lab_admin_user.lab)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == 'order':
            kwargs["queryset"] = Order.objects.all().select_related('lab').select_related('user')

        return super(ChatRoomAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)


admin.site.register(ChatRoom, ChatRoomAdmin)


class RatingReviewAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        fields = '__all__'
        model = RatingReview
        widgets = {'labservice': autocomplete.ModelSelect2(url='labservice-autocomplete'), }


class RatingReviewAdmin(AdminFormWithRequestMixin, admin.ModelAdmin):
    form = RatingReviewAdminForm

    list_display = (u'id', 'lab_service', 'lab', 'user', 'title', 'created', 'modified', 'rating',
                    'is_approved', 'content', )
    list_filter = ('is_approved',)
    ordering = ['created']
    search_fields = ['user', 'content', 'title']
    # raw_id_fields = ('lab_service',)
    # readonly_fields = ('user',)
    list_select_related = ('lab_service__lab', 'lab_service__service', 'user',)

    def get_queryset(self, request):
        """Limit to current lab's context. """
        qs = super(RatingReviewAdmin, self).get_queryset(request)
        qs = qs.select_related('lab_service__service').select_related('lab_service__lab').select_related('user')

        if request.user.is_superuser:
            return qs

        lab_admin_user = LabAdminUser.objects.get(user=request.user)
        lab_id = lab_admin_user.lab_id
        labServices = LabService.objects.filter(lab_id=lab_id).values_list('id')
        return qs.filter(Q(lab_service__in=labServices) | Q(lab_id=lab_id))

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == 'lab_service':
            kwargs["queryset"] = LabService.objects.all().select_related('lab').select_related('service')

        return super(RatingReviewAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)

    def save_model(self, request, obj, form, change):
        if request.user.is_superuser:
            with transaction.atomic():
                obj.save()

                if obj.lab_service:
                    # create or update summary
                    rating_dict = RatingReview.objects.filter(lab_service=obj.lab_service, is_approved=True)\
                        .aggregate(Avg('rating'), Count('rating'))
                    # print rating_dict

                    try:
                        # service review summary
                        review_summary = ServiceReviewSummary.objects.get(lab_service=obj.lab_service)
                        review_summary.rating = rating_dict['rating__avg']
                        review_summary.number_of_users = rating_dict['rating__count']
                        review_summary.save()

                    except Exception as e:
                        ServiceReviewSummary.objects.create(lab_service=obj.lab_service,
                                                            rating=rating_dict["rating__avg"],
                                                            number_of_users=rating_dict["rating__count"])
                elif obj.lab:
                    lab_rating_dict = RatingReview.objects.filter(lab=obj.lab, is_approved=True)\
                        .aggregate(Avg('rating'), Count('rating'))
                    # print lab_rating_dict

                    try:
                        # dental lab review summary
                        lab_review_summary = LabReviewSummary.objects.get(lab=obj.lab)
                        lab_review_summary.rating = lab_rating_dict['rating__avg']
                        lab_review_summary.number_of_users = lab_rating_dict['rating__count']
                        lab_review_summary.save()

                    except Exception as e:
                        LabReviewSummary.objects.create(lab=obj.lab,rating=lab_rating_dict['rating__avg'],
                                                        number_of_users=lab_rating_dict['rating__count'])

        else:
            raise ValidationError("you do not have permission to make changes !")


admin.site.register(RatingReview, RatingReviewAdmin)


class ServiceReviewSummaryForm(forms.ModelForm):
    class Meta:
        model = ServiceReviewSummary
        fields = '__all__'
        widgets = {'labservice': autocomplete.ModelSelect2(url='labservice-autocomplete'), }


class ServiceReviewSummaryAdmin(admin.ModelAdmin):
    form = ServiceReviewSummaryForm
    list_display = (u'id', 'lab_service', 'rating', 'number_of_users')
    readonly_fields = (u'id', 'lab_service', 'rating', 'number_of_users')
    list_select_related = ('lab_service__service', 'lab_service__lab',)
    # raw_id_fields = ('lab_service',)

    def get_queryset(self, request):
        """Limit to current lab's context. """
        qs = super(ServiceReviewSummaryAdmin, self).get_queryset(request)
        qs = qs.select_related('lab_service__service').select_related('lab_service__lab')

        if request.user.is_superuser:
            for obj in qs:
                if obj.lab_service:
                    # create or update summary
                    rating_dict = RatingReview.objects.filter(lab_service=obj.lab_service, is_approved=True) \
                        .aggregate(Avg('rating'), Count('rating'))
                    # print rating_dict

                    try:
                        # service review summary
                        review_summary = ServiceReviewSummary.objects.get(lab_service=obj.lab_service)
                        review_summary.rating = rating_dict['rating__avg']
                        review_summary.number_of_users = rating_dict['rating__count']
                        review_summary.save()

                    except Exception as e:
                        ServiceReviewSummary.objects.create(lab_service=obj.lab_service,
                                                            rating=rating_dict["rating__avg"],
                                                            number_of_users=rating_dict["rating__count"])
            return qs

        lab_admin_user = LabAdminUser.objects.get(user=request.user)
        return qs.filter(lab_service__lab_id=lab_admin_user.lab_id)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == 'lab_service':
            kwargs["queryset"] = LabService.objects.all().select_related('lab').select_related('service')

        return super(ServiceReviewSummaryAdmin, self).formfield_for_foreignkey(db_field, request, **kwargs)


admin.site.register(ServiceReviewSummary, ServiceReviewSummaryAdmin)


class LabReviewSummaryForm(forms.ModelForm):
    class Meta:
        model = LabReviewSummary
        fields = '__all__'
        widgets = {'lab': autocomplete.ModelSelect2(url='lab-autocomplete'), }


class LabReviewSummaryAdmin(admin.ModelAdmin):
    form = LabReviewSummaryForm
    list_display = (u'id', 'lab', 'rating', 'number_of_users')
    readonly_fields = (u'id', 'lab', 'rating', 'number_of_users')
    list_select_related = ('lab__city',)
    # raw_id_fields = ('lab',)

    def get_queryset(self, request):
        """Limit to current lab's context. """
        qs = super(LabReviewSummaryAdmin, self).get_queryset(request)
        qs = qs.select_related('lab__city')

        if request.user.is_superuser:
            for obj in qs:
                if obj.lab:
                    lab_rating_dict = RatingReview.objects.filter(lab=obj.lab, is_approved=True) \
                        .aggregate(Avg('rating'), Count('rating'))
                    # print lab_rating_dict

                    try:
                        # dental lab review summary
                        lab_review_summary = LabReviewSummary.objects.get(lab=obj.lab)
                        lab_review_summary.rating = lab_rating_dict['rating__avg']
                        lab_review_summary.number_of_users = lab_rating_dict['rating__count']
                        lab_review_summary.save()

                    except Exception as e:
                        LabReviewSummary.objects.create(lab=obj.lab, rating=lab_rating_dict['rating__avg'],
                                                        number_of_users=lab_rating_dict['rating__count'])
            return qs

        lab_admin_user = LabAdminUser.objects.get(user=request.user)
        return qs.filter(lab_id=lab_admin_user.lab_id)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == 'lab':
            kwargs["queryset"] = Lab.objects.all().select_related('city')

        return super(LabReviewSummaryAdmin, self).formfield_for_foreignkey(db_field, request, **kwargs)


admin.site.register(LabReviewSummary, LabReviewSummaryAdmin)
