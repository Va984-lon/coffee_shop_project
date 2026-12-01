from django.shortcuts import render, redirect
from django.db import transaction
from django.contrib.auth.decorators import login_required
from .models import Product, Order, OrderItem, Payment, Employee, Recipe, Customer
import json
import uuid
from django.http import JsonResponse
from decimal import Decimal
from datetime import date, datetime, timedelta
from django.core.mail import send_mail
from django.conf import settings


@login_required
def pos_view(request):
    products = Product.objects.filter(is_available=True)

    # Получаем список email для отправки бонусов
    customers_emails = Customer.objects.exclude(email__isnull=True).exclude(email='').values_list('email', flat=True)

    role_name = "Неизвестно"
    try:
        employee = request.user.employee
        role_name = employee.role.name
    except Employee.DoesNotExist:
        pass

    return render(request, 'pos.html', {
        'products': products,
        'role_name': role_name,
        'customers_emails': list(customers_emails)
    })


@login_required
def create_order(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        cart = data.get('cart', [])
        customer_id = data.get('customer_id')
        points_to_spend = int(data.get('points_to_spend', 0))

        if not cart:
            return JsonResponse({'status': 'error', 'message': 'Корзина пуста'}, status=400)

        try:
            with transaction.atomic():
                employee = request.user.employee
                customer = Customer.objects.filter(id=customer_id).first() if customer_id else None

                new_order = Order.objects.create(employee=employee, customer=customer, status='Оплачен')
                total_price = 0

                for item in cart:
                    product = Product.objects.get(id=item['id'])
                    qty = item['qty']
                    total_price += product.price * qty

                    OrderItem.objects.create(
                        order=new_order, product=product,
                        quantity=qty, price_at_moment=product.price
                    )

                    for recipe in Recipe.objects.filter(product=product):
                        required = recipe.amount * qty
                        if recipe.ingredient.stock_qty < required:
                            raise ValueError(f"Недостаточно ингредиента: {recipe.ingredient.name}")
                        recipe.ingredient.stock_qty -= required
                        recipe.ingredient.save()

                bonus_earned = 0
                if customer:
                    if points_to_spend > 0 and customer.bonus_points >= points_to_spend:
                        max_discount = int(total_price)
                        actual_spend = min(points_to_spend, max_discount)
                        total_price -= actual_spend
                        customer.bonus_points -= actual_spend

                    discount = total_price * Decimal('0.05')
                    total_price -= discount

                    bonus_earned = int(total_price * Decimal('0.05'))
                    customer.bonus_points += bonus_earned
                    customer.save()

                new_order.total_price = total_price
                new_order.save()
                Payment.objects.create(order=new_order, payment_method='Карта', amount=total_price)

            return JsonResponse({
                'status': 'success',
                'total': float(total_price),
                'discount_applied': customer is not None,
                'bonus_earned': bonus_earned,
                'points_spent': points_to_spend if customer else 0
            })
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)


@login_required
def register_customer(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            phone = data.get('phone', '').strip()
            name = data.get('name', '').strip()
            email = data.get('email', '').strip()
            birth_date_str = data.get('birth_date', '').strip()
            gender = data.get('gender', '').strip()

            if not phone and not email:
                return JsonResponse({'status': 'error', 'message': 'Введите телефон или Email родителя!'}, status=400)

            existing = None
            if phone:
                existing = Customer.objects.filter(phone=phone).first()
            if not existing and email:
                existing = Customer.objects.filter(email=email).first()

            if existing:
                return JsonResponse({
                    'status': 'exists',
                    'message': f'Карта уже существует!\nНомер: {existing.card_number}\nБонусов: {existing.bonus_points}',
                })

            birth_date = None
            if birth_date_str:
                try:
                    birth_date = datetime.strptime(birth_date_str, '%Y-%m-%d').date()
                except ValueError:
                    pass

            customer = Customer.objects.create(
                phone=phone if phone else None,
                full_name=name,
                email=email if email else None,
                birth_date=birth_date,
                gender=gender if gender else None,
                card_number=f"CARD-{uuid.uuid4().hex[:8].upper()}"
            )

            if email:
                send_mail(
                    subject='☕ Ваша скидочная карта кофейни',
                    message=f'Здравствуйте, {name}!\n\nВаша карта: {customer.card_number}\nСкидка: 5% на все заказы\nБонусы: 5% от суммы заказа',
                    from_email=None,
                    recipient_list=[email],
                    fail_silently=True
                )

            return JsonResponse({'status': 'success', 'message': f'🎉 Карта выдана!\nНомер: {customer.card_number}'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=500)
    return JsonResponse({'status': 'error'}, status=400)


@login_required
def lookup_customer(request):
    query = request.GET.get('q', '').strip()
    if not query:
        return JsonResponse({'status': 'error', 'message': 'Введите номер карты, телефон или Email'}, status=400)

    customer = Customer.objects.filter(card_number__iexact=query).first()
    if not customer:
        customer = Customer.objects.filter(phone=query).first()
    if not customer:
        customer = Customer.objects.filter(email__iexact=query).first()

    if not customer:
        return JsonResponse({'status': 'not_found', 'message': 'Клиент не найден'}, status=404)

    today = date.today()
    if customer.birth_date and customer.birth_date.day == today.day and customer.birth_date.month == today.month:
        if not customer.bonus_expiry_date or customer.bonus_expiry_date <= today:
            customer.bonus_points += 300
            customer.bonus_expiry_date = today + timedelta(days=365)
            customer.save()
            if customer.email:
                send_mail(
                    subject='🎂 С днём рождения!',
                    message=f'Здравствуйте, {customer.full_name}!\n\nМы дарим вам 300 бонусов!\nДействуют до: {customer.bonus_expiry_date}',
                    from_email=None,
                    recipient_list=[customer.email],
                    fail_silently=True
                )

    return JsonResponse({
        'status': 'success',
        'customer_id': customer.id,
        'full_name': customer.full_name or 'Клиент',
        'card_number': customer.card_number,
        'bonus_points': customer.bonus_points,
    })


@login_required
def send_bonus_email(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            email = data.get('email', '').strip()

            if not email:
                return JsonResponse({'status': 'error', 'message': 'Email не указан'})

            customer = Customer.objects.filter(email=email).first()
            if not customer:
                return JsonResponse({'status': 'error', 'message': 'Клиент с таким email не найден'})

            subject = '📄 Информация о вашей бонусной карте'
            message = f'Здравствуйте, {customer.full_name}!\n\nНомер вашей карты: {customer.card_number}\nТекущий баланс бонусов: {customer.bonus_points}\n\nСпасибо, что выбираете нас!'

            send_mail(
                subject=subject,
                message=message,
                from_email=None,
                recipient_list=[email],
                fail_silently=False
            )

            return JsonResponse({'status': 'success',
                                 'message': f'Письмо отправлено на {email}. Карта: {customer.card_number}, Бонусы: {customer.bonus_points}'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)})
    return JsonResponse({'status': 'error', 'message': 'Invalid method'}, status=400)