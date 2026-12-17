# Privacy and security

Team record of what personal data we hold and how we protect it. The notice farmers read is the **Privacy** page in the app (`frontend/src/locales/*.json`, section `privacy`).

The app is designed around the UAE Personal Data Protection Law (Federal Decree-Law 45 of 2021, "PDPL"). **This is not legal advice, and nobody qualified has reviewed it yet.** See [Before real farmers use it](#before-real-farmers-use-it).

## What we hold

| Data | Why | Who receives it |
|---|---|---|
| Contact name, phone (optional), farm name | Identify the farm and contact the farmer | Supabase (database), Render (API) |
| Location, rounded to about 1 km | Weather for the farm | Same, and Open-Meteo (coordinates only) |
| Farm details, pumping cost (optional), water logs, salt readings | Daily advice and measured savings | Same |
| Consent: wording version, time, both answers | Proof of consent | Same |
| Frond pickup requests: day, size, note | Arrange the collection | Same; the team sees name, phone and location on the team page |
| Date photos | Ripeness stage | Whichever AI services have a key, tried in turn: Google (Gemini API), Groq, Anthropic (Claude API). Not stored by us. On Gemini's free tier Google may keep and use them to improve its products, so the notice says so. We store only the stage and date, for the daily limits |
| Map views | Choosing the farm location | OpenStreetMap tile servers see the visitor's IP and the area shown |

Vercel serves the web pages and sees visitors' IP addresses. The API uses IP addresses in memory for rate limits and does not store them in the database. Hosting providers keep their own logs.

## How the law's requirements are covered

| Requirement | In the app |
|---|---|
| Clear, specific consent that can be proved | Two unticked boxes at sign-up (use of data; storage outside the UAE), stored in `consents` |
| Tell people before collecting | Privacy page in English and Arabic, linked beside the boxes |
| Withdraw, erase | **My data → Delete my farm** removes every row at once |
| Access, portability | **My data → Download my data** (JSON) |
| Correction | **My data → Save my details** |
| Collect only what is needed | Phone is optional, location is rounded, no ads, no trackers |
| Keep only as long as needed | Farms that record nothing (log, reading, pickup or photo check) for `RETENTION_DAYS` (365) are deleted when the API starts |
| Security | See below |

When the notice or the consent text changes, update `CONSENT_VERSION` in `backend/app/privacy.py`. When a new table holds farm data, add it to `FARM_TABLES` in the same file, so export and deletion include it.

## Security

- Farm links hold a random token. They are kept out of logs, referrers and search engines. Anyone who has the link can open the farm, so farmers should not share it. The WhatsApp button on the Today screen sends only the advice. The one shown after sign-up sends the link, so the farmer can keep it.
- Limits per address: 300 requests a minute, 20 sign-ups an hour, 5 wrong team passwords in 15 minutes. Requests over 16 KB are refused.
- The limits are counted in memory. They reset on restart and do not stop a large distributed attack.
- Online, the team page stays off unless `ADMIN_PASSWORD` has at least 12 characters.
- Errors are logged on the server without personal data, and the visitor sees a plain message.

## If data leaks

1. Stop it: change `ADMIN_PASSWORD` and the database password, or suspend the Render service.
2. Write down what happened, when, which farms and which data.
3. Tell the affected farmers and the UAE data protection regulator without delay. Get legal help with the notice.
4. Fix the cause and add a test for it.

## Before real farmers use it

- [ ] A qualified person reviews the notice, the consent text and the transfer of data outside the UAE.
- [ ] Set `VITE_PRIVACY_CONTACT` to a monitored email address.
- [ ] Choose hosting regions and accept the providers' data processing terms.
- [ ] Confirm the 365-day retention period.
- [ ] A native speaker reviews the Arabic notice and consent text.
