import json
import logging

import requests
from django.core.serializers.json import DjangoJSONEncoder

from checkout.models import OrderItem, Shipment
from myecommshop import settings
from accounts.models import SmsConfig
logger = logging.getLogger(__name__)
from rest_framework import status
from random import randint

def get_sms_params():
    sms_param_dict = {}
    sms_config = None
    try:
        sms_config = SmsConfig.objects.filter(is_active=True).first()
    except SmsConfig.DoesNotExists:
            logger.exception( "Please configure sms")
    if sms_config:
        sms_params = sms_config.sms_params.all()

        for sms_param in sms_params:
            sms_param_dict[sms_param.key]=sms_param.value
    return sms_param_dict

class SendMessage:

    def __init__(self):
         # dynamic
        params = get_sms_params()
        self.sms_url = params.get('provider_url')
        self.key = params.get('key')
        self.routeid  = params.get('routeid')
        self.type  = params.get('type')
        self.contacts  = params.get('contacts')
        self.senderid  = params.get('senderid')

        # Msg91
        # self.single_sms_url = "https://api.msg91.com/api/sendhttp.php"
        # self.bulk_sms_url = "https://api.msg91.com/api/v2/sendsms"
        # self.AUTHKEY = settings.MSG91_AUTHKEY
        # self.COUNTRY_IN = settings.MSG91_COUNTRY_IN
        # self.SENDER = settings.MSG91_SENDER
        # self.ROUTE = settings.MSG91_ROUTE
        # self.headers = {
        #     'authkey': settings.MSG91_AUTHKEY,
        #     'Content-Type': "application/json"
        # }


    def send(self,numbers, message):
        try:
            sms_url = "%s?" %self.sms_url
            # print(sms_url)
            data = {'key':self.key, 'routeid':self.routeid, 'type':self.type,'contacts':numbers, 'senderid':self.senderid,'msg':message}

            r = requests.get(sms_url, params=data) 

            # print(r)
            return r
        except Exception as e:
            logger.exception(e)
            # return e


    def send_otp(self, number):
        otp = randint(100000, 999999)
        mobile = number
        otp_message = "Dear Customer, %s is your OTP(One Time Password) to authenticate your mobile number to %s . Please Do not share it with anyone." %(otp, settings.SITE_NAME)
        
        try:
            r = self.send(mobile, otp_message)
            status_code = status.HTTP_200_OK
        except Exception as e:
            status_code = status.HTTP_400_BAD_REQUEST
            
        return status_code, otp
            

    # def resend_otp(self, number):
    #     pass

    # def verify_otp(self, number):
    #     pass



    # def send(self, mobiles, message):
    #     try:
    #         query_params = {
    #             "sender": self.SENDER,
    #             "route": self.ROUTE,
    #             "mobiles": mobiles,
    #             "authkey": self.AUTHKEY,
    #             "country": self.COUNTRY_IN,
    #             "message": message
    #         }

    #         response = requests.get(self.single_sms_url, params=query_params)
    #         self.data = response.content
    #         # self.data = json.loads(response.content)
    #     except Exception as e:
    #         logger.exception(e)

    def send_bulk(self, mobiles_list, message_list):
        self.SENDER = "DEALNM"
        payload = {
            "sender": self.SENDER,
            "route": self.ROUTE,
            "country": self.COUNTRY_IN,
            "sms": []
        }
        for msg in message_list:
            payload["sms"].append(
                {
                    "message": msg,
                    "to": [
                        mobiles_list
                    ]
                }
            )

        try:
            response = requests.post(self.bulk_sms_url, data=json.dumps(payload, cls=DjangoJSONEncoder),
                                     headers=self.headers)
            self.data = response.content
            # self.data = json.loads(response.content)
        except Exception as e:
            logger.exception("%s" % e.message)


def send_sms_response_for_orders(request, response, orders):
    mobiles = request.user.userprofile.phone
    username = ""

    if request.user.first_name:
        username = str(request.user.first_name)
    elif request.user.last_name:
        username = str(request.user.last_name)

    for order in orders:
        try:
            message = ''
            order_items = OrderItem.objects.select_related('order').filter(order=order)
            if response == 'success':
                if len(order_items) == 1:
                    if len(str(order_items.first().title)) > 26:
                        prd_name = str(order_items.first().title)[:24] + "..."
                    else:
                        prd_name = str(order_items.first().title)

                    message = "Hi %s!, Thank you for your order of \"%s\" with %s." \
                              " We are processing it and will update the tracking details." \
                              " Thanks for choosing %s." \
                              % (username, prd_name,settings.SITE_NAME , settings.SITE_NAME)

                elif len(order_items) == 2:
                    if len(str(order_items.first().title)) > 26:
                        prd_name1 = str(order_items.first().title)[:24] + "..."
                    else:
                        prd_name1 = str(order_items.first().title)
                    if len(str(order_items.last().title)) > 26:
                        prd_name2 = str(order_items.last().title)[:24] + "..."
                    else:
                        prd_name2 = str(order_items.last().title)

                    message = "Hi %s!, Thank you for your order of \"%s\" and \"%s\" with %s." \
                              " We are processing it and will update the tracking details." \
                              " Thanks for choosing %s." \
                              % (username, prd_name1, prd_name2, settings.SITE_NAME, settings.SITE_NAME)

                elif len(order_items) > 2:
                    if len(str(order_items.first().title)) > 26:
                        prd_name1 = str(order_items.first().title)[:24] + "..."
                    else:
                        prd_name1 = str(order_items.first().title)
                    if len(str(order_items[1].title)) > 26:
                        prd_name2 = str(order_items[1].title)[:24] + "..."
                    else:
                        prd_name2 = str(order_items[1].title)

                    message = "Hi %s!, Thank you for your order of \"%s\" and \"%s\" and others with %s." \
                              " We are processing it and will update the tracking details." \
                              " Thanks for choosing %s." \
                              % (username, prd_name1, prd_name2, settings.SITE_NAME,settings.SITE_NAME)

            elif response == 'failure':
                message = "Hi %s!, we regret to inform you that the we have not received the amount." \
                          " Please check with your bank." % username

            elif response == 'cancel':
                if len(order_items) == 1:
                    if len(str(order_items.first().title)) > 26:
                        prd_name = str(order_items.first().title)[:24] + "..."
                    else:
                        prd_name = str(order_items.first().title)

                    message = "Hi %s! your order for \"%s\"" \
                              " is cancelled. We look forward for new order." \
                              % (username, prd_name)

                elif len(order_items) == 2:
                    if len(str(order_items.first().title)) > 26:
                        prd_name1 = str(order_items.first().title)[:24] + "..."
                    else:
                        prd_name1 = str(order_items.first().title)
                    if len(str(order_items.last().title)) > 26:
                        prd_name2 = str(order_items.last().title)[:24] + "..."
                    else:
                        prd_name2 = str(order_items.last().title)

                    message = "Hi %s! your order for \"%s\" and \"%s\" is cancelled." \
                              " We look forward for new order." \
                              % (username, prd_name1, prd_name2)

                elif len(order_items) > 2:
                    if len(str(order_items.first().title)) > 26:
                        prd_name1 = str(order_items.first().title)[:24] + "..."
                    else:
                        prd_name1 = str(order_items.first().title)
                    if len(str(order_items[1].title)) > 26:
                        prd_name2 = str(order_items[1].title)[:24] + "..."
                    else:
                        prd_name2 = str(order_items[1].title)

                    message = "Hi %s! your order for \"%s\" and \"%s\" and others is cancelled." \
                              " We look forward for new order." \
                              % (username, prd_name1, prd_name2)

            if message is not None and message is not '':
                SendMessage().send(mobiles, message)

        except Exception as e:
            logger.exception("error while sending payment response message to customer : " + e.message)


def send_sms_response_for_shipment_status(shipment, reason_code_number):
    notification_message_list = {}
    order = shipment.order

    if shipment.shipment_type == Shipment.FORWARD:
        order_items = OrderItem.objects.prefetch_related('vendor_product', 'order', 'tax_class', 'hsn_code') \
            .select_related('order').filter(order=order)

        tracking_or_waybill_no = shipment.trackingorwaybill.tracking_or_waybill_no

        if len(order_items) == 1:
            if len(str(order_items.first().title)) > 26:
                prd_name = str(order_items.first().title)[:24] + "..."
            else:
                prd_name = str(order_items.first().title)

            notification_message_list = {
                '002': "Shipped: Your example-store package with \"%s\" has been shipped. Shipment no.%s."
                       " Track at ecomexpress.in/tracking/?awb_field=%s" %
                       (prd_name, tracking_or_waybill_no, tracking_or_waybill_no),
                '006': "Out for Delivery: Your example-store Package with \"%s\" will be delivered today. Shipment no.%s."
                       " Track at ecomexpress.in/tracking/?awb_field=%s" %
                       (prd_name, tracking_or_waybill_no, tracking_or_waybill_no),
                '999': "Delivered: Your example-store package with \"%s\" has been delivered. Thank you. Team example-store." %
                       prd_name,
                '204': "Delivered: Your example-store package with \"%s\" has been delivered. Thank you. Team example-store." %
                       prd_name,
                '213': "Next day delivery: Your example-store Package with \"%s\" has been rescheduled to be delivered "
                       "tomorrow." % prd_name,
                '221': "Refused to accept: Your example-store package with \"%s\" has been marked \"refused to accept\"." %
                       prd_name,
                '227': "Premises closed: Your example-store package with \"%s\" is not delivered today as the premises were "
                       "closed. Our team will reattempt to delivery tomorrow." % prd_name,
                '331': "Requested for future delivery: Your example-store package with \"%s\" will be delivered in the next "
                       "scheduled day as per your request." % prd_name,
            }

        elif len(order_items) == 2:
            if len(str(order_items.first().title)) > 26:
                prd_name1 = str(order_items.first().title)[:24] + "..."
            else:
                prd_name1 = str(order_items.first().title)
            if len(str(order_items.last().title)) > 26:
                prd_name2 = str(order_items.last().title)[:24] + "..."
            else:
                prd_name2 = str(order_items.last().title)

            notification_message_list = {
                '002': "Shipped: Your example-store package with \"%s\" and \"%s\" has been shipped. Shipment no.%s."
                       " Track at ecomexpress.in/tracking/?awb_field=%s" %
                       (prd_name1, prd_name2, tracking_or_waybill_no, tracking_or_waybill_no),
                '006': "Out for Delivery: Your example-store Package with \"%s\" and \"%s\" will be delivered today. "
                       "Shipment no.%s. Track at ecomexpress.in/tracking/?awb_field=%s" %
                       (prd_name1, prd_name2, tracking_or_waybill_no, tracking_or_waybill_no),
                '999': "Delivered: Your example-store package with \"%s\" and \"%s\" has been delivered. Thank you. Team "
                       "example-store." % (prd_name1, prd_name2),
                '204': "Delivered: Your example-store package with \"%s\" and \"%s\" has been delivered. Thank you. "
                       "Team example-store." % (prd_name1, prd_name2),
                '213': "Next day delivery: Your example-store Package with \"%s\" and \"%s\" has been rescheduled to be "
                       "delivered tomorrow." % (prd_name1, prd_name2),
                '221': "Refused to accept: Your example-store package with \"%s\" and \"%s\" has been marked "
                       "\"refused to accept\"." % (prd_name1, prd_name2),
                '227': "Premises closed: Your example-store package with \"%s\" and \"%s\" is not delivered today as the "
                       "premises were closed. Our team will reattempt to delivery tomorrow." % (prd_name1, prd_name2),
                '331': "Requested for future delivery: Your example-store package with \"%s\" and \"%s\" will be delivered "
                       "in the next scheduled day as per your request." % (prd_name1, prd_name2),
            }

        elif len(order_items) > 2:
            if len(str(order_items.first().title)) > 26:
                prd_name1 = str(order_items.first().title)[:24] + "..."
            else:
                prd_name1 = str(order_items.first().title)
            if len(str(order_items[1].title)) > 26:
                prd_name2 = str(order_items[1].title)[:24] + "..."
            else:
                prd_name2 = str(order_items[1].title)

            notification_message_list = {
                '002': "Shipped: Your example-store package with \"%s\" and \"%s\" and others has been shipped. Shipment "
                       "no.%s.  Track at ecomexpress.in/tracking/?awb_field=%s" %
                       (prd_name1, prd_name2, tracking_or_waybill_no, tracking_or_waybill_no),
                '006': "Out for Delivery: Your example-store Package with \"%s\" and \"%s\" and others will be delivered "
                       "today. Shipment no.%s. Track at ecomexpress.in/tracking/?awb_field=%s" %
                       (prd_name1, prd_name2, tracking_or_waybill_no, tracking_or_waybill_no),
                '999': "Delivered: Your example-store package with \"%s\" and \"%s\" and others has been delivered. Thank you."
                       " Team example-store." % (prd_name1, prd_name2),
                '204': "Delivered: Your example-store package with \"%s\" and \"%s\" and others has been delivered. Thank you."
                       " Team example-store." % (prd_name1, prd_name2),
                '213': "Next day delivery: Your example-store Package with \"%s\" and \"%s\" and others has been rescheduled "
                       "to be delivered tomorrow." % (prd_name1, prd_name2),
                '221': "Refused to accept: Your example-store package with \"%s\" and \"%s\" and others has been marked "
                       "\"refused to accept\"." % (prd_name1, prd_name2),
                '227': "Premises closed: Your example-store package with \"%s\" and \"%s\" and others is not delivered today "
                       "as the premises were closed. Our team will reattempt to delivery tomorrow." %
                       (prd_name1, prd_name2),
                '331': "Requested for future delivery: Your example-store package with \"%s\" and \"%s\" and others will be "
                       "delivered in the next scheduled day as per your request." % (prd_name1, prd_name2),
            }

    elif shipment.shipment_type == Shipment.REVERSE:

        notification_message_list = {
            '013': "Dear Customer, example-store package is scheduled to be picked up today. Please keep the example-store product "
                   "ready for the pickup.",
            '402': "Pickup rescheduled: Dear Customer, example-store reverse pickup has been rescheduled as per your request."
        }

    if str(reason_code_number) in notification_message_list:
        message = notification_message_list.get("%s" % reason_code_number)
        mobiles = order.phone
        SendMessage().send(mobiles, message)


class SendOTP:

    def __init__(self):
        # Msg91
        self.req_otp_url = "https://control.msg91.com/api/sendotp.php"
        self.mail_otp_url = "https://control.msg91.com/api/sendmailotp.php"
        self.retry_otp_url = "https://control.msg91.com/api/retryotp.php"
        self.verify_otp_url = "https://control.msg91.com/api/verifyRequestOTP.php"
        self.MSG91_OTP_AUTHKEY = settings.MSG91_OTP_AUTHKEY
        self.MSG91_COUNTRY_IN_INTERNATIONAL_FORMAT = settings.MSG91_COUNTRY_IN_INTERNATIONAL_FORMAT
        self.MSG91_OTP_SENDER = settings.MSG91_OTP_SENDER
        self.MSG91_OTP_MESSAGE = settings.MSG91_OTP_MESSAGE
        self.MSG91_OTP_EXPIRY = settings.MSG91_OTP_EXPIRY
        self.MSG91_OTP_LENGTH = settings.MSG91_OTP_LENGTH
        self.MSG91_OTP_EMAIL_TEMPLATE = settings.MSG91_OTP_EMAIL_TEMPLATE

        self.headers = {'content-type': "application/json"}

        self.data = {}

    def send(self, mobile, email=None):
        try:
            mobile = self.MSG91_COUNTRY_IN_INTERNATIONAL_FORMAT + mobile
            message = self.MSG91_OTP_MESSAGE
            message = message.replace("##EXPIRY##", self.MSG91_OTP_EXPIRY)

            query_params = {
                "otp_length": self.MSG91_OTP_LENGTH,
                "authkey": self.MSG91_OTP_AUTHKEY,
                "sender": self.MSG91_OTP_SENDER,
                "mobile": mobile,
                "otp": "",
                "otp_expiry": self.MSG91_OTP_EXPIRY,
                "message": message
            }

            if email:
                query_params.update({
                    "template": self.MSG91_OTP_EMAIL_TEMPLATE,
                    "email": email
                })

            response = requests.post(self.req_otp_url, data={}, json={}, params=query_params, headers=self.headers)
            self.data = json.loads(response.content)
        except Exception as e:
            logger.exception(e.message)

        return self.data

    def resend(self, mobile, retrytype):
        try:
            mobile = self.MSG91_COUNTRY_IN_INTERNATIONAL_FORMAT + mobile
            self.headers = {'content-type': "application/x-www-form-urlencoded"}

            query_params = {
                "authkey": self.MSG91_OTP_AUTHKEY,
                "mobile": mobile,
            }

            if retrytype and retrytype == "text":
                query_params["retrytype"] = "text"

            response = requests.post(self.retry_otp_url, data={}, json={}, params=query_params, headers=self.headers)
            self.data = json.loads(response.content)
        except Exception as e:
            logger.exception(e.message)

        return self.data

    def verify(self, mobile, otp):
        try:
            mobile = self.MSG91_COUNTRY_IN_INTERNATIONAL_FORMAT + mobile
            self.headers = {'content-type': "application/x-www-form-urlencoded"}

            query_params = {
                "authkey": self.MSG91_OTP_AUTHKEY,
                "mobile": mobile,
                "otp": otp
            }

            response = requests.post(self.verify_otp_url, data={}, json={}, params=query_params, headers=self.headers)
            self.data = json.loads(response.content)
        except Exception as e:
            logger.exception(e.message)

        return self.data


