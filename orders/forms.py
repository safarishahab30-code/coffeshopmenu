from datetime import datetime, date
from django import forms
from django.utils import timezone
from .models import Order, Reservation


class ReservationForm(forms.ModelForm):
    guests_count = forms.IntegerField(min_value=1, max_value=30)

    class Meta:
        model = Reservation
        fields = [
            "customer_name",
            "phone",
            "guests_count",
            "reservation_date",
            "reservation_time",
            "table_number",
            "notes",
        ]

    def clean_reservation_time(self):
        val = self.cleaned_data.get("reservation_time")
        if isinstance(val, str):
            try:
                parts = [int(p) for p in val.split(":")]
                if len(parts) < 2 or not (0 <= parts[0] <= 23 and 0 <= parts[1] <= 59):
                    raise forms.ValidationError("ساعت نامعتبر است.")
            except (ValueError, TypeError):
                raise forms.ValidationError("فرمت ساعت نامعتبر است.")
        return val

    def clean(self):
        cleaned_data = super().clean()
        r_date = cleaned_data.get("reservation_date")
        r_time = cleaned_data.get("reservation_time")

        if r_date:
            if isinstance(r_date, str):
                try:
                    r_date = datetime.strptime(r_date, "%Y-%m-%d").date()
                except ValueError:
                    self.add_error("reservation_date", "تاریخ نامعتبر است.")
                    return cleaned_data
            if r_date < date.today():
                self.add_error("reservation_date", "زمان رزرو باید در آینده باشد.")

        return cleaned_data


class OrderCreateForm(forms.ModelForm):
    table_number = forms.CharField(
        max_length=50,
        required=True,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "شماره میز یا takeaway"
        }),
        label="شماره میز",
    )

    class Meta:
        model = Order
        fields = ["first_name", "last_name", "phone", "table_number", "address"]
        widgets = {
            "first_name": forms.TextInput(attrs={"class": "form-control", "placeholder": "نام خود را وارد کنید"}),
            "last_name": forms.TextInput(attrs={"class": "form-control", "placeholder": "نام خانوادگی (اختیاری)"}),
            "phone": forms.TextInput(attrs={"class": "form-control", "placeholder": "مثال: 09123456789"}),
            "address": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 2,
                "placeholder": "توضیحات سفارش (اختیاری: مثلاً بدون شکر، آب ولرم و...)"
            }),
        }
        labels = {
            "first_name": "نام",
            "last_name": "نام خانوادگی",
            "phone": "شماره تماس",
            "address": "توضیحات سفارش",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "last_name" in self.fields:
            self.fields["last_name"].required = False
        if "address" in self.fields:
            self.fields["address"].required = False

    def clean_phone(self):
        phone = self.cleaned_data.get("phone", "")
        return phone.strip() if phone else ""


class CartAddProductForm(forms.Form):
    quantity = forms.IntegerField(
        min_value=1,
        max_value=20,
        initial=1,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'style': 'width: 60px; padding: 6px; text-align: center; border: 1px solid #e6ded3; border-radius: 8px; font-size: 14px; background: #fff;'
        })
    )
    override = forms.BooleanField(required=False, initial=False, widget=forms.HiddenInput)
