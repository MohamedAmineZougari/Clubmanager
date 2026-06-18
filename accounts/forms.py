from django import forms
from django.contrib.auth import get_user_model
User = get_user_model()


class LoginForm(forms.Form):
    email    = forms.EmailField(
        widget=forms.EmailInput(attrs={'placeholder': 'votre@email.com'})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': '••••••••'})
    )


class RegisterForm(forms.Form):
    """
    Using plain Form (not ModelForm) so we have full control over
    validation before any DB call is made.
    """
    first_name = forms.CharField(
        max_length=60,
        widget=forms.TextInput(attrs={'placeholder': 'Mohammed'})
    )
    last_name = forms.CharField(
        max_length=60,
        widget=forms.TextInput(attrs={'placeholder': 'Alami'})
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'placeholder': 'm.alami@example.com'})
    )
    password1 = forms.CharField(
        label='Mot de passe',
        widget=forms.PasswordInput(attrs={'placeholder': '••••••••'})
    )
    password2 = forms.CharField(
        label='Confirmer le mot de passe',
        widget=forms.PasswordInput(attrs={'placeholder': '••••••••'})
    )

    def clean_email(self):
        email = self.cleaned_data.get('email', '').lower().strip()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('Un compte avec cet email existe déjà.')
        return email

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get('password1')
        p2 = cleaned.get('password2')
        if p1 and p2 and p1 != p2:
            self.add_error('password2', 'Les mots de passe ne correspondent pas.')
        return cleaned

    def save(self):
        """Create and return the new User. Only call after is_valid()."""
        data = self.cleaned_data
        user = User.objects.create_user(
            email      = data['email'],
            password   = data['password1'],
            first_name = data['first_name'],
            last_name  = data['last_name'],
        )
        return user


class ProfileForm(forms.ModelForm):
    class Meta:
        model  = User
        fields = ['first_name', 'last_name', 'email', 'phone', 'bio', 'avatar']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-input'}),
            'last_name':  forms.TextInput(attrs={'class': 'form-input'}),
            'email':      forms.EmailInput(attrs={'class': 'form-input'}),
            'phone':      forms.TextInput(attrs={'class': 'form-input'}),
            'bio':        forms.Textarea(attrs={'class': 'form-input', 'rows': 3}),
        }


class PasswordChangeForm(forms.Form):
    old_password  = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-input'}))
    new_password1 = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-input'}))
    new_password2 = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-input'}))

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get('new_password1')
        p2 = cleaned.get('new_password2')
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError('Les mots de passe ne correspondent pas.')
        return cleaned
