from captcha.fields import CaptchaTextInput, CaptchaField
from django import forms
from django.core import validators
from django.core.exceptions import ValidationError

import csv
from .import_csv import import_categories, import_products, import_inventory, import_vendor_price, import_hsn_codes, \
    import_zipcodes, import_vendor_zipcodes, import_vendor_product_rank


class ImportCategoriesForm(forms.Form):
    csv_file = forms.FileField()

    def save(self):
        import_categories(self.cleaned_data["csv_file"])
    # records = csv.reader(self.cleaned_data["file"])


class ImportProductsForm(forms.Form):
    csv_file = forms.FileField()

    def save(self):
        import_products(self.cleaned_data["csv_file"])


class ImportHsnCodesForm(forms.Form):
    csv_file = forms.FileField()

    def save(self):
        import_hsn_codes(self.cleaned_data["csv_file"])
    # records = csv.reader(self.cleaned_data["file"])


class ImportVendorPriceForm(forms.Form):
    csv_file = forms.FileField()

    def save(self):
        import_vendor_price(self.cleaned_data["csv_file"])
    # records = csv.reader(self.cleaned_data["file"])


class ImportVendorProductRankForm(forms.Form):
    csv_file = forms.FileField()

    def save(self):
        import_vendor_product_rank(self.cleaned_data["csv_file"])
    # records = csv.reader(self.cleaned_data["file"])




class ImportInventoryForm(forms.Form):
    csv_file = forms.FileField()

    def save(self):
        import_inventory(self.cleaned_data["csv_file"])
    # records = csv.reader(self.cleaned_data["file"])


class ImportZipCodesForm(forms.Form):
    csv_file = forms.FileField()

    def save(self):
        import_zipcodes(self.cleaned_data["csv_file"])


class ImportVendorZipCodesForm(forms.Form):
    csv_file = forms.FileField()

    def save(self):
        import_vendor_zipcodes(self.cleaned_data["csv_file"])


class CustomCaptchaTextInput(CaptchaTextInput):
    template_name = 'captcha/widgets/captcha.html'


class CaptchaForm(forms.Form):
    captcha = CaptchaField(widget=CustomCaptchaTextInput)

    def __init__(self, *args, **kwargs):
        super(CaptchaForm, self).__init__(*args, **kwargs)
        # self.helper.form_show_labels = False
        self.fields['captcha'].label = False
