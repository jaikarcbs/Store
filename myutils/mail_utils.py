from django.core.mail import send_mail
from django.core.mail.message import EmailMessage
from myecommshop.settings import EMAIL_SUPERADMIN_USER, EMAIL_HOST_USER
from django import template
from django.template import loader
from django.template.loader import render_to_string

from django.utils.html import strip_tags

# from weasyprint import HTML
import logging
logger = logging.getLogger(__name__)


def send_mail_util(template_name, subject, to_list, request, context_dict, bcc_list=None):

    # logger.error("tmpl: %s , sub: %s, to_list: %s, dict: %s, bcc: %s", template_name, subject, to_list, context_dict, bcc_list)
    # try:
    #     HTML(string=html_content).write_pdf('/tmp/test.pdf')
    # except Exception as e:
    #     logger.exception("error generating order confirmation pdf file.")
    #     # raise
    # else:
    #     pass
    # finally:
    #     pass

    # try:
    #     status=send_mail(subject,"", EMAIL_HOST_USER,
    #             to_list, fail_silently=False, html_message= html_content)

    #     if status == 0:
    #         pass
    #         #log error - mail not delivered

    # except Exception as e:
    #     raise e

    try:
        html_content = render_to_string(template_name, context=context_dict, request=request)
        # html_content = render_to_string(template_name, context_instance=context_dict)

        # print strip_tags(html_content)

        # print html_content

        from_email = EMAIL_HOST_USER

        # msg = EmailMessage(subject= subject, body=html_content, from_email=from_email,to= to_list,cc= bcc_list)
        # msg.content_subtype = "html"  # Main content is now text/html
        # msg.send()

        to = to_list

        if bcc_list:
            to.extend(bcc_list)

        result = send_mail(
            subject,
            html_content,
            from_email,
            to,

            fail_silently=False,
            html_message=html_content,
        )

        if result:
            logger.error("mail sent successfully")
        else:
            logger.error("mail send failed")

    except Exception as e:
        # raise
        logger.exception("Error sending mail.")
    else:
        pass
    finally:
        pass
