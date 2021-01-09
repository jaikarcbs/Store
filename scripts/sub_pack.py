import datetime
from catalog.models import Subscription, Vendor
import collections
from django.contrib.auth.models import User
from myutils.mail_utils import send_mail_util
from checkout.checkout2 import create_order_from_subscription

def run():
    '''
    a script to read tomorrows orders to deliver

    '''
    print(datetime.date.today(), "checking subscriptions now-------------")
    vendor = Vendor.objects.filter(status="approved").first()
    vendor_id = vendor.id
    subs = Subscription.objects.filter(package__is_active = True)
    today = datetime.date.today()
    
    tomo_package_list = []
    tomo_date = today + datetime.timedelta(days = 1)
    tom_day = tomo_date.strftime("%a")[:2]
    tom_day = tom_day.lower()
    sub_package_dict = collections.defaultdict(list)
    prepare_package_dict = collections.defaultdict(list)
    for sub in subs:

        if sub.frequency == "daily":
            sub_package_dict[sub.user.username].append(sub.package)
            tomo_package_list.append(sub.package)
        elif (sub.frequency == "weekly" or sub.frequency == "custom_week") and tom_day in sub.get_weekdays():
            tomo_package_list.append(sub.package)
            sub_package_dict[sub.user.username].append(sub.package)
        elif sub.frequency == "monthly" and tomo_date == sub.on_date:
            tomo_package_list.append(sub.package)
            sub_package_dict[sub.user.username].append(sub.package)
        else:
            if sub.on_date:
                date_diff = tomo_date - sub.on_date
                is_mid_date = date_diff.days % 15
                if is_mid_date == 0:
                    sub_package_dict[sub.user.username].append(sub.package)
                    tomo_package_list.append(sub.package)

    print("create order from these package information")
    for username , sub_packages in sub_package_dict.items():
        print(username)
        # create_order_from_subscription(username)
        print("------------------------------------------")
        user_prepare_package_dict = collections.defaultdict(list)
        for idx,sub_package in enumerate(sub_packages):
            idx_str = "%s)" %idx
            print("    ", idx_str, sub_package)
            
            for index, prod_id in enumerate(sub_package.get_prod_ids()):
                user_prepare_package_dict[prod_id].append(1)
            for index, prod_id in enumerate(sub_package.get_product_name_pids()):
                index_str = "%s)" %index
                prepare_package_dict[prod_id].append(1)

                print("        ", index_str, prod_id)
        email = User.objects.get(username=username).email
        context =  {'username': username, 'sub_packages':sub_packages }

        try:
            send_mail_util('mailers/package_subscription.html', "Convertion of Subscription to order Notification", [email], None, context)
            print("mail sent")
        except Exception as e:
            print("error while sending account confirmation mail to customer", e)
        user_prepare_package_dict_new = {}

        for k, vs in user_prepare_package_dict.items():
            user_prepare_package_dict_new[k]=len(vs)
        try:
            # pass
            order, order_items = create_order_from_subscription(username, user_prepare_package_dict_new, vendor_id)
        except Exception as e:
            raise e

    print("list to store admin to prepare-----------------")
    list_to_prepare = []
    for prod, list_for_counts in prepare_package_dict.items():
        print(prod, len(list_for_counts))
        list_to_prepare.append((prod,len(list_for_counts) ))

    # email = User.objects.get(username=username).email
    context =  {'username': "username", 'list_to_prepare':list_to_prepare }

    try:
        send_mail_util('mailers/admin_subscription.html', "Convertion of Subscription to order Notification", ["ashwinkumarmr11@gmail.com"], None, context)
        print("mail sent")
    except Exception as e:
        print("error while sending account confirmation mail to vendor", e)
   
