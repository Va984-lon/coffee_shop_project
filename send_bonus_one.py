# send_bonus_one.py — тестовое письмо на ОДНУ почту
from django.core.mail import send_mail

TARGET_EMAIL = "wladimir8807@gmail.com"  # <-- нужный адрес

subject = "Ваша бонусная карта — проверьте почту ☕"
body = (
    f"Здравствуйте!\n\n"
    f"Для вашей почты {TARGET_EMAIL} оформлена бонусная карта кофейни.\n"
    f"Откройте страницу бонусной карты в личном кабинете и подтвердите адрес.\n\n"
    f"Спасибо, что вы с нами!"
)

try:
    n = send_mail(
        subject=subject,
        message=body,
        from_email=None,          # возьмёт DEFAULT_FROM_EMAIL из settings.py
        recipient_list=[TARGET_EMAIL],
        fail_silently=False,
    )
    print(f"Отправлено писем: {n}")
except Exception as e:
    print(f"Ошибка отправки: {e}")
    print("Проверь настройки EMAIL_* в settings.py")