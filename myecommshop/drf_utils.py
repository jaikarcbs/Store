from rest_framework.response import Response
from rest_framework.views import exception_handler


def custom_exception_handler(exc, context):
    # Call REST framework's default exception handler first,
    # to get the standard error response.
    response = exception_handler(exc, context)

    # Now add the HTTP status code to the response.
    if response is not None:
        response.data['status_code'] = response.status_code

<<<<<<< HEAD
    if not response:
        return Response({"status_code": 500, "error": "error occurred!"})

=======
    # if not response:
    #     return Response({"status_code": 500, "error": "error occurred!"})
>>>>>>> 71666b54ba725af7485b7e3a0d1cd3422b27940c

    return response
