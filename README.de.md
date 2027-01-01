# Aquaterra Pilot

[![Release](https://img.shields.io/github/v/release/Teschler193/aquaterra-pilot?label=release)](https://github.com/Teschler193/aquaterra-pilot/releases) [![Tests](https://github.com/Teschler193/aquaterra-pilot/actions/workflows/tests.yml/badge.svg)](https://github.com/Teschler193/aquaterra-pilot/actions/workflows/tests.yml) [![Validate](https://github.com/Teschler193/aquaterra-pilot/actions/workflows/validate.yml/badge.svg)](https://github.com/Teschler193/aquaterra-pilot/actions/workflows/validate.yml) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](https://github.com/Teschler193/aquaterra-pilot/blob/main/LICENSE)

[English](https://github.com/Teschler193/aquaterra-pilot/blob/main/README.md) · **Deutsch**

**Ein Ort in Home Assistant für alles, was dein Aquarium, Paludarium oder Terrarium braucht:** Licht mit Sonnenauf- und -untergang, Pumpen und Filter, Lüfter, Heizung, Nebler, Sensoren, Warnungen aufs Handy und ein Logbuch für Fütterung, Wasserwechsel, Beigaben und Wasserwerte. Mit animierter Dashboard-Karte.

![Aquaterra-Pilot-Karte am Tag](https://raw.githubusercontent.com/Teschler193/aquaterra-pilot/main/docs/img/scene-day.png)

Du legst ein **virtuelles Becken** an, wählst die Module, die du hast, und ordnest deine eigenen Entitäten zu. Jede schaltbare oder messende Steckdose, jede Lampe, die Home Assistant kennt: keine bestimmten Marken, keine Zusatzhardware.

> **Stand: frühe Entwicklung (0.5.x).** Alles hier Beschriebene funktioniert, ist aber junge Software. Nach der Einrichtung ist der Schalter **Steuerung** aus, es wird also nichts geschaltet, bis du ihn einschaltest. Solange er aus ist, zeigt das Logbuch, was die Integration geschaltet *hätte*. So kannst du erst mit deinen bisherigen Automationen vergleichen.

📖 **[Anleitung](https://github.com/Teschler193/aquaterra-pilot/blob/main/docs/GUIDE.de.md):** wo du was findest, Klickwege mit Bildern und jedes Feld der Einrichtung erklärt.

## Inhalt
- [Funktionen](#funktionen)
- [Installation](#installation)
- [Erste Schritte](#erste-schritte)
- [Welche Lampe kann was](#welche-lampe-kann-was)
- [Dashboard-Karte](#dashboard-karte)
- [Steuerung und Warnungen](#steuerung-und-warnungen)
- [Neu in 0.4](#neu-in-04-futterautomat-wasserstand-co2-mondlicht-vorschau)
- [Heizungsstufen](#heizungsstufen)
- [Logbuch, Erinnerungen und Wasserwerte](#logbuch-erinnerungen-und-wasserwerte)
- [Aktionen](#aktionen)
- [Roadmap](#roadmap)
- [Mit KI gebaut](#mit-ki-gebaut)
- [Hilfe und Rückmeldungen](#hilfe-und-rückmeldungen)

## Funktionen
- **Licht:** Ein-/Ausschaltzeiten, Sonnenauf- und -untergang per Dimmen, Farbwelle von Rot nach Weiß, eigene Tagesfarbe (auch RGBW-Pflanzenmischungen), Tageshelligkeit und Zeiten als Entitäten, die du im Dashboard ändern kannst.
- **Licht-Steckdose:** bleibt immer an, damit eine Lampe, die hell startet, das Becken nie im Dunkeln flutet; Nacht und Mondlicht macht allein die Lampe *(0.4.5)*. Startet eine Lampe oder ihr Controller neu, bekommt sie ihren Stand nach Zeitplan noch einmal gesendet *(0.4.4)*. Überhitzungsschutz (Licht aus, wenn die Luft zu warm wird).
- **Pumpen und Filter:** beliebig viele Pumpen, dauerhaft oder im Intervall, Fütterungsmodus zum Pausieren, Leistungsüberwachung mit automatischem Neustart.
- **Heizung:** drei Stufen vom einfachen Schalter bis zur Temperaturregelung mit harter Abschaltung; Nachtabsenkung für Terrarien *(0.4.1)*.
- **Nebler und Lüfter:** Feuchtefenster für Tag und Nacht, maximale Laufzeit und Pause; Lüfter nach Feuchte oder Temperatur, mit Mindestzeiten, damit er nicht im Minutentakt schaltet *(0.5.2)*, oder mit **fester Laufzeit**, zum Beispiel 20 Minuten an und 60 aus, auch ohne Sensor *(0.5.3)*. Solange der Nebler läuft, ist der Lüfter aus *(0.4.7)*. Beide laufen auf Wunsch zusätzlich zu **festen Uhrzeiten** ein paar Minuten (zum Beispiel damit Moos im Landteil feucht bleibt und alle Pflanzen genug Wasser bekommen, dazu regelmäßig Frischluft gegen Schimmel), egal was der Sensor sagt. Optionaler Vorratssensor: Warnung und kein Nebel, solange der Vorrat leer ist *(0.4.1)*. Der Lüfter kann nach dem Nebeln warten, damit er den frischen Nebel nicht wegbläst *(0.4.2)*.
- **Wartung** *(0.4.3)*: ein Tipp vor der Reinigung oder dem Wasserwechsel, und Pumpen, Heizung, Nebler und Lüfter gehen 30 Minuten bis 4 Stunden lang nicht von selbst an; sie endet immer von selbst.
- **Warnungen:** Wasser- und Lufttemperatur, Luftfeuchte, ausgefallene oder stumme Sensoren, Wassersensoren, die sich widersprechen, eine Luftfeuchte, die sich nicht bewegt *(0.5.3)*, Geräte, die nicht erreichbar sind, aus bleiben oder keinen Strom ziehen. An die gewählten Handys, nach einer einstellbaren Verzögerung.
- **Läuft weiter, wenn etwas ausfällt** *(0.5.0)*: Ein einzelner falscher Wassersensor lässt das Becken weder überhitzen noch auskühlen, und ein Fehler in einem Teil hält die anderen nicht an.
- **Rechte der Benutzer** *(0.5.1)*: Wer in Home Assistant nur ansehen darf, kann das Becken nicht schalten und sein Logbuch nicht ändern.
- **Logbuch und Erinnerungen:** Futterplan, Wasserwechsel, Beigaben, Filterpflege, Wassertests mit Diagramm; Einträge lassen sich löschen und korrigieren.
- **Selbsttest:** prüft, ob jede Entität der Einrichtung existiert und antwortet. Nach einem Neustart wartet er, bis die Geräte wieder da sind *(0.4.10)*.
- **Dashboard-Karte:** animierte Beckenszene mit Nachtmodus, Knöpfen und Logbuch, richtet sich selbst ein.
- **Beckenseite in der Seitenleiste** *(0.4)*: jedes Becken auf einer eigenen Seite mit Karte, Warnungen und den neuesten Logbuch-Einträgen; seit 0.4.2 bearbeitbar wie jedes andere Dashboard.
- **Einrichtung nach Beckentyp** *(0.4)*: Aquarium, Paludarium und Terrarium haken die passenden Module vor, lassen unpassende weg und schlagen passende Startwerte vor.
- **Licht-Vorschau im Zeitraffer** *(0.4)*: der ganze Lichttag an den echten Lampen in einer Minute.
- **Mondlicht** *(0.4)*: ein schwaches Licht in der Nacht, an einer eigenen Lampe oder der Hauptlampe, zu eigenen Zeiten oder nach dem echten Mond.
- **Futterautomat** *(0.4)*: wird zu den Fütterungszeiten des Plans ausgelöst, Pumpen pausieren, Eintrag im Logbuch.
- **Wasserstand und Nachfüllen** *(0.4)*: Schwimmerschalter oder Pegelsensor, Nachfüllpumpe mit harten Grenzen, Überlauf- und Leckalarm.
- **CO2-Ventil** *(0.4)*: offen mit der Lichtzeit, nachts nie, optional mit pH-Grenze.
- **Vier Sprachen:** Deutsch, Englisch, Französisch und Niederländisch *(0.4.8)*. Korrekturen an den neuen Übersetzungen gern als [Issue](https://github.com/Teschler193/aquaterra-pilot/issues).
- **UVB-Lampe** *(0.4.1)*: zählt ihre Betriebsstunden und erinnert, wenn sie getauscht werden sollte.
- **Warme und kühle Seite** *(0.4.6)*: für Landtiere, eine Warnung, wenn sie sich nicht mehr aufwärmen oder abkühlen können, und ein Sensor für das Temperaturgefälle.

## Installation
Seit Home Assistant 2026.11 ist HACS eingebaut und heißt **Marketplace** (Einstellungen → Marketplace). Der Marketplace ist nur auf Englisch, deshalb stehen die Menünamen hier auf Englisch.

1. Im Marketplace **Custom repositories** öffnen, **Add from link** wählen und `https://github.com/Teschler193/aquaterra-pilot` eingeben.
2. **Aquaterra Pilot** installieren und Home Assistant neu starten.
3. Unter **Einstellungen → Geräte & Dienste → Integration hinzufügen** **Aquaterra Pilot** wählen.

**Beta-Versionen** (wie 0.4.0b2) werden nur angeboten, wenn für Aquaterra Pilot im Marketplace Beta-Versionen eingeschaltet sind (in HACS: *Redownload → Show beta versions*). Betas sind zum Testen da; lass die Steuerung erst einmal aus.

Bei Home Assistant vor 2026.11 nimmst du HACS: drei Punkte → Custom repositories → Typ "Integration". Unterstützt ab Version 2024.12.

**Manuell:** den Ordner `custom_components/aquaterra_pilot` in den Ordner `custom_components` deiner Home-Assistant-Konfiguration kopieren und neu starten.

## Erste Schritte
1. **Integration hinzufügen** und die Fragen zu deinen Modulen beantworten (Licht, Pumpen/Filter, Lüfter, Heizung, Nebler, Sensoren, Futterplan, Wasserwechsel, Beigaben, Wasserwerte, Filterpflege, Wasserstand / Nachfüllen, CO2, UVB-Lampe). Jedes Formular fragt nur, was zu deinen Geräten passt. Vor dem Speichern siehst du eine lesbare Zusammenfassung.
2. **Karte hinzufügen:** *Karte hinzufügen → Aquaterra Pilot*. Sie findet dein Becken selbst.
3. **Selbsttest ausführen** (`aquaterra_pilot.self_test`) und jede gemeldete fehlende oder nicht erreichbare Entität beheben. Er läuft auch nach jedem Start von selbst, sobald alle Geräte antworten, spätestens 15 Minuten nachdem Home Assistant gestartet ist.
4. **Ein paar Tage vergleichen.** Die Steuerung ist aus, deine alten Automationen laufen weiter. Das **Logbuch** der Karte listet, was Aquaterra Pilot geschaltet hätte, jede Änderung einmal.
5. **Umstellen.** Alte Automationen ausschalten, dann **Steuerung** einschalten. Nie beide dasselbe Gerät schalten lassen.

Alle Schritte, Felder und Klickwege erklärt die [Anleitung](https://github.com/Teschler193/aquaterra-pilot/blob/main/docs/GUIDE.de.md). Wie du bestehende Automationen ablöst, mit einer Tabelle typischer Werte, steht in [docs/MIGRATION.md](https://github.com/Teschler193/aquaterra-pilot/blob/main/docs/MIGRATION.md) (Englisch).

Später änderst du alles über **Konfigurieren** an der Integration: ein einzelnes Modul (oder die Warnungen) neu einrichten, Module an- oder abschalten oder neu anfangen, ohne den Rest zu verlieren. **Zeitplan** im selben Menü zeigt alle Zeiten des Beckens in einem Formular: Licht an und aus, Dauer von Sonnenauf- und -untergang, Tag und Nacht des Neblers, Pumpen-Intervalle, Fütterungszeiten und die Erinnerung zum Wasserwechsel.

## Welche Lampe kann was
Das Lichtmodul arbeitet in Stufen, damit es zu jeder Lampe passt. Den Lichttyp wählst du bei der Einrichtung; angeboten wird nur, was deine Lampe kann.

| Lichttyp | Beispiel | Was du bekommst |
|---|---|---|
| **1 – An/aus** | Smarte Steckdose, beliebiger Schalter | Licht zu festen Zeiten an und aus |
| **2 – Dimmbar** | Dimmbare LED, jede `light`-Entität mit Helligkeit | Dazu Sonnenauf- und -untergang als Helligkeitsrampe, Tageshelligkeit |
| **3 – Farbe / Weiß** | RGB, RGBW, Tunable White | Dazu eine Farbwelle bei Sonnenauf- und -untergang (Rot → Orange → Weiß), Tagesfarbe als Farbtemperatur oder eigene Mischung (z. B. Rot und Blau mit Weißkanal für Pflanzen) |
| **4 – Segmentiert** | WLED mit mehreren Segmenten | Wie Stufe 3, und mit Lichtwelle läuft der Sonnenaufgang in Farben über die Segmente |

**Weitere Optionen:**
- **Steckdose vor der Lampe** (optional, Lichttyp 2 bis 4; bei Typ 1 ist die Steckdose oder der Schalter selbst das Licht und wird zu den eingestellten Zeiten geschaltet): die Integration schaltet sie nie aus (seit 0.4.5), weil viele Lampen und Controller mit voller Helligkeit starten, sobald sie Strom bekommen. Dunkelheit und Mondlicht macht allein die Lampe. Ist die Steckdose aus (von Hand, nach einem Stromausfall), geht sie mit dem Licht wieder an, nie im Dunkeln; bis dahin gibt es kein Mondlicht. Geht die Steckdose aus und wieder an (Taste an der Steckdosenleiste, kurzer Stromausfall), bekommt die Lampe wieder den Zustand aus dem Zeitplan, sobald sie antwortet, auch das Mondlicht *(0.4.9)*. Antwortet die Lampe nicht, obwohl ihre Steckdose an ist, wird das gemeldet.
- **Nach einem Stromausfall:** stelle das *Verhalten nach Stromausfall* (Power-on behavior) der Steckdose auf *an* oder *vorheriger Zustand* und lass die Lampe dunkel starten, wenn sie das kann (WLED: Config → LED Preferences, *Turn LEDs on after power up/reset* ausschalten). Die Integration stellt dann zuerst jedes Segment ein und schaltet das Haupt-Licht zuletzt ein. Eine Lampe, die hell startet, wird ohne Überblenden sofort gedimmt, sobald Home Assistant sie erreicht. Jede Lampe und jedes Segment, das nach einem Neustart oder Update des Controllers wieder antwortet, bekommt seinen Stand nach Zeitplan noch einmal gesendet (seit 0.4.4).
- **Überhitzungsschutz** (braucht einen Lufttemperatursensor): liegt die Luft 2 Minuten über dem eingestellten Wert, geht das Licht aus, auch wenn es von Hand eingeschaltet wurde, und kommt 1 °C darunter wieder. Standardmäßig aus.

**Lichtwelle (optional, für jeden Lichttyp):** wähle unter **Lichtwelle** mehrere Lampen oder Segmente, in der Reihenfolge von links nach rechts. Sie gehen dann nacheinander an und aus statt alle zugleich:
- **An/aus** (Typ 1): die Lampen gehen beim Sonnenaufgang nacheinander an und beim Sonnenuntergang nacheinander aus (Dauer unter „Dauer Sonnenauf-/untergang“).
- **Dimmbar** (Typ 2): drei Helligkeitswellen laufen über die Lampen (schwach, halb, Tageshelligkeit).
- **Farbe/Weiß und segmentiert** (Typ 3 und 4): drei Farbwellen laufen über die Lampen oder Segmente: rot, dann warmes Orange, dann die Tagesfarbe. Jede Welle dauert ein Drittel des Sonnenaufgangs; der Sonnenuntergang läuft von rechts nach links zurück (abschaltbar).

Bei WLED wählst du das Haupt-Licht als **Licht** und die Segmente unter **Lichtwelle**; das Haupt-Licht geht mit voller Helligkeit an, die Segmente tragen die Farben. Bei mehreren einzelnen Lampen wählst du die erste als **Licht** und alle unter **Lichtwelle**. Ohne Lichtwelle lassen sich mehrere Lampen weiterhin in einer Home-Assistant-Lichtgruppe zusammenfassen.

Beispiel: ein Paludarium mit einem WLED-Streifen aus 8 Segmenten hinter einer smarten Steckdose, Lichttyp 4, Lichtwelle über Segment 1 bis 8, 60 Minuten Sonnenauf- und -untergang, als Tagesfarbe eine Pflanzenmischung aus Rot, Blau und 70 % Weiß.

**Im laufenden Betrieb:** jedes Becken mit Licht bekommt die Entitäten **Licht an** und **Licht aus** (Zeiten) und für dimmbare Lampen **Tageshelligkeit**. Änderungen im Dashboard oder per Automation gelten sofort. Helfer wie `input_datetime` oder `input_number` für das Licht brauchst du nicht mehr.

**Licht von Hand:** tippe in der Karte auf die Lampe (oder drücke **Licht umschalten**, oder rufe `aquaterra_pilot.light_toggle` auf). Ist das Licht an, geht es aus und bleibt aus bis zum nächsten „Licht an“ des Zeitplans. Ist es in der Lichtzeit aus, springt es dorthin, wo der Zeitplan gerade steht, zum Beispiel an die passende Stelle des Sonnenaufgangs. Außerhalb der Lichtzeit geht es mit Tagesfarbe und Tageshelligkeit an, bis zur nächsten Phase. **Licht: zurück zum Zeitplan** (Knopf, Karte oder `aquaterra_pilot.light_resume`) beendet das sofort, auch nachdem das Licht in einer anderen App geändert wurde. Knöpfe und Dienste gehen auch, wenn die Steuerung aus ist, weil du es ausdrücklich willst; das Antippen in der Karte ist dann gesperrt (siehe unten).

**Weißlicht und Pflanzenlicht:** Farblampen (Lichttyp 3 oder 4) mit eigener Tagesfarbe bekommen zwei zusätzliche Lichter, **Weißlicht** (der Weiß-Kanal von RGBW-Lampen) und **Pflanzenlicht** (die Farbkanäle, zum Beispiel Rot und Blau). Beide lassen sich einzeln schalten und dimmen, das Pflanzenlicht auch in eine andere Farbe stellen, im Dashboard, per Automation oder per Sprache, auch bei ausgeschalteter Steuerung. Mit Lichtwelle folgen alle Lampen oder Segmente. Eine Änderung zählt als Schalten von Hand: sie gilt bis zur nächsten Phase des Zeitplans oder bis **Licht: zurück zum Zeitplan**. Während der Zeitplan läuft, zeigen beide Lichter den Anteil an Weiß und Farbe, den die Lampe gerade hat.

Zusatzhardware wie ein ESP32 ist nicht nötig: Aquaterra Pilot nutzt nur Entitäten, die Home Assistant schon hat.

## Dashboard-Karte
Die Integration bringt die Karte `aquaterra-pilot-card` mit und lädt sie selbst (kein Ressourcen-Eintrag nötig). Hinzufügen über *Karte hinzufügen → Aquaterra Pilot*.

**Keine Entitäten eintragen nötig:** die Karte nimmt Licht, Pumpen, Lüfter, Heizung, Nebler und Sensoren aus der Einrichtung deines Beckens. Was du von Hand einträgst, hat Vorrang. Bei mehreren Becken `tank: <Name>` angeben (sonst das erste). Ein visueller Editor bietet die Entitäten in Auswahllisten an.

Die Szene zeigt nur, was du eingerichtet hast (Filter und Rohre, Luftpumpe mit Blasen, Lüfter, Heizung, Nebler). **Tippe ein Gerät in der Szene an**, um es zu schalten: die Lampe (siehe „Licht von Hand“ oben), Filter und Rohre, Luftpumpe, Lüfter, Heizung und Nebler. Um jedes Gerät liegt eine fingergroße Tippfläche, das klappt also auch auf Wand-Tablets und Handys. Solange die **Steuerung** aus ist, schalten Antippen der Szene und die Geräteknöpfe der Karte nichts; ein kurzer Hinweis sagt das. Erst die Steuerung einschalten oder eine **Wartung** starten. Unter dem Bild liegen die Knöpfe **Steuerung**, **Wartung**, **Logbuch** und, solange das Licht von Hand geschaltet ist, **Licht: Zeitplan**. Mit `buttons: all` bekommst du wie früher für jedes Gerät einen Knopf. Der Infokasten zeigt Wasser- und Lufttemperatur, Luftfeuchte und in einer kleineren Zeile die letzten Wasserwerte; ein Tipp auf einen Wert zeigt seinen Verlauf. Mit `water_values` wählst du, welche Werte dort stehen; die übrigen bleiben im Logbuch.

![Aquaterra-Pilot-Karte bei Nacht](https://raw.githubusercontent.com/Teschler193/aquaterra-pilot/main/docs/img/scene-night.png)

**Nachtmodus:** ist die Sonne unter (`sun.sun`), zeigt die Karte einen Nachthimmel und dunkelt die Szene ab. Mit `night: on` oder `night: off` erzwingst du es.

**Szene und Aussehen:** die Karte zeichnet die Szene, die zum Beckentyp aus der Einrichtung passt: Paludarium (Land und Wasser), Aquarium (Wasser bis oben, LED-Balken, Wurzel) oder Terrarium (kein Wasser, Wärmespot mit UVB-Röhre, Gitterdeckel, Fronttüren, Heizmatte). In einem Terrarium ohne Wassersensor fällt die Wasserzeile im Infokasten weg. Das Aussehen lässt sich im visuellen Editor oder mit diesen Optionen ändern; sie ändern nur das Bild, geschaltet wird nichts:
- `scene`: `auto` (nach Beckentyp), `paludarium`, `aquarium`, `terrarium`
- `lamp`: `auto`, `arch` (Bogenlampe), `bar` (LED-Balken), `pendant` (drei Hängeleuchten), `spot` (Wärmespot + UVB-Röhre)
- `fish`: beliebig aus `orange`, `yellow`, `neon` (kleiner Schwarm), `angel` (Skalar), `betta` (Kampffisch), `shrimp` (Garnelen) oder `none`; nicht gesetzt = Fische passend zur Szene
- `animal`: `auto`, `none`, `gecko`, `frog` (Terrarium und Landteil im Paludarium; im Terrarium standardmäßig ein Gecko)
- `tank_style`: `wood`, `white`, `black` (Farbe von Schrank und Rahmen)

![Aquarium-Szene](https://raw.githubusercontent.com/Teschler193/aquaterra-pilot/main/docs/img/scene-aquarium.png)
![Terrarium-Szene](https://raw.githubusercontent.com/Teschler193/aquaterra-pilot/main/docs/img/scene-terrarium.png)

Optionale Einstellungen (alle Entitätsnamen sind Beispiele, ersetze sie durch deine eigenen):

```yaml
type: custom:aquaterra-pilot-card
tank: Mein Becken                # nur bei mehreren Becken nötig
light: light.my_light            # überschreibt das Licht aus der Einrichtung
pump: switch.my_pump
heater: switch.my_heater
mister: switch.my_mister
water_temp: sensor.my_water_temperature
air_temp: sensor.my_air_temperature
humidity: sensor.my_air_humidity
tap: true                        # false = Antippen der Szene schaltet nichts
buttons: compact                 # compact | all | none (Knöpfe unter dem Bild)
water_values: [gh, kh, no3]      # Werte im Infokasten (nicht gesetzt = alle)
preview_button: true             # Knopf für die Licht-Vorschau zeigen (Standard: versteckt)
night: auto                      # auto | on | off
scene: auto                      # auto | paludarium | aquarium | terrarium
lamp: auto                       # auto | arch | bar | pendant | spot
fish: [neon, angel, shrimp]      # orange | yellow | neon | angel | betta | shrimp | none
animal: auto                     # auto | none | gecko | frog
tank_style: wood                 # wood | white | black
```

Ab Home Assistant 2026.11 wird die Karte auch als automatischer Abschnitt angeboten (*Abschnitt hinzufügen → Automatischer Abschnitt → Community-Abschnitte → Aquaterra Pilot*). Füllt sie dort nicht die ganze Breite, füge sie über *Karte hinzufügen* ein.

## Steuerung und Warnungen
Jedes Becken hat einen Schalter **Steuerung**. Nach der Einrichtung ist er aus. Warnungen und die Status-Sensoren (Problem, Lichtphase, Heizungszustand, Wassertemperatur) arbeiten auch dann.

Warnungen gehen nach der Alarmverzögerung (Standard 15 Minuten) an die gewählten Handys:
- Wassertemperatur zu niedrig oder zu hoch, Wassersensoren, die ausfallen, verstummen, einen unmöglichen Wert melden oder sich widersprechen,
- Lufttemperatur zu niedrig oder zu hoch, Luftfeuchte zu niedrig (Grenzen im Modul Sensoren, 0 = keine Warnung),
- warme Seite an Land am Tag zu kalt oder kühle Seite zu warm *(0.4.6, noch nicht an echter Hardware getestet)*. Beide Sensoren und Grenzen stehen im Modul Sensoren, 0 = keine Warnung; die warme Seite zählt ab einer Stunde nach dem Ende des Sonnenaufgangs bis zum Beginn des Sonnenuntergangs. Es wird nur gewarnt und nichts geschaltet,
- Wassertemperatur über einer Grenze, die du einstellst (Modul Sensoren, getrennt vom harten Notaus der Heizung),
- eine Pumpe, die Steckdose oder Lampe des Lichts, Heizung, Nebler oder Lüfter, die nicht erreichbar sind und nicht geschaltet werden können,
- Pumpen, Heizung oder Lüfter, die an sind, aber keinen Strom ziehen (ein Lüfter zählt erst, wenn seine Leistung schon einmal ein paar Minuten am Stück über der Grenze gemessen wurde; kleine Lüfter (und der kurze Ausschlag beim Anlaufen), die eine Steckdose nicht messen kann, lösen so nie einen Fehlalarm aus), ein Nebler, der die Feuchte nicht erreicht,
- eine Pumpe, die laufen soll, aber trotz Einschalten aus bleibt *(0.5.0)*,
- ein Nebler, der mehrmals läuft, ohne dass die Feuchte steigt *(0.5.0)*: Er macht Pause und versucht es alle 3 Stunden wieder,
- ein interner Fehler in einem Teil der Integration *(0.5.0)*: Alle anderen Geräte arbeiten weiter,
- eine Luftfeuchte, die sich 4 Stunden lang nicht ändert *(0.5.3)*: Wahrscheinlich ist der Sensor nass oder er hängt. Die Zeit steht im Modul Warnungen, 0 = aus,
- ein Lüfter, der 30 Minuten läuft, ohne dass die Feuchte sinkt *(0.4.7)*: Wahrscheinlich ist der Feuchtesensor nass oder defekt. Der Lüfter hält an, statt das Becken nach einem falschen Wert auszukühlen, und versucht es nach 3 Stunden wieder. Die Zeit steht in der Lüfter-Einrichtung, 0 = aus.

**Wassersensoren, die sich widersprechen** *(0.5.0)*: Weichen sie 2 °C oder mehr voneinander ab, nimmt die Heizung (Typ 3) nicht mehr den Mittelwert. Bei drei oder mehr Sensoren zählt die Mehrheit. Bei zweien richtet sie sich nach dem kälteren und geht an der Notabschaltung des wärmeren aus. So kann ein einzelner falscher Sensor das Becken weder überhitzen noch auskühlen lassen.

**Nach einem Neustart von Home Assistant** *(0.4.10)*: Andere Systeme wie Zigbee2MQTT brauchen oft ein paar Minuten länger als Home Assistant. Bis jedes Gerät des Beckens antwortet, höchstens 15 Minuten nach dem Start von Home Assistant, warten die Warnungen, dass etwas nicht erreichbar ist. Die Zeit ohne Antwort zählt weiter, ein echter Ausfall wird also direkt danach gemeldet. Die Steuerung wartet nicht, und Gefahren wie zu warmes oder zu kaltes Wasser oder ein Leck werden sofort gemeldet.

**Langsame Sensoren:** Ein Sensor, der nur bei einer Änderung meldet (oft stundenlang nichts), ist kein Fehler. Nach einem Tag Beobachtung bekommt jeder Sensor seine eigene Grenze für die Warnung „meldet keine Werte“: das Dreifache seiner längsten Pause der letzten 7 Tage (30 Minuten bis 24 Stunden). Bis dahin gilt die Grenze aus dem Modul Warnungen.

**Feste Zeiten für Nebler und Lüfter:** In der Einrichtung von Nebler und Lüfter trägst du Uhrzeiten wie `08:00, 12:00, 16:00` und eine Laufzeit ein. Zu diesen Zeiten läuft das Gerät, auch wenn der Sensor sagt, die Luft sei in Ordnung. Der Lüfter wartet, solange der Nebler läuft, und ein fester Lauf wird weder vom Feuchteziel noch von der maximalen Laufzeit gekürzt.

**Der Nebler hat Vorrang vor dem Lüfter** *(0.4.7)*: Sobald der Nebler läuft, geht der Lüfter aus und bleibt aus, bis der Nebler fertig ist, egal was der Sensor des Lüfters oder eine feste Zeit sagt. Auch ein von Hand eingeschalteter Lüfter geht gleich wieder aus. Wer den Nebler eingeschaltet hat, spielt keine Rolle. Der Rest eines festen Lüfterlaufs folgt nach dem Nebeln. Nur ein Lüfter ohne Sensor, ohne feste Zeiten und ohne feste Laufzeit wird nie geschaltet.

**Lüfter: feste Laufzeit, Mindestlaufzeit und Pause** *(0.5.2, Lüfter-Einrichtung)*: Bläst ein Lüfter auf seinen eigenen Sensor, schwankt der Wert innerhalb von ein, zwei Minuten stark. Damit die Steckdose nicht ständig schaltet, lässt die Sensor-Regel den Lüfter mindestens 5 Minuten laufen und danach mindestens 10 Minuten aus. Beides ist einstellbar, 0 = keine. Mit einer **festen Laufzeit** *(0.5.3)* (zum Beispiel 20 Minuten an, danach mindestens 60 aus) startet der Sensor den Lüfter nur, und allein die Uhr beendet den Lauf, auch wenn die Feuchte schon weit gesunken ist. Das geht auch ganz ohne Sensor: Dann wechseln sich Lauf und Pause ab. Während eines solchen Laufs und 5 Minuten danach startet die Feuchte den Nebler nicht *(0.5.4)*. Ein laufender Nebler, feste Zeiten und Sicherheitsabschaltungen warten nicht.

**Lüfter wartet nach dem Nebler** *(0.4.2, Lüfter-Einrichtung)*: Der Nebler selbst treibt die Feuchte über das *Lüfter an über* des Lüfters. Ohne Wartezeit springt der Lüfter darum gleich nach jedem Nebeln an und bläst den frischen Nebel weg. Mit *Sensor-Regel wartet nach dem Nebler* (Minuten, 0 = aus) gilt die Sensor-Regel erst wieder so lange, nachdem der Nebler ausgegangen ist. Seit 0.4.5 läuft die Wartezeit nach einem Neustart von Home Assistant weiter. Feste Lüfterzeiten sind davon nicht betroffen.

**Solange die Steuerung aus ist,** schreibt die Integration nur auf, was sie geschaltet hätte (Liste im Logbuch-Fenster der Karte, bleibt nach Neustarts erhalten, bis zu 2000 Einträge). Schalten durch andere Automationen pausiert dann nichts, die Liste lässt sich also mit einer bestehenden Automation vergleichen.

**Von Hand geschaltet:** schaltest du (oder eine andere App) eine Pumpe, die Heizung, den Lüfter, den Nebler oder die Steckdose des Lichts, lässt die Integration dieses Gerät eine Weile in Ruhe (**Von Hand ausgeschaltetes Gerät wieder einschalten nach…**, Modul Warnungen, Standard 30 Minuten). Ausnahme: Solange der Nebler läuft, geht der Lüfter gleich wieder aus. Ein ausgeschaltetes Gerät geht danach wieder an, und die Handys bekommen eine Meldung wie *»Pumpe« war 30 Minuten aus und wurde wieder eingeschaltet.* Für Wasserwechsel oder Reinigung nimm die **Wartung** (nächster Absatz). Für die Lampe selbst gilt „Licht von Hand“.

**Wartung** *(0.4.3)*: zum Filterreinigen, für einen Wasserwechsel oder andere Arbeiten am Becken. Tippe in der Karte auf **Wartung** und wähle 30 Minuten, 60 Minuten, 2 oder 4 Stunden (oder nimm den Schalter *Wartungsmodus* oder die Aktion `aquaterra_pilot.maintenance`).
- Bis zum Ende **gehen Pumpen, Heizung, Nebler und Lüfter nicht von selbst an**, auch Nachfüllen, CO2 und Futterautomat nicht. Was du ausschaltest, bleibt aus. **Das Licht ist nicht betroffen:** Es folgt seinem Zeitplan. Im Fenster steht jedes Gerät mit einem Schalter, und auch das Antippen im Bild geht, selbst bei ausgeschalteter Steuerung.
- **Ausschalten geht weiter:** Notabschaltung und Zieltemperatur der Heizung, Grenzen von Nebler, Nachfüllen und CO2.
- **Sie endet immer von selbst,** auch nach einem Neustart von Home Assistant. Fünf Minuten vorher bekommen die Handys eine Meldung, damit du prüfen kannst, ob die Heizung wieder unter Wasser ist, oder verlängern kannst. Danach läuft alles wieder nach der Einrichtung.
- **Warnungen** zu ausgeschalteten oder ausgesteckten Geräten und Sensoren pausieren, danach noch für die Dauer der Alarmverzögerung. Lecks, zu große Wärme und ein zu niedriger pH-Wert werden weiter gemeldet.
- **Bei ausgeschalteter Steuerung** würde niemand etwas wieder einschalten. Deshalb gehen am Ende die Pumpen wieder an, die beim Start liefen; alles andere bleibt, wie es ist.

Die Entitäten der Integration haben eine Entitätskategorie, damit Home Assistant sie nicht automatisch an Alexa, Google oder Assist gibt.

## Neu in 0.4: Futterautomat, Wasserstand, CO2, Mondlicht, Vorschau
Alles davon ist aus, bis du es einrichtest. Ein Becken, das es nicht nutzt, verhält sich genau wie vorher.

> **Noch nicht an echter Hardware getestet:** Wasserstand / Nachfüllen / Leckalarm, das CO2-Ventil, der Vorratssensor des Neblers, die UVB-Betriebsstunden und die Nachtabsenkung für Terrarien sind gebaut und mit Simulationen getestet (Sensorausfall, Unsinnswerte, Neustart mitten im Nachfüllen), aber noch nicht mit einer echten Nachfüllpumpe, einem Lecksensor oder einer CO2-Anlage. Wenn du so etwas hast, probiere es bitte vorsichtig aus und erzähl uns in einem [Issue](https://github.com/Teschler193/aquaterra-pilot/issues), wie es lief.

- **Beckentyp** entscheidet, was die Einrichtung anbietet: kein Nebler beim Aquarium, kein Wasserwechsel, keine Wasserwerte und kein CO2 beim Terrarium, Luftfeuchte nur, wo sie passt. Startwerte folgen dem Typ (eine Terrarium-Heizung beginnt zum Beispiel bei 25 bis 27 °C). Was du schon eingerichtet hast, bleibt immer. Den Typ änderst du später unter **Konfigurieren → Beckentyp ändern**.
- **Futterautomat** (Modul Futterplan, optionales Feld): ein `switch`, `button`, `input_button` oder `script`. Zu jeder Fütterungszeit wird er höchstens einmal ausgelöst, nur in den 15 Minuten danach, nie an einem Fastentag des Plans und nicht, wenn in der Stunde davor schon von Hand gefüttert wurde. Ein Schalter geht nach den eingestellten Sekunden wieder aus (Standard 3). Die dafür markierten Pumpen pausieren (Fütterungsmodus), und das Logbuch bekommt einen Eintrag. Antwortet der Automat nicht, kommt eine Warnung aufs Handy und danach die normale Fütterungserinnerung. Bei ausgeschalteter Steuerung notiert das Logbuch nur, dass er gefüttert hätte.
- **Wasserstand und Nachfüllen** (Modul *Wasserstand / Nachfüllen*): ein Schwimmerschalter (du wählst, welcher Zustand „niedrig“ bedeutet) oder ein Pegelsensor mit Zahl (*nachfüllen unter*, *voll ab*). Die Nachfüllpumpe läuft nur, solange der Pegelsensor antwortet und niedrig meldet, nachdem der Pegel eine Minute lang niedrig war, höchstens die eingestellten Sekunden je Füllung (Standard 60) und je Tag (Standard 300), mit Pause zwischen zwei Füllungen (Standard 30 Minuten). Erreicht eine Füllung ihr Maximum, ohne dass der Pegel steigt, meldet der Überlaufsensor oder ein Lecksensor Nässe, geht die Pumpe sofort aus und Nachfüllen bleibt gesperrt, bis du **Nachfüllen freigeben** drückst. Diese Grenzen gelten auch, wenn die Pumpe von Hand eingeschaltet wurde. Ohne Pumpe bekommst du nur die Warnungen.
- **CO2-Ventil** (Modul *CO2*): öffnet die eingestellten Minuten vor Licht an (Standard 60) und schließt die eingestellten Minuten vor Licht aus (Standard 60), nachts nie. Es folgt den Lichtzeiten, auch wenn du sie im Dashboard änderst. Mit pH-Sensor schließt es zusätzlich unter der pH-Grenze (Standard 6,6) und öffnet erst ab 0,2 darüber wieder; ein pH-Sensor ohne gültigen Wert hält es zu.
- **Mondlicht** (Licht-Einrichtung, optional): eine eigene Lampe oder Steckdose, ein WLED-Segment, das nicht zur Welle gehört, oder die Hauptlampe selbst, wenn sie dimmbar ist und keine Lichtwelle hat. **Mondlicht läuft** legt fest wie: *eigene Zeiten* (Standard 20:30 bis 23:00), *echter Mond* (an, solange der echte Mond am Home-Assistant-Standort über dem Horizont steht; bei Vollmond die eingestellte Helligkeit, bei schmalerem Mond dunkler, bei Neumond dunkel) oder *aus*. **Mond wandert über die Lichtwelle** (braucht eine Lichtwelle) lässt eine Lampe bzw. ein Segment der Welle den Mond zeigen, das von der ersten zur letzten wandert, zwischen Mondauf- und -untergang (bzw. durch die eigenen Zeiten); bei WLED bleibt der Hauptschalter dafür an. Eigene Helligkeit (Standard 5 %) und Farbe, blendet weich ein und aus, nur solange das Tageslicht aus ist, und geht mit dem Überhitzungsschutz aus oder wenn das Licht von Hand ausgeschaltet wurde.
- **Licht-Vorschau im Zeitraffer:** die Taste *Licht-Vorschau (Zeitraffer)* oder die Aktion `aquaterra_pilot.light_preview` spielen dunkel, Sonnenaufgang mit Welle, Tag, Sonnenuntergang und dunkel an den echten Lampen ab (Standard 60 Sekunden, 20 bis 600). Ist Mondlicht eingerichtet, endet die Vorschau mit dem Mond: Er wandert einmal über die Welle, oder die Mondlampe leuchtet kurz. Einen Knopf **Vorschau** zeigt die Karte nur mit der Kartenoption `preview_button: true`. Das geht auch bei ausgeschalteter Steuerung: Die Lampen werden vorher gesichert und danach zurückgestellt. **Stopp** oder **Licht: Zeitplan** beendet sie; der Überhitzungsschutz gewinnt immer.
- **Wasservorrat des Neblers** *(0.4.1, Nebler-Einrichtung, optional)*: ein Schwimmerschalter (du wählst, welcher Zustand „leer“ bedeutet) oder ein Füllstandssensor mit Zahl (*leer unter*). Eine Minute leer: Warnung, der Nebler geht aus und bleibt aus, auch zu festen Zeiten und wenn er von Hand eingeschaltet wird, bis wieder Wasser drin ist.
- **UVB-Lampe** *(0.4.1, Modul UVB-Lampe; nicht beim Aquarium)*: ein Schalter oder Licht. Zählt die Stunden, die sie an ist (bleibt über Neustarts erhalten), und warnt, wenn die eingestellte Grenze erreicht ist (Standard 3000 Stunden; UVB-Lampen verlieren den Großteil ihres UVB lange bevor sie dunkel werden, beachte die Angabe des Herstellers). Für eine Lampe, die nicht neu ist, trägst du die bisherigen Stunden ein. **UVB-Lampe getauscht** startet die Zählung neu und schreibt es ins Logbuch. Der Sensor *UVB-Lampe Stunden* zeigt den Stand.
- **Nachtabsenkung** *(0.4.1, Heizungsstufe 3, nur Terrarium)*: im eingestellten Nachtfenster (Standard 22:00 bis 07:00) liegen *an unter*, *aus ab* und *Alarm unter* um die eingestellten Grad tiefer (höchstens 5 °C, Standard aus). Hart AUS bleibt gleich. Nie für Wasser: Aquarien und Paludarien halten ihre Wassertemperatur konstant.
- **Beckenseite:** *Aquaterra* in der Seitenleiste zeigt jedes Becken mit seiner Karte (alle Knöpfe), den aktuellen Warnungen, den neuesten 20 Logbuch-Einträgen (bei ausgeschalteter Steuerung: was sie geschaltet hätte). Mehrere Becken bekommen Reiter.
- **Beckenseite bearbeiten** *(0.4.2)*: Stift oben rechts, dann **Kontrolle übernehmen**. Ab da ist es dein eigenes Dashboard: beliebige Karten hinzufügen, vorhandene verschieben oder entfernen, Ansichten ergänzen. Die Kästen sind normale Karten (*Aquaterra Pilot*, *Aquaterra Warnungen*, *Aquaterra Logbuch*) und funktionieren auch auf jedem anderen Dashboard. Zum Bearbeiten braucht es ein Administrator-Konto. Nach dem Übernehmen erscheinen später eingerichtete Becken nicht mehr von selbst. Zurück zur automatischen Seite: *Bearbeiten → ⋮ → Raw-Konfigurationseditor* öffnen und alles ersetzen durch:

  ```yaml
  strategy:
    type: custom:aquaterra-pilot
  ```

## Heizungsstufen
1. **Nur an/aus.** Hält die Steckdose dauerhaft an; die Heizung regelt mit ihrem eigenen Thermostat.
2. **Mit Leistungsmessung.** Erkennt zusätzlich eine Heizung, die an ist, aber keinen Strom zieht (defekt oder Thermostat ausgelöst).
3. **Mit Temperatursensor und harter Abschaltung.** Schaltet nach Wassertemperatur (mehrere Sensoren werden gemittelt, solange sie sich einig sind, siehe [Steuerung und Warnungen](#steuerung-und-warnungen)), hart aus über einer Grenze, Warnungen darunter und darüber. Fällt einer von mehreren Sensoren aus oder meldet er einen unmöglichen Wert (unter 0 oder über 50 °C, etwa die 85 °C oder -127 °C, die manche Sensoren bei einem Fehler senden), wird er weggelassen: Die Heizung regelt mit den übrigen Sensoren normal weiter und du bekommst eine Warnung. Erst wenn länger als die Alarmverzögerung kein Sensor einen brauchbaren Wert liefert, geht die Heizung aus, mit einem Alarm, sofort das Wasser zu prüfen. Ein träger Sensor, der nur bei einer Änderung sendet, zählt nie als ausgefallen. Der eigene Thermostat der Heizung bleibt die letzte Sicherung.

## Logbuch, Erinnerungen und Wasserwerte
Der Knopf **Logbuch** auf der Karte öffnet einen Dialog für Fütterung, Wasserwechsel, Beigaben, Wasserwerte und Notizen.

- **Erinnerungen** gehen einmal am Tag an die gewählten Handys, bis erledigt: Fütterung zu den eingestellten Zeiten (Wochenplan), Wasserwechsel nach dem Intervall (mit Litern, wenn das Beckenvolumen bekannt ist), Beigaben und Wassertests nach ihrem Intervall.
- **Filterpflege:** lege jeden Filter mit Namen (zum Beispiel Außenfilter, Bachlauf) und Reinigungsintervall an. Ist einer fällig, kommt eine Erinnerung; **Filter gereinigt: <Name>** im Logbuch-Dialog startet das Intervall neu.
- **Wasserwerte:** GH, KH, pH, Nitrit, Nitrat, Ammonium und mehr, als Zahl oder über die Farbfelder eines typischen Teststreifens (ungefähr; maßgeblich ist die Farbkarte deiner Packung).
- **Verlauf:** jeder gemessene Wert bekommt einen Sensor (z. B. `sensor.my_tank_gh`). Ein Tipp auf den Wert in der Karte zeigt ein Diagramm aller Tests. Diese Sensoren haben bewusst keine Home-Assistant-Langzeitstatistik, weil die sich nicht nachträglich korrigieren lässt; das Diagramm passt immer zum Logbuch.
- **Löschen und korrigieren:** jeder Eintrag hat einen Löschknopf (zweimal tippen). Wassertests lassen sich mit dem Stift korrigieren; ein leeres Feld entfernt den Wert.
- **Temperatur und Luftfeuchte:** ein Tipp im Infokasten öffnet den Home-Assistant-Dialog des Sensors mit seinem Verlauf.
- **Vergleichsmodus:** solange die Steuerung aus ist, listet das Logbuch zusätzlich, was geschaltet worden wäre.

## Aktionen
| Aktion | Was sie tut |
|---|---|
| `aquaterra_pilot.self_test` | Prüft jede Entität der Einrichtung und schreibt das Ergebnis ins Logbuch |
| `aquaterra_pilot.feeding_mode` | Pausiert die dafür markierten Pumpen (Standard 10 Minuten); sie starten von selbst wieder |
| `aquaterra_pilot.maintenance` | `minutes` lang (5 bis 240, Standard 60) gehen Pumpen, Heizung, Nebler und Lüfter nicht von selbst an; `enabled: false` beendet es sofort |
| `aquaterra_pilot.light_toggle` | Licht von Hand: aus, wenn es an ist; wenn es aus ist, zurück zum Zeitplan (in der Lichtzeit) oder an (außerhalb) |
| `aquaterra_pilot.light_resume` | Licht sofort wieder nach Zeitplan (beendet auch eine Licht-Vorschau) |
| `aquaterra_pilot.light_preview` | Lichttag im Zeitraffer an den echten Lampen (`seconds`, 20 bis 600, Standard 60) |

**Wer sie benutzen darf** *(0.5.1)*: alle, die den Schalter **Steuerung** des Beckens bedienen dürfen. Benutzer der Gruppe *Nur lesen* können alles ansehen, aber nichts schalten und das Logbuch nicht ändern. Einrichten kann nur ein Administrator.

## Roadmap
Im Moment geht Zuverlässigkeit vor: Aquaterra Pilot soll ein Becken mindestens so verlässlich steuern wie gut erprobte selbstgebaute Automationen, bevor neue Funktionen kommen. Jede geplante Funktion ist ein [Issue mit dem Label roadmap](https://github.com/Teschler193/aquaterra-pilot/issues?q=is%3Aissue+is%3Aopen+label%3Aroadmap), markiert mit Beckentyp und Priorität (P2 = als Nächstes, P3 = später). Kommentare und Stimmen dort helfen bei der Reihenfolge. Die Issues sind auf Englisch.

- **Geplant für [0.6.0](https://github.com/Teschler193/aquaterra-pilot/milestone/2), Landteil und Terrarium:** [mehrere Heizungen](https://github.com/Teschler193/aquaterra-pilot/issues/15), [getrennte Lampen für Tageslicht, Wärmespot und UVB](https://github.com/Teschler193/aquaterra-pilot/issues/20).
- **[Später](https://github.com/Teschler193/aquaterra-pilot/milestone/3), für Landtiere:** [Futtertiere, Häutungen, Gewicht](https://github.com/Teschler193/aquaterra-pilot/issues/25), [Winterruhe](https://github.com/Teschler193/aquaterra-pilot/issues/26).
- **Erledigt mit 0.5.4:** Die Feuchteregel des Neblers wartet auf einen Lüfterlauf mit fester Laufzeit.
- **Erledigt mit 0.5.3:** feste Laufzeit für den Lüfter, auch ohne Sensor, und eine Warnung bei einem Feuchtewert, der sich stundenlang nicht ändert.
- **Erledigt mit 0.5.2:** Der Lüfter schaltet nicht mehr im Minutentakt an und aus.
- **Erledigt mit 0.5.1:** Sicherheitsprüfung: Rechte der Benutzer und Grenzen für alle Eingaben.
- **Erledigt mit 0.5.0:** sicherer, wenn ein Sensor, ein Gerät oder ein Teil der Integration ausfällt.
- **Erledigt mit 0.4.10:** Selbsttest und Warnungen warten nach einem Neustart, bis die Geräte antworten.
- **Erledigt mit 0.4.9:** Mondlicht und Tageslicht kommen zurück, wenn die Licht-Steckdose kurz aus war.
- **Erledigt mit 0.4.8:** [Französisch und Niederländisch](https://github.com/Teschler193/aquaterra-pilot/issues/27).
- **Erledigt mit 0.4.7:** Der Nebler hat Vorrang vor dem Lüfter, und der Lüfter hält an, wenn sein Feuchtesensor nass ist.
- **Erledigt mit 0.4.6:** [warme und kühle Seite](https://github.com/Teschler193/aquaterra-pilot/issues/22).
- **Erledigt mit 0.4.2 bis 0.4.5:** bearbeitbare Beckenseite, Wartung und ein Licht, das nach einem Neustart seines Controllers zurückfindet und das Becken nie im Dunkeln flutet.
- **Erledigt mit 0.4.1:** [Betriebsstunden der UVB-Lampe](https://github.com/Teschler193/aquaterra-pilot/issues/21), [Nachtabsenkung für Terrarien](https://github.com/Teschler193/aquaterra-pilot/issues/23), [Nebeln zu festen Zeiten mit Vorrats-Warnung](https://github.com/Teschler193/aquaterra-pilot/issues/24), [Beckentyp steuert die Einrichtung](https://github.com/Teschler193/aquaterra-pilot/issues/11), [Licht-Vorschau im Zeitraffer](https://github.com/Teschler193/aquaterra-pilot/issues/13), [eigene Dashboard-Seite](https://github.com/Teschler193/aquaterra-pilot/issues/14), [CO₂-Ventil nach Lichtzeiten](https://github.com/Teschler193/aquaterra-pilot/issues/16), [Wasserstand und Nachfüllung mit Leck-Alarm](https://github.com/Teschler193/aquaterra-pilot/issues/17), [Futterautomat](https://github.com/Teschler193/aquaterra-pilot/issues/18), [Mondlicht](https://github.com/Teschler193/aquaterra-pilot/issues/19).

Was jede Version geändert hat, steht im [CHANGELOG](https://github.com/Teschler193/aquaterra-pilot/blob/main/CHANGELOG.md) (Englisch). Ideen und Wünsche gern als [Issue](https://github.com/Teschler193/aquaterra-pilot/issues).

## Mit KI gebaut
Dieses Projekt ist "vibe-coded": der Maintainer beschreibt, was gebraucht wird, und testet es an einem echten Paludarium; den Code schreibt der KI-Assistent Claude (Anthropic). Jede Änderung läuft vor dem Release durch automatische Tests und die Prüfungen von Home Assistant und Marketplace. Trotzdem: Steuerung erst aus lassen und das Logbuch mit dem vergleichen, was dein Becken tut.

## Hilfe und Rückmeldungen
- Du findest etwas nicht oder etwas klappt nicht? Schau zuerst in die [Anleitung](https://github.com/Teschler193/aquaterra-pilot/blob/main/docs/GUIDE.de.md#wenn-etwas-nicht-klappt).
- Fehler gefunden oder einen Wunsch? Öffne ein [Issue](https://github.com/Teschler193/aquaterra-pilot/issues). Bitte ohne persönliche Daten wie echte Entitäts-IDs oder Handynamen.
- Sicherheitslücke gefunden? Bitte vertraulich melden, siehe [SECURITY.md](https://github.com/Teschler193/aquaterra-pilot/blob/main/SECURITY.md#deutsch).
- Aufbau: [docs/architecture.md](https://github.com/Teschler193/aquaterra-pilot/blob/main/docs/architecture.md) (Englisch).

## Lizenz
[MIT](https://github.com/Teschler193/aquaterra-pilot/blob/main/LICENSE)
