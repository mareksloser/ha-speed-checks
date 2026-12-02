# Měření rychlosti – upozornění na měření v Home Assistantu

Uložíš plán měření rychlosti (např. od Městské policie Kladno) a ráno v den měření ti přijde upozornění přes [Notify Hub](https://github.com/mareksloser/ha-notify-hub).

- `speed_checks.add` – přidá seznam měření (duplicity se ignorují, záznamy starší než 7 dní se mažou)
- `speed_checks.clear` – smaže vše
- `speed_checks.send_today` – hned pošle dnešní upozornění (pro test)
- `calendar.mereni_rychlosti` – plán v kalendáři HA
- ranní upozornění v nastavený čas → `notify_hub.send` s tématem `mereni` a `tag: speed_checks`

## Instalace

HACS → *Custom repositories* → URL repa, kategorie *Integration* → restart. Pak *Nastavení → Zařízení a služby → Přidat integraci → Měření rychlosti* a zvol čas upozornění a téma.

V panelu Notify Hub si založ téma `mereni` (kdo ho dostává, priorita). Dokud téma neexistuje, zprávy jdou jako *Obecné*.

## Formát

```json
[
  {"date": "2026-12-01", "start": "07:30", "end": "08:15", "location": "Vrapice, u odborného učiliště"},
  {"date": "2026-12-02", "start": null, "end": null, "location": "Italská, kruhový objezd × Unhošťská"}
]
```

`start`/`end` jsou nepovinné (bez času = celodenní událost v kalendáři).

### Prompt pro AI

> Převeď tento seznam měření rychlosti do JSON pole objektů `{"date": "YYYY-MM-DD", "start": "HH:MM" | null, "end": "HH:MM" | null, "location": "..."}`. Jeden objekt na každé měření, lokalitu zachovej doslova, čas uváděj s úvodní nulou a v uvozovkách. Když čas chybí, dej null. Vrať jen JSON.

### Vložení

*Vývojářské nástroje → Akce → Měření rychlosti: Přidat měření* → do pole *Položky* vlož JSON od AI. Akce vrátí `{added, total}`.

Nebo v YAML:

```yaml
action: speed_checks.add
data:
  items: [ ...JSON od AI... ]
```

## Vývoj

```bash
python3 -m pytest tests/test_logic.py            # logika, bez Home Assistantu
pip install pytest-homeassistant-custom-component
python3 -m pytest                                 # včetně integračních testů
```

## Licence

MIT
