# BCRS Availability for Home Assistant

See at a glance whether your nearest **BCRS machine** (the Return Right reverse vending machines for Singapore's Beverage Container Return Scheme) is available, full or closed, right on your Home Assistant dashboard.

It uses the same live information as the map on [recycle.gov.sg](https://www.recycle.gov.sg/materials/beverage).

![A BCRS machine on a Home Assistant dashboard, showing Available and Open 24 hours](https://raw.githubusercontent.com/kalestarler/bcrs-availability-for-home-assistant/main/images/bcrs-card.gif)

*Shown with the [Bubble Card version](#fancier-cards) of the card.*

## What you'll need

- Home Assistant 2025.2 or newer
- On Home Assistant 2026.10 or older, [HACS](https://hacs.xyz/docs/use/download/download/) installed. From 2026.11, HACS is built into Home Assistant as the **Marketplace**, so there's nothing extra to install.

Not sure which version you have? Go to **Settings → About**.

## Install

BCRS Availability is in the HACS store, so you can just search for it. You only do this once.

### Home Assistant 2026.11 or newer

1. Go to **Settings → Marketplace**. If this is your first time there, accept the warning.
2. Search for **BCRS Availability** and select it.
3. Select **Install**, check the version, then select **Install** again.

The setup page usually opens by itself, so you can continue from step 4 of [Add a BCRS machine](#add-a-bcrs-machine). If it doesn't, Home Assistant may need a restart: look under **Settings → System → Repairs**.

### Home Assistant 2026.10 or older

1. Click **HACS** in the sidebar.
2. Search for **BCRS Availability** and click it.
3. Click **Download** (bottom right), then **Download** again to confirm.
4. Go to **Settings → System**, click the **power icon** in the top-right corner, and choose **Restart Home Assistant**.

Wait a minute or two for it to come back, then [add a BCRS machine](#add-a-bcrs-machine).

### If search doesn't find it

First, check that your Home Assistant's country is set to **Singapore**, under **Settings → System → Home information**. This integration is marked as Singapore-only.

If it still doesn't appear, add it using its GitHub link, then follow the steps above for your version:

```
https://github.com/kalestarler/bcrs-availability-for-home-assistant
```

- **Home Assistant 2026.11 or newer:** in **Settings → Marketplace**, select **Add from link** (top right), paste the link under **GitHub link**, and select **Add**. If you're asked to connect a GitHub account, follow the prompts.
- **Home Assistant 2026.10 or older:** in **HACS**, click the **⋮** menu (top right) and choose **Custom repositories**. Paste the link into **Repository**, choose **Integration** under **Type**, click **Add**, then close the dialog.

## Add a BCRS machine

Do this for each machine you want to track.

1. Go to **Settings → Devices & services**.
2. Click **+ Add integration** (bottom right).
3. Search for **BCRS Availability** and click it.
4. Type either:
   - part of the machine's name, such as `Tampines Mall`, or
   - a **postal code**, such as `529510`, to list the 10 nearest machines.
5. Click **Submit**.
6. Pick your machine from the list, then click **Submit**.
7. Optionally choose an area, then click **Finish**.

The machine now shows up under **Settings → Devices & services → BCRS Availability**, with sensors such as *FairPrice Tampines Mall Status* and *FairPrice Tampines Mall Hours today*.

## Put it on your dashboard

1. Open your dashboard and click the **pencil** (edit) icon.
2. Click **Add card**, then choose **Tile**.
3. For the entity, pick your machine's **Status**, e.g. *FairPrice Tampines Mall Status*.
4. Click **Save**.

Want a nicer-looking card? See [Fancier cards](#fancier-cards) below.

## What you get

Each machine you add shows up as a device with three sensors:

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
| **Closed** | Outside the shop's opening hours |
| **Maintenance** | Being cleaned or serviced |
| **Full** | Machine is full |
| **Out of service** | Broken or offline |
| **Removed** | No longer in service |
| **Not launched** | Not open yet |
| **Not reporting** | The machine's reading is over a day old, so it has probably stopped reporting |
| **Unrecognised** | recycle.gov.sg sent a status this integration doesn't know yet. The raw status is in the sensor's *Machine status (raw)* attribute |

### How fresh is the status?

recycle.gov.sg doesn't show each machine's live reading. It copies all the machines' readings every few hours (every 4.8 hours on average), so a reading can be hours old. **Last reading** shows when that was.

A reading up to 2 hours old is shown as it is. An older one is read cautiously: machines that said they were full are often emptied in the meantime, and ones that said 80% have often filled up. So an old reading of 80% or full shows as **Maybe full**.

It checks for updates every 15 minutes, since asking more often only finds the same copy.

### Renamed machines

recycle.gov.sg sometimes renames machines without moving them (about 60 on 1 December 2026, such as *Cold Storage …* becoming *CS Fresh …*). When your machine is no longer listed by its name, the integration follows it to the machine within 30 m whose name is most alike, and keeps tracking that one. Your entity IDs stay the same, so dashboards and automations keep working. The device takes the new name, unless you renamed it yourself, and the Home Assistant log says which machine it followed.

## Switching or removing a machine

To switch to a different machine, first add the new one using the steps in [Add a BCRS machine](#add-a-bcrs-machine).

Then remove the old one:

1. Go to **Settings → Devices & services → BCRS Availability**.
2. Next to the machine you no longer want, click **⋮** and choose **Delete**.
3. Update any dashboard card that used it.

## Fancier cards

If you use these popular card collections from HACS or the Marketplace, you can copy a ready-made card:

- [Bubble Card version](cards/bubble-card.yaml): green, amber or red status pill plus today's hours
- [Mushroom version](cards/mushroom-card.yaml): coloured icon with status and today's hours

To use one:

1. Open the file above and copy everything in it.
2. On your dashboard, click the pencil icon, then **Add card**, and scroll down to **Manual**.
3. Paste it in.
4. Replace `fairprice_tampines_mall` with your machine. To find the right name, go to **Settings → Devices & services → BCRS Availability**, open your machine, and click its Status sensor. The entity ID is shown in its settings (cog icon).

## Something not working?

**Status shows "Unavailable".** Either recycle.gov.sg is down (wait a few minutes), or the machine has been removed from the site. Go to **Settings → Devices & services → BCRS Availability**. If it says the machine is "no longer listed", delete it and add another one. Renamed machines are followed automatically (see [Renamed machines](#renamed-machines)).

**Status shows "Not reporting".** recycle.gov.sg hasn't had a new reading from the machine for over a day. The machine may still work, but there's no way to tell from here.

**Postal code search says "Couldn't reach recycle.gov.sg".** Versions before 0.2.0 searched OneMap directly, which now needs an account. Update to the latest version.

**Hours today shows "Not listed".** The site doesn't publish opening hours for that machine. Its status still works.

**Can't find your machine.** Try fewer words (e.g. `Tampines` instead of `FairPrice Tampines Mall Level 1`), or search by postal code instead.

## About

This is a personal project. It's not affiliated with or endorsed by NEA, BCRS Ltd or recycle.gov.sg. It reads the public website's map data, which isn't an official API, so it may break if the website changes. To keep it polite, it checks each machine at most every 15 minutes.

Postal code search uses recycle.gov.sg's own location search, which is backed by [OneMap](https://www.onemap.gov.sg/). The icon uses the recycle symbol from [Material Design Icons](https://pictogrammers.com/library/mdi/) (Apache 2.0).

It's marked as Singapore-only in HACS, since BCRS machines only exist there.

[MIT licence](LICENSE).

### For developers

The status logic is in [`status.py`](custom_components/bcrs_availability/status.py), and finding a machine (including following renames) is in [`machines.py`](custom_components/bcrs_availability/machines.py). Run the tests with `python3 -m unittest discover tests` (no Home Assistant needed). Most cases are in [`tests/cases.json`](tests/cases.json). Machines are found by their saved coordinates plus exact name, not by the site's internal IDs, because recycle.gov.sg reissues those IDs.
