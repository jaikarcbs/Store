
from django.contrib import messages
from django import template

register = template.Library()


@register.simple_tag
def get_bootstrap_alert_msg_css_name(tags):

    message_tag_to_css_name_dict = {

        'debug': 'info',
        'info': 'info',
        'success': 'success',
        'warning': 'warning',
        'error': 'danger',

    }

    return message_tag_to_css_name_dict.get(tags, "info")

    # return 'danger' if tags == 'error' else tags
