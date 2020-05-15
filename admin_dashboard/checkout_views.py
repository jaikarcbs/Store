import decimal

from django.utils import timezone

from catalog.models import VendorShippingChargesGroup, ShippingChargesSlab, DeliveryOption,FreeShippingOrderValue
from checkout.models import Cash_On_Delivery_Charges, Order, OrderItemTax
from coupon.models import Coupon, CouponUser
from customercredit.models import CreditReconciliationSummary
from myutils.decimal_utils import round_decimal


class OrderEditDynamicCartItem(object):

    def __init__(self, vendor_product, quantity, user):
        self.vendor_product = vendor_product
        self.quantity = int(quantity)
        self.user = user
        self.intra_state_tax_strategy = None

    def get_intra_state_tax_strategy(self):
        if self.intra_state_tax_strategy is None:
            self.intra_state_tax_strategy = True

        return self.intra_state_tax_strategy

    def set_intra_state_tax_strategy(self, value):
        self.intra_state_tax_strategy = value

    def get_universal_product_sku(self):
        return self.vendor_product.product.get_universal_product_sku()

    def get_vendor_sku(self):
        return self.vendor_product.get_vendor_sku()

    def get_hsn_code(self):
        return self.vendor_product.product.get_hsn_code()

    def get_hsn_code_title(self):
        if self.vendor_product.product.hsn_code:
            return self.vendor_product.product.hsn_code.title
        return None

    def get_title(self):
        return self.vendor_product.product.get_title()

    def get_product(self):
        return self.vendor_product.get_product()

    def get_product_categories(self):
        return self.vendor_product.product.categories.all()

    def get_price_excl_tax(self):
        return self.vendor_product.get_price_excl_tax()

    def get_discount_percent(self):
        return self.vendor_product.get_discount_percent()
        #return self.vendor_product.discount_percent

    # def get_tax_percent(self):
    #     return self.vendor_product.product.get_tax_class_percent()

    # def get_tax_class(self):
    #     return self.vendor_product.product.tax_class

    # def get_tax_class_title(self):
    #     return self.vendor_product.product.get_tax_class_title()

    def get_tax_classes(self):
        if self.get_intra_state_tax_strategy():
            return self.vendor_product.product.intra_state_taxes.all()
        else:
            return self.vendor_product.product.inter_state_taxes.all()

    def get_price(self):
        #return self.vendor_product.get_price()

        discount_price = self.get_price_excl_tax() - \
                         (self.get_price_excl_tax() * self.get_discount_percent() / decimal.Decimal(100))

        return round_decimal(
            discount_price + self.get_tax_amount_per_item()

        )

    # def get_price(self):

    #     discount_price = self.get_price_excl_tax() - \
    #         (self.get_price_excl_tax() * self.get_discount_percent() / decimal.Decimal(100))

    #     return round_decimal(
    #         discount_price +
    #         (discount_price * self.get_tax_percent() / decimal.Decimal(100))
    #     )

    def get_tax_amount(self):
        return self.vendor_product.get_tax_amount()
        # discount_price = self.get_price_excl_tax() - \
        #                  (self.get_price_excl_tax() * self.get_discount_percent() / decimal.Decimal(100))

        # tax_classes = self.get_tax_classes()

        # tax_amount = decimal.Decimal('0.0')
        # for tax_class in tax_classes:
        #     tax_amount += round_decimal(
        #         self.quantity * discount_price * tax_class.get_tax_percent() / decimal.Decimal(100))

        # return tax_amount

    def get_tax_amount_per_item(self):
        discount_price = self.get_price_excl_tax() - \
                         (self.get_price_excl_tax() * self.get_discount_percent() / decimal.Decimal(100))

        tax_classes = self.get_tax_classes()

        tax_amount = decimal.Decimal('0.0')
        for tax_class in tax_classes:
            tax_amount += round_decimal(discount_price * tax_class.get_tax_percent() / decimal.Decimal(100))

        return tax_amount

    def get_tax_amount_split(self):
        discount_price = self.get_price_excl_tax() - \
                         (self.get_price_excl_tax() * self.get_discount_percent() / decimal.Decimal(100))

        tax_classes = self.get_tax_classes()

        tax_split = []
        for tax_class in tax_classes:
            tax_amount = round_decimal(
                self.quantity * discount_price * tax_class.get_tax_percent() / decimal.Decimal(100))
            tax_split.append((tax_class, tax_amount))

        return tax_split

    # def get_tax_amount(self):
    #     discount_price = self.get_price_excl_tax() - \
    #         (self.get_price_excl_tax() * self.get_discount_percent() / decimal.Decimal(100))
    #     return round_decimal(self.quantity * discount_price * self.get_tax_percent() / decimal.Decimal(100))

    def get_item_total(self):
        return round_decimal(self.quantity * self.get_price())

    def get_discounted_price(self):
        return self.vendor_product.get_discounted_price_incl_tax()
        # discount_price = round_decimal(
        #     self.get_price_excl_tax() -
        #     (self.get_price_excl_tax() * self.get_discount_percent() / decimal.Decimal(100)))
        # return discount_price

    def get_item_total_excl_tax(self):
        discount_price = round_decimal(
            self.get_price_excl_tax() -
            (self.get_price_excl_tax() * self.get_discount_percent() / decimal.Decimal(100)))

        return round_decimal(discount_price * self.quantity)

    def get_absolute_url(self):
        return self.vendor_product.product.get_absolute_url()

    def augment_quantity(self, quantity):
        self.quantity = self.quantity + int(quantity)

    def update_quantity(self, quantity):
        self.quantity = int(quantity)

    def get_weight_in_grams(self):
        return self.vendor_product.product.weight_in_grams

    def get_total_weight_in_grams(self):
        return round_decimal(self.vendor_product.product.weight_in_grams * self.quantity)


class VendorCartForOrderEdit(object):
    """VendorCart for checkout"""

    def __init__(self, vendor_id, vendor, vendor_stateprovince_id, vendor_cart_items,
                 shipping_charges_slabs, vendor_ship_charge_group, cash_on_delivery_percent, credit_summary,
                 delivery_option=None, shipping_state=None, payment_method=None, avail_credit=None,
                 coupon=None):

        super(VendorCartForOrderEdit, self).__init__()

        self.vendor_id = vendor_id
        self.vendor = vendor
        self.vendor_stateprovince_id = vendor_stateprovince_id
        self.cart_items = vendor_cart_items
        self.credit_summary = credit_summary
        self.coupon = coupon

        self.coupon_applicable_total = decimal.Decimal(0)

        self.balance_payable_by_payment_method = decimal.Decimal(0)

        self.avail_credit = avail_credit
        self.availed_credit_amount = decimal.Decimal(0)
        self.can_avail_credit = False

        # print avail_credit

        # print credit_summary.__dict__
        if credit_summary and credit_summary.amount > 0 and \
                credit_summary.status == CreditReconciliationSummary.APPROVED:
            self.can_avail_credit = True

        self.payment_method = None
        if payment_method:
            self.payment_method = payment_method

        self.shipping_state = None
        if shipping_state:
            self.shipping_state = shipping_state

        self.entry_tax = None
        self.entry_tax_percent = decimal.Decimal(0)
        self.entry_tax_amount = decimal.Decimal(0)

        self.intra_state_tax_strategy = True

        for cart_item in vendor_cart_items:
            cart_item.set_intra_state_tax_strategy(True)

        # import pdb; pdb.set_trace()
        if self.shipping_state != self.vendor_stateprovince_id:
            self.intra_state_tax_strategy = False
            for cart_item in vendor_cart_items:
                cart_item.set_intra_state_tax_strategy(False)

            # if shipping_state in entry_tax_dict:
            #     self.entry_tax =  entry_tax_dict[self.shipping_state]
            #     self.entry_tax_percent = self.entry_tax.tax_percent
            # else:
            #     pass
            #     # log saying no entry tax present in db for this state.

        self.cash_on_delivery_percent = decimal.Decimal(0)
        self.cash_on_delivery_charges = decimal.Decimal(0)

        if cash_on_delivery_percent > 0:
            self.cash_on_delivery_percent = cash_on_delivery_percent

        # print self.cash_on_delivery_percent

        self.delivery_option = None
        self.delivery_option_title = None
        self.delivery_option_percent = decimal.Decimal(0)
        if delivery_option:
            self.delivery_option = delivery_option
            self.delivery_option_title = delivery_option.title
            self.delivery_option_percent = delivery_option.percent

        # vendor cart subtotal *************************
        cart_total = decimal.Decimal('0.00')
        for cart_item in vendor_cart_items:
            cart_total += cart_item.get_item_total()

        self.subtotal = round_decimal(cart_total)
        # **************************************************

        self.coupon_discount_amount = decimal.Decimal(0)
        self.coupon_discount_type = None
        # print "before coupon discout", self.subtotal

        self.coupon_applicable_total = decimal.Decimal(0)
        # print self.coupon
        if self.coupon:

            applicable_products = self.coupon.products.all()
            applicable_cats = self.coupon.categories.all()

            if applicable_products or applicable_cats:
                for cart_item in vendor_cart_items:
                    # product applicable
                    is_product_applicable = False
                    for prod in applicable_products:
                        if cart_item.get_product().id == prod.id:
                            self.coupon_applicable_total += cart_item.get_item_total()
                            is_product_applicable = True
                            break

                    # category is applicable
                    if not is_product_applicable:
                        for cat in applicable_cats:

                            prod_cats = cart_item.get_product_categories()

                            for prod_cat in prod_cats:
                                if cat.id == prod_cat.id:
                                    self.coupon_applicable_total += cart_item.get_item_total()
                                    break
            else:
                self.coupon_applicable_total = self.subtotal

            self.coupon_discount_type = self.coupon.discount_type

            if self.coupon.discount_type == "percentage":
                self.coupon_discount_amount = (
                        self.coupon_applicable_total * self.coupon.discount_percent / decimal.Decimal(100))
                self.subtotal = round_decimal(self.subtotal - self.coupon_discount_amount)
            elif self.coupon.discount_type == "amount":
                self.coupon_discount_amount = self.coupon.discount_amount
                self.subtotal = round_decimal(self.subtotal - self.coupon_discount_amount)

        # print "coupon discout",self.coupon_discount_amount
        # print self.subtotal

        # entry tax ****************************************
        if self.entry_tax:
            self.entry_tax_amount = round_decimal(self.entry_tax_percent * self.subtotal / decimal.Decimal(100))

        self.subtotal = round_decimal(self.subtotal + self.entry_tax_amount)

        # total weight ***********
        total_weight_in_grams = decimal.Decimal('0.00')

        # total product price ************
        total_product_price = decimal.Decimal('0.00')

        for cart_item in vendor_cart_items:
            total_weight_in_grams += cart_item.get_total_weight_in_grams()
            total_product_price += cart_item.get_item_total()

        self.total_weight_in_grams = total_weight_in_grams
        # **************************************************

        # vendor cart shipping charges ****************************************
        shipping_charges_slab_from_gms = decimal.Decimal('0.00')
        shipping_charges_slab_to_gms = decimal.Decimal('0.00')
        shipping_charges_slab_from_price = 0
        shipping_charges_slab_to_price = 0
        shipping_charge_type = None
        shipping_charges = 0

        if vendor_ship_charge_group.charges_apply_type == VendorShippingChargesGroup.PRICE:
            for slab in shipping_charges_slabs:
                if slab.from_price <= total_product_price <= slab.to_price:
                    shipping_charges_slab_from_price = slab.from_price
                    shipping_charges_slab_to_price = slab.to_price
                    shipping_charge_type = slab.shipping_charge_type
                    shipping_charges = slab.amount
                    break
        if vendor_ship_charge_group.charges_apply_type == VendorShippingChargesGroup.WEIGHT:
            for slab in shipping_charges_slabs:
                if slab.from_grams <= total_weight_in_grams <= slab.to_grams:
                    shipping_charges_slab_from_gms = slab.from_grams
                    shipping_charges_slab_to_gms = slab.to_grams
                    shipping_charge_type = slab.shipping_charge_type
                    shipping_charges = slab.amount
                    break
        if vendor_ship_charge_group.charges_apply_type == VendorShippingChargesGroup.PRICE_WEIGHT:
            for slab in shipping_charges_slabs:
                if slab.from_grams <= total_weight_in_grams <= slab.to_grams \
                        and slab.from_price <= total_product_price <= slab.to_price:
                    shipping_charges_slab_from_gms = slab.from_grams
                    shipping_charges_slab_to_gms = slab.to_grams
                    shipping_charges_slab_from_price = slab.from_price
                    shipping_charges_slab_to_price = slab.to_price
                    shipping_charge_type = slab.shipping_charge_type
                    shipping_charges = slab.amount
                    break

        if self.delivery_option:
            shipping_charges = round_decimal(
                shipping_charges + (shipping_charges * self.delivery_option.percent / decimal.Decimal(100)))

        self.shipping_charges = shipping_charges
        self.shipping_charges_slab_to_gms = shipping_charges_slab_to_gms
        self.shipping_charges_slab_from_gms = shipping_charges_slab_from_gms
        self.shipping_charges_slab_from_price = shipping_charges_slab_from_price
        self.shipping_charges_slab_to_price = shipping_charges_slab_to_price
        self.shipping_charge_type = shipping_charge_type
        # **************************************************

        self.grand_total = self.subtotal + self.shipping_charges

        # customer credit ****************************
        # availed_credit_amount = decimal.Decimal('0.00')

        if avail_credit and credit_summary and credit_summary.amount > 0 and \
                credit_summary.status == CreditReconciliationSummary.APPROVED:

            if credit_summary.amount >= self.grand_total:
                self.availed_credit_amount = self.grand_total
                self.balance_payable_by_payment_method = round_decimal(self.grand_total - self.availed_credit_amount)
            else:
                self.availed_credit_amount = credit_summary.amount
                # balance payable by payment method
                self.balance_payable_by_payment_method = round_decimal(self.grand_total - self.availed_credit_amount)

        else:
            self.balance_payable_by_payment_method = round_decimal(self.grand_total - self.availed_credit_amount)

        # print avail_credit
        # print self.availed_credit_amount
        # print self.grand_total
        # print self.balance_payable_by_payment_method

        # print self.payment_method

        self.cash_on_delivery_charges = decimal.Decimal(0)
        if avail_credit and credit_summary and credit_summary.amount > 0 and \
                credit_summary.status == CreditReconciliationSummary.APPROVED:

            if self.payment_method == "cod" and self.balance_payable_by_payment_method > 0:
                # self.cash_on_delivery_percent= decimal.Decimal(0)

                if self.cash_on_delivery_percent > 0:
                    # print "here"

                    self.cash_on_delivery_charges = round_decimal(
                        self.balance_payable_by_payment_method * self.cash_on_delivery_percent / decimal.Decimal(100))

                    if self.cash_on_delivery_charges < decimal.Decimal(50):
                        self.cash_on_delivery_charges = decimal.Decimal(50)

                    self.balance_payable_by_payment_method = round_decimal(self.balance_payable_by_payment_method
                                                                           + self.cash_on_delivery_charges)
                    self.grand_total = round_decimal(self.grand_total + self.cash_on_delivery_charges)

                    # print self.cash_on_delivery_percent
                    # print self.cash_on_delivery_charges
                    # print self.balance_payable_by_payment_method
                    # print self.grand_total
        else:
            # cash on delivery charges*********************************************

            # self.cash_on_delivery_percent= decimal.Decimal(0)
            # self.cash_on_delivery_charges = decimal.Decimal(0)

            if self.payment_method == "cod":
                self.cash_on_delivery_charges = round_decimal(self.balance_payable_by_payment_method *
                                                              self.cash_on_delivery_percent / decimal.Decimal(100))

                if self.cash_on_delivery_charges < decimal.Decimal(50):
                    self.cash_on_delivery_charges = decimal.Decimal(50)

                self.balance_payable_by_payment_method = round_decimal(self.balance_payable_by_payment_method
                                                                       + self.cash_on_delivery_charges)
                self.grand_total = round_decimal(self.grand_total + self.cash_on_delivery_charges)

            # **************************************************
        # print self.cash_on_delivery_percent
        # print self.cash_on_delivery_charges
        # print self.balance_payable_by_payment_method
        # print self.grand_total

    def get_total(self):
        return self.grand_total


class CartsForOrderEdit(object):
    """carts for checkout"""

    @property
    def total(self):

        total = decimal.Decimal('0.00')
        for cart in self.vendor_carts:
            total += cart.get_total()

        total = round_decimal(total)
        return total

    # @property
    # def total_incl_cod_charges(self):

    #     total_incl_cod_charges = decimal.Decimal('0.00')
    #     for cart in self.vendor_carts:
    #         total_incl_cod_charges += cart.total_incl_cod_charges

    #     total_incl_cod_charges = round_decimal(total_incl_cod_charges)
    #     return total_incl_cod_charges

    @property
    def total_cash_on_delivery_charges(self):

        cash_on_delivery_charges = decimal.Decimal('0.00')
        for cart in self.vendor_carts:
            cash_on_delivery_charges += cart.cash_on_delivery_charges

        cash_on_delivery_charges = round_decimal(cash_on_delivery_charges)
        return cash_on_delivery_charges

    @property
    def total_shipping_charges(self):

        shipping_charges = decimal.Decimal('0.00')
        total = decimal.Decimal('0.00')
        for cart in self.vendor_carts:
            total += cart.total
            shipping_charges += cart.shipping_charges
        free_shipping = FreeShippingOrderValue.objects.first()
        print(total,free_shipping.free_shipping_ordervalue)
        if free_shipping and (total >= free_shipping.free_shipping_ordervalue):
            shipping_charges=0

        shipping_charges = round_decimal(shipping_charges)
        return shipping_charges

    @property
    def total_coupon_discount_amount(self):

        coupon_discount_amount = decimal.Decimal('0.00')
        for cart in self.vendor_carts:
            coupon_discount_amount += cart.coupon_discount_amount

        coupon_discount_amount = round_decimal(coupon_discount_amount)
        return coupon_discount_amount

    @property
    def total_availed_credit_amount(self):

        availed_credit_amount = decimal.Decimal('0.00')
        for cart in self.vendor_carts:
            availed_credit_amount += cart.availed_credit_amount

        availed_credit_amount = round_decimal(availed_credit_amount)
        return availed_credit_amount

    @property
    def total_balance_payable(self):

        balance_payable = decimal.Decimal('0.00')
        for cart in self.vendor_carts:
            balance_payable += cart.balance_payable_by_payment_method

        balance_payable = round_decimal(balance_payable)
        return balance_payable

    @property
    def can_avail_credit(self):

        can_avail_credit = False
        for cart in self.vendor_carts:
            if cart.can_avail_credit and cart.can_avail_credit:
                can_avail_credit = True
                break

        return can_avail_credit

    def __init__(self, cart_items, cash_on_delivery_percent,
                 credit_summaries, delivery_option=None, shipping_state=None,
                 payment_method=None, avail_credit=None, coupon=None):

        super(CartsForOrderEdit, self).__init__()

        self.cart_items = cart_items
        self.cash_on_delivery_percent = cash_on_delivery_percent

        self.payment_method = payment_method

        self.coupon = coupon

        # group cart items by vendor ******************************************
        cart_items_by_vendor = {}
        for item in cart_items:
            if str(item.vendor_product.vendor_id) in cart_items_by_vendor:
                cart_items_by_vendor[str(item.vendor_product.vendor_id)].append(item)
            else:
                item_list = [item]
                cart_items_by_vendor[str(item.vendor_product.vendor_id)] = item_list
        # **************************************************

        # group customer credit by vendor ****************
        credit_by_vendor = {}
        for credit_summary in credit_summaries:
            credit_by_vendor[str(credit_summary.vendor_id)] = credit_summary
        # ***************************************

        # make vendor carts **********************************
        self.vendor_carts = []

        is_coupon_applied = False
        for vendor_id, vendor_cart_items in cart_items_by_vendor.items():
            coupon2 = None
            if self.coupon and not is_coupon_applied and self.coupon.applicable_to_vendor(vendor_id) \
                    and self.coupon.applicable_to_categories_products(vendor_cart_items):
                coupon2 = self.coupon
                is_coupon_applied = True

            credit_summary = None
            if str(vendor_id) in credit_by_vendor:
                credit_summary = credit_by_vendor[str(vendor_id)]

            vendor_stateprovince_id = vendor_cart_items[0].vendor_product.vendor.state_id
            vendor = vendor_cart_items[0].vendor_product.vendor

            try:
                vendor_ship_charge_groups = VendorShippingChargesGroup.objects.filter(vendor=vendor, is_active=True)

                if vendor_ship_charge_groups.count() > 0:
                    pass
                else:
                    vendor_ship_charge_groups = VendorShippingChargesGroup.objects.filter(
                        vendor__isnull=True, is_active=True)

                vendor_ship_charge_group = None
                if vendor_ship_charge_groups.count() > 0:
                    for vsg in vendor_ship_charge_groups:
                        vendor_ship_charge_group = vsg
                        break

                shipping_charges_slabs = ShippingChargesSlab.objects.filter(
                    vendor_shipping_charges_group=vendor_ship_charge_group)
            except Exception as e:
                raise e

            vendor_cart = VendorCartForOrderEdit(vendor_id, vendor, vendor_stateprovince_id, vendor_cart_items,
                                                 shipping_charges_slabs, vendor_ship_charge_group,
                                                 cash_on_delivery_percent, credit_summary,
                                                 delivery_option=delivery_option, shipping_state=shipping_state,
                                                 payment_method=payment_method, avail_credit=avail_credit,
                                                 coupon=coupon2)

            self.vendor_carts.append(vendor_cart)
        # ******************************************


def get_dynamic_carts_for_order_edit(cart_items, customer, coupon_code=None, shipping_state=None,
                                     delivery_option_id=None, payment_method=None, avail_credit=None):
    # fetch data *******************

    # fetch delivery option
    delivery_option = None
    if delivery_option_id and delivery_option_id != '-1':
        delivery_option = DeliveryOption.objects.get(pk=delivery_option_id)
    # print delivery_option

    # fetch cod charges
    cash_on_delivery_charges = Cash_On_Delivery_Charges.objects.first()
    cash_on_delivery_percent = decimal.Decimal('0.00')
    if cash_on_delivery_charges:
        cash_on_delivery_percent = cash_on_delivery_charges.charge_percent

    # fetch customer credits
    credit_summaries = CreditReconciliationSummary.objects.filter(
        customer=customer, status=CreditReconciliationSummary.APPROVED)

    coupon = None
    if coupon_code:
        try:
            coupon = Coupon.objects.get(coupon_code=coupon_code)
        except Coupon.DoesNotExist:
            # print "coupon_code does not exist-%s" % coupon_code
            pass
            # raise
        else:
            pass
        finally:
            pass

    # print coupon
    # build carts ********************
    carts = CartsForOrderEdit(cart_items, cash_on_delivery_percent, credit_summaries, delivery_option=delivery_option,
                              shipping_state=shipping_state, payment_method=payment_method, avail_credit=avail_credit,
                              coupon=coupon)

    return carts


def single_order_item_edit(customer, carts, order, oi_qs, order_update=False):
    order_items = []
    for cart in carts.vendor_carts:

        # update shipping charges
        order.shipping_charges = cart.shipping_charges
        order.shipping_charges_slab_to_gms = cart.shipping_charges_slab_to_gms
        order.shipping_charges_slab_from_gms = cart.shipping_charges_slab_from_gms
        order.shipping_charges_slab_from_price = cart.shipping_charges_slab_from_price
        order.shipping_charges_slab_to_price = cart.shipping_charges_slab_to_price
        order.shipping_charge_type = cart.shipping_charge_type

        # update entry tax
        order.entry_tax = cart.entry_tax
        order.entry_tax_percent = cart.entry_tax_percent
        order.entry_tax_amount = cart.entry_tax_amount

        order.avail_credit = cart.can_avail_credit and cart.avail_credit
        # update custommer availed credit amount
        order.availed_credit_amount = cart.availed_credit_amount

        # balance amt if any paid by one for the payment methods
        order.balance_payable_by_payment_method = cart.balance_payable_by_payment_method

        # final total
        order.order_total = cart.grand_total

        # update cash on delivery details , if payment method  chosen is cash_on_delivery
        # payment_method = form_dict['payment_method']
        if cart.payment_method == Order.CASH_ON_DELIVERY and cart.balance_payable_by_payment_method > 0:
            order.cash_on_delivery_percent = cart.cash_on_delivery_percent
            order.cash_on_delivery_charges = cart.cash_on_delivery_charges
        else:
            order.cash_on_delivery_charges = decimal.Decimal(0)
            order.cash_on_delivery_percent = decimal.Decimal(0)

        # attach order to vendor
        # update vendor info*******************
        order.vendor_id = cart.vendor_id
        order.vendor_title = cart.vendor.title
        order.vendor_exact_business_name = cart.vendor.exact_business_name
        order.vendor_state_id = cart.vendor.state_id

        order.vendor_addressline1 = cart.vendor.addressline1
        order.vendor_addressline2 = cart.vendor.addressline2
        order.vendor_city = cart.vendor.city
        order.vendor_zipcode = cart.vendor.zipcode
        order.vendor_tin = cart.vendor.tin
        order.vendor_tan = cart.vendor.tan
        order.vendor_cst = cart.vendor.cst
        order.vendor_gst_registration_no = cart.vendor.gst_registration_no
        # *****************************************

        # update delivery option
        # delivery_option = form_dict.get('delivery_option', None)
        if cart.delivery_option:
            order.delivery_option = cart.delivery_option
            order.delivery_option_percent = cart.delivery_option.percent
            order.delivery_option_title = cart.delivery_option.title
            order.delivery_option_charges = decimal.Decimal(0)
        else:
            # elif delivery_option == '-1':
            order.delivery_option = None
            order.delivery_option_percent = decimal.Decimal(0)
            order.delivery_option_title = None
            order.delivery_option_charges = decimal.Decimal(0)

        # update shipping city name, billing city name
        # shipping_city = form_dict.get('shipping_city_back', None)
        # if shipping_city:
        #     order.shipping_city_name = shipping_city.name
        # billing_city = form_dict.get('billing_city_back', None)
        # if billing_city:
        #     order.billing_city_name = billing_city.name

        # order.shipping_city_name = form_dict.get('shipping_city2', None)
        # order.billing_city_name = form_dict.get('billing_city2', None)

        # update shippint state name ,billing sttate name
        shipping_state = order.shipping_state
        if shipping_state:
            order.shipping_state_name = shipping_state.name

        billing_state = order.billing_state
        if billing_state:
            order.billing_state_name = billing_state.name

        if cart.entry_tax:
            order.entry_tax = cart.entry_tax
            order.entry_tax_amount = cart.entry_tax_amount
            order.entry_tax_title = cart.entry_tax.title
            order.entry_tax_percent = cart.entry_tax.tax_percent
        else:
            order.entry_tax = None
            order.entry_tax_title = None
            order.entry_tax_amount = decimal.Decimal(0)
            order.entry_tax_percent = decimal.Decimal(0)

        # update coupon details ****
        if cart.coupon:
            order.coupon_code = cart.coupon.coupon_code
            order.coupon = cart.coupon
            order.coupon_discount_percent = cart.coupon.discount_percent
            order.coupon_discount_amount = cart.coupon_discount_amount
            order.coupon_discount_type = cart.coupon.discount_type
            order.coupon_applicable_total = cart.coupon_applicable_total

        order.status = Order.SUBMITTED

        if order_update:
            order.save()

            if cart.coupon:
                CouponUser.objects.create(coupon=cart.coupon, user=customer, redeemed_on=timezone.now(),
                                          order_id=order.id)

        # order item fields ************
        # =============
        # u'id',
        # 'created',
        # 'modified',
        # 'title',
        # 'vendor_product',
        # 'quantity',
        # 'price_excl_tax',
        # 'discount_percent',
        # 'discounted_price',
        # 'order',
        # 'tax_class',
        # 'tax_class_title',
        # 'tax_class_percent',
        # 'weight_in_grams',
        # 'tax_amount',
        # 'item_total',

        # if the order save succeeded
        if order.pk:
            ci = cart.cart_items[0]

            # create order item for each cart item
            oi = oi_qs.first()
            oi.title = ci.get_title()
            oi.vendor_product = ci.vendor_product
            oi.quantity = ci.quantity
            oi.price_excl_tax = ci.get_price_excl_tax()
            oi.discount_percent = ci.get_discount_percent()
            oi.discounted_price = ci.get_discounted_price()
            oi.order = order

            oi.tax_class = None
            oi.tax_class_title = None
            oi.tax_class_percent = decimal.Decimal(0)
            # oi.tax_class = ci.get_tax_class()
            # oi.tax_class_title = ci.get_tax_class_title()
            # oi.tax_class_percent = ci.get_tax_percent()
            oi.price = ci.get_price()

            oi.tax_amount = ci.get_tax_amount()
            oi.item_total = ci.get_item_total()

            oi.weight_in_grams = ci.get_weight_in_grams()
            oi.total_weight_in_grams = ci.get_total_weight_in_grams()

            oi.universal_product_sku = ci.get_universal_product_sku()
            oi.vendor_sku = ci.get_vendor_sku()

            oi.hsn_code = ci.get_hsn_code()
            oi.hsn_code_title = ci.get_hsn_code_title()

            if order_update:
                oi.save()

                order_item_taxes = oi.order_item_taxes.all()

                # exist_order_item_taxes = [oit.tax_class for oit in order_item_taxes]
                # eoit = []
                # for tax_class, tax_amount in ci.get_tax_amount_split():
                #     if tax_class in exist_order_item_taxes:
                #         eoit.append(tax_class)
                for oit in order_item_taxes:
                    # if oit.tax_class not in eoit:
                    oit.delete()

                for tax_class, tax_amount in ci.get_tax_amount_split():
                    OrderItemTax.objects.create(order_item=oi, tax_class=tax_class, tax_amount=tax_amount,
                                                          tax_class_title=tax_class.get_tax_class_title(),
                                                          tax_class_percent=tax_class.get_tax_percent())

            order_items.append(oi)

    return order, order_items
