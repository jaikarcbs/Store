import logging

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from myecommshop import settings
from myutils.msg91 import SendOTP, SendMessage
from accounts.models import MobileOTP

logger = logging.getLogger(__name__)


@api_view(['POST'])
def request_otp(request):
    """
    {
    "mobile":9090989098
    }
    """
    data = request.POST
    if "mobile" in data and data["mobile"] is not None:

        mobile = data["mobile"]
        status_code, otp = SendMessage().send_otp(mobile)
        try:
            mobileotp = MobileOTP.objects.get(phone=mobile)
            mobileotp.otp = otp
            mobileotp.save()
        except MobileOTP.DoesNotExist:
            MobileOTP.objects.create(otp=otp,phone=mobile)
        data = {}
        if status_code == status.HTTP_200_OK:
            data["type"] = "success"
            data["message"] = "OTP sent successfully."
        else:
            data["message"] = 'Something went wrong please try again.'
            data["type"] = "error"  



        # send_otp = SendOTP()
        # if "email" in data and data["email"] is not None:
        #     try:
        #         validate_email(data["email"])
        #         data = send_otp.send(mobile=data["mobile"], email=data["email"])
        #     except ValidationError as e:
        #         data = send_otp.send(mobile=data["mobile"])
        # else:
            # data = send_otp.send(mobile=data["mobile"])
        return Response(data, status=status.HTTP_200_OK)
    else:
        return Response({"mobile": "This field required."}, status=status.HTTP_403_FORBIDDEN)


@api_view(['POST'])
def request_resend_otp(request):
    """
    {
    "mobile":9090989098,
    "retrytype":"text"
    }
    """
    data = request.POST
    errors = {}
    if "mobile" in data and data["mobile"] is not None:
        if "retrytype" in data and data["retrytype"] is not None:
            mobile = data["mobile"]
            status_code, otp = SendMessage().send_otp(mobile)
            try:
                mobileotp = MobileOTP.objects.get(phone=mobile)
                mobileotp.otp = otp
                mobileotp.save()
            except MobileOTP.DoesNotExist:
                MobileOTP.objects.create(otp=otp,phone=mobile)
            data = {}
            if status_code == status.HTTP_200_OK:
                data["type"] = "success"
                data["message"] = "OTP sent successfully."
            else:
                data["message"] = 'Something went wrong please try again.'
                data["type"] = "error" 

            # send_otp = SendOTP()
            # data = send_otp.resend(mobile=data["mobile"], retrytype=data["retrytype"])

            return Response(data, status=status.HTTP_200_OK)
        else:
            errors["retrytype"] = "This field required."
    else:
        errors["mobile"] = "This field required."
    return Response(errors, status=status.HTTP_403_FORBIDDEN)


@api_view(['POST'])
def request_verify_otp(request):
    """
    {
    "mobile":9090989098,
    "otp":123456
    }
    """
    data = request.POST
    errors = {}
    if "mobile" in data and data["mobile"] is not None:
        if "otp" in data and data["otp"] is not None:
            otp = data["otp"]
            if len(otp) != 6:
                errors["otp"] = "Enter 6 digit valid otp."

            else:
                data = {'message': "", 'type': "success"}
                mobileotp = None
                try:
                    mobileotp = MobileOTP.objects.get(phone=mobile)
                except MobileOTP.DoesNotExist:
                    data['otp'] = '! Please check OTP entered is correct.'
                    status_code = status.HTTP_400_BAD_REQUEST
                if mobileotp and str(mobileotp.otp) == str(otp):
                    status_code = status.HTTP_200_OK

                else:
                    data['otp'] = '! Please check OTP entered is correct.'
                    status_code = status.HTTP_400_BAD_REQUEST

                return Response(data, status=status_code)


            # otp = data["otp"]
            # if len(otp) == int(settings.MSG91_OTP_LENGTH):
            #     send_otp = SendOTP()
            #     data = send_otp.verify(mobile=data["mobile"], otp=otp)

            #     return Response(data, status=status.HTTP_200_OK)
            # else:
            #     errors["otp"] = "Enter " + settings.MSG91_OTP_LENGTH + " digit valid otp."
        else:
            errors["otp"] = "This field required."
    else:
        errors["mobile"] = "This field required."
    return Response(errors, status=status.HTTP_403_FORBIDDEN)
