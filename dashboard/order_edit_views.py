# from checkout.models import FinancialYear
import collections
# import the logging library
import logging

from cart.cart2 import NotEnoughProductStockWithVendorError
from catalog.models import (IntraStateTax, Vendor, VendorAdminUser,
                            VendorProduct)
from checkout.checkout2 import send_order_notification
from checkout.forms import OrderEditDetailForm
from checkout.models import (Order, OrderEdit, OrderEditDetail, OrderItem,
                             ProductStockSummary)
from django.contrib import messages
from django.http import HttpResponseRedirect, JsonResponse
#
# from jsonview.decorators import json_view
# from django.core.context_processors import csrf
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from emailtemplate.models import EmailTemplate
from myecommshop.settings import EMAIL_SUPERADMIN_USER, SITE_URL
from myutils.decimal_utils import round_decimal
from myutils.mail_utils import send_mail_util

from .forms import (OrderDataForm, OrderFinalSummaryFormset,
                    OrderItemDataFormset)
from .order_edit2 import OrderEditTx, make_order_edit_obj, persist_data_to_db
from .views import get_order_and_order_items

# Get an instance of a logger
logger = logging.getLogger(__name__)
# Create your views here.



def autocomplete(request):
    if request.is_ajax():
        q = request.GET.get('search')
        # print(request.GET.get('search'))
        queryset = VendorProduct.objects.filter(vendor__status='approved', product__title__icontains=q).select_related('product').select_related('vendor')
        vps = list(queryset[:100])
        vp_ids = []
        for vp in vps:
            vp_ids.append(vp.id)
        stock_qs = ProductStockSummary.objects.filter(vendor_product_id__in=vp_ids, quantity__gt=0)
        stock_dict = {}
        for st in stock_qs:
            stock_dict[st.vendor_product_id] = True
        result_list = []
        for vp in vps:
            if stock_dict.get(vp.id, None):
                result_list.append({"label": vp.get_title(), "id": vp.id})
        data = {
            'result_list': result_list,
        }
        # print("data is",data)
        return JsonResponse(data)

def get_form_init(form_cleaned_data_dict, item_formset_cleaned_data_list, summ_formset_cleaned_data_list, base_order):

    order_detail = collections.defaultdict(list)
    initial_order_items = []
    initial_order_finals = []

    initial_order = {
        'order_id': form_cleaned_data_dict.get('order_id'),
        'email': form_cleaned_data_dict.get('email'),
        'phone': form_cleaned_data_dict.get('phone'),
        'shipping_name': form_cleaned_data_dict.get('shipping_name'),
        'shipping_address_1': form_cleaned_data_dict.get('shipping_address_1'),
        'shipping_state': form_cleaned_data_dict.get('shipping_state'),
        'shipping_country': form_cleaned_data_dict.get('shipping_country'),
        'shipping_zip': form_cleaned_data_dict.get('shipping_zip'),
        'shipping_address_2': form_cleaned_data_dict.get('shipping_address_2'),
        # 'shipping_city': form_cleaned_data_dict.get('shipping_city'),
        'shipping_city_name': form_cleaned_data_dict.get('shipping_city_name'),
        # 'shipping_state': form_cleaned_data_dict.get('shipping_state'),
        'billing_name': form_cleaned_data_dict.get('billing_name'),
        'billing_address_1': form_cleaned_data_dict.get('billing_address_1'),
        'billing_state': form_cleaned_data_dict.get('billing_state'),
        'billing_country': form_cleaned_data_dict.get('billing_country'),
        'billing_zip': form_cleaned_data_dict.get('billing_zip'),
        'billing_address_2': form_cleaned_data_dict.get('billing_address_2'),
        # 'billing_city': form_cleaned_data_dict.get('billing_city'),
        'billing_city_name': form_cleaned_data_dict.get('billing_city_name'),
        # 'billing_state': form_cleaned_data_dict.get('billing_state'),
        'payment_method': form_cleaned_data_dict.get('payment_method'),
        'coupon_code': form_cleaned_data_dict.get('coupon_code'),  # old data
        'order_total': form_cleaned_data_dict.get('order_total'),  # overall data
        'delivery_option': form_cleaned_data_dict.get('delivery_option'),  # old data
        'billing_address_same_as_shipping_address': form_cleaned_data_dict.get('billing_address_same_as_shipping_address'),
    }

    # coupon_code_on_order_dict = {}
    order_summary = {}
    # for f2 in summ_formset:
    # data_dict2 = f2.cleaned_data

    for summ_formset_dict in summ_formset_cleaned_data_list:
        v_id = summ_formset_dict.get('vendor_id')
        if v_id:
            vendor = Vendor.objects.get(id=v_id)
            order_summary[vendor.id] = {
                'payment_method': str(summ_formset_dict.get('payment_method')),
                'delivery_option': str(summ_formset_dict.get('delivery_option')),
                'shipping_charges': str(summ_formset_dict.get('shipping_charges')),
                'cash_on_delivery_charges': str(summ_formset_dict.get('cash_on_delivery_charges')),
                'availed_credit_amount': str(summ_formset_dict.get('availed_credit_amount')),
                'balance_payable_by_payment_method': str(summ_formset_dict.get('balance_payable_by_payment_method')),
                'coupon_code': str(summ_formset_dict.get('coupon_code')),
                'coupon_discount_amount': str(summ_formset_dict.get('coupon_discount_amount')),
                'order_total': str(summ_formset_dict.get('order_total')),
                'comments': str(summ_formset_dict.get('comments')),
            }
    # for f in formset:
    #     data_dict = f.cleaned_data
    message = None
    for item_formset_dict in item_formset_cleaned_data_list:

        vendor_product_id = item_formset_dict.get('vendor_product_id')
        # print(vendor_product_id)
        if vendor_product_id:
            vendor_product = VendorProduct.objects.get(id=vendor_product_id)
            quantity = int(item_formset_dict.get('quantity'))
            try:
                stock_qs=ProductStockSummary.objects.get(vendor_product = vendor_product)

            except ProductStockSummary.DoesNotExist:
                message = "Vendor -%s does not have enough stock of product -%s" % (vendor_product.vendor.title, vendor_product.product.title)
                # message = NotEnoughProductStockWithVendorError(vendor_product.vendor, vendor_product.product )

            if stock_qs.quantity < quantity:
                # message =  NotEnoughProductStockWithVendorError(vendor_product.vendor, vendor_product.product )
                avail_quantity = stock_qs.quantity
                message = "Vendor -%s does not have enough stock of product -%s. %s is available.  \n Do you want to continue with available quantity?" % (vendor_product.vendor.title, vendor_product.product.title, avail_quantity)
                quantity = avail_quantity

            intra_state_taxes = IntraStateTax.objects.filter(product_id=vendor_product.product_id) \
                .select_related('tax_class')
            tax_classes = []
            if intra_state_taxes:
                tax_classes = [t.tax_class for t in intra_state_taxes]
            vendor_product.set_tax_classes(tax_classes)

            order_detail[vendor_product.vendor.id].append(
                {
                    'vendor_product_name': item_formset_dict.get('vendor_product_name'),
                    'vendor_product_id': item_formset_dict.get('vendor_product_id'),
                    'quantity': quantity,
                    'product_title': vendor_product.product.title,
                    'vendor_title': vendor_product.vendor.title,
                    'price': vendor_product.get_price(),
                    'weight_in_grams': vendor_product.get_product_weight_in_grams(),
                    'total_weight_in_grams': vendor_product.get_total_weight_in_grams(quantity),
                    'item_total': vendor_product.get_item_total(quantity),
                    'discount_percent': vendor_product.get_discount_percent(),
                    'discounted_price': vendor_product.get_discounted_price_excl_tax(),
                    'tax_amount': vendor_product.get_tax_amount(quantity),
                    'delete_item': item_formset_dict.get('delete_item'),
                })


    order_data_list, overall_data = make_order_edit_obj(base_order, order_detail, order_summary, initial_order)

    for vendor_id, order_item in order_detail.items():

        for item in order_item:

            tmp_dict = {
                'vendor_product_name': item.get('vendor_product_name'),
                'vendor_product_id': item.get('vendor_product_id'),
                'quantity': item.get('quantity'),
                'product_title': item.get('product_title'),
                'vendor_title': item.get('vendor_title'),
                # 'price_excl_tax' : item.get('price_excl_tax'),
                'price': item.get('price'),
                'disp_quantity': item.get('quantity'),
                'weight_in_grams': item.get('weight_in_grams'),
                'total_weight_in_grams': item.get('total_weight_in_grams'),
                'item_total': item.get('item_total'),
                'discount_percent': item.get('discount_percent'),
                'discounted_price': item.get('discounted_price'),
                'tax_amount': item.get('tax_amount'),
                'delete_item': item.get('delete_item'),
            }
            initial_order_items.append(tmp_dict)
        # coupon_code = coupon_code_on_order_dict.get('vendor_name')

    for order_data_obj in order_data_list:

        ord_dict = {
            'vendor_name': order_data_obj.vendor_detail_data.vendor_title,
            'vendor_id': order_data_obj.vendor_detail_data.vendor.id,
            'payment_method': order_data_obj.payment_method_data.payment_method,
            'delivery_option': order_data_obj.delivery_option_data.delivery_option,
            'shipping_charges': order_data_obj.shipping_charge_data.shipping_charges,
            'cash_on_delivery_charges': order_data_obj.payment_method_data.cash_on_delivery_charges,
            'availed_credit_amount': 0,
            'balance_payable_by_payment_method': order_data_obj.order_total,
            'coupon_code': order_data_obj.coupon_data.coupon_code,
            'coupon_discount_amount': order_data_obj.coupon_data.coupon_discount_amount,
            'order_total': order_data_obj.order_total,
            'comments': order_data_obj.comments,
        }

        initial_order_finals.append(ord_dict)
    return order_detail, initial_order, initial_order_items, initial_order_finals, overall_data, order_data_list, message


def order_edit(request, order_id, template_name="vendor_order_edit.html"):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')
    order = get_object_or_404(Order.objects.select_related(), pk=order_id)

    order_items_qs = OrderItem.objects.filter(order=order)

    if request.method == 'POST':
        if request.is_ajax():

            form = OrderDataForm(request.POST)
            item_formset = OrderItemDataFormset(request.POST, prefix='item')
            summ_formset = OrderFinalSummaryFormset(request.POST, prefix='summ')
            order_detail = collections.defaultdict(list)
            order_items_list = []

            if form.is_valid() and item_formset.is_valid() and summ_formset.is_valid():
                form_cleaned_data_dict = form.cleaned_data
                item_formset_cleaned_data_list = []
                for item_form in item_formset:
                    item_form_cleaned_data_dict = item_form.cleaned_data
                    item_formset_cleaned_data_list.append(item_form_cleaned_data_dict)

                summ_formset_cleaned_data_list = []
                for summ_form in summ_formset:
                    summ_form_cleaned_data_dict = summ_form.cleaned_data
                    summ_formset_cleaned_data_list.append(summ_form_cleaned_data_dict)

                # review: pass only cleaned_data of form, formset etc
                # form_cleaned_data_dict = form.cleaned_data

                order_detail, initial_order, initial_order_items, initial_order_finals, overall_data, order_data_list, messages = get_form_init(form_cleaned_data_dict, item_formset_cleaned_data_list, summ_formset_cleaned_data_list, order)

                form = OrderDataForm(initial=initial_order)
                item_formset = OrderItemDataFormset(initial=initial_order_items, prefix='item')
                item_formset.extra = 1
                summ_formset = OrderFinalSummaryFormset(initial=initial_order_finals, prefix='summ')
                context = {'form': form, 'item_formset': item_formset, 'summ_formset': summ_formset, 'order': order, 'overall_data': overall_data, 'messages':messages}
                tmpl_name = 'dashboard/order_edit_partial_form.html'
                return render(request, tmpl_name, context)
            else:
                print(form.errors)
                print(item_formset.errors)
                context = {'form': form, 'item_formset': item_formset, 'summ_formset': summ_formset, 'order': order, }
                tmpl_name = 'dashboard/order_edit_partial_form.html'
                return render(request, tmpl_name, context)
        else:
            form = OrderDataForm(request.POST)

            item_formset = OrderItemDataFormset(request.POST, prefix='item')

            summ_formset = OrderFinalSummaryFormset(request.POST, prefix='summ')

            if form.is_valid() and item_formset.is_valid() and summ_formset.is_valid():
                form_cleaned_data_dict = form.cleaned_data
                item_formset_cleaned_data_list = []
                for item_form in item_formset:
                    item_form_cleaned_data_dict = item_form.cleaned_data
                    item_formset_cleaned_data_list.append(item_form_cleaned_data_dict)

                summ_formset_cleaned_data_list = []
                for summ_form in summ_formset:
                    summ_form_cleaned_data_dict = summ_form.cleaned_data
                    summ_formset_cleaned_data_list.append(summ_form_cleaned_data_dict)

                order_detail, initial_order, initial_order_items, initial_order_finals, overall_data, order_data_list, messages = get_form_init(form_cleaned_data_dict, item_formset_cleaned_data_list, summ_formset_cleaned_data_list, order)

                order_edit_id = persist_data_to_db(request, order_data_list, order, overall_data)  # order_edit_data, order, address_data, comments_data)

                success_url = reverse('updated_order_detail', kwargs={'order_edit_id': order_edit_id, 'vendor_slug':order.vendor.slug})
                return HttpResponseRedirect(success_url)
            else:
                print(form.errors)
                print(item_formset.errors)
                print(summ_formset.errors)

    else:
        # GET or any other request
        # review: move to function --make_init_data
        initial_order, initial_order_items, initial_order_finals = make_init_data(order, order_items_qs)
        # review: order_edit_tx
        order_edit_tx = OrderEditTx(
            grand_total=order.order_total,
            original_order_value=order.order_total,
            new_order_value=order.order_total,
            diff_amount=0)

        form = OrderDataForm(initial=initial_order)

        # review: item_formset
        # review: summ_formset
        item_formset = OrderItemDataFormset(initial=initial_order_items, prefix='item')
        item_formset.extra = 1

        summ_formset = OrderFinalSummaryFormset(initial=initial_order_finals, prefix='summ')

        context = {'form': form, 'item_formset': item_formset, 'summ_formset': summ_formset, 'order': order, 'overall_data': order_edit_tx}
        return render(request, template_name, context)

    # form = OrderDataForm()
    # item_formset = OrderItemDataFormset(prefix='item')
    # summ_formset = OrderFinalSummaryFormset(prefix='summ')
    context = {'form': form, 'item_formset': item_formset, 'summ_formset': summ_formset, 'order': order, }
    return render(request, template_name, context)


def make_init_data(order, order_items_qs):
    initial_order_items = []
    initial_order_finals = []
    vendor = order_items_qs[0].vendor_product.vendor
    vendor_name = vendor.title
    vendor_id = vendor.id
    for oi in order_items_qs:
        if oi.quantity:
            item_dict = {
                'vendor_product_name': oi.vendor_product.get_title(),
                'vendor_product_id': oi.vendor_product.id,
                'quantity': oi.quantity,
                'product_title': oi.vendor_product.product.title,
                'vendor_title': oi.vendor_product.vendor.title,
                'price': oi.vendor_product.get_price(),
                'disp_quantity': oi.quantity,
                'weight_in_grams': oi.vendor_product.get_product_weight_in_grams(),
                'total_weight_in_grams': oi.total_weight_in_grams,
                'item_total': oi.item_total,
                'discount_percent': oi.discount_percent,
                'discounted_price': oi.discounted_price,
                'tax_amount': oi.tax_amount,
                'delete_item': False,
            }
            initial_order_items.append(item_dict)

    initial_order = {
        'order_id': order.id,
        'email': order.email,
        'phone': order.phone,
        'shipping_name': order.shipping_name,
        'shipping_address_1': order.shipping_address_1,
        'shipping_state': order.shipping_state,
        'shipping_country': order.shipping_country,
        'shipping_zip': order.shipping_zip,
        'shipping_address_2': order.shipping_address_2,
        # 'shipping_city': order.shipping_city,
        'shipping_city_name': order.shipping_city_name,
        'shipping_state': order.shipping_state,
        'billing_name': order.billing_name,
        'billing_address_1': order.billing_address_1,
        'billing_state': order.billing_state,
        'billing_country': order.billing_country,
        'billing_zip': order.billing_zip,
        'billing_address_2': order.billing_address_2,
        # 'billing_city': order.billing_city,
        'billing_city_name': order.billing_city_name,
        'billing_state': order.billing_state,

        'billing_address_same_as_shipping_address': True if order.shipping_name == order.billing_name else False,
    }

    ord_dict = {
        'vendor_name': vendor_name,
        'vendor_id': vendor_id,
        'payment_method': order.payment_method,
        'delivery_option': order.delivery_option,
        'shipping_charges': order.shipping_charges,
        'cash_on_delivery_charges': order.cash_on_delivery_charges,
        'availed_credit_amount': order.availed_credit_amount,
        'balance_payable_by_payment_method': order.balance_payable_by_payment_method,
        'coupon_code': order.coupon_code,
        'coupon_discount_amount': order.coupon_discount_amount,
        'order_total': order.order_total,
        # 'comments' : None,
    }
    initial_order_finals.append(ord_dict)

    return initial_order, initial_order_items, initial_order_finals


def updated_order_list(request, vendor_slug, template_name='updated_order_list.html'):

    object_list = None
    object_list = OrderEdit.objects.filter(order__vendor__slug=vendor_slug).select_related('order').order_by('modified')
    context = {
        'vendor_slug': vendor_slug,
        'object_list': object_list,
        'object_name': 'Order',
    }
    return render(request, template_name, context)


def updated_order_detail(request, vendor_slug, order_edit_id,  template_name='updated_order_detail.html'):
    object_list = None
    object_list = OrderEditDetail.objects.filter(order_edit__id=order_edit_id).select_related('order')



    context = {
        'order_edit_id': order_edit_id,
        'object_list': object_list,
        'object_name': 'Order Details',
        'vendor_slug':vendor_slug,
    }
    return render(request, template_name, context)


def send_mail_updated_order_detail(request, vendor_slug, order_id, order_edit_id,  template_name='updated_order_detail_mail.html'):
    object_list = None
    object_list = OrderEditDetail.objects.get(order_edit__id=order_edit_id,order__id=order_id)
    order = Order.objects.filter(id=order_id)

    initial={'comments':object_list.comments}
    # order_list = []
    # order_list.append(order_id)
    if request.method =='POST':
        form = OrderEditDetailForm(request.POST)
        if form.is_valid():
            object_list.comments = form.cleaned_data.get('comments')
            object_list.save()

            try:
                send_order_edit_notification(request,order_edit_id, order_id)
                messages.add_message(request, messages.SUCCESS, "You have successfully Sent Mail To Customer! ")
                success_url = reverse('updated_order_detail', kwargs={'order_edit_id': order_edit_id, 'vendor_slug':vendor_slug})
                return HttpResponseRedirect(success_url)

            except Exception as e:
                # raise
                logger.exception("Error sending order edit email.", e)

        else:
            for error in form.errors:
                messages.add_message(request, messages.ERROR, error)
    else:
        form = OrderEditDetailForm(initial=initial)

    context = {
        'form':form,
        'order_id': order_id,
        'object_name': 'Order Details',
        'vendor_slug':vendor_slug,
        'object_list':object_list,
        'order_edit_id':order_edit_id,
    }

    return render(request, template_name, context)


def send_order_edit_notification(request,order_edit_id,order_id):
    logger.error("sending order notification")
    email_list = None
    # send mail to user - can make this as async task
    data = []
    order_edit = OrderEditDetail.objects.get(order_edit__id=order_edit_id, order__id=order_id)
    order = Order.objects.select_related().filter(id=order_id)[0]
    order_items = OrderItem.objects.select_related().filter(order=order)
    data.append({'order':order, 'order_edit':order_edit, 'order_items': order_items, 'order_edit_id':order_edit_id})
    # print(data,'ddddataaaa')

    # ctx = RequestContext(request,data)
    # message = get_template('checkout/receipt.html').render(ctx)
    # msg = EmailMessage('Order confirmation', message, to=[request.user.email], from_email=EMAIL_HOST_USER)
    # msg.content_subtype = 'html'
    # msg.send()

    vendor_admin = VendorAdminUser.objects.select_related().filter(vendor_id=order.vendor_id).first()

    email_list = []
    if EMAIL_SUPERADMIN_USER:

        email_list = EMAIL_SUPERADMIN_USER.split(',')

    if vendor_admin:
        email_list.append(vendor_admin.user.email)
    else:
        pass
        # raise or log error saying no vendoradmin for this particular vendor

    user_name = ""

    if order.user.first_name:
        user_name += order.user.first_name
    if user_name and order.user.first_name:
        user_name += " " + order.user.last_name

    try:
        logger.error("order edit confirmation")
        # if
        send_mail_util('mailers_inline_css/order-confirmation.html',
                       "Order Edit confirmation for order# %s" % (order.id),
                       [order.user.email],
                       request, {'data':data, 'username': user_name, 'SITE_URL': SITE_URL}, email_list)
    except Exception as e:
        # log errrors to log file
        logger.exception("error while sending order edit confirmation email to customer.")
        # raise e

    try:
        logger.error("order edit notification to admin")
        send_mail_util('mailers_inline_css/order-notification.html', "Order Edit Notification", email_list,
                       request, {'order_id': order_id, 'order_edit_id':order_edit_id, 'username': user_name, 'SITE_URL': SITE_URL})
    except Exception as e:
        # log errors to log file
        logger.exception("error while sending order edit notification email to admins.")
        # raise e










# ________________________________________________________________________________________________



# def persist_data_to_db1(request, order_data_list):
#     orders_list = {}
#     with transaction.atomic():
#         cancel_base_order = True
#         for order_data_obj in order_data_list:
#             if base_order.vendor_id == order_data_obj.vendor_detail_data.vendor.id :
#                 cancel_base_order = False
#                 base_order = update_order_record(request, base_order, order_data_obj, base_order)
#                 # if the order save succeeded
#                 if base_order.pk:
#                     orders_list[base_order]={
#                     'coupon_code' : order_data_obj.coupon_data.coupon,
#                     'comments' : order_data_obj.comments,
#                     }
#                     original_order_items_qs = OrderItem.objects.filter(order=base_order)
#                     orginal_order_item_dict = {}
#                     for original_order_item in original_order_items_qs:
#                         orginal_order_item_dict[original_order_item.vendor_product.id] = original_order_item

#                     current_order_item_list =[]
#                     for ord_item in order_data_obj.order_items_data:
#                         current_order_item_list.append(ord_item.vendor_product.id)

#                     for old_item_id, old_item_value in orginal_order_item_dict.items():
#                         if old_item_id not in current_order_item_list:
#                             # removable_item = orginal_order_item_dict[old_item_id]
#                             old_item_value.delete()

#                     for ord_item in order_data_obj.order_items_data:
#                         if ord_item.vendor_product.id in orginal_order_item_dict.keys():
#                             oi = orginal_order_item_dict[ord_item.vendor_product.id]
#                             if ord_item.delete_item:
#                                 oi.delete()
#                                 continue
#                         else:
#                             oi = OrderItem()

#                         oi.title = ord_item.title
#                         oi.vendor_product = ord_item.vendor_product
#                         oi.quantity = ord_item.quantity
#                         oi.price_excl_tax = ord_item.price
#                         oi.discount_percent = ord_item.discount_percent
#                         oi.discounted_price = ord_item.discounted_price
#                         oi.order = base_order
#                         oi.price = ord_item.price
#                         oi.tax_amount = ord_item.tax_amount_sum
#                         oi.item_total = ord_item.item_total
#                         oi.weight_in_grams = ord_item.weight_in_grams
#                         oi.total_weight_in_grams = ord_item.total_weight_in_grams
#                         oi.universal_product_sku = ord_item.universal_product_sku
#                         oi.vendor_sku = ord_item.vendor_sku
#                         oi.hsn_code = ord_item.hsn_code
#                         oi.hsn_code_title = ord_item.hsn_code_title
#                         oi.save()
#                         OrderItemTax.objects.filter(order_item = oi).delete()
#                         for tx in ord_item.tax_class_data:
#                             OrderItemTax.objects.create(order_item = oi , tax_class = tx.tax_class, tax_class_title = tx.tax_class_title , tax_class_percent = tx.tax_class_percent , tax_amount = tx.tax_amount)
#             else:
#                 new_order = Order()
#                 # new_order = update_order_record(request, new_order, order_data_obj, base_order)
#                 # if the order save succeeded
#                 if new_order.pk:
#                     orders_list[new_order]={
#                     'coupon_code' : order_data_obj.coupon_data.coupon,
#                     'comments' : order_data_obj.comments,
#                     }
#                     for ord_item in order_data_obj.order_items_data:
#                         if not ord_item.delete_item:
#                             oi = OrderItem()
#                             oi.title = ord_item.title
#                             oi.vendor_product = ord_item.vendor_product
#                             oi.quantity = ord_item.quantity
#                             oi.price_excl_tax = ord_item.price
#                             oi.discount_percent = ord_item.discount_percent
#                             oi.discounted_price = ord_item.discounted_price
#                             oi.order = new_order
#                             oi.price = ord_item.price
#                             oi.tax_amount = ord_item.tax_amount_sum
#                             oi.item_total = ord_item.item_total
#                             oi.weight_in_grams = ord_item.weight_in_grams
#                             oi.total_weight_in_grams = ord_item.total_weight_in_grams
#                             oi.universal_product_sku = ord_item.universal_product_sku
#                             oi.vendor_sku = ord_item.vendor_sku
#                             oi.hsn_code = ord_item.hsn_code
#                             oi.hsn_code_title = ord_item.hsn_code_title
#                             oi.save()
#                             OrderItemTax.objects.filter(order_item = oi).delete()
#                             for tx in ord_item.tax_class_data:
#                                 OrderItemTax.objects.create(order_item = oi , tax_class = tx.tax_class, tax_class_title = tx.tax_class_title , tax_class_percent = tx.tax_class_percent , tax_amount = tx.tax_amount)
#         # order_edit_insta  = OrderEdit.objects.create(order=base_order,
#         #                             original_order_value = overall_data.original_order_value,
#         #                             new_order_value = overall_data.new_order_value ,
#         #                             diff_amount = overall_data.diff_amount ,
#         #                             )

#         # for order_inst, sum_dict in orders_list.items():

#         #     OrderEditDetail.objects.create(
#         #         comments = sum_dict.get('comments'),
#         #         coupon_code = sum_dict.get('coupon_code'),
#         #         order_edit=order_edit_insta,
#         #         order=order_inst,
#         #         order_value =order_inst.order_total
#         #     )
#         if cancel_base_order:
#             print("cancelling the original order")
#             base_order.status = Order.CANCELLED
#             base_order.save()
#     return order_edit_insta.id





















# def make_order_edit_obj1(base_order,order_detail, order_summary, initial_order):
#     """
#         contact=make_contact_info()
#         shp_addr = make_shp_addr()
#         blg_addr = make_blg_addr()
#         items=make_order_items()
#         order = make_order_obj()
#     """

#     order_data_list = []
#     vendor_ids = order_detail.keys()

#     grand_total = decimal.Decimal(0.00)
#     shipping_charge_slab_qs = ShippingChargesSlab.objects.filter(vendor_shipping_charges_group__vendor__id__in=vendor_ids, vendor_shipping_charges_group__is_active=True).select_related('vendor_shipping_charges_group__vendor')
#     ship_charge_dict = collections.defaultdict(list)
#     for ship_charge in shipping_charge_slab_qs:
#         ship_charge_dict[ship_charge.vendor_shipping_charges_group.vendor.id].append(ship_charge)
#     # same for all orders**********************
#     contact = make_contact_info(initial_order)

#     shipping_address = make_ship_addr(initial_order)

#     billing_address = make_bill_addr(initial_order)

#     # differs for different orders
#     for vendor_id, order_items in order_detail.items():
#         order_summ_data = order_summary.get(vendor_id)

#         total_items_price = decimal.Decimal(0.0)
#         total_order_weight = decimal.Decimal(0.0)
#         order_total = decimal.Decimal(0.0)
#         coupon_applicable_amount = decimal.Decimal(0.0)
#         order_items_data_list = []
#         for order_item in order_items:
#             order_item_obj = make_order_item_obj(order_item)


#             order_items_data_list.append(order_item_obj)

#             if not order_item_obj.delete_item:
#                 total_items_price += order_item_obj.item_total
#                 total_order_weight += order_item_obj.total_weight_in_grams
#                 order_total += order_item_obj.item_total
#             coupon_applicable_amount += order_item_obj.item_total

#         vendor_detail = make_vendor_detail(vendor_id)

#         shipping_charges = make_shipping_charges(vendor_id, total_items_price, total_order_weight, ship_charge_dict)
#         order_total += shipping_charges.shipping_charges

#         delivery_option_obj = make_delivery_option_obj(base_order, total_items_price)
#         order_total += delivery_option_obj.delivery_option_charges

#         coupon_obj = make_coupon_obj(vendor_id, order_summ_data, coupon_applicable_amount)
#         order_total -= coupon_obj.coupon_discount_amount

#         payment_method_obj = make_payment_method_obj(order_summ_data,total_items_price)
#         order_total += payment_method_obj.cash_on_delivery_charges

#         comments = None
#         if order_summ_data:
#             comments = order_summ_data.get('comments')
#         if not comments:
#             comments = None

#         order_data_obj  = OrderObj(
#             # order_id =
#             contact_data = contact,
#             shipping_address_data = shipping_address,
#             billing_address_data = billing_address,
#             payment_method_data = payment_method_obj,
#             coupon_data = coupon_obj,
#             delivery_option_data = delivery_option_obj,#include cash on delivery here
#             shipping_charge_data = shipping_charges,
#             vendor_detail_data = vendor_detail,
#             order_total = round_decimal(order_total),
#             order_items_data = order_items_data_list,
#             comments = comments,
#             )
#         order_data_list.append(order_data_obj)
#         grand_total += order_total
#     diff_amount = abs(base_order.order_total - grand_total)
#     overall_data = OrderEditTx(
#         grand_total = round_decimal(grand_total),
#         original_order_value = round_decimal(base_order.order_total),
#         new_order_value = round_decimal(grand_total),
#         diff_amount = round_decimal(diff_amount),
#         )

#     return order_data_list, overall_data



# def get_form_init1(item_formset_cleaned_data_list):

#     order_detail = collections.defaultdict(list)
#     initial_order_items = []
#     initial_order_finals = []

#     # coupon_code_on_order_dict = {}
#     order_summary = {}

#     message = None
#     for item_formset_dict in item_formset_cleaned_data_list:

#         vendor_product_id = item_formset_dict.get('vendor_product_id')
#         # print(vendor_product_id)
#         if vendor_product_id:
#             vendor_product = VendorProduct.objects.get(id=vendor_product_id)
#             quantity = int(item_formset_dict.get('quantity'))
#             try:
#                 stock_qs=ProductStockSummary.objects.get(vendor_product = vendor_product)

#             except ProductStockSummary.DoesNotExist:
#                 message = "Vendor -%s does not have enough stock of product -%s" % (vendor_product.vendor.title, vendor_product.product.title)
#                 # message = NotEnoughProductStockWithVendorError(vendor_product.vendor, vendor_product.product )

#             if stock_qs.quantity < quantity:
#                 # message =  NotEnoughProductStockWithVendorError(vendor_product.vendor, vendor_product.product )
#                 avail_quantity = stock_qs.quantity
#                 message = "Vendor -%s does not have enough stock of product -%s. %s is available.  \n Do you want to continue with available quantity?" % (vendor_product.vendor.title, vendor_product.product.title, avail_quantity)
#                 quantity = avail_quantity

#             intra_state_taxes = IntraStateTax.objects.filter(product_id=vendor_product.product_id) \
#                 .select_related('tax_class')
#             tax_classes = []
#             if intra_state_taxes:
#                 tax_classes = [t.tax_class for t in intra_state_taxes]
#             vendor_product.set_tax_classes(tax_classes)

#             order_detail[vendor_product.vendor.id].append(
#                 {
#                     'vendor_product_name': item_formset_dict.get('vendor_product_name'),
#                     'vendor_product_id': item_formset_dict.get('vendor_product_id'),
#                     'quantity': quantity,
#                     'product_title': vendor_product.product.title,
#                     'vendor_title': vendor_product.vendor.title,
#                     'price': vendor_product.get_price(),
#                     'weight_in_grams': vendor_product.get_product_weight_in_grams(),
#                     'total_weight_in_grams': vendor_product.get_total_weight_in_grams(quantity),
#                     'item_total': vendor_product.get_item_total(quantity),
#                     'discount_percent': vendor_product.get_discount_percent(),
#                     'discounted_price': vendor_product.get_discounted_price_excl_tax(),
#                     'tax_amount': vendor_product.get_tax_amount(quantity),
#                     'delete_item': item_formset_dict.get('delete_item'),
#                 })


#     order_data_list = make_order_edit_obj1(order_detail )

#     for vendor_id, order_item in order_detail.items():

#         for item in order_item:

#             tmp_dict = {
#                 'vendor_product_name': item.get('vendor_product_name'),
#                 'vendor_product_id': item.get('vendor_product_id'),
#                 'quantity': item.get('quantity'),
#                 'product_title': item.get('product_title'),
#                 'vendor_title': item.get('vendor_title'),
#                 # 'price_excl_tax' : item.get('price_excl_tax'),
#                 'price': item.get('price'),
#                 'disp_quantity': item.get('quantity'),
#                 'weight_in_grams': item.get('weight_in_grams'),
#                 'total_weight_in_grams': item.get('total_weight_in_grams'),
#                 'item_total': item.get('item_total'),
#                 'discount_percent': item.get('discount_percent'),
#                 'discounted_price': item.get('discounted_price'),
#                 'tax_amount': item.get('tax_amount'),
#                 'delete_item': item.get('delete_item'),
#             }
#             initial_order_items.append(tmp_dict)
#         # coupon_code = coupon_code_on_order_dict.get('vendor_name')

#     for order_data_obj in order_data_list:

#         ord_dict = {
#             'vendor_name': order_data_obj.vendor_detail_data.vendor_title,
#             'vendor_id': order_data_obj.vendor_detail_data.vendor.id,
#             'payment_method': order_data_obj.payment_method_data.payment_method,
#             'delivery_option': order_data_obj.delivery_option_data.delivery_option,
#             'shipping_charges': order_data_obj.shipping_charge_data.shipping_charges,
#             'cash_on_delivery_charges': order_data_obj.payment_method_data.cash_on_delivery_charges,
#             'availed_credit_amount': 0,
#             'balance_payable_by_payment_method': order_data_obj.order_total,
#             'coupon_code': order_data_obj.coupon_data.coupon_code,
#             'coupon_discount_amount': order_data_obj.coupon_data.coupon_discount_amount,
#             'order_total': order_data_obj.order_total,
#             'comments': order_data_obj.comments,
#         }

#         initial_order_finals.append(ord_dict)
#     return order_detail, initial_order_items, initial_order_finals, order_data_list, message


# def order_edit2(request, order_id, template_name="order_edit_partial_form2.html"):
#     if not (request.user.is_authenticated and request.user.is_superuser == True):
#         return render(request, '404.html')
#     order = get_object_or_404(Order.objects.select_related(), pk=order_id)

#     order_items_qs = OrderItem.objects.filter(order=order)

#     if request.method == 'POST':
#         if request.is_ajax():

#             item_formset = OrderItemDataFormset(request.POST, prefix='item')
#             order_detail = collections.defaultdict(list)
#             order_items_list = []

#             if item_formset.is_valid():
#                 item_formset_cleaned_data_list = []
#                 for item_form in item_formset:
#                     item_form_cleaned_data_dict = item_form.cleaned_data
#                     item_formset_cleaned_data_list.append(item_form_cleaned_data_dict)



#                 # review: pass only cleaned_data of form, formset etc
#                 # form_cleaned_data_dict = form.cleaned_data

#                 order_detail, initial_order_items, initial_order_finals, order_data_list, messages = get_form_init1(form_cleaned_data_dict, item_formset_cleaned_data_list, summ_formset_cleaned_data_list, order)

#                 item_formset = OrderItemDataFormset(initial=initial_order_items, prefix='item')
#                 item_formset.extra = 1
#                 context = {'item_formset': item_formset, 'messages':messages}
#                 tmpl_name = 'dashboard/order_edit_partial_form2.html'
#                 return render(request, tmpl_name, context)
#             else:
#                 print(item_formset.errors)
#                 context = {'item_formset': item_formset }
#                 tmpl_name = 'dashboard/order_edit_partial_form2.html'
#                 return render(request, tmpl_name, context)
#         else:

#             item_formset = OrderItemDataFormset(request.POST, prefix='item')


#             if item_formset.is_valid() :
#                 item_formset_cleaned_data_list = []
#                 for item_form in item_formset:
#                     item_form_cleaned_data_dict = item_form.cleaned_data
#                     item_formset_cleaned_data_list.append(item_form_cleaned_data_dict)


#                 order_detail, initial_order_items, initial_order_finals, order_data_list, messages = get_form_init1(item_formset_cleaned_data_list)
#                 order_edit_id = persist_data_to_db1(request, order_data_list)  # order_edit_data, order, address_data, comments_data)

#                 success_url = reverse('updated_order_detail', kwargs={'order_edit_id': order_edit_id, 'vendor_slug':order.vendor.slug})
#                 return HttpResponseRedirect(success_url)
#             else:
#                 print(item_formset.errors)

#     else:
#         # GET or any other request
#         # review: move to function --make_init_data
#         initial_order, initial_order_items, initial_order_finals = make_init_data1(order, order_items_qs)
#         # review: order_edit_tx




#         # review: item_formset
#         # review: summ_formset
#         item_formset = OrderItemDataFormset(initial=initial_order_items, prefix='item')
#         item_formset.extra = 1


#         context = {'item_formset': item_formset, }
#         return render(request, template_name, context)

#     # form = OrderDataForm()
#     # item_formset = OrderItemDataFormset(prefix='item')
#     # summ_formset = OrderFinalSummaryFormset(prefix='summ')
#     context = {'item_formset': item_formset}
#     return render(request, template_name, context)


# def make_init_data1(order_items_qs):
#     initial_order_items = []
#     initial_order_finals = []
#     vendor = order_items_qs[0].vendor_product.vendor
#     vendor_name = vendor.title
#     vendor_id = vendor.id
#     for oi in order_items_qs:
#         if oi.quantity:
#             item_dict = {
#                 'vendor_product_name': oi.vendor_product.get_title(),
#                 'vendor_product_id': oi.vendor_product.id,
#                 'quantity': oi.quantity,
#                 'product_title': oi.vendor_product.product.title,
#                 'vendor_title': oi.vendor_product.vendor.title,
#                 'price': oi.vendor_product.get_price(),
#                 'disp_quantity': oi.quantity,
#                 'weight_in_grams': oi.vendor_product.get_product_weight_in_grams(),
#                 'total_weight_in_grams': oi.total_weight_in_grams,
#                 'item_total': oi.item_total,
#                 'discount_percent': oi.discount_percent,
#                 'discounted_price': oi.discounted_price,
#                 'tax_amount': oi.tax_amount,
#                 'delete_item': False,
#             }
#             initial_order_items.append(item_dict)


#     return  initial_order_items



def order_item_list(request, template_name= 'dashboard/super_admin_dashboard_order_item.html'):
    if not (request.user.is_authenticated and request.user.is_superuser == True):
        return render(request, '404.html')

    order_item =   OrderItem.objects.all()
    vendor_title = 'User Store'
    return render(request, template_name, locals())


