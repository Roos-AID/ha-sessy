# Sessy Plus Power Status (`sessy_plus_power`)

Minimale Home Assistant-integratie die `GET /api/v2/power/status` en
`GET /api/v2/energy/status` van een Sessy Plus ophaalt, elke waarde als entiteit
toont en de ruwe responses logt. energy/status is optioneel: op oudere firmware
(404) wordt het overgeslagen.
Draait los naast de gewone `sessy`-integratie (eigen domein).

## Installeren
1. Kopieer de map `sessy_plus_power` naar `<config>/custom_components/`
   (dus `/config/custom_components/sessy_plus_power/manifest.json` moet bestaan).
2. Herstart Home Assistant.
3. Instellingen → Apparaten & diensten → Integratie toevoegen → **Sessy Plus Power Status**.
4. Vul host in (bijv. `10.0.0.239`) plus de lokale gebruikersnaam/wachtwoord van de Sessy.
   Bij opslaan wordt het endpoint direct getest.
5. Nieuw IP-adres? ⋮ → **Opnieuw configureren**. Entiteiten en historie blijven behouden;
   laat het wachtwoord leeg om het huidige te houden.

## Wat je krijgt
- Een sensor per waarde uit de JSON, met de JSON-sleutel als naam
  (bijv. `sessy.state_of_charge`, `sessy.inverters.0.power`, `grid.frequency`).
  Eenheden: W, % ; mV/mA worden als V/A getoond, frequentie (mHz) als Hz.
- Energietellers uit energy/status (`energy.sessy_energy.inverter1.import_wh`,
  `energy.solar_energy.phase1.export_wh`, `energy.backup_energy.…`) als energie-sensoren
  (Wh, getoond als kWh, `total_increasing`), direct bruikbaar in het Energy-dashboard.
- Een binary sensor per true/false-waarde (bijv. `sessy.operating_state.full`).
- `Status (raw)`: tijdstip van de laatste geslaagde poll, met beide volledige
  JSON-responses als attributen (`power_status`, `energy_status`) (niet in de recorder opgeslagen).
- Nieuwe velden die later verschijnen (firmware-update, nullable setpoints) worden automatisch toegevoegd.
- Diagnostiek-download bevat de laatste respons (wachtwoord geredigeerd).

## Loggen
- Bij de eerste respons, en telkens als de structuur verandert, staat de volledige JSON op INFO-niveau in het log.
- Elke poll staat op DEBUG-niveau in het log. Aanzetten via de integratie (⋮ → Debuglogboek inschakelen)
  of in `configuration.yaml`:
  ```yaml
  logger:
    default: warning
    logs:
      custom_components.sessy_plus_power: debug
  ```
- Opties (Configureren): poll-interval (standaard 10 s) en "Elke respons loggen op INFO-niveau".
