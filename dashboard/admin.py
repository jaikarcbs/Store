from django.contrib import admin
from .models import VendorAdminDashboardPref, SuperAdminDashboardPref

# Register your models here.


admin.site.register(VendorAdminDashboardPref)
admin.site.register(SuperAdminDashboardPref)
