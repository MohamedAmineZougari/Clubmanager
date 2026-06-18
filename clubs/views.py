from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views import View

from clubs.forms import ClubForm, EventForm, ProposeMemberForm
from clubs.mixins import SystemAdminMixin, ClubAdminOrSystemMixin, ManagerMixin
from clubs.models import (Club, Event, EventStatus, Membership,
                           MembershipRole, MembershipStatus,
                           MEMBER_MAX_CLUBS, CLUB_MAX_MANAGERS)

User = get_user_model()


# ── helpers ──────────────────────────────────────────────────────────────────
def _pending_count(request):
    if not request.user.is_authenticated:
        return 0
    if request.user.is_system_admin:
        return Membership.objects.filter(status=MembershipStatus.PENDING).count()
    if request.user.is_club_admin:
        return Membership.objects.filter(
            club__admin=request.user, status=MembershipStatus.PENDING
        ).count()
    return 0


# ── DASHBOARD ROUTER ─────────────────────────────────────────────────────────
@login_required
def dashboard_router(request):
    role = request.user.role
    if role == 'system_admin': return redirect('admin_dashboard')
    if role == 'club_admin':   return redirect('clubadmin_dashboard')
    if role == 'manager':      return redirect('manager_dashboard')
    return redirect('member_dashboard')


# ── SYSTEM ADMIN DASHBOARD ───────────────────────────────────────────────────
class AdminDashboardView(SystemAdminMixin, View):
    def get(self, request):
        clubs = Club.objects.annotate(
            total_members=Count('memberships', filter=Q(memberships__status='approved')),
            total_pending=Count('memberships', filter=Q(memberships__status='pending')),
            total_events =Count('events',      filter=Q(events__status='approved')),
        ).order_by('name')
        context = {
            'clubs':         clubs,
            'total_clubs':   clubs.filter(is_active=True).count(),
            'total_users':   User.objects.count(),
            'total_members': Membership.objects.filter(status=MembershipStatus.APPROVED).count(),
            'total_pending': Membership.objects.filter(status=MembershipStatus.PENDING).count(),
            'pending_list':  Membership.objects.filter(
                                 status=MembershipStatus.PENDING
                             ).select_related('user', 'club', 'proposed_by')[:20],
            'active_page':   'dashboard',
            'pending_badge': _pending_count(request),
        }
        return render(request, 'clubs/dashboard_admin.html', context)


# ── CLUB ADMIN DASHBOARD ─────────────────────────────────────────────────────
class ClubAdminDashboardView(LoginRequiredMixin, View):
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not request.user.is_club_admin:
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def get(self, request):
        # FIX: club admin can manage MULTIPLE clubs — use filter, not get
        clubs = Club.objects.filter(admin=request.user)

        # Aggregate all pending/approved across all managed clubs
        pending_members = Membership.objects.filter(
            club__in=clubs,
            status=MembershipStatus.PENDING,
            club_role=MembershipRole.MEMBER,
        ).select_related('user', 'club', 'proposed_by')

        pending_promotions = Membership.objects.filter(
            club__in=clubs,
            status=MembershipStatus.PENDING,
            club_role=MembershipRole.MANAGER,
        ).select_related('user', 'club')

        pending_events = Event.objects.filter(
            club__in=clubs,
            status=EventStatus.PENDING,
        ).select_related('proposed_by', 'club')

        approved_members = Membership.objects.filter(
            club__in=clubs,
            status=MembershipStatus.APPROVED,
            club_role__in=[MembershipRole.MEMBER, MembershipRole.MANAGER],
        ).select_related('user', 'club')

        context = {
            'clubs':              clubs,
            'pending_members':    pending_members,
            'pending_promotions': pending_promotions,
            'pending_events':     pending_events,
            'approved_members':   approved_members,
            'max_managers':       CLUB_MAX_MANAGERS,
            'active_page':        'dashboard',
            'pending_badge':      _pending_count(request),
        }
        return render(request, 'clubs/dashboard_clubadmin.html', context)


# ── MANAGER DASHBOARD ────────────────────────────────────────────────────────
class ManagerDashboardView(LoginRequiredMixin, View):
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not request.user.is_manager:
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def get(self, request):
        memberships = Membership.objects.filter(
            user=request.user,
            club_role=MembershipRole.MANAGER,
            status=MembershipStatus.APPROVED,
        ).select_related('club')
        context = {
            'managed_clubs':       [m.club for m in memberships],
            'my_proposed_events':  Event.objects.filter(
                                       proposed_by=request.user,
                                       status=EventStatus.PENDING,
                                   ).select_related('club'),
            'my_proposed_members': Membership.objects.filter(
                                       proposed_by=request.user,
                                       status=MembershipStatus.PENDING,
                                   ).select_related('user', 'club'),
            'active_page': 'dashboard',
        }
        return render(request, 'clubs/dashboard_manager.html', context)


# ── MEMBER DASHBOARD ─────────────────────────────────────────────────────────
class MemberDashboardView(LoginRequiredMixin, View):
    def get(self, request):
        joined_ids = Membership.objects.filter(
            user=request.user,
            status__in=[MembershipStatus.APPROVED, MembershipStatus.PENDING],
        ).values_list('club_id', flat=True)

        my_memberships = Membership.objects.filter(
            user=request.user, status=MembershipStatus.APPROVED
        ).select_related('club')

        context = {
            'my_memberships':   my_memberships,
            'available_clubs':  Club.objects.filter(is_active=True).exclude(id__in=joined_ids),
            'pending_requests': Membership.objects.filter(
                                    user=request.user,
                                    status=MembershipStatus.PENDING,
                                ).select_related('club'),
            'can_join_more':    my_memberships.count() < MEMBER_MAX_CLUBS,
            'max_clubs':        MEMBER_MAX_CLUBS,
            'active_page':      'accueil',
        }
        return render(request, 'clubs/dashboard_member.html', context)


# ── HOME ─────────────────────────────────────────────────────────────────────
@login_required
def home_view(request):
    clubs  = Club.objects.filter(is_active=True).order_by('name')[:4]
    events = Event.objects.filter(
        status=EventStatus.APPROVED
    ).order_by('start_date')[:4]
    return render(request, 'clubs/home.html', {
        'clubs':         clubs,
        'events':        events,
        'total_clubs':   Club.objects.filter(is_active=True).count(),
        'total_users':   User.objects.count(),
        'total_events':  Event.objects.filter(status=EventStatus.APPROVED).count(),
        'total_pending': Membership.objects.filter(status=MembershipStatus.PENDING).count(),
        'active_page':   'accueil',
        'pending_badge': _pending_count(request),
    })


# ── CLUBS LIST ───────────────────────────────────────────────────────────────
@login_required
def clubs_list(request):
    cat = request.GET.get('cat', 'all')
    q   = request.GET.get('q', '')
    qs  = Club.objects.filter(is_active=True)
    if cat != 'all':
        qs = qs.filter(category=cat)
    if q:
        qs = qs.filter(name__icontains=q)
    return render(request, 'clubs/clubs_list.html', {
        'clubs':       qs,
        'current_cat': cat,
        'q':           q,
        'active_page': 'clubs',
        'pending_badge': _pending_count(request),
    })


# ── CLUB DETAIL ──────────────────────────────────────────────────────────────
@login_required
def club_detail(request, pk):
    club = get_object_or_404(Club, pk=pk)
    user_membership = Membership.objects.filter(
        user=request.user, club=club, status=MembershipStatus.APPROVED
    ).first()
    has_pending = Membership.objects.filter(
        user=request.user, club=club, status=MembershipStatus.PENDING
    ).exists()
    return render(request, 'clubs/club_detail.html', {
        'club':            club,
        'members':         club.memberships.filter(
                               status=MembershipStatus.APPROVED
                           ).select_related('user')[:5],
        'events':          club.events.filter(
                               status=EventStatus.APPROVED
                           ).order_by('start_date')[:3],
        'user_membership': user_membership,
        'has_pending':     has_pending,
        'can_join':        not user_membership and not has_pending,
        'active_page':     'clubs',
        'pending_badge':   _pending_count(request),
    })


# ── JOIN CLUB ────────────────────────────────────────────────────────────────
class JoinClubView(LoginRequiredMixin, View):
    def post(self, request, pk):
        club = get_object_or_404(Club, pk=pk, is_active=True)
        already = Membership.objects.filter(
            user=request.user, club=club,
            status__in=[MembershipStatus.APPROVED, MembershipStatus.PENDING],
        ).exists()
        if already:
            messages.warning(request, 'Vous avez déjà une adhésion active ou en attente.')
            return redirect('club_detail', pk=pk)
        current = Membership.objects.filter(
            user=request.user, status=MembershipStatus.APPROVED
        ).count()
        if current >= MEMBER_MAX_CLUBS:
            messages.error(request, f'Maximum {MEMBER_MAX_CLUBS} clubs autorisés.')
            return redirect('club_detail', pk=pk)
        Membership.objects.create(
            user=request.user, club=club,
            club_role=MembershipRole.MEMBER,
            status=MembershipStatus.PENDING,
        )
        messages.success(request, f'Demande envoyée à « {club.name} » !')
        return redirect('club_detail', pk=pk)


# ── REQUEST PROMOTION ────────────────────────────────────────────────────────
class RequestPromotionView(LoginRequiredMixin, View):
    def post(self, request, pk):
        club = get_object_or_404(Club, pk=pk)
        is_member = Membership.objects.filter(
            user=request.user, club=club,
            club_role=MembershipRole.MEMBER,
            status=MembershipStatus.APPROVED,
        ).exists()
        if not is_member:
            messages.error(request, 'Vous devez être adhérent pour demander une promotion.')
            return redirect('member_dashboard')
        already = Membership.objects.filter(
            user=request.user, club=club,
            club_role=MembershipRole.MANAGER,
            status=MembershipStatus.PENDING,
        ).exists()
        if already:
            messages.warning(request, 'Demande de promotion déjà en cours.')
            return redirect('member_dashboard')
        if not club.has_manager_slot:
            messages.error(request, f'Ce club a déjà {CLUB_MAX_MANAGERS} responsables.')
            return redirect('member_dashboard')
        Membership.objects.create(
            user=request.user, club=club,
            club_role=MembershipRole.MANAGER,
            status=MembershipStatus.PENDING,
        )
        messages.success(request, 'Demande de promotion envoyée !')
        return redirect('member_dashboard')


# ── APPROVE / REJECT MEMBERSHIP ──────────────────────────────────────────────
class ApproveMembershipView(LoginRequiredMixin, View):
    def post(self, request, pk):
        m = get_object_or_404(Membership, pk=pk)
        # Permission: system admin OR the admin of that specific club
        if not request.user.is_system_admin and m.club.admin_id != request.user.pk:
            raise PermissionDenied
        try:
            with transaction.atomic():
                m.approve()
                if m.club_role == MembershipRole.MANAGER:
                    m.user.role = 'manager'
                    m.user.save(update_fields=['role'])
            messages.success(
                request,
                f'{m.user.full_name} approuvé(e) comme {m.get_club_role_display()}.'
            )
        except ValidationError as e:
            messages.error(request, str(e))
        return redirect(request.META.get('HTTP_REFERER', 'dashboard'))


class RejectMembershipView(LoginRequiredMixin, View):
    def post(self, request, pk):
        m = get_object_or_404(Membership, pk=pk)
        if not request.user.is_system_admin and m.club.admin_id != request.user.pk:
            raise PermissionDenied
        m.reject(reason=request.POST.get('reason', ''))
        messages.info(request, f'Demande de {m.user.full_name} refusée.')
        return redirect(request.META.get('HTTP_REFERER', 'dashboard'))


# ── APPROVE / REJECT EVENT ────────────────────────────────────────────────────
class ApproveEventView(LoginRequiredMixin, View):
    def post(self, request, pk):
        e = get_object_or_404(Event, pk=pk)
        if not request.user.is_system_admin and e.club.admin_id != request.user.pk:
            raise PermissionDenied
        e.approve(by=request.user)
        messages.success(request, f'Événement « {e.title} » approuvé.')
        return redirect(request.META.get('HTTP_REFERER', 'dashboard'))


class RejectEventView(LoginRequiredMixin, View):
    def post(self, request, pk):
        e = get_object_or_404(Event, pk=pk)
        if not request.user.is_system_admin and e.club.admin_id != request.user.pk:
            raise PermissionDenied
        e.reject(by=request.user, reason=request.POST.get('reason', ''))
        messages.info(request, f'Événement « {e.title} » refusé.')
        return redirect(request.META.get('HTTP_REFERER', 'dashboard'))


# ── PROPOSE MEMBER (Manager) ─────────────────────────────────────────────────
class ProposeMemberView(ManagerMixin, View):
    template_name = 'clubs/propose_member.html'

    def get(self, request, club_pk):
        club = get_object_or_404(Club, pk=club_pk)
        return render(request, self.template_name, {
            'form': ProposeMemberForm(club=club), 'club': club
        })

    def post(self, request, club_pk):
        club = get_object_or_404(Club, pk=club_pk)
        form = ProposeMemberForm(request.POST, club=club)
        if form.is_valid():
            Membership.objects.create(
                user=form.cleaned_data['user'],
                club=club,
                club_role=MembershipRole.MEMBER,
                status=MembershipStatus.PENDING,
                proposed_by=request.user,
            )
            messages.success(request, 'Membre proposé avec succès.')
            return redirect('manager_dashboard')
        return render(request, self.template_name, {'form': form, 'club': club})


# ── PROPOSE EVENT (Manager) ──────────────────────────────────────────────────
class ProposeEventView(ManagerMixin, View):
    template_name = 'clubs/propose_event.html'

    def get(self, request, club_pk):
        club = get_object_or_404(Club, pk=club_pk)
        return render(request, self.template_name, {
            'form': EventForm(), 'club': club
        })

    def post(self, request, club_pk):
        club = get_object_or_404(Club, pk=club_pk)
        form = EventForm(request.POST, request.FILES)
        if form.is_valid():
            ev = form.save(commit=False)
            ev.club        = club
            ev.proposed_by = request.user
            ev.status      = EventStatus.PENDING
            ev.save()
            messages.success(
                request,
                f'Événement « {ev.title} » proposé. En attente d\'approbation.'
            )
            return redirect('manager_dashboard')
        return render(request, self.template_name, {'form': form, 'club': club})


# ── EVENTS LIST ───────────────────────────────────────────────────────────────
@login_required
def events_list(request):
    tab = request.GET.get('tab', 'upcoming')
    now = timezone.now()
    qs  = Event.objects.filter(status=EventStatus.APPROVED).select_related('club')
    if tab == 'past':
        qs = qs.filter(start_date__lt=now).order_by('-start_date')
    else:
        qs = qs.filter(start_date__gte=now).order_by('start_date')
    return render(request, 'clubs/events_list.html', {
        'events':        qs,
        'tab':           tab,
        'active_page':   'evenements',
        'pending_badge': _pending_count(request),
    })


# ── MEMBERS LIST ─────────────────────────────────────────────────────────────
@login_required
def members_list(request):
    if not (request.user.is_system_admin or request.user.is_club_admin):
        raise PermissionDenied

    q = request.GET.get('q', '')

    if request.user.is_system_admin:
        # System admin sees everything
        all_m   = Membership.objects.filter(
                      status=MembershipStatus.APPROVED
                  ).select_related('user', 'club')
        pending = Membership.objects.filter(
                      status=MembershipStatus.PENDING
                  ).select_related('user', 'club', 'proposed_by')
    else:
        # FIX: club admin may manage MULTIPLE clubs — filter by all their clubs
        clubs   = Club.objects.filter(admin=request.user)
        all_m   = Membership.objects.filter(
                      club__in=clubs,
                      status=MembershipStatus.APPROVED,
                  ).select_related('user', 'club')
        pending = Membership.objects.filter(
                      club__in=clubs,
                      status=MembershipStatus.PENDING,
                  ).select_related('user', 'club', 'proposed_by')

    if q:
        all_m = all_m.filter(
            Q(user__first_name__icontains=q) |
            Q(user__last_name__icontains=q)  |
            Q(user__email__icontains=q)
        )

    return render(request, 'clubs/members_list.html', {
        'all_members':   all_m,
        'pending_list':  pending,
        'q':             q,
        'active_page':   'membres',
        'pending_badge': _pending_count(request),
    })


# ── CLUB CRUD (System Admin) ──────────────────────────────────────────────────
class ClubCreateView(SystemAdminMixin, View):
    def get(self, request):
        return render(request, 'clubs/club_form.html', {
            'form': ClubForm(), 'action': 'Créer'
        })

    def post(self, request):
        form = ClubForm(request.POST, request.FILES)
        if form.is_valid():
            club = form.save()
            messages.success(request, f'Club « {club.name} » créé !')
            return redirect('clubs_list')
        return render(request, 'clubs/club_form.html', {'form': form, 'action': 'Créer'})


class ClubEditView(SystemAdminMixin, View):
    def get(self, request, pk):
        club = get_object_or_404(Club, pk=pk)
        return render(request, 'clubs/club_form.html', {
            'form': ClubForm(instance=club), 'club': club, 'action': 'Modifier'
        })

    def post(self, request, pk):
        club = get_object_or_404(Club, pk=pk)
        form = ClubForm(request.POST, request.FILES, instance=club)
        if form.is_valid():
            form.save()
            messages.success(request, f'Club « {club.name} » mis à jour.')
            return redirect('clubs_list')
        return render(request, 'clubs/club_form.html', {
            'form': form, 'club': club, 'action': 'Modifier'
        })


class ClubDeleteView(SystemAdminMixin, View):
    def post(self, request, pk):
        club = get_object_or_404(Club, pk=pk)
        name = club.name
        club.delete()
        messages.success(request, f'Club « {name} » supprimé.')
        return redirect('admin_dashboard')


# ── ASSIGN CLUB ADMIN ─────────────────────────────────────────────────────────
class AssignClubAdminView(SystemAdminMixin, View):
    def post(self, request, pk):
        club      = get_object_or_404(Club, pk=pk)
        new_admin = get_object_or_404(User, pk=request.POST.get('user_id'))
        with transaction.atomic():
            if club.admin:
                old = club.admin
                old.role = 'member'
                old.save(update_fields=['role'])
                Membership.objects.filter(
                    user=old, club=club,
                    club_role=MembershipRole.CLUB_ADMIN,
                ).update(status=MembershipStatus.REJECTED)
            new_admin.role = 'club_admin'
            new_admin.save(update_fields=['role'])
            club.admin = new_admin
            club.save(update_fields=['admin'])
            Membership.objects.update_or_create(
                user=new_admin, club=club,
                defaults={
                    'club_role': MembershipRole.CLUB_ADMIN,
                    'status':    MembershipStatus.APPROVED,
                },
            )
        messages.success(
            request,
            f'{new_admin.full_name} est maintenant admin de {club.name}.'
        )
        return redirect('admin_dashboard')
