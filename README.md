# Urban Company Lock for Home Assistant

This custom integration reads a Native lock's display name and battery level from the Urban Company website homescreen response. It creates a lock device in Home Assistant with two sensors:

- **Lock name** — the name shown on the Urban Company card.
- **Battery** — the percentage parsed from the card description, for example `Battery: 70%`.

The battery is not returned as a separate numeric field in the captured response. It is text in the lock card's `description` field, so this integration extracts the number and publishes it as a percentage sensor. Lock control, door state and activity are not implemented because the captured web requests do not yet establish those capabilities.

## Install

### HACS custom repository

1. In HACS, open **Integrations** and choose **Custom repositories** from the menu.
2. Add `https://github.com/Nope-o/urban-company-lock-ha` as an **Integration**.
3. Install **Urban Company Lock** and restart Home Assistant.

### Manual install

Copy `custom_components/urbancompany` into the `custom_components` directory of your Home Assistant configuration, then restart Home Assistant.

## Set up

The Urban Company website asks for a browser CAPTCHA at sign-in. Home Assistant cannot complete that browser challenge, so sign in on the website first and copy the session-bound request values locally. The captured lock-discovery request does not send the `validateLogin` response token as a Bearer token; it reuses the browser's `x-device-id` and `x-session-id`.

1. Sign in at [urbancompany.com/auth](https://www.urbancompany.com/auth) and open the page showing your lock.
2. In Chrome DevTools **Network**, open the successful `getDiscoveryScreenData` request where `discoveryPage` is `store_homescreen` and the response contains the lock.
3. Copy `x-device-id` and `x-session-id` from **Request Headers**. These are the only values the integration asks for.
4. In Home Assistant, go to **Settings → Devices & services → Add integration → Urban Company Lock** and enter both values. Do not share them or a raw HAR.

The integration first asks only for the two request header values. If those IDs do not return the lock card, Home Assistant asks for the city, saved-address fields, and coordinates from the successful browser request. It polls the store homescreen every five minutes.

The initial minimal request does not send a city or address. The follow-up form uses the exact page context from the browser capture.

If the browser session expires, open the integration's **Configure** page and replace the values with those from a fresh website sign-in. The integration validates them before saving.

## Development

Python 3.11 or newer is required for the local checks:

```sh
python3 -m unittest discover -s tests -v
```

The original value-free HAR summarizer remains available for API discovery. Keep raw HAR files private; they contain tokens, cookies and account information. See [API discovery notes](docs/api-discovery.md) for the captured endpoint details.
