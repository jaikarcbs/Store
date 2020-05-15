import uuid

from django.db import transaction

from dental_labs.forms import CheckoutForm
from dental_labs.models import Order, Lab, OrderItem, LabService, ChatRoom
import logging

logger = logging.getLogger(__name__)


def process_order_api(request, form_dict, labservice_id):

    checkout_order_list = []

    shipping_state = None
    if 'shipping_state' in form_dict:
        shipping_state = form_dict['shipping_state']

    order = None
    order_items = []
    # same payment transaction_id for all orders in same  cart***
    transaction_id = uuid.uuid1()
    try:
        labservice = LabService.objects.filter(id=labservice_id)
        lab_id = labservice.values('lab_id')
        lab_id = lab_id[0]['lab_id']
        order, order_items = create_order(request, form_dict, transaction_id, lab_id, labservice_id)
        # print "order", order
        # print "order_items", order_items
        checkout_order_list.append({'order_number': order.id, 'message': '', 'transaction_id': transaction_id, 'order': order, 'order_items': order_items, })
    except Exception as e:
        logger.exception("error while create order:")
        pass
        # print e

    else:
        pass
    finally:
        pass

    # save profile info for future orders
    try:
        if request.user.is_authenticated:
            from accounts import profile
            profile.set_2(request, form_dict)
    except Exception as e:
        logger.exception("error while updating user profile with latest billing shipping info:")
        pass
        # print e
    else:
        pass
    finally:
        pass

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
    #             msg = EmailMessage('Order confirmation', message, to=[request.user.email],
    #                                from_email=EMAIL_HOST_USER)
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
    #                 send_mail_util('order-notification', emailTemplates_dict, email_list,
    #                                RequestContext(request, {'order_number':order_number}))
    #             except Exception as e:
    #                 # log errors to log file
    #                 logger.exception("error while sending order notification email.")

    #                 # raise e

    #     try:
    #         send_mail_util('order-confirmation', emailTemplates_dict, [request.user.email],
    #                        RequestContext(request, {'data': data}))
    #     except Exception as e:
    #         # log errrors to log file
    #         logger.exception("error while sending order confirmation email.")

        # raise e

    return checkout_order_list


def create_order(request, form_dict, transaction_id, lab_id, labservice_id):

    order = None
    order_items = []
    with transaction.atomic():
        # import pdb; pdb.set_trace()
        # create a order instance and update from cart
        order = Order()
        # print form_dict

        checkout_form = CheckoutForm(form_dict, instance=order)

        if not checkout_form.is_valid():
            logger.error(checkout_form.errors)
            raise Exception("error")
        order = checkout_form.save(commit=False)

        # attach order to lab
        # update lab info*******************
        lab = Lab.objects.get(id=lab_id)
        order.lab_id = lab.id
        order.lab_title = lab.title
        order.lab_state_id = lab.state_id

        order.lab_address_line1 = lab.address_line1
        order.lab_address_line2 = lab.address_line2
        order.lab_city = lab.city
        order.lab_zipcode = lab.zipcode
        order.lab_gst_registration_no = lab.gst_registration_no
        # *****************************************
        shipping_state = form_dict.get('shipping_state_back', None)
        if shipping_state:
            order.shipping_state_name = shipping_state.name

        billing_state = form_dict.get('billing_state_back', None)
        if billing_state:
            order.billing_state_name = billing_state.name

        order.transaction_id = transaction_id
        order.ip_address = request.META.get('REMOTE_ADDR')
        order.user = None
        if request.user.is_authenticated:
            order.user = request.user

        order.status = Order.PENDING
        # print order.email, order.phone, order.user, order.status, order.shipping_name, order.shipping_address_1,
        # order.shipping_address_2, order.billing_name, order.billing_address_1, order.billing_address_2,
        # order.shipping_state, order.shipping_zip, order.shipping_country, order.billing_state, order.billing_zip,
        # order.billing_country, order.ip_address, order.transaction_id
        order.save()

        # if the order save succeeded
        if order.pk:
            # create order item for each cart item
            item = LabService.objects.get(id=labservice_id)
            oi = OrderItem()
            oi.title = item.title()
            oi.lab_service = item
            oi.order = order

            oi.save()

            create_chat_room(request, order, lab)
            order_items.append(oi)

    # send order notification to labadmin
    return order, order_items


def create_chat_room(request, order, lab):
    chat_room = ChatRoom()
    chat_room.order = order
    chat_room.user = request.user
    chat_room.lab = lab
    chat_room.status = chat_room.ACTIVE
    chat_room.save()
