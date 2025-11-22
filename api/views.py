import json
import jwt
from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.models import User
from django.contrib.auth import authenticate
from functools import wraps
from .models import Product, Order
import razorpay

# -------------------- JWT Auth Decorator --------------------
def require_auth(func):
    @wraps(func)
    def wrapper(request, *args, **kwargs):
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            return JsonResponse({"error": "Authentication required"}, status=401)
        token = auth_header.split(" ")[1]
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
            request.user_payload = payload
        except Exception:
            return JsonResponse({"error": "Invalid or expired token"}, status=401)
        return func(request, *args, **kwargs)
    return wrapper

# -------------------- REGISTER --------------------
@csrf_exempt
def register(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)
    try:
        data = json.loads(request.body)
        email = data.get("email")
        username = data.get("username") or email
        password = data.get("password")
        is_admin = data.get("is_admin", False)
        if not email or not password:
            return JsonResponse({"error": "email and password required"}, status=400)
        if User.objects.filter(username=username).exists():
            return JsonResponse({"error": "User already exists"}, status=400)
        user = User.objects.create_user(username=username, email=email, password=password)
        if is_admin:
            user.is_staff = True
            user.is_superuser = True
            user.save()
        return JsonResponse({"message": "User created", "user_id": user.id})
    except Exception as e:
        return JsonResponse({"error": "Invalid JSON", "detail": str(e)}, status=400)

# -------------------- LOGIN --------------------
@csrf_exempt
def login(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)
    try:
        data = json.loads(request.body)
        username = data.get("username") or data.get("email")
        password = data.get("password")
        if not username or not password:
            return JsonResponse({"error": "username/email and password required"}, status=400)
        user = authenticate(username=username, password=password)
        if not user:
            return JsonResponse({"error": "Invalid credentials"}, status=401)
        token = jwt.encode(
            {"user_id": user.id, "username": user.username, "is_admin": user.is_staff},
            settings.SECRET_KEY,
            algorithm="HS256"
        )
        return JsonResponse({"token": token})
    except Exception as e:
        return JsonResponse({"error": "Invalid JSON", "detail": str(e)}, status=400)

# -------------------- CREATE PRODUCT --------------------
@csrf_exempt
@require_auth
def create_product(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)
    if not request.user_payload.get("is_admin"):
        return JsonResponse({"error": "Admin access required"}, status=403)
    try:
        data = json.loads(request.body)
        name = data.get("name")
        price = data.get("price")
        category = data.get("category", "")
        if not name or price is None:
            return JsonResponse({"error": "name and price required"}, status=400)
        try:
            price = int(price)
            if price <= 0:
                raise ValueError
        except:
            return JsonResponse({"error": "price must be positive integer"}, status=400)
        product = Product.objects.create(name=name, price=price, category=category)
        return JsonResponse({"id": product.id, "name": name, "price": price, "category": category})
    except Exception as e:
        return JsonResponse({"error": "Invalid JSON", "detail": str(e)}, status=400)

# -------------------- LIST PRODUCTS --------------------
@csrf_exempt
@require_auth
def list_products(request):
    if request.method != "GET":
        return JsonResponse({"error": "GET required"}, status=405)
    products = Product.objects.all()
    out = [{"id": p.id, "name": p.name, "price": p.price, "category": p.category} for p in products]
    return JsonResponse(out, safe=False)

# -------------------- CREATE ORDER --------------------
@csrf_exempt
@require_auth
def create_order(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)
    try:
        data = json.loads(request.body)
        product_ids = data.get("product_ids")
        if not product_ids or not isinstance(product_ids, list):
            return JsonResponse({"error": "product_ids must be a non-empty list"}, status=400)
        products = Product.objects.filter(id__in=product_ids)
        if products.count() != len(product_ids):
            return JsonResponse({"error": "Some product IDs do not exist"}, status=400)
        total = sum(p.price for p in products)
        order = Order.objects.create(user_id=request.user_payload["user_id"], total_amount=total)
        order.products.set(products)
        order.save()
        return JsonResponse({"order_id": order.id, "total_amount": total, "status": order.status})
    except Exception as e:
        return JsonResponse({"error": "Invalid JSON", "detail": str(e)}, status=400)

# -------------------- RAZORPAY PAYMENT --------------------
@csrf_exempt
@require_auth
def razorpay_pay(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)
    try:
        data = json.loads(request.body)
        amount = data.get("amount")
        if not amount:
            return JsonResponse({"error": "amount required"}, status=400)
        try:
            amount = int(amount)
            if amount <= 0:
                raise ValueError
        except:
            return JsonResponse({"error": "amount must be positive integer"}, status=400)
        client = razorpay.Client(auth=(settings.RAZORPAY_KEY, settings.RAZORPAY_SECRET))
        order = client.order.create({"amount": amount * 100, "currency": "INR", "payment_capture": 1})
        return JsonResponse({
            "order_id": order.get("id"),
            "amount": amount,
            "currency": "INR",
            "status": order.get("status", "created")
        })
    except Exception as e:
        return JsonResponse({"error": "server error", "detail": str(e)}, status=500)
