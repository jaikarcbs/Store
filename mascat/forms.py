from django import forms
from django.utils.encoding import force_text
from django.utils.text import slugify
from crispy_forms.helper import FormHelper
from django.forms.models import inlineformset_factory
from crispy_forms.layout import Layout,Field, Fieldset, ButtonHolder, Submit,Button, Div
from . import models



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
        model = models.Category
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
        title =self.cleaned_data.get('name')
        # slug_str = "%s %s " % (title)
        slug = slugify(force_text(title))
        msg = 'Category {0} Already Exist'.format(title)
        if self.instance.pk:
            try:
                prod = models.Category.objects.exclude(id=self.instance.pk).get(slug=slug)
                raise forms.ValidationError(msg)
            except models.Category.MultipleObjectsReturned:
                    raise forms.ValidationError(msg)
            except models.Category.DoesNotExist:
                pass

        else:

            try:
                prod = models.Category.objects.get(slug=slug)
                raise forms.ValidationError(msg)
            except models.Category.MultipleObjectsReturned:
                raise forms.ValidationError(msg)
            except models.Category.DoesNotExist:
                pass
            
                
        return self.cleaned_data



    # def clean(self):
    #     name =self.cleaned_data.get('name')
    #     vendor =self.cleaned_data.get('vendor')
    #     slug = slugify(name)
        
    #         # raise forms.ValidationError(' purchase_price fields is required')
    #     if vendor:
    #         ven_category_qs = models.Category.objects.filter(vendor=vendor)
    #         cat_ven_slug_list=[]
    #         for cat in ven_category_qs:
    #             cat_ven_slug_list.append(cat.slug)
    #         if slug in cat_ven_slug_list:
    #             raise forms.ValidationError('Category Already Exist')
        
    #     return self.cleaned_data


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
        model = models.Taxclass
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
        model = models.AttributeOption
        fields =('title',
        'description',
        'show_in_right_nav',
        'show_in_filter',
        )

    def clean(self):
        title =self.cleaned_data.get('title')
        # slug_str = "%s %s " % (title)
        slug = slugify(force_text(title))
        msg = 'AttributeOption {0} Already Exist'.format(title)
        if self.instance.pk:
            try:
                prod = models.AttributeOption.objects.exclude(id=self.instance.pk).get(slug=slug)
                raise forms.ValidationError(msg)
            except models.AttributeOption.MultipleObjectsReturned:
                    raise forms.ValidationError(msg)
            except models.AttributeOption.DoesNotExist:
                pass

        else:

            try:
                prod = models.AttributeOption.objects.get(slug=slug)
                raise forms.ValidationError(msg)
            except models.AttributeOption.MultipleObjectsReturned:
                raise forms.ValidationError(msg)
            except models.AttributeOption.DoesNotExist:
                pass
            
                
        return self.cleaned_data




class BrandForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        super(BrandForm, self).__init__(*args, **kwargs)
        self.fields['title'].required = True
        self.fields['categories'].required = False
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
        model = models.Brand
        fields =('title',
        'description',
        'categories',
        'image',
        'is_top_brand',
        )

    def clean(self):
        title =self.cleaned_data.get('title')
        # slug_str = "%s %s " % (title)
        slug = slugify(force_text(title))
        msg = 'Brand {0} Already Exist'.format(title)
        if self.instance.pk:
            try:
                prod = models.Brand.objects.exclude(id=self.instance.pk).get(slug=slug)
                raise forms.ValidationError(msg)
            except models.Brand.MultipleObjectsReturned:
                    raise forms.ValidationError(msg)
            except models.Brand.DoesNotExist:
                pass

        else:

            try:
                prod = models.Brand.objects.get(slug=slug)
                raise forms.ValidationError(msg)
            except models.Brand.MultipleObjectsReturned:
                raise forms.ValidationError(msg)
            except models.Brand.DoesNotExist:
                pass
            
                
        return self.cleaned_data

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
        model = models.HsnCode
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
        self.fields['weight_in_grams'].required = True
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
            #   Div(
            #     Div(Field('technical_sheet_filepath'), css_class="col-md-6"),
            #     css_class='row'
            # ),
            #   Div(
            #     Div(Field('brochure_url'), css_class="col-md-6"),
            #     css_class='row'
            # ),
            #   Div(
            #     Div(Field('directions_for_use_url'), css_class="col-md-6"),
            #     css_class='row'
            # ),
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
        )

    class Meta:
        model = models.Product
        fields =('title',
        'description',
    'manufacturer',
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
    )

    def clean(self):
        is_base_product = self.cleaned_data.get("is_base_product")
        is_a_product_variant = self.cleaned_data.get("is_a_product_variant")
        base_product = self.cleaned_data.get("base_product")
        weight_in_grams = self.cleaned_data.get("weight_in_grams")

        # import pdb; pdb.set_trace()
        if not weight_in_grams:
            raise forms.ValidationError("Please Enter weight_in_grams !" )
            

        if is_base_product == True and is_a_product_variant==True:
            raise forms.ValidationError(
                "A Product cannot be a base product and a variant product at the same time !" )

        if is_a_product_variant == True and not base_product:
            raise forms.ValidationError(
                "Please select a base product !" )

        if is_base_product == True and base_product:
            raise forms.ValidationError(
                "Please de select base product. A base product cannot have a base product !" )
        return self.cleaned_data


 
class ProductAttributeForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(ProductAttributeForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_show_labels = False 
 
    class Meta:
        model = models.ProductAttribute
        fields = ('attribute','value')
     
 
class ProductVariationAttributeForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(ProductVariationAttributeForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_show_labels = False 
 
    class Meta:
        model = models.ProductVariationAttribute
        fields = ('attribute',)
     
 
class ProductCategoriesForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(ProductCategoriesForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_show_labels = False 
 
    class Meta:
        model = models.ProductCategories
        fields = ('category',)
     
 
class IntraStateTaxForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(IntraStateTaxForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_show_labels = False 
 
    class Meta:
        model = models.IntraStateTax
        fields = ('tax_class',)
     
 
class InterStateTaxForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(InterStateTaxForm, self).__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_show_labels = False 
 
    class Meta:
        model = models.InterStateTax
        fields = ('tax_class',)