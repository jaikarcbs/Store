import logging

import phonenumbers
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from phonenumbers import NumberParseException


logger = logging.getLogger(__name__)


class EmailOrMobilePhoneAsUsernameModelBackend(object):
    def authenticate(self, username=None, password=None):
        try:
            validate_email(username)
            kwargs = {'email': username}
        except ValidationError:
            try:
                z = phonenumbers.parse(username, 'IN')  # phone number must include country code (e.g India '+91')
                # print(z.national_number)
                # print(phonenumbers.format_number(z, phonenumbers.PhoneNumberFormat.NATIONAL))
                if phonenumbers.is_possible_number(z) and phonenumbers.is_valid_number(z):
                    kwargs = {'username': z.national_number}
                else:
                    return None
            except NumberParseException as e:
                # TODO if not require to log this error, comment out.
                # Admin, staff user logged in phone number parse exception throws
                logger.exception("Login error phone number parse exception. ")
                kwargs = {'username': username}

        try:
            user = User.objects.get(**kwargs)
            if user.check_password(password):
                return user
        except User.DoesNotExist:
            return None

    def get_user(self, user_id):
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return None
