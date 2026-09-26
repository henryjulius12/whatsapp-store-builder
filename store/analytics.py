from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import get_object_or_404, render

from .models import Store, Order, OrderItem


@login_required
def analytics(request):
    store = get_object_or_404(
        Store,
        owner=request.user,
    )

    orders = Order.objects.filter(
        store=store
    )

    completed_orders = orders.filter(
        status="completed"
    )

    total_orders = orders.count()

    new_orders = orders.filter(
        status="new"
    ).count()

    completed_count = completed_orders.count()

    cancelled_count = orders.filter(
        status="cancelled"
    ).count()

    total_sales = (
        completed_orders.aggregate(
            total=Sum("total")
        )["total"]
        or 0
    )

    pending_sales = (
        orders.exclude(
            status__in=["completed", "cancelled"]
        ).aggregate(
            total=Sum("total")
        )["total"]
        or 0
    )

    # Best-selling products from completed orders
    best_sellers = (
        OrderItem.objects.filter(
            order__store=store,
            order__status="completed",
        )
        .values(
            "product__name"
        )
        .annotate(
            total_quantity=Sum("quantity"),
            total_revenue=Sum("price",)
        )
        .order_by("-total_quantity")[:10]
    )

    # Calculate actual revenue per product
    best_seller_data = []

    for item in best_sellers:
        product_name = item["product__name"]

        product_items = OrderItem.objects.filter(
            order__store=store,
            order__status="completed",
            product__name=product_name,
        )

        revenue = sum(
            (row.price * row.quantity)
            for row in product_items
        )

        best_seller_data.append(
            {
                "name": product_name,
                "quantity": item["total_quantity"],
                "revenue": revenue,
            }
        )

    recent_orders = orders.order_by(
        "-created_at"
    )[:10]

    context = {
        "store": store,
        "total_orders": total_orders,
        "new_orders": new_orders,
        "completed_count": completed_count,
        "cancelled_count": cancelled_count,
        "total_sales": total_sales,
        "pending_sales": pending_sales,
        "best_sellers": best_seller_data,
        "recent_orders": recent_orders,
    }

    return render(
        request,
        "store/analytics.html",
        context,
    )
