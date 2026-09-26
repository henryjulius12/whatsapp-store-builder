from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Store, Product, Order, Category


class SellerRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = (
            "username",
            "email",
            "password1",
            "password2",
        )


class StoreForm(forms.ModelForm):
    class Meta:
        model = Store
        fields = (
            "name",
            "slug",
            "description",
            "whatsapp_number",
            "location",
            "logo",
            "cover_image",
        )

        widgets = {
            "description": forms.Textarea(
                attrs={"rows": 4}
            ),
        }


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = (
            "name",
            "category",
            "description",
            "price",
            "image",
            "stock",
            "is_available",
        )

        widgets = {
            "description": forms.Textarea(
                attrs={"rows": 4}
            ),
        }

    def __init__(self, *args, store=None, **kwargs):
        super().__init__(*args, **kwargs)

        if store is not None:
            self.fields["category"].queryset = (
                store.categories.all()
            )
        else:
            self.fields["category"].queryset = (
                Category.objects.none()
            )


class CheckoutForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = (
            "customer_name",
            "customer_phone",
            "delivery_location",
            "note",
        )

        widgets = {
            "note": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Optional message",
                }
            ),
        }


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ("name",)
