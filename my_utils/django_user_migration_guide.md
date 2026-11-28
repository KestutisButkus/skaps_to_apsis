
# 🧑‍💻 Django naudotojo (User) migravimo vadovas

Šis vadovas padės tau:

- ✅ Eksportuoti `auth.User` modelio įrašus (vartotojus)
- ✅ Importuoti juos į kitą duomenų bazę
- 🛠️ Arba tiesiog **sukurti naują superuser** po migracijos

---

## 📤 1. `auth.User` duomenų eksportavimas (tik vartotojai)

```bash
python manage.py dumpdata auth.User --indent 2 > users.json
```

> 💡 Galima naudoti ir `--natural-foreign` jei reikia natūralių ryšių tarp lentelių (pvz. su grupėmis).

---

## 📥 2. `auth.User` duomenų importavimas į naują duomenų bazę

1. Įsitikink, kad naujoje duomenų bazėje:
    - Yra paleistos migracijos (`python manage.py migrate`)
    - Yra `auth_user` lentele
2. Tada įvykdyk:

```bash
python manage.py loaddata users.json
```

---

## 🔐 3. Sukurti naują superuser (jei nenori importuoti)

```bash
python manage.py createsuperuser
```

> 📌 Jei `loaddata` naudota be `auth.User`, tu **privalai** iš naujo sukurti superuser.

---

## ⚠️ Dažna klaida po duomenų migracijos:

- ❌ „Negaliu prisijungti prie admin panelės“
- ✅ Priežastis: **nėra superuser** arba **vartotojas neaktyvus**

---

## ✅ Patikrinti ar vartotojas egzistuoja (per `shell`)

```bash
python manage.py shell
```

```python
from django.contrib.auth.models import User
User.objects.all()
```

---

## 🧼 Patarimas: naudoti atskirą failą tik vartotojams

Tai leidžia lengviau valdyti ir atstatyti vartotojus be visų likusių duomenų.

---
