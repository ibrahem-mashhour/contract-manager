from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Contract


class ContractForm(forms.ModelForm):
    class Meta:
        model = Contract
        fields = [
            "counterparty",
            "contract_type",
            "start_date",
            "end_date",
            "auto_renew",
            "pdf_file",
            "notes",
        ]
        widgets = {
            "counterparty": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "اسم الشركة أو الشخص"}
            ),
            "contract_type": forms.Select(attrs={"class": "form-select"}),
            "start_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "end_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "auto_renew": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "pdf_file": forms.ClearableFileInput(attrs={"class": "form-control", "accept": ".pdf"}),
            "notes": forms.Textarea(
                attrs={"class": "form-control", "rows": 4, "placeholder": "أي تفاصيل إضافية..."}
            ),
        }

    def clean_pdf_file(self):
        pdf = self.cleaned_data.get("pdf_file")
        if pdf and hasattr(pdf, "name") and not pdf.name.lower().endswith(".pdf"):
            raise forms.ValidationError("الملف المرفوع يجب أن يكون بصيغة PDF.")
        return pdf

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get("start_date")
        end = cleaned.get("end_date")
        if start and end and end < start:
            self.add_error("end_date", "تاريخ الانتهاء يجب أن يكون بعد تاريخ البداية.")
        return cleaned


class SignUpForm(UserCreationForm):
    email = forms.EmailField(
        label="البريد الإلكتروني",
        required=False,
        widget=forms.EmailInput(attrs={"class": "form-control"}),
    )

    class Meta:
        model = User
        fields = ("username", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "اسم المستخدم"
        self.fields["username"].widget = forms.TextInput(attrs={"class": "form-control"})
        self.fields["password1"].label = "كلمة المرور"
        self.fields["password1"].widget = forms.PasswordInput(attrs={"class": "form-control"})
        self.fields["password2"].label = "تأكيد كلمة المرور"
        self.fields["password2"].widget = forms.PasswordInput(attrs={"class": "form-control"})
        self.fields["email"].widget.attrs["class"] = "form-control"
