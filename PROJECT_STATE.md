# PROJECT_STATE.md – Dabartinis projekto žemėlapis ir būsena

Šiame dokumente pateikiama išsami esamos **APSIS** (buv. *SkAps*, `skaps_to_apsis`) sistemos architektūros apžvalga, modelių struktūra, maršrutai, šablonų sandara bei identifikuotos techninės skolos ir taisytinos vietos.

---

## 1. Projekto katalogų struktūra

```text
D:\SkapsAI/
├── .env / .env.example       # Aplinkos kintamieji (DEBUG, SECRET_KEY, DB nustatymai, paštas)
├── .venv/                    # Python 3.14 virtuali aplinka (Django 6.1.3)
├── db.sqlite3                # Vietinė SQLite duomenų bazė (vystymui)
├── manage.py                 # Django valdymo skriptas
├── prod_latest.json          # Duomenų bazės fixtūra / atsarginė kopija
├── requirements.txt          # Projekto priklausomybės (Django 6.1.3, psycopg2-binary, aiohttp ir kt.)
├── AGENTS.md                 # Nuolatinės taisyklės AI agentui
├── PROJECT_STATE.md          # Dabartinė projekto būsenos ataskaita
├── TODO.md                   # Plėtros darbų planas su žymimaisiais langeliais
│
├── skaps_project/            # Django projekto konfigūracinis paketas
│   ├── settings.py           # Pagrindiniai nustatymai (i18n lt-LT, Vilnius laiko juosta, DB, PWA)
│   ├── urls.py               # Šakninis maršrutizatorius (įtraukia skaps.urls ir pwa_webpush.urls)
│   ├── wsgi.py / asgi.py     # Serverio paleidimo taškai
│
└── skaps/                    # Pagrindinė Django aplikacija
    ├── models.py             # ORM modeliai (Period, Customer, Orders, Payments ir kt.)
    ├── services.py           # Finansinių skaičiavimų ir sąskaitų kūrimo logika
    ├── recalculation_service.py # Chronologinio kaskadinio perskaičiavimo variklis
    ├── forms.py              # Django formos su validacija ir stiliaus klasėmis
    ├── signals.py            # Signalai (snapshot'ai, vartotojo ištrynimas kartu su klientu)
    ├── apps.py               # Aplikacijos konfigūracija (SkapsConfig)
    ├── admin.py              # Django valdymo pulto (Admin) registracija
    ├── context_processors.py # Rolių ir temų konteksto procesoriai
    ├── urls.py               # Aplikacijos maršrutai (virš 40 URL taškų)
    │
    ├── views/                # Išskaidyti vaizdų (views) moduliai
    │   ├── all_customers_data_views.py       # Masinis visų grupės klientų rodmenų įvedimas ir peržiūra
    │   ├── customer_or_group_data_views.py   # Pavienio kliento / grupės rodmenų įvedimas
    │   ├── customer_views.py                 # Klientų CRUD operacijos ir profilio kūrimas
    │   ├── groups_views.py                   # Grupių CRUD operacijos
    │   ├── iban_views.py                     # Banko sąskaitų (IBAN) valdymas ir susiejimas
    │   ├── index_views.py                    # Pradinis nukreipimo vaizdas
    │   ├── main_views.py                     # Eksperimentinis Excel vaizdas
    │   ├── order_grid_views.py               # Data Grid sąrašas ir redagavimas (OrderDataGridView)
    │   ├── order_views.py                    # Sąskaitų peržiūra, grupės sąskaitų sąrašai
    │   ├── pay_views.py                      # Sąskaitos apmokėjimo suvedimo vaizdas
    │   ├── payment_views.py                  # Mokėjimų registravimas ir sąrašai
    │   ├── period_views.py                   # Apskaitos periodų kūrimas, sąrašas, trynimas
    │   ├── price_views.py                    # Tarifų (Prices) valdymas ir HTMX fragmentai
    │   └── user_views.py                     # Autentifikacija, slaptažodžio keitimas/atkūrimas, profilis
    │
    ├── utils/                # Pagalbinės bibliotekos ir dekoratoriai
    │   ├── decorators.py     # @permission dekoratorius, prieigos tikrinimas (RBAC/IDOR apsauga)
    │   ├── customer_user.py  # Kliento vartotojo paskyros generavimo logika
    │   ├── validators.py     # Sąskaitų serijos/numerio validatoriai ir slaptažodžio taisyklės
    │   └── tokens.py         # El. pašto patvirtinimo tokenų generatorius
    │
    ├── templatetags/         # Šablonų filtrai (custom_filters.py)
    │
    ├── tests/                # Automatiniai testai (test_balance_and_financials.py, test_theme.py, test_recalculation.py)
    │
    ├── templates/            # Pagrindiniai HTML šablonai
    │   ├── base.html         # Bazinė struktūra su navigacija, temų parinkikliu ir PWA
    │   ├── index.html        # Pradinis skydelis
    │   ├── order.html        # Sąskaitos faktūros peržiūros ir spausdinimo šablonas
    │   ├── customers.html    # Klientų valdymo puslapis
    │   ├── data_grid.html    # Administratoriaus duomenų tinklelis
    │   ├── registration/     # Prisijungimo ir slaptažodžio atkūrimo šablonai (12 failų)
    │   └── sub_templates/    # Moduliniai daliniai šablonai (31 failas)
    │
    └── static/               # Statiniai failai (CSS, piktogramos, JS)
```

---

## 2. Duomenų bazės modeliai (`models.py`)

Visi pagrindiniai modeliai paveldi iš `BaseModel` (`UUIDModel` + `TimestampedModel`), todėl naudoja `UUID` pirminius raktus bei automatinį laiko žymėjimą (`created_at`, `updated_at`).

1. **`Period`**: Apskaitos laikotarpis (`year`, `month`). Turi unikalumo apribojimą `('year', 'month')` ir chronologinį rikiavimą (`-year`, `-month`).
2. **`BankAccount`**: Banko rekvizitai (`bank_name`, `account_number` [unique], `account_owner`, `owner` [User]).
3. **`CustomersGroup`**: Vartotojų / skaitiklių grupė (bendrija, namas ar pastatas). Turi bendrą skaitiklio ID, tipą (`electronic`, `mechanical`, `other`), bendrą grupės balansą (`customers_group_balance`, `DecimalField(max_digits=20, decimal_places=2)`), susietas banko sąskaitas (M2M) ir administratorių (`created_by`).
4. **`CustomersGroupData`**: Grupės bendrojo skaitiklio rodmenys tam tikram laikotarpiui (`previous_kwh`, `new_kwh`). Unikali pora: `(customers_group, period)`.
5. **`Customer`**: Klientas (butas, sklypas, patalpos). Turi skaitiklio ID, tipą, asmeninį balansą (`customer_balance`), ryšį su `CustomersGroup`, bei pasirenkamą 1-to-1 ryšį su `django.contrib.auth.models.User` savitarnos prisijungimui.
6. **`CustomerData`**: Kliento individualaus skaitiklio rodmenys (`previous_kwh`, `new_kwh`, `period`). Unikali pora: `(customer, period)`.
7. **`Prices`**: Laikotarpio tarifai grupei (`kwh_price` su 6 skaičiais po kablelio, `price_service`, `price_additional`, `customers_group`, `period`).
8. **`Orders`**: Sugeneruota sąskaita. Fiksuoja rodmenų skirtumą, kainas, sumas (`total_price`), momentines kopijas (`customer_name_snapshot`, `group_name_snapshot`) ir unikalų numerį `invoice_number`. Modelyje perrašyti `save()` ir `delete()` metodai atlieka automatinį balanso koregavimą su `transaction.atomic()` ir `select_for_update()`.
9. **`Payments`**: Gautas apmokėjimas (`payment_date`, `paid`, `paid_type`, `customer`, `customers_group`, momentinės kopijos).
10. **`InvoiceSequence`**: Grupės sąskaitų serijos ir numerio skaitiklis (`prefix`, `value`), pvz., `AA-0001`.

---

## 3. Pagrindiniai maršrutai (`urls.py`)

Aplikacijoje aprašyti 38 maršrutai, suskirstyti į logines grupes:
- **Grupių valdymas:** `groups/`, `group/create/`, `groups/<group_id>/edit/`, `groups/<group_id>/delete/`
- **Klientų valdymas:** `groups/<group_id>/customers/`, `group/<group_id>/customer/create/`, `customer/<customer_id>/`, `customer/<customer_id>/edit/`, `customer/<customer_id>/delete/`
- **Rodmenų suvedimas:**
  - `groups/<group_id>/add-data/` (pavienis grupės arba kliento rodmuo)
  - `groups/<group_id>/all-customers/add-data/` (masinis rodmenų įvedimas visiems grupės klientams)
  - `groups/<group_id>/all-customers-data/preview/` (prieš-peržiūra ir patvirtinimas)
- **Sąskaitos ir atsiskaitymai:**
  - `orders/<order_id>/` (detali sąskaita)
  - `groups/<group_id>/orders/` ir `groups/<group_id>/orders/<period_id>/` (grupės sąskaitų suvestinė)
  - `pay/<order_id>/` (greitas sąskaitos apmokėjimas)
  - `customers/<customer_id>/payments/add/` ir `groups/<group_id>/payments/add/` (mokėjimų registravimas)
  - `customer/<customer_id>/payments/`, `customer/<customer_id>/orders/`
- **Laikotarpiai ir tarifai:** `periods/`, `periods/add/`, `groups/<group_id>/prices/`, `prices/<pk>/edit/`, HTMX fragmentai `fragment/prices/`
- **Banko sąskaitos:** `groups/<group_id>/bank-accounts/`, susiejimas / atrišimas
- **Autentifikacija ir profilis:** `login/`, `logout/`, `register/`, `activate/`, `password-change/`, `password-reset/`, `profile/`
- **Duomenų tinklelis:** `data-grid/`, `edit/<pk>/`

---

## 4. Šablonų architektūra

- **`base.html`:** Šakninis karkasas. Naudoja CDN Bootswatch temą (`spacelab` pagal nutylėjimą), Bootstrap 5.3 ir Bootstrap Icons. Užtikrina pranešimų (`messages`) atvaizdavimą, navigacijos meniu bei PWA palaikymą.
- **`sub_templates/` (Moduliniai daliniai šablonai):**
  - Šablonai suprojektuoti kaip įtraukiami blokai (`{% include "sub_templates/..." %}`).
  - Pavyzdžiai: `customer_head.html`, `group_head.html`, `orders_list_c.html`, `payments_list_c.html`, `prices_form.html`, `order_all.html`.
- **Dabartinė UI problema:** Daugelis šablonų (pvz., `customers_list.html`, `orders_list_g.html`) duomenis atvaizduoja Bootstrap kortelėse (`card`), o ne kompaktiškose lentelėse, todėl didesnėse grupėse naršymas tampa lėtas ir neergonomiškas.

---

## 5. Rastos potencialios klaidos ir tobulintinos vietos

1. **[IŠSPRĘSTA] Finansinių skaičiavimų neatitikimas (`customer_or_group_data_views.py`):**
   - Pašalinta standartinė `round(..., 2)` funkcija ir pakeista į `Decimal.quantize(Decimal("0.01"), rounding=ROUND_CEILING)`. Klientų skaičius ir kainų dalijimas suvienodintas naudojant griežtus `Decimal` tipus.
2. **[IŠSPRĘSTA] Kaskadinio chronologinio perskaičiavimo servisas (`recalculation_service.py`, 2.1 punktas):**
   - Sukurta funkcija `recalculate_customer_timeline(customer_id, from_period)`, kuri atlieka pilną atomišką kaskadinį perskaičiavimą: sinchronizuoja `CustomerData` rodmenis (`customer_previous_kwh_data` susiejamas su ankstesnio periodo `customer_new_kwh_data`), atnaujina vėlesnių periodų sąskaitų (`Orders`) rodmenis, perskaičiuoja sumas (`total_price`, `balance`, `pay`) naudojant `ROUND_CEILING` bei atnaujina bendrą kliento balansą (`customer_balance`). Sukurtas testų modulis `skaps/tests/test_recalculation.py`.
3. **[IŠSPRĘSTA] Mokėjimų ir sąskaitų balansų vientisumas (`models.py`, `payment_views.py`, `admin.py`):**
   - Sukurti `Payments.save()` ir `Payments.delete()` metodai su atominiu `select_for_update()` ir `update_fields=['customer_balance']`. Pašalintas rankinis balanso atnaujinimas vaizde `payment_views.py`. Užtikrintas teisingas balanso perskaičiavimas keičiant mokėjimo sumą, trynimo metu bei keičiant gavėją (klientą ar grupę). `PaymentsAdmin` papildytas saugiu masiniu trynimu `delete_selected_custom`.
4. **[IŠSPRĘSTA] Sąskaitos istorinio balanso fiksavimas (`services.py`, `models.py`):**
   - `process_order_creation` dabar fiksuoja tikrąjį kliento balansą `order.balance` prieš pridedant naujos sąskaitos sumą. `Orders.save()` taip pat turi apsaugą, užpildančią `self.balance` iš esamo kliento/grupės balanso, jei laukas nebuvo perduotas.
5. **Automatinių testų bazė (`skaps/tests/`):**
   - Sukurti testų moduliai `skaps/tests/test_balance_and_financials.py` (finansiniams skaičiavimams, balansų vientisumui) bei `skaps/tests/test_theme.py` (numatytosios `spacelab` temos konfigūracijai, atvaizdavimui ir konteksto procesoriams).
6. **[IŠSPRĘSTA] Numatytosios Bootstrap temos atnaujinimas (1.4 punktas):**
   - Numatytoji Bootswatch tema faile `base.html` (taip pat `order.html` ir `data_grid.html`) atnaujinta iš `cerulean` į `spacelab`. Padengta automatiniais testais `skaps/tests/test_theme.py`.
7. **Istoriniai pavadinimai:**
   - Projekte vis dar naudojamas pradinis paketo pavadinimas `skaps` bei statinių failų kelias `static/skaps/`.

### 2.2 punktas
- **Įgyvendinta** grupės kaskadinė perskaičiavimo funkcija `recalculate_group_timeline` (`skaps/recalculation_service_group.py`).
- **Testai** `skaps/tests/test_group_recalculation.py` patikrina du periodų perskaičiavimą, `ROUND_CEILING` kainų skaičiavimą ir galutinį grupės balanso atnaujinimą.
- `TODO.md` atnaujintas – punktas pažymėtas kaip įvykdytas.
