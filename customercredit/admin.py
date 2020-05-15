# -*- coding: utf-8 -*-
from django.contrib import admin
from django.db import IntegrityError, transaction

from .models import CustomerCredit, CreditReconciliation, CreditReconciliationSummary
from catalog.models import VendorAdminUser, Vendor
from django.contrib.auth.models import User
from django import forms
from dal import autocomplete


# TODO: limit to vendor context
class CustomerCreditForm(forms.ModelForm):

        class Meta:
            model = CustomerCredit
            fields = '__all__'
            widgets =  {'customer' : autocomplete.ModelSelect2(url='customer-autocomplete')}


class CustomerCreditAdmin(admin.ModelAdmin):
    form  = CustomerCreditForm
    list_display = (
        u'id',
        'created',
        'modified',
        'status',
        # 'vendor',
        'customer',
        'amount',
        'given_by_user',
    )
    list_filter = (
        # 'created',
        # 'modified',
        # 'vendor',
        # 'customer',
        'status',
        # 'given_by_user',
    )
    search_fields = ('customer__username', 'customer__first_name', 'customer__last_name')

    def save_model(self, request, obj, form, change):

        with transaction.atomic():
            # pre save
            instance = obj
            # if instance.status == CustomerCredit.APPROVED:
            if instance.id:

                old_instance = CustomerCredit.objects.get(pk=instance.id)
                # print old_instance.amount
                try:
                    # updated_values={'amount': instance.amount}
                    # credit_summ = CreditReconciliationSummary.objects.get(
                    #     vendor=instance.vendor, customer=instance.customer)
                    credit_summ = CreditReconciliationSummary.objects.get(
                        customer=instance.customer)
                    # for key, value in updated_values.iteritems():
                    #     setattr(credit_summ, key, value)
                    credit_summ.vendors = form.cleaned_data['vendors']

                    credit_summ.amount -= old_instance.amount

                    credit_summ.last_updated_by_user = request.user
                    credit_summ.save()
                except CreditReconciliationSummary.DoesNotExist:
                    pass
                    # log error
                    # ok for now
            # save
            obj.given_by_user = request.user
            obj.save()

            # post save
            # if instance.status == CustomerCredit.APPROVED:
            try:

                updated_values = {'amount': instance.amount, 'last_updated_by_user': request.user, 'status': instance.status, }
                credit_summ = CreditReconciliationSummary.objects.get(
                    customer=instance.customer)
                # vendor=instance.vendor, customer=instance.customer)
                # for key, value in updated_values.iteritems():
                #     setattr(credit_summ, key, value)
                credit_summ.vendors = form.cleaned_data['vendors']
                credit_summ.amount += instance.amount
                credit_summ.last_updated_by_user = request.user
                credit_summ.status = instance.status
                credit_summ.save()
            except CreditReconciliationSummary.DoesNotExist:
                updated_values.update(
                    {'customer': instance.customer})
                # print(instance.vendors)
                # {'vendor': instance.vendor, 'customer': instance.customer})
                credit_summ = CreditReconciliationSummary(**updated_values)
                credit_summ.save()
                credit_summ.vendors = form.cleaned_data['vendors']
                credit_summ.save()

    # def get_queryset(self, request):
    #     """Limit to current vendor's orders."""
    #     qs = super(CustomerCreditAdmin, self).get_queryset(request)
    #     if request.user.is_superuser:
    #         # It is mine, all mine. Just return everything.
    #         return qs

    #     vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
    #     return qs.filter(vendor=vendor_admin_user.vendor)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        # if db_field.name == 'vendor':
        #     if not request.user.is_superuser:
        #         vendor_admin_user = VendorAdminUser.objects.get(
        #             user=request.user)
        #         kwargs["queryset"] = Vendor.objects.filter(
        #             pk=vendor_admin_user.vendor.id)

        if db_field.name == 'customer':
            kwargs["queryset"] = User.objects.filter(is_staff=False)

        if db_field.name == 'given_by_user':
            if request.user.is_superuser:

                kwargs["queryset"] = User.objects.filter(
                    is_staff=True)

            if not request.user.is_superuser:
                kwargs["queryset"] = User.objects.filter(
                    pk=request.user.id)

        return super(CustomerCreditAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)


admin.site.register(CustomerCredit, CustomerCreditAdmin)

class CreditReconciliationForm(forms.ModelForm):

        class Meta:
            model = CreditReconciliation
            fields = '__all__'
            widgets =  {'customer' : autocomplete.ModelSelect2(url='customer-autocomplete')}


class CreditReconciliationAdmin(admin.ModelAdmin):
    form = CreditReconciliationForm
    list_display = (
        u'id',
        'created',
        'modified',
        # 'vendor',
        'customer',
        'amount',
        'updated_by_user',
        'order',
    )
    list_filter = (
        # 'created',
        # 'modified',
        # 'vendor',
        # 'customer',
        # 'updated_by_user',
    )
    search_fields = ('customer__username', 'customer__first_name', 'customer__last_name')

    def save_model(self, request, obj, form, change):

        with transaction.atomic():
            obj.updated_by_user = request.user
            obj.save()

            try:
                instance = obj

                updated_values = {'amount': instance.amount, 'last_updated_by_user': request.user}
                credit_summ = CreditReconciliationSummary.objects.get(customer=instance.customer)
                # vendor=instance.vendor, customer=instance.customer)
                # for key, value in updated_values.iteritems():
                #     setattr(credit_summ, key, value)
                credit_summ.vendor =form.cleaned_data['vendors']
                credit_summ.amount += instance.amount
                credit_summ.last_updated_by_user = request.user
                credit_summ.save()
            except CreditReconciliationSummary.DoesNotExist:
                raise Exception("cannot add a reconciliation entry for a customer who has not been given any credit !")
                # updated_values.update(
                #     {'vendor': instance.vendor, 'customer': instance.customer})
                # credit_summ = CreditReconciliationSummary(**updated_values)
                # credit_summ.save()

    def get_queryset(self, request):
        """Limit to current vendor's orders."""
        qs = super(CreditReconciliationAdmin, self).get_queryset(request)
        if request.user.is_superuser:
            # It is mine, all mine. Just return everything.
            return qs

        vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
        return qs.filter(vendor=vendor_admin_user.vendor)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        # if db_field.name == 'vendor':
        #     if not request.user.is_superuser:
        #         vendor_admin_user = VendorAdminUser.objects.get(
        #             user=request.user)
        #         kwargs["queryset"] = Vendor.objects.filter(
        #             pk=vendor_admin_user.vendor.id)

        if db_field.name == 'customer':
            kwargs["queryset"] = User.objects.filter(is_staff=False)

        if db_field.name == 'updated_by_user':
            if not request.user.is_superuser:
                kwargs["queryset"] = User.objects.filter(
                    pk=request.user.id)

        return super(CreditReconciliationAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)


admin.site.register(CreditReconciliation, CreditReconciliationAdmin)

class CreditReconciliationSummaryForm(forms.ModelForm):

        class Meta:
            model = CreditReconciliationSummary
            fields = '__all__'
            widgets =  {'customer' : autocomplete.ModelSelect2(url='customer-autocomplete')}

class CreditReconciliationSummaryAdmin(admin.ModelAdmin):
    form = CreditReconciliationSummaryForm
    list_display = (
        u'id',
        'created',
        'modified',
        # 'vendor',
        'customer',
        'amount',
        'status',
        'last_updated_by_user',
    )
    list_filter = (
        # 'created',
        # 'modified',
        # 'vendor',
        # 'customer',
        'status',
        # 'last_updated_by_user',
    )
    search_fields = ('customer__username', 'customer__first_name', 'customer__last_name')

    # def get_queryset(self, request):
    #     """Limit to current vendor's orders."""
    #     qs = super(CreditReconciliationSummaryAdmin, self).get_queryset(request)
    #     if request.user.is_superuser:
    #         # It is mine, all mine. Just return everything.
    #         return qs

    #     vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
    #     return qs.filter(vendor=vendor_admin_user.vendor)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        # if db_field.name == 'vendor':
        #     if not request.user.is_superuser:
        #         vendor_admin_user = VendorAdminUser.objects.get(
        #             user=request.user)
        #         kwargs["queryset"] = Vendor.objects.filter(
        #             pk=vendor_admin_user.vendor.id)

        if db_field.name == 'customer':
            kwargs["queryset"] = User.objects.filter(is_staff=False)

        if db_field.name == 'last_updated_by_user':
            if not request.user.is_superuser:
                kwargs["queryset"] = User.objects.filter(
                    pk=request.user.id)

        return super(CreditReconciliationSummaryAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)


admin.site.register(
    CreditReconciliationSummary, CreditReconciliationSummaryAdmin)
