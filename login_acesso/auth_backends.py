from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model

User = get_user_model()

class EmailAuthBackend(ModelBackend):
    def authenticate(self, request, email=None, password=None, **kwargs):
        try:
            user = User.objects.get(email=email, is_active=True)
        except User.DoesNotExist:
            User().set_password(password) # Previne ataque de temporização
            return None
        except User.MultipleObjectsReturned:
            user = User.objects.filter(email=email, is_active=True).first()

        if user and user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None