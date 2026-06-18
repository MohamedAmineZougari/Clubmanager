from django.contrib.auth import get_user_model
User = get_user_model()

class EmailBackend:
    def authenticate(self, request, email=None, password=None, **kw):
        try:
            u = User.objects.get(email=email)
        except User.DoesNotExist:
            return None
        return u if u.check_password(password) and u.is_active else None

    def get_user(self, pk):
        try: return User.objects.get(pk=pk)
        except User.DoesNotExist: return None
