import pytest
from django.urls import reverse
from django.contrib.auth.models import User
from datetime import date
from .models import Role, Employee, Customer, Category, Product, Ingredient, Recipe, Order, OrderItem, Payment
import json


@pytest.fixture
def setup_data():
    role = Role.objects.create(name="Бариста")
    user = User.objects.create_user(username='test_barista', password='password123')
    employee = Employee.objects.create(user=user, role=role, full_name="Тестовый Бариста", login='test_barista',
                                       password='password123')

    customer = Customer.objects.create(
        phone="+79991234567",
        full_name="Иван Иванов",
        email="test@test.ru",
        birth_date=date(1990, 1, 1),
        gender="M"
    )

    category = Category.objects.create(name="Кофе")
    product = Product.objects.create(category=category, name="Капучино", price=250.00, is_available=True)

    ingredient = Ingredient.objects.create(name="Молоко", unit="мл", stock_qty=1000.00)
    Recipe.objects.create(product=product, ingredient=ingredient, amount=150.00)

    return {
        'user': user,
        'product': product,
        'ingredient': ingredient,
        'customer': customer
    }


@pytest.mark.django_db
def test_create_order_success(client, setup_data):
    client.force_login(setup_data['user'])

    payload = {
        'cart': [
            {'id': setup_data['product'].id, 'qty': 2}
        ],
        'customer_id': setup_data['customer'].id
    }

    response = client.post(
        '/api/create_order/',
        data=json.dumps(payload),
        content_type='application/json'
    )

    assert response.status_code == 200
    data = response.json()
    assert data['status'] == 'success'
    assert data['discount_applied'] is True

    assert Order.objects.count() == 1
    order = Order.objects.first()
    assert order.total_price == 475.00

    ingredient = setup_data['ingredient']
    ingredient.refresh_from_db()
    assert ingredient.stock_qty == 700.00

    customer = setup_data['customer']
    customer.refresh_from_db()
    assert customer.bonus_points == 23


@pytest.mark.django_db
def test_create_order_not_enough_ingredients(client, setup_data):
    client.force_login(setup_data['user'])

    ingredient = setup_data['ingredient']
    ingredient.stock_qty = 100.00
    ingredient.save()

    payload = {
        'cart': [
            {'id': setup_data['product'].id, 'qty': 1}
        ],
        'customer_id': setup_data['customer'].id
    }

    response = client.post(
        '/api/create_order/',
        data=json.dumps(payload),
        content_type='application/json'
    )

    assert response.status_code == 400
    assert response.json()['status'] == 'error'
    assert Order.objects.count() == 0

    ingredient.refresh_from_db()
    assert ingredient.stock_qty == 100.00


@pytest.mark.django_db
def test_pos_view_requires_login(client):
    response = client.get('/')
    assert response.status_code == 302
    assert '/login/' in response.url


@pytest.mark.django_db
def test_menu_only_shows_available_products(client, setup_data):
    unavailable_product = Product.objects.create(
        category=setup_data['product'].category,
        name="Удаленный товар",
        price=100.00,
        is_available=False
    )

    client.force_login(setup_data['user'])
    response = client.get('/')

    assert response.status_code == 200
    products_in_menu = response.context['products']

    assert len(products_in_menu) == 1
    assert products_in_menu[0].name == "Капучино"
    assert unavailable_product not in products_in_menu


@pytest.mark.django_db
def test_multiple_items_and_payment_creation(client, setup_data):
    client.force_login(setup_data['user'])

    product2 = Product.objects.create(
        category=setup_data['product'].category,
        name="Круассан",
        price=150.00,
        is_available=True
    )

    payload = {
        'cart': [
            {'id': setup_data['product'].id, 'qty': 2},
            {'id': product2.id, 'qty': 1}
        ],
        'customer_id': setup_data['customer'].id
    }

    response = client.post(
        '/api/create_order/',
        data=json.dumps(payload),
        content_type='application/json'
    )

    assert response.status_code == 200

    order = Order.objects.first()
    assert order.total_price == 617.50

    assert Payment.objects.count() == 1
    payment = Payment.objects.first()
    assert payment.amount == 617.50
    assert payment.payment_method == 'Карта'