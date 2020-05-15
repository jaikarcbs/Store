from django.contrib.auth.models import User
from django.db.models import Q, Count

from accounts.models import UserProfile
from catalog.models import VendorAdminUser
from checkout.models import CourierPartnerUser, Order
from dental_labs.models import LabAdminUser
from executive.models import Executive
from myutils.views import validate_mobile_phone_number


def unique(list1):
    x = set(list1)
    return list(x)


def run():
    """
    Deleting Users if Users is inactive, user last login date is too far and not place any orders,
    user is not staff, user is not superuser, user is not executive, is not lab admin user, and is not vendor admin.
    :return:
    """

    user_ids_need_exclude = []
    user_ids_need_delete = []

    users_qs = User.objects.all()

    staff_admin_qs = users_qs.filter(Q(is_staff=True) | Q(is_superuser=True))
    active_staff_admin = staff_admin_qs.filter(is_active=True)
    inactive_staff_admin = staff_admin_qs.filter(is_active=False)

    vendor_admin_users = VendorAdminUser.objects.all().select_related()
    executive_users = Executive.objects.all().select_related()
    courier_partner_user = CourierPartnerUser.objects.all().select_related()
    lab_admin_user = LabAdminUser.objects.all().select_related()

    if active_staff_admin.count() > 0:
        user_ids_need_exclude += [user.id for user in active_staff_admin]
    if vendor_admin_users.count() > 0:
        user_ids_need_exclude += [v_user.user_id for v_user in vendor_admin_users]
    if executive_users.count() > 0:
        user_ids_need_exclude += [e_user.user_id for e_user in executive_users]
    if courier_partner_user.count() > 0:
        user_ids_need_exclude += [c_user.user_id for c_user in courier_partner_user]
    if lab_admin_user.count() > 0:
        user_ids_need_exclude += [l_user.user_id for l_user in lab_admin_user]

    user_ids_need_exclude = unique(user_ids_need_exclude)
    users_all = users_qs.exclude(id__in=user_ids_need_exclude)

    profiles = UserProfile.objects.all().select_related()
    profile_users_qs = users_all.filter(id__in=profiles.values_list('user_id', flat=True))
    active_profile_users = profile_users_qs.filter(is_active=True)
    inactive_profile_users = profile_users_qs.filter(is_active=False)

    exclude_profile_users = users_all.exclude(id__in=profile_users_qs.values_list('id', flat=True))

    active_users = users_all.filter(is_active=True)
    inactive_users = users_all.filter(is_active=False)

    if inactive_staff_admin.count() > 0:
        user_ids_need_delete += [user.id for user in inactive_staff_admin]
    if inactive_profile_users.count() > 0:
        user_ids_need_delete += [user.id for user in inactive_profile_users]
    if exclude_profile_users.count() > 0:
        user_ids_need_delete += [user.id for user in exclude_profile_users]
    if inactive_users.count() > 0:
        user_ids_need_delete += [user.id for user in inactive_users]

    user_ids_need_delete = unique(user_ids_need_delete)

    print("Total Users :", users_qs.count())
    print('--------------------------------------------')
    print("Users Count :", users_all.count())
    print("Excluded Users Count :", len(user_ids_need_exclude))
    print('--------------------------------------------')
    print("Staff Admin Users Count :", staff_admin_qs.count())
    print("Active Staff Admin Users Count :", active_staff_admin.count())
    print("Inactive Staff Admin Users Count :", inactive_staff_admin.count())
    print('--------------------------------------------')
    print('Total Profiles Count :', profiles.count())
    print('Total User Profiles Count :', profile_users_qs.count())
    print('Active User Profiles Count :', active_profile_users.count())
    print('Inactive User Profiles Count :', inactive_profile_users.count())
    print('--------------------------------------------')
    print("Total Excluded Profile Users :", exclude_profile_users.count())
    print('--------------------------------------------')
    print("Active Users Count :", active_users.count())
    print("Inactive Users Count :", inactive_users.count())
    print('--------------------------------------------')
    print("Vendor Admin Count :", vendor_admin_users.count())
    print("Executive Users :", executive_users.count())
    print("Courier partner Users :", courier_partner_user.count())
    print("Lab admin Users :", lab_admin_user.count())
    print('--------------------------------------------')
    print("Deletion required Users Count :", len(user_ids_need_delete))
    print('--------------------------------------------')

    # TODO filter if no orders placed delete and then update users
    order_users = Order.objects.select_related().values('user_id').annotate(order_count=Count('id'))

    order_placed_user_ids = [order.get('user_id') for order in order_users]

    # order_placed_user_ids = unique(order_placed_user_ids)

    confirm_deletion_list = list(set(user_ids_need_delete) - set(order_placed_user_ids))

    print("Deletion confirm list count :", len(confirm_deletion_list))
    users_all.filter(id__in=confirm_deletion_list).delete()
    print("Deleted :", len(confirm_deletion_list))

    print('--------------------------------------------')

    inactive_users_place_orders_ids = list(set(user_ids_need_delete) & set(order_placed_user_ids))

    print("User placed orders and the came in deletion list count :", len()inactive_users_place_orders_ids)
    print('--------------------------------------------')

    print("Total Users Placed orders :", len(order_placed_user_ids))
    print('--------------------------------------------')

    order_placed_users = users_qs.filter(id__in=order_placed_user_ids)

    other_active_customers_not_placed_orders_users = profile_users_qs.exclude(id__in=order_placed_user_ids)

    oucount = other_active_customers_not_placed_orders_users.count()
    print("Deleting User Profiles which are not Placed Any Order count :", oucount)

    other_active_customers_not_placed_orders_users.delete()
    print("Deleted :", oucount)
    print('--------------------------------------------')

    total_users_updated = 0
    not_updated_count = 0

    print("Updating Users .... ")
    print('---------------------')
    for user in order_placed_users:
        try:
            userprofile = user.userprofile

            phone = userprofile.phone

            if not validate_mobile_phone_number(user.username):
                if validate_mobile_phone_number(phone):
                    if phone.startswith('+91'):
                        phone = phone.replace('+91', '')

                    if not profile_users_qs.filter(username=phone).exists():
                        user.username = phone
                        user.first_name = userprofile.shipping_name

                        user.save()

                        total_users_updated += 1
                    else:
                        not_updated_count += 1
                        print("Duplicate Exist")
                        print(user.username, "- User Register with same mobile Number :", )phone
                else:
                    not_updated_count += 1
            else:
                total_users_updated += 1

        except Exception:
            pass

    print('--------------------------------------------')
    print("Total User Updated :", total_users_updated)
    print("Not update :", not_updated_count)

    user_final = User.objects.all()

    print("After all operation remaining users including all type of accounts :", )user_final.count()
