import decimal

from accounts.models import CustomerCategory
from catalog.models import (AttributeOption, Brand, Category, City,
                            CompanyType, Country, District, InterStateTax,
                            IntraStateTax, Product, ProductAttribute,
                            ProductCategories, ProductStockRecord,
                            ProductStockSummary, StateProvince, Taxclass,
                            Vendor, VendorProduct, VendorZipCode, ZipCode)
from checkout.models import OrderReturnPolicy,Cash_On_Delivery_Charges
from company.models import CompanyProfile
from django.contrib.auth.models import Group
from django.db import transaction
from django.utils.text import slugify

def create_shared_catalog():
    # taxes
    igst = Taxclass(title="igst@5", tax_percent=5)
    sgst = Taxclass(title="sgst@2.5", tax_percent=2.5)
    cgst = Taxclass(title="cgst@2.5", tax_percent=2.5)
    inter_txs = [igst]
    intra_txs = [cgst, sgst]
    igst.save()
    sgst.save()
    cgst.save()
    # cust cat
    CustomerCategory.objects.create(title="General")
    # brands
    bs = []
    for i in range(1, 11):
        b_title = "brand %s" % (i,)
        b_slug = slugify(b_title)
        b = Brand(title=b_title, slug=b_slug)
        bs.append(b)
    Brand.objects.bulk_create(bs)
    # attr opts
    AttributeOption.objects.create(title="Ram", slug=slugify("Ram"))
    AttributeOption.objects.create(title="HD", slug=slugify("HD"))
    # cats
    for i in range(1, 11):
        c = Category(name="cat %s" % (i,))
        c.slug = "cat-%s" % (i,)
        c.save()
    cats = Category.objects.all()[:3]
    cats = list(cats)
    b = Brand.objects.first()
    # gst ***
    ts = Taxclass.objects.all()
    ts_dict = {t.title: t for t in ts}
    igst = ts_dict.get("igst@5")
    sgst = ts_dict.get("sgst@2.5")
    cgst = ts_dict.get("cgst@2.5")
    # add prods ***************************
    # base prod
    base_p_slug = slugify("Base Prod 1")
    base_p = Product(title="Base Prod 1", brand_info=b, is_active=True, is_base_product=True, slug=base_p_slug)
    base_p.save()
    # variant prods
    variants = []
    for i in range(1, 11):
        vp_title = "Variant Prod %s" % (i,)
        vp_slug = slugify(vp_title)
        p = Product(title=vp_title, brand_info=b, is_active=True, is_a_product_variant=True, base_product=base_p, slug=vp_slug)
        variants.append(p)
    ps = []
    for i in range(1, 101):
        p_title = "Product %s" % (i,)
        p_slug = slugify(p_title)
        p = Product(title=p_title, brand_info=b, is_active=True, slug=p_slug)
        ps.append(p)
    prods = ps + variants
    Product.objects.bulk_create(prods)
    # update gst *************
    ps = Product.objects.all()
    ps = list(ps)
    inter_txs = []
    intra_txs = []
    for p in ps:
        inter_txs.append(InterStateTax(tax_class=igst, product=p))
        intra_txs.extend([IntraStateTax(tax_class=cgst, product=p), IntraStateTax(tax_class=sgst, product=p), ])
    InterStateTax.objects.bulk_create(inter_txs)
    IntraStateTax.objects.bulk_create(intra_txs)
    # prod cat **************
    pcats = []
    for p in ps:
        for cat in cats:
            pc = ProductCategories(product=p, category=cat)
            pcats.append(pc)
    ProductCategories.objects.bulk_create(pcats)
    # prod attrs ******************
    a_opts = AttributeOption.objects.all()
    a_opt_dict = {a.slug: a for a in a_opts}
    ram = a_opt_dict.get("ram")
    hd = a_opt_dict.get("hd")
    pattrs = []
    for p in ps:
        if ram:
            pattr = ProductAttribute(product=p, attribute=ram, value="4 GB")
            pattrs.append(pattr)
        if hd:
            pattr = ProductAttribute(product=p, attribute=hd, value="1 TB")
            pattrs.append(pattr)
    ProductAttribute.objects.bulk_create(pattrs)


def create_global_masters():
    create_country_states()
    create_vendoradmin_group()
    # company types
    COMPANY_TYPES = (
        'Individual', 'Sole Proprietorship', 'LLP/Partnership', 'Private Limited',)
    for type in COMPANY_TYPES:
        CompanyType.objects.create(name=type)
    # company
    state = StateProvince.objects.get(iso_code='KA')
    CompanyProfile.objects.create(title=u'Infotribo Co Ltd.', description=u'', email=u'hemanthkumarc@gmail.com', phone_1=u'1234567890', phone_2=u'', phone_3=u'', fax=u'', address_1=u'#8, 2nd main, 1st cross,', address_2=u'balaji nagar, s.g. palya', city=u'bangalore', state=state, country=u'india', zip=u'560029', about_us=u'zxcv', facebook_url=u'', twitter_url=u'', linkedin_url=u'')


def create_vendor_catalog(vendor_name):
    ct = CompanyType.objects.last()
    # company_type year_established no_of_employees logo landing_page_banner signature_seal punch_line addressline1 addressline2 state city zipcode phone_number fax email contact_person contact_person_email contact_person_phone exact_business_name pan_number tin tan cst gst_registration_no bank_account_name bank_account_no bank_ifsc_code do_you_sell_online no_of_outlets product_categories_interested_in website locations brands
    zipcode = ZipCode.objects.get(zipcode="560029")
    city = City.objects.get(name="Bengaluru")
    state = StateProvince.objects.first()
    # vendor ******************
    v = Vendor(title=vendor_name, company_type=ct, year_established=2000, no_of_employees=10,
               addressline1="#8", state=state, city=city, status="approved")
    v.save()
    v.locations.add(city)
    # vendor zipcode
    VendorZipCode.objects.create(vendor=v, zipcode=zipcode)
    # add vps ***********************
    ps = Product.objects.all()
    ps = list(ps)
    # vendor product is_active price_excl_tax price_incl_tax discount_percent updated_by sku ranking objects vendor_page_rank cat_page_rank brand_page_rank home_cat_page_rank home_brand_page_rank visible_to_custom_cat
    vps = []
    for p in ps:
        price = decimal.Decimal(100)
        if p.is_a_product_variant:
            price = decimal.Decimal(110)
        elif p.is_base_product:
            price = decimal.Decimal(0)
        vp = VendorProduct(vendor=v, product=p, is_active=True, price_incl_tax=price, discount_percent=5.0)
        vps.append(vp)
    VendorProduct.objects.bulk_create(vps, 100)
    # add stock ******************
    ps = VendorProduct.objects.filter(vendor=v).select_related('product')
    ps = list(ps)
    ss = []
    for p in ps:
        if not p.product.is_base_product:
            s = ProductStockRecord(vendor_product=p, quantity=100)
            ss.append(s)
    ProductStockRecord.objects.bulk_create(ss)

    ss = []
    for p in ps:
        if not p.product.is_base_product:
            s = ProductStockSummary(vendor_product=p, quantity=100)
            ss.append(s)
    ProductStockSummary.objects.bulk_create(ss)


from catalog.models import VendorShippingChargesGroup,ShippingChargesSlab
def setup_policies():

    # order return window
    OrderReturnPolicy.objects.create(return_window=7, policy_details="Products need be returned only within 7 day of delivery!")

    # shipping charges policy
    vsg=VendorShippingChargesGroup.objects.create(charges_apply_type='weight', is_active=True)
    ShippingChargesSlab.objects.create(shipping_charge_type = 'weight',vendor_shipping_charges_group =vsg, from_grams = 0, to_grams = 10000 , from_price = 0, to_price= 0, amount = 10 )

    # cod charges policy
    Cash_On_Delivery_Charges.objects.create(charge_percent=3)



def run():
    with transaction.atomic():
        # clean up ***
        # Country.objects.all().delete()
        # Group.objects.all().delete()
        create_global_masters()
        # create_shared_catalog()
        setup_policies()
        # create_vendor_catalog("acme ltd.")
        # create_vendor_catalog("abc ltd.")


def create_country_states():
    INDIA_STATES = (
        #     ('AP', 'Andhra Pradesh'),
        # ('AR', 'Arunachal Pradesh'),
        # ('AS', 'Assam'),
        # ('BR', 'Bihar'),
        # ('CT', 'Chhattisgarh'),
        # ('GA', 'Goa'),
        # ('GJ', 'Gujarat'),
        # ('HR', 'Haryana'),
        # ('HP', 'Himachal Pradesh'),
        # ('JK', 'Jammu and Kashmir'),
        # ('JH', 'Jharkhand'),
        ('KA', 'Karnataka'),
        # ('KL', 'Kerala'),
        # ('MP', 'Madhya Pradesh'),
        # ('MH', 'Maharashtra'),
        # ('MN', 'Manipur'),
        # ('ML', 'Meghalaya'),
        # ('MZ', 'Mizoram'),
        # ('NL', 'Nagaland'),
        # ('OR', 'Odisha[note 2]'),
        # ('PB', 'Punjab'),
        # ('RJ', 'Rajasthan'),
        # ('SK', 'Sikkim'),
        # ('TN', 'Tamil Nadu'),
        # ('TG', 'Telangana'),
        # ('TR', 'Tripura'),
        # ('UT', 'Uttarakhand'),
        # ('UP', 'Uttar Pradesh'),
        # ('WB', 'West Bengal'),
        # ('AN', 'Andaman and Nicobar Islands'),
        # ('CH', 'Chandigarh'),
        # ('DN', 'Dadra and Nagar Haveli'),
        # ('DD', 'Daman and Diu'),
        # ('DL', 'Delhi'),
        # ('LD', 'Lakshadweep'),
        # ('PY', 'Puducherry'),
    )
    # country
    COUNTRIES = (('IN', 'India'),)
    for c in COUNTRIES:
        Country.objects.create(iso_code=c[0], name=c[1])
    india = Country.objects.get(iso_code='IN')
    # state
    sts = []
    for st in INDIA_STATES:
        s = StateProvince(iso_code=st[0], name=st[1], country=india)
        sts.append(s)
    StateProvince.objects.bulk_create(sts)
    state = StateProvince.objects.first()
    # district
    d = District.objects.create(code="BU", name="Bangalore urban", state=state)
    # cities
    cs = [
        City(name='Bengaluru', state=state, is_capital=True, district=d),
        City(name='bangalore', state=state, is_capital=True, district=d),
        # City(name='Achalpur' , state_id ='MH', is_capital= False),
        # City(name='Adilabad' , state_id ='TG', is_capital= False),
        # City(name='Adityapur' , state_id ='JH', is_capital= False),
        # City(name='Adoni' , state_id ='AP', is_capital= False),
        # City(name='Agartala' , state_id ='TR', is_capital= True),
        # City(name='Agra' , state_id ='UP', is_capital= False),
        # City(name='Ahmedabad' , state_id ='GJ', is_capital= False),
        # City(name='Ahmednagar' , state_id ='MH', is_capital= False),
        # City(name='Aizawl' , state_id ='MZ', is_capital= False),
        # City(name='Ajmer' , state_id ='RJ', is_capital= False),
        # City(name='Akola' , state_id ='MH', is_capital= False),
        # City(name='Alappuzha' , state_id ='KL', is_capital= False),
        # City(name='Aligarh' , state_id ='UP', is_capital= False),
        # City(name='Allahabad' , state_id ='UP', is_capital= False),
        # City(name='Alwar' , state_id ='RJ', is_capital= False),
        # City(name='Ambikapur' , state_id ='CT', is_capital= False),
        # City(name='Amravati' , state_id ='MH', is_capital= False),
        # City(name='Amreli' , state_id ='GJ', is_capital= False),
        # City(name='Amritsar' , state_id ='PB', is_capital= False),
        # City(name='Amroha' , state_id ='UP', is_capital= False),
        # City(name='Anand' , state_id ='GJ', is_capital= False),
        # City(name='Anantapur' , state_id ='AP', is_capital= False),
        # City(name='Anantnag' , state_id ='JK', is_capital= False),
        # City(name='Arrah' , state_id ='BR', is_capital= False),
        # City(name='Asansol' , state_id ='WB', is_capital= False),
        # City(name='Aurangabad' , state_id ='MH', is_capital= False),
        # City(name='Aurangabad' , state_id ='BR', is_capital= False),
        # City(name='Azamgarh' , state_id ='UP', is_capital= False),
        # City(name='Bagaha' , state_id ='BR', is_capital= False),
        # City(name='Bahadurgarh' , state_id ='HR', is_capital= False),
        # City(name='Baharampur' , state_id ='WB', is_capital= False),
        # City(name='Bahraich' , state_id ='UP', is_capital= False),
        # City(name='Baleshwar Town' , state_id ='OR', is_capital= False),
        # City(name='Balurghat' , state_id ='WB', is_capital= False),
        # City(name='Bengaluru' , state_id ='KA', is_capital= True),
        # City(name='Bankura' , state_id ='WB', is_capital= False),
        # City(name='Baramula' , state_id ='JK', is_capital= False),
        # City(name='Baripada Town' , state_id ='OR', is_capital= False),
        # City(name='Barmer' , state_id ='RJ', is_capital= False),
        # City(name='Barnala' , state_id ='PB', is_capital= False),
        # City(name='Batala' , state_id ='PB', is_capital= False),
        # City(name='Bathinda' , state_id ='PB', is_capital= False),
        # City(name='Begusarai' , state_id ='BR', is_capital= False),
        # City(name='Belagavi' , state_id ='KA', is_capital= False),
        # City(name='Ballari' , state_id ='KA', is_capital= False),
        # City(name='Bettiah' , state_id ='BR', is_capital= False),
        # City(name='Bhadrak' , state_id ='OR', is_capital= False),
        # City(name='Bhagalpur' , state_id ='BR', is_capital= False),
        # City(name='Bharatpur' , state_id ='RJ', is_capital= False),
        # City(name='Bharuch' , state_id ='GJ', is_capital= False),
        # City(name='Bhavnagar' , state_id ='GJ', is_capital= False),
        # City(name='Bhilai Nagar' , state_id ='CT', is_capital= False),
        # City(name='Bhilwara' , state_id ='RJ', is_capital= False),
        # City(name='Bhimavaram' , state_id ='AP', is_capital= False),
        # City(name='Bhiwandi' , state_id ='MH', is_capital= False),
        # City(name='Bhiwani' , state_id ='HR', is_capital= False),
        # City(name='Bhopal' , state_id ='MP', is_capital= True),
        # City(name='Bhubaneswar' , state_id ='OR', is_capital= True),
        # City(name='Bhuj' , state_id ='GJ', is_capital= False),
        # City(name='Bikaner' , state_id ='RJ', is_capital= False),
        # City(name='Bilaspur' , state_id ='CT', is_capital= False),
        # City(name='Bokaro Steel City' , state_id ='JH', is_capital= False),
        # City(name='Brahmapur' , state_id ='OR', is_capital= False),
        # City(name='Buxar' , state_id ='BR', is_capital= False),
        # City(name='Chandausi' , state_id ='UP', is_capital= False),
        # City(name='Chandigarh' , state_id ='CH', is_capital= True),
        # City(name='Chennai' , state_id ='TN', is_capital= True),
        # City(name='Chikkamagaluru' , state_id ='KA', is_capital= False),
        # City(name='Chhapra' , state_id ='BR', is_capital= False),
        # City(name='Chilakaluripet' , state_id ='AP', is_capital= False),
        # City(name='Chittoor' , state_id ='AP', is_capital= False),
        # City(name='Coimbatore' , state_id ='TN', is_capital= False),
        # City(name='Cuttack' , state_id ='OR', is_capital= False),
        # City(name='Darbhanga' , state_id ='BR', is_capital= False),
        # City(name='Darjiling' , state_id ='WB', is_capital= False),
        # City(name='Davanagere' , state_id ='KA', is_capital= False),
        # City(name='Deesa' , state_id ='GJ', is_capital= False),
        # City(name='Dehradun' , state_id ='UT', is_capital= False),
        # City(name='Dehri-on-Sone' , state_id ='BR', is_capital= False),
        # City(name='Delhi' , state_id ='DL', is_capital= False),
        # City(name='Deoghar' , state_id ='JH', is_capital= False),
        # City(name='Dhanbad' , state_id ='JH', is_capital= False),
        # City(name='Dharmavaram' , state_id ='AP', is_capital= False),
        # City(name='Dhule' , state_id ='MH', is_capital= False),
        # City(name='Dibrugarh' , state_id ='AS', is_capital= False),
        # City(name='Dimapur' , state_id ='NL', is_capital= False),
        # # City(name='Kalyan-Dombivali' , state_id ='MH', is_capital= False),
        # City(name='Durg' , state_id ='CT', is_capital= False),
        # City(name='Eluru' , state_id ='AP', is_capital= False),
        # City(name='Erode' , state_id ='TN', is_capital= False),
        # City(name='English Bazar' , state_id ='WB', is_capital= False),
        # City(name='Etawah' , state_id ='UP', is_capital= False),
        # City(name='Faridabad' , state_id ='HR', is_capital= False),
        # City(name='Firozabad' , state_id ='UP', is_capital= False),
        # City(name='Firozpur' , state_id ='PB', is_capital= False),
        # City(name='Ganjbasoda' , state_id ='MP', is_capital= False),
        # City(name='Gaya' , state_id ='BR', is_capital= False),
        # City(name='Giridih' , state_id ='JH', is_capital= False),
        # City(name='Godhra' , state_id ='GJ', is_capital= False),
        # City(name='Gudivada' , state_id ='AP', is_capital= False),
        # City(name='Guntakal' , state_id ='AP', is_capital= False),
        # City(name='Guntur' , state_id ='AP', is_capital= False),
        # City(name='Gurgaon' , state_id ='HR', is_capital= False),
        # City(name='Guwahati' , state_id ='AS', is_capital= False),
        # City(name='Gwalior' , state_id ='MP', is_capital= False),
        # City(name='Hajipur' , state_id ='BR', is_capital= False),
        # City(name='Haldwani-cum-Kathgodam' , state_id ='UT', is_capital= False),
        # City(name='Hapur' , state_id ='UP', is_capital= False),
        # City(name='Hardwar' , state_id ='UT', is_capital= False),
        # City(name='Hazaribag' , state_id ='JH', is_capital= False),
        # City(name='Hindupur' , state_id ='AP', is_capital= False),
        # City(name='Hisar' , state_id ='HR', is_capital= False),
        # City(name='Hoshiarpur' , state_id ='PB', is_capital= False),
        # City(name='Hubli-Dharwad' , state_id ='KA', is_capital= False),
        # City(name='Hugli-Chinsurah' , state_id ='WB', is_capital= False),
        # City(name='Hyderabad' , state_id ='TG', is_capital= True),
        # City(name='Ichalkaranji' , state_id ='MH', is_capital= False),
        # City(name='Imphal' , state_id ='MN', is_capital= True),
        # City(name='Indore' , state_id ='MP', is_capital= False),
        # City(name='Jabalpur' , state_id ='MP', is_capital= False),
        # City(name='Jagdalpur' , state_id ='CT', is_capital= False),
        # City(name='Jaipur' , state_id ='RJ', is_capital= True),
        # City(name='Jalandhar' , state_id ='PB', is_capital= False),
        # City(name='Jalpaiguri' , state_id ='WB', is_capital= False),
        # City(name='Jamalpur' , state_id ='BR', is_capital= False),
        # City(name='Jammu' , state_id ='JK', is_capital= False),
        # City(name='Jamnagar' , state_id ='GJ', is_capital= False),
        # City(name='Jamshedpur' , state_id ='JH', is_capital= False),
        # City(name='Jehanabad' , state_id ='BR', is_capital= False),
        # City(name='Jhansi' , state_id ='UP', is_capital= False),
        # City(name='Jind' , state_id ='HR', is_capital= False),
        # City(name='Jodhpur' , state_id ='RJ', is_capital= False),
        # City(name='Kadapa' , state_id ='AP', is_capital= False),
        # City(name='Kaithal' , state_id ='HR', is_capital= False),
        # City(name='Kakinada' , state_id ='AP', is_capital= False),
        # City(name='Kalyan-Dombivali' , state_id ='MH', is_capital= False),
        # City(name='Kancheepuram' , state_id ='TN', is_capital= False),
        # City(name='Kanpur' , state_id ='UP', is_capital= False),
        # City(name='Kapurthala' , state_id ='PB', is_capital= False),
        # City(name='Karimnagar' , state_id ='TG', is_capital= False),
        # City(name='Karnal' , state_id ='HR', is_capital= False),
        # City(name='Karwar' , state_id ='KA', is_capital= False),
        # City(name='Kashipur' , state_id ='UT', is_capital= False),
        # City(name='Katihar' , state_id ='BR', is_capital= False),
        # City(name='Khammam' , state_id ='TG', is_capital= False),
        # City(name='Khanna' , state_id ='PB', is_capital= False),
        # City(name='Kharagpur' , state_id ='WB', is_capital= False),
        # City(name='Kishanganj' , state_id ='BR', is_capital= False),
        # City(name='Kochi' , state_id ='KL', is_capital= False),
        # City(name='Kolar' , state_id ='KA', is_capital= False),
        # City(name='Kolkata' , state_id ='WB', is_capital= False),
        # City(name='Kollam' , state_id ='KL', is_capital= False),
        # City(name='Korba' , state_id ='CT', is_capital= False),
        # City(name='Kozhikode' , state_id ='KL', is_capital= False),
        # City(name='Kurnool' , state_id ='AP', is_capital= False),
        # City(name='Lakhimpur' , state_id ='UP', is_capital= False),
        # City(name='Lalitpur' , state_id ='UP', is_capital= False),
        # City(name='Latur' , state_id ='MH', is_capital= False),
        # City(name='Loni' , state_id ='UP', is_capital= False),
        # City(name='Lucknow' , state_id ='UP', is_capital= True),
        # City(name='Ludhiana' , state_id ='PB', is_capital= False),
        # City(name='Machilipatnam' , state_id ='AP', is_capital= False),
        # City(name='Madanapalle' , state_id ='AP', is_capital= False),
        # City(name='Madurai' , state_id ='TN', is_capital= False),
        # City(name='Mahbubnagar' , state_id ='TG', is_capital= False),
        # City(name='Mahesana' , state_id ='GJ', is_capital= False),
        # City(name='Malappuram' , state_id ='KL', is_capital= False),
        # City(name='Malegaon' , state_id ='MH', is_capital= False),
        # City(name='Malerkotla' , state_id ='PB', is_capital= False),
        # City(name='Mandsaur' , state_id ='MP', is_capital= False),
        # City(name='Mandya' , state_id ='KA', is_capital= False),
        # City(name='Mangaluru' , state_id ='KA', is_capital= False),
        # City(name='Meerut' , state_id ='UP', is_capital= False),
        # City(name='Mira-Bhayandar' , state_id ='MH', is_capital= False),
        # City(name='Moga' , state_id ='PB', is_capital= False),
        # City(name='Moradabad' , state_id ='UP', is_capital= False),
        # City(name='Morena' , state_id ='MP', is_capital= False),
        # City(name='Morvi' , state_id ='GJ', is_capital= False),
        # City(name='Motihari' , state_id ='BR', is_capital= False),
        # City(name='Greater Mumbai' , state_id ='MH', is_capital= True),
        # City(name='Munger' , state_id ='BR', is_capital= False),
        # City(name='Murwara (Katni)' , state_id ='MP', is_capital= False),
        # City(name='Mysore' , state_id ='KA', is_capital= False),
        # City(name='Muzaffarpur' , state_id ='BR', is_capital= False),
        # City(name='Nabadwip' , state_id ='WB', is_capital= False),
        # City(name='Nadiad' , state_id ='GJ', is_capital= False),
        # City(name='Nagaon' , state_id ='AS', is_capital= False),
        # City(name='Nagapattinam' , state_id ='TN', is_capital= False),
        # City(name='Nagaur' , state_id ='RJ', is_capital= False),
        # City(name='Nagda' , state_id ='MP', is_capital= False),
        # City(name='Nagercoil' , state_id ='TN', is_capital= False),
        # City(name='Nagpur' , state_id ='MH', is_capital= False),
        # City(name='Naihati' , state_id ='WB', is_capital= False),
        # City(name='Nanded-Waghala' , state_id ='MH', is_capital= False),
        # City(name='Nandurbar' , state_id ='MH', is_capital= False),
        # City(name='Nandyal' , state_id ='AP', is_capital= False),
        # City(name='Narasaraopet' , state_id ='AP', is_capital= False),
        # City(name='Nashik' , state_id ='MH', is_capital= False),
        # City(name='Navi Mumbai' , state_id ='MH', is_capital= False),
        # City(name='Navsari' , state_id ='GJ', is_capital= False),
        # City(name='Neemuch' , state_id ='MP', is_capital= False),
        # City(name='Nellore' , state_id ='AP', is_capital= False),
        # City(name='New Delhi' , state_id ='DL', is_capital= True),
        # City(name='Neyveli (TS)' , state_id ='TN', is_capital= False),
        # City(name='Nizamabad' , state_id ='TG', is_capital= False),
        # City(name='Noida' , state_id ='UP', is_capital= False),
        # City(name='Ongole' , state_id ='AP', is_capital= False),
        # City(name='Orai' , state_id ='UP', is_capital= False),
        # City(name='Osmanabad' , state_id ='MH', is_capital= False),
        # City(name='Palanpur' , state_id ='GJ', is_capital= False),
        # City(name='Pali' , state_id ='RJ', is_capital= False),
        # City(name='Palwal' , state_id ='HR', is_capital= False),
        # City(name='Panchkula' , state_id ='HR', is_capital= False),
        # City(name='Panipat' , state_id ='HR', is_capital= False),
        # City(name='Saharanpur' , state_id ='UP', is_capital= False),
        # City(name='Saharsa' , state_id ='BR', is_capital= False),
        # City(name='Salem' , state_id ='TN', is_capital= False),
        # City(name='Sambalpur' , state_id ='OR', is_capital= False),
        # City(name='Sambhal' , state_id ='UP', is_capital= False),
        # City(name='Santipur' , state_id ='WB', is_capital= False),
        # City(name='Sasaram' , state_id ='BR', is_capital= False),
        # City(name='Tadepalligudem' , state_id ='AP', is_capital= False),
        # City(name='Tadpatri' , state_id ='AP', is_capital= False),
        # City(name='Tenali' , state_id ='AP', is_capital= False),
        # City(name='Thane' , state_id ='MH', is_capital= False),
        # City(name='Thanesar' , state_id ='HR', is_capital= False),
        # City(name='Thanjavur' , state_id ='TN', is_capital= False),
        # City(name='Thiruvananthapuram' , state_id ='KL', is_capital= False),
        # City(name='Thrissur' , state_id ='KL', is_capital= False),
        # City(name='Tiruchirappalli' , state_id ='TN', is_capital= False),
        # City(name='Tirunelveli' , state_id ='TN', is_capital= False),
        # City(name='Tirupati' , state_id ='AP', is_capital= False),
        # City(name='Tiruppur' , state_id ='TN', is_capital= False),
        # City(name='Tiruvannamalai' , state_id ='TN', is_capital= False),
        # City(name='Tonk' , state_id ='RJ', is_capital= False),
        # City(name='Tumkur' , state_id ='KA', is_capital= False),
        # City(name='Udaipur' , state_id ='RJ', is_capital= False),
        # City(name='Udgir' , state_id ='MH', is_capital= False),
        # City(name='Udupi' , state_id ='KA', is_capital= False),
        # City(name='Ujjain' , state_id ='MP', is_capital= False),
        # City(name='Unnao' , state_id ='UP', is_capital= False),
        # City(name='Vadodara' , state_id ='GJ', is_capital= False),
        # City(name='Valsad' , state_id ='GJ', is_capital= False),
        # City(name='Vapi' , state_id ='GJ', is_capital= False),
        # City(name='Varanasi' , state_id ='UP', is_capital= False),
        # City(name='Vasai-Virar' , state_id ='MH', is_capital= False),
        # City(name='Vellore' , state_id ='TN', is_capital= False),
        # City(name='Veraval' , state_id ='GJ', is_capital= False),
        # City(name='Vidisha' , state_id ='MP', is_capital= False),
        # City(name='Vijayawada' , state_id ='AP', is_capital= False),
        # City(name='Visakhapatnam' , state_id ='AP', is_capital= False),
        # City(name='Vizianagaram' , state_id ='AP', is_capital= False),
        # City(name='Warangal' , state_id ='TG', is_capital= False),
        # City(name='Wardha' , state_id ='MH', is_capital= False),
        # City(name='Yamunanagar' , state_id ='HR', is_capital= False),
        # City(name='Yavatmal' , state_id ='MH', is_capital= False),
    ]
    City.objects.bulk_create(cs)

    # zipcode ****
    # zipcode serviceable cash_on_delivery prepaid delivery_within_days city_name city district state country
    beng = City.objects.get(name="Bengaluru")
    z = ZipCode(zipcode="560029", serviceable=True, cash_on_delivery=True, prepaid=True, city_name="bangalore", city=beng, country=india, district=d, state=state)
    z.save()


def create_vendoradmin_group():
    group = Group.objects.create(name='vendoradmin')
