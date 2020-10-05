import json
from myutils.dhl_customer import AuthToken,CollectionRequest, CollectionInfo, Address, Delivery, Recipient, InboxReturnDetail, ReturnCustomsDeclaration,Parcel,DomesticConsignment,ServicePoint
from urllib.parse import urlencode
from checkout.models import DHLAuthToken, DHLAccount, CollectionJob
from datetime import datetime, timedelta, timezone



def call_auth_api(dhlauthtoken=None):
	authtoken_req = AuthToken(username="cloudkart360@gmail.com", password="C1oudB3rry#")
	r = authtoken_req.get("3e3cc534-4c99-4b5c-bf76-ca4ab9ea70ad")
	print("authtoken req", r.json())
	auth_token = r.json()[0].get("authenticationToken")

	if dhlauthtoken:
		dhlauthtoken.auth_token = auth_token
		dhlauthtoken.save()
	else:
		dhlauthtoken = DHLAuthToken.objects.create(auth_token=auth_token)

	accounts = dhlauthtoken.accounts.all()
	account_number_dict = {}
	for account in accounts:
		account_number_dict[account.account_number]=account
	print(account_number_dict)
	api_accounts = r.json()[0].get("accounts")
	for api_account in api_accounts:
		if api_account.get("accountNumber"):
			if api_account.get("accountNumber") in account_number_dict.keys():
				ex_account = account_number_dict[api_account.get("accountNumber")]
				
				ex_account.status = api_account.get("status")
				ex_account.type = api_account.get("type")
				ex_account.company_name = api_account.get("companyName")
				ex_account.trading_address = api_account.get("tradingAddress")
				ex_account.region = api_account.get("region")
				ex_account.postcode = api_account.get("postcode")
				ex_account.contact_number = api_account.get("contactNumber")
				ex_account.vat_number = api_account.get("VATNumber")
				ex_account.customer_ref_alias = api_account.get("customerRefAlias")
				ex_account.alternative_ref_alias = api_account.get("alternativeRefAlias")
				ex_account.save()
			else:
				DHLAccount.objects.create(
					dhlauthtoken_id=dhlauthtoken.id, 
					account_number =api_account.get("accountNumber"), 
					status = api_account.get("status"), 
					type = api_account.get("type"),  
					company_name = api_account.get("companyName"),  
					trading_address = api_account.get("tradingAddress"),  
					region = api_account.get("region"), 
					postcode = api_account.get("postcode"),  
					contact_number = api_account.get("contactNumber"), 
					vat_number = api_account.get("VATNumber"),  
					customer_ref_alias = api_account.get("customerRefAlias"),  
					alternative_ref_alias = api_account.get("alternativeRefAlias"))

	return dhlauthtoken


	



def run_one():
	accounts = []
	dhlauthtoken = None
	try:
		dhlauthtoken = DHLAuthToken.objects.first()
	except DHLAuthToken.DoesNotExist:
		# raise "except"
		# call_auth_api()
		dhlauthtoken = call_auth_api()
		accounts = dhlauthtoken.accounts.first()

		# call for authtoken

	now_date = datetime.now(timezone.utc)
	just_date = now_date.date()
	just_date_str = str(just_date)
	print(just_date_str,"just_date_str")
	if dhlauthtoken:
		if not now_date-timedelta(hours=24) <= dhlauthtoken.modified <= now_date:
			# call again
			# raise "except"
			dhlauthtoken = call_auth_api(dhlauthtoken)
			accounts = dhlauthtoken.accounts.first()

		else:
			accounts = dhlauthtoken.accounts.first()

	print(accounts)
	authtoken = dhlauthtoken.auth_token
	account_no = accounts.account_number
	# authtoken_req = AuthToken(username="cloudkart360@gmail.com", password="C1oudB3rry#")
	# r = authtoken_req.get("3e3cc534-4c99-4b5c-bf76-ca4ab9ea70ad")
	# # shipstation = ShipStation(key="c87c1deac55a46d4bd82be8c48f8d20e", secret="aafc37acdca845a8b6b3291101313ca5", debug=False)
	# # r = shipstation.fetch_orders()
	# print(r.json())
	# # json_str = json.loads(r.json()[0])
	# authtoken = r.json()[0].get("authenticationToken")
	# accounts = r.json()[0].get("accounts")
	# account  = accounts[0]
	# account_no = account.get("accountNumber")
	# print(authtoken,account_no )
	try:
		collectionjob = CollectionJob.objects.get(col_date=just_date_str , auth_token=authtoken, account_number=account_no)
		print(collectionjob.col_job_num)
	except Exception as e:
		# raise e
		collectionrequest = CollectionRequest(
			user_name = "cloudkart360@gmail.com",
			authentication_token =authtoken,
			account_number = account_no, 
			collection_date = just_date_str,
			closed_for_lunch = False,
			earliest_time = "09:00",
			latest_time = "17:00",
			special_instructions = "Ring the bell",
			)
		r2 = collectionrequest.post("3e3cc534-4c99-4b5c-bf76-ca4ab9ea70ad")
		# print(r2.json())
		print("collection req", r2.json())
		collectionjobnumber = r2.json().get("collectionJobNumber")
		collectionjob = CollectionJob.objects.create(auth_token=authtoken, col_date=just_date_str,account_number=account_no, col_job_num=collectionjobnumber)
	
	

	collection_job_number  = collectionjob.col_job_num
	domesticconsignment = DomesticConsignment(user_name="cloudkart360@gmail.com", 
			authentication_token=authtoken, 
			account_number=account_no, 
			service_key="220", 
			items="1", 
			total_weight="11", 
			customer_reference="order1234", 
			alternative_reference="PO 45678", 
			extended_cover_units=3, 
			exchange_on_delivery=False, 
			bookin=False, 
			in_box_return=True)

	collectioninfo = CollectionInfo(col_job_num=collection_job_number)
	domesticconsignment.set_collection_info(collectioninfo)

	delivery = Delivery(local_contact_name="Mr John Doe", 
		local_contact_number=7691347758, 
		contact_number_type="mobile", 
		local_contact_email="JohnDoe@webmail.com", 
		special_instructions1="special instructions", 
		secure_location=None)
	del_address = Address(address_type="parcelshop", business_name="Nile Tech Internet Cafe", address1="56 Far Gosford Street", address2="", address3= "Ball Hill", postal_town="Coventry", county="", postcode="CV1 5DZ", country_code="GBR",service_point_id="1234-GB123456")

	delivery.add_delivery_addresses(del_address)

	domesticconsignment.set_delivery(delivery)

	parcel = Parcel(length = 10, width = 11, height = 12)

	domesticconsignment.add_parcels(parcel)

	recipient = Recipient(contact_name="Mr John Doe", contact_email="JohnDoe@webmail.com", contact_number="02046768678", pre_delivery_notification_type="phone")


	rec_address = Address(address_type="residential", business_name=None, address1="Apartment 1a", address2="Tall Towers", address3= "Ball Hill", postal_town="Coventry", county="", postcode="CV1 5AA", country_code="GBR")

	recipient.set_recipient_address(rec_address)

	inboxreturndetail  = InboxReturnDetail(return_account_number="R123456", return_customer_reference="RMA 9876", label_format="PDF200dpi6x4")
 	
	returncustomsdeclaration = ReturnCustomsDeclaration(description_of_goods="vegetables", total_value="27.99", currency_code="GBP")

	inboxreturndetail.set_return_customs_declaration(returncustomsdeclaration)

	domesticconsignment.set_inbox_return_detail(inboxreturndetail)


	r3 = domesticconsignment.post("3e3cc534-4c99-4b5c-bf76-ca4ab9ea70ad")
 	
	print("domesticconsignment req", r3.json())

 	# file = 
  #   csvfile = file.read().decode('utf-8')
  #   reader = csv.reader(io.StringIO(csvfile), delimiter=',')

def run():

	servicepoint = ServicePoint(
		country_code="GBR",
		post_code="SW1W 0NY",
		address1="33 Ebury Street",
		postal_town="London",
		service_point_type_list="parcelshop"
		)
	r = servicepoint.get("3e3cc534-4c99-4b5c-bf76-ca4ab9ea70ad")
	print("servicepoint req", r.json())





	# servicepoint req [
	# 	{'servicePointID': '53424', 'title': 'Pimlico Food & Wine', 'address': {'addressType': 'parcelShop', 'businessName': 'DHL Servicepoint 53424', 'address1': '97 Tachbrook Street ', 'address2': None, 'address3': None, 'postalTown': 'London', 'county': None, 'zipcode': 'SW1V 2QA', 'threeDigitCountryCode': 'GBR'}, 'latitude': 51.48973, 'longitude': -0.1361261, 'distance': 991, 'parking': False, 'wheelchair': False, 'openingHours': [{'dayDescription': 'Mon-Fri', 'timeDescription': '06:00 - 21:00'}, {'dayDescription': 'Sat', 'timeDescription': '06:00 - 21:00'}, {'dayDescription': 'Sun', 'timeDescription': '06:00 - 21:00'}], 'services': [{'serviceDescription': 'parcelacceptance'}, {'serviceDescription': 'parcelpickup'}]}, 
	# 	{'servicePointID': '75170', 'title': 'Regency Food and Wine', 'address': {'addressType': 'parcelShop', 'businessName': 'DHL Servicepoint 75170', 'address1': 'A, 10 Regency Place ', 'address2': None, 'address3': None, 'postalTown': 'London', 'county': None, 'zipcode': 'SW1P 2EB', 'threeDigitCountryCode': 'GBR'}, 'latitude': 51.49417, 'longitude': -0.1330635, 'distance': 995, 'parking': False, 'wheelchair': True, 'openingHours': [{'dayDescription': 'Mon-Fri', 'timeDescription': '07:00 - 23:59'}, {'dayDescription': 'Sat', 'timeDescription': '08:00 - 23:59'}, {'dayDescription': 'Sun', 'timeDescription': '08:00 - 23:59'}], 'services': [{'serviceDescription': 'handicappedAccess'}, {'serviceDescription': 'parcelacceptance'}, {'serviceDescription': 'parcelpickup'}]}, 
	# 	{'servicePointID': '20639', 'title': 'The Paper Shop', 'address': {'addressType': 'parcelShop', 'businessName': 'DHL Servicepoint 20639', 'address1': '47-49 Chelsea Manor St ', 'address2': None, 'address3': None, 'postalTown': 'London', 'county': None, 'zipcode': 'SW3 5RZ', 'threeDigitCountryCode': 'GBR'}, 'latitude': 51.48626, 'longitude': -0.1666445, 'distance': 1671, 'parking': False, 'wheelchair': True, 'openingHours': [{'dayDescription': 'Mon-Fri', 'timeDescription': '07:00 - 17:00'}, {'dayDescription': 'Sat', 'timeDescription': '07:00 - 17:00'}, {'dayDescription': 'Sun', 'timeDescription': '07:00 - 12:30'}], 'services': [{'serviceDescription': 'handicappedAccess'}, {'serviceDescription': 'parcelacceptance'}, {'serviceDescription': 'parcelpickup'}]}, 
	# 	{'servicePointID': '79945', 'title': 'Costcutter', 'address': {'addressType': 'parcelShop', 'businessName': 'DHL Servicepoint 79945', 'address1': '178 Thessaly Road ', 'address2': None, 'address3': None, 'postalTown': 'London', 'county': None, 'zipcode': 'SW8 4ED', 'threeDigitCountryCode': 'GBR'}, 'latitude': 51.47811, 'longitude': -0.1409199, 'distance': 1959, 'parking': False, 'wheelchair': True, 'openingHours': [{'dayDescription': 'Mon-Fri', 'timeDescription': '06:30 - 23:30'}, {'dayDescription': 'Sat', 'timeDescription': '06:30 - 23:30'}, {'dayDescription': 'Sun', 'timeDescription': '06:30 - 23:30'}], 'services': [{'serviceDescription': 'handicappedAccess'}, {'serviceDescription': 'parcelacceptance'}, {'serviceDescription': 'parcelpickup'}]}, 
	# 	{'servicePointID': '59602', 'title': 'Charlies', 'address': {'addressType': 'parcelShop', 'businessName': 'DHL Servicepoint 59602', 'address1': '171 Battersea Park Road ', 'address2': None, 'address3': None, 'postalTown': 'London', 'county': None, 'zipcode': 'SW8 4BT', 'threeDigitCountryCode': 'GBR'}, 'latitude': 51.47643, 'longitude': -0.1481886, 'distance': 2096, 'parking': False, 'wheelchair': True, 'openingHours': [{'dayDescription': 'Mon-Fri', 'timeDescription': '06:15 - 19:00'}, {'dayDescription': 'Sat', 'timeDescription': '07:00 - 15:00'}, {'dayDescription': 'Sun', 'timeDescription': '09:00 - 15:00'}], 'services': [{'serviceDescription': 'handicappedAccess'}, {'serviceDescription': 'parcelacceptance'}, {'serviceDescription': 'parcelpickup'}]}, 
	# 	{'servicePointID': '31106713', 'title': 'Capital Shop', 'address': {'addressType': 'parcelShop', 'businessName': 'DHL Servicepoint 31106713', 'address1': '88 Dean Street ', 'address2': None, 'address3': None, 'postalTown': 'LONDON', 'county': None, 'zipcode': 'W1D 3ST', 'threeDigitCountryCode': 'GBR'}, 'latitude': 51.51397, 'longitude': -0.1336956, 'distance': 2282, 'parking': False, 'wheelchair': True, 'openingHours': [{'dayDescription': 'Mon-Fri', 'timeDescription': '07:00 - 23:00'}, {'dayDescription': 'Sat', 'timeDescription': '07:00 - 23:00'}, {'dayDescription': 'Sun', 'timeDescription': '07:00 - 23:00'}], 'services': [{'serviceDescription': 'handicappedAccess'}, {'serviceDescription': 'parcelacceptance'}, {'serviceDescription': 'parcelpickup'}]}, 
	# 	{'servicePointID': '59578', 'title': 'Best Food & Wine', 'address': {'addressType': 'parcelShop', 'businessName': 'DHL Servicepoint 59578', 'address1': '52-56 Culvert Road ', 'address2': None, 'address3': None, 'postalTown': 'LONDON', 'county': None, 'zipcode': 'SW11 5AR', 'threeDigitCountryCode': 'GBR'}, 'latitude': 51.47144, 'longitude': -0.1588875, 'distance': 2768, 'parking': False, 'wheelchair': True, 'openingHours': [{'dayDescription': 'Mon-Fri', 'timeDescription': '06:00 - 23:00'}, {'dayDescription': 'Sat', 'timeDescription': '06:00 - 23:00'}, {'dayDescription': 'Sun', 'timeDescription': '06:00 - 22:30'}], 'services': [{'serviceDescription': 'handicappedAccess'}, {'serviceDescription': 'parcelacceptance'}, {'serviceDescription': 'parcelpickup'}]}, 
	# 	{'servicePointID': '31107414', 'title': 'Tavio Express Covent Garden', 'address': {'addressType': 'parcelShop', 'businessName': 'DHL Servicepoint 31107414', 'address1': '158 Drury Lane ', 'address2': None, 'address3': None, 'postalTown': 'LONDON', 'county': None, 'zipcode': 'WC2B 5QG', 'threeDigitCountryCode': 'GBR'}, 'latitude': 51.51493, 'longitude': -0.1224144, 'distance': 2783, 'parking': False, 'wheelchair': True, 'openingHours': [{'dayDescription': 'Mon-Fri', 'timeDescription': '06:00 - 23:00'}, {'dayDescription': 'Sat', 'timeDescription': '06:00 - 23:00'}, {'dayDescription': 'Sun', 'timeDescription': '06:00 - 23:00'}], 'services': [{'serviceDescription': 'handicappedAccess'}, {'serviceDescription': 'parcelacceptance'}, {'serviceDescription': 'parcelpickup'}]}, 
	# 	{'servicePointID': '42020', 'title': 'Greenfields Supermarket', 'address': {'addressType': 'parcelShop', 'businessName': 'DHL Servicepoint 42020', 'address1': '25 Crawford Street ', 'address2': None, 'address3': None, 'postalTown': 'London', 'county': None, 'zipcode': 'W1H 1PL', 'threeDigitCountryCode': 'GBR'}, 'latitude': 51.51889, 'longitude': -0.1608804, 'distance': 2788, 'parking': False, 'wheelchair': True, 'openingHours': [{'dayDescription': 'Mon-Fri', 'timeDescription': '08:00 - 22:00'}, {'dayDescription': 'Sat', 'timeDescription': '09:00 - 22:00'}, {'dayDescription': 'Sun', 'timeDescription': '09:00 - 22:00'}], 'services': [{'serviceDescription': 'handicappedAccess'}, {'serviceDescription': 'parcelacceptance'}, {'serviceDescription': 'parcelpickup'}]}, 
	# 	{'servicePointID': '31107194', 'title': 'Payless Oval Food & Wine', 'address': {'addressType': 'parcelShop', 'businessName': 'DHL Servicepoint 31107194', 'address1': '334 Kennington Park Road ', 'address2': None, 'address3': None, 'postalTown': 'LONDON', 'county': None, 'zipcode': 'SE11 4PP', 'threeDigitCountryCode': 'GBR'}, 'latitude': 51.48171, 'longitude': -0.1126896, 'distance': 2833, 'parking': False, 'wheelchair': True, 'openingHours': [{'dayDescription': 'Mon-Fri', 'timeDescription': '07:00 - 22:00'}, {'dayDescription': 'Sat', 'timeDescription': '07:00 - 22:00'}, {'dayDescription': 'Sun', 'timeDescription': '07:00 - 22:00'}], 'services': [{'serviceDescription': 'handicappedAccess'}, {'serviceDescription': 'parcelacceptance'}, {'serviceDescription': 'parcelpickup'}]}
	# ]