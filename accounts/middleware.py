import zoneinfo
from django.utils import timezone


class UserTimezoneMiddleware:
    """Activate the authenticated user's profile timezone for each request (F-08, BR-11, BR-17)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, 'user', None)
        if user and user.is_authenticated:
            profile = getattr(user, 'profile', None)
            tz_name = getattr(profile, 'timezone', None)
            if tz_name:
                try:
                    timezone.activate(zoneinfo.ZoneInfo(tz_name))
                except Exception:
                    timezone.deactivate()
            else:
                timezone.deactivate()
        else:
            timezone.deactivate()
        return self.get_response(request)
