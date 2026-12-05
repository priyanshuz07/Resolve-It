from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "ResolveIt administration"
admin.site.site_title = "ResolveIt admin"
admin.site.index_title = "Complaint management"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("complaints.urls")),
]
