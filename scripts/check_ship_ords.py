import json
from myutils.dhl_customer import AuthToken,CollectionRequest, CollectionInfo, Address, Delivery, Recipient, InboxReturnDetail, ReturnCustomsDeclaration,Parcel,DomesticConsignment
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


	



def run():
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