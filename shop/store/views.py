from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .cart import Cart
from .forms import CheckoutForm, SignupForm
from .models import Category, Order, OrderItem, Product


def product_list(request, category_slug=None):
    products = Product.objects.filter(active=True)
    category = None
    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=category)
    q = request.GET.get("q", "").strip()
    if q:
        products = products.filter(Q(name__icontains=q) | Q(description__icontains=q))
    return render(request, "store/product_list.html", {
        "products": products, "category": category, "q": q,
        "categories": Category.objects.all()})


def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug, active=True)
    return render(request, "store/product_detail.html", {"product": product})


def cart_detail(request):
    cart = Cart(request)
    return render(request, "store/cart.html", {"items": list(cart.items()), "total": cart.total()})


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
        initial = {"name": request.user.get_full_name() or request.user.username,
                   "email": request.user.email}
    form = CheckoutForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            order = form.save(commit=False)
            if request.user.is_authenticated:
                order.user = request.user
            order.save()
            for it in items:
                p = Product.objects.select_for_update().get(pk=it["product"].pk)
                if p.stock < it["quantity"]:
                    transaction.set_rollback(True)
                    messages.error(request, f"Not enough stock for {p.name}.")
                    return redirect("cart_detail")
                p.stock -= it["quantity"]
                p.save(update_fields=["stock"])
                OrderItem.objects.create(order=order, product=p, price=p.price, quantity=it["quantity"])
        cart.clear()
        return redirect("order_success", order_id=order.id)
    return render(request, "store/checkout.html", {"form": form, "items": items, "total": cart.total()})


def order_success(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    return render(request, "store/order_success.html", {"order": order})


@login_required
def my_orders(request):
    return render(request, "store/my_orders.html", {"orders": request.user.order_set.all()})


def signup(request):
    form = SignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.save())
        return redirect("product_list")
    return render(request, "registration/signup.html", {"form": form})
