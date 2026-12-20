from django import forms
from datetime import datetime
from django.utils import timezone
from .models import Order, Reservation


class ReservationForm(forms.ModelForm):
    guests_count = forms.IntegerField(min_value=1, max_value=30)

    class Meta:
        model = Reservation
        fields = ["customer_name", "phone", "guests_count", "reservation_date",
                  "reservation_time", "table_number", "notes"]

    def clean(self):
        data = super().clean()
        day, hour = data.get("reservation_date"), data.get("reservation_time")
        if day and hour and datetime.combine(day, hour) <= timezone.localtime().replace(tzinfo=None):
            raise forms.ValidationError("زمان رزرو باید در آینده باشد.")
        return data


class OrderCreateForm(forms.ModelForm):
    def clean_phone(self):
        return self.cleaned_data["phone"].strip()
    class Meta:
        model = Order
        fields = ["first_name", "last_name", "phone", "address"]
        widgets = {
            "first_name": forms.TextInput(attrs={"class": "form-control", "placeholder": "نام خود را وارد کنید"}),
            "last_name": forms.TextInput(attrs={"class": "form-control", "placeholder": "نام خانوادگی (اختیاری)"}),
            "phone": forms.TextInput(attrs={"class": "form-control", "placeholder": "مثال: 09123456789"}),
            "address": forms.Textarea(attrs={"class": "form-control", "rows": 2, "placeholder": "توضیحات سفارش (اختیاری: مثلاً بدون شکر، آب ولرم و...)"}),
        }
        labels = {
            "first_name": "نام",
            "last_name": "نام خانوادگی",
            "phone": "شماره تماس",
            "address": "توضیحات سفارش",
        }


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
