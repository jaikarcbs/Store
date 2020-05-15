from catalog.models import Country, StateProvince,  CompanyType, City
from company.models import CompanyProfile, Quote
from django.core.exceptions import ObjectDoesNotExist
from django.contrib.auth.models import Group, Permission
from django.db import transaction

def run():

    with transaction.atomic():
        import_country_states()
        create_vendoradmin_group()

        # setup company types
        COMPANY_TYPES = (
            'Individual', 'Sole Proprietorship', 'LLP/Partnership', 'Private Limited',)
        for type in COMPANY_TYPES:
            CompanyType.objects.create(name=type)

        state=StateProvince.objects.get(iso_code='KA')
        CompanyProfile.objects.create( title = u'test company' , description = u'' , \
            email = u'hemanthkumarc@gmail.com',  phone_1 = u'1234567890', phone_2 = u'', \
            phone_3 = u'', fax = u'', address_1 = u'#8, 2nd main, 1st cross,', \
            address_2 = u'balaji nagar, s.g. palya', city = u'bangalore', state =  state, \
            country = u'india', zip = u'560029', about_us = u'zxcv', facebook_url = u'',\
            twitter_url = u'', linkedin_url = u'' )
        Quote.objects.create( quote_text = u'zxcv zxcvzcxv zxv' , author = u'zxcvzxcv', source_title = u'zxcvzxv', is_active = True)


def import_country_states():

    try:
        Country.objects.get(iso_code='IN')
        return None
        # return HttpResponse('Country / States info already exists !!!')
    except ObjectDoesNotExist:
        pass

    INDIA_STATES = (('AP', 'Andhra Pradesh'),
    ('AR', 'Arunachal Pradesh'),
    ('AS', 'Assam'),
    ('BR', 'Bihar'),
    ('CT', 'Chhattisgarh'),
    ('GA', 'Goa'),
    ('GJ', 'Gujarat'),
    ('HR', 'Haryana'),
    ('HP', 'Himachal Pradesh'),
    ('JK', 'Jammu and Kashmir'),
    ('JH', 'Jharkhand'),
    ('KA', 'Karnataka'),
    ('KL', 'Kerala'),
    ('MP', 'Madhya Pradesh'),
    ('MH', 'Maharashtra'),
    ('MN', 'Manipur'),
    ('ML', 'Meghalaya'),
    ('MZ', 'Mizoram'),
    ('NL', 'Nagaland'),
    ('OR', 'Odisha[note 2]'),
    ('PB', 'Punjab'),
    ('RJ', 'Rajasthan'),
    ('SK', 'Sikkim'),
    ('TN', 'Tamil Nadu'),
    ('TG', 'Telangana'),
    ('TR', 'Tripura'),
    ('UT', 'Uttarakhand'),
    ('UP', 'Uttar Pradesh'),
    ('WB', 'West Bengal'),
    ('AN', 'Andaman and Nicobar Islands'),
    ('CH', 'Chandigarh'),
    ('DN', 'Dadra and Nagar Haveli'),
    ('DD', 'Daman and Diu'),
    ('DL', 'Delhi'),
    ('LD', 'Lakshadweep'),
    ('PY', 'Puducherry'), )

    COUNTRIES = (('IN', 'India'),)

    try:

        for c in COUNTRIES:
            Country.objects.create(iso_code=c[0], name=c[1])

        try:
            india = Country.objects.get(iso_code='IN')
        except Exception as e:
            raise e

        for st in INDIA_STATES:
            StateProvince.objects.create(iso_code=st[0], name=st[1], country=india)

        #create cities
        City.objects.create(name='Achalpur' , state_id ='MH', is_capital= False)
        City.objects.create(name='Adilabad' , state_id ='TG', is_capital= False)
        City.objects.create(name='Adityapur' , state_id ='JH', is_capital= False)
        City.objects.create(name='Adoni' , state_id ='AP', is_capital= False)
        City.objects.create(name='Agartala' , state_id ='TR', is_capital= True)
        City.objects.create(name='Agra' , state_id ='UP', is_capital= False)
        City.objects.create(name='Ahmedabad' , state_id ='GJ', is_capital= False)
        City.objects.create(name='Ahmednagar' , state_id ='MH', is_capital= False)
        City.objects.create(name='Aizawl' , state_id ='MZ', is_capital= False)
        City.objects.create(name='Ajmer' , state_id ='RJ', is_capital= False)
        City.objects.create(name='Akola' , state_id ='MH', is_capital= False)
        City.objects.create(name='Alappuzha' , state_id ='KL', is_capital= False)
        City.objects.create(name='Aligarh' , state_id ='UP', is_capital= False)
        City.objects.create(name='Allahabad' , state_id ='UP', is_capital= False)
        City.objects.create(name='Alwar' , state_id ='RJ', is_capital= False)
        City.objects.create(name='Ambikapur' , state_id ='CT', is_capital= False)
        City.objects.create(name='Amravati' , state_id ='MH', is_capital= False)
        City.objects.create(name='Amreli' , state_id ='GJ', is_capital= False)
        City.objects.create(name='Amritsar' , state_id ='PB', is_capital= False)
        City.objects.create(name='Amroha' , state_id ='UP', is_capital= False)
        City.objects.create(name='Anand' , state_id ='GJ', is_capital= False)
        City.objects.create(name='Anantapur' , state_id ='AP', is_capital= False)
        City.objects.create(name='Anantnag' , state_id ='JK', is_capital= False)
        City.objects.create(name='Arrah' , state_id ='BR', is_capital= False)
        City.objects.create(name='Asansol' , state_id ='WB', is_capital= False)
        City.objects.create(name='Aurangabad' , state_id ='MH', is_capital= False)
        City.objects.create(name='Aurangabad' , state_id ='BR', is_capital= False)
        City.objects.create(name='Azamgarh' , state_id ='UP', is_capital= False)
        City.objects.create(name='Bagaha' , state_id ='BR', is_capital= False)
        City.objects.create(name='Bahadurgarh' , state_id ='HR', is_capital= False)
        City.objects.create(name='Baharampur' , state_id ='WB', is_capital= False)
        City.objects.create(name='Bahraich' , state_id ='UP', is_capital= False)
        City.objects.create(name='Baleshwar Town' , state_id ='OR', is_capital= False)
        City.objects.create(name='Balurghat' , state_id ='WB', is_capital= False)
        City.objects.create(name='Bengaluru' , state_id ='KA', is_capital= True)
        City.objects.create(name='Bankura' , state_id ='WB', is_capital= False)
        City.objects.create(name='Baramula' , state_id ='JK', is_capital= False)
        City.objects.create(name='Baripada Town' , state_id ='OR', is_capital= False)
        City.objects.create(name='Barmer' , state_id ='RJ', is_capital= False)
        City.objects.create(name='Barnala' , state_id ='PB', is_capital= False)
        City.objects.create(name='Batala' , state_id ='PB', is_capital= False)
        City.objects.create(name='Bathinda' , state_id ='PB', is_capital= False)
        City.objects.create(name='Begusarai' , state_id ='BR', is_capital= False)
        City.objects.create(name='Belagavi' , state_id ='KA', is_capital= False)
        City.objects.create(name='Ballari' , state_id ='KA', is_capital= False)
        City.objects.create(name='Bettiah' , state_id ='BR', is_capital= False)
        City.objects.create(name='Bhadrak' , state_id ='OR', is_capital= False)
        City.objects.create(name='Bhagalpur' , state_id ='BR', is_capital= False)
        City.objects.create(name='Bharatpur' , state_id ='RJ', is_capital= False)
        City.objects.create(name='Bharuch' , state_id ='GJ', is_capital= False)
        City.objects.create(name='Bhavnagar' , state_id ='GJ', is_capital= False)
        City.objects.create(name='Bhilai Nagar' , state_id ='CT', is_capital= False)
        City.objects.create(name='Bhilwara' , state_id ='RJ', is_capital= False)
        City.objects.create(name='Bhimavaram' , state_id ='AP', is_capital= False)
        City.objects.create(name='Bhiwandi' , state_id ='MH', is_capital= False)
        City.objects.create(name='Bhiwani' , state_id ='HR', is_capital= False)
        City.objects.create(name='Bhopal' , state_id ='MP', is_capital= True)
        City.objects.create(name='Bhubaneswar' , state_id ='OR', is_capital= True)
        City.objects.create(name='Bhuj' , state_id ='GJ', is_capital= False)
        City.objects.create(name='Bikaner' , state_id ='RJ', is_capital= False)
        City.objects.create(name='Bilaspur' , state_id ='CT', is_capital= False)
        City.objects.create(name='Bokaro Steel City' , state_id ='JH', is_capital= False)
        City.objects.create(name='Brahmapur' , state_id ='OR', is_capital= False)
        City.objects.create(name='Buxar' , state_id ='BR', is_capital= False)
        City.objects.create(name='Chandausi' , state_id ='UP', is_capital= False)
        City.objects.create(name='Chandigarh' , state_id ='CH', is_capital= True)
        City.objects.create(name='Chennai' , state_id ='TN', is_capital= True)
        City.objects.create(name='Chikkamagaluru' , state_id ='KA', is_capital= False)
        City.objects.create(name='Chhapra' , state_id ='BR', is_capital= False)
        City.objects.create(name='Chilakaluripet' , state_id ='AP', is_capital= False)
        City.objects.create(name='Chittoor' , state_id ='AP', is_capital= False)
        City.objects.create(name='Coimbatore' , state_id ='TN', is_capital= False)
        City.objects.create(name='Cuttack' , state_id ='OR', is_capital= False)
        City.objects.create(name='Darbhanga' , state_id ='BR', is_capital= False)
        City.objects.create(name='Darjiling' , state_id ='WB', is_capital= False)
        City.objects.create(name='Davanagere' , state_id ='KA', is_capital= False)
        City.objects.create(name='Deesa' , state_id ='GJ', is_capital= False)
        City.objects.create(name='Dehradun' , state_id ='UT', is_capital= False)
        City.objects.create(name='Dehri-on-Sone' , state_id ='BR', is_capital= False)
        City.objects.create(name='Delhi' , state_id ='DL', is_capital= False)
        City.objects.create(name='Deoghar' , state_id ='JH', is_capital= False)
        City.objects.create(name='Dhanbad' , state_id ='JH', is_capital= False)
        City.objects.create(name='Dharmavaram' , state_id ='AP', is_capital= False)
        City.objects.create(name='Dhule' , state_id ='MH', is_capital= False)
        City.objects.create(name='Dibrugarh' , state_id ='AS', is_capital= False)
        City.objects.create(name='Dimapur' , state_id ='NL', is_capital= False)
        # City.objects.create(name='Kalyan-Dombivali' , state_id ='MH', is_capital= False)
        City.objects.create(name='Durg' , state_id ='CT', is_capital= False)
        City.objects.create(name='Eluru' , state_id ='AP', is_capital= False)
        City.objects.create(name='Erode' , state_id ='TN', is_capital= False)
        City.objects.create(name='English Bazar' , state_id ='WB', is_capital= False)
        City.objects.create(name='Etawah' , state_id ='UP', is_capital= False)
        City.objects.create(name='Faridabad' , state_id ='HR', is_capital= False)
        City.objects.create(name='Firozabad' , state_id ='UP', is_capital= False)
        City.objects.create(name='Firozpur' , state_id ='PB', is_capital= False)
        City.objects.create(name='Ganjbasoda' , state_id ='MP', is_capital= False)
        City.objects.create(name='Gaya' , state_id ='BR', is_capital= False)
        City.objects.create(name='Giridih' , state_id ='JH', is_capital= False)
        City.objects.create(name='Godhra' , state_id ='GJ', is_capital= False)
        City.objects.create(name='Gudivada' , state_id ='AP', is_capital= False)
        City.objects.create(name='Guntakal' , state_id ='AP', is_capital= False)
        City.objects.create(name='Guntur' , state_id ='AP', is_capital= False)
        City.objects.create(name='Gurgaon' , state_id ='HR', is_capital= False)
        City.objects.create(name='Guwahati' , state_id ='AS', is_capital= False)
        City.objects.create(name='Gwalior' , state_id ='MP', is_capital= False)
        City.objects.create(name='Hajipur' , state_id ='BR', is_capital= False)
        City.objects.create(name='Haldwani-cum-Kathgodam' , state_id ='UT', is_capital= False)
        City.objects.create(name='Hapur' , state_id ='UP', is_capital= False)
        City.objects.create(name='Hardwar' , state_id ='UT', is_capital= False)
        City.objects.create(name='Hazaribag' , state_id ='JH', is_capital= False)
        City.objects.create(name='Hindupur' , state_id ='AP', is_capital= False)
        City.objects.create(name='Hisar' , state_id ='HR', is_capital= False)
        City.objects.create(name='Hoshiarpur' , state_id ='PB', is_capital= False)
        City.objects.create(name='Hubli-Dharwad' , state_id ='KA', is_capital= False)
        City.objects.create(name='Hugli-Chinsurah' , state_id ='WB', is_capital= False)
        City.objects.create(name='Hyderabad' , state_id ='TG', is_capital= True)
        City.objects.create(name='Ichalkaranji' , state_id ='MH', is_capital= False)
        City.objects.create(name='Imphal' , state_id ='MN', is_capital= True)
        City.objects.create(name='Indore' , state_id ='MP', is_capital= False)
        City.objects.create(name='Jabalpur' , state_id ='MP', is_capital= False)
        City.objects.create(name='Jagdalpur' , state_id ='CT', is_capital= False)
        City.objects.create(name='Jaipur' , state_id ='RJ', is_capital= True)
        City.objects.create(name='Jalandhar' , state_id ='PB', is_capital= False)
        City.objects.create(name='Jalpaiguri' , state_id ='WB', is_capital= False)
        City.objects.create(name='Jamalpur' , state_id ='BR', is_capital= False)
        City.objects.create(name='Jammu' , state_id ='JK', is_capital= False)
        City.objects.create(name='Jamnagar' , state_id ='GJ', is_capital= False)
        City.objects.create(name='Jamshedpur' , state_id ='JH', is_capital= False)
        City.objects.create(name='Jehanabad' , state_id ='BR', is_capital= False)
        City.objects.create(name='Jhansi' , state_id ='UP', is_capital= False)
        City.objects.create(name='Jind' , state_id ='HR', is_capital= False)
        City.objects.create(name='Jodhpur' , state_id ='RJ', is_capital= False)
        City.objects.create(name='Kadapa' , state_id ='AP', is_capital= False)
        City.objects.create(name='Kaithal' , state_id ='HR', is_capital= False)
        City.objects.create(name='Kakinada' , state_id ='AP', is_capital= False)
        City.objects.create(name='Kalyan-Dombivali' , state_id ='MH', is_capital= False)
        City.objects.create(name='Kancheepuram' , state_id ='TN', is_capital= False)
        City.objects.create(name='Kanpur' , state_id ='UP', is_capital= False)
        City.objects.create(name='Kapurthala' , state_id ='PB', is_capital= False)
        City.objects.create(name='Karimnagar' , state_id ='TG', is_capital= False)
        City.objects.create(name='Karnal' , state_id ='HR', is_capital= False)
        City.objects.create(name='Karwar' , state_id ='KA', is_capital= False)
        City.objects.create(name='Kashipur' , state_id ='UT', is_capital= False)
        City.objects.create(name='Katihar' , state_id ='BR', is_capital= False)
        City.objects.create(name='Khammam' , state_id ='TG', is_capital= False)
        City.objects.create(name='Khanna' , state_id ='PB', is_capital= False)
        City.objects.create(name='Kharagpur' , state_id ='WB', is_capital= False)
        City.objects.create(name='Kishanganj' , state_id ='BR', is_capital= False)
        City.objects.create(name='Kochi' , state_id ='KL', is_capital= False)
        City.objects.create(name='Kolar' , state_id ='KA', is_capital= False)
        City.objects.create(name='Kolkata' , state_id ='WB', is_capital= False)
        City.objects.create(name='Kollam' , state_id ='KL', is_capital= False)
        City.objects.create(name='Korba' , state_id ='CT', is_capital= False)
        City.objects.create(name='Kozhikode' , state_id ='KL', is_capital= False)
        City.objects.create(name='Kurnool' , state_id ='AP', is_capital= False)
        City.objects.create(name='Lakhimpur' , state_id ='UP', is_capital= False)
        City.objects.create(name='Lalitpur' , state_id ='UP', is_capital= False)
        City.objects.create(name='Latur' , state_id ='MH', is_capital= False)
        City.objects.create(name='Loni' , state_id ='UP', is_capital= False)
        City.objects.create(name='Lucknow' , state_id ='UP', is_capital= True)
        City.objects.create(name='Ludhiana' , state_id ='PB', is_capital= False)
        City.objects.create(name='Machilipatnam' , state_id ='AP', is_capital= False)
        City.objects.create(name='Madanapalle' , state_id ='AP', is_capital= False)
        City.objects.create(name='Madurai' , state_id ='TN', is_capital= False)
        City.objects.create(name='Mahbubnagar' , state_id ='TG', is_capital= False)
        City.objects.create(name='Mahesana' , state_id ='GJ', is_capital= False)
        City.objects.create(name='Malappuram' , state_id ='KL', is_capital= False)
        City.objects.create(name='Malegaon' , state_id ='MH', is_capital= False)
        City.objects.create(name='Malerkotla' , state_id ='PB', is_capital= False)
        City.objects.create(name='Mandsaur' , state_id ='MP', is_capital= False)
        City.objects.create(name='Mandya' , state_id ='KA', is_capital= False)
        City.objects.create(name='Mangaluru' , state_id ='KA', is_capital= False)
        City.objects.create(name='Meerut' , state_id ='UP', is_capital= False)
        City.objects.create(name='Mira-Bhayandar' , state_id ='MH', is_capital= False)
        City.objects.create(name='Moga' , state_id ='PB', is_capital= False)
        City.objects.create(name='Moradabad' , state_id ='UP', is_capital= False)
        City.objects.create(name='Morena' , state_id ='MP', is_capital= False)
        City.objects.create(name='Morvi' , state_id ='GJ', is_capital= False)
        City.objects.create(name='Motihari' , state_id ='BR', is_capital= False)
        City.objects.create(name='Greater Mumbai' , state_id ='MH', is_capital= True)
        City.objects.create(name='Munger' , state_id ='BR', is_capital= False)
        City.objects.create(name='Murwara (Katni)' , state_id ='MP', is_capital= False)
        City.objects.create(name='Mysore' , state_id ='KA', is_capital= False)
        City.objects.create(name='Muzaffarpur' , state_id ='BR', is_capital= False)
        City.objects.create(name='Nabadwip' , state_id ='WB', is_capital= False)
        City.objects.create(name='Nadiad' , state_id ='GJ', is_capital= False)
        City.objects.create(name='Nagaon' , state_id ='AS', is_capital= False)
        City.objects.create(name='Nagapattinam' , state_id ='TN', is_capital= False)
        City.objects.create(name='Nagaur' , state_id ='RJ', is_capital= False)
        City.objects.create(name='Nagda' , state_id ='MP', is_capital= False)
        City.objects.create(name='Nagercoil' , state_id ='TN', is_capital= False)
        City.objects.create(name='Nagpur' , state_id ='MH', is_capital= False)
        City.objects.create(name='Naihati' , state_id ='WB', is_capital= False)
        City.objects.create(name='Nanded-Waghala' , state_id ='MH', is_capital= False)
        City.objects.create(name='Nandurbar' , state_id ='MH', is_capital= False)
        City.objects.create(name='Nandyal' , state_id ='AP', is_capital= False)
        City.objects.create(name='Narasaraopet' , state_id ='AP', is_capital= False)
        City.objects.create(name='Nashik' , state_id ='MH', is_capital= False)
        City.objects.create(name='Navi Mumbai' , state_id ='MH', is_capital= False)
        City.objects.create(name='Navsari' , state_id ='GJ', is_capital= False)
        City.objects.create(name='Neemuch' , state_id ='MP', is_capital= False)
        City.objects.create(name='Nellore' , state_id ='AP', is_capital= False)
        City.objects.create(name='New Delhi' , state_id ='DL', is_capital= True)
        City.objects.create(name='Neyveli (TS)' , state_id ='TN', is_capital= False)
        City.objects.create(name='Nizamabad' , state_id ='TG', is_capital= False)
        City.objects.create(name='Noida' , state_id ='UP', is_capital= False)
        City.objects.create(name='Ongole' , state_id ='AP', is_capital= False)
        City.objects.create(name='Orai' , state_id ='UP', is_capital= False)
        City.objects.create(name='Osmanabad' , state_id ='MH', is_capital= False)
        City.objects.create(name='Palanpur' , state_id ='GJ', is_capital= False)
        City.objects.create(name='Pali' , state_id ='RJ', is_capital= False)
        City.objects.create(name='Palwal' , state_id ='HR', is_capital= False)
        City.objects.create(name='Panchkula' , state_id ='HR', is_capital= False)
        City.objects.create(name='Panipat' , state_id ='HR', is_capital= False)
        City.objects.create(name='Saharanpur' , state_id ='UP', is_capital= False)
        City.objects.create(name='Saharsa' , state_id ='BR', is_capital= False)
        City.objects.create(name='Salem' , state_id ='TN', is_capital= False)
        City.objects.create(name='Sambalpur' , state_id ='OR', is_capital= False)
        City.objects.create(name='Sambhal' , state_id ='UP', is_capital= False)
        City.objects.create(name='Santipur' , state_id ='WB', is_capital= False)
        City.objects.create(name='Sasaram' , state_id ='BR', is_capital= False)
        City.objects.create(name='Tadepalligudem' , state_id ='AP', is_capital= False)
        City.objects.create(name='Tadpatri' , state_id ='AP', is_capital= False)
        City.objects.create(name='Tenali' , state_id ='AP', is_capital= False)
        City.objects.create(name='Thane' , state_id ='MH', is_capital= False)
        City.objects.create(name='Thanesar' , state_id ='HR', is_capital= False)
        City.objects.create(name='Thanjavur' , state_id ='TN', is_capital= False)
        City.objects.create(name='Thiruvananthapuram' , state_id ='KL', is_capital= False)
        City.objects.create(name='Thrissur' , state_id ='KL', is_capital= False)
        City.objects.create(name='Tiruchirappalli' , state_id ='TN', is_capital= False)
        City.objects.create(name='Tirunelveli' , state_id ='TN', is_capital= False)
        City.objects.create(name='Tirupati' , state_id ='AP', is_capital= False)
        City.objects.create(name='Tiruppur' , state_id ='TN', is_capital= False)
        City.objects.create(name='Tiruvannamalai' , state_id ='TN', is_capital= False)
        City.objects.create(name='Tonk' , state_id ='RJ', is_capital= False)
        City.objects.create(name='Tumkur' , state_id ='KA', is_capital= False)
        City.objects.create(name='Udaipur' , state_id ='RJ', is_capital= False)
        City.objects.create(name='Udgir' , state_id ='MH', is_capital= False)
        City.objects.create(name='Udupi' , state_id ='KA', is_capital= False)
        City.objects.create(name='Ujjain' , state_id ='MP', is_capital= False)
        City.objects.create(name='Unnao' , state_id ='UP', is_capital= False)
        City.objects.create(name='Vadodara' , state_id ='GJ', is_capital= False)
        City.objects.create(name='Valsad' , state_id ='GJ', is_capital= False)
        City.objects.create(name='Vapi' , state_id ='GJ', is_capital= False)
        City.objects.create(name='Varanasi' , state_id ='UP', is_capital= False)
        City.objects.create(name='Vasai-Virar' , state_id ='MH', is_capital= False)
        City.objects.create(name='Vellore' , state_id ='TN', is_capital= False)
        City.objects.create(name='Veraval' , state_id ='GJ', is_capital= False)
        City.objects.create(name='Vidisha' , state_id ='MP', is_capital= False)
        City.objects.create(name='Vijayawada' , state_id ='AP', is_capital= False)
        City.objects.create(name='Visakhapatnam' , state_id ='AP', is_capital= False)
        City.objects.create(name='Vizianagaram' , state_id ='AP', is_capital= False)
        City.objects.create(name='Warangal' , state_id ='TG', is_capital= False)
        City.objects.create(name='Wardha' , state_id ='MH', is_capital= False)
        City.objects.create(name='Yamunanagar' , state_id ='HR', is_capital= False)
        City.objects.create(name='Yavatmal' , state_id ='MH', is_capital= False)
    except Exception as e:
        raise e

    return None

    # return HttpResponse("country and states data imported !")


def create_vendoradmin_group():

    try:
        Group.objects.get(name='vendoradmin')
        # return HttpResponse('vendoradmin group already exists !!!')
        return None
    except ObjectDoesNotExist:
        pass

    try:

        group = Group.objects.create(name='vendoradmin')


        vendoradmin_perms = [
            'change_searchterm',
            'change_productview',
            'add_query',
            'change_query',
            'add_conversation',
            'change_conversation',
            'add_customercredit',
            'change_customercredit',
            'delete_customercredit',
            'add_creditreconciliation',
            'change_creditreconciliation',
            'delete_creditreconciliation',
            'change_creditreconciliationsummary',
            'change_country',
            'add_productbundlestrategy',
            'change_stateprovince',
            'change_city',
            'change_wishlist',
            'change_taxclass',
            'change_wishlistitem',
            'change_entrytax',
            'change_freeshippingstrategy',
            'delete_freeshippingstrategy',
            'change_shippingcharges_slab',
            'change_buysomegetsomefreestrategy',
            'delete_buysomegetsomefreestrategy',
            'add_discountstrategy',
            'change_discountstrategy',
            'delete_discountstrategy',
            'change_deliveryoption',
            'change_productbundlestrategy',
            'delete_productbundlestrategy',
            'add_bundleitem',
            'change_bundleitem',
            'delete_bundleitem',
            'change_vendor',
            'change_promotion',
            'add_vendoradminuser',
            'change_vendoradminuser',
            'delete_vendoradminuser',
            'delete_discount',
            'add_vendorbanner',
            'change_category',
            'change_categorysummary',
            'change_attributeoption',
            'change_productattributesummary',
            'delete_productstockrecord',
            'change_product',
            'add_promotion',
            'change_productcategories',
            'add_productstockrecord',
            'change_productstockrecord',
            'change_vendorbanner',
            'delete_vendorbanner',
            'change_productstocksummary',
            'change_vendorbanneritem',
            'add_vendorbanneritem',
            'change_productattribute',
            'add_discount',
            'add_vendorproduct',
            'change_vendorproduct',
            'change_vendorbasedcommission',
            'change_discount',
            'delete_vendorbanneritem',
            'change_vendorrange',
            'delete_vendorrange',
            'add_vendorrangeitem',
            'change_vendorrangeitem',
            'delete_vendorrangeitem',
            'change_productreview',
            'add_freeshippingstrategy',
            'change_userprofile',
            'change_cartitem',
            'change_cash_on_delivery_charges',
            'change_order',
            'change_orderitem',
            'change_productstockissue',
            'add_buysomegetsomefreestrategy',
            'delete_vendorproduct',
            'add_vendorrange',
            'delete_promotion',
        ]

        # vendoradmin_perms = [
        #     'change_vendor',#shd be able to edit vendor profile
        #     'add_vendoradminuser',#shd be able to manage vendoradmins
        #     'change_vendoradminuser',
        #     'delete_vendoradminuser',
        #     'add_productstockrecord',
        #     'change_productstockrecord',
        #     'delete_productstockrecord',
        #     'add_vendorproduct',#shd be able to manage vendor product mappings
        #     'change_vendorproduct',
        #     'delete_vendorproduct',
        #     'add_customercredit',#shd be able to manage customer credit
        #     'change_customercredit',
        #     'delete_customercredit',
        #     'add_creditreconciliation',#shd be able to manage customer credit reconciliation
        #     'change_creditreconciliation',
        #     'delete_creditreconciliation',
        #     'add_promotion',#shd be able to setup promotions
        #     'change_promotion',
        #     'delete_promotion',
        #     'add_discount',
        #     'change_discount',
        #     'delete_discount',
        #     'add_freeshippingstrategy',
        #     'change_freeshippingstrategy',
        #     'delete_freeshippingstrategy',
        #     'add_buysomegetsomefreestrategy',
        #     'change_buysomegetsomefreestrategy',
        #     'delete_buysomegetsomefreestrategy',
        #     'add_discountstrategy',
        #     'change_discountstrategy',
        #     'delete_discountstrategy',
        #     'add_productbundlestrategy',
        #     'change_productbundlestrategy',
        #     'delete_productbundlestrategy',
        #     'add_bundleitem',
        #     'change_bundleitem',
        #     'delete_bundleitem',
        #     'add_vendorrange',#shd be able to setup ranges
        #     'change_vendorrange',
        #     'delete_vendorrange',
        #     'add_vendorrangeitem',
        #     'change_vendorrangeitem',
        #     'delete_vendorrangeitem',
        #     'add_vendorbanner',#shd be able to setup banners in vendor page
        #     'change_vendorbanner',
        #     'delete_vendorbanner',
        #     'add_vendorbanneritem',
        #     'change_vendorbanneritem',
        #     'delete_vendorbanneritem',]


        for perm in vendoradmin_perms:
            try:
                grpPerm = Permission.objects.get(codename=perm)
                group.permissions.add(grpPerm)
            except ObjectDoesNotExist:
                print( "%s does not exist !" % perm)
                # raise e

    except Exception as e:
        raise e
    return None
    # return HttpResponse("vendoradmin group created !")
