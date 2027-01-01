# Anleitung

[English](GUIDE.md) · **Deutsch** · [Zurück zur README](../README.de.md)

Diese Anleitung führt durch die ganze Integration: wo du was findest, wie du etwas änderst und was jedes Feld bewirkt. Du musst sie nicht von vorn bis hinten lesen. Suchst du etwas Bestimmtes, fang bei [Wo finde ich was?](#wo-finde-ich-was) oder [Wie mache ich …?](#wie-mache-ich-) an.

Fett gedruckte Namen stehen genau so in Home Assistant. Einrichten und Ändern geht nur mit einem Administrator-Konto. Stand: Version 0.5.4.

## Inhalt
- [Wo finde ich was?](#wo-finde-ich-was)
- [Wie mache ich …?](#wie-mache-ich-)
- [Erste Einrichtung](#erste-einrichtung)
- [Einstellungen später ändern](#einstellungen-später-ändern)
- [Die Steuerung ein- und ausschalten](#die-steuerung-ein--und-ausschalten)
- [Die Module und ihre Felder](#die-module-und-ihre-felder): [Licht](#licht) · [Pumpen](#pumpen) · [Lüfter](#lüfter) · [Heizung](#heizung) · [Nebler](#nebler) · [Sensoren](#sensoren) · [Futterplan](#futterplan) · [Wasserwechsel](#wasserwechsel) · [Beigaben](#beigaben) · [Wasserwerte](#wasserwerte) · [Filterpflege](#filterpflege) · [Wasserstand](#wasserstand-und-nachfüllen) · [CO2](#co2) · [UVB-Lampe](#uvb-lampe) · [Warnungen](#warnungen)
- [Die Seite Aquaterra und die Karte](#die-seite-aquaterra-und-die-karte)
- [Das Logbuch](#das-logbuch)
- [Entitäten und Aktionen](#entitäten-und-aktionen)
- [Wenn etwas nicht klappt](#wenn-etwas-nicht-klappt)

## Wo finde ich was?
| Ort | So kommst du hin | Wofür |
|---|---|---|
| **Seite Aquaterra** | Seitenleiste → **Aquaterra** | Täglicher Blick: Becken, Knöpfe, Warnungen, Logbuch |
| **Einrichtung** | Einstellungen → Geräte & Dienste → **Aquaterra Pilot** → Zahnrad neben dem Becken (**Konfigurieren**) | Alle Einstellungen: Geräte, Grenzwerte, Zeiten, Handys |
| **Entitäten** | Dieselbe Seite → auf den Namen des Beckens unter dem Zahnrad tippen | Einzelne Schalter, Zeiten und Sensoren für eigene Dashboards und Automationen |
| **Logbuch** | Knopf **Logbuch** auf der Karte | Fütterung, Wasserwechsel und Wasserwerte eintragen und korrigieren |

## Wie mache ich …?
„Modul X“ heißt hier: Zahnrad → **Ein Modul nochmal ausfüllen** → X. Den ganzen Weg mit Bildern zeigt [Einstellungen später ändern](#einstellungen-später-ändern).

| Ich möchte … | Weg |
|---|---|
| die Lichtzeiten ändern | Zahnrad → **Zeitplan (Ein- und Ausschaltzeiten)**, oder direkt die Entitäten **Licht an** und **Licht aus** |
| das Licht heller oder dunkler machen | Entität **Tageshelligkeit**, oder Modul Licht → **Helligkeit am Tag** |
| verhindern, dass der Lüfter frischen Nebel wegbläst | Modul Lüfter → nach unten scrollen → **Sensor-Regel wartet nach dem Nebler** |
| zu festen Zeiten nebeln oder lüften | Modul Nebler oder Lüfter → nach unten scrollen → Uhrzeiten und Laufzeit eintragen |
| die Wassertemperatur ändern | Modul Heizung → Heizungsart bestätigen → **Heizung an unter** und **Heizung aus ab** |
| Meldungen auf ein anderes Handy schicken | Modul Warnungen / Benachrichtigungen → **Handys (notify-Dienste)** |
| ein Modul dazunehmen oder weglassen | Zahnrad → **Ganz von vorn beginnen**, siehe [Module hinzufügen oder entfernen](#module-hinzufügen-oder-entfernen) |
| die Pumpen zum Füttern anhalten | Schalter **Fütterungsmodus** (10 Minuten) |
| am Becken arbeiten, ohne dass Geräte angehen | Karte → **Wartung** → Dauer wählen, siehe [Wartung](#wartung-reinigung-wasserwechsel) |
| einen falschen Wasserwert berichtigen | Karte → **Logbuch** → Stift neben dem Eintrag |
| ein zweites Becken anlegen | Einstellungen → Geräte & Dienste → **Aquaterra Pilot** → **Dienst hinzufügen** |
| die Seite Aquaterra umbauen | Seite öffnen → Stift oben rechts → **Kontrolle übernehmen** |

## Erste Einrichtung
Die Installation steht in der [README](../README.de.md#installation). Danach:

1. **Einstellungen → Geräte & Dienste → Integration hinzufügen**, nach *Aquaterra* suchen und **Aquaterra Pilot** wählen.
2. **Name** und **Beckentyp** (Aquarium, Paludarium, Terrarium) angeben. Der Typ bestimmt, welche Module und Startwerte angeboten werden.
3. **Module** anhaken: nur, was dein Becken wirklich hat. Passendes ist schon angehakt.
4. Für jedes Modul kommt ein Formular, zum Schluss die Warnungen. Jedes Formular bestätigst du unten rechts mit **OK**. Formulare sind oft länger als der Bildschirm: **immer bis ganz nach unten scrollen**.
5. **Einrichtung prüfen** zeigt alle Angaben in Worten. Stimmt alles, tippe **Passt, anlegen**. Erst damit wird gespeichert.

Einen Zurück-Knopf gibt es in den Formularen nicht. Hast du dich vertippt, mach einfach weiter und wähle am Ende **Ein Modul nochmal ausfüllen**.

Nach dem Anlegen ist die **Steuerung** aus: Es wird noch nichts geschaltet. Wie du erst vergleichst und dann umstellst, steht unter [Die Steuerung ein- und ausschalten](#die-steuerung-ein--und-ausschalten).

## Einstellungen später ändern
Als Beispiel das Feld **Sensor-Regel wartet nach dem Nebler (min, 0 = nein)** beim Lüfter:

![Fünf Schritte: Zahnrad, Ein Modul nochmal ausfüllen, Lüfter, Feld ändern, Passt, anlegen](img/guide-change-setting-de.png)

1. **Einstellungen → Geräte & Dienste → Aquaterra Pilot**, dann auf das **Zahnrad** neben deinem Becken tippen.
2. Nach unten scrollen, unter der Zusammenfassung liegt das Menü. **Ein Modul nochmal ausfüllen** wählen.
3. Das Modul wählen (hier **Lüfter**) und **OK** tippen. Alle Felder zeigen deine bisherigen Werte.
4. **Nach unten scrollen**, das Feld ändern und **OK** tippen.
5. Wieder nach unten scrollen und **Passt, anlegen** tippen. Der Knopf heißt auch beim Ändern so; es entsteht kein zweites Becken.

> **Erst „Passt, anlegen“ speichert.** Schließt du das Fenster vorher mit dem X, bleibt alles beim Alten.

**Das Menü im Überblick**

| Menüpunkt | Was er tut |
|---|---|
| **Passt, anlegen** | Speichert alle Änderungen. Das Becken startet damit neu, die Steuerung bleibt, wie sie war |
| **Zeitplan (Ein- und Ausschaltzeiten)** | Die wichtigsten Zeiten in einem Formular: Licht an und aus, Dauer von Sonnenauf- und -untergang, Tag und Nacht des Neblers, bis zu vier Intervall-Pumpen, Fütterungen, Erinnerung an den Wasserwechsel |
| **Beckentyp ändern** | Ändert, was die Einrichtung anbietet. Eingerichtetes bleibt erhalten |
| **Ein Modul nochmal ausfüllen** | Ein einzelnes Modul oder die Warnungen ändern |
| **Ganz von vorn beginnen** | Alle Fragen noch einmal, mit deinen bisherigen Werten als Vorgabe. Name und Beckentyp bleiben |

Nicht im Zeitplan stehen die festen Zeiten von Nebler und Lüfter, das Mondlicht und CO2. Die findest du im jeweiligen Modul.

### Achtung bei Pumpen, Beigaben und Filtern
Davon kannst du mehrere anlegen, und beim Ändern gehst du sie der Reihe nach durch. **Hake bei jedem Eintrag, auf den noch einer folgt, unten „Weitere Pumpe hinzufügen“** (bzw. **Noch einen Zusatz hinzufügen**, **Noch einen Filter hinzufügen**) **an.** Ohne Häkchen endet die Liste dort, und die übrigen Einträge fallen weg. Kontrolliere die Zusammenfassung, bevor du speicherst. Fehlt etwas, schließe das Fenster mit dem X und fang noch einmal an.

### Module hinzufügen oder entfernen
Wähle **Ganz von vorn beginnen** und hake die Module neu an. Danach kommen alle Formulare noch einmal, mit deinen bisherigen Werten. Bestätige, was gleich bleibt, mit **OK**, fülle das neue Modul aus und tippe am Ende **Passt, anlegen**. Ein abgewähltes Modul verliert seine Einstellungen.

## Die Steuerung ein- und ausschalten
Der Schalter **Steuerung** entscheidet, ob die Integration deine Geräte schaltet. Auf der Karte ist es der Knopf **Steuerung**.

| Steuerung | Was passiert |
|---|---|
| **aus** (nach der Einrichtung) | Die Automatik schaltet nichts. Das Logbuch zeigt, was sie geschaltet *hätte*. Antippen in der Karte ist gesperrt. Warnungen und Erinnerungen kommen trotzdem |
| **ein** | Licht, Pumpen, Heizung und alles andere laufen nach deinen Einstellungen |

**So stellst du um:** Lass die Steuerung ein paar Tage aus und vergleiche das Logbuch mit deinen bisherigen Automationen. Schalte dann erst die alten Automationen aus und danach die Steuerung ein. Zwei Steuerungen dürfen nie dasselbe Gerät schalten. Ausführlich: [MIGRATION.md](MIGRATION.md) (Englisch).

**Wenn du ein Gerät von Hand schaltest,** lässt die Integration es eine Weile in Ruhe (Standard 30 Minuten, einstellbar unter [Warnungen](#warnungen)). Sicherheitsabschaltungen gelten trotzdem, und solange der Nebler läuft, geht der Lüfter gleich wieder aus. Für die Lampe gelten eigene Regeln, siehe [Licht von Hand](#licht-von-hand).

### Wartung: Reinigung, Wasserwechsel
1. Auf der Karte **Wartung** antippen und die Dauer wählen.
2. Ausschalten, was aus sein soll, in der Liste oder im Bild. Es bleibt aus. Die Heizung ausschalten, bevor sie aus dem Wasser kommt.
3. Früher fertig? **Wartung beenden**. Sonst endet sie von selbst, mit einer Meldung aufs Handy 5 Minuten vorher.

Bis dahin gehen Pumpen, Heizung, Nebler und Lüfter nicht von selbst an. Das Licht ist nicht betroffen und folgt seinem Zeitplan. Sicherheitsabschaltungen gelten trotzdem. Danach läuft alles wieder nach deinen Einstellungen, die Heizung muss dann also wieder unter Wasser sein. Das geht auch bei ausgeschalteter Steuerung; dann gehen am Ende nur die Pumpen wieder an, die beim Start liefen. Fische brauchen Sauerstoff: Pumpen nur so lange wie nötig aus lassen.

## Die Module und ihre Felder
„Standard“ ist der Wert, der bei einem neuen Becken eingetragen ist. Felder ohne Standard sind leer.

### Licht
Zuerst wählst du die **Lichtart**. Danach erscheinen nur Felder, die dazu passen:

| Lichtart | Für |
|---|---|
| **1 - Nur an/aus** | Steckdose oder einfache Lampe |
| **2 - Dimmbar** | Lampe mit Helligkeit: dazu Sonnenauf- und -untergang |
| **3 - Farbe / Weiß** | RGB, RGBW oder einstellbares Weiß: dazu Farbwelle und Tagesfarbe |
| **4 - Segmentiert** | zum Beispiel WLED mit mehreren Segmenten |

**Grundlagen**

| Feld | Standard | Was es bewirkt |
|---|---|---|
| **Licht** | | Die Lampe. Bei WLED das Haupt-Licht |
| **Steckdose (optional)** | | Steckdose vor der Lampe (ab Lichtart 2). Sie bleibt immer an: Die Integration schaltet sie nie aus. Ist sie aus, geht sie mit dem Licht an, nie im Dunkeln. Ist sie wieder an, folgt die Lampe dem Zeitplan, auch beim Mondlicht |
| **Stromsensor der Steckdose (optional)** | | Der Selbsttest prüft, ob dieser Sensor antwortet |
| **Licht an** | 08:00 | Beginn des Sonnenaufgangs |
| **Licht aus** | 16:00 | Ende des Sonnenuntergangs, dann ist es dunkel |
| **Überhitzungsschutz: Licht aus über (Luft)** | 0 = aus | Licht aus, wenn die Luft 2 Minuten wärmer ist; 1 °C darunter geht es wieder an. Braucht den Lufttemperatur-Sensor im Modul Sensoren |
| **Helligkeit am Tag** | 100 % | Helligkeit zwischen Sonnenauf- und -untergang (ab Lichtart 2) |
| **Dauer Sonnenauf-/untergang** | 60 min | Liegt innerhalb der Lichtzeit: Bei 08:00 und 60 Minuten ist es um 09:00 ganz hell. Bei Lichtart 1 nur mit Lichtwelle |

**Kein volles Licht in der Nacht nach einem Stromausfall:** Stelle das Verhalten nach Stromausfall (Power-on behavior) der Steckdose auf *an* oder *vorheriger Zustand* und lass die Lampe dunkel starten, wenn sie das kann. Bei WLED unter Config → LED Preferences *Turn LEDs on after power up/reset* ausschalten.

**Lichtwelle und Farbe** (weiter unten im Formular)

| Feld | Standard | Was es bewirkt |
|---|---|---|
| **Lichtwelle: Lampen oder Segmente (optional, von links nach rechts)** | | Diese Lampen gehen nacheinander statt gleichzeitig an. Bei mehreren einzelnen Lampen gehört die erste auch oben in das Feld Licht |
| **Sonnenuntergang läuft zurück (von rechts nach links)** | an | Richtung am Abend |
| **Tageslichtfarbe** | Farbtemperatur | **Farbtemperatur** = weißes Licht, **Eigene Farbe** = eigene Mischung (Lichtart 3 und 4) |
| **Farbtemperatur (Tag)** | 4500 K | Kleiner = wärmer, größer = kühler |
| **Eigene Farbe (Tag)** | Weiß | Nur mit eigener Farbe, zum Beispiel Rot und Blau für Pflanzen |
| **Weißkanal (Tag)** | 0 % | Nur mit eigener Farbe und RGBW-Lampen |

**Mondlicht** (ganz unten im Formular, nur solange das Tageslicht aus ist)

| Feld | Standard | Was es bewirkt |
|---|---|---|
| **Mondlicht (optional): eigene Lampe oder die Hauptlampe** | | Leer = kein Mondlicht. Die Hauptlampe geht nur, wenn sie dimmbar ist und keine Lichtwelle hat |
| **Mondlicht läuft** | Eigene Zeiten | **Eigene Zeiten**, **Echter Mond** (Auf-, Untergang und Phase an deinem Standort) oder **Aus** |
| **Mond wandert über die Lichtwelle** | aus | Eine Lampe der Welle nach der anderen zeigt den Mond. Braucht eine Lichtwelle, aber keine Mondlicht-Lampe |
| **Mondlicht an** | 20:30 | Nur bei eigenen Zeiten |
| **Mondlicht aus** | 23:00 | Nur bei eigenen Zeiten |
| **Helligkeit Mondlicht** | 5 % | Beim echten Mond die Helligkeit bei Vollmond |
| **Farbe Mondlicht** | Blau | Für Lampen, die Farbe können |

#### Licht von Hand
Tippe auf die Lampe in der Karte oder drücke **Licht umschalten**.
- **Ausgeschaltet** bleibt das Licht aus bis zum nächsten „Licht an“.
- **In der Lichtzeit wieder eingeschaltet** folgt es sofort dem Zeitplan.
- **Außerhalb der Lichtzeit eingeschaltet** bleibt es an, bis die nächste Phase des Zeitplans beginnt.
- **Licht: Zeitplan** auf der Karte (oder die Taste **Licht: zurück zum Zeitplan**) beendet das sofort.

**Licht-Vorschau (Zeitraffer)** spielt den ganzen Lichttag in einer Minute an den echten Lampen ab. Gut, um Welle, Farbe und Mond auszuprobieren.

### Pumpen
Lege jede Pumpe einzeln an. Beim Ändern gilt der [Hinweis zu mehreren Einträgen](#achtung-bei-pumpen-beigaben-und-filtern).

| Feld | Standard | Was es bewirkt |
|---|---|---|
| **Name** | | Steht in Meldungen |
| **Was für eine Pumpe?** | Wasserpumpe | Wählt das Bild auf der Karte |
| **Schalter / Steckdose** | | Was geschaltet wird |
| **Stromsensor (optional, schaltet den Wächter frei)** | | Zieht die laufende Pumpe länger als die Alarmverzögerung weniger als 1 W, wird sie einmal neu gestartet. Hilft das nicht, kommt eine Warnung |
| **Laufart** | Immer an | **Immer an** oder **Intervall (an / aus im Wechsel)** |
| **Intervall: Minuten an** | 15 min | Nur bei Intervall. Der Wechsel beginnt jeden Tag um Mitternacht |
| **Intervall: Minuten aus** | 45 min | Nur bei Intervall |
| **Im Futtermodus pausieren** | an | Hält an, solange der Fütterungsmodus läuft. Für eine Luftpumpe kannst du es ausschalten |
| **Weitere Pumpe hinzufügen** | aus | Anhaken, wenn noch eine Pumpe folgt |

### Lüfter
Der Lüfter folgt einem Sensor, festen Uhrzeiten oder beidem. Ohne Sensor, ohne Uhrzeiten und ohne feste Laufzeit schaltet die Integration ihn nicht.

**Fällt der Feuchtesensor aus,** geht der Lüfter nach der Alarmverzögerung aus. Ein Lüfter, der nach Temperatur kühlt, läuft weiter. Feste Zeiten gelten weiter.

**Der Nebler hat Vorrang:** Solange der Nebler läuft, ist der Lüfter aus, egal was der Sensor oder eine feste Zeit sagt. Schaltest du ihn von Hand ein, geht er gleich wieder aus. Danach folgt der Lüfter wieder seinen Regeln. Eine Ausnahme: Während eines Lüfterlaufs mit fester Laufzeit und 5 Minuten danach startet die Feuchte den Nebler nicht, weil der Sensor im Luftstrom zu wenig anzeigt. Feste Nebelzeiten und Einschalten von Hand gehen weiter vor.

| Feld | Standard | Was es bewirkt |
|---|---|---|
| **Lüfter oder Schalter** | | Was geschaltet wird |
| **Stromsensor (optional)** | | Für die Warnung „läuft nicht“ |
| **Sensor, der den Lüfter steuert (optional)** | | Luftfeuchte oder Temperatur |
| **Gilt als laufend ab (W)** | 1 W | Darunter gilt der Lüfter als stehend. 0 = Prüfung aus. Lüfter, deren Strom die Steckdose nicht messen kann, lösen keine Warnung aus |
| **Lüfter an über** | 80 | In der Einheit des Sensors. **Bei einem Temperatursensor unbedingt anpassen**, sonst wären es 80 °C |
| **Lüfter aus unter** | 70 | Muss kleiner sein als „an über“ |
| **Feste Laufzeit je Lauf (min, 0 = läuft bis „aus unter“)** | 0 | Zum Beispiel 20: Der Sensor startet den Lüfter ab „an über“, dann läuft er immer 20 Minuten, auch weit unter „aus unter“. Ohne Sensor wechseln sich Lauf und Pause ständig ab, Tag und Nacht. Nur eine feste Nebelzeit oder ein von Hand eingeschalteter Nebler unterbricht einen Lauf. Nicht für einen Lüfter gedacht, der nach Temperatur kühlt |
| **Mindestlaufzeit nach Sensor (min, 0 = keine)** | 5 min | Nur ohne feste Laufzeit. Hat der Sensor den Lüfter eingeschaltet, läuft er mindestens so lange, auch wenn der Wert schon unter „aus unter“ liegt |
| **Mindestpause nach einem Lauf (min, 0 = keine)** | 10 min | So lange bleibt der Lüfter nach dem Ausgehen mindestens aus. Mit fester Laufzeit sind zum Beispiel 60 sinnvoll. Die Zeiten verhindern, dass die Steckdose im Minutentakt schaltet, wenn der Lüfter direkt auf den Sensor bläst. Nebler, feste Zeiten und Sicherheitsabschaltungen warten nicht |
| **Sensor-Regel wartet nach dem Nebler (min, 0 = nein)** | 0 | So viele Minuten nach dem Nebler schaltet der Sensor den Lüfter nicht ein. So bleibt der frische Nebel im Becken. Solange der Nebler läuft, ist der Lüfter ohnehin aus, und die Mindestpause gilt auch bei 0. Ein Neustart von Home Assistant beendet die Wartezeit nicht |
| **Lüfter hält an und warnt, wenn die Feuchte nicht sinkt nach (min, 0 = nie)** | 30 min | Nur mit Feuchtesensor. Der Lüfter läuft, aber die Feuchte bleibt über „an über“ und sinkt um weniger als 3 %: Wahrscheinlich ist der Sensor nass oder defekt oder der Lüfter blockiert. Der Lüfter hält an, du bekommst eine Warnung, und nach 3 Stunden versucht er es wieder. Mit fester Laufzeit zählen mehrere Läufe hintereinander zusammen. Sobald die Feuchte deutlich unter „an über“ liegt, läuft alles wie gewohnt. Feste Zeiten gelten weiter |
| **Zusätzlich zu diesen Zeiten laufen (optional, z. B. 08:00, 12:00, 16:00)** | | Lüftet zu diesen Zeiten, egal was der Sensor sagt. Solange der Nebler läuft, ist der Lüfter aus; bleibt danach noch Laufzeit übrig, lüftet er den Rest |
| **Laufzeit zu diesen Zeiten** | 10 min | Dauer je Uhrzeit |

**Beispiel:** Der Nebler hebt die Feuchte auf 85 %, der Lüfter geht ab 80 % an und würde den Nebel gleich nach dem Nebeln wegblasen. Mit 60 Minuten Wartezeit bleibt der Nebel eine Stunde stehen. Feste Lüfterzeiten gelten weiter.

### Heizung
Zuerst wählst du die **Heizungsart**:

| Heizungsart | Was die Integration tut |
|---|---|
| **1 - Nur an/aus** | Hält die Steckdose dauerhaft an. Die Heizung regelt mit ihrem eigenen Thermostat |
| **2 - Mit Strommessung** | Wie 1, dazu eine Warnung, wenn die Heizung 3 Stunden lang keinen Strom zieht |
| **3 - Mit Temperatursensor und hartem Ausschalten** | Regelt selbst nach Temperatur, mit Notabschaltung und Warnungen |

| Feld | Standard | Was es bewirkt |
|---|---|---|
| **Heizungs-Steckdose** | | Was geschaltet wird |
| **Stromsensor** | | Bei Art 2 nötig, bei Art 3 optional |
| **Alarm, wenn sie im Betrieb weniger zieht als (W)** | 5 W | Darunter gilt die Heizung als stromlos |
| **Temperatursensoren (Wasser)** | | Mehrere werden gemittelt. Fällt einer aus, regeln die übrigen weiter. Wenn sie sich widersprechen, siehe unten |
| **Heizung an unter** | 23,5 °C (Terrarium 25) | |
| **Heizung aus ab** | 24 °C (Terrarium 27) | Etwas höher als „an unter“, damit die Heizung nicht ständig schaltet |
| **Hart AUS über** | 26 °C (Terrarium 32) | Notabschaltung mit Warnung, auch wenn du die Heizung von Hand eingeschaltet hast |
| **Alarm unter** | 19 °C (Terrarium 18) | Warnung, wenn es zu kalt wird |
| **Nachtabsenkung (°C weniger, 0 = aus)** | 0 | Nur Terrarium. Senkt nachts „an unter“, „aus ab“ und „Alarm unter“, höchstens 5 °C ⚠️ |
| **Nachtabsenkung ab** | 22:00 | Beginn ⚠️ |
| **Nachtabsenkung bis** | 07:00 | Ende ⚠️ |

⚠️ = noch nicht an echter Hardware getestet, nur mit Simulationen.

**Weichen die Sensoren 2 °C oder mehr voneinander ab,** ist vermutlich einer trocken oder defekt, und du bekommst eine Warnung. Bitte mit einem Thermometer prüfen. Bis sie sich wieder einig sind (Aquarium und Paludarium):
- Bei drei oder mehr Sensoren zählt die Mehrheit.
- Bei zweien richtet sich die Heizung nach dem kälteren und geht aus, wenn der wärmere **Hart AUS über** erreicht. So wird das Becken weder kalt noch zu heiß. Kühlt der wärmere bei ausgeschalteter Heizung nicht ab, der andere aber schon, wird er ignoriert.

Liefert länger als die Alarmverzögerung kein einziger Temperatursensor einen brauchbaren Wert, geht die Heizung aus und du bekommst einen Alarm. Der eigene Thermostat der Heizung bleibt die letzte Sicherung: Stell ihn etwas über „aus ab“ ein.

### Nebler
| Feld | Standard | Was es bewirkt |
|---|---|---|
| **Nebler-Schalter** | | Was geschaltet wird |
| **Feuchtesensor (optional)** | | Leer = der Luftfeuchte-Sensor aus dem Modul Sensoren. Gibt es gar keinen, nebelt er nur zu festen Zeiten |
| **Tag beginnt um** | 07:00 | Ab hier gelten die Tag-Werte |
| **Nacht beginnt um** | 21:00 | Ab hier gelten die Nacht-Werte |
| **Tag: an unter** | 60 % | |
| **Tag: aus über** | 75 % | |
| **Nacht: an unter** | 75 % | |
| **Nacht: aus über** | 85 % | |
| **Maximale Laufzeit** | 10 min | Danach geht er aus, auch wenn das Ziel nicht erreicht ist, und du bekommst eine Warnung (oft ist der Vorrat leer). Steigt die Feuchte in drei vollen Läufen hintereinander nicht, macht der Nebler Pause und versucht es alle 3 Stunden mit einem Lauf. Feste Zeiten gelten weiter |
| **Mindestpause** | 10 min | Pause, bevor er wieder nach Sensor startet |
| **Zusätzlich zu diesen Zeiten sprühen (optional, z. B. 08:00, 12:00, 16:00)** | | Nebelt zu diesen Zeiten, auch wenn die Feuchte passt, zum Beispiel für Moos |
| **Sprühdauer zu diesen Zeiten** | 3 min | Dauer je Uhrzeit |
| **Sensor Wasservorrat (optional)** | | Eine Minute leer: Warnung, der Nebler bleibt aus, bis wieder Wasser da ist ⚠️ |
| **Schwimmerschalter: leer bei** | an | Welcher Zustand „leer“ bedeutet ⚠️ |
| **Füllstandssensor: leer unter** | 0 = nicht benutzt | Nur für Sensoren mit Zahl ⚠️ |

⚠️ = noch nicht an echter Hardware getestet, nur mit Simulationen.

### Sensoren
Diese Werte stehen auf der Karte und lösen Warnungen aus. Welche Felder erscheinen, hängt vom Beckentyp ab. **0 = keine Warnung.**

| Feld | Standard | Was es bewirkt |
|---|---|---|
| **Wassertemperatur-Sensor(en)** | | Mehrere werden gemittelt. Weichen sie 2 °C oder mehr voneinander ab, kommt eine Warnung |
| **Lufttemperatur-Sensor** | | Auch für den Überhitzungsschutz des Lichts nötig |
| **Luftfeuchte-Sensor** | | Auch für den Nebler, wenn dort keiner gewählt ist |
| **Warnung: Lufttemperatur unter** | 16 °C | |
| **Warnung: Lufttemperatur über** | 30 °C | |
| **Warnung: Luftfeuchtigkeit unter** | 0 | |
| **Warnung: Wassertemperatur über** | 0 | Nur eine Warnung. Die Notabschaltung steht im Modul Heizung |
| **Warme Seite: Temperatursensor** | | An Land bei der Wärmelampe oder Heizmatte, für Tiere, die einen warmen und einen kühlen Platz brauchen. Nicht beim Aquarium ⚠️ |
| **Kühle Seite: Temperatursensor** | | An Land am anderen Ende. Eine Seite allein geht auch ⚠️ |
| **Warnung: warme Seite unter** | 0 | Die Tiere können sich nicht aufwärmen. Wird nur am Tag geprüft, ab einer Stunde nach dem Ende des Sonnenaufgangs; eine kühle Nacht ist also in Ordnung ⚠️ |
| **Warnung: kühle Seite über** | 0 | Die Tiere können sich nicht abkühlen. Wird Tag und Nacht geprüft ⚠️ |

Welche Temperaturen richtig sind, hängt von der Tierart ab, deshalb gibt es keine vorgeschlagenen Grenzen. Diese Felder warnen nur, sie schalten nichts. Eine Terrarium-Heizung kann nach Luft- oder Bodentemperatur regeln: Wähle den Sensor dafür im Modul [Heizung](#heizung).

⚠️ = noch nicht an echter Hardware getestet, nur mit Simulationen.

### Futterplan
Drei Formulare: Zeiten, Futtersorten, Woche.

| Feld | Standard | Was es bewirkt |
|---|---|---|
| **Fütterungszeit 1** | 09:00 | |
| **Fütterungszeit 2 (optional)** | | |
| **Fütterungszeit 3 (optional)** | | |
| **Zur Fütterungszeit erinnern** | an | Meldung aufs Handy, außer du hast seit einer Stunde vorher schon „Gefüttert“ eingetragen |
| **Futterautomat (optional)** | | Schalter, Taste oder Skript. Wird je Fütterungszeit höchstens einmal ausgelöst |
| **Schalter des Futterautomaten: wieder aus nach** | 3 s | Nur bei einem Schalter. 0 = bleibt an |
| **Pumpen pausieren, während der Automat füttert (Fütterungsmodus)** | an | Damit das Futter nicht weggespült wird |
| **Futtersorten** | | Aus der Liste wählen oder eigene eintippen und Enter drücken. Leer = kein Wochenplan |
| **Montag** bis **Sonntag** | | Was es an dem Tag gibt. Leer = Fastentag: keine Erinnerung, kein Automat |

### Wasserwechsel
| Feld | Standard | Was es bewirkt |
|---|---|---|
| **Alle wie viele Tage** | 7 | Gezählt ab dem letzten Eintrag „Wasserwechsel“ im Logbuch |
| **Gesamtvolumen des Beckens (optional, dafür wird die Literzahl berechnet)** | | Dann nennt die Erinnerung Liter statt nur Prozent |
| **Gewechselte Wassermenge** | 30 % | |
| **Erinnern, wenn ein Wechsel fällig ist** | an | Einmal am Tag, bis du den Wechsel einträgst |
| **Uhrzeit der Erinnerung** | 18:00 | |

### Beigaben
Dünger, Wasseraufbereiter, Bakterien und so weiter, jede einzeln. Beim Ändern gilt der [Hinweis zu mehreren Einträgen](#achtung-bei-pumpen-beigaben-und-filtern).

| Feld | Standard | Was es bewirkt |
|---|---|---|
| **Name** | | Bekommt einen eigenen Knopf im Logbuch |
| **Dosis (optional, z. B. 5 ml)** | | Steht in der Erinnerung |
| **Alle wie viele Tage** | 7 | Erinnerung ab 10:00 Uhr, einmal am Tag, bis eingetragen |
| **Noch einen Zusatz hinzufügen** | aus | Anhaken, wenn noch einer folgt |

### Wasserwerte
| Feld | Standard | Was es bewirkt |
|---|---|---|
| **Werte, die erfasst werden** | GH, KH, pH, Nitrit, Nitrat | Jeder Wert bekommt ein Eingabefeld im Logbuch und einen Sensor |
| **Testart** | Tropfentest | Bei **Teststreifen** wählst du im Logbuch das Farbfeld statt einer Zahl. **Beides** zeigt beide Wege |
| **Alle wie viele Tage messen** | 7 | |
| **Erinnern, wenn eine Messung fällig ist** | an | Ab 10:00 Uhr, einmal am Tag, bis eingetragen |

### Filterpflege
Beim Ändern gilt der [Hinweis zu mehreren Einträgen](#achtung-bei-pumpen-beigaben-und-filtern).

| Feld | Standard | Was es bewirkt |
|---|---|---|
| **Name (z. B. Außenfilter)** | | Bekommt den Knopf **Filter gereinigt** im Logbuch |
| **Reinigen alle wie viele Tage** | 28 | Erinnerung ab 10:00 Uhr, einmal am Tag, bis eingetragen |
| **Noch einen Filter hinzufügen** | aus | Anhaken, wenn noch einer folgt |

### Wasserstand und Nachfüllen
> ⚠️ **Noch nicht an echter Hardware getestet**, nur mit Simulationen. Probiere es vorsichtig aus und bleib beim ersten Nachfüllen dabei.

| Feld | Standard | Was es bewirkt |
|---|---|---|
| **Pegelsensor oder Schwimmerschalter** | | Meldet, ob Wasser fehlt |
| **Schwimmerschalter: Wasser ist niedrig bei** | an | Welcher Zustand „zu niedrig“ bedeutet |
| **Pegelsensor: nachfüllen unter** | 0 | Nur für Sensoren mit Zahl, dann nötig |
| **Pegelsensor: voll ab** | 0 | Hier hört das Nachfüllen auf. 0 = beim Wert „nachfüllen unter“ |
| **Nachfüllpumpe (optional)** | | Ohne Pumpe gibt es nur Warnungen |
| **Höchste Laufzeit je Füllung** | 60 s | Ist bis dahin nicht genug Wasser da, wird gesperrt |
| **Höchste Laufzeit je Tag** | 300 s | Danach erst morgen wieder |
| **Pause zwischen zwei Füllungen** | 30 min | |
| **Überlaufsensor (optional, an = zu hoch)** | | Pumpe sofort aus und gesperrt |
| **Lecksensoren (optional, an = nass)** | | Pumpe sofort aus und gesperrt |

Nach einer Sperre: Ursache suchen und beheben, dann die Taste **Nachfüllen freigeben** drücken. Von selbst geht es nicht weiter.

### CO2
> ⚠️ **Noch nicht an echter Hardware getestet**, nur mit Simulationen. Beobachte deine Fische in den ersten Tagen genau.

| Feld | Standard | Was es bewirkt |
|---|---|---|
| **CO2-Magnetventil** | | Was geschaltet wird |
| **Öffnen vor Licht an** | 60 min | |
| **Schließen vor Licht aus** | 60 min | Nachts ist das Ventil immer zu |
| **Licht an** | 08:00 | Erscheint nur ohne Modul Licht |
| **Licht aus** | 16:00 | Erscheint nur ohne Modul Licht |
| **pH-Sensor (optional)** | | Ohne gültigen Wert bleibt das Ventil zu |
| **Schließen unter pH** | 6,6 | Öffnet erst ab 0,2 darüber wieder |

### UVB-Lampe
> ⚠️ **Noch nicht an echter Hardware getestet**, nur mit Simulationen. Nicht beim Aquarium.

| Feld | Standard | Was es bewirkt |
|---|---|---|
| **UVB-Lampe (Schalter oder Licht)** | | Wird nur gezählt, nicht geschaltet |
| **Tauschen nach (Stunden an)** | 3000 h | Danach kommt eine Warnung. Beachte die Angabe des Herstellers |
| **Stunden, die sie schon an war** | 0 | Für eine gebrauchte Lampe |

Nach dem Tausch die Taste **UVB-Lampe getauscht** drücken, dann zählt sie wieder ab 0.

### Warnungen
Das letzte Formular der Einrichtung. Später: Zahnrad → **Ein Modul nochmal ausfüllen** → **Warnungen / Benachrichtigungen** (ganz unten in der Liste).

| Feld | Standard | Was es bewirkt |
|---|---|---|
| **Handys (notify-Dienste)** | | Wer Meldungen bekommt. In der Liste stehen Geräte mit der Home-Assistant-App. Leer = keine Meldungen aufs Handy |
| **Alarm nach (Minuten)** | 15 | So lange muss ein Problem bestehen. Einige dringende Fälle melden schneller, zum Beispiel ein Leck, ein Überlauf und die beiden Temperaturgrenzen der Heizung |
| **Warnung, wenn sich die Luftfeuchte nicht ändert (Stunden, 0 = aus)** | 4 h | Ein nasser Sensor zeigt oft stundenlang 99 %. Bleibt der Wert so lange gleich (weniger als 0,5 % Unterschied), kommt eine Warnung. In einem dauerhaft sehr feuchten Becken höher stellen oder ausschalten |
| **Warnung, wenn ein Sensor nichts sendet (Minuten, 0 = aus)** | 360 | Gilt am ersten Tag. Danach lernt die Integration den Rhythmus jedes Sensors selbst |
| **Von Hand ausgeschaltetes Gerät wieder einschalten nach (Minuten)** | 30 | So lange bleibt ein von Hand geschaltetes Gerät in Ruhe |

Besteht ein Problem weiter, kommt alle 6 Stunden eine neue Meldung. Ist es behoben, bekommst du „behoben“. Alle aktuellen Warnungen siehst du auch auf der Seite **Aquaterra**.

## Die Seite Aquaterra und die Karte
![Seite Aquaterra mit Karte, Knöpfen, Warnungen und Logbuch](img/guide-page-de.jpg)

**Aquaterra** in der Seitenleiste zeigt für jedes Becken die Karte, die aktuellen Warnungen und die neuesten Einträge im Logbuch. Mehrere Becken bekommen Reiter.

**Auf der Karte**
- **Gerät im Bild antippen** schaltet es: Lampe, Filter, Luftpumpe, Lüfter, Heizung, Nebler. Nur bei eingeschalteter Steuerung oder während einer Wartung.
- **Wert im Infokasten antippen** zeigt seinen Verlauf.
- **Knöpfe unter dem Bild:** Farbig heißt an. **Licht: Zeitplan** erscheint nur, wenn das Licht von Hand geschaltet ist.

**Die Karte auf ein anderes Dashboard setzen:** Dashboard bearbeiten → **Karte hinzufügen** → **Aquaterra Pilot**. Du musst nichts ausfüllen; leere Felder kommen aus der Einrichtung. Im Editor änderst du auf Wunsch Szene, Lampe, Fische, Tier und Schrankfarbe. Bei mehreren Becken wählst du oben das Becken. Alle Optionen: [README](../README.de.md#dashboard-karte).

**Die Seite umbauen**
1. Stift oben rechts antippen.
2. **Kontrolle übernehmen** wählen. **Mit einem leeren Dashboard beginnen** dabei ausgeschaltet lassen, sonst ist die Seite leer.
3. Karten hinzufügen, verschieben oder entfernen wie auf jedem Dashboard. *Aquaterra Warnungen* und *Aquaterra Logbuch* gibt es auch als einzelne Karten.

Ab dann gehört die Seite dir, und neue Becken erscheinen dort nicht mehr von selbst. Der [Weg zurück zur automatischen Seite](../README.de.md#neu-in-04-futterautomat-wasserstand-co2-mondlicht-vorschau) steht in der README.

## Das Logbuch
Der Knopf **Logbuch** auf der Karte öffnet es. Welche Knöpfe du siehst, hängt von deinen Modulen ab.

- **Gefüttert**, **Wasserwechsel**, **Zusatz: …**, **Filter gereinigt: …**: ein Tipp trägt es mit der aktuellen Uhrzeit ein. Damit ist auch die Erinnerung erledigt, und das Intervall beginnt neu.
- **Wasserwerte:** Zahlen eintragen (leere Felder sind erlaubt), dann **Wasserwerte speichern**. **Wasserwerte: Verlauf** zeigt das Diagramm.
- **Notiz:** Text schreiben und Enter drücken.
- **Löschen:** auf das ✕ neben dem Eintrag tippen, dann auf **Löschen?**.
- **Korrigieren:** Bei Wasserwerten öffnet der Stift die Zahlen. Ein leeres Feld entfernt den Wert.

Ist die Steuerung aus, steht oben zusätzlich, was sie geschaltet hätte.

## Entitäten und Aktionen
Jedes Becken ist in Home Assistant ein Gerät mit diesen Entitäten. Es erscheinen nur die, die zu deinen Modulen passen.

| Entität | Wofür |
|---|---|
| **Steuerung** | Automatik ein und aus |
| **Wartungsmodus** | 60 Minuten gehen Pumpen, Heizung, Nebler und Lüfter nicht von selbst an, siehe [Wartung](#wartung-reinigung-wasserwechsel) |
| **Fütterungsmodus** | Pumpen 10 Minuten pausieren, sie starten von selbst wieder |
| **Licht an**, **Licht aus**, **Tageshelligkeit** | Lichtzeiten und Helligkeit ändern, gilt sofort |
| **Licht umschalten**, **Licht: zurück zum Zeitplan** | Licht von Hand und zurück |
| **Licht-Vorschau (Zeitraffer)** | Lichttag in einer Minute zeigen |
| **Weißlicht**, **Pflanzenlicht** | Weiß und Farbe einzeln dimmen (Lichtart 3 und 4 mit eigener Farbe) |
| **Problem** | An, solange eine Warnung besteht. Gut für eigene Automationen |
| **Lichtphase**, **Heizung**, **Wassertemperatur** | Aktueller Stand |
| **GH**, **KH**, **pH**, **Nitrit**, **Nitrat** … | Letzter gemessener Wasserwert |
| **Nachfüllen freigeben** ⚠️ | Sperre nach Leck, Überlauf oder erfolgloser Füllung aufheben |
| **UVB-Lampe Stunden**, **UVB-Lampe getauscht** ⚠️ | Betriebsstunden und Neustart der Zählung |
| **Temperaturgefälle** ⚠️ | Wie viel wärmer die warme Seite ist als die kühle. Nur mit beiden Sensoren |

⚠️ = noch nicht an echter Hardware getestet, nur mit Simulationen.

Die Aktionen für eigene Automationen (zum Beispiel `aquaterra_pilot.feeding_mode`) stehen in der [README](../README.de.md#aktionen). Zum Ausprobieren: **Einstellungen → Werkzeuge → Aktionen** (in älteren Versionen **Entwicklerwerkzeuge → Aktionen**), dort nach *Aquaterra* suchen.

## Wenn etwas nicht klappt
| Beobachtung | Ursache und Lösung |
|---|---|
| Es wird nichts geschaltet | Die **Steuerung** ist aus. Einschalten |
| Antippen in der Karte tut nichts | Ebenfalls: Die Steuerung ist aus. Für Arbeiten am Becken **Wartung** starten |
| Ein Gerät geht wieder an, während du am Becken arbeitest | Erst **Wartung** starten, dann ausschalten |
| Eine Änderung ist wieder weg | Am Ende nicht **Passt, anlegen** getippt |
| Ein Feld ist nicht zu finden | Im Formular weiter nach unten scrollen. Sonst passt es nicht zur gewählten Licht- oder Heizungsart oder zum Beckentyp |
| Ein Modul fehlt in der Auswahl | Es ist nicht eingeschaltet, siehe [Module hinzufügen oder entfernen](#module-hinzufügen-oder-entfernen) |
| Nach dem Ändern fehlt eine Pumpe, eine Beigabe oder ein Filter | Das Häkchen für den nächsten Eintrag fehlte, siehe [Hinweis](#achtung-bei-pumpen-beigaben-und-filtern). Neu anlegen |
| Ein Gerät reagiert nach dem Schalten von Hand nicht | Es ist 30 Minuten pausiert (einstellbar unter Warnungen) |
| Das Licht folgt nicht dem Zeitplan | **Licht: Zeitplan** auf der Karte drücken |
| Das Licht hat nach einem WLED-Neustart die falsche Farbe oder Helligkeit | Behoben in 0.4.4: Integration aktualisieren und Home Assistant neu starten |
| Kein Mondlicht, nachdem die Licht-Steckdose kurz aus war | Behoben in 0.4.9: Integration aktualisieren und Home Assistant neu starten |
| Der Nebler geht gleich wieder aus | Der Feuchtesensor liefert keinen Wert, es ist keiner gewählt, oder der Vorrat gilt als leer |
| Warnung „die Luftfeuchtigkeit sinkt nicht“ | Feuchtesensor trocknen und so aufhängen, dass nichts darauf tropft und der Nebel ihn nicht direkt trifft. Vorher die [Wartung](#wartung-reinigung-wasserwechsel) starten, sonst springt der Nebler an, wenn der Sensor trockene Zimmerluft misst |
| Warnung „die Luftfeuchtigkeit steigt nicht“ | Vorrat auffüllen, Nebler und Feuchtesensor prüfen. Sobald die Feuchte steigt, arbeitet der Nebler wieder wie gewohnt |
| Warnung „soll laufen, bleibt aber aus“ | Die Steckdose schaltet die Pumpe nicht ein. Prüfe, ob sie antwortet und nicht gesperrt ist, und schalte sie von Hand |
| Warnung „Interner Fehler im Bereich …“ | Prüfe dieses Gerät am Becken und starte dann Home Assistant neu. Kommt sie wieder, öffne bitte ein Issue |
| Der Lüfter geht alle paar Minuten an und aus | Er bläst wahrscheinlich direkt auf den Feuchtesensor: Sensor an eine andere Stelle hängen. Außerdem beim Lüfter eine feste Laufzeit (zum Beispiel 20) und eine längere Mindestpause (zum Beispiel 60) eintragen oder „an über“ und „aus unter“ weiter auseinander legen |
| Der Lüfter geht nach jedem Nebeln an | **Sensor-Regel wartet nach dem Nebler** einstellen |
| Keine Meldungen auf dem Handy | Unter Warnungen ist kein Handy gewählt |
| Karte oder Seite fehlt oder sieht nach einem Update alt aus | Home Assistant neu starten, dann die Seite im Browser neu laden (in der App den Frontend-Cache leeren) |
| Meldungen, Logbuch oder Namen der Entitäten haben eine andere Sprache als die Karte | Sie folgen der Systemsprache (Einstellungen → System → Allgemein), die Karte der Sprache in deinem Profil |
| Selbsttest oder Warnungen melden direkt nach einem Neustart fehlende Geräte | Behoben in 0.4.10: Beide warten jetzt, bis die Geräte antworten, höchstens 15 Minuten. Was dann noch gemeldet wird, antwortet wirklich nicht |
| Unklar, ob alle Geräte antworten | Aktion `aquaterra_pilot.self_test` ausführen. Das Ergebnis steht im Logbuch |

Nichts davon hilft? Öffne ein [Issue](https://github.com/Teschler193/aquaterra-pilot/issues), bitte ohne persönliche Daten wie echte Entitäts-IDs oder Handynamen.
