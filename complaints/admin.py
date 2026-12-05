from django.contrib import admin

from .models import Complaint, ComplaintUpdate


class UpdateInline(admin.TabularInline):
    """History is read-only; staff add new responses with the blank row at the bottom."""
    model = ComplaintUpdate
    fields = ("created_at", "kind", "status", "author", "message")
    readonly_fields = ("created_at", "kind", "status", "author")
    extra = 1
    can_delete = False
    verbose_name = "history entry"
    verbose_name_plural = "History and responses (add a response in the empty row)"

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = ("number", "title", "category", "status", "user", "created_at")
    list_filter = ("status", "category")
    search_fields = ("number", "title", "user__username")
    fields = ("number", "user", "category", "title", "description", "created_at", "status")
    readonly_fields = ("number", "user", "category", "title", "description", "created_at")
    inlines = [UpdateInline]

    def has_add_permission(self, request):
        return False  # complaints come from citizens, not from admin

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if change and "status" in form.changed_data:
            old = dict(Complaint.Status.choices)[form.initial["status"]]
            ComplaintUpdate.objects.create(
                complaint=obj, kind=ComplaintUpdate.Kind.STATUS, status=obj.status,
                author=request.user,
                message=f"Status changed from {old} to {obj.get_status_display()}.",
            )

    def save_formset(self, request, form, formset, change):
        for entry in formset.save(commit=False):
            entry.kind = ComplaintUpdate.Kind.RESPONSE
            entry.status = form.instance.status
            entry.author = request.user
            entry.save()
        formset.save_m2m()
