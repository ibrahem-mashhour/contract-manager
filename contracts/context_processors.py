from django.conf import settings


def site_flags(request):
    """Template flags for the demo's sign-up and upload limits."""
    return {
        "signup_open": bool(getattr(settings, "SIGNUP_INVITE_CODE", "")),
        "max_upload_mb": getattr(settings, "MAX_UPLOAD_SIZE_MB", 2),
    }
