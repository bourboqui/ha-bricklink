# BrickLink for Home Assistant

Brings your BrickLink store into Home Assistant: open orders, what is waiting
to be picked or shipped, orders you placed as a buyer, and your inventory's
size, listed value and cost basis. It only reads data. What you do with it
(dashboards, notifications, automations) is up to you.

> **Not affiliated with BrickLink, Brick Owl or the LEGO Group.** BrickLink is
> a trademark of the LEGO Group.
>
> LEGO® is a trademark of the LEGO Group, which does not sponsor, authorize or endorse this project.

A sibling integration, [Brick Owl for Home Assistant](https://github.com/bourboqui/ha-brickowl),
offers the same sensors for Brick Owl stores.

## Installation

### From the Home Assistant marketplace

BrickLink is listed in the Home Assistant marketplace (HACS), so there is no
link to add.

1. In Home Assistant, go to **Settings → Marketplace** (or open **HACS** on
   older versions).
2. Search for **BrickLink**, open it and click **Install** (**Download** in
   HACS).
3. Restart Home Assistant if asked (**Settings → ⋮ → Restart Home
   Assistant**).
4. Go to **Settings → Devices & services → Add integration → BrickLink**.
   Enter the four credentials (see below) and submit.

### If it doesn't show up in the search

New listings can take a few hours to appear. Until then, add the repository
by its link:

```text
https://github.com/bourboqui/ha-bricklink
```

* **Marketplace:** **Settings → Marketplace → Add from link**, paste the link,
  then install as above.
* **HACS:** open the menu (⋮) → **Custom repositories**, add the link as an
  **Integration**, then download **BrickLink** as above.

### Manual

Copy `custom_components/bricklink` into your Home Assistant
`config/custom_components/` folder and restart.

## Getting API credentials

The integration needs the four OAuth values from BrickLink's
[API consumer registration page](https://www.bricklink.com/v2/api/register_consumer.page)
(you must be a seller):

| Field           | Where it comes from              |
|-----------------|----------------------------------|
| Consumer key    | Shown after you register         |
| Consumer secret | Shown after you register         |
| Token value     | Created when you add an access token |
| Token secret    | Created when you add an access token |

The setup form links straight to that page.

**IP address.** BrickLink asks for an IP address when you create the access
token, and may only accept requests from that address. The setup form shows
the public IP Home Assistant connects from, so you can enter it there or check
an existing token against it. To find it, the form makes one request to
[ipify](https://www.ipify.org) when it opens; nothing else is sent.

If that IP changes (for example on a home connection without a static IP),
BrickLink may start rejecting requests and Home Assistant will ask you to
re-authenticate; the re-authentication form shows the new address. *Whether
BrickLink enforces this, and whether `0.0.0.0` is accepted as "any address",
has not been confirmed yet.*

## Sensors

All entities belong to one service device named after the store. Every entity
can be disabled; those marked *off* start disabled and can be turned on in the
entity settings.

### Orders you received

| Sensor | Default | Notes |
|---|---|---|
| Open orders | on | Attributes: `by_status` counts and an `orders` list (ID, status, date, lots, pieces, subtotal; up to 50, newest first) |
| Open order lots / pieces | on | |
| Open order value | on | Sum of order subtotals |
| Orders to pick | on | With `orders` list |
| Lots to pick / Pieces to pick | on | |
| Value to pick | off | |
| Orders to ship | on | With `orders` list |
| Lots to ship / Pieces to ship | on | |
| Value to ship | off | |
| Latest open order | on | Timestamp of the newest open order; `order_id` attribute. Changes when a new order arrives |
| Oldest order to ship | on | Timestamp, handy for "ship within N days" reminders |
| Oldest order to pick | off | |
| Orders *STATUS* | off | One per status in your mapping |

### Orders you placed (inbound)

| Sensor | Default |
|---|---|
| Inbound orders (with `by_status` and `orders`) | on |
| Inbound lots / pieces / value | off |

### Inventory

| Sensor | Default | Notes |
|---|---|---|
| Inventory lots / pieces | on | |
| Inventory value | on | Quantity × listed unit price |
| Inventory cost basis | on | Quantity × *My Cost*; `lots_with_cost` attribute. A *My Cost* of 0 counts as not set (see below), so this sensor only appears once some lots have a cost |
| New / used pieces in inventory | off | |
| Unlisted lots / pieces | off | Lots in your stockroom |

### Buttons

**Refresh orders** and **Refresh inventory** fetch fresh data immediately.

Two more buttons, under **Configuration** on the store's device page, change
which sensors are shown:

* **Show all sensors** turns on every sensor of the store that is disabled or
  hidden, including the ones that start out disabled. Home Assistant reloads
  the integration about 30 seconds later, and the new sensors appear then.
  Showing more sensors does not cost extra API calls.
* **Hide optional sensors** turns off again only the sensors that start out
  disabled (the rarely used ones and the per-status counts). Sensors that are
  on by default stay on, even if you had turned them off before.

No buyer names, addresses or emails are read into Home Assistant.

## Options

Open **Settings → Devices & services → BrickLink → Configure**:

| Option | Default | |
|---|---|---|
| Order poll interval | 10 min | Minimum 5 |
| Inventory poll interval | 60 min | Minimum 30 |
| Open order statuses | PENDING, UPDATED, PROCESSING, READY, PAID, PACKED | |
| To pick statuses | PAID | |
| To ship statuses | PROCESSING, PACKED | |
| Track inbound orders | on | Turn off if you never buy, to save API calls |
| Inbound order statuses | PENDING … SHIPPED | |

The default pick/ship mapping reflects one seller's workflow; adjust it to
match yours.

## API usage

BrickLink allows 5,000 calls a day. One order refresh costs one call (two with
inbound tracking). BrickLink returns the whole inventory in one response, so
an inventory refresh costs two calls (the second confirms there is nothing
more). At the defaults that is about 300 calls a day.

Only orders that are not *filed* on BrickLink are read, so filing finished
orders keeps the responses small.

## Known limitations

* **Zero cost counts as no cost.** BrickLink reports a *My Cost* of 0 for
  lots where you never entered one, so a lot that really cost nothing cannot
  be told apart from one with no cost. The integration treats 0 as not set,
  matching Brick Owl. Lots at 0 are left out of the cost basis and of
  `lots_with_cost`. This may be revisited.

## Troubleshooting

* **Re-authentication requested:** BrickLink rejected the credentials; see
  the IP address note above.
* **Inbound sensors unavailable:** the buyer-orders request failed; the log
  says why. The store sensors keep working.
* To report a bug or ask for a feature, [open an issue](https://github.com/bourboqui/ha-bricklink/issues/new/choose)
  and fill in the form. Home Assistant's log page also links there from this
  integration's errors. Attach diagnostics (integration page → ⋮ →
  **Download diagnostics**); they contain counts and settings only, never
  credentials. Issues are public, so remove customer details from anything
  you paste.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## Support

If this integration saves you time, you can
[buy me a coffee](https://buymeacoffee.com/bourboqui).

[![Buy me a coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-support-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/bourboqui)

## License

[Apache 2.0](LICENSE). See [NOTICE](NOTICE) for trademark notices.

LEGO® is a trademark of the LEGO Group, which does not sponsor, authorize or endorse this project.
