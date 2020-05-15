import datetime
import math
import uuid

import os

from dateutil.relativedelta import relativedelta
from django import template
from django.contrib.auth.models import User
from django.template.defaultfilters import stringfilter

from myecommshop import settings

register = template.Library()


@register.simple_tag(name='cache_bust')
def cache_bust():

    if settings.DEBUG:
        version = uuid.uuid1()
    else:
        version = os.environ.get('PROJECT_VERSION')
        if version is None:
            version = '1'

    return '__v__={version}'.format(version=version)


@register.simple_tag(name='site_url')
def site_url():
    return settings.SITE_URL


@register.simple_tag(name='development')
def development():
    return settings.DEBUG


@register.simple_tag(name='release')
def release():
    return not settings.DEBUG


@stringfilter
@register.filter(name='parse_date')
def parse_date(date_string, format_str):
    """
    Return a datetime corresponding to date_string, parsed according to format.

    For example, to re-display a date string in another format::

        {{ "01/01/1970"|parse_date:"%m/%d/%Y"|date:"F jS, Y" }}

    """
    try:
        return datetime.datetime.strptime(date_string, format_str)
    except ValueError:
        return None


@stringfilter
@register.filter(name='date_get_week_dat')
def date_get_week_dat(date_string, format_str):
    """
    Return a datetime corresponding to date_string, parsed according to format.

    For example, to re-display a date string in another format::

        {{ "01/01/1970"|parse_date:"%m/%d/%Y"|date:"F jS, Y" }}

    """
    try:
        today = datetime.datetime.today() + relativedelta(hour=0, minute=0, second=0, microsecond=0)
        yesterday = today - datetime.timedelta(days=1)
        tomorrow = today + datetime.timedelta(days=1)
        date = datetime.datetime.strptime(date_string, format_str)

        if tomorrow == date:
            return 'Tomorrow'
        if today == date:
            return 'Today'
        elif yesterday == date:
            return 'Yesterday'
        else:
            return date.strftime('%A')

    except ValueError:
        return None


@stringfilter
@register.filter(name='get_user_fname_lname')
def get_user_fname_lname(user, default):
    if isinstance(user, User):
        name = None
        if user.first_name:
            name = user.first_name
        if user.last_name:
            if name:
                name += " " + user.last_name
            else:
                name = user.last_name
        if name is None and default:
            name = default
        if name is None:
            name = "Dentist"
        return name
    elif default:
        return default
    else:
        return "Dentist"


@stringfilter
@register.filter(name="months_to_year_months_format")
def months_to_year_months_format(_months, say_months=True):
    def get_plural(num):
        if num and num > 1:
            return "s"
        else:
            return ""
    if _months:
        if _months == 0:
            return ""
        if 0 < _months < 12:
            if say_months:
                return "%s Month%s" % (_months, get_plural(_months))
        if _months == 12:
            return "1 Year"
        if _months > 12:
            year = int(math.floor(_months/12))
            month = year * 12
            months = _months - month

            if months > 0:
                if say_months:
                    return "%s Year%s %s Month%s" % (year, get_plural(year), months, get_plural(months))
                else:
                    return "%s.%s Year%s" % (year, months, get_plural(year))
            else:
                return "%s Year%s" % (year, get_plural(year))
    else:
        return ""
