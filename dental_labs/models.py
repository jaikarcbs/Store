# -*- coding: utf-8 -*-
from __future__ import unicode_literals

import decimal
import logging

from catalog.models import City, StateProvince
from django import forms
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.html import format_html
from django_extensions.db.fields import AutoSlugField
from django_extensions.db.models import (TimeStampedModel,
                                         TitleDescriptionModel,
                                         TitleSlugDescriptionModel)
from model_utils import Choices
from model_utils.fields import StatusField
from myutils.decimal_utils import round_decimal

logger = logging.getLogger(__name__)


class Certificate(models.Model):
    name = models.CharField(max_length=80)

    class Meta:
        verbose_name = "Certificate"
        verbose_name_plural = "Certificates"

    def __str__(self):
        return self.name


class ActiveServiceManager(models.Manager):
    def get_query_set(self):
        return super(ActiveServiceManager, self).get_query_set().filter(is_active=True)


class Service(TimeStampedModel, TitleDescriptionModel):
    slug = AutoSlugField(populate_from='title', max_length=255)
    tax_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0.0)
    is_active = models.BooleanField(default=True, blank=True)

    object = models.Manager
    active = ActiveServiceManager

    class Meta:
        db_table = 'services'
        ordering = ['-created']

    def __str__(self):
        return self.title


class Lab(TimeStampedModel, TitleSlugDescriptionModel):
    LAB_STATUSES = Choices('requested', 'approved', 'declined', )

    year_established = models.PositiveSmallIntegerField(blank=True)
    years_of_experience = models.PositiveSmallIntegerField(blank=True)
    certificates = models.ManyToManyField(Certificate, related_name='certificates')
    services = models.ManyToManyField(Service, related_name='services')

    logo = models.ImageField(upload_to="lab/logo", blank=True, null=True)
    banner = models.ImageField(upload_to='lab/banner', blank=True, null=True)

    # Address
    address_line1 = models.CharField(max_length=100)
    address_line2 = models.CharField(max_length=100, blank=True)
    state = models.ForeignKey(
        StateProvince, help_text="Used to determine Inter state Tax.", max_length=20, to_field="iso_code")
    city = models.ForeignKey(City)
    zipcode = models.CharField(max_length=6, )

    # geo positioning map service
    latitude = models.FloatField(blank=True, null=True)
    longitude = models.FloatField(blank=True, null=True)

    # contact details
    phone_number = models.CharField(max_length=15, )
    email = models.EmailField(max_length=50, blank=True, )

    # contact person
    contact_person = models.CharField(max_length=50, )
    contact_person_email = models.CharField(max_length=255, blank=True)
    contact_person_phone = models.CharField(max_length=30, blank=True)

    # Tax Details
    pan_number = models.CharField(max_length=30)
    gst_registration_no = models.CharField(verbose_name='GST Registration No.', max_length=50, blank=True, null=True)

    # Bank Details
    bank_account_name = models.CharField(max_length=100, blank=True)
    bank_account_no = models.CharField(max_length=30, blank=True)
    bank_ifsc_code = models.CharField(max_length=30, blank=True)

    locations = models.ManyToManyField(City, related_name='lab_locations')

    material_brands = models.ManyToManyField('MaterialBrand', related_name='materialbrand', blank=True)

    status = StatusField(choices_name='LAB_STATUSES', blank=True)

    class Meta:
        verbose_name = "Lab"
        verbose_name_plural = "Labs"

    def __str__(self):
        return self.title


class LabAdminUser(models.Model):
    lab = models.ForeignKey(Lab, blank=True, null=True, related_name='lab_admin')
    user = models.ForeignKey(User, blank=True, null=True)
    activation_key = models.CharField(max_length=40, blank=True, null=True)
    key_expires = models.DateTimeField(default=timezone.now, blank=True, null=True)

    def __str__(self):
        return "%s" % self.id


class BaseOrderInfo(TimeStampedModel):
    """
    model for order info
    """

    class Meta:
        abstract = True

    # contact info
    email = models.EmailField(max_length=255)
    phone = models.CharField(max_length=20)

    # shipping information
    shipping_name = models.CharField(max_length=100)
    shipping_address_1 = models.CharField(max_length=255)
    shipping_address_2 = models.CharField(max_length=255, blank=True)

    shipping_city = models.ForeignKey(City, related_name='+', blank=True, null=True)
    shipping_city_name = models.CharField(max_length=255, blank=True, null=True)

    shipping_state_name = models.CharField(max_length=255, blank=True, null=True)
    shipping_state = models.ForeignKey(
        StateProvince, related_name='+', max_length=3, to_field="iso_code")

    shipping_country = models.CharField(max_length=50)
    shipping_zip = models.CharField(max_length=10)

    # billing information
    billing_name = models.CharField(max_length=100)
    billing_address_1 = models.CharField(max_length=255)
    billing_address_2 = models.CharField(max_length=255, blank=True)

    billing_city = models.ForeignKey(City, related_name='+', blank=True, null=True)
    billing_city_name = models.CharField(max_length=255, blank=True, null=True)

    billing_state_name = models.CharField(max_length=255, blank=True, null=True)
    billing_state = models.ForeignKey(
        StateProvince, related_name='+', max_length=3, to_field="iso_code")

    billing_country = models.CharField(max_length=50)
    billing_zip = models.CharField(max_length=10)


class MaterialBrand(TitleSlugDescriptionModel, TimeStampedModel):
    image = models.ImageField(upload_to="lab/material/brand/images/", max_length=1024, blank=True, null=True)

    class Meta:
        verbose_name = "MaterialBrand"
        verbose_name_plural = "MaterialBrands"

    def __str__(self):
        return self.title


class OrderItem(TimeStampedModel):
    title = models.CharField(max_length=255, blank=True, null=True)
    lab_service = models.ForeignKey('LabService', blank=True, null=True)
    order = models.ForeignKey('Order', related_name='order_items')

    def get_service_slug(self):
        return self.lab_service.service.slug

    def get_title(self):
        return self.lab_service.service.title

    def __str__(self):
        return "%s" % self.id

    def save(self, *args, **kwargs):
        super(OrderItem, self).save(*args, **kwargs)


def getOrderDocumentsPath(instance, filename):
    # file will be uploaded to MEDIA_ROOT/user_<id>/<filename>
    return 'lab/orders/order_{0}/{1}'.format(instance.id, filename)


class Order(BaseOrderInfo):
    # each individual status
    PENDING = 1
    PROCESSED = 2
    SHIPPED = 3
    CANCELLED = 4
    COMPLETED = 5

    # set of possible order statuses
    ORDER_STATUSES = ((PENDING, 'Pending'),
                      (PROCESSED, 'Processed'),
                      (SHIPPED, 'Shipped'),
                      (CANCELLED, 'Cancelled'),
                      (COMPLETED, 'Completed'),
                      )

    GENDER_CHOICES = (
        (1, "Male"),
        (2, "Female"),
        (3, "Others")
    )

    # SHADES = (
    #     (1, "A1"),
    #     (2, "A2"),
    #     (3, "A3"),
    #     (4, "A3.5"),
    #     (5, "B1"),
    #     (6, "B2"),
    #     (7, "Others")
    # )
    #
    # PONTIC_DESIGNS = (
    #     (1, "Ridge Lap"),
    #     (2, "Modified-ridge Lap"),
    #     (3, "Stein Pontic"),
    #     (4, "Sanitory Pontic"),
    #     (5, "Bullet Pontic")
    # )
    #
    # TEETH_CHOICE = (
    #     (1, "Anterior"),
    #     (2, "Posterior")
    # )
    #
    # FPD_CHOICES = (
    #     (1, "Upper"),
    #     (2, "Lower"),
    #     (3, "Both")
    # )

    DATE_INPUT_FORMATS = ('%d-%m-%Y', '%Y-%m-%d')

    # order info
    order_date = models.DateTimeField(auto_now_add=True)
    status = models.PositiveSmallIntegerField(choices=ORDER_STATUSES, default=PENDING)
    ip_address = models.GenericIPAddressField()

    # last_updated = models.DateTimeField(auto_now=True)
    user = models.ForeignKey(User, null=True, related_name='+')
    transaction_id = models.CharField(max_length=50)

    # patient info
    patient_name = models.CharField(max_length=50, blank=True, null=True)
    patient_age = models.SmallIntegerField(blank=True, null=True)
    # patient_gender = models.PositiveSmallIntegerField(choices=GENDER_CHOICES, blank=True, null=True)
    patient_gender = models.CharField(max_length=8, blank=True, null=True)
    due_date = models.DateTimeField(default=timezone.now, blank=True, null=True)

    # Instructions
    # shade = models.PositiveSmallIntegerField(choices=SHADES, blank=True, null=True)
    shade = models.CharField(max_length=8, blank=True, null=True)
    material = models.ForeignKey(MaterialBrand, blank=True, null=True, help_text='Material brand')
    # pontic_design = models.PositiveSmallIntegerField(choices=PONTIC_DESIGNS, blank=True, null=True,
    #                                                  help_text='Tooth design')
    # teeth = models.PositiveSmallIntegerField(choices=TEETH_CHOICE, blank=True, null=True,
    #                                          help_text='Teeth front is Anterior and back is Posterior')
    pontic_design = models.CharField(max_length=32, blank=True, null=True, help_text='Tooth design')
    teeth = models.CharField(max_length=16, blank=True, null=True,
                                             help_text='Teeth front is Anterior and back is Posterior')
    # teeth thirds cervical, middle, incisal/ occlusal
    cervical = models.CharField(max_length=256, blank=True, null=True, help_text='Cervical third')
    middle = models.CharField(max_length=256, blank=True, null=True, help_text='Middle third')
    incisal_occlusal = models.CharField(max_length=256, blank=True, null=True,
                                        help_text='Anterior-Incisal or Posterior-Occlusal')
    # tooth numbers
    upper_left = models.CharField(max_length=64, blank=True, null=True, help_text='Upper left tooth numbers')
    lower_left = models.CharField(max_length=64, blank=True, null=True, help_text='Lower left tooth numbers')
    upper_right = models.CharField(max_length=64, blank=True, null=True, help_text='Upper right tooth numbers')
    lower_right = models.CharField(max_length=64, blank=True, null=True, help_text='Lower right tooth numbers')
    # fpd_upper_lower = models.PositiveSmallIntegerField(choices=FPD_CHOICES, blank=True, null=True,
    #                                                    help_text='If FPD service, must select either one')
    fpd_upper_lower = models.CharField(max_length=16, blank=True, null=True,
                                       help_text='If FPD service, must select either one')

    # lab related info
    lab = models.ForeignKey(Lab, blank=True, null=True, related_name='+')
    lab_title = models.CharField(max_length=255, blank=True, null=True)
    lab_state_id = models.CharField(max_length=2, blank=True, null=True)
    lab_address_line1 = models.CharField(max_length=100, blank=True, null=True)
    lab_address_line2 = models.CharField(max_length=100, blank=True, null=True)
    lab_city = models.ForeignKey(City, related_name='Order', blank=True, null=True)
    lab_zipcode = models.CharField(max_length=6, blank=True, null=True)

    lab_gst_registration_no = models.CharField(verbose_name='GST Registration No.', max_length=50, blank=True, null=True)

    cancel_reason = models.ForeignKey('OrderCancelReason', related_name='+', blank=True, null=True)
    cancel_comments = models.CharField(max_length=1024, blank=True, null=True)

    def save(self, *args, **kwargs):
        # print('save() is called.')
        super(Order, self).save(*args, **kwargs)

    # def __str__(self):
    #     return "%s" % (self.id)

    def __str__(self):
        return "Order %s (%s)" % (self.id, self.user)

    @property
    def order_items(self):
        if not getattr(self, '_order_items', None):
            self._order_items = OrderItem.objects.filter(order=self)
        return self._order_items


class OrderCancelReason(TitleDescriptionModel):
    # TODO: Define fields here

    class Meta:
        verbose_name = "OrderCancelReason"
        verbose_name_plural = "OrderCancelReasons"

    def __str__(self):
        return self.title


class LabService(TimeStampedModel):
    """lab service
    """

    lab = models.ForeignKey(Lab, related_name='lab_services')
    service = models.ForeignKey(Service)
    price_excl_tax = models.DecimalField(max_digits=9, decimal_places=2, default=0.0)
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0.0)
    updated_by = models.ForeignKey(User, blank=True, null=True)

    class Meta:
        verbose_name = "LabService"
        verbose_name_plural = "LabServices"
        # unique_together = (('lab', 'service'),)

    def __str__(self):
        # return "%s" % (self.id)
        return "%s-%s" % (self.service, self.lab)

    def title(self):
        return "%s-%s" % (self.service, self.lab)

    def get_discounted_price(self):
        discounted_price = self.price_excl_tax
        if self.discount_percent > 0:
            discounted_price = round_decimal(
                self.price_excl_tax -
                (self.price_excl_tax * self.discount_percent / decimal.Decimal(100))
            )
        return discounted_price

    def set_tax_percent(self, tax_percent):
        if tax_percent:
            self.tax_percent = tax_percent
        else:
            self.tax_percent = decimal.Decimal(0)

    def get_price_incl_tax(self):
        tax_amount = decimal.Decimal(0)
        if self.tax_percent:
            tax_amount += round_decimal(
                self.price_excl_tax * self.tax_percent / decimal.Decimal(100)
            )
        return round_decimal(self.price_excl_tax + tax_amount)

    def get_discounted_price_incl_tax(self):
        discounted_price = self.price_excl_tax
        if self.discount_percent > 0:
            discounted_price = round_decimal(
                self.price_excl_tax -
                (self.price_excl_tax * self.discount_percent / decimal.Decimal(100))
            )

        tax_amount = decimal.Decimal(0)
        if self.tax_percent:
            tax_amount += round_decimal(
                discounted_price * self.tax_percent / decimal.Decimal(100)
            )
        return round_decimal(discounted_price + tax_amount)

    def clean_discount_percent(self):
        data = self.cleaned_data['discount_percent']

        if data > decimal.Decimal(100.00):
            raise forms.ValidationError("Percentage field cant exceed 100%.")

        # Always return the cleaned data, whether you have changed it or
        # not.
        return data


class ChatRoom(TimeStampedModel):
    ACTIVE = 1
    CLOSED = 2
    CHAT_STATUS = (
        (ACTIVE, "Active"),
        (CLOSED, "Closed")
    )
    order = models.ForeignKey(Order, related_name='chat_room')
    user = models.ForeignKey(User, related_name='chat_room')
    lab = models.ForeignKey(Lab, related_name='char_room')
    status = models.PositiveSmallIntegerField(choices=CHAT_STATUS, default=ACTIVE)

    def __str__(self):
        return "%s - %s" % (self.lab, self.user)


class ChatMessage(TimeStampedModel):
    SENT = 1
    DELIVERED = 2
    SEEN = 3
    CHATMESSAGE_STATUS = (
        (SENT, "Sent"),
        (DELIVERED, "Delivered"),
        (SEEN, "Seen")
    )
    room = models.ForeignKey(ChatRoom, related_name='chat_messages')
    user = models.ForeignKey(User, related_name='chat_messages')
    username = models.CharField(max_length=64, blank=True, null=True)
    message = models.TextField(blank=True, null=True)
    image = models.ImageField(upload_to="lab/chat/media/images", blank=True, null=True)
    video = models.FileField(upload_to="lab/chat/media/videos", blank=True, null=True)
    document = models.FileField(upload_to="lab/chat/media/documents", blank=True, null=True)
    status = models.PositiveSmallIntegerField(choices=CHATMESSAGE_STATUS, default=1)

    class Meta:
        ordering = ['created']

    # def id(self):
    #     return format_html('<label>"%s"<label/>' % (self.id))

    def __str__(self):
        return "%s" % self.user

    def save(self,*args, **kwargs):
        self.username = self.user.username
        super(ChatMessage, self).save(*args, **kwargs)

    def to_data(self):
        out = {'id': self.id, 'from': self.user, 'date': self.created.isoformat(), 'message': self.message,
               'image': self.image, 'video': self.video, 'document': self.document,'status': self.status}
        return out


class ActiveRatingReviewManager(models.Manager):

    def all(self):
        return super(ActiveRatingReviewManager, self).all().filter(is_approved=True)


class RatingReview(TimeStampedModel):
    RATINGS = ((5, 5), (4, 4), (3, 3), (2, 2), (1, 1),)
    lab_service = models.ForeignKey(LabService, blank=True, null=True, related_name='reviews')
    lab = models.ForeignKey(Lab, blank=True, null=True, related_name='reviews')
    user = models.ForeignKey(User, related_name='reviews')
    rating = models.PositiveSmallIntegerField(default=5, choices=RATINGS)
    title = models.CharField(max_length=50, verbose_name="Title of your review", null=True, blank=True)
    content = models.TextField(verbose_name="Text of your reviews", null=True, blank=True)
    is_approved = models.BooleanField(default=False)

    objects = models.Manager()
    approved = ActiveRatingReviewManager()

    class Meta:
        unique_together = (('lab_service', 'user'), ('lab', 'user'))

        verbose_name = 'RatingReview'
        verbose_name_plural = 'RatingReviews'

    # def save(self, *args, **kwargs):
    #
    #     try:
    #         defaults = {'rating': self.rating, 'content': self.content, 'is_approved': self.is_approved}
    #         if self.lab_service:
    #             # instance = RatingReview.objects.get(lab_service=self.lab_service, user=self.user)
    #             # # instance, created = RatingReview.objects.update_or_create(
    #             # #     lab_service=self.lab_service, user=self.user,
    #             # #     defaults=defaults,
    #             # # )
    #             #
    #             # for key, value in defaults.items():
    #             #     setattr(instance, key, value)
    #             # return instance.save()
    #             return super(RatingReview, self).save(force_update=True, update_fields=defaults)
    #         elif self.lab:
    #             # instance = RatingReview.objects.get(lab=self.lab, user=self.user)
    #             # # instance, created = RatingReview.objects.update_or_create(
    #             # #     lab=self.lab, user=self.user,
    #             # #     defaults=defaults,
    #             # # )
    #             #
    #             # for key, value in defaults.items():
    #             #     setattr(instance, key, value)
    #             # return instance.save()
    #             return super(RatingReview, self).save(force_update=True, update_fields=defaults)
    #     except RatingReview.DoesNotExist as e:
    #         return super(RatingReview, self).save(*args, **kwargs)
    #     except ValueError | ValidationError, e:
    #         if self.lab_service:
    #             instance = RatingReview.objects.get(lab_service=self.lab_service, user=self.user)
    #             raise ValidationError('Duplicate Entry', code='Invalid')
    #         elif self.lab:
    #             instance = RatingReview.objects.get(lab=self.lab, user=self.user)
    #             raise ValidationError('Duplicate Entry', code='Invalid')
    #     except Exception as e:
    #         logger.exception("error while rating the review.")
    #     else:
    #         pass
    #     finally:
    #         pass


class ServiceReviewSummary(models.Model):
    lab_service = models.ForeignKey(LabService, blank=True, null=True, related_name='review_summary')
    rating = models.DecimalField(max_digits=5, decimal_places=2)
    number_of_users = models.IntegerField(default=0)


class LabReviewSummary(models.Model):
    lab = models.ForeignKey(Lab, blank=True, null=True, related_name='review_summary')
    rating = models.DecimalField(max_digits=5, decimal_places=2)
    number_of_users = models.IntegerField(default=0)
