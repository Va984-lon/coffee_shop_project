from django.db import connection


def fix_field(field):
    with connection.cursor() as cur:
        cur.execute(f"SELECT id, {field} FROM core_customer ORDER BY id")
        rows = cur.fetchall()

    seen = {}
    changed = 0
    for pk, value in rows:
        if value is None or value == "":
            continue
        if value in seen:
            if field == "email":
                local, _, domain = value.partition("@")
                new_value = f"{local}+dup{pk}@{domain or 'invalid.local'}"
            else:
                new_value = f"{value}-dup{pk}"
            with connection.cursor() as cur:
                cur.execute(
                    f"UPDATE core_customer SET {field} = %s WHERE id = %s",
                    [new_value, pk],
                )
            print(f"[{field}] id={pk}: {value!r} -> {new_value!r}")
            changed += 1
        else:
            seen[value] = pk

    print(f"[{field}] исправлено записей: {changed}")


fix_field("email")
fix_field("phone")
print("Готово. Теперь: python manage.py migrate")