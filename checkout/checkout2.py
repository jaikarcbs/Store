from catalog.models import Vendor, VendorAdminUser
from cart import cart2
from executive.views import calculate_commission_for_executive
from .models import Order, OrderItem,NoStockError , OrderItemTax,OrderPayment,ServiceCode, ConsignStatus,DelChoiceSvcCodeMap,SvcCodeDelSlotMap, OrdCnsgnStatus
from .forms import CheckoutForm,PayPalCheckoutForm
from myecommshop import settings
from django.urls import reverse
import urllib
import uuid
import pdb
import decimal
from django.db import transaction
from customercredit.models import CreditReconciliationSummary
from django.db.models import F
from myutils.decimal_utils import round_decimal
from emailtemplate.models import EmailTemplate
from myecommshop.settings import EMAIL_SUPERADMIN_USER, SITE_URL
from myutils.mail_utils import send_mail_util
from django.template.context import Context, RequestContext
from django.utils import timezone
import threading
import logging
from accounts.models import UserProfile, CustomerCategoryRewardPoint
from coupon.models import CouponUser
from  django.utils.http import urlencode
from company.models import CompanyProfile
logger = logging.getLogger(__name__)
import urllib
from datetime import datetime
import attr
from myutils.geo_code import ShipAddr

class NotEnoughCreditError(Exception):
    pass

# returns the URL from the checkout module for cart


def get_checkout_url(request):
    if request.GET.get('cart_id'):
        cart_id=urllib.unquote(request.GET.get('cart_id'))
        return "%s?%s" % (reverse('checkout'), urlencode({'cart_id' : cart_id}))
    else:
        return reverse('checkout')


# /asdf/?cart_id=....
# request.GET.get('cart_id')

def process_2(request, form_dict):

    checkout_order_list = []

    delivery_option = -1
    shipping_state = None
    payment_method = None
    avail_credit = False
    redeem_reward_points = False
    if 'delivery_option' in form_dict:
        delivery_option = form_dict['delivery_option']
    if 'shipping_state' in form_dict:
        shipping_state = form_dict['shipping_state']
    if 'payment_method' in form_dict:
        payment_method = form_dict['payment_method']
    if 'avail_credit' in form_dict:
        avail_credit = form_dict['avail_credit']
    if 'redeem_reward_points' in form_dict:
        redeem_reward_points = form_dict['redeem_reward_points']
    delivery_choice = None
    delivery_slot = None
    if 'delivery_choice' in form_dict:
        delivery_choice = form_dict['delivery_choice']
    if 'delivery_slot' in form_dict:
        delivery_slot = form_dict['delivery_slot']

    shipaddr = ShipAddr(
        shipping_address_1 = postdata.get('shipping_address_1', None),
        shipping_city_name = postdata.get('shipping_city_name', None),
        shipping_state = postdata.get('shipping_state', None),
        shipping_country = postdata.get('shipping_country', None),
        shipping_zip = postdata.get('shipping_zip', None),
        shipping_address_id = postdata.get('shipping_address_id', None),
        shipping_address_2 = postdata.get('shipping_address_2', None),
        )
    delivery_args = {
                    'svc_code_id':delivery_option,
                    'del_choice_id':delivery_choice,
                    'del_slot_id':delivery_slot,
                    'shipaddr_data':shipaddr
                }
    print(delivery_args)
    coupon_code = form_dict.get('coupon_code', '')

    carts = cart2.get_carts_for_checkout(request, shipping_state=shipping_state, delivery_option_id=delivery_option, avail_credit=avail_credit, payment_method=payment_method, coupon_code=coupon_code, redeem_reward_points=redeem_reward_points, delivery_args=delivery_args)

    # carts = cart2.get_carts_for_checkout(request)
    # print "carts:"
    # print carts
    #
    order = None
    order_items = []
    # same payment transaction_id for all orders in same  cart***
    transaction_id = uuid.uuid1()
    for cart in carts.vendor_carts:

        order, order_items = create_order_2(request, form_dict, transaction_id, cart)
        # update_reward_points(request, order_items)
        checkout_order_list.append({'order_number': order.id, 'message': '', 'transaction_id': transaction_id, 'order': order, 'order_items': order_items, })
    for checkout_order in checkout_order_list:
        curr_order = checkout_order.get('order')
        selected_payment_done = curr_order.is_payment_done
        selected_payment_method = str(curr_order.payment_method)
        balance_payable_by_payment_method = curr_order.balance_payable_by_payment_method


        # print("on click place order -> payement status", selected_payment_done, selected_payment_method)
     # cart2.empty_cart(request)

    used_buy_now_option = False
    buy_now_cart_id = request.GET.get('cart_id', '')
    if buy_now_cart_id:
        used_buy_now_option = True
    # print("cart id is", buy_now_cart_id)

    payment_dict = {
            'payment_method':None,
            'online_pay_type':None,
            'transaction_id':transaction_id,
            'status':None,
            'payment_gateway_ref_id':None,
            'payment_gateway_status':None,
            'payment_gateway_err_code':None,
            'payment_gateway_err_description':None,
            'payment_gateway_tx_ts':transaction_id,
            'payment_gateway_attrs':None,
        }
                
    if not used_buy_now_option:
        if (selected_payment_method == 'net_banking' or selected_payment_method == 'credit_or_debit_card') and selected_payment_done == True:
            # payment_dict.update({'payment_method':OrderPayment.PAYUMONEY,'status':'COMPLETED','payment_gateway_status':'COMPLETED'})
            print("Payment is successful. Your order is placed. Now I can Empty the cart ")
            cart2.empty_cart(request)
        elif selected_payment_method=='cod':
            payment_dict.update({'payment_method':OrderPayment.CASH_ON_DELIVERY,'status':'COMPLETED','payment_gateway_status':'COMPLETED'})
            ord_payment = OrderPayment.objects.create(order=order,**payment_dict)
            print("Payment method is Cash On Delivery. Your order is placed. Now I can Empty the cart ")
            cart2.empty_cart(request)
        elif selected_payment_method not in ['net_banking', 'cod', 'credit_or_debit_card'] and balance_payable_by_payment_method == 0:
            print("no balance amount to pay")
            cart2.empty_cart(request)
        else:
            print("I can not empty the cart unless payment is successful or user discard the cart item.")


    # save profile info for future orders
    if request.user.is_authenticated:
        from accounts import profile
        user_profile = profile.retrieve(request)
        user_profile.email= form_dict['email']
        user_profile.phone= form_dict['phone']
        user_profile.gst_no= form_dict['gst_no']
        user_profile.save()
        # profile.set_2(request, form_dict)

    # send mail to user - can make this as async task
    # if checkout_order_list:
    #     emailTemplates=EmailTemplate.objects.filter(slug__in= ['order-notification', 'order-confirmation'])
    #     emailTemplates_dict= dict([ (tmpl.slug, tmpl) for tmpl in emailTemplates])

    #     data =[]
    #     for result in checkout_order_list:
    #         if 'order_number' in result:
    #             order_number = result['order_number']

    #             order = Order.objects.select_related().filter(id=order_number)[0]
    #             order_items = OrderItem.objects.select_related().filter(order=order)
    #             data.append({'order': order, 'order_items': order_items})

    #             # ctx = RequestContext(request,data)
    #             # message = get_template('checkout/receipt.html').render(ctx)
    #             # msg = EmailMessage('Order confirmation', message, to=[request.user.email], from_email=EMAIL_HOST_USER)
    #             # msg.content_subtype = 'html'
    #             # msg.send()

    #             vendor_admin=VendorAdminUser.objects.select_related().filter(vendor_id=order.vendor_id).first()

    #             email_list=[EMAIL_SUPERADMIN_USER]
    #             if vendor_admin:
    #                 email_list.append(vendor_admin.user.email)
    #             else:
    #                 pass
    #                 #raise or log error saying no vendoradmin for this particular vendor

    #             try:
    #                 send_mail_util('order-notification', emailTemplates_dict, email_list, RequestContext(request, {'order_number':order_number}))
    #             except Exception as e:
    #                 # log errors to log file
    #                 logger.exception("error while sending order notification email.")

    #                 # raise e

    #     try:
    #         send_mail_util('order-confirmation', emailTemplates_dict, [request.user.email], RequestContext(request, {'data': data}))
    #     except Exception as e:
    #         # log errrors to log file
    #         logger.exception("error while sending order confirmation email.")

        # raise e

    return checkout_order_list


def process_order_api(request, form_dict):

    checkout_order_list = []

    delivery_option = -1
    shipping_state = None
    payment_method = None
    avail_credit = False
    redeem_reward_points = False
    if 'delivery_option' in form_dict:
        delivery_option = form_dict['delivery_option']
    if 'shipping_state' in form_dict:
        shipping_state = form_dict['shipping_state']
    if 'payment_method' in form_dict:
        payment_method = form_dict['payment_method']
    if 'avail_credit' in form_dict:
        avail_credit = form_dict['avail_credit']
    if 'redeem_reward_points' in form_dict:
        redeem_reward_points = form_dict['redeem_reward_points']
    delivery_choice = None
    delivery_slot = None
    if 'delivery_choice' in form_dict:
        delivery_choice = form_dict['delivery_choice']
    if 'delivery_slot' in form_dict:
        delivery_slot = form_dict['delivery_slot']
    delivery_args = {
                    'svc_code_id':delivery_option,
                    'del_choice_id':delivery_choice,
                    'del_slot_id':delivery_slot,
                }
    print(delivery_args)

    coupon_code = form_dict.get('coupon_code', '')

    cart_id = form_dict.get('cart_id', '')
# print "cart_id", cart_id

    try:
        carts = cart2.get_carts_for_checkout(request, shipping_state=shipping_state,
                                             delivery_option_id=delivery_option, avail_credit=avail_credit, payment_method=payment_method,
                                             coupon_code=coupon_code, cart_id=cart_id, redeem_reward_points=redeem_reward_points,delivery_args=delivery_args)
    except Exception as e:
        logger.exception("error while getting carts for checkout:")

        # pass
        # print e
    else:
        pass
    finally:
        pass

    # carts = cart2.get_carts_for_checkout(request)
# print "carts:" ,carts

    #
    order = None
    order_items = []
    # same payment transaction_id for all orders in same  cart***
    transaction_id = uuid.uuid1()
    for cart in carts.vendor_carts:
        try:
            order, order_items = create_order_2(request, form_dict, transaction_id, cart)
            # update_reward_points(request, order_items)
            # print("order", order)
            # print "order_items", order_items
            checkout_order_list.append({'order_number': order.id,'payment_method':order.payment_method,'message': '', 'transaction_id': transaction_id, 'order': order, 'order_items': order_items, })
        except NoStockError as e2:
            msg = "Unable to place order. Product -%s does not have sufficient stock." % (e2,)
            logger.exception("error while processing order.%s"%(e2))
            # checkout_errors.append(msg)
            raise NoStockError(e2)
        except Exception as e:
            logger.exception("error while create order:")
            raise Exception(e)
        #     pass
        #     # print e

        # else:
        #     pass
        # finally:
        #     pass
# print "checkout_order_list", checkout_order_list

    # need to uncomment later **************
    # cart2.empty_cart(request)

    # save profile info for future orders
    try:
        if request.user.is_authenticated:
            from accounts import profile
            profile.set_2(request, form_dict)
    except Exception as e:
        logger.exception("error while updating user profile with latest billing shipping info:")
        raise Exception(e)
    #     pass
    #     # print e
    # else:
    #     pass
    # finally:
    #     pass

    # send mail to user - can make this as async task
    # if checkout_order_list:
    #     emailTemplates=EmailTemplate.objects.filter(slug__in= ['order-notification', 'order-confirmation'])
    #     emailTemplates_dict= dict([ (tmpl.slug, tmpl) for tmpl in emailTemplates])

    #     data =[]
    #     for result in checkout_order_list:
    #         if 'order_number' in result:
    #             order_number = result['order_number']

    #             order = Order.objects.select_related().filter(id=order_number)[0]
    #             order_items = OrderItem.objects.select_related().filter(order=order)
    #             data.append({'order': order, 'order_items': order_items})

    #             # ctx = RequestContext(request,data)
    #             # message = get_template('checkout/receipt.html').render(ctx)
    #             # msg = EmailMessage('Order confirmation', message, to=[request.user.email], from_email=EMAIL_HOST_USER)
    #             # msg.content_subtype = 'html'
    #             # msg.send()

    #             vendor_admin=VendorAdminUser.objects.select_related().filter(vendor_id=order.vendor_id).first()

    #             email_list=[EMAIL_SUPERADMIN_USER]
    #             if vendor_admin:
    #                 email_list.append(vendor_admin.user.email)
    #             else:
    #                 pass
    #                 #raise or log error saying no vendoradmin for this particular vendor

    #             try:
    #                 send_mail_util('order-notification', emailTemplates_dict, email_list, RequestContext(request, {'order_number':order_number}))
    #             except Exception as e:
    #                 # log errors to log file
    #                 logger.exception("error while sending order notification email.")

    #                 # raise e

    #     try:
    #         send_mail_util('order-confirmation', emailTemplates_dict, [request.user.email], RequestContext(request, {'data': data}))
    #     except Exception as e:
    #         # log errrors to log file
    #         logger.exception("error while sending order confirmation email.")

        # raise e

    return checkout_order_list


class OrderNotifyThread(threading.Thread):
    # Override Thread's __init__ method to accept the parameters needed:
    def __init__(self, request, order_list):

        self.request = request
        self.order_list = order_list
        threading.Thread.__init__(self)

    def run(self):
        try:
            send_order_notification(self.request, self.order_list)
        except Exception as e:
            # raise
            logger.exception("Error sending order notify email.")
        else:
            pass
        finally:
            pass


def send_order_notification(request, checkout_order_list):
    logger.error("sending order notification")
    # print(checkout_order_list,'cccccc')
    email_list = None
    # send mail to user - can make this as async task
    if checkout_order_list and len(checkout_order_list) > 0:
        # emailTemplates=EmailTemplate.objects.filter(slug__in= ['order-notification', 'order-confirmation'])
        # emailTemplates_dict= dict([ (tmpl.slug, tmpl) for tmpl in emailTemplates])

        for order_dict in checkout_order_list:
            data = []

            if 'order_number' in order_dict:

                order_number = order_dict['order_number']

                order = Order.objects.select_related().filter(id=order_number)[0]
                order_items = OrderItem.objects.select_related().filter(order=order)
                total_items = 0
                total_items_price = decimal.Decimal('0.0')
                company = CompanyProfile.objects.first()
                for item in order_items:
                    total_items +=item.quantity 
                    total_items_price +=item.item_total 
                data.append({'order': order, 'order_items': order_items,'total_items':total_items,'total_items_price':total_items_price,'company':company})

                # ctx = RequestContext(request,data)
                # message = get_template('checkout/receipt.html').render(ctx)
                # msg = EmailMessage('Order confirmation', message, to=[request.user.email], from_email=EMAIL_HOST_USER)
                # msg.content_subtype = 'html'
                # msg.send()


                email_list = []
                if EMAIL_SUPERADMIN_USER:
                    email_list = EMAIL_SUPERADMIN_USER.split(',')

                if settings.ECOMM_COUNTRY == "UK":
                    vendor_admin = VendorAdminUser.objects.select_related().filter(vendor_id=order.vendor_id).first()
                    if vendor_admin :
                        email_list.append(vendor_admin.user.email)
                    else:
                        pass
                        # raise or log error saying no vendoradmin for this particular vendor

                user_name = ""
                user_email = ""
                if request.user.is_authenticated:
                    if request.user.first_name:
                        user_name += request.user.first_name
                    if user_name and request.user.first_name:
                        user_name += " " + request.user.last_name

                    user_email = request.user.email

                elif settings.ECOMM_COUNTRY == "UK" and not request.user.is_authenticated:
                    user_email = order.email
                    user_name += order.shipping_name


                try:
                    logger.error("order confirmation")
                    send_mail_util('mailers_inline_css/order-confirmation.html',
                                   "Order confirmation for order# %s" % (order.id),
                                   [user_email],
                                   request, {'data': data, 'username': user_name, 'SITE_URL': SITE_URL}, email_list)
                except Exception as e:
                    # log errrors to log file
                    logger.exception("error while sending order confirmation email to customer.")
                    # raise e

                try:
                    logger.error("order notification to admin")
                    send_mail_util('mailers_inline_css/order-notification.html', "Order Notification", email_list,
                                   request, {'order_id': order_number, 'username': user_name, 'SITE_URL': SITE_URL})
                except Exception as e:
                    # log errors to log file
                    logger.exception("error while sending order notification email to admins.")
                    # raise e
    else:
        # need to log here - saying that checkout order list is empty !!! ****
        pass


def process(request):

    postdata = request.POST.copy()

    transaction_id = uuid.uuid1()
    order = create_order(request, transaction_id)

    results = {'order_number': order.id, 'message': ''}

    return results

# have to remove this method - it is obsolete


def create_order(request, transaction_id):

    # try:

    with transaction.atomic():
        order = Order()
        checkout_form = CheckoutForm(request.POST, instance=order)
        order = checkout_form.save(commit=False)
        order.transaction_id = transaction_id
        order.ip_address = request.META.get('REMOTE_ADDR')
        order.user = None
        if request.user.is_authenticated:
            order.user = request.user

        order.status = Order.SUBMITTED

        # fetch vendor
        vendor_id = request.session["vendor_id"]
        # vendor_slug = request.session['vendor']
        # vendor = Vendor.objects.get(slug= vendor_slug)

        # attach order to vendor
        order.vendor_id = vendor_id
        order.save()

        # if the order save succeeded
        if order.pk:
            cart_items = cart2.get_cart_items(request)
            for ci in cart_items:
                # pdb.set_trace()
                # create order item for each cart item
                oi = OrderItem()
                oi.order = order
                oi.quantity = ci.quantity
                # now using @property
                oi.price_excl_tax = ci.vendor_product.product.price_excl_tax
                oi.product = ci.vendor_product.product
                oi.tax_class = ci.vendor_product.product.tax_class

                oi.tax_class_percent = decimal.Decimal('0.0')
                if oi.tax_class:
                    oi.tax_class_percent = ci.vendor_product.product.tax_class.tax_percent

                oi.weight_in_grams = ci.vendor_product.product.weight_in_grams

                oi.save()

            # all set, empty cart
            cart2.empty_cart(request)

        # save profile info for future orders
        if request.user.is_authenticated:
            from accounts import profile
            profile.set(request)

    # except Exception as e:
    #   raise e
        # log error -unable to save order. some error occured

    # return the new order object
    return order


def create_order_2(request, form_dict, transaction_id, cart):

    # try:
        #  order fields *****************
        # =================================
        # 'email',
        # 'phone',
        # 'shipping_name',
        # 'shipping_address_1',
        # 'shipping_address_2',
        # 'shipping_city',
        # 'shipping_city_name',
        # 'shipping_state_name',
        # 'shipping_state',
        # 'shipping_country',
        # 'shipping_zip',
        # 'billing_name',
        # 'billing_address_1',
        # 'billing_address_2',
        # 'billing_city',
        # 'billing_city_name',
        # 'billing_state_name',
        # 'billing_state',
        # 'billing_country',
        # 'billing_zip',
        # 'order_date',
        # 'status',
        # 'ip_address',
        # 'user',
        # 'transaction_id',
        # 'vendor',
        # 'vendor_title',
        # 'vendor_state_id',
        # 'payment_method',
        # 'delivery_instructions',
        # 'cash_on_delivery_percent',
        # 'cash_on_delivery_charges',
        # 'shipping_charges_slab_from_gms',
        # 'shipping_charges_slab_to_gms',
        # 'shipping_charges',
        # 'delivery_option',
        # 'delivery_option_title',
        # 'delivery_option_percent',
        # 'delivery_option_charges',
        # 'avail_credit',
        # 'availed_credit_amount',
        # 'entry_tax_percent',
        # 'entry_tax',
        # 'balance_paid_by_payment_method',
        # 'order_total',

        # 'coupon_code',
        # 'coupon',
        # 'coupon_discount_percent',
        # 'coupon_discount_amount',

    order = None
    order_items = []
    with transaction.atomic():
        # import pdb; pdb.set_trace()
        # create a order instance and update from cart
        order = Order()
        # print form_dict

        if settings.ECOMM_COUNTRY == "UK":
            checkout_form = PayPalCheckoutForm(form_dict, instance=order)
        else:
            checkout_form = CheckoutForm(form_dict, instance=order)

        if not checkout_form.is_valid():
            logger.error(checkout_form.errors)
            print(checkout_form.errors)
            raise Exception("error")
        order = checkout_form.save(commit=False)

        # update shipping charges
        order.shipping_charges = cart.shipping_charges
        order.shipping_charges_slab_to_gms = cart.shipping_charges_slab_to_gms
        order.shipping_charges_slab_from_gms = cart.shipping_charges_slab_from_gms
        order.shipping_charges_slab_from_price = cart.shipping_charges_slab_from_price
        order.shipping_charges_slab_to_price = cart.shipping_charges_slab_to_price
        # order.shipping_charge_type = cart.shipping_charge_type

        # update entry tax
        order.entry_tax = cart.entry_tax
        order.entry_tax_percent = cart.entry_tax_percent
        order.entry_tax_amount = cart.entry_tax_amount

        order.avail_credit = cart.can_avail_credit and cart.avail_credit
        # update custommer availed credit amount
        order.availed_credit_amount = cart.availed_credit_amount

        order.redeem_reward_points = cart.can_redeem_reward_points and cart.redeem_reward_points
        order.redeemed_reward_points = cart.redeemed_reward_points
        # balance amt if any paid by one for the payment methods
        order.balance_payable_by_payment_method = cart.balance_payable_by_payment_method

        # final total
        order.order_total = cart.grand_total
        order.paypal_refund_total = cart.grand_total
        order.old_return_total = cart.grand_total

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
            # if settings.ECOMM_COUNTRY == "UK":
            order.delivery_option = None
            # else:
            #     order.delivery_option = cart.delivery_option
            order.delivery_option_percent = cart.delivery_option.percent
            order.delivery_option_title = cart.delivery_option.title
            order.delivery_option_charges = decimal.Decimal(0)
        else:
            # elif delivery_option == '-1':
            order.delivery_option = None
            order.delivery_option_percent = decimal.Decimal(0)
            order.delivery_option_title = form_dict.get('delivery_option_title', None)
            order.delivery_option_charges = decimal.Decimal(0)

        # cart.svc_code_id
        # cart.del_choice_id
        # cart.del_slot_id
        svc_code_instance = None
        delchoicesvccodemap = None
        svccodedelslotmap = None
        consignstatus = None
        # if settings.ECOMM_COUNTRY == "UK":
        # print(cart.svc_code_id,"cart.svc_code_id")
        try:
            svc_code_instance = ServiceCode.objects.get(id=cart.svc_code_id)
        except Exception as e:
            raise Exception("service code is not defined")

        delchoicesvccodemap = None
        if cart.del_choice_id and str(cart.del_choice_id) not in ['-1','-2']:
            try:
                delchoicesvccodemap = DelChoiceSvcCodeMap.objects.get(id=cart.del_choice_id)
            except Exception as e:
                raise Exception("Delivery Choice for this service code is not defined")

        svccodedelslotmap = None
        if cart.del_slot_id and str(cart.del_slot_id) not in ['-1','-2']:
            try:
                svccodedelslotmap = SvcCodeDelSlotMap.objects.get(id=cart.del_slot_id)
            except Exception as e:
                raise Exception("Delivery Slot for this service code is not defined")
        

        try:
            consignstatus = ConsignStatus.objects.get(del_api_enum=svc_code_instance.del_api_enum, milestone_type="st")
        except Exception as e:
            raise Exception("Consignment Status is not defined")
        order.del_api_enum = svc_code_instance.del_api_enum
        order.svc_code = svc_code_instance
        order.del_choice_id = delchoicesvccodemap.del_choice_id if delchoicesvccodemap else None 
        order.del_slot_id = svccodedelslotmap.del_slot_id if svccodedelslotmap else None
        consign_status_instance  = consignstatus
        order.cnsgn_status = consign_status_instance
        order.cnsgn_status_dt = datetime.now()
        order.delivery_option_title = svc_code_instance.title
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
        shipping_state = form_dict.get('shipping_state_back', None)
        if shipping_state:
            order.shipping_state_name = shipping_state.name

        billing_state = form_dict.get('billing_state_back', None)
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

        carrier_code = form_dict.get('carrier_code', None)
        service_code = form_dict.get('service_code', None)
        package_code = form_dict.get('package_code', None)
        used_buy_now_option = form_dict.get('used_buy_now_option',None)
        paypal_auth_id = form_dict.get('paypal_auth_id',None)
        paypal_order_id = form_dict.get('paypal_order_id',None)
        paypal_order_url = form_dict.get('paypal_order_url',None)
        if carrier_code:
            order.carrier_code = carrier_code
        if service_code:
            order.service_code = service_code
        if package_code:
            order.package_code = package_code
        if used_buy_now_option:
            order.used_buy_now_option= used_buy_now_option
        if paypal_auth_id:
            order.paypal_auth_id= paypal_auth_id
        if paypal_order_id:
            order.paypal_order_id= paypal_order_id
        if paypal_order_url:
            order.paypal_order_url= paypal_order_url
        
        order.transaction_id = transaction_id
        order.ip_address = "not found"
        if request.META.get('REMOTE_ADDR') and request.META.get('REMOTE_ADDR') != '':
            order.ip_address = request.META.get('REMOTE_ADDR')
        order.user = None
        if request.user.is_authenticated:
            order.user = request.user

        if settings.ECOMM_COUNTRY == "UK":
            order.status = Order.DRAFT
        else:
            order.status = Order.SUBMITTED

        # update shipping charges
        # order.shipping_charges = cart.shipping_charges
        # order.shipping_charges_slab_to_gms = cart.shipping_charges_slab_to_gms
        # order.shipping_charges_slab_from_gms = cart.shipping_charges_slab_from_gms

        # order.avail_credit = form_dict['avail_credit']
        if cart.can_avail_credit:

            # order.balance_paid_by_payment_method = cart.balance_payable_by_payment_method
            # order.availed_credit_amount = cart.availed_credit_amount

            # reduce from credit summary
            # affected_rows = CreditReconciliationSummary.objects.filter(vendor_id=cart.vendor_id,
            affected_rows = CreditReconciliationSummary.objects.filter(
                                                                       customer=request.user, status=CreditReconciliationSummary.APPROVED,
                                                                       amount__gte=round_decimal(order.availed_credit_amount)).update(
                amount=F('amount') - round_decimal(order.availed_credit_amount))

            if affected_rows == 0:
                # todo: pass enough context here
                raise NotEnoughCreditError()

        # payment_method = form_dict['payment_method']
        # if payment_method == Order.CASH_ON_DELIVERY and cart.balance_payable_by_payment_method > 0:
        #     order.cash_on_delivery_percent = cart.cash_on_delivery_percent
        #     order.cash_on_delivery_charges = cart.cash_on_delivery_charges
        # else:
        #     order.cash_on_delivery_charges = 0
        #     order.cash_on_delivery_percent = 0

        # # attach order to vendor
        # order.vendor_id = cart.vendor_id
        order.save()

        OrdCnsgnStatus.objects.create(order=order,del_api_enum=order.del_api_enum,status=consignstatus,status_dt=order.order_date)
        if cart.coupon:
            CouponUser.objects.create(coupon=cart.coupon,
                                      user=request.user, redeemed_on=timezone.now(), order_id=order.id)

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

            for ci in cart.cart_items:

                # create order item for each cart item
                oi = OrderItem()
                oi.title = ci.vendor_product.product.title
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

                oi.save()

                for tax_class, tax_amount in ci.get_tax_amount_split():

                    OrderItemTax.objects.create(order_item = oi , tax_class = tax_class, tax_class_title = tax_class.get_tax_class_title() , tax_class_percent = tax_class.get_tax_percent() , tax_amount = tax_amount)


                order_items.append(oi)


        calculate_commission_for_executive(request, order)
        # update_reward_points(request, order_items)

    # send order notification to vendoradmin
    return (order, order_items)


# def update_reward_points(request, order_items):
#     user_category = None
#     order = order_items[0].order
#     prof=UserProfile.objects.get(user=request.user)
#     user_category=prof.customer_cat
#     products_in_cust_cat_reward_dict = {}
#     total_reward_points = 0
#     if user_category:
#         products_in_cust_cat = CustomerCategoryRewardPoint.objects.filter(customer_category=user_category).select_related('product')
#         for prd in products_in_cust_cat:
#             products_in_cust_cat_reward_dict[prd.product.id]=prd.reward_points

#     with transaction.atomic():
#         for order_item in order_items:
#             p_id = int(order_item.vendor_product.product.id)
#             p_reward_point = order_item.vendor_product.get_product_reward_point()
#             if p_id in products_in_cust_cat_reward_dict.keys():
#                 p_reward_point = products_in_cust_cat_reward_dict[p_id]

#             earned_reward_points = p_reward_point * order_item.quantity
#             order_item.reward_points = earned_reward_points
#             order_item.save()


def deduct_reward_points(order):
    # in this case if reward points is not available then total will be in negative
    print("you are going to cancel your order hence we deduct your reward points")
    if order.status == 4:
        order_items_qs = OrderItem.objects.filter(order=order, reward_points__gt=0)
        for order_item in order_items_qs:
            order_item.reward_points = 0
            order_item.save()

    # assert False





# def create_order_from_subscription(vendor,subscription_data):
#     # generate transaction id here
#     # subscription_data should contain username and all the products for current oorder
#     # get shipping billing address, service code del options from past records of that username



#     # try:
#         #  order fields *****************
#         # =================================
#         # 'email',
#         # 'phone',
#         # 'shipping_name',
#         # 'shipping_address_1',
#         # 'shipping_address_2',
#         # 'shipping_city',
#         # 'shipping_city_name',
#         # 'shipping_state_name',
#         # 'shipping_state',
#         # 'shipping_country',
#         # 'shipping_zip',
#         # 'billing_name',
#         # 'billing_address_1',
#         # 'billing_address_2',
#         # 'billing_city',
#         # 'billing_city_name',
#         # 'billing_state_name',
#         # 'billing_state',
#         # 'billing_country',
#         # 'billing_zip',
#         # 'order_date',
#         # 'status',
#         # 'ip_address',
#         # 'user',
#         # 'transaction_id',
#         # 'vendor',
#         # 'vendor_title',
#         # 'vendor_state_id',
#         # 'payment_method',
#         # 'delivery_instructions',
#         # 'cash_on_delivery_percent',
#         # 'cash_on_delivery_charges',
#         # 'shipping_charges_slab_from_gms',
#         # 'shipping_charges_slab_to_gms',
#         # 'shipping_charges',
#         # 'delivery_option',
#         # 'delivery_option_title',
#         # 'delivery_option_percent',
#         # 'delivery_option_charges',
#         # 'avail_credit',
#         # 'availed_credit_amount',
#         # 'entry_tax_percent',
#         # 'entry_tax',
#         # 'balance_paid_by_payment_method',
#         # 'order_total',

#         # 'coupon_code',
#         # 'coupon',
#         # 'coupon_discount_percent',
#         # 'coupon_discount_amount',

#     order = None
#     order_items = []
#     with transaction.atomic():
#         # import pdb; pdb.set_trace()
#         # create a order instance and update from cart
#         order = Order()
#         # print form_dict


#        # calculate shipping charges

#         # update shipping charges
#         order.shipping_charges = cart.shipping_charges
#         order.shipping_charges_slab_to_gms = cart.shipping_charges_slab_to_gms
#         order.shipping_charges_slab_from_gms = cart.shipping_charges_slab_from_gms
#         order.shipping_charges_slab_from_price = cart.shipping_charges_slab_from_price
#         order.shipping_charges_slab_to_price = cart.shipping_charges_slab_to_price
#         # order.shipping_charge_type = cart.shipping_charge_type
#         order.balance_payable_by_payment_method = grand_total_amount

#         # update entry tax
#         # order.entry_tax = cart.entry_tax
#         # order.entry_tax_percent = cart.entry_tax_percent
#         # order.entry_tax_amount = cart.entry_tax_amount

#         # order.avail_credit = cart.can_avail_credit and cart.avail_credit
#         # update custommer availed credit amount
#         # order.availed_credit_amount = cart.availed_credit_amount

#         # order.redeem_reward_points = cart.can_redeem_reward_points and cart.redeem_reward_points
#         # order.redeemed_reward_points = cart.redeemed_reward_points
#         # balance amt if any paid by one for the payment methods

#         # final total
#         order.order_total = cart.grand_total
#         order.cash_on_delivery_percent = cart.cash_on_delivery_percent
#         order.cash_on_delivery_charges = cart.cash_on_delivery_charges
#         # order.paypal_refund_total = cart.grand_total
#         # order.old_return_total = cart.grand_total

#         # update cash on delivery details , if payment method  chosen is cash_on_delivery
#         # payment_method = form_dict['payment_method']
#         # if cart.payment_method == Order.CASH_ON_DELIVERY and cart.balance_payable_by_payment_method > 0:
#         # else:
#         #     order.cash_on_delivery_charges = decimal.Decimal(0)
#         #     order.cash_on_delivery_percent = decimal.Decimal(0)

#         # attach order to vendor
#         # update vendor info*******************
#         order.vendor_id = cart.vendor_id
#         order.vendor_title = cart.vendor.title
#         order.vendor_exact_business_name = cart.vendor.exact_business_name
#         order.vendor_state_id = cart.vendor.state_id

#         order.vendor_addressline1 = cart.vendor.addressline1
#         order.vendor_addressline2 = cart.vendor.addressline2
#         order.vendor_city = cart.vendor.city
#         order.vendor_zipcode = cart.vendor.zipcode
#         order.vendor_tin = cart.vendor.tin
#         order.vendor_tan = cart.vendor.tan
#         order.vendor_cst = cart.vendor.cst
#         order.vendor_gst_registration_no = cart.vendor.gst_registration_no
#         # *****************************************
#         # update delivery option
#         # delivery_option = form_dict.get('delivery_option', None)
#         if cart.delivery_option:
#             # if settings.ECOMM_COUNTRY == "UK":
#             order.delivery_option = None
#             # else:
#             #     order.delivery_option = cart.delivery_option
#             order.delivery_option_percent = cart.delivery_option.percent
#             order.delivery_option_title = cart.delivery_option.title
#             order.delivery_option_charges = decimal.Decimal(0)
#         else:
#             # elif delivery_option == '-1':
#             order.delivery_option = None
#             order.delivery_option_percent = decimal.Decimal(0)
#             order.delivery_option_title = form_dict.get('delivery_option_title', None)
#             order.delivery_option_charges = decimal.Decimal(0)

#         # cart.svc_code_id
#         # cart.del_choice_id
#         # cart.del_slot_id
#         svc_code_instance = None
#         delchoicesvccodemap = None
#         svccodedelslotmap = None
#         consignstatus = None
#         # if settings.ECOMM_COUNTRY == "UK":
#         # print(cart.svc_code_id,"cart.svc_code_id")
#         try:
#             svc_code_instance = ServiceCode.objects.get(id=cart.svc_code_id)
#         except Exception as e:
#             raise Exception("service code is not defined")

#         delchoicesvccodemap = None
#         if cart.del_choice_id and str(cart.del_choice_id) not in ['-1','-2']:
#             try:
#                 delchoicesvccodemap = DelChoiceSvcCodeMap.objects.get(id=cart.del_choice_id)
#             except Exception as e:
#                 raise Exception("Delivery Choice for this service code is not defined")

#         svccodedelslotmap = None
#         if cart.del_slot_id and str(cart.del_slot_id) not in ['-1','-2']:
#             try:
#                 svccodedelslotmap = SvcCodeDelSlotMap.objects.get(id=cart.del_slot_id)
#             except Exception as e:
#                 raise Exception("Delivery Slot for this service code is not defined")
        

#         try:
#             consignstatus = ConsignStatus.objects.get(del_api_enum=svc_code_instance.del_api_enum, milestone_type="st")
#         except Exception as e:
#             raise Exception("Consignment Status is not defined")
#         order.del_api_enum = svc_code_instance.del_api_enum
#         order.svc_code = svc_code_instance
#         order.del_choice_id = delchoicesvccodemap.del_choice_id if delchoicesvccodemap else None 
#         order.del_slot_id = svccodedelslotmap.del_slot_id if svccodedelslotmap else None
#         consign_status_instance  = consignstatus
#         order.cnsgn_status = consign_status_instance
#         order.cnsgn_status_dt = datetime.now()
#         order.delivery_option_title = svc_code_instance.title
#         # update shipping city name, billing city name
#         # shipping_city = form_dict.get('shipping_city_back', None)
#         # if shipping_city:
#         #     order.shipping_city_name = shipping_city.name
#         # billing_city = form_dict.get('billing_city_back', None)
#         # if billing_city:
#         #     order.billing_city_name = billing_city.name

#         # order.shipping_city_name = form_dict.get('shipping_city2', None)
#         # order.billing_city_name = form_dict.get('billing_city2', None)
#         order.entry_tax = None
#         order.entry_tax_title = None
#         order.entry_tax_amount = decimal.Decimal(0)
#         order.entry_tax_percent = decimal.Decimal(0)

#         # update shippint state name ,billing sttate name
#         shipping_state = form_dict.get('shipping_state_back', None)
#         if shipping_state:
#             order.shipping_state_name = shipping_state.name

#         billing_state = form_dict.get('billing_state_back', None)
#         if billing_state:
#             order.billing_state_name = billing_state.name

#         if cart.entry_tax:
#             order.entry_tax = cart.entry_tax
#             order.entry_tax_amount = cart.entry_tax_amount
#             order.entry_tax_title = cart.entry_tax.title
#             order.entry_tax_percent = cart.entry_tax.tax_percent
#         else:

#         # update coupon details ****
#         if cart.coupon:
#             order.coupon_code = cart.coupon.coupon_code
#             order.coupon = cart.coupon
#             order.coupon_discount_percent = cart.coupon.discount_percent
#             order.coupon_discount_amount = cart.coupon_discount_amount
#             order.coupon_discount_type = cart.coupon.discount_type
#             order.coupon_applicable_total = cart.coupon_applicable_total

#         carrier_code = form_dict.get('carrier_code', None)
#         service_code = form_dict.get('service_code', None)
#         package_code = form_dict.get('package_code', None)
#         used_buy_now_option = form_dict.get('used_buy_now_option',None)
#         paypal_auth_id = form_dict.get('paypal_auth_id',None)
#         paypal_order_id = form_dict.get('paypal_order_id',None)
#         paypal_order_url = form_dict.get('paypal_order_url',None)
#         if carrier_code:
#             order.carrier_code = carrier_code
#         if service_code:
#             order.service_code = service_code
#         if package_code:
#             order.package_code = package_code
#         if used_buy_now_option:
#             order.used_buy_now_option= used_buy_now_option
#         if paypal_auth_id:
#             order.paypal_auth_id= paypal_auth_id
#         if paypal_order_id:
#             order.paypal_order_id= paypal_order_id
#         if paypal_order_url:
#             order.paypal_order_url= paypal_order_url
        
#         order.transaction_id = transaction_id
#         order.ip_address = "not found"
#         if request.META.get('REMOTE_ADDR') and request.META.get('REMOTE_ADDR') != '':
#             order.ip_address = request.META.get('REMOTE_ADDR')
#         order.user = None
#         if request.user.is_authenticated:
#             order.user = request.user

#         # if settings.ECOMM_COUNTRY == "UK":
#         #     order.status = Order.DRAFT
#         # else:
#         order.status = Order.SUBMITTED

#         # update shipping charges
#         # order.shipping_charges = cart.shipping_charges
#         # order.shipping_charges_slab_to_gms = cart.shipping_charges_slab_to_gms
#         # order.shipping_charges_slab_from_gms = cart.shipping_charges_slab_from_gms

#         # order.avail_credit = form_dict['avail_credit']
#         # if cart.can_avail_credit:

#         #     # order.balance_paid_by_payment_method = cart.balance_payable_by_payment_method
#         #     # order.availed_credit_amount = cart.availed_credit_amount

#         #     # reduce from credit summary
#         #     # affected_rows = CreditReconciliationSummary.objects.filter(vendor_id=cart.vendor_id,
#         #     affected_rows = CreditReconciliationSummary.objects.filter(
#         #                                                                customer=request.user, status=CreditReconciliationSummary.APPROVED,
#         #                                                                amount__gte=round_decimal(order.availed_credit_amount)).update(
#         #         amount=F('amount') - round_decimal(order.availed_credit_amount))

#         #     if affected_rows == 0:
#         #         # todo: pass enough context here
#         #         raise NotEnoughCreditError()

#         # payment_method = form_dict['payment_method']
#         # if payment_method == Order.CASH_ON_DELIVERY and cart.balance_payable_by_payment_method > 0:
#         #     order.cash_on_delivery_percent = cart.cash_on_delivery_percent
#         #     order.cash_on_delivery_charges = cart.cash_on_delivery_charges
#         # else:
#         #     order.cash_on_delivery_charges = 0
#         #     order.cash_on_delivery_percent = 0

#         # # attach order to vendor
#         # order.vendor_id = cart.vendor_id
#         order.save()

#         OrdCnsgnStatus.objects.create(order=order,del_api_enum=order.del_api_enum,status=consignstatus,status_dt=order.order_date)
#         # if cart.coupon:
#         #     CouponUser.objects.create(coupon=cart.coupon,
#         #                               user=request.user, redeemed_on=timezone.now(), order_id=order.id)

#         # order item fields ************
#         # =============
#         # u'id',
#         # 'created',
#         # 'modified',
#         # 'title',
#         # 'vendor_product',
#         # 'quantity',
#         # 'price_excl_tax',
#         # 'discount_percent',
#         # 'discounted_price',
#         # 'order',
#         # 'tax_class',
#         # 'tax_class_title',
#         # 'tax_class_percent',
#         # 'weight_in_grams',
#         # 'tax_amount',
#         # 'item_total',

#         # if the order save succeeded
#         if order.pk:

#             for ci in cart.cart_items:

#                 # create order item for each cart item
#                 oi = OrderItem()
#                 oi.title = ci.vendor_product.product.title
#                 oi.vendor_product = ci.vendor_product
#                 oi.quantity = ci.quantity
#                 oi.price_excl_tax = ci.get_price_excl_tax()
#                 oi.discount_percent = ci.get_discount_percent()
#                 oi.discounted_price = ci.get_discounted_price()
#                 oi.order = order

#                 oi.tax_class = None
#                 oi.tax_class_title = None
#                 oi.tax_class_percent = decimal.Decimal(0)
#                 # oi.tax_class = ci.get_tax_class()
#                 # oi.tax_class_title = ci.get_tax_class_title()
#                 # oi.tax_class_percent = ci.get_tax_percent()
#                 oi.price = ci.get_price()

#                 oi.tax_amount = ci.get_tax_amount()
#                 oi.item_total = ci.get_item_total()

#                 oi.weight_in_grams = ci.get_weight_in_grams()
#                 oi.total_weight_in_grams = ci.get_total_weight_in_grams()

#                 oi.universal_product_sku = ci.get_universal_product_sku()
#                 oi.vendor_sku = ci.get_vendor_sku()

#                 oi.hsn_code = ci.get_hsn_code()
#                 oi.hsn_code_title = ci.get_hsn_code_title()

#                 oi.save()

#                 for tax_class, tax_amount in ci.get_tax_amount_split():

#                     OrderItemTax.objects.create(order_item = oi , tax_class = tax_class, tax_class_title = tax_class.get_tax_class_title() , tax_class_percent = tax_class.get_tax_percent() , tax_amount = tax_amount)


#                 order_items.append(oi)


#         calculate_commission_for_executive(request, order)
#         # update_reward_points(request, order_items)

#     # send order notification to vendoradmin
#     return (order, order_items)
