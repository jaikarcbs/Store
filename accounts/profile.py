from accounts.models import UserProfile
from accounts.forms import UserProfileForm, UserProfileForm2
import logging

logger = logging.getLogger(__name__)


def retrieve(request):
    ''' note that this requires an authenticated
    user before we try calling it '''
    try:
        # import pdb; pdb.set_trace()
        profile = request.user.userprofile
    except UserProfile.DoesNotExist:
        profile = UserProfile(user=request.user)
        profile.save()
    return profile


def set(request):
    profile = retrieve(request)
    profile_form = UserProfileForm(request.POST, instance=profile)

    profile_form.save()


def set_2(request, form_dict):
    profile = retrieve(request)
    if 'shipping_city_name' in form_dict:
        form_dict['shipping_city2'] = form_dict['shipping_city_name']
    if 'billing_city_name' in form_dict:
        form_dict['billing_city2'] = form_dict['billing_city_name']

    profile_form = UserProfileForm2(form_dict, instance=profile)
    if not profile_form.is_valid():
        logger.error(profile_form.errors)

    profile_form.save()

    # prof = profile_form.save(commit=False)
    # prof.nth_customer_in_city = 0
    # prof.save()
