from django.db import models
from catalog.models import Product, Vendor, VendorProduct, Taxclass, Package
from django_extensions.db.models import TimeStampedModel
import decimal
from myutils.decimal_utils import round_decimal
from django.contrib.auth.models import User


class CartItem(TimeStampedModel):
    cart_id = models.CharField(max_length=50)
    quantity = models.IntegerField(default=1)
    vendor_product = models.ForeignKey(VendorProduct, blank=True, null=True, unique=False, on_delete=models.CASCADE)
    user = models.ForeignKey(User, blank=True, null=True, on_delete=models.CASCADE)

    is_buy_now = models.BooleanField(default=False)

    # is_package_item = models.BooleanField(default=False)
    package_id = models.IntegerField(blank=True, null=True)
    subscription_id = models.IntegerField(blank=True, null=True)

    intra_state_tax_strategy = True

    class Meta:
        db_table = 'cart_items'

    def get_intra_state_tax_strategy(self):
        if self.intra_state_tax_strategy == None:
            self.intra_state_tax_strategy = True

        return self.intra_state_tax_strategy

    def set_intra_state_tax_strategy(self, value):
        # self.intra_state_tax_strategy = value

        # print("tax strategy")

        self.vendor_product.set_intra_state_tax_strategy(value)

    def set_customer_category(self, cust_cat):
        self.vendor_product.set_customer_category(cust_cat)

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
        return self.vendor_product.get_title()

    def get_product(self):
        return self.vendor_product.get_product()

    def get_product_categories(self):
        return self.vendor_product.product.categories.all()

    def get_price_excl_tax(self):
        return self.vendor_product.get_price_excl_tax()

    def get_price_incl_tax(self):
        return self.vendor_product.get_price_incl_tax()

    def get_discount_percent(self):
        discount_percent = decimal.Decimal(0)
        if self.package_id:
            discount_percent = self.get_package_discount_percent()
        if discount_percent < 0:
            return self.vendor_product.get_discount_percent()
        else:
            return discount_percent

    def get_tax_classes(self):
        if self.get_intra_state_tax_strategy():
            return self.vendor_product.product.intra_state_taxes.all()
        else:
            return self.vendor_product.product.inter_state_taxes.all()

    def get_price(self):
        if self.package_id and self.get_package_discount_percent():
            vp_price_incl_tax = self.vendor_product.price_incl_tax
            
            discounted_price = round_decimal(
                    vp_price_incl_tax -
                    (vp_price_incl_tax * self.get_package_discount_percent() / decimal.Decimal(100))
                )

            return discounted_price
        else:   
            return self.vendor_product.get_price()

       
       
    def get_tax_amount(self):
        if self.package_id  and self.get_package_discount_percent():
            price_excl_tax= decimal.Decimal(0)
            tax_percent=self.vendor_product.get_total_tax_percent()

            price_excl_tax = round_decimal(self.get_price() / ( decimal.Decimal(1) + (tax_percent/decimal.Decimal(100))))

            tax_amount = self.get_price() - price_excl_tax

            return round_decimal(tax_amount * self.quantity)
        else:
            return self.vendor_product.get_tax_amount(self.quantity)
        # discount_price = self.get_price_excl_tax() - \
        #     (self.get_price_excl_tax() * self.get_discount_percent() / decimal.Decimal(100))

        # tax_classes = self.get_tax_classes()

        # tax_amount = decimal.Decimal('0.0')
        # for tax_class in tax_classes:
        #     tax_amount += round_decimal(self.quantity * discount_price * tax_class.get_tax_percent() / decimal.Decimal(100))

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

        if self.package_id  and self.get_package_discount_percent():
            # tax_amount = self.get_tax_amount(quantity)
            price_excl_tax= decimal.Decimal(0)
            tax_percent=self.vendor_product.get_total_tax_percent()

            price_excl_tax = round_decimal(self.get_price() / ( decimal.Decimal(1) + (tax_percent/decimal.Decimal(100))))

            tax_amount_per_item = self.get_price() - price_excl_tax

            tax_amount =  tax_amount_per_item * self.quantity



            total_tax_percent = tax_percent
            tax_splits = []
            # print(self.tax_classes)
            print(tax_amount)
            for tax_class in self.vendor_product.tax_classes:
                if not tax_amount ==0:
                    tax_split_amt = round_decimal(tax_amount * tax_class.get_tax_percent() / total_tax_percent)
                    tax_splits.append((tax_class, tax_split_amt) )
                else:
                     tax_splits.append((tax_class, tax_amount) )   

            return tax_splits
        else:


            return self.vendor_product.get_tax_split(self.quantity)

        # discount_price = self.get_price_excl_tax() - \
        #     (self.get_price_excl_tax() * self.get_discount_percent() / decimal.Decimal(100))

        # tax_classes = self.get_tax_classes()

        # tax_amount = decimal.Decimal('0.0')

        # tax_split = []
        # for tax_class in tax_classes:
        #     tax_amount = round_decimal(self.quantity * discount_price * tax_class.get_tax_percent() / decimal.Decimal(100))
        #     tax_split.append((tax_class, tax_amount))

        # return tax_split

    # def get_tax_amount(self):
    #     discount_price = self.get_price_excl_tax() - \
    #         (self.get_price_excl_tax() * self.get_discount_percent() / decimal.Decimal(100))
    #     return round_decimal(self.quantity * discount_price * self.get_tax_percent() / decimal.Decimal(100))

    def get_item_total(self):
        return round_decimal(self.quantity * self.get_price())

    def get_item_total_excl_tax(self):
        return round_decimal(self.quantity * self.get_discounted_price())


   
    def get_discounted_price(self):
        if self.package_id and self.get_package_discount_percent():
            price = self.vendor_product.get_price_excl_tax()
      
            return  round_decimal(
                price - (price * self.get_package_discount_percent() / decimal.Decimal(100))
            )
        else:
            return self.vendor_product.get_discounted_price_excl_tax()
            # return price



    # def get_discounted_price(self):
    #     discount_price = round_decimal(
    #         self.get_price_excl_tax() -
    #         (self.get_price_excl_tax() * self.get_discount_percent() / decimal.Decimal(100)))
    #     return discount_price

    # def get_item_total_excl_tax(self):
    #     discount_price = round_decimal(
    #         self.get_price_excl_tax() -
    #         (self.get_price_excl_tax() * self.get_discount_percent() / decimal.Decimal(100)))

    #     return round_decimal(discount_price * self.quantity)

    def get_absolute_url(self):
        return self.vendor_product.product.get_absolute_url()

    def augment_quantity(self, quantity):
        self.quantity = self.quantity + int(quantity)
        self.save()

    def update_quantity(self, quantity):
        self.quantity = int(quantity)
        self.save()

    def get_weight_in_grams(self):
        return self.vendor_product.product.get_weight_in_grams()

    def get_total_weight_in_grams(self):
        return round_decimal(self.vendor_product.product.weight_in_grams * self.quantity)

    def is_item_cod_applicable(self):
        return self.vendor_product.get_product_cod_applicable()

    def get_package_discount_percent(self):
        discount_percent = decimal.Decimal(0)
        package  =  Package.objects.get(id=self.package_id)
        if package:
            discount_percent = package.discount_percent
        return discount_percent

