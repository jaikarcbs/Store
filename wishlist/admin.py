# -*- coding: utf-8 -*-
from django.contrib import admin

from django import forms

from .models import Wishlist, WishlistItem
from django.contrib.auth.models import User
from catalog.models import VendorAdminUser
from catalog.admin import NonSuperUserSavePermissionDeniedAdminMixin, AdminFormNonSuperUserSavePermissionDeniedMixin, AdminFormWithRequestMixin

class WishlistItemInline(admin.TabularInline):

    model = WishlistItem
    extra = 0
    raw_id_fields = ('vendor_product',)

    fields= ( 'title', 'vendor_product',)
    readonly_fields = ('title', )

    def title(self, obj):
        return obj.vendor_product.product.title

    def get_queryset(self, request):
        """Limit Pages to those that belong to the request's user."""

        qs = super(WishlistItemInline, self).get_queryset(request)
        if request.user.is_superuser:
            # It is mine, all mine. Just return everything.
            return qs
        vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
        return qs.filter(vendor_product__vendor=vendor_admin_user.vendor)




class WishlistAdminForm(NonSuperUserSavePermissionDeniedAdminMixin, forms.ModelForm):
    class Meta:
        fields ='__all__'
        model = Wishlist

class WishlistAdmin(AdminFormWithRequestMixin, AdminFormNonSuperUserSavePermissionDeniedMixin, admin.ModelAdmin):
    form = WishlistAdminForm

# class WishlistAdmin(admin.ModelAdmin):
    inlines =[WishlistItemInline,]
    list_display = (u'id', 'created', 'modified', 'customer')
    # list_filter = ('created', 'modified',) # 'customer')
            
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Limit choices to only your vendor."""

        if db_field.name == 'customer':
            kwargs["queryset"] = User.objects.filter(is_staff = False)
                
        return super(WishlistAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)
        
admin.site.register(Wishlist, WishlistAdmin)
