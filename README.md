<img src="custom_components/ere_report/brand/icon@2x.png" alt="" width="96" align="right">

# ERE Charging Report voor Home Assistant

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories/)
[![Home Assistant 2026.3+](https://img.shields.io/badge/Home%20Assistant-2026.3%2B-41BDF5.svg)](https://www.home-assistant.io/)
[![Release](https://img.shields.io/github/v/release/DannyOosterveer/ha-ere-report)](https://github.com/DannyOosterveer/ha-ere-report/releases)

Home Assistant-integratie die per kwartaal een rapport maakt van wat je laadpaal heeft geleverd,
bedoeld als bewijsstuk bij het inboeken van ERE's (emissiereductie-eenheden) via een
inboekdienstverlener.

Nieuw met ERE's? In het [stappenplan van De Groene Nerds](https://degroenenerds.nl/artikel/stappenplan-zo-verdien-jij-tot-honderden-euros-met-thuisladen-door-ere-certificaten/)
lees je wat ERE's zijn, wat je ermee kunt verdienen en hoe je de vergoeding krijgt.

*English summary: a Home Assistant custom integration that records EV charging sessions from any
cumulative kWh sensor and produces a quarterly xlsx/csv report for the Dutch ERE scheme. The
integration is available in Dutch and English; the report language is a setting (Dutch by default).*

## Lees dit eerst

- **Dit is geen koppeling met een inboeker.** Je krijgt een bestand dat je zelf uploadt.
- **Kies de sensor van de MID-meter in je laadpaal.** Voor particulieren eist de NEa een
  MID-gecertificeerde meter die in de laadpaal is geïntegreerd; zonder die meter kun je geen ERE's
  aanvragen. De integratie kan niet controleren welke meter een sensor uitleest.

## Wat het doet

- Volgt een oplopende kWh-sensor en legt elke laadsessie vast met tijd en meterstand bij start en stop.
- Maakt elk kwartaal automatisch het rapport en stuurt je een pushmelding; zie
  [Automatisch elk kwartaal](#automatisch-elk-kwartaal).
- Het rapport opent met de meterstand aan het begin en eind van het kwartaal; dat verschil is het
  getal dat je inboekt. De sessies zijn de onderbouwing.
- Elke afgenomen kWh komt in een sessie terecht, ook een korte start die de slimme aansturing
  meteen weer stopt. De som van de sessies is daardoor gelijk aan wat de meter aangeeft.
- Voor periodes vóór de installatie worden sessies gereconstrueerd uit de uurstatistieken van
  Home Assistant. Die sessies zijn op hele uren afgerond en als zodanig gemarkeerd.

## Installatie

### 1. Downloaden

Vereist Home Assistant 2026.3 of nieuwer.

**Home Assistant 2026.11 of nieuwer** heeft de Marketplace ingebouwd (Instellingen → Marketplace):

[![Open deze repository in de Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=DannyOosterveer&repository=ha-ere-report&category=integration)

**Oudere versies** gebruiken HACS:

[![Open deze repository in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=DannyOosterveer&repository=ha-ere-report&category=integration)

Klik op de knop; de repository opent in je eigen Home Assistant. Kies **Downloaden** en herstart
Home Assistant.

<details>
<summary>Werkt de knop niet?</summary>

Ga in HACS naar het menu (⋮) → **Aangepaste repositories**. Vul
`https://github.com/DannyOosterveer/ha-ere-report` in, kies type **Integratie** en klik op
**Toevoegen**. Zoek daarna "ERE Charging Report" en kies **Downloaden**.

</details>

### 2. Integratie toevoegen

[![Voeg de integratie toe aan Home Assistant](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=ere_report)

Klik op de knop, of ga naar Instellingen → Apparaten & diensten → Integratie toevoegen →
"ERE Charging Report".

Kies daarna de sensor met de meterstand van je laadpaal. De lijst toont sensoren die op een
laadpuntmeter lijken, ook losse kWh-meters (zoals een HomeWizard) met "auto", "car" of "ev" in de
naam. Staat jouw sensor er niet bij, kies dan "Andere sensor kiezen…" en daarna de sensor uit alle
energiesensoren.

In de volgende stap kun je je naam, adres, EAN-code en de gegevens van je laadpaal invullen. Dat
is allemaal optioneel: wat je leeg laat, komt niet op het rapport, en je kunt het later aanvullen
via Configureren. Het vermelden van de EAN-code en het serienummer maakt het rapport volledig, maar
is niet nodig om het in te dienen bij je inboekdienstverlener. Merk, type en serienummer worden overgenomen als Home Assistant ze van je
laadpaal kent. De EAN-code staat op je energienota, of zoek hem op met postcode en huisnummer op
[eancodeboek.nl](https://www.eancodeboek.nl).

De naam van het laadpunt op het rapport is de naam van het apparaat in Home Assistant. Hernoem je
het apparaat, dan krijgt het volgende rapport de nieuwe naam.

De sensor moet `device_class: energy` hebben en langetermijnstatistieken opbouwen
(`state_class: total_increasing`). Bij een Alfen met de Alfen Wallbox-integratie is dat
"Meter Reading" van de socket.

## Het rapport

Bestanden komen in `config/ere_reports/`, bijvoorbeeld `ere_laadpaal_2026_q3.xlsx` en `.csv`.
De map `www/` wordt bewust niet gebruikt: die is zonder inloggen bereikbaar en het rapport bevat je
adres en EAN-code. Om dezelfde reden kunnen alleen beheerders de rapporten zien en downloaden.

Je vindt de rapporten op drie plekken:

- **ERE-rapporten** in de zijbalk: alle rapporten met knoppen om ze te downloaden of te verwijderen,
  en per laadpunt een knop om een rapport voor een gekozen kwartaal te maken. De uitkomst of
  foutmelding verschijnt er direct onder. Een rapport opnieuw maken overschrijft het bestaande.
- **Meldingen** (het belletje): na elk rapport een melding met een link naar ERE-rapporten. Als het automatische
  kwartaalrapport mislukt, staat ook dat hier.
- **Logboek**: na elk rapport een regel als "heeft het rapport Q3 2026 gemaakt: 805,12 kWh,
  37 sessies", gekoppeld aan wie of wat het rapport startte.

| Tabblad | Inhoud |
| --- | --- |
| Samenvatting | Naam, adres, EAN, laadpaal, meterstand begin en eind, geleverde kWh, opmerkingen |
| Sessies | Per sessie: start, eind, duur, meterstand start en eind, kWh, opmerking |
| Maandtotalen | Per maand: aantal sessies en kWh, geteld in de maand waarin een sessie begint |

## Automatisch elk kwartaal

Op de eerste dag van een nieuw kwartaal om 09:00 maakt de integratie vanzelf het rapport over het
vorige kwartaal. Je krijgt dan:

- een pushmelding op je telefoon via de Home Assistant-app; tik erop om het rapport te downloaden;
- een melding onder het belletje in Home Assistant, met een link naar ERE-rapporten;
- een regel in het logboek.

Mislukt het rapport, dan krijg je daar op dezelfde manier een melding van.

Dit staat standaard aan. Uitzetten kan via Configureren → **Automatisch rapport elk kwartaal**.
Bij **Pushmelding naar** kies je welke telefoons de melding krijgen.

Het eerste automatische rapport komt aan het begin van het eerste nieuwe kwartaal na de
installatie. Een rapport over een eerder kwartaal maak je zelf, zie hieronder.

## Een rapport maken

- Knop "Rapport maken" op de pagina ERE-rapporten, voor elk kwartaal.
- Knop "Rapport vorig kwartaal maken" op het apparaat. Een knop in Home Assistant toont als status
  alleen het tijdstip waarop hij is ingedrukt; de uitkomst zie je in het logboek, bij de sensor
  "Laatste rapport" en in de melding. Gaat het mis, dan krijg je direct een foutmelding in beeld.
- Actie `ere_report.generate_report` met optioneel `year` en `quarter`. De actie geeft de
  bestandspaden en totalen terug, zodat je er een automatisering aan kunt hangen.
- Na elk rapport wordt de gebeurtenis `ere_report_generated` afgevuurd met dezelfde gegevens.

Een rapport over een kwartaal dat nog loopt, wordt als voorlopig gemarkeerd.

## Entiteiten

| Entiteit | Betekenis |
| --- | --- |
| Energie dit kwartaal | Meterstand nu min de meterstand aan het begin van het kwartaal |
| Sessies dit kwartaal | Aantal vastgelegde sessies |
| Energie laatste sessie | kWh van de laatste sessie, met start, eind en meterstanden als attributen |
| Sessie actief | Aan zolang er een sessie loopt |
| Laatste rapport | Tijdstip van het laatste rapport, met periode, kWh en sessies als attributen |

## Instellingen

Via "Configureren" pas je de rapportgegevens aan en stel je de sessiedetectie af:

- **Sessie beëindigen na** (standaard 15 minuten zonder verbruik). Zet dit hoger als je auto
  tussendoor lang pauzeert, bijvoorbeeld bij laden op zonnestroom.
- **Taal van het rapport**: Nederlands (standaard) of Engels. De bediening in Home Assistant volgt
  de taal van je Home Assistant.
- **Automatisch rapport elk kwartaal** (standaard aan): zie
  [Automatisch elk kwartaal](#automatisch-elk-kwartaal).
- **Pushmelding naar**: de telefoons die een melding krijgen als het kwartaalrapport automatisch is
  gemaakt (of als dat mislukt). Standaard alle telefoons van beheerders met de Home Assistant-app;
  alleen beheerders kunnen de rapporten openen. Vink alles uit als je geen meldingen wilt.

## Beperkingen

- Een sessie wordt herkend aan de meterstand, niet aan het insteken van de stekker. Eén laadbeurt
  met een lange pauze wordt twee sessies.
- Bidirectioneel laden wordt niet ondersteund; voor ERE telt alleen de netto geleverde kWh.
- Eén meter per laadpunt. Voor een laadpaal met twee sockets voeg je de integratie twee keer toe.
