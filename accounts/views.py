from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views import View
from accounts.forms import LoginForm, RegisterForm, ProfileForm, PasswordChangeForm

User = get_user_model()


class LoginView(View):
    template_name = 'accounts/login.html'

    def get(self, request):
        if request.user.is_authenticated:
            return redirect('dashboard')
        return render(request, self.template_name, {'form': LoginForm()})

    def post(self, request):
        form = LoginForm(data=request.POST)
        if form.is_valid():
            user = authenticate(
                request,
                email    = form.cleaned_data['email'],
                password = form.cleaned_data['password'],
            )
            if user:
                login(request, user)
                return redirect(request.GET.get('next', 'dashboard'))
            messages.error(request, 'Email ou mot de passe incorrect.')
        return render(request, self.template_name, {'form': form})


class RegisterView(View):
    template_name = 'accounts/register.html'

    def get(self, request):
        if request.user.is_authenticated:
            return redirect('dashboard')
        return render(request, self.template_name, {'form': RegisterForm()})

    def post(self, request):
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()          # safe — validation already passed
            login(request, user)
            messages.success(request, f'Bienvenue, {user.first_name} !')
            return redirect('dashboard')
        # form.is_valid() returned False — errors are shown in template
        return render(request, self.template_name, {'form': form})


def logout_view(request):
    logout(request)
    return redirect('login')


@login_required
def profile_view(request):
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profil mis à jour !')
            return redirect('profile')
    else:
        form = ProfileForm(instance=request.user)

    from clubs.models import Membership, MembershipStatus
    my_memberships = Membership.objects.filter(
        user=request.user, status=MembershipStatus.APPROVED
    ).select_related('club')

    return render(request, 'accounts/profile.html', {
        'form':           form,
        'my_memberships': my_memberships,
        'active_page':    'profil',
    })


@login_required
def settings_view(request):
    profile_form = ProfileForm(instance=request.user)
    pwd_form     = PasswordChangeForm()

    if request.method == 'POST':
        if 'save_profile' in request.POST:
            profile_form = ProfileForm(
                request.POST, request.FILES, instance=request.user
            )
            if profile_form.is_valid():
                profile_form.save()
                messages.success(request, 'Profil mis à jour !')
                return redirect('settings')

        elif 'change_password' in request.POST:
            pwd_form = PasswordChangeForm(request.POST)
            if pwd_form.is_valid():
                if request.user.check_password(pwd_form.cleaned_data['old_password']):
                    request.user.set_password(pwd_form.cleaned_data['new_password1'])
                    request.user.save()
                    messages.success(request, 'Mot de passe modifié !')
                    return redirect('login')
                else:
                    messages.error(request, 'Mot de passe actuel incorrect.')

    return render(request, 'accounts/settings.html', {
        'profile_form': profile_form,
        'pwd_form':     pwd_form,
        'active_page':  'parametres',
    })
