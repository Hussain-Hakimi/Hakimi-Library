from rest_framework.throttling import SimpleRateThrottle


class ClientIpRateThrottle(SimpleRateThrottle):
    def get_cache_key(self, request, view):
        ident = self.get_ident(request)
        return self.cache_format % {"scope": self.scope, "ident": ident}


class LoginRateThrottle(ClientIpRateThrottle):
    scope = "login"


class RegistrationRateThrottle(ClientIpRateThrottle):
    scope = "registration"


class PasswordResetRateThrottle(ClientIpRateThrottle):
    scope = "password_reset"
