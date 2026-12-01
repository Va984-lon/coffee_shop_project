# test_email_connection.py — диагностика SMTP-подключения (всегда печатает вывод)
# Запуск:  python manage.py shell -c "exec(open('test_email_connection.py', encoding='utf-8').read())"
import smtplib
import ssl
import socket

from django.conf import settings

host = getattr(settings, "EMAIL_HOST", "smtp.mail.ru")
user = getattr(settings, "EMAIL_HOST_USER", "")
pwd = getattr(settings, "EMAIL_HOST_PASSWORD", "")

print("=" * 50)
print(f"host={host!r} user={user!r} пароль задан={'ДА' if pwd else 'НЕТ'}")
print("=" * 50)

try:
    print(f"[DNS] {host} -> {socket.gethostbyname(host)}")
except Exception as e:
    print(f"[DNS] FAIL: {e}")

combos = [
    ("SSL порт 465", host, 465, "ssl"),
    ("STARTTLS порт 587", host, 587, "starttls"),
    ("Порт 25 (без шифрования)", host, 25, "plain"),
]

for label, h, port, mode in combos:
    print(f"\n=== {label} ===")
    try:
        ctx = ssl.create_default_context()
        if mode == "ssl":
            with smtplib.SMTP_SSL(h, port, timeout=15, context=ctx) as s:
                s.login(user, pwd)
        elif mode == "starttls":
            with smtplib.SMTP(h, port, timeout=15) as s:
                s.ehlo()
                s.starttls(context=ctx)
                s.login(user, pwd)
        else:
            with smtplib.SMTP(h, port, timeout=15) as s:
                s.ehlo()
                s.login(user, pwd)
        print("OK: подключение и авторизация прошли!")
        print(f"-> используй в settings.py: EMAIL_PORT={port}, "
              f"EMAIL_USE_SSL={str(mode == 'ssl')}, EMAIL_USE_TLS={str(mode == 'starttls')}")
        break
    except Exception as e:
        print(f"FAIL: {type(e).__name__}: {e}")
else:
    print("\nНи один вариант не сработал.")
    print("Типичные причины:")
    print("1) Пароль от входа вместо СПЕЦПАРОЛЯ Mail.ru (internet.mail.ru -> Настройки -> Коннекторы почтовых программ)")
    print("2) Провайдер/антивирус/файрвол блокирует SMTP-порты (попробуй интернет с телефона)")
    print("3) Неверный логин (нужен полный адрес, например aispaya@mail.ru)")