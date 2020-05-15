from django import forms
from .models import WishlistItem


class ProductAddToWishlistForm(forms.Form):
    product_slug = forms.CharField(max_length=100)
    vendor_id = forms.IntegerField()
