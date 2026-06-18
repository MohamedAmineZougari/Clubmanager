from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from django.db import models
from django.utils import timezone

class UserRole(models.TextChoices):
    SYSTEM_ADMIN = "system_admin", "Administrateur Système"
    CLUB_ADMIN   = "club_admin",   "Administrateur Club"
    MANAGER      = "manager",      "Responsable"
    MEMBER       = "member",       "Adhérent"

class UserManager(BaseUserManager):
    def _create(self, email, password, **kw):
        email = self.normalize_email(email)
        u = self.model(email=email, **kw)
        u.set_password(password)
        u.save(using=self._db)
        return u
    def create_user(self, email, password=None, **kw):
        kw.setdefault('role', UserRole.MEMBER)
        kw.setdefault('is_staff', False)
        kw.setdefault('is_superuser', False)
        return self._create(email, password, **kw)
    def create_superuser(self, email, password=None, **kw):
        kw['role'] = UserRole.SYSTEM_ADMIN
        kw['is_staff'] = True
        kw['is_superuser'] = True
        return self._create(email, password, **kw)

class User(AbstractBaseUser, PermissionsMixin):
    email       = models.EmailField(unique=True)
    first_name  = models.CharField(max_length=60)
    last_name   = models.CharField(max_length=60)
    phone       = models.CharField(max_length=30, blank=True)
    bio         = models.TextField(blank=True)
    avatar      = models.ImageField(upload_to='avatars/', blank=True, null=True)
    role        = models.CharField(max_length=20, choices=UserRole.choices, default=UserRole.MEMBER)
    is_active   = models.BooleanField(default=True)
    is_staff    = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)

    USERNAME_FIELD  = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']
    objects = UserManager()

    @property
    def full_name(self): return f"{self.first_name} {self.last_name}".strip()
    @property
    def initials(self):
        return f"{self.first_name[:1]}{self.last_name[:1]}".upper()
    @property
    def is_system_admin(self): return self.role == UserRole.SYSTEM_ADMIN
    @property
    def is_club_admin(self): return self.role == UserRole.CLUB_ADMIN
    @property
    def is_manager(self): return self.role == UserRole.MANAGER
    @property
    def is_member(self): return self.role == UserRole.MEMBER

    def __str__(self): return f"{self.full_name} <{self.email}>"
    class Meta:
        ordering = ['last_name', 'first_name']
