from django.contrib import messages
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.shortcuts import render, get_object_or_404, redirect

from .models import Category, Product, News, Order, OrderItem

# Create your views here.

def home(request):
    categories = Category.objects.all()
    products = Product.objects.filter(is_available=True)[:6]
    news = News.objects.all()[:3]

    context = {
        'categories': categories,
        'products': products,
        'news': news,
    }

    return render(request, 'shop/home.html', context)


def catalog(request):
    categories = Category.objects.all()
    products = Product.objects.filter(is_available=True)

    category_slug = request.GET.get('category')
    search_query = request.GET.get('q')

    if category_slug:
        products = products.filter(category__slug=category_slug)

    if search_query:
        products = products.filter(name__icontains=search_query)

    context = {
        'categories': categories,
        'products': products,
        'selected_category': category_slug,
        'search_query': search_query,
    }

    return render(request, 'shop/catalog.html', context)

def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug, is_available=True)

    context = {
        'product': product,
    }

    return render(request, 'shop/product_detail.html', context)

def register_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Регистрация успешно завершена.')
            return redirect('home')
    else:
        form = UserCreationForm()

    return render(request, 'shop/register.html', {'form': form})


def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)

        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, 'Вы успешно вошли в аккаунт.')
            return redirect('home')
    else:
        form = AuthenticationForm()

    return render(request, 'shop/login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.success(request, 'Вы вышли из аккаунта.')
    return redirect('home')

def cart_detail(request):
    cart = request.session.get('cart', {})
    cart_items = []
    total_price = 0

    for product_id, quantity in cart.items():
        product = get_object_or_404(Product, id=product_id)
        item_total = product.price * quantity
        total_price += item_total

        cart_items.append({
            'product': product,
            'quantity': quantity,
            'total': item_total,
        })

    context = {
        'cart_items': cart_items,
        'total_price': total_price,
    }

    return render(request, 'shop/cart.html', context)

def cart_add(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_available=True)

    cart = request.session.get('cart', {})
    product_id_str = str(product_id)

    if product_id_str in cart:
        cart[product_id_str] += 1
    else:
        cart[product_id_str] = 1

    request.session['cart'] = cart
    request.session.modified = True

    messages.success(request, f'Товар «{product.name}» добавлен в корзину.')
    return redirect('cart_detail')

def cart_update(request, product_id):
    if request.method == 'POST':
        product = get_object_or_404(Product, id=product_id, is_available=True)
        cart = request.session.get('cart', {})
        product_id_str = str(product_id)

        try:
            quantity = int(request.POST.get('quantity', 1))
        except ValueError:
            quantity = 1

        if quantity <= 0:
            if product_id_str in cart:
                del cart[product_id_str]
                messages.success(request, 'Товар удален из корзины.')
        else:
            if quantity > product.stock:
                quantity = product.stock
                messages.warning(
                    request,
                    f'На складе доступно только {product.stock} шт. товара «{product.name}».'
                )

            cart[product_id_str] = quantity
            messages.success(request, 'Количество товара обновлено.')

        request.session['cart'] = cart
        request.session.modified = True

    return redirect('cart_detail')

def cart_remove(request, product_id):
    cart = request.session.get('cart', {})
    product_id_str = str(product_id)

    if product_id_str in cart:
        del cart[product_id_str]
        request.session['cart'] = cart
        request.session.modified = True
        messages.success(request, 'Товар удален из корзины.')

    return redirect('cart_detail')

@login_required(login_url='login')
def checkout(request):
    cart = request.session.get('cart', {})

    if not cart:
        messages.error(request, 'Ваша корзина пуста.')
        return redirect('cart_detail')

    cart_items = []
    total_price = 0

    for product_id, quantity in cart.items():
        product = get_object_or_404(Product, id=product_id)
        item_total = product.price * quantity
        total_price += item_total

        cart_items.append({
            'product': product,
            'quantity': quantity,
            'total': item_total,
        })

    if request.method == 'POST':
        full_name = request.POST.get('full_name')
        phone = request.POST.get('phone')
        address = request.POST.get('address')
        payment_method = request.POST.get('payment_method')

        status = 'paid' if payment_method == 'online' else 'new'

        order = Order.objects.create(
            user=request.user,
            full_name=full_name,
            phone=phone,
            address=address,
            payment_method=payment_method,
            status=status,
            total_price=total_price
        )

        for item in cart_items:
            OrderItem.objects.create(
                order=order,
                product=item['product'],
                quantity=item['quantity'],
                price=item['product'].price
            )

        request.session['cart'] = {}
        request.session.modified = True

        if payment_method == 'online':
            messages.success(request, 'Демо-оплата успешно выполнена. Заказ оформлен.')
        else:
            messages.success(request, 'Заказ успешно оформлен.')

        return redirect('order_success', order_id=order.id)

    context = {
        'cart_items': cart_items,
        'total_price': total_price,
    }

    return render(request, 'shop/checkout.html', context)

@login_required(login_url='login')
def profile(request):
    orders = Order.objects.filter(user=request.user)

    context = {
        'orders': orders,
    }

    return render(request, 'shop/profile.html', context)

def news_list(request):
    news = News.objects.all()

    context = {
        'news': news,
    }

    return render(request, 'shop/news.html', context)


def contacts(request):
    return render(request, 'shop/contacts.html')

@login_required(login_url='login')
def order_success(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)

    context = {
        'order': order,
    }

    return render(request, 'shop/order_success.html', context)

def about(request):
    return render(request, 'shop/about.html')