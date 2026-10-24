from django.urls import path

from . import views

from .analytics import analytics

urlpatterns = [
path("analytics/", analytics, name="analytics"),
    # Home
    path(
        "",
        views.home,
        name="home",
    ),

    # Authentication
    path(
        "register/",
        views.register,
        name="register",
    ),

    path(
        "login/",
        views.login_view,
        name="login",
    ),

    path(
        "logout/",
        views.logout_view,
        name="logout",
    ),

    # Store
    path(
        "create-store/preview/",
        views.create_store_preview,
        name="create_store_preview",
    ),

    path(
        "create-store/",
        views.create_store,
        name="create_store",
    ),

    path(
        "store-settings/",
        views.edit_store,
        name="edit_store",
    ),

    # Products
    path(
        "add-product/",
        views.add_product,
        name="add_product",
    ),

    path(
        "products/",
        views.products,
        name="products",
    ),

    path(
        "products/<int:product_id>/edit/",
        views.edit_product,
        name="edit_product",
    ),

    path(
        "products/<int:product_id>/delete/",
        views.delete_product,
        name="delete_product",
    ),

    # Categories
    path(
        "categories/",
        views.categories,
        name="categories",
    ),

    path(
        "categories/add/",
        views.add_category,
        name="add_category",
    ),

    path(
        "categories/<int:category_id>/delete/",
        views.delete_category,
        name="delete_category",
    ),

    # Cart
    path(
        "cart/",
        views.cart,
        name="cart",
    ),

    path(
        "cart/add/<int:product_id>/",
        views.add_to_cart,
        name="add_to_cart",
    ),

    path(
        "cart/update/<int:product_id>/",
        views.update_cart,
        name="update_cart",
    ),

    path(
        "cart/remove/<int:product_id>/",
        views.remove_from_cart,
        name="remove_from_cart",
    ),

    path(
        "cart/clear/",
        views.clear_cart,
        name="clear_cart",
    ),

    # Checkout
    path(
        "checkout/",
        views.checkout,
        name="checkout",
    ),

    # Seller orders
    path(
        "orders/",
        views.orders,
        name="orders",
    ),

    path(
        "orders/<int:order_id>/status/",
        views.update_order_status,
        name="update_order_status",
    ),

    # Public store
    path(
        "store/<slug:slug>/",
        views.public_store,
        name="public_store",
    ),

    # Product details
    path(
        "store/<slug:slug>/product/<int:product_id>/",
        views.product_detail,
        name="product_detail",
    ),
]
