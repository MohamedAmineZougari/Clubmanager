from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404
from functools import wraps
from clubs.models import Club, Membership, MembershipRole, MembershipStatus

class RoleRequiredMixin(LoginRequiredMixin):
    allowed_roles = []
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated: return self.handle_no_permission()
        if request.user.role not in self.allowed_roles: raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

class SystemAdminMixin(RoleRequiredMixin):
    allowed_roles = ['system_admin']

class ClubAdminOrSystemMixin(LoginRequiredMixin):
    """User must be the club admin of the club in URL, or system admin."""
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated: return self.handle_no_permission()
        if request.user.is_system_admin: return super().dispatch(request, *args, **kwargs)
        club_pk = self.kwargs.get('club_pk') or self.kwargs.get('pk')
        if club_pk:
            club = get_object_or_404(Club, pk=club_pk)
            if club.admin_id != request.user.pk: raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

class ManagerMixin(LoginRequiredMixin):
    """User is an approved manager of the club in URL (or club admin/system admin)."""
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated: return self.handle_no_permission()
        if request.user.role in ('system_admin', 'club_admin'): return super().dispatch(request, *args, **kwargs)
        club_pk = self.kwargs.get('club_pk')
        if club_pk:
            ok = Membership.objects.filter(
                user=request.user, club_id=club_pk,
                club_role=MembershipRole.MANAGER, status=MembershipStatus.APPROVED
            ).exists()
            if not ok: raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)
