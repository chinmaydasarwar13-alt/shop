
import razorpay

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .cart import Cart
from .forms import CheckoutForm, SignupForm
from .models import Category, Order, OrderItem, Product


client = razorpay.Client(
    auth=(
        settings.RAZORPAY_KEY_ID,
        settings.RAZORPAY_KEY_SECRET
    )
)


def product_list(request, category_slug=None):
    products = Product.objects.filter(active=True)
    category = None

    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=category)

    q = request.GET.get("q", "").strip()

    if q:
        products = products.filter(
            Q(name__icontains=q) | Q(description__icontains=q)
        )

    return render(request, "store/product_list.html", {
        "products": products,
        "category": category,
        "q": q,
        "categories": Category.objects.all()
    })


def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug, active=True)
    return render(request, "store/product_detail.html", {
        "product": product
    })


def cart_detail(request):
    cart = Cart(request)
    return render(request, "store/cart.html", {
        "items": list(cart.items()),
        "total": cart.total()
    })


@require_POST
def cart_add(request, product_id):
    product = get_object_or_404(Product, id=product_id, active=True)

    if product.stock < 1:
        messages.error(request, "Sorry, that item is out of stock.")
        return redirect(product)

    qty = max(1, int(request.POST.get("quantity", 1) or 1))
    Cart(request).add(product, qty)

    messages.success(request, f"Added {product.name} to your cart.")
    return redirect("cart_detail")


@require_POST
def cart_remove(request, product_id):
    Cart(request).remove(product_id)
    return redirect("cart_detail")


def checkout(request):
    cart = Cart(request)
    items = list(cart.items())

    if not items:
        return redirect("cart_detail")

    initial = {}

    if request.user.is_authenticated:
        initial = {
            "name": request.user.get_full_name() or request.user.username,
            "email": request.user.email,
        }

    form = CheckoutForm(request.POST or None, initial=initial)

    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                order = form.save(commit=False)

                if request.user.is_authenticated:
                    order.user = request.user

                order.save()

                for item in items:
                    product = item["product"]

                    OrderItem.objects.create(
                        order=order,
                        product=product,
                        price=product.price,
                        quantity=item["quantity"],
                    )

                amount = int(order.total() * 100)

                razorpay_order = client.order.create({
                    "amount": amount,
                    "currency": "INR",
                    "receipt": f"order_{order.id}",
                })

                order.razorpay_order_id = razorpay_order["id"]
                order.save(update_fields=["razorpay_order_id"])

            return render(request, "store/payment.html", {
                "order": order,
                "razorpay_order_id": razorpay_order["id"],
                "razorpay_key_id": settings.RAZORPAY_KEY_ID,
                "amount": amount,
            })

        except Exception as e:
             print("RAZORPAY ERROR:", repr(e))
             raise

    return render(request, "store/checkout.html", {
        "form": form,
        "items": items,
        "total": cart.total(),
    })


def payment_verify(request):
    if request.method != "POST":
        return redirect("cart_detail")

    razorpay_order_id = request.POST.get("razorpay_order_id")
    razorpay_payment_id = request.POST.get("razorpay_payment_id")
    razorpay_signature = request.POST.get("razorpay_signature")

    if not all([
        razorpay_order_id,
        razorpay_payment_id,
        razorpay_signature,
    ]):
        return HttpResponseBadRequest("Missing payment details.")

    order = get_object_or_404(
        Order,
        razorpay_order_id=razorpay_order_id
    )

    if request.user.is_authenticated and order.user_id != request.user.id:
        return HttpResponseBadRequest("Invalid order.")

    try:
        client.utility.verify_payment_signature({
            "razorpay_order_id": razorpay_order_id,
            "razorpay_payment_id": razorpay_payment_id,
            "razorpay_signature": razorpay_signature,
        })
    except razorpay.errors.SignatureVerificationError:
        return HttpResponseBadRequest("Payment verification failed.")

        # Fetch actual payment details from Razorpay
    try:
        payment = client.payment.fetch(razorpay_payment_id)
    except Exception:
        messages.error(
            request,
            "Unable to confirm payment status. Please contact support."
        )
        return redirect("order_success", order_id=order.id)

    # Verify payment details against our Django order
    expected_amount = int(order.total() * 100)

    if (
        payment.get("order_id") != order.razorpay_order_id
        or payment.get("amount") != expected_amount
        or payment.get("currency") != "INR"
        or payment.get("status") != "captured"
    ):
        messages.error(
            request,
            "Payment has not been confirmed yet. Please contact support if money was deducted."
        )
        return redirect("order_success", order_id=order.id)
    with transaction.atomic():
        order = Order.objects.select_for_update().get(pk=order.pk)

        if order.payment_status == "paid":
            return redirect("order_success", order_id=order.id)

        order_items = list(order.items.select_related("product"))

        locked_products = {}

        for item in order_items:
            product = Product.objects.select_for_update().get(
                pk=item.product_id
            )

            if product.stock < item.quantity:
                messages.error(
                    request,
                    "Payment received, but stock is insufficient. "
                    "Please contact support."
                )

                order.payment_status = "paid"
                order.razorpay_payment_id = razorpay_payment_id
                order.save(update_fields=[
                    "payment_status",
                    "razorpay_payment_id",
                ])

                return redirect("order_success", order_id=order.id)

            locked_products[item.product_id] = product

        for item in order_items:
            product = locked_products[item.product_id]
            product.stock -= item.quantity
            product.save(update_fields=["stock"])

        order.payment_status = "paid"
        order.razorpay_payment_id = razorpay_payment_id
        order.save(update_fields=[
            "payment_status",
            "razorpay_payment_id",
        ])

    Cart(request).clear()

    messages.success(
        request,
        "Payment successful! Your order has been placed."
    )

    return redirect("order_success", order_id=order.id)


def order_success(request, order_id):
    order = get_object_or_404(Order, id=order_id)

    return render(request, "store/order_success.html", {
        "order": order
    })


@login_required
def my_orders(request):
    return render(request, "store/my_orders.html", {
        "orders": request.user.order_set.all()
    })


def signup(request):
    form = SignupForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        login(request, form.save())
        return redirect("product_list")

    return render(request, "registration/signup.html", {
        "form": form
    })
