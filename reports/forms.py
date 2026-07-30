from django import forms
from .models import Report, Equipment, Room, Floor


class ReportForm(forms.ModelForm):
    class Meta:
        model = Report
        fields = ['description', 'photo', 'contact_email']
        labels = {
            'description': 'Kaj je narobe?',
            'photo': 'Fotografija (neobvezno)',
            'contact_email': 'E-pošta (neobvezno, za povratno informacijo)',
        }
        widgets = {
            'description': forms.Textarea(attrs={
                'rows': 4,
                'placeholder': 'Opiši napako čim bolj natančno …',
                'required': True,
            }),
            'photo': forms.ClearableFileInput(attrs={
                'accept': 'image/*',
                'capture': 'environment',
            }),
            'contact_email': forms.EmailInput(attrs={
                'placeholder': 'ime.priimek@fri.uni-lj.si',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['photo'].required = False

    def clean_description(self):
        description = self.cleaned_data['description'].strip()
        if not description:
            raise forms.ValidationError('Prosimo, opiši napako.')
        return description


class EquipmentForm(forms.ModelForm):
    class Meta:
        model = Equipment
        fields = ['code', 'name', 'room', 'category']
        labels = {
            'code': 'Oznaka (za QR kodo)',
            'name': 'Ime opreme',
            'room': 'Prostor',
            'category': 'Kategorija',
        }
        widgets = {
            'code': forms.TextInput(attrs={'placeholder': 'npr. P02-PROJ'}),
            'name': forms.TextInput(attrs={'placeholder': 'npr. Projektor'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['room'].queryset = Room.objects.select_related('floor').order_by('floor__order', 'name')
        self.fields['room'].empty_label = 'Izberi prostor …'


class FloorForm(forms.ModelForm):
    class Meta:
        model = Floor
        fields = ['name', 'order']
        labels = {'name': 'Naziv nadstropja', 'order': 'Vrstni red'}
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'npr. Pritličje, 1. nadstropje'}),
        }


class RoomForm(forms.ModelForm):
    class Meta:
        model = Room
        fields = ['name', 'pos_x', 'pos_y', 'width', 'height']
        labels = {'name': 'Naziv sobe'}
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'npr. P02'}),
            'pos_x': forms.HiddenInput(),
            'pos_y': forms.HiddenInput(),
            'width': forms.HiddenInput(),
            'height': forms.HiddenInput(),
        }
