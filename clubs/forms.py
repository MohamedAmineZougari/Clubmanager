from django import forms
from django.contrib.auth import get_user_model
from clubs.models import Club, Event, Membership, MembershipStatus, ClubCategory

User = get_user_model()

class ClubForm(forms.ModelForm):
    class Meta:
        model  = Club
        fields = ['name','description','category','emoji','color','logo','is_active']
        widgets = {
            'name':        forms.TextInput(attrs={'class':'form-input','placeholder':'Nom du club'}),
            'description': forms.Textarea(attrs={'class':'form-input','rows':4,'placeholder':'Décrivez votre club…'}),
            'category':    forms.Select(attrs={'class':'form-input'}),
            'emoji':       forms.TextInput(attrs={'class':'form-input','placeholder':'🏟️'}),
            'color':       forms.TextInput(attrs={'class':'form-input','placeholder':'#3b82f6,#8b5cf6'}),
        }

class EventForm(forms.ModelForm):
    class Meta:
        model  = Event
        fields = ['title','description','location','start_date','end_date','capacity','cover']
        widgets = {
            'title':       forms.TextInput(attrs={'class':'form-input'}),
            'description': forms.Textarea(attrs={'class':'form-input','rows':4}),
            'location':    forms.TextInput(attrs={'class':'form-input'}),
            'start_date':  forms.DateTimeInput(attrs={'class':'form-input','type':'datetime-local'}),
            'end_date':    forms.DateTimeInput(attrs={'class':'form-input','type':'datetime-local'}),
            'capacity':    forms.NumberInput(attrs={'class':'form-input'}),
        }

class ProposeMemberForm(forms.Form):
    user = forms.ModelChoiceField(queryset=User.objects.none(), label='Utilisateur',
                                   widget=forms.Select(attrs={'class':'form-input'}))
    def __init__(self, *args, club=None, **kwargs):
        super().__init__(*args, **kwargs)
        if club:
            excluded = Membership.objects.filter(
                club=club, status__in=[MembershipStatus.APPROVED, MembershipStatus.PENDING]
            ).values_list('user_id', flat=True)
            self.fields['user'].queryset = User.objects.filter(is_active=True).exclude(id__in=excluded)
