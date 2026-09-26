from urllib.parse import urlencode

from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render

from .forms import (
    SellerRegistrationForm,
    StoreForm,
    ProductForm,
    CheckoutForm,
    CategoryForm,
)
from .models import Store, Product, Order, Category


# ==================================================
# CART HELPERS
# ==================================================

def get_cart_data(request):
    return request.session.get("cart", {})


def get_cart_items(request):
    cart_data = get_cart_data(request)

    if not cart_data:
        return [], 0

    products = Product.objects.filter(
        id__in=cart_data.keys(),
        is_available=True,
    ).select_related(
        "store",
        "category",
    )

    cart_items = []
    total = 0

    for product in products:
        quantity = cart_data.get(
            str(product.id),
            0,
        )

        if quantity < 1:
            continue

        if product.stock <= 0:
            continue

        quantity = min(
            quantity,
            product.stock,
        )

        subtotal = product.price * quantity

        cart_items.append(
            {
                "product": product,
                "quantity": quantity,
                "subtotal": subtotal,
            }
        )

        total += subtotal

    return cart_items, total


# ==================================================
# HOME / SELLER DASHBOARD
# ==================================================

def home(request):
    store = getattr(
        request.user,
        "store",
        None,
    )

    cart_data = get_cart_data(request)

    cart_count = sum(
        cart_data.values()
    )

    dashboard = {
        "total_orders": 0,
        "new_orders": 0,
        "pending_orders": 0,
        "completed_orders": 0,
        "products_count": 0,
        "total_sales": 0,
        "store_url": "",
        "recent_orders": [],
    }

    if store:
        all_orders = store.orders.all()

        dashboard["total_orders"] = all_orders.count()

        dashboard["new_orders"] = all_orders.filter(
            status="new"
        ).count()

        dashboard["pending_orders"] = all_orders.filter(
            status__in=[
                "new",
                "confirmed",
                "processing",
            ]
        ).count()

        dashboard["completed_orders"] = all_orders.filter(
            status="completed"
        ).count()

        dashboard["products_count"] = (
            store.products.count()
        )

        sales = all_orders.filter(
            status="completed"
        ).aggregate(
            total=Sum("total")
        )["total"]

        dashboard["total_sales"] = sales or 0

        dashboard["recent_orders"] = (
            all_orders
            .prefetch_related(
                "items__product"
            )
            .order_by("-created_at")[:5]
        )

        dashboard["store_url"] = (
            request.build_absolute_uri(
                f"/store/{store.slug}/"
            )
        )

    return render(
        request,
        "store/home.html",
        {
            "store": store,
            "cart_count": cart_count,
            "dashboard": dashboard,
        },
    )


# ==================================================
# AUTHENTICATION
# ==================================================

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

            return redirect(
                "create_store"
            )

    else:
        form = SellerRegistrationForm()

    return render(
        request,
        "store/register.html",
        {
            "form": form,
        },
    )


def login_view(request):
    if request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":
        form = AuthenticationForm(
            request,
            data=request.POST,
        )

        if form.is_valid():
            login(
                request,
                form.get_user(),
            )

            return redirect(
                "home"
            )

    else:
        form = AuthenticationForm()

    return render(
        request,
        "store/login.html",
        {
            "form": form,
        },
    )


def logout_view(request):
    if request.method == "POST":
        logout(request)

    return redirect("home")


# ==================================================
# STORE
# ==================================================

@login_required
def create_store(request):
    if hasattr(
        request.user,
        "store",
    ):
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

            return redirect(
                "home"
            )

    else:
        form = StoreForm()

    return render(
        request,
        "store/create_store.html",
        {
            "form": form,
        },
    )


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

            return redirect(
                "home"
            )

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


# ==================================================
# PRODUCTS
# ==================================================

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

            return redirect(
                "products"
            )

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


@login_required
def products(request):
    store = get_object_or_404(
        Store,
        owner=request.user,
    )

    product_list = (
        store.products
        .select_related(
            "category"
        )
        .order_by("-created_at")
    )

    return render(
        request,
        "store/products.html",
        {
            "store": store,
            "products": product_list,
        },
    )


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

            return redirect(
                "products"
            )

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
        product.delete()

    return redirect(
        "products"
    )


# ==================================================
# CATEGORIES
# ==================================================

@login_required
def categories(request):
    store = get_object_or_404(
        Store,
        owner=request.user,
    )

    category_list = (
        store.categories
        .order_by("name")
    )

    return render(
        request,
        "store/categories.html",
        {
            "store": store,
            "categories": category_list,
        },
    )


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

            return redirect(
                "categories"
            )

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
        category.delete()

    return redirect(
        "categories"
    )


# ==================================================
# PUBLIC STORE
# ==================================================

def public_store(
    request,
    slug,
):
    store = get_object_or_404(
        Store,
        slug=slug,
    )

    products = (
        store.products
        .filter(
            is_available=True,
            stock__gt=0,
        )
        .select_related("category")
        .order_by("-created_at")
    )

    categories_list = (
        store.categories
        .order_by("name")
    )

    search_query = request.GET.get(
        "q",
        ""
    ).strip()

    selected_category = request.GET.get(
        "category",
        ""
    ).strip()

    if search_query:
        products = products.filter(
            Q(name__icontains=search_query)
            | Q(
                description__icontains=search_query
            )
        )

    if selected_category:
        try:
            category_id = int(
                selected_category
            )

            products = products.filter(
                category_id=category_id
            )

        except ValueError:
            selected_category = ""

    cart_data = get_cart_data(request)

    cart_count = sum(
        cart_data.values()
    )

    store_url = request.build_absolute_uri()

    share_message = (
        f"Check out {store.name}: "
        f"{store_url}"
    )

    whatsapp_share_url = (
        "https://wa.me/?"
        + urlencode(
            {
                "text": share_message,
            }
        )
    )

    return render(
        request,
        "store/public_store.html",
        {
            "store": store,
            "products": products,
            "categories": categories_list,
            "cart_count": cart_count,
            "store_url": store_url,
            "whatsapp_share_url": (
                whatsapp_share_url
            ),
            "search_query": search_query,
            "selected_category": (
                selected_category
            ),
        },
    )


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
        is_available=True,
        stock__gt=0,
    )

    related_products = (
        store.products
        .filter(
            is_available=True,
            stock__gt=0,
        )
        .exclude(
            id=product.id
        )
        .select_related("category")
        .order_by("-created_at")[:4]
    )

    cart_data = get_cart_data(request)

    cart_count = sum(
        cart_data.values()
    )

    return render(
        request,
        "store/product_detail.html",
        {
            "store": store,
            "product": product,
            "related_products": (
                related_products
            ),
            "cart_count": cart_count,
        },
    )


# ==================================================
# CART
# ==================================================

def add_to_cart(
    request,
    product_id,
):
    product = get_object_or_404(
        Product,
        id=product_id,
        is_available=True,
    )

    cart_data = get_cart_data(
        request
    )

    product_id_str = str(
        product.id
    )

    current_quantity = cart_data.get(
        product_id_str,
        0,
    )

    if product.stock > 0:
        new_quantity = min(
            current_quantity + 1,
            product.stock,
        )

        cart_data[
            product_id_str
        ] = new_quantity

        request.session["cart"] = (
            cart_data
        )

        request.session.modified = True

    return redirect(
        "cart"
    )


def update_cart(
    request,
    product_id,
):
    product = get_object_or_404(
        Product,
        id=product_id,
        is_available=True,
    )

    cart_data = get_cart_data(
        request
    )

    product_id_str = str(
        product.id
    )

    if request.method == "POST":

        try:
            quantity = int(
                request.POST.get(
                    "quantity",
                    1,
                )
            )

        except (
            TypeError,
            ValueError,
        ):
            quantity = 1

        if quantity <= 0:
            cart_data.pop(
                product_id_str,
                None,
            )

        elif product.stock > 0:
            cart_data[
                product_id_str
            ] = min(
                quantity,
                product.stock,
            )

        else:
            cart_data.pop(
                product_id_str,
                None,
            )

        request.session["cart"] = (
            cart_data
        )

        request.session.modified = True

    return redirect(
        "cart"
    )


def remove_from_cart(
    request,
    product_id,
):
    cart_data = get_cart_data(
        request
    )

    cart_data.pop(
        str(product_id),
        None,
    )

    request.session["cart"] = (
        cart_data
    )

    request.session.modified = True

    return redirect(
        "cart"
    )


def clear_cart(request):
    if request.method == "POST":
        request.session["cart"] = {}

        request.session.modified = True

    return redirect(
        "cart"
    )


def cart(request):
    cart_items, total = get_cart_items(
        request
    )

    valid_ids = {
        str(item["product"].id)
        for item in cart_items
    }

    cart_data = get_cart_data(
        request
    )

    cleaned_cart = {
        product_id: quantity
        for product_id, quantity
        in cart_data.items()
        if product_id in valid_ids
    }

    if cleaned_cart != cart_data:
        request.session["cart"] = (
            cleaned_cart
        )

        request.session.modified = True

    cart_count = sum(
        item["quantity"]
        for item in cart_items
    )

    return render(
        request,
        "store/cart.html",
        {
            "cart_items": cart_items,
            "total": total,
            "cart_count": cart_count,
        },
    )


# ==================================================
# CHECKOUT
# ==================================================

def checkout(request):
    cart_items, total = get_cart_items(
        request
    )

    if not cart_items:
        return redirect(
            "cart"
        )

    store_ids = {
        item["product"].store_id
        for item in cart_items
    }

    if len(store_ids) != 1:
        return render(
            request,
            "store/checkout_error.html",
        )

    store = cart_items[
        0
    ]["product"].store

    if request.method == "POST":
        form = CheckoutForm(
            request.POST
        )

        if form.is_valid():
            order = form.save(
                commit=False
            )

            order.store = store
            order.total = total

            order.save()

            for item in cart_items:
                order.items.create(
                    product=item["product"],
                    quantity=item["quantity"],
                    price=item["product"].price,
                )

            message_lines = [
                f"Hello {store.name},",
                "",
                "I would like to place an order:",
                "",
            ]

            for item in cart_items:
                message_lines.append(
                    f"{item['product'].name} x "
                    f"{item['quantity']} - "
                    f"UGX {item['subtotal']}"
                )

            message_lines.extend(
                [
                    "",
                    f"Total: UGX {total}",
                    "",
                    (
                        f"Customer: "
                        f"{order.customer_name}"
                    ),
                    (
                        f"Phone: "
                        f"{order.customer_phone}"
                    ),
                    (
                        f"Location: "
                        f"{order.delivery_location}"
                    ),
                ]
            )

            if order.note:
                message_lines.extend(
                    [
                        "",
                        f"Note: {order.note}",
                    ]
                )

            message = "\n".join(
                message_lines
            )

            whatsapp_number = (
                store.whatsapp_number
                .replace("+", "")
                .replace(" ", "")
                .replace("-", "")
            )

            whatsapp_url = (
                f"https://wa.me/"
                f"{whatsapp_number}?"
                + urlencode(
                    {
                        "text": message,
                    }
                )
            )

            request.session["cart"] = {}
            request.session.modified = True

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
            "cart_items": cart_items,
            "total": total,
            "store": store,
        },
    )


# ==================================================
# SELLER ORDERS
# ==================================================

@login_required
def orders(request):
    store = get_object_or_404(
        Store,
        owner=request.user,
    )

    order_list = (
        store.orders
        .prefetch_related(
            "items__product"
        )
        .order_by("-created_at")
    )

    new_count = order_list.filter(
        status="new"
    ).count()

    pending_count = order_list.filter(
        status__in=[
            "new",
            "confirmed",
            "processing",
        ]
    ).count()

    completed_count = order_list.filter(
        status="completed"
    ).count()

    return render(
        request,
        "store/orders.html",
        {
            "store": store,
            "orders": order_list,
            "new_count": new_count,
            "pending_count": pending_count,
            "completed_count": completed_count,
        },
    )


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
            "status"
        )

        valid_statuses = dict(
            Order.STATUS_CHOICES
        )

        if new_status in valid_statuses:
            order.status = new_status

            order.save(
                update_fields=[
                    "status"
                ]
            )

    return redirect(
        "orders"
    )
