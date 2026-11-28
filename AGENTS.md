# AGENTS.md – Nuolatinės taisyklės ir gairės AI agentui

Šis dokumentas apibrėžia privalomas darbo taisykles, architektūrinius reikalavimus ir kokybės standartus dirbant su **APSIS** (buv. *SkAps*, `skaps_to_apsis`) projektu. Kiekvienas agentas ar kūrėjas privalo besąlygiškai vadovautis šiomis taisyklėmis.

---

## 1. Pagrindinės technologijos ir versijos

- **Programavimo kalba:** Python 3.14+
- **Karkasas:** Django 6.x (šiuo metu įdiegta Django 6.1.3)
- **Duomenų bazė:** PostgreSQL (gamybinėje ir testavimo aplinkose; palaikomas SQLite vietiniam greitam paleidimui per `USE_POSTGRES=False`)
- **Vartotojo sąsaja (UI):** Bootstrap 5 su **Flatly** tema (Bootswatch Flatly), Bootstrap Icons
- **Pagalbinės bibliotekos:** `django-widget-tweaks`, `pwa_webpush`, `python-decouple`, `psycopg2-binary`

---

## 2. Finansiniai skaičiavimai ir tipų saugumas

1. **Jokių `float` finansiniuose skaičiavimuose:**
   - Visi piniginiai vienetai, tarifai, paslaugų kainos, PVM ir rodmenų skirtumų skaičiavimai privalo būti atliekami **TIK** naudojant `decimal.Decimal`.
   - Draudžiama net tarpiniuose etapuose konvertuoti `Decimal` į `float`.
2. **Griežtas apvalinimas į didžiąją pusę (ROUND_CEILING):**
   - Visi galutiniai finansiniai apvalinimai atliekami pagal verslo taisyklę:
     ```python
     from decimal import Decimal, ROUND_CEILING

     total_price = exact_amount.quantize(Decimal("0.01"), rounding=ROUND_CEILING)
     ```
   - Draudžiama naudoti standartinę Python funkciją `round()`, nes ji naudoja bankinį apvalinimą (Round to Even).
3. **Griežti tipų aprašai (Type Hints):**
   - Visos naujos ir modifikuojamos funkcijos, metodai bei paslaugų sluoksnio moduliai privalo turėti pilnus tipų aprašus:
     ```python
     from decimal import Decimal
     from typing import Optional

     def calculate_order_total(
         old_kwh: int,
         new_kwh: int,
         kwh_price: Decimal,
         service_fee: Decimal = Decimal("0.00")
     ) -> Decimal:
         ...
     ```

---

## 3. Vartotojo sąsajos (UI / Šablonų) standartai

1. **Lentelės ir sąrašai vietoje kortelių:**
   - Duomenų atvaizdavimui (klientų sąrašams, rodmenų įvedimui, sąskaitoms, mokėjimams, kainoms) **griežtai naudoti `responsive` lenteles (`table table-hover table-striped table-sm`) arba tvarkingus sąrašus (`list-group`)**.
   - Vengti masyvių plytelių / kortelių (`cards` tinklelių), nes jos nepatogios greitam duomenų administravimui ir užima per daug ekrano vietos.
2. **Tema ir stilius:**
   - Numatytoji tema – **Flatly** (`https://cdn.jsdelivr.net/npm/bootswatch@5.3.0/dist/flatly/bootstrap.min.css`).
   - Užtikrinti pritaikymą mobiliesiems įrenginiams (`table-responsive`, aiškūs mygtukai, kompaktiški įvesties laukai).

---

## 4. Kaskadinio chronologinio perskaičiavimo logika

1. **Istorinių duomenų redagavimas:**
   - Redaguojant ar trinant ankstesnio laikotarpio (`Period`) rodmenis (`CustomerData`, `CustomersGroupData`), sąskaitas (`Orders`) ar kainas (`Prices`), **privaloma kaskadiškai perskaičiuoti vėlesnių laikotarpių pradinius rodmenis, sąskaitas bei galutinius balansus**.
2. **Atomumas ir užraktai:**
   - Visi perskaičiavimai ir balansų keitimai privalo vykti duomenų bazės transakcijoje (`@transaction.atomic` arba `with transaction.atomic():`) naudojant eilučių užrakinimą (`select_for_update()`).
3. **Mokėjimų ir sąskaitų balanso vientisumas:**
   - Kliento ar grupės balanso modifikavimas turi būti centralizuotas (modelio `save()`/`delete()` lygmenyje arba dedikuotame `services.py` sluoksnyje), užtikrinant, kad trynimo ar redagavimo atveju balansas niekada „nenuplauktų“.

---

## 5. Užduočių užbaigimo ir patikros reikalavimai

Po **kiekvienos** atliktos užduoties ar kodo pakeitimo agentas privalo atlikti šiuos žingsnius:
1. **Atnaujinti `PROJECT_STATE.md`:** užfiksuoti naujus maršrutus, modelių pokyčius, išspręstas problemas.
2. **Atnaujinti `TODO.md`:** pažymėti atliktus žingsnius `[x]` ir prireikus papildyti naujais.
3. **Paleisti sistemos patikrą:**
   ```bash
   python manage.py check
   ```
4. **Paleisti automatinius testus:**
   ```bash
   python manage.py test
   ```
   (Užtikrinti, kad nebūtų jokių klaidų ar perspėjimų).

---

## 6. Git ir versijavimo saugumo taisyklės

- **DRAUDŽIAMA automatiškai vykdyti `git push`** be aiškaus, išankstinio vartotojo patvirtinimo pokalbyje.
- `git commit` leidžiama daryti tik su aiškiomis, prasmingomis žinutėmis anglų kalba (laikantis Conventional Commits standarto, pvz.: `feat: ...`, `fix: ...`, `refactor: ...`).
