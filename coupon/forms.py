from .models import Coupon, CouponUser
from django import forms
from django.utils.translation import ugettext_lazy as _

from catalog.models import Vendor
from cart import cart2
import decimal


class CouponForm(forms.Form):
    coupon_code = forms.CharField(label=_("Coupon code"), widget=forms.HiddenInput)

    def __init__(self, *args, **kwargs):
        self.user = None
        # self.types = None
        if 'user' in kwargs:
            self.user = kwargs['user']
            del kwargs['user']
        if 'request' in kwargs:
            self.request = kwargs['request']
            del kwargs['request']
        if 'vendor_carts' in kwargs:
            self.vendor_carts = kwargs['vendor_carts']
            del kwargs['vendor_carts']

        super(CouponForm, self).__init__(*args, **kwargs)

    def clean_coupon_code(self):
        code = self.cleaned_data['coupon_code']

        # print code
        try:
            coupon = Coupon.objects.get(coupon_code=code)
        except Coupon.DoesNotExist:
            raise forms.ValidationError(_("This code is not valid."))
        self.coupon = coupon

        if self.user is None:  # and coupon.user_limit is not 1:
            # coupons with can be used only once can be used without tracking the user, otherwise there is no chance
            # of excluding an unknown user from multiple usages.
            raise forms.ValidationError(_(
                "The server must provide an user to this form to allow you to use this code. Maybe you need to sign in?"
            ))

        if coupon.is_redeemed:
            raise forms.ValidationError(_("This code has already been redeemed."))

        if coupon.is_customer_redeemed(self.user):
            raise forms.ValidationError(_("This code has already been redeemed by your account."))

        # try:  # check if there is a user bound coupon existing
        #     user_coupon = coupon.users.get(user=self.user)
        #     # if user_coupon.redeemed_at is not None:
        #     raise forms.ValidationError(_("This code has already been used by your account."))
        # except CouponUser.DoesNotExist:
        #     pass
        #     # if coupon.user_limit is not 0:  # zero means no limit of user count
        #     #     # only user bound coupons left and you don't have one
        #     #     if coupon.user_limit is coupon.users.filter(user__isnull=False).count():
        #     #         raise forms.ValidationError(_("This code is not valid for your account."))
        #     #     if coupon.user_limit is coupon.users.filter(redeemed_at__isnull=False).count():  # all coupons redeemed
        #     #         raise forms.ValidationError(_("This code has already been used."))

        # if self.types is not None and coupon.type not in self.types:
        #     raise forms.ValidationError(_("This code is not meant to be used here."))

        if coupon.campaign_not_started():
            raise forms.ValidationError(_("This Coupon Campaign has still not started."))

        if coupon.expired():
            raise forms.ValidationError(_("This code is expired."))

        # validate against min order amount ********
        # vendor_qs = Vendor.objects.filter(status='approved')
        # vendor_dict = dict( [ (str(v.id), v) for v in vendor_qs])

        # cart_items = cart2.get_cart_items(self.request)
        # vendor_carts = cart2.group_cart_by_vendor(cart_items,vendor_dict)
        # cart_total = cart2.get_vendor_carts_total(vendor_carts)

        self.applicable_vendors = coupon.applicable_vendors.all()

        applicable_order_amount = decimal.Decimal(0.0)

        # print "applicable_vendors" ,self.applicable_vendors

        for vendor in self.applicable_vendors:
            for cart in self.vendor_carts:
                # print cart.vendor_id
                # print vendor.id
                if str(cart.vendor_id) == str(vendor.id):
                    applicable_order_amount += cart.total

        # print "min_order_amount", coupon.min_order_amount
        # print "applicable_order_amount",applicable_order_amount
        if coupon.min_order_amount > applicable_order_amount:
            raise forms.ValidationError("This cart's applicable order amount is less than Coupon's minimum order amount.")

        # ************

        return code
