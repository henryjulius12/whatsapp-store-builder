from decimal import Decimal
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from .forms import (
    CategoryForm,
    CheckoutForm,
    ProductForm,
    SellerRegistrationForm,
    StoreForm,
)
from .models import Category, Order, OrderItem, Product, Store


# =========================================================
# CART HELPERS
# =========================================================

def get_cart_data(request):
    return request.session.get("cart", {})


def save_cart(request, cart):
    request.session["cart"] = cart
    request.session.modified = True


def get_cart_items(request):
    cart = get_cart_data(request)

    if not cart:
        return [], Decimal("0.00")

    product_ids = []

    for product_id in cart.keys():
        try:
            product_ids.append(int(product_id))
        except (TypeError, ValueError):
            continue

    products = (
        Product.objects
        .filter(
            id__in=product_ids,
            is_available=True,
        )
        .select_related("store", "category")
    )

    product_map = {
        str(product.id): product
        for product in products
    }

    items = []
    total = Decimal("0.00")
    cleaned_cart = {}

    for product_id, quantity in cart.items():

        product = product_map.get(str(product_id))

        if not product:
            continue

        try:
            quantity = int(quantity)
        except (TypeError, ValueError):
            continue

        if quantity < 1:
            continue

        if product.stock <= 0:
            continue

        if quantity > product.stock:
            quantity = product.stock

        cleaned_cart[str(product.id)] = quantity

        subtotal = product.price * quantity

        total += subtotal

        items.append(
            {
                "product": product,
                "quantity": quantity,
                "subtotal": subtotal,
            }
        )

    if cleaned_cart != cart:
        save_cart(request, cleaned_cart)

    return items, total


# =========================================================
# SELLER DASHBOARD
# =========================================================

@login_required
def home(request):

    store = Store.objects.filter(
        owner=request.user
    ).first()

    if not store:

        return render(
            request,
            "store/home.html",
            {
                "store": None,
                "cart_count": 0,
                "product_count": 0,
                "category_count": 0,
                "order_count": 0,
                "recent_orders": [],
            },
        )

    product_count = Product.objects.filter(
        store=store
    ).count()

    category_count = Category.objects.filter(
        store=store
    ).count()

    order_count = Order.objects.filter(
        store=store
    ).count()

    recent_orders = (
        Order.objects
        .filter(store=store)
        .order_by("-created_at")[:5]
    )

    cart_items, cart_total = get_cart_items(request)

    cart_count = sum(
        item["quantity"]
        for item in cart_items
    )

    return render(
        request,
        "store/home.html",
        {
            "store": store,
            "cart_count": cart_count,
            "cart_total": cart_total,
            "product_count": product_count,
            "category_count": category_count,
            "order_count": order_count,
            "recent_orders": recent_orders,
        },
    )


# =========================================================
# REGISTRATION
# =========================================================

def register(request):

    if request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":

        form = SellerRegistrationForm(
            request.POST
        )

        if form.is_valid():

            user = form.save()

            login(
                request,
                user,
            )

            messages.success(
                request,
                "Your seller account has been created successfully.",
            )

            return redirect("create_store")

    else:

        form = SellerRegistrationForm()

    return render(
        request,
        "store/register.html",
        {
            "form": form,
        },
    )


# =========================================================
# LOGIN
# =========================================================

def login_view(request):

    if request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":

        form = AuthenticationForm(
            request,
            data=request.POST,
        )

        if form.is_valid():

            username = form.cleaned_data.get(
                "username"
            )

            password = form.cleaned_data.get(
                "password"
            )

            user = authenticate(
                username=username,
                password=password,
            )

            if user is not None:

                login(
                    request,
                    user,
                )

                next_url = request.GET.get(
                    "next"
                )

                if next_url:
                    return redirect(next_url)

                return redirect("home")

    else:

        form = AuthenticationForm()

    return render(
        request,
        "store/login.html",
        {
            "form": form,
        },
    )


# =========================================================
# LOGOUT
# =========================================================

@login_required
def logout_view(request):

    logout(request)

    messages.success(
        request,
        "You have been logged out.",
    )

    return redirect("login")


# =========================================================
# CREATE STORE
# =========================================================

@login_required
def create_store(request):

    existing_store = Store.objects.filter(
        owner=request.user
    ).first()

    if existing_store:
        return redirect("home")

    if request.method == "POST":

        form = StoreForm(
            request.POST,
            request.FILES,
        )

        if form.is_valid():

            store = form.save(
                commit=False
            )

            store.owner = request.user

            store.save()

            messages.success(
                request,
                "Your store is ready.",
            )

            return redirect("home")

    else:

        form = StoreForm()

    return render(
        request,
        "store/create_store.html",
        {
            "form": form,
        },
    )


# =========================================================
# EDIT STORE
# =========================================================

@login_required
def edit_store(request):

    store = get_object_or_404(
        Store,
        owner=request.user,
    )

    if request.method == "POST":

        form = StoreForm(
            request.POST,
            request.FILES,
            instance=store,
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "Store settings updated successfully.",
            )

            return redirect("home")

    else:

        form = StoreForm(
            instance=store
        )

    return render(
        request,
        "store/edit_store.html",
        {
            "form": form,
            "store": store,
        },
    )


# =========================================================
# ADD PRODUCT
# =========================================================

@login_required
def add_product(request):

    store = get_object_or_404(
        Store,
        owner=request.user,
    )

    if request.method == "POST":

        form = ProductForm(
            request.POST,
            request.FILES,
            store=store,
        )

        if form.is_valid():

            product = form.save(
                commit=False
            )

            product.store = store

            product.save()

            messages.success(
                request,
                f"{product.name} was added successfully.",
            )

            return redirect("products")

    else:

        form = ProductForm(
            store=store
        )

    return render(
        request,
        "store/add_product.html",
        {
            "form": form,
            "store": store,
        },
    )


# =========================================================
# PRODUCTS
# =========================================================

@login_required
def products(request):

    store = get_object_or_404(
        Store,
        owner=request.user,
    )

    all_products = (
        Product.objects
        .filter(store=store)
        .select_related("category")
        .order_by("-created_at")
    )

    products_queryset = all_products

    query = request.GET.get(
        "q",
        "",
    ).strip()

    if query:

        products_queryset = products_queryset.filter(
            Q(name__icontains=query)
            | Q(description__icontains=query)
        )

    category_id = request.GET.get(
        "category",
        "",
    ).strip()

    if category_id:

        try:

            products_queryset = products_queryset.filter(
                category_id=int(category_id)
            )

        except (TypeError, ValueError):

            category_id = ""

    total_count = all_products.count()

    available_count = all_products.filter(
        is_available=True,
        stock__gt=0,
    ).count()

    low_stock_count = all_products.filter(
        stock__gt=0,
        stock__lte=5,
    ).count()

    out_of_stock_count = all_products.filter(
        stock=0,
    ).count()

    unavailable_count = all_products.filter(
        is_available=False,
    ).count()

    categories = store.categories.order_by(
        "name"
    )

    return render(
        request,
        "store/products.html",
        {
            "store": store,
            "products": products_queryset,
            "categories": categories,
            "total_count": total_count,
            "available_count": available_count,
            "low_stock_count": low_stock_count,
            "out_of_stock_count": out_of_stock_count,
            "unavailable_count": unavailable_count,
        },
    )


# =========================================================
# EDIT PRODUCT
# =========================================================

@login_required
def edit_product(
    request,
    product_id,
):

    store = get_object_or_404(
        Store,
        owner=request.user,
    )

    product = get_object_or_404(
        Product,
        id=product_id,
        store=store,
    )

    if request.method == "POST":

        form = ProductForm(
            request.POST,
            request.FILES,
            instance=product,
            store=store,
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                f"{product.name} was updated successfully.",
            )

            return redirect("products")

    else:

        form = ProductForm(
            instance=product,
            store=store,
        )

    return render(
        request,
        "store/edit_product.html",
        {
            "form": form,
            "product": product,
            "store": store,
        },
    )


# =========================================================
# DELETE PRODUCT
# =========================================================

@login_required
def delete_product(
    request,
    product_id,
):

    store = get_object_or_404(
        Store,
        owner=request.user,
    )

    product = get_object_or_404(
        Product,
        id=product_id,
        store=store,
    )

    if request.method == "POST":

        product_name = product.name

        product.delete()

        messages.success(
            request,
            f"{product_name} was deleted successfully.",
        )

    return redirect("products")


# =========================================================
# CATEGORIES
# =========================================================

@login_required
def categories(request):

    store = get_object_or_404(
        Store,
        owner=request.user,
    )

    categories_list = store.categories.order_by(
        "name"
    )

    return render(
        request,
        "store/categories.html",
        {
            "store": store,
            "categories": categories_list,
        },
    )


# =========================================================
# ADD CATEGORY
# =========================================================

@login_required
def add_category(request):

    store = get_object_or_404(
        Store,
        owner=request.user,
    )

    if request.method == "POST":

        form = CategoryForm(
            request.POST
        )

        if form.is_valid():

            category = form.save(
                commit=False
            )

            category.store = store

            category.save()

            messages.success(
                request,
                f"{category.name} was added successfully.",
            )

            return redirect("categories")

    else:

        form = CategoryForm()

    return render(
        request,
        "store/add_category.html",
        {
            "form": form,
            "store": store,
        },
    )


# =========================================================
# DELETE CATEGORY
# =========================================================

@login_required
def delete_category(
    request,
    category_id,
):

    store = get_object_or_404(
        Store,
        owner=request.user,
    )

    category = get_object_or_404(
        Category,
        id=category_id,
        store=store,
    )

    if request.method == "POST":

        category_name = category.name

        category.delete()

        messages.success(
            request,
            f"{category_name} was deleted successfully.",
        )

    return redirect("categories")


# =========================================================
# PUBLIC STORE
# =========================================================

def public_store(
    request,
    slug,
):

    store = get_object_or_404(
        Store,
        slug=slug,
    )

    products_queryset = (
        Product.objects
        .filter(
            store=store,
            is_available=True,
            stock__gt=0,
        )
        .select_related("category")
        .order_by("-created_at")
    )

    query = request.GET.get(
        "q",
        "",
    ).strip()

    if query:

        products_queryset = products_queryset.filter(
            Q(name__icontains=query)
            | Q(description__icontains=query)
        )

    category_id = request.GET.get(
        "category",
        "",
    ).strip()

    if category_id:

        try:

            products_queryset = products_queryset.filter(
                category_id=int(category_id)
            )

        except (TypeError, ValueError):

            category_id = ""

    categories_list = store.categories.order_by(
        "name"
    )

    cart_items, cart_total = get_cart_items(
        request
    )

    cart_count = sum(
        item["quantity"]
        for item in cart_items
    )

    store_url = request.build_absolute_uri(
        f"/store/{store.slug}/"
    )

    share_text = (
        f"Check out {store.name} on "
        f"WhatsApp Store Builder:\n"
        f"{store_url}"
    )

    whatsapp_share_url = (
        "https://wa.me/?"
        + urlencode(
            {
                "text": share_text,
            }
        )
    )

    return render(
        request,
        "store/public_store.html",
        {
            "store": store,
            "products": products_queryset,
            "categories": categories_list,
            "cart_count": cart_count,
            "cart_total": cart_total,
            "store_url": store_url,
            "whatsapp_share_url": whatsapp_share_url,
        },
    )


# =========================================================
# PRODUCT DETAIL
# =========================================================

def product_detail(
    request,
    slug,
    product_id,
):

    store = get_object_or_404(
        Store,
        slug=slug,
    )

    product = get_object_or_404(
        Product,
        id=product_id,
        store=store,
    )

    related_products = (
        Product.objects
        .filter(
            store=store,
            is_available=True,
            stock__gt=0,
        )
        .exclude(
            id=product.id
        )
        .select_related("category")
        .order_by("-created_at")[:4]
    )

    cart_items, cart_total = get_cart_items(
        request
    )

    cart_count = sum(
        item["quantity"]
        for item in cart_items
    )

    return render(
        request,
        "store/product_detail.html",
        {
            "store": store,
            "product": product,
            "related_products": related_products,
            "cart_count": cart_count,
            "cart_total": cart_total,
        },
    )


# =========================================================
# ADD TO CART
# =========================================================

def add_to_cart(
    request,
    product_id,
):

    product = get_object_or_404(
        Product,
        id=product_id,
    )

    if not product.is_available:

        messages.error(
            request,
            "This product is currently unavailable.",
        )

        return redirect(
            request.META.get(
                "HTTP_REFERER",
                "/",
            )
        )

    if product.stock <= 0:

        messages.error(
            request,
            "This product is out of stock.",
        )

        return redirect(
            request.META.get(
                "HTTP_REFERER",
                "/",
            )
        )

    cart = get_cart_data(request)

    product_key = str(
        product.id
    )

    try:

        current_quantity = int(
            cart.get(
                product_key,
                0,
            )
        )

    except (TypeError, ValueError):

        current_quantity = 0

    if current_quantity < product.stock:

        cart[product_key] = (
            current_quantity + 1
        )

        save_cart(
            request,
            cart,
        )

        messages.success(
            request,
            f"{product.name} added to your cart.",
        )

    else:

        messages.warning(
            request,
            "You have reached the available stock limit.",
        )

    return redirect(
        request.META.get(
            "HTTP_REFERER",
            "/",
        )
    )


# =========================================================
# UPDATE CART
# =========================================================

def update_cart(
    request,
    product_id,
):

    if request.method != "POST":
        return redirect("cart")

    product = get_object_or_404(
        Product,
        id=product_id,
    )

    cart = get_cart_data(request)

    product_key = str(
        product.id
    )

    try:

        quantity = int(
            request.POST.get(
                "quantity",
                1,
            )
        )

    except (TypeError, ValueError):

        quantity = 1

    if quantity <= 0:

        cart.pop(
            product_key,
            None,
        )

    elif product.stock > 0:

        cart[product_key] = min(
            quantity,
            product.stock,
        )

    else:

        cart.pop(
            product_key,
            None,
        )

    save_cart(
        request,
        cart,
    )

    return redirect("cart")


# =========================================================
# REMOVE FROM CART
# =========================================================

def remove_from_cart(
    request,
    product_id,
):

    cart = get_cart_data(request)

    cart.pop(
        str(product_id),
        None,
    )

    save_cart(
        request,
        cart,
    )

    return redirect("cart")


# =========================================================
# CLEAR CART
# =========================================================

def clear_cart(request):

    save_cart(
        request,
        {},
    )

    messages.success(
        request,
        "Your cart has been cleared.",
    )

    return redirect("cart")


# =========================================================
# CART
# =========================================================

def cart(request):

    items, total = get_cart_items(
        request
    )

    cart_count = sum(
        item["quantity"]
        for item in items
    )

    return render(
        request,
        "store/cart.html",
        {
            "items": items,
            "total": total,
            "cart_count": cart_count,
        },
    )


# =========================================================
# CHECKOUT
# =========================================================

def checkout(request):

    items, total = get_cart_items(
        request
    )

    if not items:

        messages.warning(
            request,
            "Your cart is empty.",
        )

        return redirect("cart")

    store = items[0]["product"].store

    for item in items:

        if item["product"].store_id != store.id:

            messages.error(
                request,
                "Your cart contains products from different stores.",
            )

            return redirect("cart")

    if request.method == "POST":

        form = CheckoutForm(
            request.POST
        )

        if form.is_valid():

            for item in items:

                product = item["product"]

                if (
                    not product.is_available
                    or product.stock < item["quantity"]
                ):

                    messages.error(
                        request,
                        f"{product.name} does not have enough stock.",
                    )

                    return redirect("cart")

            order = form.save(
                commit=False
            )

            order.store = store
            order.total = total

            order.save()

            for item in items:

                product = item["product"]

                quantity = item["quantity"]

                OrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=quantity,
                    price=product.price,
                )

                product.stock -= quantity

                if product.stock == 0:
                    product.is_available = False

                product.save(
                    update_fields=[
                        "stock",
                        "is_available",
                    ]
                )

            message_lines = [
                f"Hello {store.name},",
                "",
                f"I would like to place order #{order.id}.",
                "",
            ]

            for item in items:

                product = item["product"]

                quantity = item["quantity"]

                subtotal = item["subtotal"]

                message_lines.append(
                    f"{product.name} x {quantity} "
                    f"= UGX {subtotal:,.0f}"
                )

            message_lines.extend(
                [
                    "",
                    f"Total: UGX {total:,.0f}",
                    "",
                    f"Customer: {order.customer_name}",
                    f"Phone: {order.customer_phone}",
                    f"Delivery location: {order.delivery_location}",
                ]
            )

            if order.note:

                message_lines.extend(
                    [
                        "",
                        f"Note: {order.note}",
                    ]
                )

            message_lines.extend(
                [
                    "",
                    "Thank you.",
                ]
            )

            whatsapp_message = "\n".join(
                message_lines
            )

            whatsapp_number = "".join(
                character
                for character in store.whatsapp_number
                if character.isdigit()
            )

            if whatsapp_number.startswith("0"):

                whatsapp_number = (
                    "256"
                    + whatsapp_number[1:]
                )

            whatsapp_url = (
                f"https://wa.me/{whatsapp_number}?"
                + urlencode(
                    {
                        "text": whatsapp_message,
                    }
                )
            )

            save_cart(
                request,
                {},
            )

            messages.success(
                request,
                f"Order #{order.id} created successfully.",
            )

            return redirect(
                whatsapp_url
            )

    else:

        form = CheckoutForm()

    return render(
        request,
        "store/checkout.html",
        {
            "form": form,
            "items": items,
            "total": total,
            "store": store,
        },
    )


# =========================================================
# SELLER ORDERS
# =========================================================

@login_required
def orders(request):

    store = get_object_or_404(
        Store,
        owner=request.user,
    )

    orders_queryset = (
        Order.objects
        .filter(store=store)
        .prefetch_related("items__product")
        .order_by("-created_at")
    )

    total_orders = orders_queryset.count()

    new_orders = orders_queryset.filter(
        status="new"
    ).count()

    processing_orders = orders_queryset.filter(
        status="processing"
    ).count()

    completed_orders = orders_queryset.filter(
        status="completed"
    ).count()

    confirmed_orders = orders_queryset.filter(
        status="confirmed"
    ).count()

    cancelled_orders = orders_queryset.filter(
        status="cancelled"
    ).count()

    pending_orders = orders_queryset.exclude(
        status__in=[
            "completed",
            "cancelled",
        ]
    ).count()

    return render(
        request,
        "store/orders.html",
        {
            "store": store,
            "orders": orders_queryset,
            "total_orders": total_orders,
            "new_orders": new_orders,
            "processing_orders": processing_orders,
            "completed_orders": completed_orders,
            "confirmed_orders": confirmed_orders,
            "cancelled_orders": cancelled_orders,
            "pending_orders": pending_orders,
        },
    )


# =========================================================
# UPDATE ORDER STATUS
# =========================================================

@login_required
def update_order_status(
    request,
    order_id,
):

    store = get_object_or_404(
        Store,
        owner=request.user,
    )

    order = get_object_or_404(
        Order,
        id=order_id,
        store=store,
    )

    if request.method == "POST":

        new_status = request.POST.get(
            "status",
            "",
        ).strip()

        valid_statuses = {
            choice[0]
            for choice in Order.STATUS_CHOICES
        }

        if new_status in valid_statuses:

            order.status = new_status

            order.save(
                update_fields=[
                    "status",
                ]
            )

            messages.success(
                request,
                f"Order #{order.id} updated to {order.get_status_display()}.",
            )

        else:

            messages.error(
                request,
                "Invalid order status.",
            )

    return redirect("orders")


# =========================================================
# ANALYTICS
# =========================================================

@login_required
def analytics(request):

    store = get_object_or_404(
        Store,
        owner=request.user,
    )

    orders_queryset = (
        Order.objects
        .filter(store=store)
        .prefetch_related("items__product")
        .order_by("-created_at")
    )

    completed_order_queryset = orders_queryset.filter(
        status="completed"
    )

    total_orders = orders_queryset.count()

    new_orders = orders_queryset.filter(
        status="new"
    ).count()

    completed_count = completed_order_queryset.count()

    cancelled_count = orders_queryset.filter(
        status="cancelled"
    ).count()

    total_sales = sum(
        order.total
        for order in completed_order_queryset
    )

    pending_sales = sum(
        order.total
        for order in orders_queryset.exclude(
            status__in=[
                "completed",
                "cancelled",
            ]
        )
    )

    product_data = {}

    for order in completed_order_queryset:

        for item in order.items.all():

            product_id = item.product_id

            if product_id not in product_data:

                product_data[product_id] = {
                    "name": item.product.name,
                    "quantity": 0,
                    "revenue": Decimal("0.00"),
                }

            product_data[product_id][
                "quantity"
            ] += item.quantity

            product_data[product_id][
                "revenue"
            ] += (
                item.price
                * item.quantity
            )

    best_sellers = sorted(
        product_data.values(),
        key=lambda item: item["quantity"],
        reverse=True,
    )[:10]

    recent_orders = orders_queryset[:10]

    return render(
        request,
        "store/analytics.html",
        {
            "store": store,
            "total_orders": total_orders,
            "new_orders": new_orders,
            "completed_count": completed_count,
            "cancelled_count": cancelled_count,
            "total_sales": total_sales,
            "pending_sales": pending_sales,
            "best_sellers": best_sellers,
            "recent_orders": recent_orders,
        },
    )
