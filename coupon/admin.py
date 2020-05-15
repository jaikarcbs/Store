import json
from django.contrib import admin
from .models import Coupon, CouponUser
from catalog.models import Vendor, VendorAdminUser
from django.contrib.auth.models import User
# Register your models here.
from .coupon_codes import cc_generate, cc_validate
from django import forms

from easy_select2 import select2_modelform_meta


class CouponForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super(CouponForm, self).__init__(*args, **kwargs)
        # Making name required
        self.fields['discount_type'].required = True
        self.fields['discount_percent'].required = False
        self.fields['discount_amount'].required = False

    Meta = select2_modelform_meta(Coupon)

    # class Meta:
    #     model = Coupon
    #     fields = '__all__'
    # widgets = {
    #     'categories': apply_select2(forms.Select),
    #     'products': apply_select2(forms.Select),
    # }
    def clean_coupon_code(self):
        coupon_code = self.cleaned_data["coupon_code"]

        if cc_validate(coupon_code, n_parts=1, part_len=6):
            pass
        else:
            raise forms.ValidationError('Invalid Coupon code: %(value)s. it should match this format - XXXXXX',
                                        code='invalid', params={'value': coupon_code}, )

        # do something that validates your data
        return self.cleaned_data["coupon_code"]

    def clean_number_of_usages(self):
        number_of_usages = self.cleaned_data["number_of_usages"]

        if number_of_usages > 0:
            pass
        else:
            raise forms.ValidationError('Number of Usages should be greater than 0.')

        return self.cleaned_data["number_of_usages"]

    def clean(self):
        # cleaned_data = super(ContactForm, self).clean()
        start = self.cleaned_data.get("start")
        end = self.cleaned_data.get("end")

        if start < end:
            pass
        else:
            raise forms.ValidationError("startdate should be less than enddate.")

        discount_type = self.cleaned_data.get("discount_type")
        discount_percent = self.cleaned_data.get("discount_percent")
        discount_amount = self.cleaned_data.get("discount_amount")

        if discount_type == "percentage":
            if discount_percent <= 0:
                raise forms.ValidationError("Discount Percentage should be greater than zero.")
        elif discount_type == "amount":
            if discount_amount <= 0:
                raise forms.ValidationError("Discount Amount should be greater than zero.")


class CouponAdmin(admin.ModelAdmin):
    form = CouponForm
    list_display = ('coupon_code',
                    'description',
                    'min_order_amount',
                    'discount_type',
                    'discount_amount',
                    'discount_percent',
                    'number_of_usages',
                    'number_of_usages_per_customer',
                    'created_by',
                    )
    search_fields = ('created_by__username',)
    # readonly_fields = ('coupon_code',)
    # def get_queryset(self, request):
    #     qs = super(MyModelAdmin, self).get_queryset(request)
    #     if request.user.is_superuser:
    #         return qs
    #     return qs.filter(author=request.user)

    def get_changeform_initial_data(self, request):
        return {'coupon_code': cc_generate(n_parts=1, part_len=6)}

    def get_queryset(self, request):
        """Limit to current vendor's orders."""
        qs = super(CouponAdmin, self).get_queryset(request)
        # print "Coupon qs", qs

        if request.user.is_superuser == True:
            return qs

        # print qs.filter(created_by = request.user)

        return qs.filter(created_by=request.user)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):

        if db_field.name == 'created_by':

            if request.user.is_superuser == True:
                kwargs["queryset"] = User.objects.filter(is_staff=True)
            else:
                kwargs["queryset"] = User.objects.filter(id=request.user.id)

        return super(CouponAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)

    def formfield_for_manytomany(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'applicable_vendors':
            if request.user.is_superuser == True:
                kwargs["queryset"] = Vendor.objects.filter(status='approved')
            else:
                vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
                kwargs["queryset"] = Vendor.objects.filter(status='approved', id=vendor_admin_user.vendor_id)

        return super(CouponAdmin, self).formfield_for_manytomany(
            db_field, request, **kwargs)


admin.site.register(Coupon, CouponAdmin)


class CouponUserAdmin(admin.ModelAdmin):
    # form = CouponForm
    list_display = ('coupon', 'user', 'redeemed_on', 'order_id',)
    readonly_fields = ('coupon', 'user', 'redeemed_on', 'order_id',)

    def get_queryset(self, request):
        """Limit to current vendor's orders."""
        qs = super(CouponUserAdmin, self).get_queryset(request)
        # print "Coupon qs", qs

        if request.user.is_superuser:
            return qs

        # print qs.filter(created_by = request.user)

        return qs.filter(coupon__created_by=request.user)


admin.site.register(CouponUser, CouponUserAdmin)
