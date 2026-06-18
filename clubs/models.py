from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

User = settings.AUTH_USER_MODEL
MEMBER_MAX_CLUBS  = 3
CLUB_MAX_MANAGERS = 2

class ClubCategory(models.TextChoices):
    SPORT   = 'sport',   'Sport'
    CULTURE = 'culture', 'Culture'
    TECH    = 'tech',    'Tech'
    OTHER   = 'other',   'Autre'

class Club(models.Model):
    name        = models.CharField(max_length=120, unique=True)
    description = models.TextField(blank=True)
    category    = models.CharField(max_length=20, choices=ClubCategory.choices, default=ClubCategory.OTHER)
    emoji       = models.CharField(max_length=8, default='🏟️')
    color       = models.CharField(max_length=40, default='#3b82f6,#8b5cf6')
    logo        = models.ImageField(upload_to='club_logos/', blank=True, null=True)
    admin       = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name='administered_clubs')
    is_active   = models.BooleanField(default=True)
    created_at  = models.DateTimeField(auto_now_add=True)

    @property
    def active_members_count(self):
        return self.memberships.filter(status=MembershipStatus.APPROVED,
                                        club_role__in=[MembershipRole.MEMBER, MembershipRole.MANAGER]).count()
    @property
    def managers_count(self):
        return self.memberships.filter(status=MembershipStatus.APPROVED,
                                        club_role=MembershipRole.MANAGER).count()
    @property
    def pending_count(self):
        return self.memberships.filter(status=MembershipStatus.PENDING).count()
    @property
    def events_count(self):
        return self.events.filter(status=EventStatus.APPROVED).count()
    @property
    def has_manager_slot(self):
        return self.managers_count < CLUB_MAX_MANAGERS

    def __str__(self): return self.name
    class Meta: ordering = ['name']

class MembershipRole(models.TextChoices):
    MEMBER     = 'member',     'Adhérent'
    MANAGER    = 'manager',    'Responsable'
    CLUB_ADMIN = 'club_admin', 'Administrateur Club'

class MembershipStatus(models.TextChoices):
    PENDING  = 'pending',  'En attente'
    APPROVED = 'approved', 'Approuvé'
    REJECTED = 'rejected', 'Refusé'

class Membership(models.Model):
    user        = models.ForeignKey(User, on_delete=models.CASCADE, related_name='memberships')
    club        = models.ForeignKey(Club, on_delete=models.CASCADE, related_name='memberships')
    club_role   = models.CharField(max_length=20, choices=MembershipRole.choices, default=MembershipRole.MEMBER)
    status      = models.CharField(max_length=20, choices=MembershipStatus.choices, default=MembershipStatus.PENDING)
    is_approved = models.BooleanField(default=False)
    proposed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                                     related_name='proposed_memberships')
    requested_at = models.DateTimeField(default=timezone.now)
    decided_at   = models.DateTimeField(null=True, blank=True)
    notes        = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['user','club'],
                condition=models.Q(status='approved'),
                name='unique_approved_per_club'
            )
        ]
        ordering = ['-requested_at']

    def clean(self):
        errors = {}
        if self.status == MembershipStatus.APPROVED:
            # Rule 1: max 3 clubs
            count = (Membership.objects
                     .filter(user=self.user, status=MembershipStatus.APPROVED)
                     .exclude(pk=self.pk).count())
            if count >= MEMBER_MAX_CLUBS:
                errors['user'] = f'Maximum {MEMBER_MAX_CLUBS} clubs par membre.'
            # Rule 2: max 2 managers
            if self.club_role == MembershipRole.MANAGER:
                mgr_count = (Membership.objects
                             .filter(club=self.club, club_role=MembershipRole.MANAGER,
                                     status=MembershipStatus.APPROVED)
                             .exclude(pk=self.pk).count())
                if mgr_count >= CLUB_MAX_MANAGERS:
                    errors['club_role'] = f'Maximum {CLUB_MAX_MANAGERS} responsables par club.'
            # Rule 3: max 1 club admin
            if self.club_role == MembershipRole.CLUB_ADMIN:
                ca_count = (Membership.objects
                            .filter(club=self.club, club_role=MembershipRole.CLUB_ADMIN,
                                    status=MembershipStatus.APPROVED)
                            .exclude(pk=self.pk).count())
                if ca_count >= 1:
                    errors['club_role'] = 'Ce club a déjà un administrateur.'
        if errors: raise ValidationError(errors)

    def save(self, *args, **kwargs):
        self.full_clean()
        self.is_approved = (self.status == MembershipStatus.APPROVED)
        if self.is_approved and not self.decided_at:
            self.decided_at = timezone.now()
        super().save(*args, **kwargs)

    def approve(self):
        self.status = MembershipStatus.APPROVED
        self.save()

    def reject(self, reason=''):
        self.status = MembershipStatus.REJECTED
        self.notes  = reason
        self.save()

    def __str__(self):
        return f'{self.user} @ {self.club} [{self.club_role}/{self.status}]'

class EventStatus(models.TextChoices):
    PENDING  = 'pending',  'En attente'
    APPROVED = 'approved', 'Approuvé'
    REJECTED = 'rejected', 'Refusé'

class Event(models.Model):
    club        = models.ForeignKey(Club, on_delete=models.CASCADE, related_name='events')
    title       = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    location    = models.CharField(max_length=200, blank=True)
    start_date  = models.DateTimeField()
    end_date    = models.DateTimeField(null=True, blank=True)
    capacity    = models.PositiveIntegerField(default=0)
    registrations = models.PositiveIntegerField(default=0)
    cover       = models.ImageField(upload_to='event_covers/', blank=True, null=True)
    status      = models.CharField(max_length=20, choices=EventStatus.choices, default=EventStatus.PENDING)
    is_approved = models.BooleanField(default=False)
    proposed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='proposed_events')
    decided_by  = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='decided_events')
    created_at  = models.DateTimeField(auto_now_add=True)
    decided_at  = models.DateTimeField(null=True, blank=True)
    rejection_note = models.TextField(blank=True)

    @property
    def fill_pct(self):
        if not self.capacity: return 0
        return min(100, round(self.registrations / self.capacity * 100))

    def save(self, *args, **kwargs):
        self.is_approved = (self.status == EventStatus.APPROVED)
        if self.is_approved and not self.decided_at:
            self.decided_at = timezone.now()
        super().save(*args, **kwargs)

    def approve(self, by):
        self.status = EventStatus.APPROVED
        self.decided_by = by
        self.save()

    def reject(self, by, reason=''):
        self.status = EventStatus.REJECTED
        self.decided_by = by
        self.rejection_note = reason
        self.save()

    def __str__(self): return f'[{self.club}] {self.title}'
    class Meta: ordering = ['start_date']
