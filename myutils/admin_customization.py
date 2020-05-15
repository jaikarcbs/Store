from django.contrib import admin


class ReadOnlyAdmin(admin.ModelAdmin):
    """base class for readonly admin"""

    readonly_fields = []

    def get_readonly_fields(self, request, obj=None):
        try:
            return list(set(
                [field.name for field in self.opts.local_fields] +
                [field.name for field in self.opts.local_many_to_many]
            ))
        except:
            return list(self.readonly_fields) + [field.name for field in obj._meta.fields]

    def has_add_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def change_view(self, request, object_id, extra_context=None, **kwargs):
        extra_context = extra_context or {}
        extra_context['show_save_and_continue'] = False
        extra_context['show_save'] = False
        return super(ReadOnlyAdmin, self).change_view(request, object_id, extra_context=extra_context)


class SuperUserAddChangePermissionsOnly(admin.ModelAdmin):
    """Base ModelAdmin class """

    def has_add_permission(self, request):
        if request.user.is_superuser:
            return True
        return False

    def has_change_permission(self, request, obj=None):
        if not request.user.is_superuser:

            try:
                self.readonly_fields = list(set(
                    [field.name for field in self.opts.local_fields] +
                    [field.name for field in self.opts.local_many_to_many]
                ))
            except:
                self.readonly_fields = list(self.readonly_fields) + [field.name for field in obj._meta.fields]
        return True

    def has_delete_permission(self, request, obj=None):
        return False

    def change_view(self, request, object_id, extra_context=None, **kwargs):
        extra_context = extra_context or {}
        if not request.user.is_superuser:
            extra_context['show_save_and_continue'] = False
            extra_context['show_save'] = False
        return super(SuperUserAddChangePermissionsOnly, self).change_view(request, object_id,
                                                                          extra_context=extra_context)
