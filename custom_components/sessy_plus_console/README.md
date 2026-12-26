# Sessy Plus Console

Leest op verzoek de diagnosegegevens uit de verborgen console van een Sessy Plus en
toont ze in tabellen. Staat los van de Sessy-integratie en van Omnibattery.

- Voeg de integratie toe via **Instellingen > Apparaten en diensten** met het IP-adres en
  de login van de Sessy-webpagina.
- Open daarna **Sessy Console** in de zijbalk (alleen voor beheerders) en druk op **Omvormers**, **BMS** of **Fouten**.
  Elke knop leest alleen zijn eigen gegevens uit.

Er wordt niets automatisch uitgelezen en er worden geen entiteiten gemaakt. De integratie
stuurt alleen deze vaste leescommando's: `ns_device_info 1` t/m `4`, `bms_stats`,
`bms_pack_data` en `errors` (zie `COMMAND_GROUPS` in `const.py`). De console kan ook instellingen wijzigen;
voeg daarom geen vrije invoer toe.

## Ondersteunde firmware

De console is geen officiële API en kan na een firmware-update veranderen. Bij elke
uitlezing vraagt de integratie daarom eerst via de API de firmwareversie op. Staat die niet
in de tabel in `supported_firmware.py`, dan wordt de console niet geopend en zie je een melding.

Nieuwe versie toevoegen: controleer de leescommando's in de console en voeg daarna in
`supported_firmware.py` een regel toe.
