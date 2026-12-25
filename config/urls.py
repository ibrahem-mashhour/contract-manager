from django.conf import settings
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path, re_path
from django.views.static import serve

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("contracts.urls")),
    path("login/", auth_views.LoginView.as_view(template_name="contracts/login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    # Uploaded contract PDFs. This demo keeps it simple and lets Django serve
    # MEDIA_ROOT; a real deployment would let the web server or object storage
    # handle /media/ instead.
    re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
]
