
from company.models import CompanyProfile
from django.utils.deprecation import MiddlewareMixin

# class JSONCompanyProfileMiddleware(MiddlewareMixin):
#     def __init__(self, get_response):
#         self.get_response = get_response
#         company = CompanyProfile.objects.first()
#         print(company,'alllllll')
#         if company:
#             self.comp_name = company.title
#             self.comp_url = company.site_url

#     def __call__(self, request):
#         response = self.get_response(request)
#         print(response,'aaaaa')
#         return response

#     def process_template_response(self, request, response):
#         print(response,self.comp_name,'response')
#         if "nl" in request.META["HTTP_ACCEPT_LANGUAGE"]:
#             print(response,self.comp_name,self.comp_url,'self.comp_url')
#             response.context_data["comp_name"] = self.comp_name
#             response.context_data["comp_url"] = self.comp_url
#             return response
#         return response

def companyprofile_context_processor(request):
    company = CompanyProfile.objects.first()
    comp_name = None
    comp_url = None
    comp_email = None
    comp_contact = None
    if company:
            comp_name = company.title
            comp_url = company.site_url
            comp_email = company.email
            comp_contact = company.phone_1
    return {'comp_name':comp_name,'comp_url':comp_url,'comp_email':comp_email,'comp_contact':comp_contact}