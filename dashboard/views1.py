from django.shortcuts import render, get_object_or_404, render, redirect
from django.urls import reverse
from django.utils.encoding import force_text
from django.utils.text import slugify
from django.db import transaction
from django.contrib import messages
from django.http import (Http404, HttpResponse, HttpResponseRedirect,
                         JsonResponse)
from dashboard.views import allow_admin_users_only,get_vendor_slug_and_title
from catalog.models import Vendor
from . import models
import django_filters
from django.db import models as django_models
from django.forms import modelformset_factory,formset_factory
from django.forms.models import inlineformset_factory
from . forms1 import ProductForm,ProductFilterForm
from dashboard.forms import CsvImportForm
from .forms1 import CategoryForm,TaxclassForm,AttributeoptionForm,BrandForm,HsnCodeForm, ShippingChargesSlabForm,SuperVendorShippingChargesGroupForm
from .forms import  CustomerDataForm, PurchaseItemForm
from myutils import import_csv as myutils
from myutils.import_csv import import_zipcodes

import csv
from catalog import models as catalog_models
from . import forms1 
from myecommshop.settings import USE_SHARED_CATALOG
from .forms1 import ZipCodeForm 
from catalog.models import Category, Taxclass, AttributeOption, HsnCode, Product, Brand,  ProductAttribute, ProductVariationAttribute, ProductCategories, IntraStateTax, InterStateTax,ShippingChargesSlab, VendorShippingChargesGroup, Picture,ZipCode,VendorAdminUser
from checkout.models import DelApi, DelType, DelZone, DelSlot, DelChoice, DelApiParam, DelZonePostcode, ServiceCode,ConsignStatus,SvcCodeDelZoneMap,SvcCodeDelSlotMap, DelChoiceSvcCodeMap, VendorSvcCodeChrg,VendorDelApi,VendorDelApiParam,DelApiKeyName, Order,OrderItem,OrderItemTax, Invoice, StoreOrder, StockUpdateUser
from .forms1 import DelApiForm,DelTypForm, DelZoneForm,DelSlotForm, DelChoiceForm, DelApiParamForm, DelZonePostcodeForm,ConsignStatusForm,DelChoiceSvcCodeMapForm,SvcCodeDelZoneMapForm,SvcCodeDelSlotMapForm,ServiceCodeForm,VendorSvcCodeChrgForm,VendorDelApiForm,VendorDelApiParamForm,DelApiKeyNameForm,UserCreateForm2
from accounts.models import UserProfile
from django.contrib.auth.models import User
import attr
# Create your views here.
from accounts.forms import UserCreateForm
from datetime import datetime
import decimal
# from checkout.models import Order

def shared_catalog_setup(request, template_name='shared_catalog/shared_catalog_setup.html'):

    use_shared_catalog = USE_SHARED_CATALOG
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    category_qs = Category.objects.all()
    if request.method == 'POST' and request.is_ajax():
        form = CsvImportForm(request.POST,request.FILES)
        if form.is_valid():
            csvfile = form.cleaned_data.get("csv_file")
            
            errors, message = myutils.import_categories(csvfile,catalog_models,vendor=None)
            data ={
                'message':None
                }
            if errors:
                data.update({'message':messages.error(request,errors)})
            else:
                data.update({'message':messages.success(request,message)})

            return JsonResponse(data)

    else:
        form = CsvImportForm()
        context = {'form':form,}
        return render(request, template_name,locals() )
    return render(request, template_name, locals())


def add_category(request,template_name='shared_catalog/shared_catalog_setup_category_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('shared_catalog_setup')
    category_qs = Category.objects.all()
    # cat_slug_list=[]
    # for cat in category_qs:
    #     cat_slug_list.append(cat.slug)
    if request.method == 'POST':
        form = CategoryForm(request.POST,request.FILES)
        if form.is_valid():
            with transaction.atomic():
                slug = slugify(form.cleaned_data.get('name'))
                obj = form.save(commit=False)
                obj.slug=slug
                obj.save()
                # else:
                #     messages.error(request,"Category Already Exist ")
            return HttpResponseRedirect(success_url)
      
    else:
        form = CategoryForm()
    context = {'category_qs':category_qs,'form':form,'title':"Add Category"}
    return render(request, template_name,context )



def edit_category(request,pk,template_name='shared_catalog/shared_catalog_setup_category_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('shared_catalog_setup')
    instance = Category.objects.get(pk=pk)
    if request.method == "POST":
        form = CategoryForm(request.POST,request.FILES, instance=instance)
        if form.is_valid():
            with transaction.atomic():
                slug = slugify(form.cleaned_data.get('name'))
                obj = form.save(commit=False)
                obj.slug=slug
                obj.save()
            return HttpResponseRedirect(success_url)
    else:
        form = CategoryForm(instance=instance)
    context = {'form':form,'title':"Update Category"}
    return render(request, template_name,context )



def delete_category(request, pk):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('shared_catalog_setup')
    cat = Category.objects.get(pk=pk)
    cat.delete()
    messages.error(request,"Successfully Deleted Category ")
    return HttpResponseRedirect(success_url)


def shared_catalog_setup_taxclass(request, template_name='shared_catalog/shared_catalog_setup_taxclass.html'):

    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    tax_qs = Taxclass.objects.all()
    return render(request, template_name, locals())


def add_taxclass(request,template_name='shared_catalog/shared_catalog_setup_taxclass_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('shared_catalog_setup_taxclass')
    tax_qs = Taxclass.objects.all()
   
    if request.method == 'POST':
        form = TaxclassForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
      
    else:
        form = TaxclassForm()
    context = {'tax_qs':tax_qs,'form':form,'title':"Add Taxclass"}
    return render(request, template_name,context )



def edit_taxclass(request,pk,template_name='shared_catalog/shared_catalog_setup_taxclass_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('shared_catalog_setup_taxclass')
    instance = Taxclass.objects.get(pk=pk)
    if request.method == "POST":
        form = TaxclassForm(request.POST, instance=instance)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
    else:
        form = TaxclassForm(instance=instance)
    context = {'form':form,'title':"Update Taxclass"}
    return render(request, template_name,context )



def delete_taxclass(request, pk):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('shared_catalog_setup_taxclass')
    tax = Taxclass.objects.get(pk=pk)
    tax.delete()
    messages.error(request,"Successfully Deleted Taxclass ")
    return HttpResponseRedirect(success_url)




def shared_catalog_setup_attributeoption(request, template_name='shared_catalog/shared_catalog_setup_attributeoption.html'):

    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    att_opt = AttributeOption.objects.all()
    return render(request, template_name, locals())


def add_attributeoption(request,template_name='shared_catalog/shared_catalog_setup_attributeoption_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('shared_catalog_setup_attributeoption')
    att_opt = AttributeOption.objects.all()
   
    if request.method == 'POST':
        form = AttributeoptionForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
      
    else:
        form = AttributeoptionForm()
    context = {'att_opt':att_opt,'form':form,'title':"Add AttributeOption"}
    return render(request, template_name,context )



def edit_attributeoption(request,pk,template_name='shared_catalog/shared_catalog_setup_attributeoption_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('shared_catalog_setup_attributeoption')
    instance = AttributeOption.objects.get(pk=pk)
    if request.method == "POST":
        form = AttributeoptionForm(request.POST, instance=instance)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
    else:
        form = AttributeoptionForm(instance=instance)
    context = {'form':form,'title':"Update AttributeOption"}
    return render(request, template_name,context )



def delete_attributeoption(request, pk):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('shared_catalog_setup_attributeoption')
    attrop = AttributeOption.objects.get(pk=pk)
    attrop.delete()
    messages.error(request,"Successfully Deleted AttributeOption ")
    return HttpResponseRedirect(success_url)




def shared_catalog_setup_brand(request, template_name='shared_catalog/shared_catalog_setup_brand.html'):

    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    brand_qs = Brand.objects.all()
    if request.method == 'POST' and request.is_ajax():
        form = CsvImportForm(request.POST,request.FILES)
        if form.is_valid():
            csvfile = form.cleaned_data.get("csv_file")
            errors, message = myutils.import_brands(csvfile,catalog_models,vendor=None)
            # print(errors,'akkk')
            data ={
                'message':None
                }
            if errors:
                data.update({'message':messages.error(request,errors)})
            else:
                data.update({'message':messages.success(request,message)})

            return JsonResponse(data)

    else:
        form = CsvImportForm()
        context = {'form':form,}
        return render(request, template_name,locals() )
    return render(request, template_name, locals())


def add_brand(request,template_name='shared_catalog/shared_catalog_setup_brand_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('shared_catalog_setup_brand')
    brand_qs = Brand.objects.all()
   
    if request.method == 'POST':
        form = BrandForm(request.POST,request.FILES)
        if form.is_valid():
            with transaction.atomic():
                form.save()
                # form.save_m2m()
            return HttpResponseRedirect(success_url)
      
    else:
        form = BrandForm()
    context = {'brand_qs':brand_qs,'form':form,'title':"Add Brand"}
    return render(request, template_name,context )



def edit_brand(request,pk,template_name='shared_catalog/shared_catalog_setup_brand_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('shared_catalog_setup_brand')
    instance = Brand.objects.get(pk=pk)
    if request.method == "POST":
        form = BrandForm(request.POST,request.FILES, instance=instance)
        if form.is_valid():
            with transaction.atomic():
                form.save()
                # form.save_m2m()
            return HttpResponseRedirect(success_url)
    else:
        form = BrandForm(instance=instance)
    context = {'form':form,'title':"Update Brand"}
    return render(request, template_name,context )



def delete_brand(request, pk):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('shared_catalog_setup_brand')
    brand = Brand.objects.get(pk=pk)
    brand.delete()
    messages.error(request,"Successfully Deleted Brand ")
    return HttpResponseRedirect(success_url)



def shared_catalog_setup_hsncode(request, template_name='shared_catalog/shared_catalog_setup_hsncode.html'):

    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    hsncode_qs = HsnCode.objects.all()
    if request.method == 'POST' and request.is_ajax() :
        form = CsvImportForm(request.POST,request.FILES)
        if form.is_valid():
            csvfile = form.cleaned_data.get("csv_file")
            # app = catalog_models
            errors, message = myutils.import_hsn_codes(csvfile,catalog_models)
            data ={
                'message':None
                }
            if errors:
                data.update({'message':messages.error(request,errors)})
            else:
                data.update({'message':messages.success(request,message)})

            return JsonResponse(data)

    else:
        form = CsvImportForm()
        context = {'form':form,}
        return render(request, template_name,locals() )
    return render(request, template_name, locals())


def add_hsncode(request,template_name='shared_catalog/shared_catalog_setup_hsncode_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('shared_catalog_setup_hsncode')
    hsncode_qs = HsnCode.objects.all()
   
    if request.method == 'POST':
        form = HsnCodeForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
      
    else:
        form = HsnCodeForm()
    context = {'hsncode_qs':hsncode_qs,'form':form,'title':"Add Hsncode"}
    return render(request, template_name,context )



def edit_hsncode(request,pk,template_name='shared_catalog/shared_catalog_setup_hsncode_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('shared_catalog_setup_hsncode')
    instance = HsnCode.objects.get(pk=pk)
    if request.method == "POST":
        form = HsnCodeForm(request.POST, instance=instance)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
    else:
        form = HsnCodeForm(instance=instance)
    context = {'form':form,'title':"Update Hsncode"}
    return render(request, template_name,context )



def delete_hsncode(request, pk):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('shared_catalog_setup_hsncode')
    hsncode = HsnCode.objects.get(pk=pk)
    hsncode.delete()
    messages.error(request,"Successfully Deleted Hsncode ")
    return HttpResponseRedirect(success_url)

from catalog.models import Product
class ProductFilter(django_filters.FilterSet):

    class Meta:
        model = Product
        fields = ('title',)
        form = ProductFilterForm
        filter_overrides = {
            django_models.CharField: {
                'filter_class': django_filters.CharFilter,
                'extra': lambda f: {
                    'lookup_expr': 'icontains',
                },
            },
            django_models.BooleanField: {
                'filter_class': django_filters.BooleanFilter,
                'extra': lambda f: {
                    'widget': forms.CheckboxInput,
                },
            },
        }

def shared_catalog_setup_product(request, template_name='shared_catalog/shared_catalog_setup_product.html'):

    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    product_qs = Product.objects.all()
    filter_qs = ProductFilter(request.GET, queryset=product_qs)
    if request.method == 'POST' and request.is_ajax():
        form = CsvImportForm(request.POST,request.FILES)
        if form.is_valid():
            csvfile = form.cleaned_data.get("csv_file")
            # app = catalog_models
            errors, message = myutils.import_products(csvfile,catalog_models)
            data ={
                'message':None
                }
            if errors:
                data.update({'message':messages.error(request,errors)})
            else:
                data.update({'message':messages.success(request,message)})

            return JsonResponse(data)

    else:
        form = CsvImportForm()
        context = {'form':form,}
        return render(request, template_name,locals() )
    # context ={'filter':filter_qs}
    return render(request, template_name, locals())

from catalog.models import ProductAttribute, ProductVariationAttribute, ProductCategories, IntraStateTax, InterStateTax

ProductAttributeFormset= modelformset_factory(ProductAttribute,form=forms1.ProductAttributeForm,can_delete=True, extra=1)
ProductVariationAttributeFormset= modelformset_factory(ProductVariationAttribute,form=forms1.ProductVariationAttributeForm,can_delete=True, extra=1)
ProductCategoriesFormset = modelformset_factory(ProductCategories,form=forms1.ProductCategoriesForm, can_delete=True, extra=1)
IntraStateTaxFormset = modelformset_factory(IntraStateTax,form=forms1.IntraStateTaxForm,can_delete=True,  extra=1)
InterStateTaxFormset = modelformset_factory(InterStateTax,form=forms1.InterStateTaxForm,can_delete=True,  extra=1)


def add_product(request,template_name='shared_catalog/shared_catalog_setup_product_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('shared_catalog_setup_product')
    product_qs = Product.objects.all()
   
    if request.method == 'POST':
        form = ProductForm(request.POST)
        attr_formset =ProductAttributeFormset(request.POST,request.FILES,prefix='attr')
        variation_att_formset =ProductVariationAttributeFormset(request.POST,prefix='varattr')
        categories_formset =ProductCategoriesFormset(request.POST,prefix='cat')
        intra_formset =IntraStateTaxFormset(request.POST,prefix='intra')
        inter_formset =InterStateTaxFormset(request.POST,prefix='inter')
        
        if form.is_valid() and attr_formset.is_valid() and variation_att_formset.is_valid() and categories_formset.is_valid() and intra_formset.is_valid() and inter_formset.is_valid():
            with transaction.atomic():
                product = form.save()
                for attr_form in attr_formset:
                    attr = attr_form.cleaned_data
                    if attr:
                        attribute = attr_form.save(commit=False)
                        attribute.product = product
                        attribute.save()

                for var_form in variation_att_formset:
                    var = var_form.cleaned_data
                    if var:
                        var_attribute = var_form.save(commit=False)
                        var_attribute.product = product
                        var_attribute.save()

                for cat_form in categories_formset:
                    cat = cat_form.cleaned_data
                    if cat:
                        categories = cat_form.save(commit=False)
                        categories.product = product
                        categories.save()

                for intra_form in intra_formset:
                    intra = intra_form.cleaned_data
                    if intra:
                        intra = intra_form.save(commit=False)
                        intra.product = product
                        intra.save()

                for inter_form in inter_formset:
                    inter = inter_form.cleaned_data
                    if inter:
                        inter = inter_form.save(commit=False)
                        inter.product = product
                        inter.save()

            return HttpResponseRedirect(success_url)
      
    else:
        form = ProductForm()
        attr_formset =ProductAttributeFormset(prefix='attr',queryset=ProductAttribute.objects.none())
        variation_att_formset =ProductVariationAttributeFormset(prefix='varattr',queryset=ProductVariationAttribute.objects.none())
        categories_formset =ProductCategoriesFormset(prefix='cat',queryset=ProductCategories.objects.none())
        intra_formset =IntraStateTaxFormset(prefix='intra',queryset=IntraStateTax.objects.none())
        inter_formset =InterStateTaxFormset(prefix='inter',queryset=InterStateTax.objects.none())
        
    context = {'product_qs':product_qs,'form':form,'attr_formset':attr_formset,'intra_formset':intra_formset,'inter_formset':inter_formset,'variation_att_formset':variation_att_formset,'categories_formset':categories_formset,'title':"Add Product"}
    return render(request, template_name,context )




def edit_product(request,pk,template_name='shared_catalog/shared_catalog_setup_product_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('shared_catalog_setup_product')
    instance = Product.objects.get(pk=pk)
    att_insance = ProductAttribute.objects.filter(product=instance)
    var_instance= ProductVariationAttribute.objects.filter(product=instance)
    cat_instance=ProductCategories.objects.filter(product=instance)
    intra_instance=IntraStateTax.objects.filter(product=instance)
    inter_instance=InterStateTax.objects.filter(product=instance)

    if request.method == 'POST':
        form = ProductForm(request.POST,request.FILES,instance=instance)
        attr_formset =ProductAttributeFormset(request.POST,prefix='attr')
        variation_att_formset =ProductVariationAttributeFormset(request.POST,prefix='varattr')
        categories_formset =ProductCategoriesFormset(request.POST,prefix='cat')
        intra_formset =IntraStateTaxFormset(request.POST,prefix='intra')
        inter_formset =InterStateTaxFormset(request.POST,prefix='inter')

        if form.is_valid() and attr_formset.is_valid() and variation_att_formset.is_valid() and categories_formset.is_valid() and intra_formset.is_valid() and inter_formset.is_valid():
            with transaction.atomic():
                product = form.save()

                for attr_form in attr_formset:
                    attr = attr_form.cleaned_data
                    if attr.get('id'):
                        if not attr.get('DELETE'):
                            attr_up_dict= attr.copy()
                            attr_up_dict['id']=attr.get('id').id
                            attr_up_dict.pop('DELETE')
                            ProductAttribute.objects.filter(id=attr.get('id').id).update(**attr_up_dict)
                        else:
                            ProductAttribute.objects.filter(id=attr.get('id').id).delete()
                    else:
                        if attr.get('attribute'):
                            attribute = attr_form.save(commit=False)
                            attribute.product = product
                            attribute.save()

                for var_form in variation_att_formset:
                    var = var_form.cleaned_data
                    if var.get('id'):
                        if not var.get('DELETE'):
                            var_up_dict= var.copy()
                            var_up_dict['id']=var.get('id').id
                            var_up_dict.pop('DELETE')
                            ProductVariationAttribute.objects.filter(id=var.get('id').id).update(**var_up_dict)
                        else:
                            ProductVariationAttribute.objects.filter(id=var.get('id').id).delete()
                    
                    else:
                        if var.get('attribute'):
                            var_attribute = var_form.save(commit=False)
                            var_attribute.product = product
                            var_attribute.save()

                for cat_form in categories_formset:
                    cat = cat_form.cleaned_data
                    if cat.get('id'):
                        if not cat.get('DELETE'):
                            cat_up_dict= cat.copy()
                            cat_up_dict['id']=cat.get('id').id
                            cat_up_dict.pop('DELETE')
                            ProductCategories.objects.filter(id=cat.get('id').id).update(**cat_up_dict)
                        else:
                            ProductCategories.objects.filter(id=cat.get('id').id).delete()
                    
                    else:
                        if cat.get('category'):
                            categories = cat_form.save(commit=False)
                            categories.product = product
                            categories.save()

                for intra_form in intra_formset:
                    intra = intra_form.cleaned_data
                    if intra.get('id'):
                        if not intra.get('DELETE'):
                            intra_up_dict= intra.copy()
                            intra_up_dict['id']=intra.get('id').id
                            intra_up_dict.pop('DELETE')
                            IntraStateTax.objects.filter(id=intra.get('id').id).update(**intra_up_dict)
                        else:
                            IntraStateTax.objects.filter(id=intra.get('id').id).delete()
                    
                    else:
                        if intra.get('tax_class'):
                            intra = intra_form.save(commit=False)
                            intra.product = product
                            intra.save()

                for inter_form in inter_formset:
                    inter = inter_form.cleaned_data
                    if inter.get('id'):
                        if not inter.get('DELETE'):
                            inter_up_dict= inter.copy()
                            inter_up_dict['id']=inter.get('id').id
                            inter_up_dict.pop('DELETE')
                            InterStateTax.objects.filter(id=inter.get('id').id).update(**inter_up_dict)
                        else:
                            InterStateTax.objects.filter(id=inter.get('id').id).delete()
                    
                    else:
                        if inter.get('tax_class'):
                            inter = inter_form.save(commit=False)
                            inter.product = product
                            inter.save()

            return HttpResponseRedirect(success_url)
        
    else:
        form = ProductForm(instance=instance)
        attr_formset =ProductAttributeFormset(prefix='attr',queryset=att_insance)
        variation_att_formset =ProductVariationAttributeFormset(prefix='varattr',queryset=var_instance)
        categories_formset =ProductCategoriesFormset(prefix='cat',queryset=cat_instance)
        intra_formset =IntraStateTaxFormset(prefix='intra',queryset=intra_instance)
        inter_formset =InterStateTaxFormset(prefix='inter',queryset=inter_instance)
    
    context = {'instance':instance,'form':form,'attr_formset':attr_formset,'intra_formset':intra_formset,'inter_formset':inter_formset,'variation_att_formset':variation_att_formset,'categories_formset':categories_formset,'title':"Update Product"}
    return render(request, template_name,context )



def delete_product(request, pk):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('shared_catalog_setup_product')
    product = Product.objects.get(pk=pk)
    product.delete()
    messages.error(request,"Successfully Deleted Product ")
    return HttpResponseRedirect(success_url)



def super_admin_dashboard_category_download_csvfile(request):
    response = HttpResponse(content_type='text/csv')  
    response['Content-Disposition'] = 'attachment;filename="category.csv"'  
    cat_qs = Category.objects.all() 
    writer = csv.writer(response)  
    writer.writerow(['header_row','category1','category2','category3'])  
   
    return response 

def super_admin_dashboard_category_download_data(request):
    response = HttpResponse(content_type='text/csv')  
    response['Content-Disposition'] = 'attachment;filename="category.csv"'  
    cat_qs = Category.objects.filter(parent__isnull=True) 
    writer = csv.writer(response)  
    cat_list = []
    for cat in cat_qs:
        
        cat2_qs = cat.children.all()
        if cat2_qs:
            for cat2 in cat2_qs:
                cat3_qs = cat2.children.all()
                if cat3_qs:
                    for  cat3 in cat3_qs:
                        cat_list.append([cat.name, cat2.name, cat3.name])
                else:
                    cat_list.append([cat.name, cat2.name, ''])
        else:
            cat_list.append([cat.name, '', ''])

    print(cat_list)
    # if settings.ECOMM_COUNTRY == "UK":
    writer.writerow(['header_row','category1','category2','category3'])  
    # else:
    #     writer.writerow(['header_row','category1','category2','category3'])  
    for cat in cat_list:
        writer.writerow(['',cat[0],cat[1],cat[2]])    
    return response  

def super_admin_dashboard_hsncode_download_csvfile(request):
    response = HttpResponse(content_type='text/csv')  
    response['Content-Disposition'] = 'attachment;filename="hsncode.csv"'  
    hsn_qs = HsnCode.objects.all() 
    writer = csv.writer(response)  
    writer.writerow(['header_row','chapter','title','description'])  
    return response

def super_admin_dashboard_hsncode_download_data(request):
    response = HttpResponse(content_type='text/csv')  
    response['Content-Disposition'] = 'attachment;filename="hsncode.csv"'  
    hsn_qs = HsnCode.objects.all() 
    writer = csv.writer(response)  
    writer.writerow(['header_row','chapter','title','description'])  
    for hsn in hsn_qs:
            writer.writerow(['',hsn.chapter,hsn.title,hsn.description]) 
   
    return response  

def super_admin_dashboard_brand_download_csvfile(request):
    response = HttpResponse(content_type='text/csv')  
    response['Content-Disposition'] = 'attachment;filename="brand.csv"'  
    cat_qs = Brand.objects.all() 
    writer = csv.writer(response)  
    writer.writerow(['header_row','title','description','image','is_top_brand','category'])  
    return response  
def super_admin_dashboard_brand_download_data(request):
    response = HttpResponse(content_type='text/csv')  
    response['Content-Disposition'] = 'attachment;filename="brand.csv"'  
    cat_qs = Brand.objects.all() 
    writer = csv.writer(response)  
    writer.writerow(['header_row','title','description','image','is_top_brand','category'])
    for br in cat_qs:
        writer.writerow(['',br.title,br.description,br.image,
            1 if br.is_top_brand else 0,''])  
    return response  

def super_admin_dashboard_product_download_csvfile(request):
    response = HttpResponse(content_type='text/csv')  
    response['Content-Disposition'] = 'attachment;filename="product.csv"'  
    product_qs = Product.objects.all() 
    writer = csv.writer(response)  
    writer.writerow([
        'header_row',
        'sku',
        'bar_code',
        'category',
        'title',
        'description',
        'detail_description',
        'image_url',
        'image_url2',
        'image_url3',
        'image_url4',
        'manufacturer',
        'brand_info',
        'tax_class',
        'weight_in_grams',
        'cod_not_applicable',
        'is_a_product_variant',
        'is_base_product',
        'base_product',
        'intra_state_taxes',
        'hsn_code'])  
    # for prod in product_qs:
    #     writer.writerow([
    #     '',
    #     prod.categories,
    #     prod.title,  
    #     prod.description,  
    #     '',  
    #     '',
    #     '',
    #     '',
    #     '',
    #     prod.manufacturer,
    #     prod.brand_info,
    #     prod.tax_class,
    #     prod.weight_in_grams,
    #     prod.cod_not_applicable,
    #     prod.is_a_product_variant,
    #     prod.is_base_product,
    #     prod.base_product
    #     ])  
    return response  

def super_admin_dashboard_product_download_data(request):
    response = HttpResponse(content_type='text/csv')  
    response['Content-Disposition'] = 'attachment;filename="product.csv"'  
    product_qs = Product.objects.all() 
    attr_opts=AttributeOption.objects.all()
    writer = csv.writer(response)  
    column_heads = [
        'header_row',
        'sku',
        'category',
        'title',
        'description',
        'detail_description',
        'image_url',
        'image_url2',
        'image_url3',
        'image_url4',
        'manufacturer',
        'brand_info',
        'tax_class',
        'weight_in_grams',
        'cod_not_applicable',
        'is_a_product_variant',
        'is_base_product',
        'base_product',
        'intra_state_taxes',
        'hsn_code',
        ] 
    for attr in attr_opts:
        column_heads.append(attr.title)
    writer.writerow(column_heads) 

    for prod in product_qs:
        writer.writerow([
        '',
        prod.sku,
        prod.categories.first(),
        prod.title,  
        prod.description,  
        '',  
        '',
        '',
        '',
        '',
        prod.manufacturer,
        prod.brand_info,
        prod.tax_class,
        prod.weight_in_grams,
        prod.cod_not_applicable,
        prod.is_a_product_variant,
        prod.is_base_product,
        prod.base_product,
        
        ])
      
    return response  


# ---------

def shared_catalog_setup_shipping_charges(request, template_name='shared_catalog/shared_catalog_setup_shipping_charges.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    ven_shipping_charges = VendorShippingChargesGroup.objects.all()
    return render(request, template_name, locals())

ShippingChargesSlabFormset= modelformset_factory(ShippingChargesSlab,form=ShippingChargesSlabForm,can_delete=True, extra=1)

def shared_catalog_setup_add_shipping_charges(request,template_name='shared_catalog/shared_catalog_setup_shipping_charges_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('shared_catalog_setup_shipping_charges')
    ven_shipping_charges = VendorShippingChargesGroup.objects.all()
    if request.method == 'POST':
        form = SuperVendorShippingChargesGroupForm(request.POST)
        slab_formset =ShippingChargesSlabFormset(request.POST,prefix='slab')
        
        if form.is_valid() and slab_formset.is_valid():
            with transaction.atomic():
                shp_chrg_group = form.save()
                for slab_form in slab_formset:
                    slab = slab_form.cleaned_data
                    if slab:
                        shp_chrg_slab = slab_form.save(commit=False)
                        shp_chrg_slab.vendor_shipping_charges_group = shp_chrg_group
                        shp_chrg_slab.save()

            return HttpResponseRedirect(success_url)

    else:
        form = SuperVendorShippingChargesGroupForm()
        slab_formset =ShippingChargesSlabFormset(prefix='slab',queryset=ShippingChargesSlab.objects.none())
    
    context = {'ven_shipping_charges':ven_shipping_charges,'form':form,'slab_formset':slab_formset,'title':"Add Shipping Charges Group"}
    return render(request, template_name,context )



def shared_catalog_setup_edit_shipping_charges(request,pk,template_name='shared_catalog/shared_catalog_setup_shipping_charges_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('shared_catalog_setup_shipping_charges')
    instance = VendorShippingChargesGroup.objects.get(pk=pk)
    slab_insance = ShippingChargesSlab.objects.filter(vendor_shipping_charges_group=instance)
    
    if request.method == 'POST':
        form = SuperVendorShippingChargesGroupForm(request.POST)
        slab_formset =ShippingChargesSlabFormset(request.POST,prefix='slab')
   
        if form.is_valid() and slab_formset.is_valid():
            with transaction.atomic():
                shp_chrg_group = VendorShippingChargesGroup.objects.filter(id=pk).update(**form.cleaned_data)
                for s_form in slab_formset:
                    if s_form.cleaned_data.get('id'):
                        if not s_form.cleaned_data.get('DELETE'):
                            s_up_dict= s_form.cleaned_data.copy()
                            s_up_dict['id']=s_form.cleaned_data.get('id').id
                            s_up_dict.pop('DELETE')
                            ShippingChargesSlab.objects.filter(id=s_form.cleaned_data.get('id').id).update(**s_up_dict)
                        else:
                            ShippingChargesSlab.objects.filter(id=s_form.cleaned_data.get('id').id).delete()
                    else:
                        # pass
                        if s_form.cleaned_data.get('shipping_charge_type'):
                            # print(s_form.cleaned_data, instance)
                            s_insta = s_form.save(commit=False)
                            s_insta.vendor_shipping_charges_group_id = instance.id
                            s_insta.save()
            return HttpResponseRedirect(success_url)
        else:
            print(form.errors)
            print(slab_formset.errors)

    else:
        form = SuperVendorShippingChargesGroupForm(instance=instance)
        slab_formset =ShippingChargesSlabFormset(prefix='slab',queryset=slab_insance)
    context = {'instance':instance,'form':form,'slab_formset':slab_formset,'title':"Update Shipping Charges Group"}
    return render(request, template_name,context )


def delete_shared_catalog_setup_shipping_charges(request,pk):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('shared_catalog_setup_shipping_charges')
    dl =VendorShippingChargesGroup.objects.get(pk=pk)
    dl.delete()
    messages.success(request,"Successfully Deleted Shipping Charges Group")
    return HttpResponseRedirect(success_url)




def shared_upload_image(request,template_name='shared_catalog/shared_catalog_setup_image_upload.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('shared_upload_image')
    picture_qs =Picture.objects.all()

    if request.method == 'POST':
        response = {'files': []}
        # Loop through our files in the files list uploaded
        with transaction.atomic():
            for image in request.FILES.getlist('file'):
                # Create a new entry in our database
                new_image = Picture(title=image.name)
                # Save the image using the model's ImageField settings
                # print image.name, image.file, image.size

                filename, ext = os.path.splitext(image.name)
                new_image.file.save(
                    "%s-%s%s" % (image.name, datetime.now(), ext), image)
                new_image.save()
                # Save output for return as JSON
                response['files'].append({
                    'name': '%s' % image.name,
                    'size': '%d' % image.size,
                    'url': '%s' % new_image.file.url,
                    'thumbnailUrl': '%s' % new_image.file.url,
                    'deleteUrl': '\/image\/delete\/%s' % image.name,
                    "deleteType": 'DELETE',
                    "picture_qs": list(picture_qs.values()),
                })
            # return render(request, template_name,locals() )
        return HttpResponse(json.dumps(response), content_type='application/json')

    return render(request, template_name,locals() )


def delete_shared_upload_image(request,pk):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('shared_upload_image')
    dl =Picture.objects.get(pk=pk)
    dl.delete()
    messages.error(request,"Successfully Deleted Picture")
    return HttpResponseRedirect(success_url)

from django.conf import settings


def shared_zipcode_download_data(request):
    response = HttpResponse(content_type='text/csv')  
    response['Content-Disposition'] = 'attachment;filename="zipcodes.csv"'  
    zipcode_qs = ZipCode.objects.all() 
    writer = csv.writer(response)  
    if settings.ECOMM_COUNTRY == "UK":
        writer.writerow(['header_row','outward_code','radius','delivery_within_days'])  
    else:
        writer.writerow(['header_row','zipcode','serviceable','cash_on_delivery','prepaid','country','state','district','city_name','city','delivery_within_days'])  
    for zp in zipcode_qs:
        if settings.ECOMM_COUNTRY == "UK":
            writer.writerow(['',zp.outward_code,zp.radius,zp.delivery_within_days])  
        else:
            writer.writerow(['',zp.zipcode,zp.serviceable,zp.cash_on_delivery,zp.prepaid,zp.country,zp.state,zp.district,zp.city_name,zp.city,zp.delivery_within_days])  
    return response  

def shared_zipcode_download_csvfile(request):
    response = HttpResponse(content_type='text/csv')  
    response['Content-Disposition'] = 'attachment;filename="zipcodes.csv"'  
    zipcode_qs = ZipCode.objects.all() 
    writer = csv.writer(response)  
    if settings.ECOMM_COUNTRY == "UK":
        writer.writerow(['header_row','outward_code','radius','delivery_within_days'])  
    else:
        writer.writerow(['header_row','zipcode','serviceable','cash_on_delivery','prepaid','country','state','district','city_name','city','delivery_within_days'])  
    return response  


def shared_catalog_setup_zipcodes(request, template_name='shared_catalog/shared_catalog_setup_zipcode.html'):
    use_shared_catalog = USE_SHARED_CATALOG
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    zipcodes_qs = ZipCode.objects.all()
    if request.method == 'POST' and request.is_ajax() :

        form = CsvImportForm(request.POST,request.FILES)
        if form.is_valid():
            csvfile = form.cleaned_data.get("csv_file")
            errors, message = import_zipcodes(csvfile)

            data ={
            'message':None
            }
            if errors:
                # messages.error(request,errors)
                data.update({'message':messages.error(request,errors)})
            else:
                # messages.success(request,message)
                data.update({'message':messages.success(request,message)})

            return JsonResponse(data)

    else:
        form = CsvImportForm()
        context = {'form':form,}
        return render(request, template_name,locals() )

    return render(request, template_name, locals())

def add_zipcodes(request,template_name='shared_catalog/shared_catalog_setup_zipcode_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    
    success_url = reverse('shared_catalog_setup_zipcodes')
    zipcodes_qs =ZipCode.objects.all()

    if request.method == 'POST':
        form = ZipCodeForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                obj = form.save(commit=False)
                obj.save()
            return HttpResponseRedirect(success_url)
    else:
        form = ZipCodeForm()
    context = {'zipcodes_qs':zipcodes_qs,'form':form,'title':'Add Zipcode'}

    return render(request,template_name,context)

def edit_zipcodes(request,pk,template_name='shared_catalog/shared_catalog_setup_zipcode_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('shared_catalog_setup_zipcodes')
    instance =ZipCode.objects.get(pk=pk)
    if request.method == "POST":
        form = ZipCodeForm(request.POST, instance=instance)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
    else:
        form = ZipCodeForm(instance=instance)
    context = {'form':form,'title':"Update Zipcode"}
    return render(request, template_name,context )

def delete_zipcodes(request,pk):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('shared_catalog_setup_zipcodes')
    dl = ZipCode.objects.all()
    dl.delete()
    messages.error(request,"Successfully Deleted Zipcode")

    return HttpResponseRedirect(success_url)


import os
import json














from django.core.management import call_command
from django.core.management.base import BaseCommand


# def shared_update_index(request,vendor_slug):
#     assert vendor_slug

#     allow_admin_users_only(request)
#     vendor = get_object_or_404(Vendor, slug=vendor_slug)
#     vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)
#     # call_command("clear_index", **clear_options)
#     if request.is_ajax():
#         call_command("update_index")
#         data ={
#         'msg':messages.success(request,"Successfully Updated index ")
#         }
#         return JsonResponse(data)

#     # success_url = reverse('vendor_dashboard_catalog_setup',kwargs={"vendor_slug":vendor_slug})
#     # messages.success(request,"Successfully Updated index ")
#     return redirect('shared_catalog_setup', vendor_slug=vendor_slug)

def shared_update_index(request):
  allow_admin_users_only(request)
  if request.is_ajax():
    call_command("update_index")
    data ={
    'msg':messages.success(request,"Successfully Updated index ")
    }
    return JsonResponse(data)
  return redirect('shared_catalog_setup')



def delivery_type(request, template_name='dashboard/super_admin_dashboard_delivery_type.html'):

    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    delivery = DelType.objects.all()
    return render(request, template_name, locals())


def add_delivery_type(request,template_name='dashboard/super_admin_dashboard_delivery_type_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('delivery_type')
    deli = DelType.objects.all()
   
    if request.method == 'POST':
        form = DelTypForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
      
    else:
        form = DelTypForm()
    context = {'deli' : deli, 'form':form,'title':"Add Delivery Type"}
    return render(request, template_name, context )




def edit_delivery_type(request,pk,template_name='dashboard/super_admin_dashboard_delivery_type_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('delivery_type')
    instance = DelType.objects.get(pk=pk)
    if request.method == "POST":
        form = DelTypForm(request.POST, instance=instance)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
    else:
        form = DelTypForm(instance=instance)
    context = {'form':form,'title':"Update Delivery Type"}
    return render(request, template_name,context )



def delete_delivery_type(request, pk):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('delivery_type')
    deli = DelType.objects.get(pk=pk)
    deli.delete()
    messages.error(request,"Successfully Deleted Delivery Type ")
    return HttpResponseRedirect(success_url)




def delivery_slot(request, template_name='dashboard/super_admin_dashboard_delivery_slot.html'):

    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    delivery = DelSlot.objects.all()
    return render(request, template_name, locals())





def add_delivery_slot(request,template_name='dashboard/super_admin_dashboard_delivery_slot_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('delivery_slot')
    deli = DelSlot.objects.all()
   
    if request.method == 'POST':
        form = DelSlotForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
      
    else:
        form = DelSlotForm()
    context = {'deli' : deli, 'form':form,'title':"Add Delivery Slot"}
    return render(request, template_name, context )


def edit_delivery_slot(request,pk,template_name='dashboard/super_admin_dashboard_delivery_slot_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('delivery_slot')
    instance = DelSlot.objects.get(pk=pk)
    if request.method == "POST":
        form = DelSlotForm(request.POST, instance=instance)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
    else:
        form = DelSlotForm(instance=instance)
    context = {'form':form,'title':"Update Delivery Slot"}
    return render(request, template_name,context )



def delete_delivery_slot(request, pk):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('delivery_slot')
    deli = DelSlot.objects.get(pk=pk)
    deli.delete()
    messages.error(request,"Successfully Deleted Delivery Slot ")
    return HttpResponseRedirect(success_url)


# ----------------------------------------
def delivery_choice(request, template_name='dashboard/super_admin_dashboard_delivery_choice.html'):

    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    delivery = DelChoice.objects.all()
    return render(request, template_name, locals())





def add_delivery_choice(request,template_name='dashboard/super_admin_dashboard_delivery_choice_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('delivery_choice')
    deli = DelChoice.objects.all()
   
    if request.method == 'POST':
        form = DelChoiceForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
      
    else:
        form = DelChoiceForm()
    context = {'deli' : deli, 'form':form,'title':"Add Delivery choice"}
    return render(request, template_name, context )


def edit_delivery_choice(request,pk,template_name='dashboard/super_admin_dashboard_delivery_choice_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('delivery_choice')
    instance = DelChoice.objects.get(pk=pk)
    if request.method == "POST":
        form = DelChoiceForm(request.POST, instance=instance)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
    else:
        form = DelChoiceForm(instance=instance)
    context = {'form':form,'title':"Update Delivery Choice"}
    return render(request, template_name,context )



def delete_delivery_choice(request, pk):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('delivery_choice')
    deli = DelChoice.objects.get(pk=pk)
    deli.delete()
    messages.error(request,"Successfully Deleted Delivery Choice ")
    return HttpResponseRedirect(success_url)






def delivery_api(request, template_name='dashboard/super_admin_dashboard_delivery_api.html'):

    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    delivery = DelApi.objects.all()
    return render(request, template_name, locals())

DeliveryApiParamFormset = modelformset_factory(DelApiParam, form=DelApiParamForm, can_delete=True, extra=1)


def add_delivery_api(request,template_name='dashboard/super_admin_dashboard_delivery_api_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('delivery_api')
    if request.method == 'POST':
        form=DelApiForm(request.POST)
        formset = DeliveryApiParamFormset(request.POST,prefix='param')


        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                deli = form.cleaned_data.get('del_api_enum')
                delivery_a = form.save(commit=False)
                # delivery_a.del_api =deli
                delivery_a.save()
                for param_form in formset:
                    param = param_form.cleaned_data
                    if param:
                        payment_param = param_form.save(commit=False)
                        payment_param.del_api = delivery_a
                        payment_param.save()
            return HttpResponseRedirect(success_url)

    else:
        form=DelApiForm()
        formset = DeliveryApiParamFormset(prefix='param', queryset=DelApiParam.objects.none())
    
    context = {'form':form,'slab_formset':formset,'title':"Add DelApi"}
    return render(request, template_name,context )


    # deli = DelApi.objects.all()
   
    #     form = DelApiForm(request.POST)
    #     if form.is_valid():
    #         with transaction.atomic():
    #             form.save()
    #         return HttpResponseRedirect(success_url)
      
    # else:
    #     form = DelApiForm()
    # context = {'deli' : deli, 'form':form,'title':"Add Delivery Api"}
    # return render(request, template_name, context )






def edit_delivery(request,pk,template_name='dashboard/super_admin_dashboard_delivery_api_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
   
    success_url = reverse('delivery_api')
    instance = DelApi.objects.get(pk=pk)
    param_insance = DelApiParam.objects.filter(del_api=instance)
    
    if request.method == 'POST':
        form = DelApiForm(request.POST,instance=instance)
        param_formset =DeliveryApiParamFormset(request.POST,prefix='param')
   
        if form.is_valid() and param_formset.is_valid():
            with transaction.atomic():
                pay_method = form.cleaned_data.pop('del_api_enum')
                py = DelApi.objects.filter(id=pk).update(del_api_enum=pay_method,**form.cleaned_data)

                for p_form in param_formset:
                    print(p_form.cleaned_data.get('id'),"bbbbbbbbbbbbbbbbb")
                    if p_form.cleaned_data.get('id'):
                        if not p_form.cleaned_data.get('DELETE'):
                            s_up_dict= p_form.cleaned_data.copy()
                            s_up_dict['id']=p_form.cleaned_data.get('id').id
                            key=p_form.cleaned_data.get('key')
                            s_up_dict.pop('DELETE')
                            if key:
                                DelApiParam.objects.filter(id=p_form.cleaned_data.get('id').id).update(**s_up_dict)
                        else:
                            DelApiParam.objects.filter(id=p_form.cleaned_data.get('id').id).delete()
                    else:
                        key=p_form.cleaned_data.get('key')
                        if key:
                            s_insta = p_form.save(commit=False)
                            s_insta.del_api = instance
                            s_insta.save()

            return HttpResponseRedirect(success_url)
        else:
            print(form.errors)
            print(param_formset.errors)

    else:
        form = DelApiForm(instance=instance)
        param_formset =DeliveryApiParamFormset(prefix='param',queryset=param_insance)
    context = {'instance':instance,'form':form,'slab_formset':param_formset,'title':"Update DelApi"}
    return render(request, template_name,context )


# def edit_delivery(request,pk,template_name='dashboard/super_admin_dashboard_delivery_api_form.html'):
#     if not (request.user.is_authenticated and request.user.is_superuser == True):
#         return render(request, '404.html')

#     success_url = reverse('delivery_api')
#     instance = DelApi.objects.get(pk=pk)
#     if request.method == "POST":
#         form = DelApiForm(request.POST, instance=instance)
#         if form.is_valid():
#             with transaction.atomic():
#                 form.save()
#             return HttpResponseRedirect(success_url)
#     else:
#         form = DelApiForm(instance=instance)
#     context = {'form':form,'title':"Update Delivery Api"}
#     return render(request, template_name,context )



def delete_delivery(request, pk):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('delivery_api')
    deli = DelApi.objects.get(pk=pk)
    deli.delete()
    messages.error(request,"Successfully Deleted Delivery Api ")
    return HttpResponseRedirect(success_url)


# ____________________________________________


def delivery_zone(request, template_name='dashboard/super_admin_dashboard_delivery_zone.html'):

    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    delivery = DelZone.objects.all()
    return render(request, template_name, locals())

DeliveryZoneParamFormset = modelformset_factory(DelZonePostcode, form=DelZonePostcodeForm, can_delete=True, extra=1)



# def add_delivery_zone(request,template_name='dashboard/super_admin_dashboard_delivery_zone_form.html'):
#     if not (request.user.is_authenticated and request.user.is_superuser == True):
#         return render(request, '404.html')
#     success_url = reverse('delivery_zone')
#     deli = DelZone.objects.all()
   
#     if request.method == 'POST':
#         form = DelZoneForm(request.POST)
#         if form.is_valid():
#             with transaction.atomic():
#                 form.save()
#             return HttpResponseRedirect(success_url)
      
#     else:
#         form = DelZoneForm()
#     context = {'deli' : deli, 'form':form,'title':"Add Delivery Zone"}
#     return render(request, template_name, context )

def add_delivery_zone(request,template_name='dashboard/super_admin_dashboard_delivery_zone_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('delivery_zone')
    if request.method == 'POST':
        form=DelZoneForm(request.POST)
        formset = DeliveryZoneParamFormset(request.POST,prefix='param')


        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                deli = form.cleaned_data.get('title')
                delivery_a = form.save(commit=False)
                # delivery_a.del_api =deli
                delivery_a.save()
                for param_form in formset:
                    param = param_form.cleaned_data
                    if param:
                        payment_param = param_form.save(commit=False)
                        payment_param.del_zone = delivery_a
                        payment_param.save()
            return HttpResponseRedirect(success_url)

    else:
        form=DelZoneForm()
        formset = DeliveryZoneParamFormset(prefix='param', queryset=DelZonePostcode.objects.none())
    
    context = {'form':form,'slab_formset':formset,'title':"Add DelZone"}
    return render(request, template_name,context )



# def edit_delivery_zone(request,pk,template_name='dashboard/super_admin_dashboard_delivery_zone_form.html'):
#     if not (request.user.is_authenticated and request.user.is_superuser == True):
#         return render(request, '404.html')

#     success_url = reverse('delivery_zone')
#     instance = DelZone.objects.get(pk=pk)
#     if request.method == "POST":
#         form = DelZoneForm(request.POST, instance=instance)
#         if form.is_valid():
#             with transaction.atomic():
#                 form.save()
#             return HttpResponseRedirect(success_url)
#     else:
#         form = DelZoneForm(instance=instance)
#     context = {'form':form,'title':"Update Delivery Zone"}
#     return render(request, template_name,context )

def edit_delivery_zone(request,pk,template_name='dashboard/super_admin_dashboard_delivery_zone_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
   
    success_url = reverse('delivery_zone')
    instance = DelZone.objects.get(pk=pk)
    param_insance = DelZonePostcode.objects.filter(del_zone=instance)
    
    if request.method == 'POST':
        form = DelZoneForm(request.POST,instance=instance)
        param_formset =DeliveryZoneParamFormset(request.POST,prefix='param')
   
        if form.is_valid() and param_formset.is_valid():
            with transaction.atomic():
                pay_method = form.cleaned_data.pop('title')
                py = DelZone.objects.filter(id=pk).update(title=pay_method,**form.cleaned_data)

                for p_form in param_formset:
                    # print(p_form.cleaned_data.get('id'),"bbbbbbbbbbbbbbbbb")
                    if p_form.cleaned_data.get('id'):
                        if not p_form.cleaned_data.get('DELETE'):
                            s_up_dict= p_form.cleaned_data.copy()
                            s_up_dict['id']=p_form.cleaned_data.get('id').id
                            s_up_dict.pop('DELETE')
                            DelZonePostcode.objects.filter(id=p_form.cleaned_data.get('id').id).update(**s_up_dict)
                        else:
                            DelZonePostcode.objects.filter(id=p_form.cleaned_data.get('id').id).delete()
                    else:
                        s_insta = p_form.save(commit=False)
                        s_insta.del_zone = instance
                        s_insta.save()

            return HttpResponseRedirect(success_url)
        else:
            print(form.errors)
            print(param_formset.errors)

    else:
        form = DelZoneForm(instance=instance)
        param_formset =DeliveryZoneParamFormset(prefix='param',queryset=param_insance)
    context = {'instance':instance,'form':form,'slab_formset':param_formset,'title':"Update DelZone"}
    return render(request, template_name,context )





def delete_delivery_zone(request, pk):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('delivery_zone')
    deli = DelZone.objects.get(pk=pk)
    deli.delete()
    messages.error(request,"Successfully Deleted Delivery Zone ")
    return HttpResponseRedirect(success_url)









def consignstatus_list(request, template_name= 'dashboard/super_admin_dashboard_consignstatus.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    consign =   ConsignStatus.objects.all()
    return render(request, template_name, locals())


def add_consignstatus(request, template_name='dashboard/super_admin_dashboard_consignstatus_form.html'):

    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('consignstatus_list')
    consign = ConsignStatus.objects.all()
   
    if request.method == 'POST':
        form = ConsignStatusForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
      
    else:
        form = ConsignStatusForm()
    context = {'consign' : consign, 'form':form,'title':"Add Consign Status"}
    return render(request, template_name, context )




def edit_consignstatus(request,pk,template_name='dashboard/super_admin_dashboard_consignstatus_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('consignstatus_list')
    instance = ConsignStatus.objects.get(pk=pk)
    if request.method == "POST":
        form = ConsignStatusForm(request.POST, instance=instance)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
    else:
        form = ConsignStatusForm(instance=instance)
    context = {'form':form,'title':"Update Consign Status"}
    return render(request, template_name,context )



def delete_consignstatus(request, pk):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('consignstatus_list')
    consignstatus = ConsignStatus.objects.get(pk=pk)
    consignstatus.delete()
    messages.error(request,"Successfully Deleted Consign Status")
    return HttpResponseRedirect(success_url)




def servicecode_list(request, template_name='dashboard/super_admin_dashboard_servicecode.html'):

    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    delivery = ServiceCode.objects.all()
    return render(request, template_name, locals())


DelChoiceSvcCodeMapFormset= modelformset_factory(DelChoiceSvcCodeMap,form=DelChoiceSvcCodeMapForm,can_delete=True, extra=1)
SvcCodeDelZoneMapFormset= modelformset_factory(SvcCodeDelZoneMap,form=SvcCodeDelZoneMapForm,can_delete=True, extra=1)
SvcCodeDelSlotMapFormset = modelformset_factory(SvcCodeDelSlotMap,form=SvcCodeDelSlotMapForm, can_delete=True, extra=1)

def add_servicecode(request,template_name='dashboard/super_admin_dashboard_servicecode_form.html'):
        if not (request.user.is_authenticated and request.user.is_superuser == True):
            return render(request, '404.html')

        success_url = reverse('servicecode_list')
        product_qs = ServiceCode.objects.all()

        if request.method == 'POST':
            form = ServiceCodeForm(request.POST)
            svccode_formset =DelChoiceSvcCodeMapFormset(request.POST,prefix='svccode')
            delzone_formset =SvcCodeDelZoneMapFormset(request.POST,prefix='delzone')
            delslot_formset =SvcCodeDelSlotMapFormset(request.POST,prefix='delslot')





            if form.is_valid() and svccode_formset.is_valid() and delzone_formset.is_valid() and delslot_formset.is_valid():
                with transaction.atomic():
                    product = form.save(commit=False)
                    product.save()
                    for attr_form in svccode_formset:
                        attr = attr_form.cleaned_data
                        if attr:
                            attribute = attr_form.save(commit=False)
                            attribute.svc_code = product
                            attribute.save()

                    for var_form in delzone_formset:
                        var = var_form.cleaned_data
                        if var:
                            var_attribute = var_form.save(commit=False)
                            var_attribute.svc_code = product
                            var_attribute.save()

                    for cat_form in delslot_formset:
                        cat = cat_form.cleaned_data
                        if cat:
                            categories = cat_form.save(commit=False)
                            categories.svc_code = product
                            categories.save()

                return HttpResponseRedirect(success_url)

        else:
            form = ServiceCodeForm()
            svccode_formset =DelChoiceSvcCodeMapFormset(prefix='svccode', queryset=DelChoiceSvcCodeMap.objects.none())
            delzone_formset =SvcCodeDelZoneMapFormset(prefix='delzone', queryset=SvcCodeDelZoneMap.objects.none())
            delslot_formset =SvcCodeDelSlotMapFormset(prefix='delslot', queryset=SvcCodeDelSlotMap.objects.none())
        context = {'product_qs':product_qs,'form':form,'attr_formset':svccode_formset,'variation_att_formset':delzone_formset,'categories_formset':delslot_formset,'title':"Add Serviece Code"}
        return render(request, template_name,context )







def edit_servservicecode(request,pk,template_name='dashboard/super_admin_dashboard_servicecode_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('servicecode_list')
    instance = ServiceCode.objects.get(pk=pk)

    att_insance = DelChoiceSvcCodeMap.objects.filter(svc_code=instance)
    var_instance= SvcCodeDelZoneMap.objects.filter(svc_code=instance)
    cat_instance=SvcCodeDelSlotMap.objects.filter(svc_code=instance)


    if request.method == 'POST':
        form = ServiceCodeForm(request.POST, instance=instance)
        svccode_formset =DelChoiceSvcCodeMapFormset(request.POST,prefix='svccode')
        delzone_formset =SvcCodeDelZoneMapFormset(request.POST,prefix='delzone')
        delslot_formset =SvcCodeDelSlotMapFormset(request.POST,prefix='delslot')


        if form.is_valid() and svccode_formset.is_valid() and delzone_formset.is_valid() and delslot_formset.is_valid():
            with transaction.atomic():
                product = form.save(commit=False)
                product.save()

                for attr_form in svccode_formset:
                    attr = attr_form.cleaned_data
                    if attr.get('id'):
                        if not attr.get('DELETE'):
                            attr_up_dict= attr.copy()
                            attr_up_dict['id']=attr.get('id').id
                            attr_up_dict.pop('DELETE')
                            DelChoiceSvcCodeMap.objects.filter(id=attr.get('id').id).update(**attr_up_dict)
                        else:
                            DelChoiceSvcCodeMap.objects.filter(id=attr.get('id').id).delete()
                    else:
                        if attr.get('code'):
                            attribute = attr_form.save(commit=False)
                            attribute.svc_code = product
                            attribute.save()

                for var_form in delzone_formset:
                    var = var_form.cleaned_data
                    if var.get('id'):
                        if not var.get('DELETE'):
                            var_up_dict= var.copy()
                            var_up_dict['id']=var.get('id').id
                            var_up_dict.pop('DELETE')
                            SvcCodeDelZoneMap.objects.filter(id=var.get('id').id).update(**var_up_dict)
                        else:
                            SvcCodeDelZoneMap.objects.filter(id=var.get('id').id).delete()
                    
                    else:
                        if var.get('del_zone'):
                            var_attribute = var_form.save(commit=False)
                            var_attribute.svc_code = product
                            var_attribute.save()

                for cat_form in delslot_formset:
                    cat = cat_form.cleaned_data
                    if cat.get('id'):
                        if not cat.get('DELETE'):
                            cat_up_dict= cat.copy()
                            cat_up_dict['id']=cat.get('id').id
                            cat_up_dict.pop('DELETE')
                            SvcCodeDelSlotMap.objects.filter(id=cat.get('id').id).update(**cat_up_dict)
                        else:
                            SvcCodeDelSlotMap.objects.filter(id=cat.get('id').id).delete()
                    
                    else:
                        if cat.get('del_slot'):
                            categories = cat_form.save(commit=False)
                            categories.svc_code = product
                            categories.save()


            return HttpResponseRedirect(success_url)

    else:
        form = ServiceCodeForm(instance=instance)
        svccode_formset =DelChoiceSvcCodeMapFormset(prefix='svccode', queryset=att_insance)
        delzone_formset =SvcCodeDelZoneMapFormset(prefix='delzone', queryset=var_instance)
        delslot_formset =SvcCodeDelSlotMapFormset(prefix='delslot', queryset=cat_instance)

    context = {'instance':instance,'form':form,'attr_formset':svccode_formset,'variation_att_formset':delzone_formset,'categories_formset':delslot_formset,'title':"Update Service Code"}
    return render(request, template_name,context )



def delete_servicecode(request, pk,vendor_slug=None):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    else:
        success_url = reverse('servicecode_list')
        product = ServiceCode.objects.get(pk=pk)
        product.delete()
        messages.error(request,"Successfully Deleted Service Code ")
        return HttpResponseRedirect(success_url)




def vendor_dashboard_vendorsvccodechrg(request,vendor_slug, template_name='dashboard/vendor_dashboard_vendorsvccodechrg.html'):
    assert vendor_slug
    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    payment_qs =VendorSvcCodeChrg.objects.filter(vendor=vendor)
    return render(request, template_name, locals())


def add_vendor_vendorsvccodechrg(request,vendor_slug,template_name='dashboard/vendor_dashboard_vendorsvccodechrg_form.html'):
    assert vendor_slug

    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    success_url = reverse('vendor_dashboard_vendorsvccodechrg',kwargs={"vendor_slug":vendor_slug})
    payment_qs =VendorSvcCodeChrg.objects.filter(vendor=vendor)
    instance = None
    if request.method == 'POST':
        form = VendorSvcCodeChrgForm(request.POST,instance=instance)
        if form.is_valid():
            with transaction.atomic():
                # payment_method = form.cleaned_data.get('payment_method')
                obj = form.save(commit=False)
                obj.vendor = vendor
                obj.save()
                form.save()
                # VendorPayOpt.objects.create(vendor=vendor,pay_opt=payment_method)
            return HttpResponseRedirect(success_url)
      
    else:
        form = VendorSvcCodeChrgForm(instance=instance)
    context = {'payment_qs':payment_qs,'form':form,'vendor_slug':vendor_slug,'title':"Add Store Service Code Charges"}
    return render(request, template_name,context )


def edit_vendor_vendorsvccodechrg(request,pk,vendor_slug,template_name='dashboard/vendor_dashboard_vendorsvccodechrg_form.html'):
    # assert vendor_slug

    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    success_url = reverse('vendor_dashboard_vendorsvccodechrg',kwargs={"vendor_slug":vendor_slug})
    instance =VendorSvcCodeChrg.objects.get(pk=pk)

    if request.method == "POST":
        form = VendorSvcCodeChrgForm(request.POST, instance=instance)
        if form.is_valid():
            with transaction.atomic():
                form.save()


                return HttpResponseRedirect(success_url)
    else:
        form = VendorSvcCodeChrgForm(instance=instance)
    context = {'form':form,'vendor_slug':vendor_slug,'title':"Update Store Service Code Charges"}
    return render(request, template_name,context )


def delete_vendor_vendorsvccodechrg(request,pk,vendor_slug):
    assert vendor_slug

    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    success_url = reverse('vendor_dashboard_vendorsvccodechrg',kwargs={"vendor_slug":vendor_slug})
    dl =VendorSvcCodeChrg.objects.get(pk=pk)
    dl.delete()
    messages.error(request,"Successfully Deleted Store Service Code Charges ")
    return HttpResponseRedirect(success_url)

# ----- VendorDelApi formset ----




def vendor_dashboard_vendordelapi(request,vendor_slug, template_name='dashboard/vendor_dashboard_vendordelapi.html'):
    allow_admin_users_only(request)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)

    pay = VendorDelApi.objects.filter(vendor=vendor)

    return render(request, template_name, locals())

# VendorDelApiForm
# VendorDelApiParamForm

VendorDelApiParamFormFormset = modelformset_factory(VendorDelApiParam,form=VendorDelApiParamForm,can_delete=True, extra=1)


def vendor_dashboard_add_vendordelapi(request,vendor_slug,template_name='dashboard/vendor_dashboard_vendordelapi_form.html'):

    allow_admin_users_only(request)

    success_url = reverse('vendor_dashboard_vendordelapi',kwargs={"vendor_slug":vendor_slug})
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    pay = VendorDelApi.objects.filter(vendor=vendor)

    if request.method == 'POST':
        form = VendorDelApiForm(request.POST)
        param_formset =VendorDelApiParamFormFormset(request.POST,prefix='param')
        
        if form.is_valid() and param_formset.is_valid():
            with transaction.atomic():
                # pay_method = form.cleaned_data.get('payment_method')
                payment = form.save(commit=False)
                payment.vendor=vendor
                # payment.payment_method=pay_method
                payment.save()
                for param_form in param_formset:
                    param = param_form.cleaned_data
                    if param:
                        payparam = param_form.save(commit=False)
                        payparam.vendor_del_api = payment
                        payparam.save()

            return HttpResponseRedirect(success_url)
        else:
            print(form.errors)
            print(param_formset.errors)
    else:
        form = VendorDelApiForm()
        param_formset =VendorDelApiParamFormFormset(prefix='param',queryset=VendorDelApiParam.objects.none())
    
    context = {'instance':pay,'vendor_slug':vendor_slug,'form':form,'slab_formset':param_formset,'title':"Add Store Delivery Api"}
    return render(request, template_name,context )



def vendor_dashboard_edit_vendordelapi(request,pk,vendor_slug,template_name='dashboard/vendor_dashboard_vendordelapi_form.html'):
    allow_admin_users_only(request)
    success_url = reverse('vendor_dashboard_vendordelapi',kwargs={"vendor_slug":vendor_slug})
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    instance = VendorDelApi.objects.get(pk=pk)
    param_insance = VendorDelApiParam.objects.filter(vendor_del_api=instance)
    
    if request.method == 'POST':
        form = VendorDelApiForm(request.POST,instance=instance)
        param_formset =VendorDelApiParamFormFormset(request.POST,prefix='param')
   
        if form.is_valid() and param_formset.is_valid():
            with transaction.atomic():
                # pay_method = form.cleaned_data.pop('payment_method')
                vendrdelapi = VendorDelApi.objects.filter(id=pk).update(vendor=vendor,**form.cleaned_data)
                for p_form in param_formset:
                    key_id = p_form.cleaned_data.get('key')
                    if key_id:
                        if p_form.cleaned_data.get('id'):
                            if not p_form.cleaned_data.get('DELETE'):
                                p_up_dict= p_form.cleaned_data.copy()
                                p_up_dict['id']=p_form.cleaned_data.get('id').id
                                p_up_dict.pop('DELETE')
                                VendorDelApiParam.objects.filter(id=p_form.cleaned_data.get('id').id).update(**p_up_dict)
                            else:
                                VendorDelApiParam.objects.filter(id=p_form.cleaned_data.get('id').id).delete()
                        else:
                            s_insta = p_form.save(commit=False)
                            s_insta.vendor_del_api = instance
                            s_insta.save()
            return HttpResponseRedirect(success_url)
        else:
            print(param_formset.errors)

    else:
        form = VendorDelApiForm(instance=instance)
        param_formset =VendorDelApiParamFormFormset(prefix='param',queryset=param_insance)
    context = {'instance':instance,'vendor_slug':vendor_slug,'form':form,'slab_formset':param_formset,'title':"Update Store Delivery Api"}
    return render(request, template_name,context )


def delete_vendor_dashboard_vendordelapi(request,pk,vendor_slug):

    allow_admin_users_only(request)
    
    success_url = reverse('vendor_dashboard_vendordelapi',kwargs={"vendor_slug":vendor_slug})
    instance = VendorDelApi.objects.get(pk=pk)
    vendor = get_object_or_404(Vendor, slug=vendor_slug)

    dl =VendorDelApi.objects.get(pk=pk)
    dl.delete()
    messages.success(request,"Successfully Deleted Store Delivery Api")
    return HttpResponseRedirect(success_url)




def delapikeyname_list(request, template_name= 'dashboard/super_admin_dashboard_deliveryapikeyname.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    consign =   DelApiKeyName.objects.all()
    return render(request, template_name, locals())


def add_delapikeyname(request, template_name='dashboard/super_admin_dashboard_deliveryapikeyname_form.html'):

    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('delapikeyname_list')
    consign = DelApiKeyName.objects.all()
   
    if request.method == 'POST':
        form = DelApiKeyNameForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
      
    else:
        form = DelApiKeyNameForm()
    context = {'consign' : consign, 'form':form,'title':"Add Delivery Api Key Name"}
    return render(request, template_name, context )




def edit_delapikeyname(request,pk,template_name='dashboard/super_admin_dashboard_deliveryapikeyname_form.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('delapikeyname_list')
    instance = DelApiKeyName.objects.get(pk=pk)
    if request.method == "POST":
        form = DelApiKeyNameForm(request.POST, instance=instance)
        if form.is_valid():
            with transaction.atomic():
                form.save()
            return HttpResponseRedirect(success_url)
    else:
        form = DelApiKeyNameForm(instance=instance)
    context = {'form':form,'title':"Update Delivery Api Key Name"}
    return render(request, template_name,context )



def delete_delapikeynam(request, pk):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    success_url = reverse('delapikeyname_list')
    consignstatus = DelApiKeyName.objects.get(pk=pk)
    consignstatus.delete()
    messages.error(request,"Successfully Deleted Delivery Api Key Name")
    return HttpResponseRedirect(success_url)

@attr.s
class UserData(object):
    """docstring for UserData"""
    id = attr.ib()
    username = attr.ib()
    email = attr.ib()
    phone = attr.ib()
    is_active = attr.ib()








def user_data_list(request,vendor_slug, template_name= 'dashboard/vendor_dashboard_usercreation.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_slug, vendor_title, vendor_admin = get_vendor_slug_and_title(request, vendor_slug)
    user_profiles = UserProfile.objects.filter(is_store_emp=True).select_related('user')
    us_pf_dict = {}
    for us_pf in user_profiles:
        us_pf_dict[us_pf.user.id]=us_pf.phone
    vendor_user_data = VendorAdminUser.objects.filter(vendor=vendor, user_id__in=us_pf_dict.keys())
    vendor_users = [vud.user for vud in vendor_user_data ]
    user_data_list =  []
    for ud in vendor_users:
        userdata_obj = UserData(
            id = ud.id,
            username = ud.username,
            email = ud.email,
            is_active = ud.is_active,
            phone = us_pf_dict.get(ud.id,None),
            )
        user_data_list.append(userdata_obj)
    # user_data =   UserProfile.objects.all()

    return render(request, template_name, locals())


def add_user_data(request,vendor_slug, template_name='dashboard/vendor_dashboard_update_user_data.html'):

    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    success_url = reverse('user_data_list' ,kwargs={"vendor_slug":vendor_slug})
    user = User.objects.all()
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    
    if request.method == 'POST':
        form = UserCreateForm2(request.POST)
        if form.is_valid():
            print(form.cleaned_data )
            f = form.cleaned_data 
            with transaction.atomic():
                form_dict = {}
                form_dict['username'] = f['username']
                form_dict['password1'] = f['password']
                form_dict['password2'] = f['password']
                user_form = UserCreateForm(form_dict)
                # user_form = UserCreationForm(form_dict)
                # user_form.is_valid()
                # print(user_form.errors)
                user = user_form.save(commit=False)
                user.is_active = True
                user.is_staff = True
                user.email = f['email']
                user.save()


                # save_user = User.objects.create(username=f['username'], email=f['email'], is_active=True)
                # print(f['password'], "f['password']",save_user)
                # assert False
                # user = User.objects.get(username=f['username'])
                # user.set_password(f['password'])
                save_userprofile = UserProfile.objects.create(user_id = user.id , email=f['email'],phone=f['phone'], is_store_emp=True)
                save_vendor_userprofile = VendorAdminUser.objects.create(vendor=vendor,user=user)

                # save_user.save(force_insert=True)
                # print(save_user, 'bbbbbb')
                # print(save_userprofile, 'bbbbbb')
            return HttpResponseRedirect(success_url)
      
    else:
        form = UserCreateForm2()
    context = {'user' : user, 'form':form, 'vendor_slug' : vendor_slug, 'title':"Add Store Employee"}
    return render(request, template_name, context )




def activate_user(request, pk,vendor_slug):
    success_url = reverse('user_data_list' ,kwargs={"vendor_slug":vendor_slug})
    user = User.objects.get(pk=pk)
    user.is_active = True
    user.save()
    return HttpResponseRedirect(success_url)

def deactivate_user(request, pk,vendor_slug):
    success_url = reverse('user_data_list' ,kwargs={"vendor_slug":vendor_slug})
    user = User.objects.get(pk=pk)
    user.is_active = False
    user.save()
    return HttpResponseRedirect(success_url)

@attr.s
class StoreOrderData(object):
    id = attr.ib()
    phone = attr.ib()
    order_date = attr.ib()
    order_total = attr.ib()
    name = attr.ib(default="")
    staff_name = attr.ib(default="")


def store_purchased_orders(request, vendor_slug, template_name= 'dashboard/store_purchased_orders.html'):
    # if not (request.user.is_authenticated and request.user.is_superuser == True):
    #     return render(request, '404.html')
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    order_list = []
    allow_admin_users_only(request)
    store_orders =   Order.objects.filter(on_store_purchase=True, vendor__slug=vendor_slug)
    for store_order in store_orders:
        order_creator = store_order.order_creators.first()
        order = StoreOrderData(
        id=store_order.id ,
        name=store_order.shipping_name,
        phone=store_order.phone,
        order_date=store_order.order_date,
        order_total=store_order.order_total,
        staff_name=order_creator.staff_name if order_creator else "",
            )
        
        order_list.append(order)


    vendor_title = vendor.title
    return render(request, template_name, locals())

PurchaseItemFormset = formset_factory(PurchaseItemForm, can_delete=True, extra=1)

def purchase_create_order(request, vendor_slug, template_name="dashboard/purchase_create_order_object_form.html"):
    allow_admin_users_only(request)

    vendor = get_object_or_404(Vendor.objects.select_related('state').select_related('state__country'), slug=vendor_slug)
    # success_url = reverse('store_purchased_orders' ,kwargs={"vendor_slug":vendor_slug})

    if request.method == 'POST':
        form = CustomerDataForm(request.POST)
        item_formset = PurchaseItemFormset(request.POST, prefix='item')
        if request.is_ajax():
            if form.is_valid() and item_formset.is_valid():

                # valid_date_range =  validate_date_range(form.cleaned_data, None, fk_rel_model)
                # if  valid_date_range:
                initial_items = {}
                for f in item_formset:
                    # print(f.cleaned_data)
                    data_dict = f.cleaned_data
                    vp_id = data_dict.get('vendor_product_id')
                    bar_code = data_dict.get('bar_code')
                    qty = data_dict.get('quantity')
                    delete = data_dict.get('DELETE')

                    if not delete:
                        if not qty:
                            qty = 1
                        if vp_id:
                            vp = catalog_models.VendorProduct.objects.select_related('product').get(id=vp_id)
                            save_amt = (vp.price_incl_tax - vp.get_discounted_price_incl_tax())*qty
                            print(vp.product.bar_code, vp_id)
                            if vp.id in initial_items.keys():
                                pre_tmp_dict = initial_items.get(vp.id)
                                new_qty = pre_tmp_dict["quantity"]+qty
                                pre_tmp_dict["quantity"] = new_qty 
                                pre_tmp_dict["item_total"] = vp.get_price()*new_qty
                                pre_tmp_dict["item_save"] = (vp.price_incl_tax - vp.get_discounted_price_incl_tax())*new_qty
                                initial_items[vp.id] = pre_tmp_dict
                            else:

                                tmp_dict = {
                                    "bar_code":vp.product.bar_code,
                                    "vendor_product_name":vp.get_title,
                                    "vendor_product_id":vp.id,
                                    "price":vp.price_incl_tax,
                                    "disc_percent":vp.get_discount_percent(),
                                    "quantity":qty,
                                    "item_total":vp.get_price()*qty,
                                    "item_save":save_amt,
                                }
                                initial_items[vp.id] = tmp_dict


                        elif bar_code:
                            vp = catalog_models.VendorProduct.objects.select_related('product').get(product__bar_code=bar_code, vendor__slug=vendor_slug)
                            save_amt = (vp.price_incl_tax - vp.get_discounted_price_incl_tax())*qty
                            print(vp.product.bar_code, vp_id)
                            if vp.id in initial_items.keys():
                                pre_tmp_dict = initial_items.get(vp.id)
                                new_qty = pre_tmp_dict["quantity"]+qty
                                pre_tmp_dict["quantity"] = new_qty 
                                pre_tmp_dict["item_total"] = vp.get_price()*new_qty
                                pre_tmp_dict["item_save"] = (vp.price_incl_tax - vp.get_discounted_price_incl_tax())*new_qty
                                initial_items[vp.id] = pre_tmp_dict
                            else:
                                tmp_dict = {
                                    "bar_code":vp.product.bar_code,
                                    "vendor_product_name":vp.get_title,
                                    "vendor_product_id":vp.id,
                                    "price":vp.price_incl_tax,
                                    "disc_percent":vp.get_discount_percent(),
                                    "quantity":qty,
                                    "item_total":vp.get_price()*qty,
                                    "item_save":save_amt,
                                }
                                initial_items[vp.id] = tmp_dict
                            # initial_items.append(tmp_dict)
                # 098988310
                init_items = list(initial_items.values())
                item_formset = PurchaseItemFormset(initial=init_items, prefix="item")
                item_formset.extra = 1
                context = { 'form':form , 'item_formset': item_formset, 'vendor_slug':vendor_slug }
                tmpl_name = 'dashboard/purchase_create_order_partial_form.html'
                # print("come successfully")
                return render(request, tmpl_name, context)
            else:
                print("error", form.errors, item_formset.errors)
                context = { 'form':form , 'item_formset': item_formset, 'vendor_slug':vendor_slug }
                tmpl_name = 'dashboard/purchase_create_order_partial_form.html'
                # print("come successfully")
                return render(request, tmpl_name, context)


        else:

            if form.is_valid() and item_formset.is_valid():
                item_formset_cleaned_data_list = []
                # staff_name = form.cleaned_data.get('staff_name')
                grand_total = form.cleaned_data.get('grand_total')
                delivery_instructions = form.cleaned_data.get('delivery_instructions')
                transaction_id = form.cleaned_data.get('transaction_id')
                payment_mode = form.cleaned_data.get('payment_mode')
                staff_name = form.cleaned_data.get('staff_name')
                if not grand_total:
                    context = { 'form':form , 'item_formset': item_formset, 'vendor_slug':vendor_slug }
                    return render(request, template_name, context)
                with transaction.atomic():

                    order_obj = Order.objects.create(
                        on_store_purchase=True,
                        shipping_name=form.cleaned_data.get('name'),
                        email=form.cleaned_data.get('email'),
                        phone=form.cleaned_data.get('phone'),
                        order_date=datetime.now(),
                        delivery_date=datetime.now(),
                        transaction_id="abcd",
                        vendor=vendor,
                        del_api_enum="self",
                        shipping_address_1=vendor.addressline1,
                        shipping_country=vendor.state.country.name,
                        shipping_zip=vendor.zipcode,
                        billing_name=form.cleaned_data.get('name'),
                        billing_address_1=vendor.addressline1,
                        billing_country=vendor.state.country.name,
                        billing_zip=vendor.zipcode,
                        ip_address = "not found",
                        delivery_instructions=delivery_instructions,
                        )
                    if request.META.get('REMOTE_ADDR') and request.META.get('REMOTE_ADDR') != '':
                        order_obj.ip_address = request.META.get('REMOTE_ADDR')
                    o_total = 0
                    for item_form in item_formset:
                        item_form_cleaned_data_dict = item_form.cleaned_data
                        vp_id = item_form.cleaned_data.get('vendor_product_id')
                        qty = item_form.cleaned_data.get('quantity')
                        if vp_id:
                            vp = catalog_models.VendorProduct.objects.select_related('product').get(id=vp_id)
                            intra_state_taxes = catalog_models.IntraStateTax.objects.filter(product_id=vp.product_id) \
                                .select_related('tax_class')
                            tax_classes = []
                            if intra_state_taxes:
                                tax_classes = [t.tax_class for t in intra_state_taxes]
                            vp.set_tax_classes(tax_classes)
                            oi = OrderItem()
                            oi.title = vp.product.title
                            oi.quantity = qty
                            oi.vendor_product = vp
                            # create order item for each cart item
                            oi.price_excl_tax = vp.get_price_excl_tax()
                            oi.discount_percent = vp.get_discount_percent()
                            oi.discounted_price = vp.get_discounted_price_excl_tax()
                            oi.order = order_obj

                            oi.tax_class = None
                            oi.tax_class_title = None
                            oi.tax_class_percent = decimal.Decimal(0)
                            # oi.tax_class = vp.get_tax_class()
                            # oi.tax_class_title = vp.get_tax_class_title()
                            # oi.tax_class_percent = vp.get_tax_percent()
                            oi.price = vp.get_price()

                            oi.tax_amount = vp.get_tax_amount()
                            oi.item_total = vp.get_price()*qty
                            o_total += vp.get_price()*qty

                            oi.weight_in_grams = vp.product.get_weight_in_grams()
                            oi.total_weight_in_grams = vp.product.get_weight_in_grams()*qty

                            oi.universal_product_sku = vp.product.get_universal_product_sku()
                            oi.vendor_sku = vp.get_vendor_sku()

                            oi.hsn_code = vp.product.get_hsn_code()
                            oi.hsn_code_title = vp.product.get_hsn_code().title if vp.product.get_hsn_code() else None

                            oi.save()


                            for tax_class, tax_amount in vp.get_tax_split(qty):

                                OrderItemTax.objects.create(order_item = oi , tax_class = tax_class, tax_class_title = tax_class.get_tax_class_title() , tax_class_percent = tax_class.get_tax_percent() , tax_amount = tax_amount)
                    order_obj.order_total = o_total
                    order_obj.save()
                    order_obj.status=Order.SHIPPED
                    order_obj.save()
                    if not staff_name:
                        staff_name = request.user.username
                    StoreOrder.objects.create(order=order_obj, user=request.user, staff_name=staff_name, txn_id=transaction_id, payment_mode=payment_mode)
                success_url = reverse('bill_view' ,kwargs={"vendor_slug":vendor_slug, "pk":order_obj.id})
                return HttpResponseRedirect(success_url)
                        # order_items.append(oi)


            else:
                print(form.errors)
                print(item_formset.errors)

    else:

        form = CustomerDataForm()
        item_formset = PurchaseItemFormset(initial=[], prefix='item')
        item_formset.extra = 1
        context = {'form': form, 'item_formset': item_formset,'vendor_slug':vendor_slug }
        return render(request, template_name, context)

    context = {'form': form, 'item_formset': item_formset,'vendor_slug':vendor_slug}
    return render(request, template_name, context)


def vp_autocomplete(request, vendor_slug):
    if request.is_ajax():
        q = request.GET.get('search')
        # print(request.GET.get('search'))
        queryset = catalog_models.VendorProduct.objects.filter(vendor__slug=vendor_slug, vendor__status='approved', product__title__icontains=q).select_related('product').select_related('vendor')
        vps = list(queryset[:100])
        vp_ids = []
        for vp in vps:
            vp_ids.append(vp.id)
        stock_qs = catalog_models.ProductStockSummary.objects.filter(vendor_product_id__in=vp_ids, quantity__gt=0)
        stock_dict = {}
        for st in stock_qs:
            stock_dict[st.vendor_product_id] = True
        result_list = []
        for vp in vps:
            if stock_dict.get(vp.id, None):
                result_list.append({"label": vp.get_title(), "id": vp.id, "bar_code": vp.product.bar_code})
        data = {
            'result_list': result_list,
        }
        # print("data is",data)
        return JsonResponse(data)

def get_vp_price(request, vendor_slug):
    if request.is_ajax():
        vp_id = request.GET.get('vp_id')
        vp = catalog_models.VendorProduct.objects.get(id=vp_id)
       
        data = {
            'vp_id': vp_id,
            'price': vp.get_price(),
        }
        # print("data is",data)
        return JsonResponse(data)

def bill_view(request, vendor_slug, pk, template_name= 'dashboard/bill_view.html'):
    vendor = get_object_or_404(Vendor, slug=vendor_slug)
    vendor_title = vendor.title
    allow_admin_users_only(request)
    order_id = pk
    order = get_object_or_404(Order, pk=order_id)
    order_items = order.order_items.all()
    tot_qty = 0
    for oi in order_items:
        tot_qty += oi.quantity
    try:
        order_completed=Order.objects.filter(id=order_id,status=Order.SHIPPED)
    except Order.DoesNotExist:
        pass
    invoice = None
    try:
        invoice = Invoice.objects.get(order_id=order_id)


    except Invoice.DoesNotExist:
        # invoice does not yet exist for this order_id

        invoice_number = "%s%s" %(order.order_date.strftime("%d%b%Y%a%I%M%S%p").upper(), order_id) 
        invoice = Invoice.create_from_order(order, request.user,invoice_number)
        messages.add_message(request, messages.SUCCESS, 'Invoice -%s generated successfully !' % invoice.invoice_number)
     


    return render(request, template_name, locals())


def update_vp_stock(request, vendor_slug):
    if request.is_ajax():
        vp_id = request.POST.get('vp_id')
        stock = request.POST.get('stock')
        # print(vp_id, stock, "vp_id - stock")

        try:
            pss_instance = catalog_models.ProductStockSummary.objects.get(vendor_product_id=vp_id)
            # print(pss_instance.quantity, "pss_instance.quantity")
            old_qty = pss_instance.quantity
            pss_instance.quantity =  old_qty + int(stock)
            pss_instance.save()

            StockUpdateUser.objects.create(old_quantity=old_qty,up_quantity=int(stock),productstocksummary=pss_instance, user=request.user)
   
            # print(pss_instance.quantity, "pss_instance.quantity later")
            msg = "Stock for %s is updated with %s " %(pss_instance.vendor_product.product.title, stock)
            data = {
                'pass': 1,
                'msg':msg,
            }
        except Exception as e:
            msg = "Some Error Occured while updating the stock"
            data = {
                'pass': 0,
                'msg':msg,
            }
        
        return JsonResponse(data)