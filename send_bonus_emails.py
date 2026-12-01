# send_bonus_emails.py — рассылка писем с бонусными картами всем клиентам
from django.conf import settings
from django.core.mail import send_mail
from core.models import Customer  # <-- если модель называется иначе, поправь

import urllib.parse

SERVER_URL = getattr(settings, "SITE_URL", "http://127.0.0.1:8000")
BONUS_CARD_PATH = "/bonus/"  # <-- путь страницы карты из твоего urls.py


def build_message(customer):
    subject = "Ваша бонусная карта — проверьте почту ☕"
    query = urllib.parse.urlencode({"email": customer.email})
    link = f"{SERVER_URL}{BONUS_CARD_PATH}?{query}"
    body = (
        f"Здравствуйте, {getattr(customer, 'name', '') or 'гость'}!\n\n"
        f"Для вашей почты {customer.email} оформлена бонусная карта кофейни.\n"
        f"Откройте её по ссылке и подтвердите адрес:\n{link}\n\n"
        f"Баланс бонусов: {getattr(customer, 'bonuses', 0)}\n"
    )
    return subject, body


sent, errors = 0, []
customers = Customer.objects.exclude(email__isnull=True).exclude(email="").order_by("id")

for c in customers:
    try:
        subject, body = build_message(c)
        send_mail(subject=subject, message=body, from_email=None,
                  recipient_list=[c.email], fail_silently=False)
        sent += 1
        print(f"[OK] -> {c.email}")
    except Exception as e:
        errors.append((c.email, str(e)))
        print(f"[FAIL] {c.email}: {e}")

print("-" * 40)
print(f"Отправлено: {sent}, с ошибками: {len(errors)}")