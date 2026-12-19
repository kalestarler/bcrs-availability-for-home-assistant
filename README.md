# BCRS Availability for Home Assistant

See at a glance whether your nearest **BCRS machine** (the Return Right reverse vending machines for Singapore's Beverage Container Return Scheme) is available, full or closed, right on your Home Assistant dashboard.

It uses the same information as the map on [recycle.gov.sg](https://www.recycle.gov.sg/materials/beverage).

![A BCRS machine on a Home Assistant dashboard, showing Available and Open 24 hours](https://raw.githubusercontent.com/kalestarler/bcrs-availability-for-home-assistant/main/images/bcrs-card.gif)

*Shown with the [Bubble Card version](#fancier-cards) of the card.*

## Get started

1. In Home Assistant, go to **Settings → Marketplace**, search for **BCRS Availability**, and install it. Restart Home Assistant if it asks you to.
2. Go to **Settings → Devices & services**, select **+ Add integration**, and choose **BCRS Availability**.
3. Type part of the machine's name, such as `Tampines Mall`, or a postal code to list the nearest machines. Then pick your machine.

To track more machines, repeat steps 2 and 3. To show one on your dashboard, add a **Tile** card and pick the machine's **Status** sensor, or use one of the [fancier cards](#fancier-cards).

Can't find it in the Marketplace, or on Home Assistant 2026.10 or older? See [Something not working?](#something-not-working)

## What you get

Each machine shows up as a device with three sensors:

| Sensor | Example |
|---|---|
| **Status** | Available |
| **Hours today** | 10 am – 10 pm |
| **Last reading** | 3 hours ago |

The status can be:

| Status | Meaning |
|---|---|
| **Available** | Working, and the shop is open |
| **Filling fast** | Over 75% full, or at least 50% on a reading over 2 hours old |
| **Maybe full** | Said 80% or more, or full, but the reading is over 2 hours old, so it may have been emptied since |
| **Full** | Machine is full |
| **Closed** | Outside the shop's opening hours |
| **Maintenance** | Being cleaned or serviced |
| **Out of service** | Broken or offline |
| **Not reporting** | No new reading for over a day, so the machine has probably stopped reporting |
| **Removed** | No longer in service |
| **Not launched** | Not open yet |
| **Unrecognised** | recycle.gov.sg sent a status this integration doesn't know yet. The raw status is in the sensor's *Machine status (raw)* attribute |

### How fresh is the status?

recycle.gov.sg doesn't show live readings. It copies every machine's reading every few hours, so a reading can be hours old. **Last reading** shows when it was taken.

A reading up to 2 hours old is shown as it is. An older one is read cautiously, since machines are often emptied, or fill up, in the meantime. So an old reading of 80% or full shows as **Maybe full**.

The integration checks every 15 minutes. Asking more often would only find the same reading.

### Renamed machines

recycle.gov.sg sometimes renames machines without moving them. For example, *Cold Storage …* machines became *CS Fresh …* in December 2026. If your machine is no longer listed by its name, the integration follows it to the machine within 30 m whose name is most alike. Your entity IDs stay the same, so dashboards and automations keep working.

## Fancier cards

If you use these popular cards from the Marketplace, you can copy a ready-made card:

- [Bubble Card version](cards/bubble-card.yaml): green, amber or red status pill plus today's hours
- [Mushroom version](cards/mushroom-card.yaml): coloured icon with status and today's hours

To use one:

1. Open the file above and copy everything in it.
2. On your dashboard, click the pencil icon, then **Add card**, and scroll down to **Manual**.
3. Paste it in.
4. Replace `fairprice_tampines_mall` with your machine. To find the right name, go to **Settings → Devices & services → BCRS Availability**, open your machine, and click its Status sensor. The entity ID is shown in its settings (cog icon).

## Something not working?

**Can't find it in the Marketplace.** Check that your Home Assistant's country is set to **Singapore**, under **Settings → System → Home information**. This integration only shows up for Singapore. If it still isn't there, select **Add from link** in the Marketplace and paste `https://github.com/kalestarler/bcrs-availability-for-home-assistant`.

**Home Assistant 2026.10 or older.** These versions don't have the Marketplace. Install [HACS](https://hacs.xyz/docs/use/download/download/), search for **BCRS Availability** in it, download it, and restart Home Assistant. Then continue from step 2 of [Get started](#get-started).

**Status shows "Unavailable".** Either recycle.gov.sg is down (wait a few minutes), or the machine has been removed from the site. If **Settings → Devices & services → BCRS Availability** says the machine is "no longer listed", delete it and add another one.

**Status shows "Not reporting".** recycle.gov.sg hasn't had a new reading from the machine for over a day. The machine may still work, but there's no way to tell from here.

**Postal code search says "Couldn't reach recycle.gov.sg".** Versions before 0.2.0 searched OneMap directly, which now needs an account. Update to the latest version.

**Hours today shows "Not listed".** The site doesn't publish opening hours for that machine. Its status still works.

**Can't find your machine.** Try fewer words (`Tampines` rather than `FairPrice Tampines Mall Level 1`), or search by postal code.

**Removing a machine.** Go to **Settings → Devices & services → BCRS Availability**, click **⋮** next to the machine, and choose **Delete**. Then update any dashboard card that used it.

## About

This is a personal project. It's not affiliated with or endorsed by NEA, BCRS Ltd or recycle.gov.sg. It reads the public website's map data, which isn't an official API, so it may break if the website changes. To keep it polite, it checks each machine at most every 15 minutes.

Postal code search uses recycle.gov.sg's own location search, which is backed by [OneMap](https://www.onemap.gov.sg/). The icon uses the recycle symbol from [Material Design Icons](https://pictogrammers.com/library/mdi/) (Apache 2.0).

[MIT licence](LICENSE).

### For developers

The status logic is in [`status.py`](custom_components/bcrs_availability/status.py), and finding a machine (including following renames) is in [`machines.py`](custom_components/bcrs_availability/machines.py). Run the tests with `python3 -m unittest discover tests` (no Home Assistant needed). Most cases are in [`tests/cases.json`](tests/cases.json). Machines are found by their saved coordinates plus exact name, not by the site's internal IDs, because recycle.gov.sg reissues those IDs.
