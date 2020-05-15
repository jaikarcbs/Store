# from catalog.models import VendorProduct, IntraStateTax, Product
# from myutils.decimal_utils import round_decimal
# import collections
# import decimal
# def run():
#     prod_tax_dict = collections.defaultdict(list)
#     intra_state_taxes = IntraStateTax.objects.all().select_related('tax_class')
#     # inter_state_taxes =InterStateTax.objects.filter(product_id__in=p_ids).select_related('tax_class')
#     for t in intra_state_taxes:
#         prod_tax_dict[t.product_id].append(t.tax_class)
#     vendor_products = VendorProduct.objects.filter(is_active=True).select_related('product').select_related('vendor')
#     for vp in vendor_products:
#         vp.set_tax_classes(prod_tax_dict.get(vp.product_id, []))
#     for vp in vendor_products:
#         vp.price_incl_tax = decimal.Decimal(0)
#         p = round_decimal(vp.price_excl_tax + vp.price_excl_tax * (vp.get_total_tax_percent() / decimal.Decimal(100)))
#         vp.price_incl_tax = p
#         vp.price_excl_tax = 0
#         vp.save()
#         # print(vp.price_excl_tax, vp.get_total_tax_percent(), p)
