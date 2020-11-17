from django import forms
from django.utils.encoding import force_text
from django.utils.text import slugify
from crispy_forms.helper import FormHelper
from django.forms.models import inlineformset_factory
from crispy_forms.layout import Layout,Field, Fieldset, ButtonHolder, Submit,Button, Div
from catalog.models import Category, Taxclass, AttributeOption, HsnCode, Product, Brand,  ProductAttribute, ProductVariationAttribute, ProductCategories, IntraStateTax, InterStateTax, VendorShippingChargesGroup, ShippingChargesSlab,ZipCode
from checkout.models import DelApi, DelType, DelZone, DelSlot, DelChoice, DelApiParam, DelZonePostcode, ServiceCode, ConsignStatus,SvcCodeDelZoneMap,SvcCodeDelSlotMap,DelChoiceSvcCodeMap,VendorSvcCodeChrg,VendorDelApi,VendorDelApiParam,DelApiKeyName
from django.contrib.auth.models import User
from accounts.models import UserProfile


class CategoryForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super(CategoryForm, self).__init__(*args, **kwargs)
        self.fields['name'].required = True
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
            Div(
                Div(Field('name'), css_class="col-md-6"),
                css_class='row'
            ),  
            Div(
                Div(Field('description'), css_class="col-md-6"),
                css_class='row'
            ), 
            Div(
                Div(Field('is_active'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('meta_keywords'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('meta_description'), css_class="col-md-6"),
                css_class='row'
            ),

            Div(
                Div(Field('commission_percent'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('show_in_main_menu'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('menu_order'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('show_in_faceted_nav'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('parent'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('image'), css_class="col-md-6"),
                css_class='row'
            ),
          
        )

 
    class Meta:
        model = Category
        fields =(
        'name',
        'description',
        'is_active',
        'meta_keywords',
        'meta_description',
        'commission_percent',
        'show_in_main_menu',
        'menu_order',
        'show_in_faceted_nav',
        'parent',
        'image',)


    def clean(self):
        name =self.cleaned_data.get('name')
        vendor =self.cleaned_data.get('vendor')
        slug = slugify(name)
        
            # raise forms.ValidationError(' purchase_price fields is required')
        if vendor:
            ven_category_qs = models.Category.objects.filter(vendor=vendor)
            cat_ven_slug_list=[]
            for cat in ven_category_qs:
                cat_ven_slug_list.append(cat.slug)
            if slug in cat_ven_slug_list:
                raise forms.ValidationError('Category Already Exist')
        
        return self.cleaned_data


class TaxclassForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super(TaxclassForm, self).__init__(*args, **kwargs)
        self.fields['title'].required = True
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
           Div(
                Div(Field('title'), css_class="col-md-6"),

                css_class='row'
            ), 
             Div(
                Div(Field('description'), css_class="col-md-6"),
                css_class='row'
            ), 
            Div(
                Div(Field('tax_percent'), css_class="col-md-6"),
                css_class='row'
            ),        
        )

    class Meta:
        model = Taxclass
        fields =('title',
        'description',
        'tax_percent',
        )




class AttributeoptionForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super(AttributeoptionForm, self).__init__(*args, **kwargs)
        self.fields['title'].required = True
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
            Div(
                Div(Field('title'), css_class="col-md-6"),

                css_class='row'
            ), 
             Div(
                Div(Field('description'), css_class="col-md-6"),
                css_class='row'
            ), 
            Div(
                Div(Field('show_in_right_nav'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(

                Div(Field('show_in_filter'), css_class="col-md-6"),
                css_class='row'
            ),
         
        )


    class Meta:
        model = AttributeOption
        fields =('title',
        'description',
        'show_in_right_nav',
        'show_in_filter',
        )





class BrandForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super(BrandForm, self).__init__(*args, **kwargs)
        self.fields['title'].required = True
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
            Div(
                Div(Field('title'), css_class="col-md-6"),

                css_class='row'
            ), 
             Div(
                Div(Field('description'), css_class="col-md-6"),
                css_class='row'
            ), 
            Div(
                Div(Field('categories'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(

                Div(Field('image'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('is_top_brand'), css_class="col-md-6"),
                css_class='row'
            ),
        )

    class Meta:
        model = Brand
        fields =('title',
        'description',
        'categories',
        'image',
        'is_top_brand',
        )

class HsnCodeForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super(HsnCodeForm, self).__init__(*args, **kwargs)
        self.fields['title'].required = True
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
             Div(
                Div(Field('title'), css_class="col-md-6"),
                css_class='row'
            ), 
            Div(
                Div(Field('description'), css_class="col-md-6"),

                css_class='row'
            ), 
            Div(
                Div(Field('chapter'), css_class="col-md-3"),
                css_class='row'
            ),
        )

    class Meta:
        model = HsnCode
        fields =('title',
        'description',
        'chapter',
       
        )


class ProductFilterForm(forms.Form):

    def __init__(self, *args, **kwargs):
        super(ProductFilterForm, self).__init__(*args, **kwargs)

        self.fields['title'].label = 'Product Name'
        

        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = False
        self.helper.layout = Layout(
            Div(
                Div('title', css_class="col-md-4"),
                css_class="row")
        )


class ProductForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super(ProductForm, self).__init__(*args, **kwargs)
        self.fields['title'].required = True
        self.helper = FormHelper()
        self.fields['prod_id'].label = 'Product ID*'
        self.fields['prod_id'].widget.attrs['placeholder'] = 'Enter Unique Product ID..'
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
           Div(
                Div(Field('title'), css_class="col-md-6"),
                css_class='row'
            ),  
            Div(
                Div(Field('description'), css_class="col-md-6"),
                css_class='row'
            ), 
            Div(
                Div(Field('bar_code'), css_class="col-md-6"),
                css_class='row'
            ), 
            Div(
                Div(Field('manufacturer'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('brand_info'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('sku'), css_class="col-md-6"),
                css_class='row'
            ),

            Div(
                Div(Field('is_active'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('is_bestseller'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('is_featured'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('quantity'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('detail_description'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('meta_keywords'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('meta_description'), css_class="col-md-6"),
                css_class='row'
            ),
            Div(
                Div(Field('image'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('image2'), css_class="col-md-6"),
                css_class='row'
            ), 

              Div(
                Div(Field('image3'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('image4'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('image_caption'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('weight_in_grams'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('technical_sheet_filepath'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('brochure_url'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('directions_for_use_url'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('stock_alert_threshold_qty'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('is_base_product'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('cod_not_applicable'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('is_a_product_variant'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('base_product'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('hsn_code'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('reward_points'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('prod_id'), css_class="col-md-6"),
                css_class='row'
            ),
              Div(
                Div(Field('brand_abrv'), css_class="col-md-6"),
                css_class='row'
            ),
        )

    class Meta:
        model = Product
        fields =('title',
        'description',
    'manufacturer',
    'bar_code',
    'brand_info',
    'sku',
    'is_active',
    'is_bestseller',
    'is_featured',
    'quantity',
    'detail_description',
    'meta_keywords',
    'meta_description',
    'image',
    'image2',
    'image3',
    'image4',
    'image_caption',
    'weight_in_grams',
    'tax_class',
    # 'intra_state_taxes',
    # 'inter_state_taxes',
    'technical_sheet_filepath',
    'brochure_url',
    'directions_for_use_url',
    'stock_alert_threshold_qty',
    'is_base_product',
    'cod_not_applicable',
    'is_a_product_variant',
    'base_product',
    'hsn_code',
    'reward_points',
    'prod_id',
    'brand_abrv',
    )

    def clean(self):
        is_base_product = self.cleaned_data.get("is_base_product")
        is_a_product_variant = self.cleaned_data.get("is_a_product_variant")
        base_product = self.cleaned_data.get("base_product")
        prod_id = self.cleaned_data.get("prod_id")
        if not prod_id:
            self.add_error('prod_id', 'This field Cannot Blank !')
            raise forms.ValidationError(
                "Please fill all the mandatory fields !" )
        if self.instance and self.instance.pk:
            products_exists = Product.objects.filter(prod_id=prod_id).exclude(pk=self.instance.pk)
        else:
            products_exists = Product.objects.filter(prod_id=prod_id)
        if products_exists:
            self.add_error('prod_id', 'Product with this product id already exists !')
            raise forms.ValidationError(
                "Product with this product id already exists !" )

        # import pdb; pdb.set_trace()
        if is_base_product == True and is_a_product_variant==True:
            raise forms.ValidationError(
                "A Product cannot be a base product and a variant product at the same time !" )

        if is_a_product_variant == True and not base_product:
            raise forms.ValidationError(
                "Please select a base product !" )

        if is_base_product == True and base_product:
            raise forms.ValidationError(
                "Please de select base product. A base product cannot have a base product !" )
        # return self.cleaned_data

        
        return self.cleaned_data


 
class ProductAttributeForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(ProductAttributeForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_show_labels = False 
 
    class Meta:
        model = ProductAttribute
        fields = ('attribute','value')
     
 
class ProductVariationAttributeForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(ProductVariationAttributeForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_show_labels = False 
 
    class Meta:
        model = ProductVariationAttribute
        fields = ('attribute',)
     
 
class ProductCategoriesForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(ProductCategoriesForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_show_labels = False 
 
    class Meta:
        model = ProductCategories
        fields = ('category',)
     
 
class IntraStateTaxForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(IntraStateTaxForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_show_labels = False 
 
    class Meta:
        model = IntraStateTax
        fields = ('tax_class',)
     
 
class InterStateTaxForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(InterStateTaxForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_show_labels = False 
 
    class Meta:
        model = InterStateTax
        fields = ('tax_class',)


class SuperVendorShippingChargesGroupForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(SuperVendorShippingChargesGroupForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_show_labels = False 

    def clean(self):
        charges_apply_type =self.cleaned_data.get('charges_apply_type')
        vendor =self.cleaned_data.get('vendor')
        if charges_apply_type and vendor:
            venshp = VendorShippingChargesGroup.objects.filter(vendor=vendor,charges_apply_type=charges_apply_type)
            if venshp:
                raise forms.ValidationError('Store Shipping Charges Group Already Exist')
        return self.cleaned_data
 
    class Meta:
        model = VendorShippingChargesGroup
        fields = ('charges_apply_type','vendor','is_active')
            

class ShippingChargesSlabForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(ShippingChargesSlabForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_show_labels = False 
 
    class Meta:
        model = ShippingChargesSlab
        fields = ('shipping_charge_type','from_grams','to_grams','from_price','to_price','amount')

from django.conf import settings


class ZipCodeForm(forms.ModelForm):
    
    class Meta:
        model = ZipCode
        fields = ('zipcode',
            'delivery_within_days',
            'serviceable',
            'cash_on_delivery',
            'prepaid',
            'city_name',
            'city',
            'district',
            'state',
            'country',
            )

class DelTypForm(forms.ModelForm):

    def __init__(self, *args,**kwargs):
        super(DelTypForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
              Div(
                Div(Field('title'), css_class="col-md-6"),
                Div(Field('description'), css_class="col-md-6"),
                css_class='row'
            ),
              
              Div(
                Div(Field('code'), css_class="col-md-6"),
                Div(Field('del_api_enum'), css_class="col-md-6"),
                css_class='row'
            ),
             
        )



    class Meta:
        model= DelType
        fields = ( 'title','description', 'code', 'del_api_enum')


    def clean(self):
        title =self.cleaned_data.get('title')
        del_api_enum =self.cleaned_data.get('del_api_enum')
        msg = '%s Already Exist For %s' % (title, del_api_enum)
        if title:
            if self.instance.pk:
                try:
                    consign = DelType.objects.exclude(id=self.instance.pk).get(title=title,del_api_enum=del_api_enum)
                    if consign:
                        raise forms.ValidationError(msg)
                except DelType.MultipleObjectsReturned:
                    raise forms.ValidationError(msg)
                except DelType.DoesNotExist:
                    pass
            else:
                consign = DelType.objects.filter(title=title, del_api_enum=del_api_enum)
                if consign:
                    raise forms.ValidationError(msg)

        return self.cleaned_data





class DelSlotForm(forms.ModelForm):

    def __init__(self, *args,**kwargs):
        super(DelSlotForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
              Div(
                Div(Field('title'), css_class="col-md-6"),
                Div(Field('description'), css_class="col-md-6"),
                css_class='row'
            ),              
              Div(
                Div(Field('code'), css_class="col-md-6"),
                Div(Field('from_time'), css_class="col-md-6"),
                css_class='row'
            ),              Div(
                Div(Field('till_time'), css_class="col-md-6"),
                Div(Field('is_weekday'), css_class="col-md-6"),
                css_class='row'
            ),              Div(
                Div(Field('is_sat'), css_class="col-md-6"),
                Div(Field('is_sunday'), css_class="col-md-6"),
                css_class='row'
            ),              Div(
                Div(Field('max_num_dels'), css_class="col-md-6"),
                Div(Field('del_api_enum'), css_class="col-md-6"),
                css_class='row'
            ),
             
        )

    class Meta:
        model= DelSlot
        fields = ( 'title','description','code','from_time','till_time','is_weekday','is_sat','is_sunday','max_num_dels','del_api_enum')

    def clean(self):
        title =self.cleaned_data.get('title')
        del_api_enum =self.cleaned_data.get('del_api_enum')
        msg = '%s Already Exist For %s' % (title, del_api_enum)
        if title:
            if self.instance.pk:
                try:
                    consign = DelSlot.objects.exclude(id=self.instance.pk).get(title=title,del_api_enum=del_api_enum)
                    if consign:
                        raise forms.ValidationError(msg)
                except DelSlot.MultipleObjectsReturned:
                    raise forms.ValidationError(msg)
                except DelSlot.DoesNotExist:
                    pass
            else:
                consign = DelSlot.objects.filter(title=title, del_api_enum=del_api_enum)
                if consign:
                    raise forms.ValidationError(msg)

        return self.cleaned_data






class DelChoiceForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(DelChoiceForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
              Div(
                Div(Field('title'), css_class="col-md-6"),
                Div(Field('description'), css_class="col-md-6"),
                css_class='row'
            ),              
              Div(
                Div(Field('code'), css_class="col-md-6"),
                Div(Field('del_api_enum'), css_class="col-md-6"),
                css_class='row'
            ),   
        )
    class Meta:
            model = DelChoice
            fields = ('title', 'description', 'code', 'del_api_enum')

    def clean(self):
        title =self.cleaned_data.get('title')
        del_api_enum =self.cleaned_data.get('del_api_enum')
        msg = '%s Already Exist For %s' % (title, del_api_enum)
        if title:
            if self.instance.pk:
                try:
                    consign = DelChoice.objects.exclude(id=self.instance.pk).get(title=title,del_api_enum=del_api_enum)
                    if consign:
                        raise forms.ValidationError(msg)
                except DelChoice.MultipleObjectsReturned:
                    raise forms.ValidationError(msg)
                except DelChoice.DoesNotExist:
                    pass
            else:
                consign = DelChoice.objects.filter(title=title, del_api_enum=del_api_enum)
                if consign:
                    raise forms.ValidationError(msg)

        return self.cleaned_data





class DelApiForm(forms.ModelForm):

    def __init__(self, *args,**kwargs):
        super(DelApiForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
              Div(
                Div(Field('title'), css_class="col-md-6"),
                Div(Field('description'), css_class="col-md-6"),
                css_class='row'
            ),
              
              Div(
                Div(Field('is_active'), css_class="col-md-6"),
                Div(Field('del_api_enum'), css_class="col-md-6"),
                css_class='row'
            ),
             
        )

    class Meta:
        model= DelApi
        fields = ( 'title','description', 'is_active', 'del_api_enum')


    def clean(self):
        title =self.cleaned_data.get('title')
        del_api_enum =self.cleaned_data.get('del_api_enum')
        msg = '%s Already Exist For %s' % (title, del_api_enum)
        if title:
            if self.instance.pk:
                try:
                    consign = DelApi.objects.exclude(id=self.instance.pk).get(title=title,del_api_enum=del_api_enum)
                    if consign:
                        raise forms.ValidationError(msg)
                except DelApi.MultipleObjectsReturned:
                    raise forms.ValidationError(msg)
                except DelApi.DoesNotExist:
                    pass
            else:
                consign = DelApi.objects.filter(title=title, del_api_enum=del_api_enum)
                if consign:
                    raise forms.ValidationError(msg)

        return self.cleaned_data


# class DelApiParamForm(forms.ModelForm):
#     def __init__(self, *args, **kwargs):
#         super(DelApiParamForm, self).__init__(*args, **kwargs)
#         self.helper = FormHelper()
#         self.helper.form_show_labels = False 
#         self.helper.form_tag = False
#         self.helper.disable_csrf = True
#         self.helper.layout = Layout(
#             Div(
#                 Div('key', css_class="col-md-6"),
#                 Div('value', css_class="col-md-6"),     
#                 css_class='row'
#             ),
#         ) 
 
#     class Meta:
#         model = DelApiParam
#         fields = ('del_api', 'key','value')
class DelApiParamForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(DelApiParamForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_show_labels = False 
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
            Div(
                Div('key', css_class="col-md-6"),
                Div('val', css_class="col-md-6"),

                css_class='row'
            ),
        ) 
 
    class Meta:
        model = DelApiParam
        fields = ('key','val')




class DelZoneForm(forms.ModelForm):

    def __init__(self, *args,**kwargs):
        super(DelZoneForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
              Div(
                Div(Field('title'), css_class="col-md-6"),
                Div(Field('description'), css_class="col-md-6"),
                css_class='row'
            ),
             
        )



    class Meta:
        model= DelZone
        fields = ( 'title','description')


    def clean(self):
        title = self.cleaned_data.get("title")
        if title:
            na = DelZone.objects.filter(title=title)
            if na:
                raise forms.ValidationError('%s Already Exist' % (title))
        return self.cleaned_data



class DelZonePostcodeForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(DelZonePostcodeForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_show_labels = False 
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.fields['postcode'].required  = False
        self.helper.layout = Layout(
            Div(
                Div('postcode', css_class="col-md-6"),
            ),
        ) 
 
    class Meta:
        model = DelZonePostcode
        fields = ("postcode",)



class ConsignStatusForm(forms.ModelForm):

    def __init__(self,*args, **kwargs):
        super(ConsignStatusForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.layout = Layout(
            Div(
                Div(Field('title'), css_class='col-md-6'),
                Div(Field('description'), css_class='col-md-6'),
                css_class = 'row'
            ),
            Div(
                Div(Field('code'), css_class='col-md-6'),
                Div(Field('del_api_enum'), css_class='col-md-6'),
                css_class = 'row'

                ),
            Div(
                Div(Field('disp_ord'), css_class='col-md-6'),
                Div(Field('milestone_type'), css_class='col-md-6'),
                css_class = 'row'

                ),

            )      
    class Meta:
        model = ConsignStatus
        fields = ('title', 'description', 'code', 'del_api_enum', 'disp_ord', 'milestone_type')


    def clean(self):
        title =self.cleaned_data.get('title')
        del_api_enum =self.cleaned_data.get('del_api_enum')
        msg = '%s Already Exist For %s' % (title, del_api_enum)
        if title:
            if self.instance.pk:
                try:
                    consign = ConsignStatus.objects.exclude(id=self.instance.pk).get(title=title,del_api_enum=del_api_enum)
                    if consign:
                        raise forms.ValidationError(msg)
                except ConsignStatus.MultipleObjectsReturned:
                    raise forms.ValidationError(msg)
                except ConsignStatus.DoesNotExist:
                    pass
            else:
                consign = ConsignStatus.objects.filter(title=title, del_api_enum=del_api_enum)
                if consign:
                    raise forms.ValidationError(msg)

        return self.cleaned_data


class ServiceCodeForm(forms.ModelForm):

    def __init__(self, *args,**kwargs):
        super(ServiceCodeForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        # self.helper.layout = Layout(
        #       Div(
        #         Div(Field('title'), css_class="col-md-6"),
        #         Div(Field('description'), css_class="col-md-6"),
        #         css_class='row'
        #     ),              
        #       Div(
        #         Div(Field('chrgs'), css_class="col-md-6"),
        #         Div(Field('max_wt_in_grams'), css_class="col-md-6"),
        #         css_class='row'
        #     ),              Div(
        #         Div(Field('add_chrgs_per_kg'), css_class="col-md-6"),
        #         Div(Field('code'), css_class="col-md-6"),
        #         css_class='row'
        #     ),              Div(
        #         Div(Field('override_max_wt'), css_class="col-md-6"),
        #         Div(Field('chrg_type'), css_class="col-md-6"),
        #         css_class='row'
        #     ),              Div(
        #         Div(Field('del_api_enum'), css_class="col-md-6"),
        #         Div(Field('disp_ord'), css_class="col-md-6"),
        #         css_class='row'
        #     ),          Div(       
        #         Div(Field('is_weekday'), css_class="col-md-6"),
        #         Div(Field('is_sat'), css_class="col-md-6"),
        #         css_class='row'
        #     ), Div(
        #         Div(Field('is_sunday'), css_class="col-md-6"),
        #         Div(Field('is_priority_svc'), css_class="col-md-6"),
        #         css_class='row'
        #     )
        #     )

    class Meta:
        model= ServiceCode
        fields = ( 'title','description','chrgs','max_wt_in_grams','add_chrgs_per_kg','code','override_max_wt','chrg_type','del_api_enum','disp_ord','is_weekday','is_sat','is_sunday','is_priority_svc')

    def clean(self):
        title =self.cleaned_data.get('title')
        del_api_enum =self.cleaned_data.get('del_api_enum')
        msg = '%s Already Exist For %s' % (title, del_api_enum)
        if title:
            if self.instance.pk:
                try:
                    consign = ServiceCode.objects.exclude(id=self.instance.pk).get(title=title,del_api_enum=del_api_enum)
                    if consign:
                        raise forms.ValidationError(msg)
                except ServiceCode.MultipleObjectsReturned:
                    raise forms.ValidationError(msg)
                except ServiceCode.DoesNotExist:
                    pass
            else:
                consign = ServiceCode.objects.filter(title=title, del_api_enum=del_api_enum)
                if consign:
                    raise forms.ValidationError(msg)

        return self.cleaned_data






    

class DelChoiceSvcCodeMapForm(forms.ModelForm):

    def __init__(self,*args, **kwargs):
        super(DelChoiceSvcCodeMapForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.form_show_labels = False 
        
        self.helper.layout = Layout(
            Div(
                Div(Field('del_choice'), css_class='col-md-6'),
                Div(Field('code'), css_class='col-md-6'),
                css_class = 'row'
            ),
        )      
    class Meta:
        model = DelChoiceSvcCodeMap
        fields = ('del_choice', 'code')


class SvcCodeDelZoneMapForm(forms.ModelForm):

    def __init__(self,*args, **kwargs):
        super(SvcCodeDelZoneMapForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.form_show_labels = False 

        self.helper.layout = Layout(
            Div(
                Div(Field('del_zone'), css_class='col-md-6'),
                css_class = 'row'
            ),
        )      
    class Meta:
        model = SvcCodeDelZoneMap
        fields = ('del_zone',)



class SvcCodeDelSlotMapForm(forms.ModelForm):

    def __init__(self,*args, **kwargs):
        super(SvcCodeDelSlotMapForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.form_show_labels = False 

        self.helper.layout = Layout(
            Div(
                Div(Field('del_slot'), css_class='col-md-6'),
                css_class = 'row'
            ),
        )      
    class Meta:
        model = SvcCodeDelSlotMap
        fields = ('del_slot',)


class VendorSvcCodeChrgForm(forms.ModelForm):

    def __init__(self,*args, **kwargs):
        # self.vendor_slug = kwargs.pop('vendor_slug')
        # self.instance = kwargs.pop('instance')
        super(VendorSvcCodeChrgForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.form_show_labels = True 

        self.helper.layout = Layout(
            Div(
                # Div(Field('vendor'), css_class='col-md-6'),
                Div(Field('svc_code'), css_class='col-md-6'),
                Div(Field('chrgs'), css_class='col-md-6'),
                css_class = 'row'
            ),
            Div(
                Div(Field('add_chrgs_per_kg'), css_class='col-md-6'),
                css_class = 'row'
            ),
        )      
    class Meta:
        model = VendorSvcCodeChrg
        fields = ('svc_code','chrgs','add_chrgs_per_kg')


class VendorDelApiForm(forms.ModelForm):

    def __init__(self,*args, **kwargs):
        super(VendorDelApiForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.form_show_labels = True 

        self.helper.layout = Layout(
            Div(
                Div(Field('is_active'), css_class='col-md-6'),
                Div(Field('del_api_enum'), css_class='col-md-6'),
                css_class = 'row'
            ),
        )      
    class Meta:
        model = VendorDelApi
        fields = ('is_active','del_api_enum')


class VendorDelApiParamForm(forms.ModelForm):

    def __init__(self,*args, **kwargs):
        super(VendorDelApiParamForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.form_show_labels = False 

        self.helper.layout = Layout(
            Div(
                Div(Field('key'), css_class='col-md-6'),
                Div(Field('val'), css_class='col-md-6'),
                css_class = 'row'
            ),
        )      
    class Meta:
        model = VendorDelApiParam
        fields = ('key','val')



class DelApiKeyNameForm(forms.ModelForm):

    def __init__(self,*args, **kwargs):
        super(DelApiKeyNameForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.form_show_labels = True 

        self.helper.layout = Layout(
            Div(
                Div(Field('del_api_enum'), css_class='col-md-6'),
                Div(Field('name'), css_class='col-md-6'),
                css_class = 'row'
            ),
        )      
    class Meta:
        model = DelApiKeyName
        fields = ('del_api_enum','name')


    def clean(self):
        name =self.cleaned_data.get('name')
        del_api_enum =self.cleaned_data.get('del_api_enum')
        msg = '%s Already Exist For %s' % (name, del_api_enum)
        if name:
            if self.instance.pk:
                try:
                    consign = DelApiKeyName.objects.exclude(id=self.instance.pk).get(name=name,del_api_enum=del_api_enum)
                    if consign:
                        raise forms.ValidationError(msg)
                except DelApiKeyName.MultipleObjectsReturned:
                    raise forms.ValidationError(msg)
                except DelApiKeyName.DoesNotExist:
                    pass
            else:
                consign = DelApiKeyName.objects.filter(name=name, del_api_enum=del_api_enum)
                if consign:
                    raise forms.ValidationError(msg)

        return self.cleaned_data




class UserCreateForm2(forms.Form):
    username = forms.CharField(max_length=30)
    email = forms.EmailField(max_length=50, required=False)
    # is_active = forms.BooleanField()
    password = forms.CharField(widget=forms.PasswordInput())
    password_confirmation = forms.CharField(widget=forms.PasswordInput())
    phone = forms.CharField(max_length=15)

    def __init__(self,*args, **kwargs):
        super(UserCreateForm2, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.disable_csrf = True
        self.helper.form_show_labels = True 

        self.helper.layout = Layout(
            Div(
                Div(Field('username'), css_class='col-md-6'),
                Div(Field('phone'), css_class='col-md-6'),
                css_class = 'row'
            ),
            Div(
                Div(Field('password'), css_class='col-md-6'),
                Div(Field('password_confirmation'), css_class='col-md-6'),
                css_class = 'row'
            ),
            Div(
                Div(Field('email'), css_class='col-md-6'),
                css_class = 'row'
            ),
        )      

    def clean_useremail(self):
        email = self.cleaned_data['email']
        if not self.cleaned_data['email'] :
            pass
        else:

            try:
                User._default_manager.get(email=email)
                raise forms.ValidationError('There is already a user registered with this emailid !')

            except User.MultipleObjectsReturned:
                raise forms.ValidationError('There is already a user registered with this emailid !')

            except User.DoesNotExist:
                pass
            # return email

        return self.cleaned_data['email']

    def clean_phone(self):
        phone = self.cleaned_data['phone']
        if phone:
            vali = UserProfile.objects.filter(phone=phone)
            if vali:
                raise forms.ValidationError('There is already registered with phone number')
        return self.cleaned_data['phone']


    def clean_password(self):
        if self.data['password'] != self.data['password_confirmation']:
            raise forms.ValidationError('Passwords are not same')
        return self.data['password']

    def clean(self, *args, **kwargs):
        
        # self.clean_pincode()
        self.clean_password()
        return super(UserCreateForm2, self).clean(*args, **kwargs)
