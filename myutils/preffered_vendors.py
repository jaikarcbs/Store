import logging

from django.conf import settings
from django.contrib.gis.geoip2 import GeoIP2
from ipware.ip import get_ip
from myecommshop.settings import DEFAULT_FALLBACK_CITY
from django.http import Http404
from catalog.models import Vendor, City, ZipCode, VendorZipCode

logger = logging.getLogger(__name__)


def get_city_object(city, pincode=None):
    city_obj = None
    pin = None
    # print(city)
    if city and type(city) == str:
        cities = City.objects.filter(name__iexact=city)
        if cities:
            city_obj = cities.first()

            if pincode:
                pin = pincode
            else:
                try:
                    pin = city_obj.zipcodes.first().zipcode
                except Exception as e:
                    pass

    return city_obj, pin


# def get_pincode_from_city(city):
#     city = get_city_object(city)
#     pincode = city.zipcodes.first().zipcode
#     return pincode


# def get_city_name(city):
#     if type(city) == str:
#         city_name = city
#     else:
#         city_name = city.name
#     return city_name


def normalize_city(city):
    city_dict = {'Bangalore': 'Bengaluru', }

    if city in city_dict:
        return city_dict[city]
    else:
        return city


def get_pref_vendors(request):
    if settings.ECOMM_COUNTRY == "UK":
        if request.method == 'POST':
            import requests
            postdata = request.POST.copy()
            if "submit" in postdata and postdata['submit'] == 'Go':
                postcode = postdata.get('user_pref_pincode', None)
                vendor_slug = postdata.get('vendor', None)
            # print(pin,"fdffdfddf")
                r = requests.get('https://api.postcodes.io/postcodes/%s/validate' % (postcode,))
                # print(r.json())
                is_valid = r.json().get('result')
                if not is_valid:
                    raise Http404("Invalid postcode %s" % postcode)
                else:
                    postcodes_split = str(postcode).split(" ")
                    outcode = postcodes_split[0]   

                    # vendor = Vendor.objects.get(slug=vendor_slug)
                    # v_zp = VendorZipCode.objects.filter(vendor__slug=str(vendor_slug),outward_code=outcode )
                    v_zp = VendorZipCode.objects.filter(vendor__slug=vendor_slug, outward_code=outcode)
                    # v_zp = VendorZipCode.objects.get(vendor__slug=str(vendor_slug),outward_code=outcode )
                    if not v_zp:
                        raise Http404("Service to  postcode  %s is not available" % postcode)
                    else:
                        request.session['user_pref_pincode'] = postcode





        # print("all approved vendors")
        return Vendor.objects.filter(status='approved')
    def get_vendors_from_city(city, pincode=None):
        # assert city
        # if type(city) == str:
        #     cities = City.objects.filter(name__exact=city)
        #     city = cities.first()
        if not city:
            return []

        preferred_vendors = Vendor.objects.filter(locations=city, status='approved')
        if not preferred_vendors:

            if pincode:

                zipcode = None

                try:
                    zipcode = ZipCode.objects.get(zipcode=pincode)

                    district_cities = zipcode.district.cities.all()
                    if district_cities:
                        preferred_vendors = Vendor.objects.filter(locations__in=district_cities, status='approved') \
                            .distinct()
                        if not preferred_vendors:
                            capital_city_qs = City.objects.filter(state_id=city.state_id, is_capital=True)
                            if capital_city_qs:
                                preferred_vendors = Vendor.objects.filter(locations__id=capital_city_qs[0].id, status='approved')
                except ZipCode.DoesNotExist:
                    pass

            else:
                capital_city_qs = City.objects.filter(state_id=city.state_id, is_capital=True)
                if capital_city_qs:
                    preferred_vendors = Vendor.objects.filter(locations__id=capital_city_qs[0].id, status='approved')

        return preferred_vendors

    def get_city_from_pincode(request, pincode):
        city = None
        try:
            zipcode = ZipCode.objects.get(zipcode=pincode)
            if zipcode.city:
                city = zipcode.city
                # user_pref_city = zipcode.city_name
                # request.session['user_pref_pincode'] = pincode
                # request.session['user_pref_city'] = user_pref_city
            elif zipcode.city_name:
                cities = City.objects.filter(name__iexact=zipcode.city_name)
                if cities:
                    city = cities.first()
                    # user_pref_city = zipcode.city_name
                    # request.session['user_pref_pincode'] = pincode
                    # request.session['user_pref_city'] = user_pref_city
        except ZipCode.DoesNotExist:
            pass

        return city

    def get_pin_code(request):
        pin = None

        # from session
        if 'user_pref_pincode' in request.session:
            pin = request.session['user_pref_pincode']

        # override from useriput
        if request.method == 'POST':
            postdata = request.POST.copy()
            if "submit" in postdata and postdata['submit'] == 'Go':
                pin = postdata.get('user_pref_pincode', None)

        if not pin and (request.user.is_authenticated and not request.user.is_staff):
            pin = request.user.userprofile.shipping_zip

        return pin

    def get_city_from_ip_addr(request):
        city = None
        pin = None
        if 'user_city_by_ipaddress' in request.session:
            city = request.session['user_city_by_ipaddress']
            # pin = request.session['user_city_by_ipaddress']

        if not city:
            ip = get_ip(request)

            if settings.DEBUG:
                ip = "122.178.255.249"

            city = None

            g = GeoIP2()
            try:
                geo_city = g.city(ip)
                if geo_city:
                    city = geo_city.get('city', None)
                    pin = geo_city.get('zipcode', None)
            except Exception as e:
                logger.exception("geoip2 - Unable to fetch city from ip")

        city_obj = None
        pincode = None
        if city:
            city_obj, pincode = get_city_object(city, pin)

        # print(city_obj, pincode)

        return city_obj, pincode

    # func start ************
    vs = None
    pincode = get_pin_code(request)

    if pincode:
        city = get_city_from_pincode(request, pincode)
        # city, pincode = get_city_object(city, pincode)
        vs = get_vendors_from_city(city, pincode)
        if vs:
            # request.session['user_pref_pincode'] = pincode
            city_name = normalize_city(city.name)
            # city_name = get_city_name(city)
            request.session['user_pref_city'] = city_name

    if not vs:
        city_obj, pin = get_city_from_ip_addr(request)
        # if city:
        #     city, pincode = get_city_object(city, pincode)
        vs = get_vendors_from_city(city_obj)
        if vs:
            # city_name = get_city_name(city)
            city_name = normalize_city(city.name)
            request.session['user_city_by_ipaddress'] = city_name
            # pin = get_pincode_from_city(city)
            # request.session['user_pref_pincode'] = pin
            # review: update pincode

    if not vs:
        city = DEFAULT_FALLBACK_CITY
        request.session['user_pref_city'] = city
        city, pin = get_city_object(city)
        # pin = get_pincode_from_city(city)
        # request.session['user_pref_pincode'] = pin
        # review: update pincode
        vs = get_vendors_from_city(city)

    # if not vs:
        
        
    #     raise Http404("No Vendors found in city- %s." % city)
    # print(vs)

    # print(request.session.get('user_pref_city'), request.session.get('user_city_by_ipaddress'), request.session.get('user_pref_pincode'))
    return vs

# def get_preferred_vendors(request):
#     default_fallback_city = DEFAULT_FALLBACK_CITY
#     city = None
#     zipcode = None
#     user_pref_pincode = ''
#     user_city_by_ipaddress = None
#     if 'user_pref_pincode' in request.session:
#         user_pref_pincode = request.session['user_pref_pincode']
#     elif 'user_city_by_ipaddress' in request.session:
#         user_city_by_ipaddress = request.session['user_city_by_ipaddress']
#     try:
#         zipcode = ZipCode.objects.get(zipcode=user_pref_pincode)
#         if zipcode.city:
#             city = zipcode.city
#             user_pref_city = zipcode.city_name
#             request.session['user_pref_pincode'] = user_pref_pincode
#             request.session['user_pref_city'] = user_pref_city
#         elif zipcode.city_name:
#             citys = City.objects.filter(name__exact=zipcode.city_name)
#             if citys:
#                 city = citys.first()
#                 user_pref_city = zipcode.city_name
#                 request.session['user_pref_pincode'] = user_pref_pincode
#                 request.session['user_pref_city'] = user_pref_city
#     except ZipCode.DoesNotExist:
#         pass
#     vendor_list = []
#     if request.user.is_authenticated and request.user.is_staff == False:
#         city = request.user.userprofile.city
#         if city:
#             preferred_vendors = Vendor.objects.filter(locations=city, status='approved')
#             if preferred_vendors.count() == 0:
#                 capital_city_qs = City.objects.filter(state_id=city.state_id, is_capital=True)
#                 district_cities = zipcode.district.cities.all()
#                 if district_cities:
#                     preferred_vendors = Vendor.objects.filter(locations__in=district_cities, status='approved') \
#                         .distinct()
#                     if preferred_vendors.count() == 0 and capital_city_qs:
#                         preferred_vendors = Vendor.objects.filter(locations__id=capital_city_qs[0].id,
#                                                                   status='approved')
#         else:
#             request.session['user_pref_pincode'] = request.user.userprofile.shipping_zip
#             if request.user.userprofile.shipping_city:
#                 request.session['user_pref_city'] = request.user.userprofile.shipping_city.name
#             else:
#                 request.session['user_pref_city'] = request.user.userprofile.shipping_city2
#             preferred_vendors = get_preferred_vendors(request)
#             if preferred_vendors:
#             #     preferred_vendors = [
#                 preferred_vendor_ids = [
#                         pref_vendor.id for pref_vendor in preferred_vendors]
#             #         pref_vendor.vendor for pref_vendor in preferred_vendors_qs]
#                 # figure out any of preferred vendors city.
#                 # use this city to fetch other vendors in same city.
#                 # else figure out user's city and use it to fetch other vendors
#                 # if preferred_vendors:
#                 any_first_vendor = preferred_vendors[0]
#                 other_vendors = Vendor.objects.filter(
#                     Q(status='approved'), ~Q(id__in=preferred_vendor_ids), Q(locations__id=any_first_vendor.city.id))
#                 # print other_vendors.query
#             else:
#                 user_profile = get_object_or_404(UserProfile, user=request.user)
#                 other_vendors = Vendor.objects.filter(
#                     Q(status='approved'), Q(locations__id=user_profile.city.id))
#             # print preferred_vendors_qs
#             # print other_vendors
#             # fallback to default city ****
#             if (not preferred_vendors) and (not other_vendors):
#                 preferred_vendors = Vendor.objects.filter(
#                     locations__name__iexact=DEFAULT_FALLBACK_CITY, status='approved')
#             # print other_vendors.query
#     else:
#         # figure out the geographic city of the anony user and
#         # display the vendors in that location
#         # cities = City.objects.all()
#         if not request.user.is_anonymous() and not request.user.is_superuser and not request.user.is_staff:
#             city = request.user.userprofile.city
#         if city:
#             preferred_vendors = Vendor.objects.filter(locations=city, status='approved')
#             if preferred_vendors.count() == 0:
#                 capital_city_qs = City.objects.filter(state_id=city.state_id, is_capital=True)
#                 district_cities = zipcode.district.cities.all()
#                 if district_cities:
#                     preferred_vendors = Vendor.objects.filter(locations__in=district_cities, status='approved') \
#                         .distinct()
#                     if preferred_vendors.count() == 0 and capital_city_qs:
#                         preferred_vendors = Vendor.objects.filter(locations__id=capital_city_qs[0].id,
#                                                                   status='approved')
#         elif user_city_by_ipaddress:
#             preferred_vendors = Vendor.objects.filter(
#                 locations__name__iexact=user_city_by_ipaddress, status='approved')
#         else:
#             ip = get_ip(request)
#             # if ip is not None:
#             #     print "we have an IP address for user"
#             # else:
#             #     print "we don't have an IP address for user"
#             # print "ip", ip
#             # for testing in local
#             if settings.DEBUG:
#                 ip = "106.51.39.152"
#                 # ip = "59.90.238.78"
#             geo_city = None
#             # preferred_vendors = Vendor.objects.filter(
#             #     locations__name__iexact='Bengaluru', status='approved')
#             g = GeoIP2()
#             try:
#                 geo_city = g.city(ip)
#             except Exception as e:
#                 logger.exception("geoip2 - Unable to fetch city from ip")
#                 # raise
#             else:
#                 if geo_city:
#                     user_city_by_ipaddress = geo_city['city']
#                     user_city_by_ipaddress = normalize_city(user_city_by_ipaddress)
#                     if user_city_by_ipaddress:
#                         request.session['user_city_by_ipaddress'] = user_city_by_ipaddress
#                         preferred_vendors = Vendor.objects.filter(
#                             locations__name__iexact=user_city_by_ipaddress, status='approved')
#                         if not preferred_vendors:
#                             logger.error(
#                                 "No vendors in city-%s. please check if this city is present in city master." % (
#                                     user_city_by_ipaddress))
#                             # preferred_vendors = Vendor.objects.filter(
#                             #     locations__name__iexact=default_fallback_city, status='approved')
#                     else:
#                         logger.error("geoip2 - Not able to find city by ip")
#                         # preferred_vendors = Vendor.objects.filter(
#                         #     locations__name__iexact=default_fallback_city, status='approved')
#                 else:
#                     pass
#                     # preferred_vendors = Vendor.objects.filter(
#                     #     locations__name__iexact=default_fallback_city, status='approved')
#             finally:
#                 pass
#             # print geo_city
#             # print "geo_city", geo_city
#         # city=None
#         # if user_pref_city:
#         #     city = user_pref_city
#         # elif user_city_by_ipaddress:
#         #     city = user_city_by_ipaddress
#         if not city:
#             # messages.add_message(request, messages.ERROR, "Please select a location.")
#             # messages.add_message(request, messages.ERROR, "Unable to identify your location. You can purchase from one of the vendors in %s." % (default_fallback_city))
#             # city = default_fallback_city
#             request.session['user_pref_city'] = default_fallback_city
#             user_pref_city = default_fallback_city
#             preferred_vendors = Vendor.objects.filter(
#                 locations__name__iexact=default_fallback_city, status='approved')
#         elif not preferred_vendors:
#             # Currently, there are no vendors in this city. You can purchase from one of the vendors in Bangalore. We are in the process of finding best vendor for your city
#             # messages.add_message(request, messages.ERROR, 'Currently, there are no vendors in this city. You can purchase from one of the vendors in %s. We are in the process of finding best vendor for your city-%s.' % (default_fallback_city,city ))
#             # city = default_fallback_city
#             request.session['user_pref_city'] = default_fallback_city
#             user_pref_city = default_fallback_city
#             preferred_vendors = Vendor.objects.filter(
#                 locations__name__iexact=default_fallback_city, status='approved')
#     vendor_list = list(preferred_vendors)
#     return vendor_list


# def get_preferred_vendors2(user):
#     vendor_list = []
#     try:
#         city = user.userprofile.city
#     except:
#         zipcode = user.userprofile.shipping_zip
#         if zipcode:
#             try:
#                 zipcode = ZipCode.objects.select_related('district').get(zipcode=zipcode)
#                 if zipcode:
#                     city = zipcode.city
#                     if city is None:
#                         district = zipcode.district
#                         city = district.cities.filter(is_capital=True).first()
#             except ZipCode.DoesNotExist:
#                 raise Exception("We are unable to find the city of user %s" % user)
#     vendors_qs = Vendor.objects.filter(locations__id=city.id, status='approved')
#     for vendor in vendors_qs:
#         vendor_list.append(vendor)
#     # print(vendor_list)
#     return vendor_list
