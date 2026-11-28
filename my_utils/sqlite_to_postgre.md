# 🧭 Django duomenų migracijos vadovas

Šis dokumentas padės migruoti visus Django duomenis (modelių schemas ir įrašus) iš SQLite į PostgreSQL arba kitą duomenų bazę.

---

## 1️⃣ Patikrink esamą sistemą

```bash
python manage.py check
python manage.py makemigrations
python manage.py migrate
```

Įsitikink, kad nėra klaidų, visi modeliai sukurti, o duomenys įrašyti.

---

## 2️⃣ Eksportuok visus duomenis

```bash
python manage.py dumpdata --natural-foreign --natural-primary --indent 2 > data.json
```

**Paaiškinimai:**
- `--natural-foreign`: konvertuoja susijusius objektus į natūralius rakto laukus (pvz., username vietoj ID).
- `--natural-primary`: pirminiai raktai įrašomi natūraliai.
- `--indent 2`: duomenys bus įskaitomi ir tvarkingai suformatuoti.

---

## 3️⃣ Atnaujink `settings.py` naudoti PostgreSQL

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'tavo_duomenu_baze',
        'USER': 'postgres',
        'PASSWORD': 'slaptazodis',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

> Jei dar neįdiegta PostgreSQL biblioteka:

```bash
pip install psycopg2-binary
```

---

## 4️⃣ Inicializuok naują PostgreSQL duomenų bazę

```bash
python manage.py migrate
```

Tai sukurs visas lenteles pagal tavo `models.py`.

---

## 5️⃣ Importuok duomenis

```bash
python manage.py loaddata data.json
```

> Jei gausi klaidą, susijusią su simbolių kodavimu (pvz., `UnicodeDecodeError`), atidaryk `data.json` redaktoriumi (Notepad++ arba VS Code) ir išsaugok kaip **UTF-8 (be BOM)**.

---

## 6️⃣ Patikrink, ar duomenys persikėlė

### Naudodamas shell:

```bash
python manage.py shell
```

```python
from tavo_aplikacija.models import Klientas
print(Klientas.objects.count())
```

### Arba naudok Django admin:

```url
http://127.0.0.1:8000/admin/
```

---

## 7️⃣ Papildomos komandos

### Išvalyti visus įrašus:

```bash
python manage.py flush
```

### Eksportuoti tik vieną modelį:

```bash
python manage.py dumpdata tavo_aplikacija.ModelName > model.json
```

---

## ✅ Santrauka

| Veiksmas                  | Komanda / Failas                         |
|---------------------------|------------------------------------------|
| Patikrinti projektą       | `python manage.py check`                |
| Eksportuoti duomenis      | `python manage.py dumpdata > data.json` |
| Pakeisti DB nustatymus    | `settings.py`                            |
| Inicializuoti PostgreSQL  | `python manage.py migrate`              |
| Importuoti duomenis       | `python manage.py loaddata data.json`   |
| Patikrinti rezultatus     | `/admin` arba `shell`                   |

---

## 🧠 Patarimai

- Jei turi UUID laukus ar nestandartinius raktus, rekomenduojama naudoti `--natural-primary`.
- Jei naudojai `default=uuid.uuid4`, įsitikink, kad migracija generuoja ID laukus teisingai.
- Visada laikyk atsarginę kopiją prieš bet kokią migraciją.

---