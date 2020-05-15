from accounts.models import UserProfile, UserAddress
from catalog.models import StateProvince
from myutils.decimal_utils import round_decimal
import collections
import decimal
def run():
    user_dict = {}
    userprofile_qs = UserProfile.objects.all()
    # inter_state_taxes =InterStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')
    for u in userprofile_qs:
        user_dict[u.id]=u
    # vendor_products = VendorProduct.objects.filter(is_active=True).select_related('product').select_related('vendor')
    # UserAddress.objects.all().delete()
    for u_id, user_d in user_dict.items():
        if user_d.shipping_name or user_d.shipping_address_1 or user_d.shipping_state:
            print(user_d.user,"shipping address done")
            userprofile_ins = UserProfile.objects.get(id=u_id)
            # state_ins = StateProvince.objects.get(name=user_d.shipping_state)
            UserAddress.objects.create(
                address_type='shipping_information',
                user_name = userprofile_ins,
                name = user_d.shipping_name,
                phone_no = user_d.phone,
                address_1 = user_d.shipping_address_1,
                address_2 = user_d.shipping_address_2,
                state = user_d.shipping_state,
                city = user_d.shipping_city2,
                country = user_d.shipping_country,
                pincode = user_d.shipping_zip,
                set_default_address=True,
            )
        if user_d.billing_name or user_d.billing_address_1 or user_d.billing_state:
            print(user_d.user,"billing address done")
            userprofile_ins = UserProfile.objects.get(id=u_id)
            UserAddress.objects.create(
                address_type='billing_information',
                user_name = userprofile_ins,
                name = user_d.billing_name,
                phone_no = user_d.phone,
                address_1 = user_d.billing_address_1,
                address_2 = user_d.billing_address_2,
                state = user_d.billing_state,
                city = user_d.billing_city2,
                country = user_d.billing_country,
                pincode = user_d.billing_zip,
                set_default_address=True,
            )

        # print(vp.price_excl_tax, vp.get_total_tax_percent(), p)
