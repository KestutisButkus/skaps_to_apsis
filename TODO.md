# TODO.md – Projekto plėtros ir tobulinimo planas

Šis planas skirtas **APSIS** sistemos refaktoringui, klaidų ištaisymui, +20 naujų vaizdų (views) funkcijų bei +10 naujų responsyvių šablonų diegimui. Visi darbai suskirstyti į nepriklausomus žingsnius su žymimaisiais langeliais `[ ]`.

---

## 1 Etapas: Kritinių klaidų taisymas ir finansinis saugumas

- [x] **1.1. Finansinių skaičiavimų suvienodinimas (ROUND_CEILING)**
  - [x] Faile `skaps/views/customer_or_group_data_views.py` pakeisti `round()` į `Decimal.quantize(Decimal("0.01"), rounding=ROUND_CEILING)`.
  - [x] Patikrinti, kad visur kainų dalijimas iš klientų skaičiaus naudotų `Decimal` ir nekiltų tipų nesuderinamumo klaidų.
- [x] **1.2. Mokėjimų balanso vientisumo užtikrinimas**
  - [x] Perkelti `Payments` balanso atnaujinimo logiką į modelio `save()` ir `delete()` metodus (arba servisą), kad trinant mokėjimą balansas automatiškai grįžtų į ankstesnę būseną.
- [x] **1.3. Sąskaitos istorinio balanso fiksavimas**
  - [x] Faile `skaps/services.py` (`process_order_creation`) užpildyti `order.balance` realia balanso reikšme prieš pridedant naują sąskaitos sumą (vietoje `balance=None`).
- [x] **1.4. Numatytosios Bootstrap temos atnaujinimas**
  - [x] Faile `base.html` pakeisti numatytąją Bootswatch temą iš `cerulean` į `Spacelab`.

---

## 2 Etapas: Kaskadinio chronologinio perskaičiavimo variklis

- [x] **2.1. Chronologinio perskaičiavimo serviso sukūrimas (`recalculation_service.py`)**
  - [x] Sukurti funkciją `recalculate_customer_timeline(customer_id: uuid.UUID, from_period: Period) -> None`.
  - [x] Užtikrinti, kad pakeitus/ištrynus tam tikro mėnesio rodmenis, vėlesnių mėnesių `previous_kwh` būtų atnaujinami pagal faktinę seką.
  - [x] Atlikti sąskaitų sumų (`total_price`, `pay`) ir bendro kliento balanso perskaičiavimą.
- [ ] **2.2. Grupės kaskadinis perskaičiavimas**
  - [ ] Sukurti funkciją `recalculate_group_timeline(group_id: uuid.UUID, from_period: Period) -> None`.
  - [ ] Užtikrinti kaskadinį grupės bendrojo skaitiklio rodmenų ir sąskaitų perskaičiavimą.
- [ ] **2.3. Baziniai testai skaičiavimams ir kaskadiniam varikliui**
  - [ ] Sukurti `skaps/tests/test_services.py` ir padengti testais `calculate_order_financials` bei kaskadinį perskaičiavimą.

---

## 3 Etapas: Vaizdų (Views) modulių išskaidymas ir naujos funkcijos (+20 views)

### Modulis A: Ataskaitos ir analitika (`skaps/views/reports_views.py`)
- [ ] **View 1:** `group_financial_summary_view(request, group_id)` – metinė/laikotarpio grupės pajamų, išlaidų ir skolų suvestinė.
- [ ] **View 2:** `debtors_report_view(request, group_id)` – skolininkų ataskaita su filtravimu pagal skolos dydį ir terminą.
- [ ] **View 3:** `consumption_analytics_view(request, group_id)` – elektros/vandens suvartojimo dinamika ir vidurkiai per periodus.
- [ ] **View 4:** `export_orders_csv_view(request, group_id, period_id)` – laikotarpio sąskaitų eksportas į CSV formatą.
- [ ] **View 5:** `export_payments_csv_view(request, group_id)` – mokėjimų registro eksportas į CSV formatą.

### Modulis B: Sąskaitų masinis valdymas ir spausdinimas (`skaps/views/invoice_batch_views.py`)
- [ ] **View 6:** `batch_invoices_print_view(request, group_id, period_id)` – visų grupės sąskaitų masinis spausdinimas viename puslapyje (A4 lapais).
- [ ] **View 7:** `batch_invoices_pdf_view(request, group_id, period_id)` – sąskaitų generavimas PDF formatu.
- [ ] **View 8:** `batch_send_invoices_email_view(request, group_id, period_id)` – sąskaitų automatinis siuntimas klientams el. paštu.
- [ ] **View 9:** `invoice_status_update_view(request, order_id)` – sąskaitos būsenos keitimas (išsiųsta, apmokėta, atšaukta).
- [ ] **View 10:** `invoice_duplicate_or_cancel_view(request, order_id)` – sąskaitos anuliavimas arba kreditinės sąskaitos išrašymas.

### Modulis C: Mokėjimų pažangus valdymas (`skaps/views/payment_advanced_views.py`)
- [ ] **View 11:** `import_bank_statement_view(request, group_id)` – banko išrašo (SEPA XML / CSV) įkėlimas ir automatinis susiejimas su klientais.
- [ ] **View 12:** `payment_receipt_view(request, payment_id)` – mokėjimo kvito peržiūra ir spausdinimas.
- [ ] **View 13:** `payment_refund_view(request, payment_id)` – permokos grąžinimo registravimas.
- [ ] **View 14:** `bulk_payment_entry_view(request, group_id)` – greitas kelių klientų grynųjų pinigų mokėjimų suvedimas vienoje lentelėje.

### Modulis D: Kliento savitarna ir istorija (`skaps/views/portal_views.py`)
- [ ] **View 15:** `customer_portal_dashboard_view(request)` – kliento asmeninis savitarnos skydelis (balansas, paskutinė sąskaita, pranešimai).
- [ ] **View 16:** `customer_meter_history_view(request)` – kliento asmeninė skaitiklio rodmenų istorija su suvartojimo diagrama.
- [ ] **View 17:** `customer_self_reading_entry_view(request)` – savarankiškas kliento rodmenų deklaravimas atidarytame periode.

### Modulis E: Periodų ir tarifų išplėtimas (`skaps/views/period_advanced_views.py`)
- [ ] **View 18:** `copy_prices_to_period_view(request, group_id, from_period_id, to_period_id)` – tarifų nukopijavimas iš ankstesnio periodo į naują.
- [ ] **View 19:** `close_period_view(request, group_id, period_id)` – periodo uždarymas/užrakinimas (apsauga nuo tolimesnio redagavimo).
- [ ] **View 20:** `audit_log_view(request, group_id)` – grupės veiksmų ir duomenų keitimo žurnalas (auditas).

---

## 4 Etapas: Nauji responsyvūs šablonai (+10 šablonų) ir lentelių modernizavimas

### Esamų šablonų modernizavimas (Kortelių pakeitimas lentelėmis)
- [ ] **4.1. `sub_templates/customers_list.html`:** Pakeisti kortelių tinklelio išdėstymą į kompaktišką `table table-hover table-striped table-sm` su būsenos žymekliais, skaitiklių rodmenimis ir veiksmais.
- [ ] **4.2. `sub_templates/orders_list_g.html`:** Paversti grupės sąskaitų peržiūrą į responsyvią lentelę su suminėmis eilutėmis.
- [ ] **4.3. `sub_templates/payments_list_g.html`:** Paversti mokėjimų sąrašą į aiškią finansinę lentelę su filtravimu pagal datą ir tipą.

### 10 naujų šablonų kūrimas
- [ ] **Template 1:** `templates/reports/debtors_report.html` – skolininkų suvestinės lentelė su perspėjimo lygiais (raudona/geltona) ir greitaisiais veiksmais.
- [ ] **Template 2:** `templates/reports/financial_summary.html` – grupės finansinės ataskaitos suvestinė (pajamų, mokesčių ir suvartojimo lentelės).
- [ ] **Template 3:** `templates/reports/consumption_analytics.html` – skaitiklių suvartojimo pokyčių lentelė ir palyginamoji statistika.
- [ ] **Template 4:** `templates/invoices/batch_print.html` – spausdinimui paruoštas visų grupės sąskaitų šablonas su puslapio lūžiais (`page-break-after: always`).
- [ ] **Template 5:** `templates/payments/bulk_payment_entry.html` – greito kelių mokėjimų įvedimo lentelė su dinaminiais laukais.
- [ ] **Template 6:** `templates/payments/import_statement.html` – banko išrašo įkėlimo ir atpažintų įrašų patvirtinimo sąsaja.
- [ ] **Template 7:** `templates/payments/payment_receipt.html` – atskiro mokėjimo patvirtinimo kvitas (spausdinimui).
- [ ] **Template 8:** `templates/portal/dashboard.html` – kliento savitarnos pagrindinis skydelis su responsyviais suvestinės blokais.
- [ ] **Template 9:** `templates/portal/meter_history.html` – kliento deklaruotų ir apskaitytų rodmenų lentelė per visus laikotarpius.
- [ ] **Template 10:** `templates/periods/period_closure_summary.html` – periodo uždarymo kontrolinė lentelė (sutikrinama ar visi klientai deklaravo rodmenis, ar išrašytos sąskaitos).

---

## 5 Etapas: Testavimas, patikra ir galutinis suderinimas

- [ ] **5.1. Pilnas modelių ir servisų testų paketas**
  - [ ] Parašyti testus finansiniam varikliui (`ROUND_CEILING`, PVM, paslaugų mokesčių paskirstymui).
  - [ ] Parašyti testus kaskadiniam rodmenų perskaičiavimui.
- [ ] **5.2. `manage.py check` ir kodo stiliaus patikra**
  - [ ] Užtikrinti, kad `python manage.py check` praeitų be perspėjimų (0 issues).
  - [ ] Patikrinti `python manage.py test` vykdymą.
- [ ] **5.3. Paskutinis dokumentacijos atnaujinimas**
  - [ ] Atnaujinti `PROJECT_STATE.md` su naujai sukurtais moduliais ir šablonais.
