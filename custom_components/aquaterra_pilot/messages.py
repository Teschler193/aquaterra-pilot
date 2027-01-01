"""Texts of warnings in all languages of i18n.LANGS, pure Python."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from .i18n import pick

_ALARMS: dict[str, tuple[str, ...]] = {
    "heater_temp_low": (
        "Wassertemperatur {value:.1f} °C ist unter {limit:.1f} °C.",
        "Water temperature {value:.1f} °C is below {limit:.1f} °C.",
        "La température de l'eau ({value:.1f} °C) est inférieure à {limit:.1f} °C.",
        "Watertemperatuur {value:.1f} °C is lager dan {limit:.1f} °C.",
    ),
    "heater_temp_high": (
        "Wassertemperatur {value:.1f} °C ist zu hoch, die Heizung wurde hart abgeschaltet (Grenze {limit:.1f} °C).",
        "Water temperature {value:.1f} °C is too high, the heater was cut off (limit {limit:.1f} °C).",
        "La température de l'eau ({value:.1f} °C) est trop élevée, le chauffage a été arrêté d'urgence (limite {limit:.1f} °C).",
        "Watertemperatuur {value:.1f} °C is te hoog, de verwarming is hard uitgeschakeld (grens {limit:.1f} °C).",
    ),
    "heater_sensor_lost": (
        "Kein Temperatursensor der Heizung liefert einen brauchbaren Wert, Heizung aus Sicherheitsgründen abgeschaltet. Bitte sofort die Wassertemperatur prüfen!",
        "No temperature sensor of the heater delivers a usable value, heater switched off for safety. Check the water temperature now!",
        "Aucun capteur de température du chauffage ne donne de valeur utilisable, le chauffage a été arrêté par sécurité. Vérifiez immédiatement la température de l'eau !",
        "Geen enkele temperatuursensor van de verwarming geeft een bruikbare waarde, de verwarming is voor de veiligheid uitgezet. Controleer nu meteen de watertemperatuur!",
    ),
    "heater_no_power": (
        "Heizung ist an, nimmt aber keinen Strom auf (defekt, Thermostat oder Stecker?).",
        "Heater is on but draws no power (defective, thermostat or plug?).",
        "Le chauffage est en marche mais ne consomme pas de courant (en panne, thermostat ou prise ?).",
        "De verwarming is aan maar verbruikt geen stroom (defect, thermostaat of stekker?).",
    ),
    "pump_no_power": (
        "Pumpe »{name}« ist an, läuft aber nicht (zu wenig Leistung: {power:.1f} W).",
        "Pump \"{name}\" is on but not running (too little power: {power:.1f} W).",
        "La pompe « {name} » est en marche mais ne tourne pas (puissance trop faible : {power:.1f} W).",
        "Pomp \"{name}\" is aan maar draait niet (te weinig vermogen: {power:.1f} W).",
    ),
    "mister_runtime": (
        "Nebler lief {minutes} Minuten ohne die Luftfeuchtigkeit zu erreichen (Wasser leer?). Er wurde abgeschaltet.",
        "Mister ran {minutes} minutes without reaching the humidity target (out of water?). It was switched off.",
        "Le brumisateur a fonctionné {minutes} minutes sans atteindre l'humidité voulue (plus d'eau ?). Il a été arrêté.",
        "De vernevelaar draaide {minutes} minuten zonder de gewenste luchtvochtigheid te bereiken (water op?). Hij is uitgezet.",
    ),
    "uvb_replace": (
        "Die UVB-Lampe war {hours} Stunden an (Grenze {limit} h). Sie gibt jetzt deutlich weniger UVB ab, auch wenn sie noch leuchtet: bitte tauschen und danach „UVB-Lampe getauscht“ drücken.",
        "The UVB lamp has been on for {hours} hours (limit {limit} h). It now gives much less UVB even though it still shines: please replace it and press \"UVB lamp replaced\" afterwards.",
        "La lampe UVB a fonctionné {hours} heures (limite {limit} h). Elle émet maintenant beaucoup moins d'UVB, même si elle éclaire encore : remplacez-la, puis appuyez sur « Lampe UVB remplacée ».",
        "De UVB-lamp heeft {hours} uur gebrand (grens {limit} uur). Hij geeft nu veel minder UVB, ook al schijnt hij nog: vervang hem en druk daarna op \"UVB-lamp vervangen\".",
    ),
    "mister_reservoir_empty": (
        "Der Wasservorrat des Neblers ist leer. Der Nebler bleibt aus, bis wieder Wasser drin ist.",
        "The mister's water reservoir is empty. The mister stays off until it has water again.",
        "Le réservoir d'eau du brumisateur est vide. Le brumisateur reste arrêté jusqu'à ce qu'il y ait de nouveau de l'eau.",
        "Het waterreservoir van de vernevelaar is leeg. De vernevelaar blijft uit tot er weer water in zit.",
    ),
    "sensor_unavailable": (
        "Sensor {entity} ist seit {minutes} Minuten nicht erreichbar.",
        "Sensor {entity} has been unavailable for {minutes} minutes.",
        "Le capteur {entity} est indisponible depuis {minutes} minutes.",
        "Sensor {entity} is al {minutes} minuten niet bereikbaar.",
    ),
    "sensor_stale": (
        "Sensor {entity} meldet seit {minutes} Minuten keine Werte mehr (Batterie leer oder Verbindung weg?).",
        "Sensor {entity} has not reported for {minutes} minutes (battery empty or connection lost?).",
        "Le capteur {entity} n'envoie plus de valeurs depuis {minutes} minutes (pile vide ou connexion perdue ?).",
        "Sensor {entity} meldt al {minutes} minuten geen waarden meer (batterij leeg of verbinding weg?).",
    ),
    "humidity_flat": (
        "Die Luftfeuchtigkeit von {entity} steht seit {hours} Stunden fest bei {value:.0f} %. Wahrscheinlich ist der Sensor nass oder er hängt. Trockne ihn und häng ihn so auf, dass kein Wasser darauf tropft.",
        "The air humidity of {entity} has not moved from {value:.0f} % for {hours} hours. The sensor is probably wet or stuck. Dry it and hang it where no water drips on it.",
        "L'humidité de l'air de {entity} reste à {value:.0f} % depuis {hours} heures. Le capteur est probablement mouillé ou bloqué. Séchez-le et placez-le là où l'eau ne goutte pas dessus.",
        "De luchtvochtigheid van {entity} staat al {hours} uur vast op {value:.0f} %. Waarschijnlijk is de sensor nat of hangt hij. Droog hem en hang hem op een plek waar geen water op druppelt.",
    ),
    "fan_no_power": (
        "L\u00fcfter »{name}« ist an, l\u00e4uft aber nicht (zu wenig Leistung: {power:.1f} W).",
        "Fan \"{name}\" is on but not running (too little power: {power:.1f} W).",
        "Le ventilateur « {name} » est en marche mais ne tourne pas (puissance trop faible : {power:.1f} W).",
        "Ventilator \"{name}\" is aan maar draait niet (te weinig vermogen: {power:.1f} W).",
    ),
    "fan_no_effect": (
        "Der Lüfter lief {minutes} Minuten, aber die Luftfeuchtigkeit sinkt nicht ({value:.0f} %). Er wurde angehalten. Ist der Sensor {entity} nass geworden oder defekt, oder ist der Lüfter blockiert?",
        "The fan ran for {minutes} minutes but the air humidity does not fall ({value:.0f} %). It was stopped. Is the sensor {entity} wet or broken, or is the fan blocked?",
        "Le ventilateur a tourné {minutes} minutes, mais l'humidité de l'air ne baisse pas ({value:.0f} %). Il a été arrêté. Le capteur {entity} est-il mouillé ou en panne, ou le ventilateur est-il bloqué ?",
        "De ventilator draaide {minutes} minuten, maar de luchtvochtigheid daalt niet ({value:.0f} %). Hij is stopgezet. Is sensor {entity} nat of defect, of is de ventilator geblokkeerd?",
    ),
    "air_temp_low": (
        "Lufttemperatur {value:.1f} °C ist unter {limit:.1f} °C.",
        "Air temperature {value:.1f} °C is below {limit:.1f} °C.",
        "La température de l'air ({value:.1f} °C) est inférieure à {limit:.1f} °C.",
        "Luchttemperatuur {value:.1f} °C is lager dan {limit:.1f} °C.",
    ),
    "air_temp_high": (
        "Lufttemperatur {value:.1f} °C ist über {limit:.1f} °C.",
        "Air temperature {value:.1f} °C is above {limit:.1f} °C.",
        "La température de l'air ({value:.1f} °C) est supérieure à {limit:.1f} °C.",
        "Luchttemperatuur {value:.1f} °C is hoger dan {limit:.1f} °C.",
    ),
    "humidity_low": (
        "Luftfeuchtigkeit {value:.0f} % ist unter {limit:.0f} % (Nebler oder Wassertank prüfen).",
        "Air humidity {value:.0f} % is below {limit:.0f} % (check the mister or its water tank).",
        "L'humidité de l'air ({value:.0f} %) est inférieure à {limit:.0f} % (vérifiez le brumisateur ou son réservoir d'eau).",
        "Luchtvochtigheid {value:.0f} % is lager dan {limit:.0f} % (controleer de vernevelaar of zijn waterreservoir).",
    ),
    # a terrarium heats air or ground, not water: used instead of the text above when params has "land"
    "heater_temp_low_land": (
        "Temperatur an der Heizung {value:.1f} °C ist unter {limit:.1f} °C.",
        "Temperature at the heater {value:.1f} °C is below {limit:.1f} °C.",
        "La température près du chauffage ({value:.1f} °C) est inférieure à {limit:.1f} °C.",
        "Temperatuur bij de verwarming {value:.1f} °C is lager dan {limit:.1f} °C.",
    ),
    "heater_temp_high_land": (
        "Temperatur an der Heizung {value:.1f} °C ist zu hoch, die Heizung wurde hart abgeschaltet (Grenze {limit:.1f} °C).",
        "Temperature at the heater {value:.1f} °C is too high, the heater was cut off (limit {limit:.1f} °C).",
        "La température près du chauffage ({value:.1f} °C) est trop élevée, le chauffage a été arrêté d'urgence (limite {limit:.1f} °C).",
        "Temperatuur bij de verwarming {value:.1f} °C is te hoog, de verwarming is hard uitgeschakeld (grens {limit:.1f} °C).",
    ),
    "heater_sensor_lost_land": (
        "Kein Temperatursensor der Heizung liefert einen brauchbaren Wert, Heizung aus Sicherheitsgründen abgeschaltet. Bitte sofort die Temperatur im Terrarium prüfen!",
        "No temperature sensor of the heater delivers a usable value, heater switched off for safety. Check the temperature in the terrarium now!",
        "Aucun capteur de température du chauffage ne donne de valeur utilisable, le chauffage a été arrêté par sécurité. Vérifiez immédiatement la température dans le terrarium !",
        "Geen enkele temperatuursensor van de verwarming geeft een bruikbare waarde, de verwarming is voor de veiligheid uitgezet. Controleer nu meteen de temperatuur in het terrarium!",
    ),
    "land_warm_low": (
        "Die warme Seite hat nur {value:.1f} °C (Grenze {limit:.1f} °C). Die Tiere können sich nicht mehr aufwärmen: Wärmelampe oder Heizmatte prüfen.",
        "The warm side has only {value:.1f} °C (limit {limit:.1f} °C). The animals cannot warm up any more: check the heat lamp or heat mat.",
        "Le côté chaud n'atteint que {value:.1f} °C (limite {limit:.1f} °C). Les animaux ne peuvent plus se réchauffer : vérifiez la lampe chauffante ou le tapis chauffant.",
        "De warme kant is maar {value:.1f} °C (grens {limit:.1f} °C). De dieren kunnen zich niet meer opwarmen: controleer de warmtelamp of warmtemat.",
    ),
    "land_cool_high": (
        "Die kühle Seite hat {value:.1f} °C (Grenze {limit:.1f} °C). Die Tiere können sich nicht mehr abkühlen: Wärmequellen und Lüftung prüfen.",
        "The cool side has {value:.1f} °C (limit {limit:.1f} °C). The animals cannot cool down any more: check the heat sources and the ventilation.",
        "Le côté frais est à {value:.1f} °C (limite {limit:.1f} °C). Les animaux ne peuvent plus se rafraîchir : vérifiez les sources de chaleur et l'aération.",
        "De koele kant is {value:.1f} °C (grens {limit:.1f} °C). De dieren kunnen niet meer afkoelen: controleer de warmtebronnen en de ventilatie.",
    ),
    "land_sensor_implausible": (
        "Sensor {entity} meldet {value:.1f} °C, das ist ein Sensorfehler. Der Wert wird ignoriert.",
        "Sensor {entity} reports {value:.1f} °C, which is a sensor fault. The value is ignored.",
        "Le capteur {entity} indique {value:.1f} °C, c'est une erreur du capteur. La valeur est ignorée.",
        "Sensor {entity} meldt {value:.1f} °C, dat is een sensorfout. De waarde wordt genegeerd.",
    ),
    "light_overheat": (
        "Lufttemperatur {value:.1f} °C ist über {limit:.1f} °C, das Licht wurde ausgeschaltet. Es geht wieder an, wenn es kühler ist.",
        "Air temperature {value:.1f} °C is above {limit:.1f} °C, the light was switched off. It comes back on when it is cooler.",
        "La température de l'air ({value:.1f} °C) est supérieure à {limit:.1f} °C, la lumière a été éteinte. Elle se rallume quand il fait plus frais.",
        "Luchttemperatuur {value:.1f} °C is hoger dan {limit:.1f} °C, het licht is uitgezet. Het gaat weer aan als het koeler is.",
    ),
    "water_temp_high": (
        "Wassertemperatur {value:.1f} °C ist über {limit:.1f} °C.",
        "Water temperature {value:.1f} °C is above {limit:.1f} °C.",
        "La température de l'eau ({value:.1f} °C) est supérieure à {limit:.1f} °C.",
        "Watertemperatuur {value:.1f} °C is hoger dan {limit:.1f} °C.",
    ),
    "device_unavailable": (
        "Gerät »{name}« ist seit {minutes} Minuten nicht erreichbar und kann nicht geschaltet werden.",
        "Device \"{name}\" has been unavailable for {minutes} minutes and cannot be switched.",
        "L'appareil « {name} » est indisponible depuis {minutes} minutes et ne peut pas être commandé.",
        "Apparaat \"{name}\" is al {minutes} minuten niet bereikbaar en kan niet worden geschakeld.",
    ),
    "pump_unavailable": (
        "Pumpe »{name}« ist seit {minutes} Minuten nicht erreichbar. Wasserumwälzung und Sauerstoff prüfen!",
        "Pump \"{name}\" has been unavailable for {minutes} minutes. Check water flow and oxygen!",
        "La pompe « {name} » est indisponible depuis {minutes} minutes. Vérifiez la circulation de l'eau et l'oxygène !",
        "Pomp \"{name}\" is al {minutes} minuten niet bereikbaar. Controleer de waterstroming en de zuurstof!",
    ),
    "sensor_implausible": (
        "Sensor {entity} meldet {value:.1f} °C, das kann kein Wasser sein (Sensorfehler). Der Wert wird ignoriert, die übrigen Sensoren regeln weiter.",
        "Sensor {entity} reports {value:.1f} °C, which cannot be the water (sensor fault). The value is ignored, the other sensors keep control.",
        "Le capteur {entity} indique {value:.1f} °C, ce ne peut pas être l'eau (erreur du capteur). La valeur est ignorée, les autres capteurs continuent la régulation.",
        "Sensor {entity} meldt {value:.1f} °C, dat kan het water niet zijn (sensorfout). De waarde wordt genegeerd, de andere sensoren blijven regelen.",
    ),
    "sensor_diff": (
        "Die Wassertemperatursensoren weichen um {diff:.1f} °C voneinander ab.",
        "The water temperature sensors differ by {diff:.1f} °C.",
        "Les capteurs de température de l'eau diffèrent de {diff:.1f} °C.",
        "De watertemperatuursensoren verschillen {diff:.1f} °C van elkaar.",
    ),
    # the heater has to work with sensors that contradict each other: used instead of the text above
    "sensor_diff_heater": (
        "Die Wassertemperatursensoren weichen um {diff:.1f} °C voneinander ab. Einer ist vermutlich trocken oder defekt: bitte mit einem Thermometer prüfen! Bis dahin heizt die Heizung vorsichtig weiter und hält die Notabschaltung ein.",
        "The water temperature sensors differ by {diff:.1f} °C. One is probably dry or broken: please check with a thermometer! Until then the heater carries on with caution and keeps to the hard cut-off.",
        "Les capteurs de température de l'eau diffèrent de {diff:.1f} °C. L'un d'eux est sans doute hors de l'eau ou en panne : vérifiez avec un thermomètre ! En attendant, le chauffage continue avec prudence et respecte l'arrêt d'urgence.",
        "De watertemperatuursensoren verschillen {diff:.1f} °C van elkaar. Eén is waarschijnlijk droog of defect: controleer met een thermometer! Tot die tijd verwarmt de verwarming voorzichtig door en houdt ze zich aan de harde uitschakeling.",
    ),
    "pump_stays_off": (
        "Pumpe »{name}« soll laufen, bleibt aber seit {minutes} Minuten aus. Bitte Steckdose und Pumpe prüfen!",
        "Pump \"{name}\" should run but has stayed off for {minutes} minutes. Please check the socket and the pump!",
        "La pompe « {name} » devrait tourner mais reste arrêtée depuis {minutes} minutes. Vérifiez la prise et la pompe !",
        "Pomp \"{name}\" moet draaien maar blijft al {minutes} minuten uit. Controleer het stopcontact en de pomp!",
    ),
    "mister_no_effect": (
        "Der Nebler lief mehrmals, aber die Luftfeuchtigkeit steigt nicht ({value:.0f} %). Er macht jetzt Pause und versucht es alle 3 Stunden; feste Zeiten laufen weiter. Ist der Vorrat leer oder der Sensor {entity} defekt?",
        "The mister ran several times but the air humidity does not rise ({value:.0f} %). It pauses now and tries again every 3 hours; fixed times go on. Is the reservoir empty or the sensor {entity} broken?",
        "Le brumisateur a fonctionné plusieurs fois, mais l'humidité de l'air n'augmente pas ({value:.0f} %). Il fait une pause et réessaie toutes les 3 heures ; les heures fixes continuent. Le réservoir est-il vide ou le capteur {entity} en panne ?",
        "De vernevelaar draaide meerdere keren, maar de luchtvochtigheid stijgt niet ({value:.0f} %). Hij pauzeert nu en probeert het elke 3 uur opnieuw; vaste tijden gaan door. Is het reservoir leeg of sensor {entity} defect?",
    ),
    "part_error": (
        "Interner Fehler im Bereich {part}: Er wird gerade nicht gesteuert und nicht überwacht, alles andere läuft weiter. Bitte das Becken prüfen und Home Assistant neu starten. Kommt die Meldung wieder, melde den Fehler bitte auf GitHub.",
        "Internal error in the part {part}: it is not controlled or watched right now, everything else goes on. Please check the tank and restart Home Assistant. If this comes back, please report it on GitHub.",
        "Erreur interne dans la partie {part} : elle n'est ni pilotée ni surveillée pour le moment, tout le reste continue. Vérifiez le bac et redémarrez Home Assistant. Si le message revient, signalez l'erreur sur GitHub.",
        "Interne fout in het onderdeel {part}: dit wordt nu niet bestuurd of bewaakt, al het andere gaat door. Controleer de bak en herstart Home Assistant. Komt de melding terug, meld de fout dan op GitHub.",
    ),
    "leak": (
        "Lecksensor {entity} meldet Wasser! Die Nachfüllpumpe ist aus und gesperrt.",
        "Leak sensor {entity} reports water! The top-up pump is off and locked.",
        "Le capteur de fuite {entity} détecte de l'eau ! La pompe de remise à niveau est arrêtée et bloquée.",
        "Leksensor {entity} meldt water! De bijvulpomp is uit en geblokkeerd.",
    ),
    "topup_overflow": (
        "Der Wasserstand ist zu hoch (Überlaufsensor). Die Nachfüllpumpe ist aus und gesperrt.",
        "The water level is too high (overflow sensor). The top-up pump is off and locked.",
        "Le niveau d'eau est trop haut (capteur de trop-plein). La pompe de remise à niveau est arrêtée et bloquée.",
        "Het waterniveau is te hoog (overloopsensor). De bijvulpomp is uit en geblokkeerd.",
    ),
    "topup_no_rise": (
        "Die Nachfüllpumpe lief {seconds} Sekunden, aber der Wasserstand stieg nicht (Vorrat leer, Schlauch ab, Pumpe defekt?). Nachfüllen ist gesperrt, bis du es freigibst.",
        "The top-up pump ran for {seconds} seconds but the water level did not rise (reservoir empty, hose off, pump broken?). Top-up is locked until you release it.",
        "La pompe de remise à niveau a tourné {seconds} secondes, mais le niveau d'eau n'est pas monté (réserve vide, tuyau débranché, pompe en panne ?). La remise à niveau est bloquée jusqu'à ce que vous la débloquiez.",
        "De bijvulpomp draaide {seconds} seconden, maar het waterniveau steeg niet (voorraad leeg, slang los, pomp defect?). Bijvullen is geblokkeerd tot je het vrijgeeft.",
    ),
    "topup_locked": (
        "Nachfüllen ist nach einem Leck oder Überlauf gesperrt. Bitte prüfen und dann freigeben.",
        "Top-up is locked after a leak or overflow. Please check, then release it.",
        "La remise à niveau est bloquée après une fuite ou un débordement. Vérifiez, puis débloquez-la.",
        "Bijvullen is geblokkeerd na een lek of overloop. Controleer het en geef het daarna vrij.",
    ),
    "topup_day_limit": (
        "Die Nachfüllpumpe hat ihre Tageshöchstzeit ({seconds} Sekunden) erreicht und wartet bis morgen. Wasser verliert sich ungewöhnlich schnell?",
        "The top-up pump reached its daily maximum ({seconds} seconds) and waits until tomorrow. Is the tank losing water unusually fast?",
        "La pompe de remise à niveau a atteint sa durée maximale par jour ({seconds} secondes) et attend demain. Le bac perd-il de l'eau anormalement vite ?",
        "De bijvulpomp heeft het dagmaximum ({seconds} seconden) bereikt en wacht tot morgen. Verliest de bak ongewoon snel water?",
    ),
    "co2_ph_low": (
        "pH {value:.2f} ist unter {limit:.2f} (zu viel CO2?). Das CO2-Ventil ist zu, bis der pH wieder steigt.",
        "pH {value:.2f} is below {limit:.2f} (too much CO2?). The CO2 valve is closed until the pH rises again.",
        "Le pH ({value:.2f}) est inférieur à {limit:.2f} (trop de CO2 ?). La vanne de CO2 est fermée jusqu'à ce que le pH remonte.",
        "pH {value:.2f} is lager dan {limit:.2f} (te veel CO2?). Het CO2-ventiel is dicht tot de pH weer stijgt.",
    ),
    "co2_ph_lost": (
        "pH-Sensor {entity} liefert keinen gültigen Wert. Das CO2-Ventil bleibt zu.",
        "pH sensor {entity} gives no valid reading. The CO2 valve stays closed.",
        "Le capteur de pH {entity} ne donne pas de valeur valable. La vanne de CO2 reste fermée.",
        "pH-sensor {entity} geeft geen geldige waarde. Het CO2-ventiel blijft dicht.",
    ),
    "level_sensor_lost": (
        "Wasserstandssensor {entity} liefert keinen Wert. Die Nachfüllpumpe bleibt aus.",
        "Water level sensor {entity} gives no reading. The top-up pump stays off.",
        "Le capteur de niveau d'eau {entity} ne donne pas de valeur. La pompe de remise à niveau reste arrêtée.",
        "Waterniveausensor {entity} geeft geen waarde. De bijvulpomp blijft uit.",
    ),
}

_TITLE = {
    "raised": ("{tank}: Warnung", "{tank}: Warning", "{tank} : avertissement", "{tank}: waarschuwing"),
    "repeat": ("{tank}: Warnung besteht weiter", "{tank}: Warning still active",
               "{tank} : avertissement toujours actif", "{tank}: waarschuwing nog actief"),
    "cleared": ("{tank}: behoben", "{tank}: resolved", "{tank} : résolu", "{tank}: opgelost"),
}


_RESTORED_TITLE = ("{tank}: wieder eingeschaltet", "{tank}: switched back on", "{tank} : remis en marche", "{tank}: weer aangezet")
_RESTORED = (
    "»{name}« war {minutes} Minuten aus und wurde wieder eingeschaltet.",
    "\"{name}\" was off for {minutes} minutes and was switched back on.",
    "« {name} » était arrêté depuis {minutes} minutes et a été remis en marche.",
    "\"{name}\" was {minutes} minuten uit en is weer aangezet.",
)


def restored(name: str, minutes: int, tank: str, lang: str) -> tuple[str, str]:
    """(title, message): a device switched off by hand was switched back on by the integration."""
    return pick(_RESTORED_TITLE, lang).format(tank=tank), pick(_RESTORED, lang).format(name=name, minutes=minutes)


_MAINTENANCE = {
    "title": ("{tank}: Wartung", "{tank}: Maintenance", "{tank} : maintenance", "{tank}: onderhoud"),
    "start": ("Bis {until} Uhr. So lange gehen Pumpe, Heizung, Nebler und Lüfter nicht von selbst an.",
              "Until {until}. Pump, heater, mister and fan do not come on by themselves until then.",
              "Jusqu'à {until}. D'ici là, la pompe, le chauffage, le brumisateur et le ventilateur ne se mettent pas en marche d'eux-mêmes.",
              "Tot {until}. Tot dan gaan pomp, verwarming, vernevelaar en ventilator niet vanzelf aan."),
    "soon": ("Die Wartung endet um {until} Uhr. Danach gehen Pumpe, Heizung und die anderen Geräte wieder an. Ist die Heizung unter Wasser und alles angeschlossen? Mehr Zeit gibt es über „Wartung“ in der Karte.",
             "Maintenance ends at {until}. Then the pump, heater and other devices come back on. Is the heater under water and everything connected? For more time use \"Maintenance\" on the card.",
              "La maintenance se termine à {until}. Ensuite, la pompe, le chauffage et les autres appareils se remettent en marche. Le chauffage est-il sous l'eau et tout est-il branché ? Pour plus de temps, utilisez « Maintenance » sur la carte.",
              "Het onderhoud eindigt om {until}. Daarna gaan pomp, verwarming en de andere apparaten weer aan. Is de verwarming onder water en alles aangesloten? Meer tijd krijg je via \"Onderhoud\" op de kaart."),
    "soon_control_off": ("Die Wartung endet um {until} Uhr. Danach gehen die Pumpen wieder an, die vorher liefen. Alles andere bleibt, wie es ist, weil die Steuerung aus ist.",
                         "Maintenance ends at {until}. Then the pumps that ran before come back on. Everything else stays as it is, because Control is off.",
              "La maintenance se termine à {until}. Ensuite, les pompes qui tournaient avant se remettent en marche. Tout le reste ne change pas, car le pilotage est désactivé.",
              "Het onderhoud eindigt om {until}. Daarna gaan de pompen die eerst draaiden weer aan. Al het andere blijft zoals het is, omdat de besturing uit is."),
    "end": ("Beendet. Alle Geräte laufen wieder nach deinen Einstellungen.",
            "Over. All devices follow your settings again.",
              "Terminée. Tous les appareils suivent de nouveau vos réglages.",
              "Klaar. Alle apparaten volgen weer je instellingen."),
    "end_control_off": ("Beendet. Die Pumpen, die vorher liefen, sind wieder an. Die Steuerung ist aus: Bitte prüfe Heizung und die anderen Geräte selbst.",
                        "Over. The pumps that ran before are on again. Control is off: please check the heater and the other devices yourself.",
              "Terminée. Les pompes qui tournaient avant sont de nouveau en marche. Le pilotage est désactivé : vérifiez vous-même le chauffage et les autres appareils.",
              "Klaar. De pompen die eerst draaiden zijn weer aan. De besturing is uit: controleer zelf de verwarming en de andere apparaten."),
}


def maintenance_text(key: str, lang: str, until: datetime | None = None, tank: str = "") -> str:
    return pick(_MAINTENANCE[key], lang).format(until=until.strftime("%H:%M") if until else "", tank=tank)


_PARTS = {
    "light": ("Licht", "light", "éclairage", "licht"),
    "sensors": ("Sensoren", "sensors", "capteurs", "sensoren"),
    "heater": ("Heizung", "heater", "chauffage", "verwarming"),
    "pump": ("Pumpe", "pump", "pompe", "pomp"),
    "mister": ("Nebler", "mister", "brumisateur", "vernevelaar"),
    "fan": ("Lüfter", "fan", "ventilateur", "ventilator"),
    "uvb": ("UVB-Lampe", "UVB lamp", "lampe UVB", "UVB-lamp"),
    "topup": ("Nachfüllen", "top-up", "remise à niveau", "bijvullen"),
    "co2": ("CO2", "CO2", "CO2", "CO2"),
    "maintenance": ("Wartung", "maintenance", "maintenance", "onderhoud"),
}


def alarm_text(key: str, params: dict[str, Any], lang: str) -> str:
    kind = key.split(":")[0]
    variant = "land" if params.get("land") else "heater" if params.get("heater") else ""
    pair = (_ALARMS.get(f"{kind}_{variant}") if variant else None) or _ALARMS.get(kind)
    if kind == "part_error":
        part, _, eid = str(params.get("part", "")).partition(":")
        params = {"part": pick(_PARTS[part], lang) + (f" ({eid})" if eid else "") if part in _PARTS else part}
    if pair is None:
        return key
    try:
        return pick(pair, lang).format(**params)
    except (KeyError, ValueError):
        return pick(pair, lang)


def notification(kind: str, key: str, params: dict[str, Any], tank: str, lang: str) -> tuple[str, str]:
    """Return (title, message) for a notification event."""
    title = pick(_TITLE[kind], lang).format(tank=tank)
    return title, alarm_text(key, params, lang)


def water_change_liters(volume: float | None, percent: float | None) -> int | None:
    """Litres to change for a tank volume and a percentage (None without a volume)."""
    if not volume or not percent:
        return None
    return round(float(volume) * float(percent) / 100)


_WATER_CHANGE_LITERS = (
    "Wasserwechsel fällig: {p} % von {volume} l = {liters} Liter wechseln.",
    "Water change due: {p} % of {volume} l = change {liters} litres.",
    "Changement d'eau à faire : {p} % de {volume} l = changer {liters} litres.",
    "Waterwissel nodig: {p} % van {volume} l = {liters} liter verversen.",
)
_WATER_CHANGE = (
    "Wasserwechsel fällig: {p} % des Wassers wechseln.",
    "Water change due: change {p} % of the water.",
    "Changement d'eau à faire : changer {p} % de l'eau.",
    "Waterwissel nodig: {p} % van het water verversen.",
)


def water_change_text(percent: float, volume: float | None, lang: str) -> str:
    """Reminder text for a due water change, with the amount in litres when the volume is known."""
    liters = water_change_liters(volume, percent)
    texts = _WATER_CHANGE_LITERS if liters else _WATER_CHANGE
    return pick(texts, lang).format(p=round(float(percent)), volume=round(float(volume or 0)), liters=liters)
