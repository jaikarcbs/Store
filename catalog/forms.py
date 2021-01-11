# from django import forms
# from catalog.models import Product, Category

# class ProductAdminForm(forms.ModelForm):
#     """ ModelForm class to validate product instance data before saving from admin interface """
#     class Meta:
#         model = Product

#     def clean_price(self):
#         if self.cleaned_data['price'] <= 0:
#             raise forms.ValidationError('Price supplied must be greater than zero.')
#         return self.cleaned_data['price']

from .models import ProductReview, PageChunk, CHUNK_LAYOUT_TYPES, BANNER_TYPES, ALIGNMENT_CHOICES,get_avail_chunk_types, get_chunk_types, Vendor, Brand, Category, VendorProduct
from .models import CategoryLandingPageConfig,GmcProduct, BrandLandingPageConfig, VendorLandingPageConfig, VendorCategoryPageConfig, VendorBrandPageConfig,StateProvince,City
from django import forms

from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Fieldset, ButtonHolder, Submit,Button, Div
from cart.cart2 import NotEnoughProductStockWithVendorError
from datetime import datetime
from django_starfield import Stars
from django.contrib.auth.models import User
from .models import Package
from ajax_select.fields import  AutoCompleteSelectMultipleField
# from datetimepicker.widgets import DateTimePicker



class ProductAddToCartForm(forms.Form):
    quantity = forms.IntegerField(widget=forms.TextInput(attrs={'size': '2', 'value': '1', 'maxlength': '5', 'placeholder': 'Enter Quantity'}), error_messages={
                                  'invalid': 'Please enter a valid quantity.'}, min_value=1)
    product_slug = forms.CharField(widget=forms.HiddenInput())
    vendor_id = forms.IntegerField(widget=forms.HiddenInput())
    # override the default __init__ so we can set the request

    def __init__(self,  *args, **kwargs):
        # self.request = request
        super(ProductAddToCartForm, self).__init__(*args, **kwargs)



    # custom validation to check for cookies
    # def clean(self):
    #   if self.request:
    #       if not self.request.session.test_cookie_worked():
    #           raise forms.ValidationError("Cookies must be enabled.")
    #   return self.cleaned_data

class ProductRemoveFromCartForm(forms.Form):
    product_slug = forms.CharField(widget=forms.HiddenInput())
    vendor_id = forms.IntegerField(widget=forms.HiddenInput())
    # override the default __init__ so we can set the request

    # def __init__(self, request=None, *args, **kwargs):
    #     self.request = request
    #     super(ProductRemoveFromCartForm, self).__init__(*args, **kwargs)


class ProductReviewForm(forms.ModelForm):
    rating = forms.IntegerField(widget=Stars)

    def __init__(self, *args, **kwargs):
        super(ProductReviewForm, self).__init__(
            *args, **kwargs)  # Call to ModelForm constructor
        # self.fields['rating'].widget.attrs['style'] = 'width:100px'

        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Fieldset('Write a review',
                'vendor_product',
                'user',
                'title',
                'rating',
                'content',
                'is_approved',

            ),

            # ButtonHolder(
            #     Button('submit_review', 'Submit', ), Button('cancel_review','Cancel')
          
            # )

           
        )



    class Meta:
        model = ProductReview
        exclude = ('user', 'vendor_product', 'is_approved')

        widgets = {'content': forms.Textarea(attrs={'rows':2}),
            }
class HomePageConfigForm(forms.Form):
    height = forms.CharField(max_length=50, required=False, initial=300)
    mobile_view_height = forms.CharField(max_length=50, required=False, initial=200)
    main_banner_cols = forms.ChoiceField(choices=CHUNK_LAYOUT_TYPES, required=False)
    sub_banner_cols = forms.ChoiceField(choices=CHUNK_LAYOUT_TYPES, required=False)
    sub_banner1_height = forms.CharField(max_length=50, required=False, initial=200)
    mobile_view_sub_banner1_height = forms.CharField(max_length=50, required=False, initial=100)
    sub_banner2_height = forms.CharField(max_length=50, required=False, initial=100)
    mobile_view_sub_banner2_height = forms.CharField(max_length=50, required=False, initial=50)
    is_full_width = forms.BooleanField(initial=False, required=False)

    def __init__(self, *args, **kwargs):
        super(HomePageConfigForm, self).__init__(*args, **kwargs)
        

# widget=DateTimePicker(options={
# 'format': '%Y-%m-%d %H:%M',
# 'language': 'en-us',
# }),

class PageChunkForm(forms.Form):
    title = forms.CharField(max_length=255)
    description = forms.CharField(max_length=255, required=False)
    start = forms.DateTimeField(required=True,initial=datetime.now().strftime('%Y-%m-%d  %H:%M'))
    end = forms.DateTimeField(required=True,initial=datetime.now().strftime('%Y-%m-%d  %H:%M'))
    chunk_type = forms.ChoiceField(required=True)
    time_interval_in_secs = forms.IntegerField(initial=10)
    show_in_app_only = forms.BooleanField(initial=False, required=False)
    vendor = forms.CharField(max_length=255, required=False)
    category = forms.CharField(max_length=255, required=False)
    brand = forms.CharField(max_length=255, required=False)
    vendor_id = forms.CharField(max_length=255, required=False)
    category_id = forms.CharField(max_length=255, required=False)
    brand_id = forms.CharField(max_length=255, required=False)
    # brand_name = forms.CharField(max_length=255, required=False)
    # brand_id = forms.CharField(max_length=50, required=False)
    # category_name = forms.CharField(max_length=255, required=False)
    # category_id = forms.CharField(max_length=50, required=False)
    is_active = forms.BooleanField(initial=True)
    limit_to = forms.CharField(initial=10)
    created_by = forms.ChoiceField(required=True)
    is_bold = forms.BooleanField(initial=True,required=False)
    is_center = forms.BooleanField(initial=True,required=False)
    font_size = forms.IntegerField(initial=16)
    def __init__(self, *args, **kwargs):
        choices_chunk_types = get_chunk_types()
        # vendor = None
        # brand = None
        # category = None
        if 'page_type_slug' in kwargs:
            page_type_slug = kwargs.pop('page_type_slug')
            choices_chunk_types = get_avail_chunk_types(page_type_slug)
        # vendor_choices = []
        # if 'vendor' in kwargs:
        #     vendor = kwargs.pop('vendor')
        #     if vendor:
        #         vendor_choices = Vendor.objects.filter(id=vendor.id)
        # brand_choices = []
        # if 'brand' in kwargs:
        #     brand = kwargs.pop('brand')
        #     if brand:
        #         brand_choices = Brand.objects.filter(id=brand.id)
        # cat_choices = []
        # if 'category' in kwargs:
        #     category = kwargs.pop('category')
        #     if category:
        #         cat_choices = Category.objects.filter(id=category.id)
        #         print(cat_choices)

        super(PageChunkForm, self).__init__(*args, **kwargs)
        self.fields['category'].widget.attrs['readonly'] = True
        self.fields['brand'].widget.attrs['readonly'] = True
        user_choices = User.objects.filter(is_superuser=True)
        self.fields['created_by'] = forms.ModelChoiceField(queryset=user_choices, required=True)
        self.fields['vendor'].widget.attrs['placeholder'] = 'Enter Vendor Name'
        if self.initial:
            if 'created_by' in self.initial:
                created_by = self.initial.get('created_by')
                if created_by:
                    self.fields['created_by'].initial=created_by
            if 'vendor' in self.initial:
                vendor = self.initial.get('vendor')
                if vendor:
                    self.fields['vendor'].widget.attrs['readonly'] = True
                    self.fields['vendor'].initial=vendor
                    self.fields['vendor_id'].initial=vendor.id
            if 'category' in self.initial:
                category = self.initial.get('category')
                if category:
                    self.fields['category'].initial=category
                    self.fields['category_id'].initial=category.id

            if 'brand' in self.initial:
                brand = self.initial.get('brand')
                if brand:
                    self.fields['brand'].initial=brand
                    self.fields['brand_id'].initial=brand.id

        for f in self.fields:
            if type(self.fields[f]) is forms.DateTimeField:
                self.fields[f].widget = forms.DateTimeInput(format='%Y-%m-%d  %H:%M')
                self.fields[f].widget.attrs['class'] = 'datetimepicker'
        
        self.fields['chunk_type'] = forms.ChoiceField(choices=choices_chunk_types, required=True)




class  PageChunkItemForm(forms.Form):
    """docstring for  PageChunkItemForm"""
    item_id = forms.CharField(max_length=50, required=False)
    vendor_product_name = forms.CharField(max_length=255, required=False)
    vendor_product_id = forms.CharField(max_length=50, required=False)
    banner_type = forms.CharField(max_length=255, required=False)
    image = forms.FileField(required=False)
    image_url = forms.CharField(max_length=255, required=False)
    custom_url = forms.CharField(max_length=255, required=False)
    # category = forms.CharField()
    category_name = forms.CharField(max_length=255, required=False)
    category_id = forms.CharField(max_length=50, required=False)
    vendor_name = forms.CharField(max_length=255, required=False)
    vendor_id = forms.CharField(max_length=50, required=False)
    brand_name = forms.CharField(max_length=255, required=False)
    brand_id = forms.CharField(max_length=50, required=False)
    # brand = forms.CharField()
    delete_item = forms.BooleanField(initial=False, required=False)
    def __init__(self, *args, **kwargs):
        super( PageChunkItemForm, self).__init__(*args, **kwargs)
        self.fields['vendor_product_name'].widget.attrs['placeholder'] = 'Enter Vendor Product Name'
        self.fields['vendor_name'].widget.attrs['placeholder'] = 'Enter Vendor Name'
        self.fields['brand_name'].widget.attrs['placeholder'] = 'Enter Brand Name'
        self.fields['category_name'].widget.attrs['placeholder'] = 'Enter Category Name'

        if self.initial and self.initial.get('banner_type') == 'link_to_category_catalog':
            self.fields['vendor_product_name'].widget= forms.HiddenInput()
            self.fields['vendor_name'].widget= forms.HiddenInput()
            self.fields['brand_name'].widget= forms.HiddenInput()
            self.fields['custom_url'].widget= forms.HiddenInput()
            
        if self.initial and self.initial.get('banner_type') == 'link_to_brand_catalog':
            self.fields['vendor_name'].widget= forms.HiddenInput()
            self.fields['vendor_product_name'].widget= forms.HiddenInput()
            self.fields['category_name'].widget= forms.HiddenInput()
            self.fields['custom_url'].widget= forms.HiddenInput()

        if self.initial and self.initial.get('banner_type') == 'link_to_product':
            self.fields['brand_name'].widget= forms.HiddenInput()
            self.fields['category_name'].widget= forms.HiddenInput()
            self.fields['vendor_name'].widget= forms.HiddenInput()
            self.fields['custom_url'].widget= forms.HiddenInput()

        if self.initial and self.initial.get('banner_type') == 'link_to_vendor_catalog':
            self.fields['vendor_product_name'].widget= forms.HiddenInput()
            self.fields['category_name'].widget= forms.HiddenInput()
            self.fields['brand_name'].widget= forms.HiddenInput()
            self.fields['custom_url'].widget= forms.HiddenInput()

        if self.initial and self.initial.get('banner_type') == 'link_to_custom':
            self.fields['vendor_product_name'].widget= forms.HiddenInput()
            self.fields['category_name'].widget= forms.HiddenInput()
            self.fields['brand_name'].widget= forms.HiddenInput()
            self.fields['vendor_name'].widget= forms.HiddenInput()

        self.fields['image_url'].widget.attrs['readonly'] =  True

        self.fields['banner_type'] = forms.ChoiceField(choices=BANNER_TYPES, required=False)

PageChunkItemFormset =forms.formset_factory(form=PageChunkItemForm, extra=1)

# class PageChunkItemFormset(forms.BaseFormSet):
#     def clean(self):
#         print("clean method was called here")
#         for form in self.forms:
#             print(self.cleaned_data)
#             if form.cleaned_data['image']:
#                 image = self.request.FILES['image']
#                 tmp_file = os.path.join(settings.UPLOAD_PATH, image.name)
#                 path = default_storage.save(tmp_file, ContentFile(image.read()))
#                 img_url = os.path.join(settings.MEDIA_URL, path)
#                 form.cleaned_data['image_url'] = img_url
#                 return self.cleaned_data
#         return self.cleaned_data

class RowForm(forms.Form):
    sequence_no =forms.CharField(max_length=20, required=True, initial=0)
    def __init__(self, *args, **kwargs):
        super(RowForm, self).__init__(*args, **kwargs)
        if self.initial and 'sequence_no' in self.initial:
            sequence_no = self.initial['sequence_no']
            sequence_no =forms.CharField(max_length=20, required=True, initial=sequence_no)



class  RowChunkForm(forms.Form):
    """docstring for  RowChunkForm"""
    # page_chunk= forms.ChoiceField(required=True)
    seq_no= forms.CharField(max_length=20, initial=0)
    cols= forms.ChoiceField(choices=CHUNK_LAYOUT_TYPES, required=True)
    height= forms.CharField(max_length=50, required=False)
    mobile_view_height= forms.CharField(max_length=50, required=False,initial='0')
    align= forms.ChoiceField(choices=ALIGNMENT_CHOICES,initial=ALIGNMENT_CHOICES[1], required=False)
    is_full_width = forms.BooleanField(initial=False,required=False)
    def __init__(self, *args, **kwargs):
        super( RowChunkForm, self).__init__(*args, **kwargs)
        self.fields['cols'].label = 'Column'
        self.fields['seq_no'].label = 'Sequence No.'
        self.fields['mobile_view_height'].label = 'Mobile View Height'
        self.fields['height'].label = 'Web View Height'
        self.fields['is_full_width'].label = 'Full Width'
        if self.initial:
            if "seq_no" in self.initial:
                self.fields['seq_no'].initial= self.initial.get('seq_no')
            if "cols" in self.initial:
                self.fields['cols'].initial= self.initial.get('cols')
            if "height" in self.initial:
                self.fields['height'].initial= self.initial.get('height')
            if "mobile_view_height" in self.initial:
                self.fields['mobile_view_height'].initial= self.initial.get('mobile_view_height')
            if "align" in self.initial:
                self.fields['align'].initial= self.initial.get('align')
            if "is_full_width" in self.initial:
                self.fields['is_full_width'].initial= self.initial.get('is_full_width')

        # page_chunk_choices = PageChunk.objects.filter(is_active = True )
        # self.fields['page_chunk'] = forms.ModelChoiceField(queryset=page_chunk_choices, required=False)

class CategoryLandingPageConfigForm(forms.Form):
    category_name = forms.CharField(max_length=255, required=False)
    category_id = forms.CharField(max_length=255, required=False)

    def __init__(self, *args, **kwargs):
        

        super(CategoryLandingPageConfigForm, self).__init__(*args, **kwargs)
        self.fields['category_name'].widget.attrs['placeholder'] = 'Enter Category Title'
        self.fields['category_name'].label = 'Category Title'
        
        if self.initial:
           
            if 'category' in self.initial:
                category = self.initial.get('category')
                if category:
                    self.fields['category_name'].initial=category
                    self.fields['category_id'].initial=category.id


# class CategoryLandingPageConfigForm(forms.ModelForm):
#     def __init__(self, *args, **kwargs):
#         super(CategoryLandingPageConfigForm, self).__init__(
#             *args, **kwargs)  # Call to ModelForm constructor
#         # self.fields['rating'].widget.attrs['style'] = 'width:100px'

#         self.helper = FormHelper()
#         self.helper.form_tag = False
#         self.helper.layout = Layout(
#             Fieldset(
#                  Div('category',css_class="col-md-3"),
#             ),
#         )

#     class Meta:
#         model = CategoryLandingPageConfig
#         fields = ['category',]

class BrandLandingPageConfigForm(forms.Form):
    brand_name = forms.CharField(max_length=255, required=False)
    brand_id = forms.CharField(max_length=255, required=False)

    def __init__(self, *args, **kwargs):
        

        super(BrandLandingPageConfigForm, self).__init__(*args, **kwargs)
        self.fields['brand_name'].widget.attrs['placeholder'] = 'Enter Brand Name'
        self.fields['brand_name'].label = 'Brand Name'
        
        if self.initial:
           
            if 'brand' in self.initial:
                brand = self.initial.get('brand')
                if brand:
                    self.fields['brand_name'].initial=brand
                    self.fields['brand_id'].initial=brand.id


# class BrandLandingPageConfigForm(forms.ModelForm):
#     def __init__(self, *args, **kwargs):
#         super(BrandLandingPageConfigForm, self).__init__(
#             *args, **kwargs)  # Call to ModelForm constructor
#         # self.fields['rating'].widget.attrs['style'] = 'width:100px'

#         self.helper = FormHelper()
#         self.helper.form_tag = False
#         self.helper.layout = Layout(
#             Fieldset(
#                  Div('brand',css_class="col-md-3"),
#             ),
#         )

#     class Meta:
#         model = BrandLandingPageConfig
#         fields = ['brand',]

class VendorLandingPageConfigForm(forms.Form):
    vendor_name = forms.CharField(max_length=255, required=False)
    vendor_id = forms.CharField(max_length=255, required=False)

    def __init__(self, *args, **kwargs):
        

        super(VendorLandingPageConfigForm, self).__init__(*args, **kwargs)
        self.fields['vendor_name'].widget.attrs['placeholder'] = 'Enter Vendor Name'
        self.fields['vendor_name'].label = 'Vendor Name'
        
        if self.initial:
           
            if 'vendor' in self.initial:
                vendor = self.initial.get('vendor')
                if vendor:
                    self.fields['vendor_name'].initial=vendor
                    self.fields['vendor_id'].initial=vendor.id

# class VendorLandingPageConfigForm(forms.ModelForm):
#     def __init__(self, *args, **kwargs):
#         super(VendorLandingPageConfigForm, self).__init__(
#             *args, **kwargs)  # Call to ModelForm constructor
#         # self.fields['rating'].widget.attrs['style'] = 'width:100px'

#         self.helper = FormHelper()
#         self.helper.form_tag = False
#         self.helper.layout = Layout(
#             Fieldset(
#                  Div('vendor',css_class="col-md-3"),
#             ),
#         )

#     class Meta:
#         model = VendorLandingPageConfig
#         fields = ['vendor',]

class VendorCategoryPageConfigForm(forms.Form):
    vendor_name = forms.CharField(max_length=255, required=False)
    vendor_id = forms.CharField(max_length=255, required=False)
    category_name = forms.CharField(max_length=255, required=False)
    category_id = forms.CharField(max_length=255, required=False)

    def __init__(self, *args, **kwargs):
        

        super(VendorCategoryPageConfigForm, self).__init__(*args, **kwargs)
        self.fields['vendor_name'].widget.attrs['placeholder'] = 'Enter Vendor Name'
        self.fields['vendor_name'].label = 'Vendor Name'
        self.fields['category_name'].widget.attrs['placeholder'] = 'Enter Category Title'
        self.fields['category_name'].label = 'Category Title'
        
        if self.initial:
           
            if 'vendor' in self.initial:
                vendor = self.initial.get('vendor')
                if vendor:
                    self.fields['vendor_name'].initial=vendor
                    self.fields['vendor_id'].initial=vendor.id
            if 'category' in self.initial:
                category = self.initial.get('category')
                if category:
                    self.fields['category_name'].initial=category
                    self.fields['category_id'].initial=category.id

# class VendorCategoryPageConfigForm(forms.ModelForm):
#     def __init__(self, *args, **kwargs):
#         super(VendorCategoryPageConfigForm, self).__init__(
#             *args, **kwargs)  # Call to ModelForm constructor
#         # self.fields['rating'].widget.attrs['style'] = 'width:100px'

#         self.helper = FormHelper()
#         self.helper.form_tag = False
#         self.helper.layout = Layout(
#             Fieldset(
#                 Div(
#                  Div('vendor',css_class="col-md-6"),
#                  Div('category',css_class="col-md-6"),
#                  css_class="row")
#             ),
#         )

#     class Meta:
#         model = VendorCategoryPageConfig
#         fields = ['vendor', 'category']

class VendorBrandPageConfigForm(forms.Form):
    vendor_name = forms.CharField(max_length=255, required=False)
    vendor_id = forms.CharField(max_length=255, required=False)
    brand_name = forms.CharField(max_length=255, required=False)
    brand_id = forms.CharField(max_length=255, required=False)

    def __init__(self, *args, **kwargs):
        

        super(VendorBrandPageConfigForm, self).__init__(*args, **kwargs)
        self.fields['vendor_name'].widget.attrs['placeholder'] = 'Enter Vendor Name'
        self.fields['vendor_name'].label = 'Vendor Name'
        self.fields['brand_name'].widget.attrs['placeholder'] = 'Enter Brand Name'
        self.fields['brand_name'].label = 'Brand Name'
        
        
        
           
        if self.initial:
           
            if 'vendor' in self.initial:
                vendor = self.initial.get('vendor')
                if vendor:
                    self.fields['vendor_name'].initial=vendor
                    self.fields['vendor_id'].initial=vendor.id

            if 'brand' in self.initial:
                brand = self.initial.get('brand')
                if brand:
                    self.fields['brand_name'].initial=brand
                    self.fields['brand_id'].initial=brand.id

# class VendorBrandPageConfigForm(forms.ModelForm):
#     def __init__(self, *args, **kwargs):
#         super(VendorBrandPageConfigForm, self).__init__(
#             *args, **kwargs)  # Call to ModelForm constructor
#         # self.fields['rating'].widget.attrs['style'] = 'width:100px'

#         self.helper = FormHelper()
#         self.helper.form_tag = False
#         self.helper.layout = Layout(
#             Fieldset(
#                 Div(
#                  Div('vendor',css_class="col-md-3"),
#                  Div('brand',css_class="col-md-3"),
#                  css_class="row")
#             ),
#         )

#     class Meta:
#         model = VendorBrandPageConfig
#         fields = ['vendor', 'brand']


class SpecLandingPageForm(forms.Form):
    height =forms.CharField(max_length=20, required=True, initial=0)
    mobile_view_height =forms.CharField(max_length=20, required=True, initial=0)
    def __init__(self, *args, **kwargs):
        super(SpecLandingPageForm, self).__init__(*args, **kwargs)
        if self.initial and 'height' in self.initial:
            height = self.initial['height']
            height = self.initial['mobile_view_height']
            height =forms.CharField(max_length=20, required=True, initial=height)
            mobile_view_height =forms.CharField(max_length=20, required=True, initial=height)


class ShoyByVendorForm(forms.Form):

    city= forms.CharField(max_length=255, required=False)
    city_id= forms.CharField(max_length=255, required=False)

    def __init__(self, *args, **kwargs):

        super(ShoyByVendorForm, self).__init__(*args, **kwargs)
        # city = None
        if self.initial and 'city' in self.initial:
            # city=City.objects.get(id=self.initial.get('city'))
            self.fields['city'].initial=self.initial.get('city')
        # city_choices = City.objects.all().select_related('state')
        self.fields['city'].widget.attrs['placeholder'] = 'Enter City...'
        # self.fields['city'] = forms.ModelChoiceField(queryset=city_choices, required=False)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.form_style='inline'




class GmcProductForm(forms.Form):
    price_range_start = forms.DecimalField(max_digits=9, decimal_places=2, required=False)
    price_range_end = forms.DecimalField(max_digits=9, decimal_places=2, required=False)
    publish = forms.BooleanField(initial=False, required=False)
   
    def __init__(self, *args, **kwargs):
        super(GmcProductForm, self).__init__(*args, **kwargs)
       
        self.fields['price_range_start'].widget.attrs['placeholder'] = 'Start Range '
        self.fields['price_range_end'].widget.attrs['placeholder'] = 'End Range'
        self.fields['price_range_start'].label = 'Price Start Range'
        self.fields['price_range_end'].label = 'Price End Range'
        
    def clean(self):
        if self.cleaned_data['price_range_start'] and not self.cleaned_data['price_range_end'] :
            raise forms.ValidationError('Please provide the Price End Range')
        if self.cleaned_data['price_range_end'] and not self.cleaned_data['price_range_start'] :
            raise forms.ValidationError('Please provide the Price Start Range')
       
    




class GmcCustomlabelForm(forms.ModelForm):
   
    price_range_start = forms.DecimalField(max_digits=9, decimal_places=2, required=False)
    price_range_end = forms.DecimalField(max_digits=9, decimal_places=2, required=False)
    
    
    def __init__(self, *args, **kwargs):
        super(GmcCustomlabelForm, self).__init__(
            *args, **kwargs)  
        self.fields['cust_lbl0'].label = 'Custom Label 0'
        self.fields['cust_lbl1'].label = 'Custom Label 1'
        self.fields['cust_lbl2'].label = 'Custom Label 2'
        self.fields['cust_lbl3'].label = 'Custom Label 3'
        self.fields['cust_lbl4'].label = 'Custom Label 3'
        self.fields['cust_lbl0_from_fld'].label = 'Custom Label 0 From Field'
        self.fields['cust_lbl1_from_fld'].label = 'Custom Label 1 From Field'
        self.fields['cust_lbl2_from_fld'].label = 'Custom Label 2 From Field'
        self.fields['cust_lbl3_from_fld'].label = 'Custom Label 3 From Field'
        self.fields['cust_lbl4_from_fld'].label = 'Custom Label 4 From Field'
        self.fields['price_range_start'].label = 'Price Start Range'
        self.fields['price_range_end'].label = 'Price End Range'
        
            # Call to ModelForm constructor
        # self.fields['rating'].widget.attrs['style'] = 'width:100px'

        # self.helper = FormHelper()
        # self.helper.form_tag = False
        

    class Meta:
        model = GmcProduct
        # exclude = ('offer_id',)
        # exclude = ('offer_id',)
        fields = ('vendor_product','publish','offer_id','cust_lbl0',
'cust_lbl1',
'cust_lbl2',
'cust_lbl3',
'cust_lbl4',
'cust_lbl0_from_fld',
'cust_lbl1_from_fld',
'cust_lbl2_from_fld',
'cust_lbl3_from_fld',
'cust_lbl4_from_fld',)

    def clean(self):
        if self.cleaned_data['cust_lbl0'] and self.cleaned_data['cust_lbl0_from_fld'] :
            raise forms.ValidationError('Please provide any one of the Value for custom labels')
       
        if self.cleaned_data['cust_lbl1'] and self.cleaned_data['cust_lbl1_from_fld'] :
            raise forms.ValidationError('Please provide any one of the Value for custom labels')

        if self.cleaned_data['cust_lbl2'] and self.cleaned_data['cust_lbl2_from_fld'] :
            raise forms.ValidationError('Please provide any one of the Value for custom labels')
        
        if self.cleaned_data['cust_lbl3'] and self.cleaned_data['cust_lbl3_from_fld'] :
            raise forms.ValidationError('Please provide any one of the Value for custom labels')

        if self.cleaned_data['cust_lbl4'] and self.cleaned_data['cust_lbl4_from_fld'] :
            raise forms.ValidationError('Please provide any one of the Value for custom labels')

        if self.cleaned_data['price_range_start'] and not self.cleaned_data['price_range_end'] :
            raise forms.ValidationError('Please provide the Price End Range')
        if self.cleaned_data['price_range_end'] and not self.cleaned_data['price_range_start'] :
            raise forms.ValidationError('Please provide the Price Start Range')
       


class PackageAdminForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super(PackageAdminForm, self).__init__(*args, **kwargs)
        self.fields['prod_ids'] = AutoCompleteSelectMultipleField('brand_products', required=True, help_text="")
        self.fields['prod_ids'].label = 'Products'
        self.fields['title'].label = 'Package Name'
        self.fields['avail_frequencies'].label = 'Available Frequencies'
        self.fields['avail_weekdays'].label = 'Available Weekdays'
        self.fields['is_active'].label = 'Active ?'
        self.fields['cancel_del_before'].label = 'Cancel Days'
        self.fields['description'].widget =  forms.Textarea(attrs={'rows':1})
        obj = kwargs.get('instance')
        if obj:
            initial = [int(i) for i in obj.prod_ids.split(',')]
            self.initial['prod_ids'] = initial

        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Div(
                Div('title', css_class="col-md-6"),
                Div('description', css_class="col-md-6"),
                css_class='row'
            ),
            # Div(
            #     css_class='row'
            # ),
            Div(
                Div('discount_percent', css_class="col-md-6"),
                Div('is_active', css_class="mt-5 col-md-6"),
                css_class='row'
            ),
            Div(
                Div('avail_frequencies', css_class="col-md-6"),
                Div('avail_weekdays', css_class="col-md-6"),
                css_class='row'
            ),

             Div(
                Div('image', css_class="col-md-6"),
                Div('cancel_del_before', css_class="col-md-6"),
                css_class='row'
            ),


            Div(
                Div('prod_ids', css_class="col-md-8"),
                
                css_class='row'
            ),
        )
    class Meta:
        model = Package
        fields = ('title','description', 'prod_ids','discount_percent','is_active','avail_frequencies','avail_weekdays', 'cancel_del_before','image')

    def clean_prod_ids(self):
        return ','.join(self.cleaned_data.get('prod_ids'))