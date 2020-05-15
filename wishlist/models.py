from django.db import models
from django.contrib.auth.models import User
from django_extensions.db.models import TimeStampedModel
from catalog.models import VendorProduct

# Create your models here.


class Wishlist(TimeStampedModel):
    # TODO: Define fields here

    customer = models.ForeignKey(User, on_delete=models.CASCADE)

    class Meta:
        verbose_name = "Wishlist"
        verbose_name_plural = "Wishlists"

    def __str__(self):
        return "%s's wishlist" % (self.customer)

    # def save(self):
    #     pass

    # #@models.permalink
    # def get_absolute_url(self):
    #     return ('')

    # TODO: Define custom methods here


class WishlistItem(TimeStampedModel):
    # TODO: Define fields here

    wishlist = models.ForeignKey(Wishlist, on_delete=models.CASCADE)
    vendor_product = models.ForeignKey(VendorProduct, on_delete=models.CASCADE)

    class Meta:
        verbose_name = "WishlistItem"
        verbose_name_plural = "WishlistItems"

    def __str__(self):
        return "%s -%s" % (self.wishlist, self.vendor_product)

    # def save(self):
    #     pass

    # #@models.permalink
    # def get_absolute_url(self):
    #     return ('')

    # TODO: Define custom methods here
