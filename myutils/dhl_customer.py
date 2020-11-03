import datetime
from decimal import Decimal
import json
import pprint
import requests
from urllib.parse import urlencode
from base64 import b64decode

class DHLBase(object):
    @classmethod
    def to_camel_case(cls, name):
        tokens = name.lower().split("_")
        first_word = tokens.pop(0)
        return first_word + "".join(x.title() for x in tokens)

    def as_dict(self):
        d = dict()

        for key, value in self.__dict__.items():
            key = self.to_camel_case(key)
            if value is None:
                d[key] = None
            else:
                d[key] = str(value)

        return d


class AuthToken(DHLBase):
    """docstring for AuthToken"""
    def __init__(self, username, password):
        self.end_point = "https://services.qa.dhlparcel.co.uk"
        self.resource = "/gateway/SSOAuthenticationAPI/1.0/ssoAuth/users/authenticate"
        self.username =  username
        self.password = password
        if not self.username:
            raise AttributeError("Username may not be empty")
        if not self.password:
            raise AttributeError("Password may not be empty")

    def get(self, api_key):
        headers = {"content-type": "application/json", "x-api-key":api_key}
        pass_text = urlencode({'password':self.password})
        url = "{}{}?username={}&{}".format(self.end_point, self.resource, self.username, pass_text)
        r = requests.get(url, headers=headers, verify=False)
        return  r


class CollectRequest(DHLBase):
    """docstring for CollectRequest"""

    def __init__(self, user_name, authentication_token, account_number, collection_date, closed_for_lunch, earliest_time, latest_time, special_instructions=None):
        self.end_point = "https://services.qa.dhlparcel.co.uk"
        self.resource = "/v1/collection/collectionrequests" 
        self.user_name = user_name
        self.authentication_token = authentication_token
        self.account_number = account_number
        self.collection_date = collection_date
        self.closed_for_lunch = closed_for_lunch
        self.earliest_time = earliest_time
        self.latest_time = latest_time
        self.special_instructions = special_instructions
        if not self.user_name:
            raise AttributeError("userName may not be empty")
        if not self.authentication_token:
            raise AttributeError("authenticationToken may not be empty")
        if not self.account_number:
            raise AttributeError("accountNumber may not be empty")
        if not self.collection_date:
            raise AttributeError("collectionDate may not be empty")
        # if not self.closed_for_lunch:
        #     raise AttributeError("closedForLunch may not be empty")
        if not self.earliest_time:
            raise AttributeError("earliestTime may not be empty")
        if not self.latest_time:
            raise AttributeError("latestTime may not be empty")

    def as_dict(self):
        d = super(CollectRequest, self).as_dict()

        d.pop("endPoint")
        d.pop("resource")
        return d

    def post(self, api_key):
        headers = {"content-type": "application/json", "x-api-key":api_key}
        url = "{}{}".format(self.end_point, self.resource)
        r = requests.post(url, data=json.dumps(self.as_dict()), headers=headers, verify=False)
        return r


class CollectionInfo(DHLBase):
    """docstring for CollectionInfo"""
    def __init__(self, col_job_num, col_date=None):
        self.collection_job_number = col_job_num
        self.collection_date = col_date
        
class Address(DHLBase):
    """docstring for Address"""
    def __init__(self,address_type, business_name, address1, address2, address3, postal_town, county, postcode, country_code,service_point_id=None):
        self.address_type = address_type
        self.service_point_id = service_point_id
        self.business_name = business_name
        self.address1 = address1
        self.address2 = address2
        self.address3 = address3
        self.postal_town = postal_town
        self.county = county
        self.postcode = postcode
        self.country_code = country_code

class Delivery(DHLBase):
    """docstring for Delivery"""
    def __init__(self, local_contact_name, local_contact_number, contact_number_type, local_contact_email, special_instructions1, secure_location):
        self.local_contact_name = local_contact_name
        self.local_contact_number = local_contact_number
        self.contact_number_type = contact_number_type
        self.local_contact_email = local_contact_email
        self.special_instructions1 = special_instructions1
        self.secure_location = secure_location
        self.delivery_addresses = []

    def add_delivery_addresses(self, delivery_address):
        """
        Adds a new item to the order with all of the required keys.
        """
        self.delivery_addresses.append(delivery_address)

    def get_delivery_addresses_as_dicts(self):
        return [x.as_dict() for x in self.delivery_addresses]


    def as_dict(self):
        d = super(Delivery, self).as_dict()
        d['deliveryAddresses']=self.get_delivery_addresses_as_dicts()
        return d


class Recipient(DHLBase):
    """docstring for Recipient"""
    def __init__(self, contact_name, contact_email, contact_number, pre_delivery_notification_type):
        self.contact_name = contact_name
        self.contact_email = contact_email
        self.contact_number = contact_number
        self.pre_delivery_notification_type = pre_delivery_notification_type
        
        recipient_address = None

    def set_recipient_address(self, recipient_address=None):
        if type(recipient_address) is not Address:
            raise AttributeError("Should be type Address")

        self.recipient_address = recipient_address

    def get_recipient_address_as_dict(self):
        if self.recipient_address:
            return self.recipient_address.as_dict()
        else:
            return None

    def as_dict(self):
        d = super(Recipient, self).as_dict()
        d['recipientAddress']=self.get_recipient_address_as_dict()
        return d


class InboxReturnDetail(DHLBase):
    """docstring for InboxReturnDetail"""
    def __init__(self, return_account_number, return_customer_reference):

        self.return_account_number = return_account_number
        self.return_customer_reference = return_customer_reference
        # self.ref = ref
        # $$ref

    def set_return_customs_declaration(self, return_customs_declaration=None):
        if type(return_customs_declaration) is not ReturnCustomsDeclaration:
            raise AttributeError("Should be type ReturnCustomsDeclaration")

        self.return_customs_declaration = return_customs_declaration

    def get_return_customs_declaration_as_dict(self):
        if self.return_customs_declaration:
            return self.return_customs_declaration.as_dict()
        else:
            return None

    def as_dict(self):
        d = super(InboxReturnDetail, self).as_dict()
        # d['$$ref']=self.ref
        d['returnCustomsDeclaration']=self.get_return_customs_declaration_as_dict()

        # d.pop("ref")
        return d


class ReturnCustomsDeclaration(DHLBase):
    """docstring for ReturnCustomsDeclaration"""
    def __init__(self, description_of_goods, total_value, currency_code):
        self.description_of_goods=description_of_goods
        self.total_value=total_value
        self.currency_code=currency_code


class Parcel(DHLBase):
    """docstring for Parcel"""
    def __init__(self, length, width, height):
        self.length = length
        self.width = width
        self.height = height
        

class DomesticConsignment(DHLBase):

    def __init__(self, user_name, authentication_token, account_number, service_key, items, total_weight, customer_reference, alternative_reference, extended_cover_units, exchange_on_delivery, bookin, in_box_return, label_format):
        self.end_point = "https://services.qa.dhlparcel.co.uk"
        self.resource ="/gateway/DomesticConsignment/1.0/DomesticConsignment"
        self.user_name = user_name
        self.authentication_token = authentication_token
        self.account_number = account_number
        self.collection_info = None

        


        self.service_key = service_key
        self.items = items
        self.total_weight = total_weight
        self.customer_reference = customer_reference
        self.alternative_reference = alternative_reference
        self.extended_cover_units = extended_cover_units
        self.exchange_on_delivery = exchange_on_delivery
        self.bookin = bookin
        self.in_box_return = in_box_return
        
        self.delivery = None
        self.inbox_return_detail = None
        self.parcels = []
        self.recipient = None
        self.label_format = label_format
        



    def set_collection_info(self, collection_info=None):
        if type(collection_info) is not CollectionInfo:
            raise AttributeError("Should be type CollectionInfo")

        self.collection_info = collection_info


    def get_collection_info_as_dict(self):
        if self.collection_info:
            return self.collection_info.as_dict()
        else:
            return None

    def set_delivery(self, delivery=None):
        if type(delivery) is not Delivery:
            raise AttributeError("Should be type Delivery")

        self.delivery = delivery


    def get_delivery_as_dict(self):
        if self.delivery:
            return self.delivery.as_dict()
        else:
            return None


    def set_recipient(self, recipient=None):
        if type(recipient) is not Recipient:
            raise AttributeError("Should be type Recipient")

        self.recipient = recipient


    def get_recipient_as_dict(self):
        if self.recipient:
            return self.recipient.as_dict()
        else:
            return None

    def set_inbox_return_detail(self, inbox_return_detail=None):
        if type(inbox_return_detail) is not InboxReturnDetail:
            raise AttributeError("Should be type InboxReturnDetail")

        self.inbox_return_detail = inbox_return_detail


    def get_inbox_return_detail_as_dict(self):
        if self.inbox_return_detail:
            return self.inbox_return_detail.as_dict()
        else:
            return None


    def add_parcels(self, parcel):
        """
        Adds a new item to the order with all of the required keys.
        """
        self.parcels.append(parcel)

    def get_parcels_as_dicts(self):
        return [x.as_dict() for x in self.parcels]

    def as_dict(self):
        d = super(DomesticConsignment, self).as_dict()
        d["collectionInfo"] = self.get_collection_info_as_dict()
        d["delivery"] = self.get_delivery_as_dict()
        d["parcels"] = self.get_parcels_as_dicts()
        d["recipient"] = self.get_recipient_as_dict()
        d["inboxReturnDetail"] = self.get_inbox_return_detail_as_dict()
        

        return d

    def post(self, api_key):
        headers = {"content-type": "application/json", "x-api-key":api_key}
        url = "{}{}".format(self.end_point, self.resource)
        r = requests.post(url, data=json.dumps(self.as_dict()), headers=headers, verify=False)
        return r

    def get_pdf_file(self, base64_text):
        # Define the Base64 string of the PDF file
        b64 = base64_text 

        # Decode the Base64 string, making sure that it contains only valid characters
        bytes = b64decode(b64, validate=True)

        # Perform a basic validation to make sure that the result is a valid PDF file
        # Be aware! The magic number (file signature) is not 100% reliable solution to validate PDF files
        # Moreover, if you get Base64 from an untrusted source, you must sanitize the PDF contents
        if bytes[0:4] != b'%PDF':
          raise ValueError('Missing the PDF file signature')

        # Write the PDF contents to a local file
        f = open('file.pdf', 'wb+', buffering=0)
        f.write(bytes)
        f.flush()
        # f.close()
        print(type(f))
        return f




# {
# "userName": "JohnSmith@emailaddress.com",
# "authenticationToken": "9B599609-3B2B-4DCB-B547-51143A170A26",
# "accountNumber": "A123456",
# "collectionInfo": {
# "collectionJobNumber": "Z438695965",
# "collectionDate": ""
# },
# "delivery": {
#     "localContactName": "Mr John Doe",
#     "localContactNumber": 7691347758,
#     "contactNumberType": "mobile",
#     "localContactEmail": "JohnDoe@webmail.com",
#     "deliveryAddresses": [
#     {
#     "addressType": "parcelshop",
#     "servicePointId": "1234-GB123456",
#     "businessName": "Nile Tech Internet Cafe",
#     "address1": "56 Far Gosford Street",
#     "address2": "",
#     "address3": "Ball Hill",
#     "postalTown": "Coventry",
#     "county": "",
#     "postcode": "CV1 5DZ",
#     "countryCode": "GBR"
#     }
#     ],
#     "specialInstructions1": "special instructions",
#     "secureLocation": null
# },
# "serviceKey": "220",
# "items": "1",
# "totalWeight": "11",
# "customerReference": "Order1234",
# "alternativeReference": "PO 45678",
# "parcels": [
#     {
#     "length": 10,
#     "width": 11,
#     "height": 12
#     }
# ],
# "extendedCoverUnits": 3,
# "recipient": {
#     "contactName": "Mr John Doe",
#     "contactEmail": "JohnDoe@webmail.com",
#     "contactNumber": "02046768678",
#     "recipientAddress": {
#         "businessName": null,
#         "address1": "Apartment 1a",
#         "address2": "Tall Towers",
#         "address3": "Ball Hill",
#         "postalTown": "Coventry",
#         "county": null,
#         "postcode": "CV1 5AA",
#         "countryCode": "GBR",
#         "addressType": "residential"
#     },
#     "preDeliveryNotificationType": "phone"
# },
# "exchangeOnDelivery": false,
# "bookin": false,
# "inBoxReturn": true,
# "inboxReturnDetail": {
#     "returnAccountNumber": "R123456",
#     "returnCustomerReference": "RMA 9876",
#     "returnCustomsDeclaration": {
#         "descriptionOfGoods": "clothes",
#         "totalValue": 27.99,
#         "currencyCode": "EUR"
#     },
#     "labelFormat": "PNG6x4",
#     "$$ref": "../examples/domesticconsignment_v2_example.json"
# }


# countryCode Type
# String
# (Max. 3) Mandatory (Y/N)
# Y
# Postcode String
# (Max 15) Address1 String
# (Max 35) At least one of the three
# address fields is
# mandatory.
# For the most accurate
# results use ‘Postcode‘.
# The more address field
# data provided the more
# accurate the ServicePoint
# list will be
# PostalTown
# ServicePointTypeList




class ServicePoint(DHLBase):
    """docstring for ServicePoint"""
    def __init__(self, country_code, post_code, address1, postal_town, service_point_type_list):
        self.end_point = "https://services.qa.dhlparcel.co.uk"
        self.resource ="/v1/servicepointfinder/finder"
        self.country_code = country_code
        self.post_code = post_code
        self.address1 = address1
        self.postal_town = postal_town
        self.service_point_type_list = service_point_type_list
    
    def get(self, api_key):
        headers = {"content-type": "application/json", "x-api-key":api_key}
        address_text = urlencode({'Address1':self.address1})
        postal_town_text = urlencode({'PostalTown':self.postal_town})
        service_point_type_list_text = urlencode({'ServicePointTypeList':self.service_point_type_list})
        url = "{}{}?countryCode={}&PostCode={}&{}&{}&{}".format(self.end_point, self.resource, self.country_code, self.post_code, address_text,postal_town_text, service_point_type_list_text)
        r = requests.get(url, headers=headers, verify=False)
        return  r

        
# https://services.qa.dhlparcel.co.uk//v1/servicepointfinder/finder?countryCode=DEU&PostCode=10785&Addres
# s1=Potsdamer%20Str.%2069&PostalTown=Berlin&ServicePointTypeList=parcelshop

















# class CollectionRequest(DHLCustomerBase):

#     def __init__(self, user_name, authentication_token, account_number, collection_date, closed_for_lunch, earliest_time, latest_time, special_instructions=None):
#         self.test_url = "https://services.qa.dhlparcel.co.uk"
#         self.live_url = "https://services.dhlparcel.co.uk"

#         self.user_name = user_name
#         self.authentication_token = authentication_token
#         self.account_number = account_number
#         self.collection_date = collection_date
#         self.closed_for_lunch = closed_for_lunch
#         self.earliest_time = earliest_time
#         self.latest_time = latest_time
#         self.special_instructions = special_instructions
#         if not self.user_name:
#             raise AttributeError("userName may not be empty")
#         if not self.authentication_token:
#             raise AttributeError("authenticationToken may not be empty")
#         if not self.account_number:
#             raise AttributeError("accountNumber may not be empty")
#         if not self.collection_date:
#             raise AttributeError("collectionDate may not be empty")
#         if not self.closed_for_lunch:
#             raise AttributeError("closedForLunch may not be empty")
#         if not self.earliest_time:
#             raise AttributeError("earliestTime may not be empty")
#         if not self.latest_time:
#             raise AttributeError("latestTime may not be empty")

#     def as_dict(self):
#         d = super(CollectionRequest, self).as_dict()
#         d.pop("test_url")
#         d.pop("live_url")
#         return d

#     def post(self, api_key):
#         headers = {"content-type": "application/json", "x-api-key":api_key}
#         r = requests.post(self.test_url, data=json.dumps(self.as_dict()), headers=headers)
#         if self.debug:
#             pprint.PrettyPrinter(indent=4).pprint(r.json())



# class ShipStationCustomsItem(ShipStationBase):
#     def __init__(
#         self,
#         description=None,
#         quantity=1,
#         value=Decimal("0"),
#         harmonized_tariff_code=None,
#         country_of_origin=None,
#     ):
#         self.description = description
#         self.quantity = quantity
#         self.value = value
#         self.harmonized_tariff_code = harmonized_tariff_code
#         self.country_of_origin = country_of_origin

#         if not self.description:
#             raise AttributeError("description may not be empty")
#         if not self.harmonized_tariff_code:
#             raise AttributeError("harmonized_tariff_code may not be empty")
#         if not self.country_of_origin:
#             raise AttributeError("country_of_origin may not be empty")
#         if len(self.country_of_origin) is not 2:
#             raise AttributeError("country_of_origin must be two characters")
#         if not isinstance(value, Decimal):
#             raise AttributeError("value must be decimal")


# class ShipStationInternationalOptions(ShipStationBase):
#     CONTENTS_VALUES = ("merchandise", "documents",
#                        "gift", "returned_goods", "sample")

#     NON_DELIVERY_OPTIONS = ("return_to_sender", "treat_as_abandoned")

#     def __init__(self, contents=None, non_delivery=None):
#         self.customs_items = []
#         self.set_contents(contents)
#         self.set_non_delivery(non_delivery)

#     def set_contents(self, contents):
#         if contents:
#             if contents not in self.CONTENTS_VALUES:
#                 raise AttributeError("contents value not valid")
#             self.contents = contents
#         else:
#             self.contents = None

#     def add_customs_item(self, customs_item):
#         if customs_item:
#             if not isinstance(customs_item, ShipStationCustomsItem):
#                 raise AttributeError("must be of type ShipStationCustomsItem")
#             self.customs_items.append(customs_item)

#     def get_items(self):
#         return self.customs_items

#     def get_items_as_dicts(self):
#         return [x.as_dict() for x in self.customs_items]

#     def set_non_delivery(self, non_delivery):
#         if non_delivery:
#             if non_delivery not in self.NON_DELIVERY_OPTIONS:
#                 raise AttributeError("non_delivery value is not valid")
#             self.non_delivery = non_delivery
#         else:
#             self.non_delivery = None

#     def as_dict(self):
#         d = super(ShipStationInternationalOptions, self).as_dict()

#         d["customsItems"] = self.get_items_as_dicts()

#         return d


# class ShipStationWeight(ShipStationBase):
#     def __init__(self, units=None, value=None):
#         self.units = units
#         self.value = value


# class ShipStationContainer(ShipStationBase):
#     def __init__(self, units=None, length=None, width=None, height=None):
#         self.units = units
#         self.length = length
#         self.width = width
#         self.height = height
#         self.weight = None

#     def set_weight(self, weight):
#         if type(weight) is not ShipStationWeight:
#             raise AttributeError("Should be type ShipStationWeight")

#         self.weight = weight

#     def as_dict(self):
#         d = super(ShipStationContainer, self).as_dict()

#         if self.weight:
#             d["weight"] = self.weight.as_dict()

#         return d


# class ShipStationItem(ShipStationBase):
#     def __init__(
#         self,
#         key=None,
#         sku=None,
#         name=None,
#         image_url=None,
#         quantity=None,
#         unit_price=None,
#         warehouse_location=None,
#         options=None,
#     ):
#         self.key = key
#         self.sku = sku
#         self.name = name
#         self.image_url = image_url
#         self.weight = None
#         self.quantity = quantity
#         self.unit_price = unit_price
#         self.warehouse_location = warehouse_location
#         self.options = options

#     def set_weight(self, weight):
#         if type(weight) is not ShipStationWeight:
#             raise AttributeError("Should be type ShipStationWeight")

#         self.weight = weight

#     def as_dict(self):
#         d = super(ShipStationItem, self).as_dict()

#         if self.weight:
#             d["weight"] = self.weight.as_dict()

#         return d


# class ShipStationAddress(ShipStationBase):
#     def __init__(
#         self,
#         name=None,
#         company=None,
#         street1=None,
#         street2=None,
#         street3=None,
#         city=None,
#         state=None,
#         postal_code=None,
#         country=None,
#         phone=None,
#         residential=None,
#     ):
#         self.name = name
#         self.company = company
#         self.street1 = street1
#         self.street2 = street2
#         self.street3 = street3
#         self.city = city
#         self.state = state
#         self.postal_code = postal_code
#         self.phone = phone
#         self.residential = residential


# class ShipStationOrder(ShipStationBase):
#     """
#     Accepts the data needed for an individual ShipStation order and
#     contains the tools for submitting the order to ShipStation.
#     """

#     ORDER_STATUS_VALUES = (
#         "awaiting_payment",
#         "awaiting_shipment",
#         "shipped",
#         "on_hold",
#         "cancelled",
#     )

#     # TODO: add method for adding confirmation which respects these values.
#     CONFIRMATION_VALUES = (
#         "none",
#         "delivery",
#         "signature",
#         "adult_signature",
#         "direct_signature",
#     )

#     def __init__(self, order_key=None, order_number=None,carrier_code=None, service_code=None, package_code=None):

#         # Required attributes
#         self.order_number = order_number
#         self.order_date = datetime.datetime.now().isoformat()
#         self.order_status = None
#         self.bill_to = None
#         self.ship_to = None

#         # Optional attributes
#         self.order_key = order_key
#         self.payment_date = None
#         self.customer_username = None
#         self.customer_email = None
#         self.items = []
#         self.amount_paid = Decimal("0")
#         self.tax_amount = Decimal("0")
#         self.shipping_amount = Decimal("0")
#         self.customer_notes = None
#         self.internal_notes = None
#         self.gift = None
#         self.payment_method = None
#         self.carrier_code = None
#         self.service_code = None
#         self.package_code = None
#         self.confirmation = None
#         self.ship_date = None
#         self.dimensions = None
#         self.insurance_options = None
#         self.international_options = None
#         self.advanced_options = None

#     def set_status(self, status=None):
#         if not status:
#             self.order_status = None
#         elif status not in self.ORDER_STATUS_VALUES:
#             raise AttributeError("Invalid status value")
#         else:
#             self.order_status = status

#     def set_customer_details(self, username=None, email=None):
#         self.customer_username = username
#         self.customer_email = email

#     def set_shipping_address(self, shipping_address=None):
#         if type(shipping_address) is not ShipStationAddress:
#             raise AttributeError("Should be type ShipStationAddress")

#         self.ship_to = shipping_address

#     def get_shipping_address_as_dict(self):
#         if self.ship_to:
#             return self.ship_to.as_dict()
#         else:
#             return None

#     def set_billing_address(self, billing_address):
#         if type(billing_address) is not ShipStationAddress:
#             raise AttributeError("Should be type ShipStationAddress")

#         self.bill_to = billing_address

#     def get_billing_address_as_dict(self):
#         if self.bill_to:
#             return self.bill_to.as_dict()
#         else:
#             return None

#     def set_dimensions(self, dimensions):
#         if type(dimensions) is not ShipStationContainer:
#             raise AttributeError("Should be type ShipStationContainer")

#         self.dimensions = dimensions

#     def get_dimensions_as_dict(self):
#         if self.dimensions:
#             return self.dimensions.as_dict()
#         else:
#             return None

#     def set_order_date(self, date):
#         self.order_date = date

#     def get_order_date(self):
#         return self.order_date

#     def get_weight(self):
#         weight = 0
#         items = self.get_items()
#         for item in items:
#             weight += item.weight.value * item.quantity

#         if self.dimensions and self.dimensions.weight:
#             weight += self.dimensions.weight.value

#         return dict(units="ounces", value=round(weight, 2))

#     def add_item(self, item):
#         """
#         Adds a new item to the order with all of the required keys.
#         """
#         self.items.append(item)

#     def get_items(self):
#         return self.items

#     def get_items_as_dicts(self):
#         return [x.as_dict() for x in self.items]

#     def set_international_options(self, options):
#         if not isinstance(options, ShipStationInternationalOptions):
#             raise AttributeError(
#                 "options should be an instance of " + "ShipStationInternationalOptions"
#             )
#         self.international_options = options

#     def get_international_options_as_dict(self):
#         if self.international_options:
#             return self.international_options.as_dict()
#         else:
#             return None

#     def as_dict(self):
#         d = super(ShipStationOrder, self).as_dict()

#         d["items"] = self.get_items_as_dicts()
#         d["dimensions"] = self.get_dimensions_as_dict()
#         d["billTo"] = self.get_billing_address_as_dict()
#         d["shipTo"] = self.get_shipping_address_as_dict()
#         d["weight"] = self.get_weight()
#         d["internationalOptions"] = self.get_international_options_as_dict()

#         return d


# class ShipStation(ShipStationBase):
#     """
#     Handles the details of connecting to and querying a ShipStation account.
#     """

#     ORDER_LIST_PARAMETERS = (
#         "customer_name",
#         "item_keyword",
#         "create_date_start",
#         "create_date_end",
#         "modify_date_start",
#         "modify_date_end",
#         "order_date_start",
#         "order_date_end",
#         "order_number",
#         "order_status",
#         "payment_date_start",
#         "payment_date_end",
#         "store_id",
#         "sort_by",
#         "sort_dir",
#         "page",
#         "page_size",
#     )

#     def __init__(self, key=None, secret=None, debug=False):
#         """
#         Connecting to ShipStation required an account and a
#         :return:
#         """

#         if key is None:
#             raise AttributeError("Key must be supplied.")
#         if secret is None:
#             raise AttributeError("Secret must be supplied.")

#         self.url = "https://ssapi.shipstation.com"

#         self.key = key
#         self.secret = secret
#         self.orders = []

#         self.debug = debug

#     def add_order(self, order):
#         if type(order) is not ShipStationOrder:
#             raise AttributeError("Should be type ShipStationOrder")
#         self.orders.append(order)

#     def get_orders(self):
#         return self.orders

#     def submit_orders(self):
#         for order in self.orders:
#             self.post(endpoint="/orders/createorder",
#                       data=json.dumps(order.as_dict()))

#     def get(self, endpoint="", payload=None):
#         url = "{}{}".format(self.url, endpoint)
#         r = requests.get(url, auth=(self.key, self.secret), params=payload)
#         if self.debug:
#             pprint.PrettyPrinter(indent=4).pprint(r.json())

#         return r

#     def post(self, endpoint="", data=None):
#         url = "{}{}".format(self.url, endpoint)
#         headers = {"content-type": "application/json"}
#         r = requests.post(url, auth=(self.key, self.secret),
#                           data=data, headers=headers)
#         if self.debug:
#             pprint.PrettyPrinter(indent=4).pprint(r.json())

#     def fetch_orders(self, parameters={}):
#         """
#             Query, fetch, and return existing orders from ShipStation

#             Args:
#                 parameters (dict): Dict of filters to filter by.

#             Raises:
#                 AttributeError: parameters not of type dict
#                 AttributeError: invalid key in parameters dict.

#             Returns:
#                 A <Response [code]> object.

#             Examples:
#                 >>> ss.fetch_orders(parameters={'order_status': 'shipped', 'page': '2'})
#         """

#         if not isinstance(parameters, dict):
#             raise AttributeError("`parameters` must be of type dict")

#         invalid_keys = set(parameters.keys()).difference(
#             self.ORDER_LIST_PARAMETERS)

#         if invalid_keys:
#             raise AttributeError(
#                 "Invalid order list parameters: {}".format(
#                     ", ".join(invalid_keys))
#             )

#         valid_parameters = {
#             self.to_camel_case(key): value for key, value in parameters.items()
#         }

#         return self.get(
#             endpoint='/orders/list',
#             payload=valid_parameters
#         )


# class ShipmentLabel(ShipStationBase):
#     """docstring for ShipmentLabel"""
#     def __init__(self, order_id=None, carrier_code=None, service_code=None,  confirmation=None, test_label=False):
#         # super(ShipmentLabel, self).__init__()
#         if carrier_code is None:
#             raise AttributeError("carrierCode must be supplied.")
#         if service_code is None:
#             raise AttributeError("serviceCode must be supplied.")
#         # if package_code is None:
#         #     raise AttributeError("packageCode must be supplied.")
#         if order_id is None:
#             raise AttributeError("orderId must be supplied.")

#         # if key is None:
#         #     raise AttributeError("Key must be supplied.")
#         # if secret is None:
#         #     raise AttributeError("Secret must be supplied.")

#         self.url = "https://ssapi.shipstation.com"

#         # self.key = key
#         # self.secret = secret

#         self.carrier_code = carrier_code
#         self.service_code = service_code
#         # self.package_code = "package"
#         self.order_id = order_id
#         self.confirmation = confirmation
#         self.ship_date = datetime.datetime.now().isoformat()
#         self.ship_from = None
#         self.ship_to = None
#         self.weight = None
#         self.dimensions = None
#         self.insurance_options = None
#         self.international_options = None
#         self.advanced_options = None
#         self.test_label = test_label

#     def set_ship_from_address(self, ship_from_address=None):
#         if type(ship_from_address) is not ShipStationAddress:
#             raise AttributeError("Should be type ShipStationAddress")

#         self.ship_from = ship_from_address

#     def get_ship_from_address_as_dict(self):
#         if self.ship_from:
#             return self.ship_from.as_dict()
#         else:
#             return None

#     def set_ship_to_address(self, ship_to_address):
#         if type(ship_to_address) is not ShipStationAddress:
#             raise AttributeError("Should be type ShipStationAddress")

#         self.ship_to = ship_to_address

#     def get_ship_to_address_as_dict(self):
#         if self.ship_to:
#             return self.ship_to.as_dict()
#         else:
#             return None

#     def set_dimensions(self, dimensions):
#         if type(dimensions) is not ShipStationContainer:
#             raise AttributeError("Should be type ShipStationContainer")

#         self.dimensions = dimensions

#     def get_dimensions_as_dict(self):
#         if self.dimensions:
#             return self.dimensions.as_dict()
#         else:
#             return None

#     def set_ship_date(self, date):
#         self.ship_date = date

#     def get_ship_date(self):
#         return self.ship_date

#     def set_weight(self, weight):
#         if type(weight) is not ShipStationWeight:
#             raise AttributeError("Should be type ShipStationWeight")

#         self.weight = weight

#     def get_weight(self):
#         if self.weight:
#             return self.weight.as_dict()
#         else:
#             return None

#     def as_dict(self):
#         d = super(ShipmentLabel, self).as_dict()

#         d["dimensions"] = self.get_dimensions_as_dict()
#         d["shipFrom"] = self.get_ship_from_address_as_dict()
#         d["shipTo"] = self.get_ship_to_address_as_dict()
#         d["weight"] = self.get_weight()
#         d.pop("url")

#         return d

#     def create_label(self,key,secret):
#         # post(self, endpoint="", data=None):
#         endpoint= "/orders/createlabelfororder"
#         url = "{}{}".format(self.url, endpoint)
#         print(url)
#         headers = {"content-type": "application/json"}
#         r = requests.post(url, auth=(key, secret),
#                           data=json.dumps(self.as_dict()), headers=headers)
#         # if self.debug:
#         #     pprint.PrettyPrinter(indent=4).pprint(r.json())
#         return r
       





