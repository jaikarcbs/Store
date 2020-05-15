from django.contrib import admin

from .models import CartItem
from catalog.models import VendorAdminUser, VendorProduct
from dal import autocomplete
from django import forms
from ajax_select import make_ajax_form
from ajax_select.admin import AjaxSelectAdmin


# class CartItemForm(forms.ModelForm):
#     class Meta:
#         model = CartItem
#         fields = '__all__'
#         widgets = {'vendor_product': autocomplete.ModelSelect2(url='vendorproduct-autocomplete'), }


class CartItemAdmin(admin.ModelAdmin):
    # form = CartItemForm
    form = make_ajax_form(CartItem, {
        # fieldname: channel_name
        'vendor_product': 'vendor_products',
    })    

    list_display = (
        u'id',
        'created',
        'modified',
        'cart_id',
        'quantity',
        'vendor_product',
        'user',
    )
    #list_filter = ('created', 'modified',) #'user')
    # raw_id_fields = ('vendor_product',)
    list_select_related = ('vendor_product__vendor', 'vendor_product__product', 'user',)

    def get_queryset(self, request):
        """Limit to current vendor's cart items."""

        qs = super(CartItemAdmin, self).get_queryset(request)
        qs = qs.select_related('user').select_related('vendor_product__vendor').\
            select_related('vendor_product__product')

        if request.user.is_superuser:
            return qs.order_by('-created', 'cart_id')

        vendor_admin_user = VendorAdminUser.objects.get(user=request.user)
        return qs.filter(vendor_product__vendor=vendor_admin_user.vendor).order_by('-created', 'cart_id')

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == 'vendor_product':
            kwargs["queryset"] = VendorProduct.objects.all().\
                select_related('vendor').\
                select_related('product')

        return super(CartItemAdmin, self).formfield_for_foreignkey(
            db_field, request, **kwargs)


admin.site.register(CartItem, CartItemAdmin)
