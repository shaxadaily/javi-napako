# Javi napako — sistem za prijavo okvar opreme (FRI)

## Kaj vsebuje

- **Javne strani** (brez prijave): domača stran, iskanje opreme, obrazec
  za prijavo napake (cilj QR kode), stran z zahvalo.
- **Strani za osebje** (zahtevana prijava, `is_staff=True`): nadzorna
  plošča s SVG zemljevidom po nadstropjih in seznamom odprtih prijav,
  **konstruktor nadstropij in sob** (klik in vlečenje po zemljevidu za
  risanje sob), upravljanje opreme (izbira sobe iz spustnega seznama),
  list za tiskanje nalepk s pravimi QR kodami.
- **Django administracija** (`/admin/`) za polno urejanje vseh podatkov
  (službe, kategorije, oprema, prijave).
- E-poštno obvestilo pristojni službi ob vsaki novi prijavi (`send_mail`).

## Namestitev (lokalno, za razvoj/testiranje)

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python manage.py migrate
python manage.py seed_demo       # napolni bazo z nekaj demo opreme in prijavami
python manage.py createsuperuser # ustvari uporabnika osebja (za prijavo)

python manage.py runserver
```


- Javna prijava napak: http://127.0.0.1:8000/prijava/
- Prijava osebja: http://127.0.0.1:8000/prijava-osebja/
- Nadzorna plošča: http://127.0.0.1:8000/nadzorna-plosca/
- Oprema in nalepke: http://127.0.0.1:8000/oprema/
- Django administracija: http://127.0.0.1:8000/admin/



## Kako deluje konstruktor nadstropij in sob

1. Na strani **Nadstropja in sobe** ustvariš nadstropje (npr. "Pritličje", "1. nadstropje").
2. Odpreš urejanje sob za to nadstropje — na zemljevidu **klikneš in povlečeš**, da narišeš pravokotnik sobe; ko spustiš miško, vnesi ime sobe in shrani.
3. Na strani **Oprema in nalepke** pri dodajanju opreme izbereš pravo sobo iz spustnega seznama.
4. Nadzorna plošča nato samodejno prikaže eno piko na sobo (ne na kos opreme), z zavihki za preklapljanje med nadstropji.

To zamenja prejšnji ročno narisan generični tloris — zdaj lahko poljubno število nadstropij in sob ustvariš in urejaš neposredno v aplikaciji, brez spreminjanja kode.

## Kako deluje QR koda

Vsak kos opreme dobi enolično oznako (`code`, npr. `P02-PROJ`). Stran
Stran `/oprema/` za vsak kos opreme na strežniku generira QR kodo (knjižnica
`qrcode`), ki kodira polni URL `https://tvoja-domena.si/prijava/P02-PROJ/`.
Ko uporabnik skenira nalepko, telefon odpre ta URL neposredno na obrazcu
za prijavo za ta konkretni kos opreme.




## Struktura projekta

```
javi_napako/
  manage.py
  config/            # nastavitve, glavni urls.py
  reports/           # aplikacija: modeli, pogledi, predloge, QR generator
    models.py        # Service, Category, Equipment, Report
    views.py
    forms.py
    qr.py            # generiranje QR kod (base64 PNG)
    urls.py
    admin.py
    management/commands/seed_demo.py
    templates/
  static/reports/css/style.css
  requirements.txt
```
