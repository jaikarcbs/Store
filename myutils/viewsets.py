import logging
from django.contrib.auth.models import User

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from myecommshop import settings
from myutils.msg91 import SendOTP, SendMessage
from accounts.models import MobileOTP
from rest_framework import (generics, permissions, routers, serializers,
                            status, viewsets)
from rest_framework.authentication import (BasicAuthentication,
                                           SessionAuthentication,
                                           TokenAuthentication)
from rest_framework.authtoken.models import Token
from rest_framework.decorators import (api_view, authentication_classes,
                                       permission_classes)
from rest_framework.permissions import IsAuthenticated
logger = logging.getLogger(__name__)


class OTPSerializer(serializers.Serializer):
    """docstring for OTPSerializer"""
    mobile = serializers.CharField()
   
        

@api_view(['POST'])
def request_otp(request):
    """
    {
    "mobile":9090989098
    }
    """
    if request.method == 'POST':
        data = request.data.copy()
        mobile = data.get('mobile',None)
        if not mobile:
            return Response({"mobile": "This field required."}, status=status.HTTP_400_BAD_REQUEST)
        if mobile:
            try:
                user = User.objects.get(username=mobile)
                if user:
                    return Response({"error":"User with this mobile number already Exist."}, status=status.HTTP_400_BAD_REQUEST)
            except User.DoesNotExist:
                pass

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


@api_view(['POST'])
def request_resend_otp(request):
    """
    {
    "mobile":9090989098,
    "retrytype":"text"
    }
    """
    if request.method == 'POST':
        data = request.data.copy()
        errors = {}
        mobile = data.get('mobile',None)
        retrytype = data.get('retrytype',None)
        if not mobile:
            return Response({"mobile": "This field required."}, status=status.HTTP_400_BAD_REQUEST)
        if not retrytype:
            return Response({"mobile": "This field required."}, status=status.HTTP_400_BAD_REQUEST)
       
        if mobile and retrytype:
            # if "retrytype" in data and data["retrytype"] is not None:
                # mobile = data["mobile"]
            status_code, otp = SendMessage().send_otp(mobile)
            try:
                mobileotp = MobileOTP.objects.get(phone=mobile)
                mobileotp.otp = otp
                mobileotp.save()
            except MobileOTP.DoesNotExist:
                MobileOTP.objects.create(otp=otp,phone=mobile)
            data = {}
            otp_st = status.HTTP_200_OK
            if status_code == status.HTTP_200_OK:
                data["type"] = "success"
                data["message"] = "OTP sent successfully."
                data['status'] = status.HTTP_200_OK
                otp_st = status.HTTP_200_OK
            else:
                data["message"] = 'Something went wrong please try again.'
                data["type"] = "error" 
                data['status'] = status.HTTP_400_BAD_REQUEST
                otp_st= status.HTTP_400_BAD_REQUEST

                # send_otp = SendOTP()
                # data = send_otp.resend(mobile=data["mobile"], retrytype=data["retrytype"])

            return Response(data, status=otp_st)
            
        else:
            error_dt = {"error":"Something went wrong"}
            return Response(error_dt, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
def request_verify_otp(request):
    """
    {
    "mobile":9090989098,
    "otp":123456
    }
    """
    if request.method == 'POST':
        data = request.data.copy()
        errors = {}
        mobile = data.get('mobile',None)
        otp = data.get('otp',None)
        
        if not mobile:
            return Response({"mobile": "This field required."}, status=status.HTTP_400_BAD_REQUEST)
        if not otp:
            return Response({"otp": "This field required."}, status=status.HTTP_400_BAD_REQUEST)
       
        if mobile and otp:
            if len(otp) != 6:
                return Response({"otp": "Enter 6 digit valid otp.."}, status=status.HTTP_400_BAD_REQUEST)

            data = {'message': "", 'type': "success"}
            mobileotp = None
            try:
                mobileotp = MobileOTP.objects.get(phone=mobile)
            except MobileOTP.DoesNotExist:
                data['otp'] = '! Please check OTP entered is correct.'
                status_code = status.HTTP_400_BAD_REQUEST
                data['type'] ="error"
                data['status'] = status.HTTP_400_BAD_REQUEST
            
            if mobileotp and str(mobileotp.otp) == str(otp):
                status_code = status.HTTP_200_OK
                data['status'] = status.HTTP_200_OK
                data['type'] ="success"

            else:
                data['otp'] = '! Please check OTP entered is correct.'
                data['type'] ="error"
                data['status'] = status.HTTP_400_BAD_REQUEST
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
            errors["error"] = "mobile and otp  required"
            return Response(errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
def resest_password_request_otp(request):
    """
    {
    "mobile":9090989098
    }
    """
    if request.method == 'POST':
        data = request.data.copy()
        mobile = data.get('mobile',None)
        if not mobile:
            return Response({"mobile": "This field required."}, status=status.HTTP_400_BAD_REQUEST)
        if mobile:
            try:
                user = User.objects.get(username=mobile)
                # if not user:
            except User.DoesNotExist:
                # pass
                return Response({"error":"User with this mobile number Not Exists. Please signup."}, status=status.HTTP_400_BAD_REQUEST)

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

@api_view(['POST'])
def reset_password_request_resend_otp(request):
    """
    {
    "mobile":9090989098,
    "retrytype":"text"
    }
    """
    if request.method == 'POST':
        data = request.data.copy()
        errors = {}
        mobile = data.get('mobile',None)
        retrytype = data.get('retrytype',None)
        if not mobile:
            return Response({"mobile": "This field required."}, status=status.HTTP_400_BAD_REQUEST)
        if not retrytype:
            return Response({"mobile": "This field required."}, status=status.HTTP_400_BAD_REQUEST)
       
        if mobile and retrytype:
            try:
                user = User.objects.get(username=mobile)
                # if not user:
            except User.DoesNotExist:
                # pass
                return Response({"error":"User with this mobile number Not Exists. Please signup."}, status=status.HTTP_400_BAD_REQUEST)

            # if "retrytype" in data and data["retrytype"] is not None:
                # mobile = data["mobile"]
            status_code, otp = SendMessage().send_otp(mobile)
            try:
                mobileotp = MobileOTP.objects.get(phone=mobile)
                mobileotp.otp = otp
                mobileotp.save()
            except MobileOTP.DoesNotExist:
                MobileOTP.objects.create(otp=otp,phone=mobile)
            data = {}
            otp_st = status.HTTP_200_OK
            if status_code == status.HTTP_200_OK:
                data["type"] = "success"
                data["message"] = "OTP sent successfully."
                data['status'] = status.HTTP_200_OK
                otp_st = status.HTTP_200_OK
            else:
                data["message"] = 'Something went wrong please try again.'
                data["type"] = "error" 
                data['status'] = status.HTTP_400_BAD_REQUEST
                otp_st= status.HTTP_400_BAD_REQUEST

                # send_otp = SendOTP()
                # data = send_otp.resend(mobile=data["mobile"], retrytype=data["retrytype"])

            return Response(data, status=otp_st)
            
        else:
            error_dt = {"error":"Something went wrong"}
            return Response(error_dt, status=status.HTTP_400_BAD_REQUEST)
