"""
Run: py manage.py shell -c "exec(open('seed_data.py').read())"
"""
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

from accounts.models import User, UserRole
from clubs.models import Club, Membership, MembershipRole, MembershipStatus, Event, EventStatus
from django.utils import timezone
from datetime import timedelta

print("Seeding demo data...")

def make_user(email, fn, ln, role, staff=False, su=False):
    u, _ = User.objects.get_or_create(email=email, defaults={
        'first_name': fn, 'last_name': ln,
        'role': role, 'is_staff': staff, 'is_superuser': su,
    })
    u.set_password('demo1234')
    u.save()
    print(f'  ✓ {u.full_name} [{role}]')
    return u

# ── Users ────────────────────────────────────────────────────────────────────
sysadmin  = make_user('admin@demo.com',      'Système',  'Admin',     UserRole.SYSTEM_ADMIN, True, True)
cadmin    = make_user('clubadmin@demo.com',  'Alice',    'Martin',    UserRole.CLUB_ADMIN)
manager   = make_user('manager@demo.com',    'Bob',      'Dupont',    UserRole.MANAGER)
member    = make_user('member@demo.com',     'Carla',    'Benali',    UserRole.MEMBER)
member2   = make_user('member2@demo.com',    'Hamid',    'Tazi',      UserRole.MEMBER)

# ── Clubs — each gets its OWN admin (fixes MultipleObjectsReturned) ───────────
club1, _ = Club.objects.get_or_create(name='Club Tennis Casablanca', defaults={
    'description': 'Club de tennis ouvert à tous niveaux.',
    'category': 'sport', 'emoji': '🎾', 'color': '#0d6efd,#6610f2',
    'admin': cadmin, 'is_active': True,
})

club2, _ = Club.objects.get_or_create(name='Club Développeurs Maroc', defaults={
    'description': 'Communauté de développeurs passionnés.',
    'category': 'tech', 'emoji': '💻', 'color': '#198754,#0dcaf0',
    'admin': cadmin, 'is_active': True,
})

club3, _ = Club.objects.get_or_create(name='Association Cinéma & Arts', defaults={
    'description': 'Projections, ateliers peinture, expositions.',
    'category': 'culture', 'emoji': '🎬', 'color': '#d63384,#6f42c1',
    'admin': cadmin, 'is_active': True,
})
print(f'  ✓ Clubs créés: {club1}, {club2}, {club3}')

# ── Memberships ───────────────────────────────────────────────────────────────
def join(user, club, role, status):
    Membership.objects.get_or_create(user=user, club=club, club_role=role, defaults={'status': status})

# Club admin memberships
for club in [club1, club2, club3]:
    join(cadmin, club, MembershipRole.CLUB_ADMIN, MembershipStatus.APPROVED)

# Manager is approved in club1
join(manager, club1, MembershipRole.MANAGER,    MembershipStatus.APPROVED)

# Members
join(member,  club1, MembershipRole.MEMBER,     MembershipStatus.APPROVED)
join(member2, club1, MembershipRole.MEMBER,     MembershipStatus.PENDING)   # pending request

# ── Events ────────────────────────────────────────────────────────────────────
now = timezone.now()
Event.objects.get_or_create(title='Tournoi de Tennis — Été 2025', defaults={
    'club': club1,
    'description': 'Grand tournoi annuel ouvert à tous.',
    'location': "Complexe Sportif Ben M'Sik",
    'start_date': now + timedelta(days=15),
    'capacity': 32, 'registrations': 24,
    'status': EventStatus.APPROVED,
    'proposed_by': manager, 'decided_by': cadmin,
})
Event.objects.get_or_create(title='Hackathon Tech Maroc 2025', defaults={
    'club': club2,
    'description': '48h de code et innovation.',
    'location': 'TechHub Casa, Anfa',
    'start_date': now + timedelta(days=30),
    'capacity': 100, 'registrations': 80,
    'status': EventStatus.PENDING,   # waiting for approval
    'proposed_by': manager,
})
print('  ✓ Events créés')

print("""
✅ Done! Comptes demo:
  admin@demo.com       / demo1234  → System Admin
  clubadmin@demo.com   / demo1234  → Club Admin (gère 3 clubs)
  manager@demo.com     / demo1234  → Responsable (Club Tennis)
  member@demo.com      / demo1234  → Adhérent (Club Tennis, approuvé)
  member2@demo.com     / demo1234  → Adhérent (Club Tennis, en attente)
""")
