from django import forms
from .models import Order


class OrderCreateForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ["first_name", "last_name", "phone", "address"]
        widgets = {
            "first_name": forms.TextInput(attrs={"class": "form-control", "placeholder": "نام خود را وارد کنید"}),
            "last_name": forms.TextInput(attrs={"class": "form-control", "placeholder": "نام خانوادگی خود را وارد کنید"}),
            "phone": forms.TextInput(attrs={"class": "form-control", "placeholder": "مثال: 09123456789"}),
            "address": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "آدرس کامل برای تحویل سفارش"}),
        }
