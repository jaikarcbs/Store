# scripts/delete_all_questions.py

from django.db.models import F
from catalog.models import City
from myutils.soundex_code import soundex
from accounts.models import UserProfile, CustomerSummary, RegisteredYearCode
from django.db.models import Max

from checkout.models import Invoice, Order
from django.db import transaction


def update_city_soundex_code():
    cities = City.objects.all()

    for city in cities:
        code = soundex(city.name, len=4)
        city.soundex_code = code
        city.save()


# def update_user_profile():
#     user_qs = UserProfile.objects.all().select_related('city')

#     for user in user_qs:
#         code = soundex(user.city.name, len=4)
#         user.city_soundex_code = code
#         user.save()


def create_registered_year_codes():

    qs = RegisteredYearCode.objects.all()

    if not qs:
        RegisteredYearCode.objects.create(code='zz', year=2015)
        RegisteredYearCode.objects.create(code='A', year=2016)
        RegisteredYearCode.objects.create(code='B', year=2017)
        RegisteredYearCode.objects.create(code='C', year=2018)
        RegisteredYearCode.objects.create(code='D', year=2019)
        RegisteredYearCode.objects.create(code='E', year=2020)
        RegisteredYearCode.objects.create(code='F', year=2021)
        RegisteredYearCode.objects.create(code='G', year=2022)
        RegisteredYearCode.objects.create(code='H', year=2023)
        RegisteredYearCode.objects.create(code='I', year=2024)
        RegisteredYearCode.objects.create(code='J', year=2025)
        RegisteredYearCode.objects.create(code='K', year=2026)
        RegisteredYearCode.objects.create(code='L', year=2027)
        RegisteredYearCode.objects.create(code='M', year=2028)
        RegisteredYearCode.objects.create(code='N', year=2029)
        RegisteredYearCode.objects.create(code='O', year=2030)
        RegisteredYearCode.objects.create(code='P', year=2031)
        RegisteredYearCode.objects.create(code='Q', year=2032)
        RegisteredYearCode.objects.create(code='R', year=2033)
        RegisteredYearCode.objects.create(code='S', year=2034)
        RegisteredYearCode.objects.create(code='T', year=2035)
        RegisteredYearCode.objects.create(code='U', year=2036)
        RegisteredYearCode.objects.create(code='V', year=2037)
        RegisteredYearCode.objects.create(code='W', year=2038)
        RegisteredYearCode.objects.create(code='X', year=2039)
        RegisteredYearCode.objects.create(code='Y', year=2040)
        RegisteredYearCode.objects.create(code='Z', year=2041)


# def update_registered_year_code():

#     year_code_dict = {
#         '2015': 'a',
#         '2016': 'A',
#         '2017': 'B',
#         '2018': 'C',
#         '2019': 'D',
#         '2020': 'E',
#         '2021': 'F',
#         '2022': 'G',
#         '2023': 'H',
#         '2024': 'I',
#         '2025': 'J',
#         '2026': 'K',
#         '2027': 'L',
#         '2028': 'M',
#         '2029': 'N',
#         '2030': 'O',
#         '2031': 'P',
#         '2032': 'Q',
#         '2033': 'R',
#         '2034': 'S',
#         '2035': 'T',
#         '2036': 'U',
#         '2037': 'V',
#         '2038': 'W',
#         '2039': 'X',
#         '2040': 'Y',
#         '2041': 'Z',
#     }

#     user_qs = UserProfile.objects.all().order_by('created')

#     for user in user_qs:
#         user.registered_year_code = year_code_dict.get(str(user.created.year), '')
#         user.save()


# def update_customer_rank():
#     user_qs = UserProfile.objects.all().select_related('city').\
#         order_by('city__state_id', 'city_soundex_code', 'created')

#     rank = 1
#     curr_state = None
#     curr_city = None
#     for user in user_qs:
#         # print user.__dict__

#         if curr_city == None:
#             curr_city = user.city_soundex_code
#         if curr_state == None:
#             curr_state = user.city.state_id

#         # reset customer rank = 1
#         if curr_city != user.city_soundex_code:
#             rank = 1
#             curr_city = user.city_soundex_code

#         # reset rank if state is different as well
#         if curr_city == user.city_soundex_code and curr_state != user.city.state_id:
#             rank = 1
#             curr_state = user.city.state_id

#         user.nth_customer_in_city = rank
#         user.save()
#         rank += 1


# def update_customer_summary():

#     user_qs = UserProfile.objects.values('city__state_id' , 'city_soundex_code').\
#         annotate(rank=Max('nth_customer_in_city')).order_by('city__state_id', 'city_soundex_code')

#     for summ in user_qs:
#         CustomerSummary.objects.create(state_id=summ['city__state_id'],
#                                        city_soundex_code=summ['city_soundex_code'], last_customer_num=summ['rank'])


def update_user_profile2():

    us = UserProfile.objects.all().select_related('city').order_by('created')

    reg_codes_qs = RegisteredYearCode.objects.all()
    reg_codes_dict = dict([(str(r.year), r.code) for r in reg_codes_qs])

    for u in us:
        if u.city:
            with transaction.atomic():

                u.city_soundex_code = u.city.soundex_code
                registered_year_code = reg_codes_dict.get(str(u.created.year))

                u.registered_year_code = registered_year_code

                state_id = u.city.state_id
                city_soundex_code = u.city.soundex_code

                try:
                    summ = CustomerSummary.objects.get(state_id=state_id, city_soundex_code=city_soundex_code)
                    last_customer_num = summ.last_customer_num
                    nth_customer_in_city = last_customer_num + 1

                    CustomerSummary.objects.filter(state_id=state_id, city_soundex_code=city_soundex_code, last_customer_num=last_customer_num).update(last_customer_num=F('last_customer_num') + 1)
                except CustomerSummary.DoesNotExist:
                    nth_customer_in_city = 1
                    last_customer_num = 1
                    CustomerSummary.objects.create(state_id=state_id, city_soundex_code=city_soundex_code, last_customer_num=last_customer_num)

                u.nth_customer_in_city = nth_customer_in_city
                u.save()


def generate_invoice_for_existing_orders():

    os = Order.objects.filter(status__in=[Order.SHIPPED, Order.COMPLETED])

    invs = Invoice.objects.filter(order__status__in=[Order.SHIPPED, Order.COMPLETED])

    existing_inv_dict = dict([(i.order_id, i) for i in invs])

    for o in os:
        if o.id in existing_inv_dict:
            pass
        else:
            # generate inv
            Invoice.create_from_order(o, None)


def run():
    # try:
    #     update_city_soundex_code()

    # except Exception as e:
    #     print e
    #     raise e

    # create_registered_year_codes()

    # try:
    #     update_user_profile2()
    # except Exception as e:
    #     print e
    #     raise e

    try:
        generate_invoice_for_existing_orders()
    except Exception as e:
        print (e)
        raise e





# Taxclass.objects.create(title='I Gst 0%' , tax_percent= decimal.Decimal( '0'))
# Taxclass.objects.create(title='I Gst 5%' , tax_percent= decimal.Decimal( '5'))
# Taxclass.objects.create(title='I Gst 12%' , tax_percent= decimal.Decimal( '12'))
# Taxclass.objects.create(title='I Gst 18%' , tax_percent= decimal.Decimal( '18'))
# Taxclass.objects.create(title='I Gst 28%' , tax_percent= decimal.Decimal( '28'))
# Taxclass.objects.create(title='C Gst 0%' , tax_percent= decimal.Decimal( '0'))
# Taxclass.objects.create(title='C Gst 2.5%' , tax_percent= decimal.Decimal( '2.5'))
# Taxclass.objects.create(title='C Gst 6%' , tax_percent= decimal.Decimal( '6'))
# Taxclass.objects.create(title='C Gst 9%' , tax_percent= decimal.Decimal( '9'))
# Taxclass.objects.create(title='C Gst 14%' , tax_percent= decimal.Decimal( '14'))
# Taxclass.objects.create(title='S Gst 0%' , tax_percent= decimal.Decimal( '0'))
# Taxclass.objects.create(title='S Gst 2.5%' , tax_percent= decimal.Decimal( '2.5'))
# Taxclass.objects.create(title='S Gst 6%' , tax_percent= decimal.Decimal( '6'))
# Taxclass.objects.create(title='S Gst 9%' , tax_percent= decimal.Decimal( '9'))
# Taxclass.objects.create(title='S Gst 14%' , tax_percent= decimal.Decimal( '14'))
