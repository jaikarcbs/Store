from django.shortcuts import render


import collections


def error_404(request, exception):
    data = {}
    return render(request, '404.html', data)


def error_500(request):
    data = {}
    return render(request, '500.html', data)


# from django.shortcuts import render
# from django.template import RequestContext
# from django.views.generic import TemplateView

# # def file_not_found_404(request):
# #     page_title = 'Page Not Found'
# #     return render_to_response('404.html', locals(), context_instance=RequestContext(request))


# class Handler404(TemplateView):

#     template_name = '404.html'

#     @classmethod
#     def as_error_view(cls):
#         v = cls.as_view()

#         def view(request):
#             r = v(request)
#             r.render()
#             return r

#         return view

#     # must also override this method to ensure the 500 status code is set
#     def get(self, request, *args, **kwargs):
#         context = self.get_context_data(**kwargs)
#         return self.render_to_response(context, status=404)


# class Handler500(TemplateView):

#     template_name = '500.html'

#     @classmethod
#     def as_error_view(cls):
#         v = cls.as_view()

#         def view(request):
#             r = v(request)
#             r.render()
#             return r

#         return view

#     # must also override this method to ensure the 500 status code is set
#     def get(self, request, *args, **kwargs):
#         context = self.get_context_data(**kwargs)
#         return self.render_to_response(context, status=500)
