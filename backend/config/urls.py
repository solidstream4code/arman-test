from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve as serve_static

urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("api/", include("store.urls")),
]

# Serve uploaded media through Django when not using external (S3) storage.
# In DEBUG this is automatic; for self-hosting (e.g. on Windows) we also serve
# it in production so product images / payment proofs are reachable without
# needing a separate web server in front.
if settings.DEBUG or not getattr(settings, "USE_S3", False):
    urlpatterns += [
        re_path(
            r"^media/(?P<path>.*)$",
            serve_static,
            {"document_root": settings.MEDIA_ROOT},
        ),
    ]
