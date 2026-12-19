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
from django import forms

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
