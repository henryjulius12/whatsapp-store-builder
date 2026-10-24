from decimal import Decimal
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q, Sum
from django.contrib.auth.models import User
from django.http import HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, redirect, render

from .forms import (
    CategoryForm,
    CheckoutForm,
    ProductForm,
    SellerRegistrationForm,
    StoreForm,
)
from .models import Category, Order, OrderItem, Product, Store


# ============================================================
# CART HELPERS
# ============================================================

def get_cart_data(request):
    cart = request.session.get("cart", {})

    if not isinstance(cart, dict):
        cart = {}
        request.session["cart"] = cart
        request.session.modified = True

    clean_cart = {}

    for product_id, quantity in cart.items():
        try:
            product_id = str(product_id)
            quantity = int(quantity)

            if quantity > 0:
                clean_cart[product_id] = quantity
        except (ValueError, TypeError):
            continue

    if clean_cart != cart:
        request.session["cart"] = clean_cart
        request.session.modified = True

    return clean_cart


def save_cart(request, cart):
    request.session["cart"] = {
        str(product_id): int(quantity)
        for product_id, quantity in cart.items()
        if int(quantity) > 0
    }

    request.session.modified = True
    request.session.save()


def get_cart_items(request):
    cart = get_cart_data(request)

    if not cart:
        return [], Decimal("0.00")

    product_ids = list(cart.keys())

    products = Product.objects.filter(
        id__in=product_ids,
        is_available=True,
        stock__gt=0,
    ).select_related(
        "store",
        "category",
    )

    products_by_id = {
        str(product.id): product
        for product in products
    }

    cart_items = []
    total = Decimal("0.00")
    cleaned_cart = {}

    for product_id, quantity in cart.items():

        product = products_by_id.get(str(product_id))

        if not product:
            continue

        try:
            quantity = int(quantity)
        except (ValueError, TypeError):
            continue

        if quantity < 1:
            continue

        if product.stock > 0 and quantity > product.stock:
            quantity = product.stock

        if quantity <= 0:
            continue

        subtotal = product.price * quantity

        cart_items.append({
            "product": product,
            "quantity": quantity,
            "subtotal": subtotal,
        })

        cleaned_cart[str(product.id)] = quantity
        total += subtotal

    if cleaned_cart != cart:
        save_cart(request, cleaned_cart)

    return cart_items, total


# ============================================================
# HOME / AUTHENTICATION
# ============================================================

def home(request):

    if request.user.is_authenticated:

        store = Store.objects.filter(
            owner=request.user
        ).first()

        if store:

            total_products = store.products.count()
            total_categories = store.categories.count()
            total_orders = store.orders.count()

            new_orders = store.orders.filter(
                status="new"
            ).count()

            recent_orders = store.orders.order_by(
                "-created_at"
            )[:5]

            return render(
                request,
                "store/home.html",
                {
                    "store": store,
                    "total_products": total_products,
                    "total_categories": total_categories,
                    "total_orders": total_orders,
                    "new_orders": new_orders,
                    "recent_orders": recent_orders,
                },
            )

    return render(
        request,
        "store/home.html",
    )

def register(request):

    if request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":

        form = SellerRegistrationForm(request.POST)

        if form.is_valid():

            user = form.save()

            messages.success(
                request,
                "Your seller account has been created successfully."
            )

            login(
                request,
                user,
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


def login_view(request):

    if request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":

        username = request.POST.get(
            "username",
            ""
        ).strip()

        password = request.POST.get(
            "password",
            ""
        )

        user = authenticate(
            request,
            username=username,
            password=password,
        )

        if user is not None:

            login(
                request,
                user,
            )

            return redirect("home")

        messages.error(
            request,
            "Invalid username or password."
        )

    return render(
        request,
        "store/login.html",
    )


def logout_view(request):

    logout(request)

    return redirect("login")


# ============================================================
# STORE MANAGEMENT
# ============================================================

@login_required
def create_store_preview(request):

    if request.method != "GET":
        return HttpResponseNotAllowed(["GET"])

    form = StoreForm()

    for field in form.fields.values():
        field.widget.attrs["disabled"] = "disabled"

    return render(
        request,
        "store/create_store.html",
        {
            "form": form,
            "preview": True,
        },
    )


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
                "Your store is ready."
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
                "Store settings updated successfully."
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


# ============================================================
# PRODUCT MANAGEMENT
# ============================================================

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
                "Product added successfully."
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


@login_required
def products(request):

    store = get_object_or_404(
        Store,
        owner=request.user,
    )

    products_qs = store.products.select_related(
        "category"
    ).order_by(
        "-created_at"
    )

    search = request.GET.get(
        "search",
        ""
    ).strip()

    category_id = request.GET.get(
        "category",
        ""
    ).strip()

    if search:

        products_qs = products_qs.filter(
            Q(name__icontains=search)
            | Q(description__icontains=search)
        )

    if category_id:

        products_qs = products_qs.filter(
            category_id=category_id
        )

    all_store_products = store.products.all()

    total_count = all_store_products.count()

    available_count = all_store_products.filter(
        is_available=True,
        stock__gt=0,
    ).count()

    low_stock_count = all_store_products.filter(
        stock__gt=0,
        stock__lte=5,
    ).count()

    out_of_stock_count = all_store_products.filter(
        stock=0
    ).count()

    unavailable_count = all_store_products.filter(
        is_available=False
    ).count()

    categories = store.categories.order_by(
        "name"
    )

    return render(
        request,
        "store/products.html",
        {
            "store": store,
            "products": products_qs,
            "categories": categories,
            "search": search,
            "selected_category": category_id,
            "total_count": total_count,
            "available_count": available_count,
            "low_stock_count": low_stock_count,
            "out_of_stock_count": out_of_stock_count,
            "unavailable_count": unavailable_count,
        },
    )


@login_required
@login_required
def edit_product(request, product_id):

    store = get_object_or_404(
        Store,
        owner=request.user,
    )

    product = get_object_or_404(
        Product,
        id=product_id,
        store=store,
    )

    # Remember the stock level before editing.
    old_stock = product.stock

    if request.method == "POST":

        form = ProductForm(
            request.POST,
            request.FILES,
            instance=product,
            store=store,
        )

        if form.is_valid():

            product = form.save(commit=False)

            # If a product was out of stock and is being restocked,
            # automatically make it available again.
            if old_stock == 0 and product.stock > 0:
                product.is_available = True

            # A product with zero stock should never remain available.
            if product.stock == 0:
                product.is_available = False

            product.save()

            messages.success(
                request,
                "Product updated successfully."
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


@login_required
def delete_product(request, product_id):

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

        messages.success(
            request,
            "Product deleted successfully."
        )

    return redirect("products")


# ============================================================
# CATEGORY MANAGEMENT
# ============================================================

@login_required
def categories(request):

    store = get_object_or_404(
        Store,
        owner=request.user,
    )

    categories_qs = store.categories.prefetch_related(
        "products"
    ).order_by(
        "name"
    )

    return render(
        request,
        "store/categories.html",
        {
            "store": store,
            "categories": categories_qs,
        },
    )


@login_required
def add_category(request):

    store = get_object_or_404(
        Store,
        owner=request.user,
    )

    if request.method == "POST":

        form = CategoryForm(request.POST)

        if form.is_valid():

            category = form.save(
                commit=False
            )

            category.store = store
            category.save()

            messages.success(
                request,
                "Category created successfully."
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


@login_required
def delete_category(request, category_id):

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

        messages.success(
            request,
            "Category deleted successfully."
        )

    return redirect("categories")


# ============================================================
# PUBLIC STORE
# ============================================================

def public_store(request, slug):

    store = get_object_or_404(
        Store,
        slug=slug,
    )

    products_qs = store.products.filter(
        is_available=True,
        stock__gt=0,
    ).select_related(
        "category"
    ).order_by(
        "-created_at"
    )

    search = request.GET.get(
        "search",
        ""
    ).strip()

    category_id = request.GET.get(
        "category",
        ""
    ).strip()

    if search:

        products_qs = products_qs.filter(
            Q(name__icontains=search)
            | Q(description__icontains=search)
        )

    if category_id:

        products_qs = products_qs.filter(
            category_id=category_id
        )

    categories_qs = store.categories.order_by(
        "name"
    )

    return render(
        request,
        "store/public_store.html",
        {
            "store": store,
            "products": products_qs,
            "categories": categories_qs,
            "search": search,
            "selected_category": category_id,
            "share_url": request.build_absolute_uri(),
        },
    )


def product_detail(request, slug, product_id):

    store = get_object_or_404(
        Store,
        slug=slug,
    )

    product = get_object_or_404(
        Product.objects.select_related(
            "store",
            "category",
        ),
        id=product_id,
        store=store,
    )

    return render(
        request,
        "store/product_detail.html",
        {
            "store": store,
            "product": product,
        },
    )


# ============================================================
# CART
# ============================================================

def add_to_cart(request, product_id):

    product = get_object_or_404(
        Product,
        id=product_id,
    )

    if not product.is_available:

        messages.error(
            request,
            f"{product.name} is currently unavailable."
        )

        return redirect(
            "public_store",
            slug=product.store.slug,
        )

    if product.stock <= 0:

        messages.error(
            request,
            f"{product.name} is out of stock."
        )

        return redirect(
            "product_detail",
            slug=product.store.slug,
            product_id=product.id,
        )

    try:

        requested_quantity = int(
            request.POST.get(
                "quantity",
                1,
            )
        )

    except (ValueError, TypeError):

        requested_quantity = 1

    if requested_quantity < 1:
        requested_quantity = 1

    cart = get_cart_data(request)

    product_key = str(product.id)

    current_quantity = cart.get(
        product_key,
        0,
    )

    new_quantity = (
        current_quantity
        + requested_quantity
    )

    if new_quantity > product.stock:

        if current_quantity >= product.stock:

            messages.warning(
                request,
                f"You already have the maximum available "
                f"quantity of {product.name} in your cart."
            )

            new_quantity = product.stock

        else:

            new_quantity = product.stock

            added_quantity = (
                new_quantity
                - current_quantity
            )

            messages.warning(
                request,
                f"Only {product.stock} unit(s) of {product.name} "
                f"are available. {added_quantity} unit(s) were added."
            )

    else:

        messages.success(
            request,
            f"{requested_quantity} unit(s) of {product.name} "
            f"were added to your cart."
        )

    cart[product_key] = new_quantity

    save_cart(
        request,
        cart,
    )

    return redirect(
        "product_detail",
        slug=product.store.slug,
        product_id=product.id,
    )


def cart(request):

    cart_items, total = get_cart_items(
        request
    )

    return render(
        request,
        "store/cart.html",
        {
            "cart_items": cart_items,
            "total": total,
        },
    )


def update_cart(request, product_id):

    product = get_object_or_404(
        Product,
        id=product_id,
    )

    cart = get_cart_data(request)

    product_key = str(product.id)

    if request.method == "POST":

        try:

            quantity = int(
                request.POST.get(
                    "quantity",
                    1,
                )
            )

        except (ValueError, TypeError):

            quantity = 1

        if quantity <= 0:

            cart.pop(
                product_key,
                None,
            )

            save_cart(
                request,
                cart,
            )

            return redirect("cart")

        if product.stock <= 0:

            cart.pop(
                product_key,
                None,
            )

        else:

            quantity = min(
                quantity,
                product.stock,
            )

            cart[product_key] = quantity

        save_cart(
            request,
            cart,
        )

    return redirect("cart")


def remove_from_cart(request, product_id):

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


def clear_cart(request):

    if request.method == "POST":

        request.session["cart"] = {}
        request.session.modified = True
        request.session.save()

    return redirect("cart")


# ============================================================
# CHECKOUT
# ============================================================

def checkout(request):

    cart_items, initial_total = get_cart_items(
        request
    )

    if not cart_items:

        messages.info(
            request,
            "Your cart is empty."
        )

        return redirect("cart")

    stores = {
        item["product"].store.id
        for item in cart_items
    }

    if len(stores) != 1:

        messages.error(
            request,
            "Your cart contains products from different stores. "
            "Please order from one store at a time."
        )

        return redirect("cart")

    store = cart_items[0]["product"].store

    if request.method == "POST":

        form = CheckoutForm(
            request.POST
        )

        if form.is_valid():

            # ==================================================
            # ATOMIC STOCK PROTECTION
            # ==================================================
            #
            # On PostgreSQL, select_for_update() locks each
            # product row until this transaction finishes.
            #
            # This prevents two simultaneous checkouts from
            # both successfully taking the same remaining stock.
            #
            with transaction.atomic():

                locked_items = []
                locked_total = Decimal("0.00")

                for item in cart_items:

                    product = (
                        Product.objects
                        .select_for_update()
                        .filter(
                            id=item["product"].id,
                        )
                        .first()
                    )

                    if not product:

                        messages.error(
                            request,
                            "One of the products in your cart "
                            "is no longer available."
                        )

                        return redirect("cart")

                    requested_quantity = item["quantity"]

                    if not product.is_available:

                        messages.error(
                            request,
                            f"{product.name} is no longer available."
                        )

                        return redirect("cart")

                    if product.stock < requested_quantity:

                        messages.error(
                            request,
                            f"There are only {product.stock} "
                            f"unit(s) of {product.name} available."
                        )

                        return redirect("cart")

                    locked_items.append(
                        (
                            product,
                            requested_quantity,
                        )
                    )

                    locked_total += (
                        product.price
                        * requested_quantity
                    )

                # ==============================================
                # CREATE ORDER USING CURRENT LOCKED PRICES
                # ==============================================

                order = form.save(
                    commit=False
                )

                order.store = store
                order.total = locked_total
                order.save()

                # ==============================================
                # DEDUCT STOCK
                # ==============================================

                for product, quantity in locked_items:

                    OrderItem.objects.create(
                        order=order,
                        product=product,
                        quantity=quantity,
                        price=product.price,
                    )

                    product.stock -= quantity

                    if product.stock <= 0:

                        product.stock = 0
                        product.is_available = False

                    product.save(
                        update_fields=[
                            "stock",
                            "is_available",
                        ]
                    )

            # ==================================================
            # WHATSAPP MESSAGE
            # ==================================================

            lines = [
                f"Hello {store.name},",
                "",
                f"I would like to place order #{order.id}.",
                "",
            ]

            for product, quantity in locked_items:

                item_total = (
                    product.price
                    * quantity
                )

                lines.append(
                    f"{product.name} x {quantity} "
                    f"= UGX {item_total:,.0f}"
                )

            lines.extend(
                [
                    "",
                    f"Total: UGX {locked_total:,.0f}",
                    f"Customer: {order.customer_name}",
                    f"Phone: {order.customer_phone}",
                    f"Location: {order.delivery_location}",
                ]
            )

            if order.note:

                lines.extend(
                    [
                        "",
                        f"Note: {order.note}",
                    ]
                )

            message_text = "\n".join(
                lines
            )

            # ==================================================
            # NORMALIZE UGANDA NUMBER
            # ==================================================

            whatsapp_number = (
                str(store.whatsapp_number)
                .strip()
                .replace(" ", "")
                .replace("-", "")
                .replace("(", "")
                .replace(")", "")
            )

            if whatsapp_number.startswith("+"):
                whatsapp_number = whatsapp_number[1:]

            if whatsapp_number.startswith("0"):
                whatsapp_number = (
                    "256"
                    + whatsapp_number[1:]
                )

            whatsapp_url = (
                "https://wa.me/"
                + whatsapp_number
                + "?"
                + urlencode(
                    {
                        "text": message_text,
                    }
                )
            )

            # Clear cart only after the order and stock update
            # have successfully completed.
            request.session["cart"] = {}
            request.session.modified = True
            request.session.save()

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
            "total": initial_total,
            "store": store,
        },
    )


# ============================================================
# ORDERS
# ============================================================

@login_required
def orders(request):

    store = get_object_or_404(
        Store,
        owner=request.user,
    )

    orders_qs = store.orders.prefetch_related(
        "items__product"
    ).order_by(
        "-created_at"
    )

    total_orders = orders_qs.count()

    new_orders = orders_qs.filter(
        status="new"
    ).count()

    processing_orders = orders_qs.filter(
        status="processing"
    ).count()

    completed_orders = orders_qs.filter(
        status="completed"
    ).count()

    confirmed_orders = orders_qs.filter(
        status="confirmed"
    ).count()

    cancelled_orders = orders_qs.filter(
        status="cancelled"
    ).count()

    pending_orders = orders_qs.filter(
        status__in=[
            "new",
            "confirmed",
            "processing",
        ]
    ).count()

    return render(
        request,
        "store/orders.html",
        {
            "store": store,
            "orders": orders_qs,
            "total_orders": total_orders,
            "new_orders": new_orders,
            "processing_orders": processing_orders,
            "completed_orders": completed_orders,
            "confirmed_orders": confirmed_orders,
            "cancelled_orders": cancelled_orders,
            "pending_orders": pending_orders,
        },
    )


@login_required
def update_order_status(request, order_id):

    store = get_object_or_404(
        Store,
        owner=request.user,
    )

    order = get_object_or_404(
        Order,
        id=order_id,
        store=store,
    )

    if request.method != "POST":
        return redirect("orders")

    new_status = request.POST.get(
        "status",
        "",
    )

    allowed_statuses = {
        choice[0]
        for choice in Order.STATUS_CHOICES
    }

    if new_status not in allowed_statuses:
        messages.error(
            request,
            "Invalid order status."
        )
        return redirect("orders")

    old_status = order.status

    # No inventory work is needed when the status is unchanged.
    if new_status == old_status:
        messages.info(
            request,
            f"Order #{order.id} is already marked as "
            f"{order.get_status_display()}."
        )
        return redirect("orders")

    # Inventory was deducted when the order was created.
    #
    # Therefore:
    #   normal status -> cancelled  = return stock
    #   cancelled -> normal status  = reserve stock again
    #
    # Everything happens inside one transaction so the product
    # stock cannot be changed halfway through a status update.

    with transaction.atomic():

        locked_order = (
            Order.objects
            .select_for_update()
            .get(
                id=order.id,
                store=store,
            )
        )

        order_items = list(
            locked_order.items.select_related(
                "product"
            )
        )

        # ======================================================
        # CANCELLING AN ORDER -> RETURN ITEMS TO STOCK
        # ======================================================

        if new_status == "cancelled":

            # Only return stock if the order was not already cancelled.
            if old_status != "cancelled":

                for item in order_items:

                    product = (
                        Product.objects
                        .select_for_update()
                        .get(
                            id=item.product.id
                        )
                    )

                    product.stock += item.quantity

                    # Restocking an item makes it available again.
                    if product.stock > 0:
                        product.is_available = True

                    product.save(
                        update_fields=[
                            "stock",
                            "is_available",
                        ]
                    )

        # ======================================================
        # REOPENING A CANCELLED ORDER -> RESERVE STOCK AGAIN
        # ======================================================

        elif old_status == "cancelled":

            for item in order_items:

                product = (
                    Product.objects
                    .select_for_update()
                    .get(
                        id=item.product.id
                    )
                )

                if product.stock < item.quantity:

                    messages.error(
                        request,
                        f"Order #{locked_order.id} cannot be reopened. "
                        f"There is not enough stock for "
                        f"{product.name}."
                    )

                    return redirect("orders")

            # All products have enough stock, so reserve them.
            for item in order_items:

                product = (
                    Product.objects
                    .select_for_update()
                    .get(
                        id=item.product.id
                    )
                )

                product.stock -= item.quantity

                if product.stock <= 0:

                    product.stock = 0
                    product.is_available = False

                product.save(
                    update_fields=[
                        "stock",
                        "is_available",
                    ]
                )

        locked_order.status = new_status

        locked_order.save(
            update_fields=[
                "status"
            ]
        )

    messages.success(
        request,
        f"Order #{order.id} moved from "
        f"{dict(Order.STATUS_CHOICES).get(old_status, old_status)} "
        f"to {dict(Order.STATUS_CHOICES).get(new_status, new_status)}."
    )

    return redirect("orders")


# ============================================================
# ANALYTICS
# ============================================================

@login_required
def analytics(request):

    store = get_object_or_404(
        Store,
        owner=request.user,
    )

    completed_orders = store.orders.filter(
        status="completed"
    )

    completed_sales = (
        completed_orders.aggregate(
            total=Sum("total")
        )["total"]
        or Decimal("0.00")
    )

    best_sellers = (
        OrderItem.objects
        .filter(
            order__store=store,
            order__status="completed",
        )
        .values(
            "product__name"
        )
        .annotate(
            units_sold=Sum("quantity")
        )
        .order_by(
            "-units_sold"
        )[:5]
    )

    return render(
        request,
        "store/analytics.html",
        {
            "store": store,
            "completed_sales": completed_sales,
            "best_sellers": best_sellers,
            "completed_orders": completed_orders.count(),
            "total_orders": store.orders.count(),
            "total_products": store.products.count(),
        },
    )
