# Decisions

Where the brief was unclear, we chose the simplest option and wrote it down here.

1. **Weekly step-down is linear from the start date.** Week *n* of using the app (days 0–6 = week 1) may be at most `n × 15%` below baseline. This is deterministic and doesn't depend on past advice, which changes with the weather.
2. **The 65% minimum rarely applies by itself.** We only ever advise between the need and the baseline, so the advice is always ≥ need. The `min_fraction_of_need` clamp still runs as a final guard, and it matters if `target_fraction_of_need` is ever set below 1 (deficit irrigation).
3. **RO volumes use the advised litres, not the raw need.** The farmer applies the advised amount, so the RO water and brine are worked out from that.
4. **Bad RO readings give no RO advice.** If the RO output EC is ≥ well EC, RO can't lower salinity. We set the RO share to 0 and add the note `ro_ineffective`.
5. **The "why" line comes from translation keys.** The logic returns keys (`hotter`, `windier`, `similar`, …) and the frontend translates them. No sentences are stored in the advice logic.
6. **Negative savings count.** If a farmer logs more than their baseline, that day's saving is negative. Hiding it would overstate our results.
7. **The baseline is stored in litres.** If the farmer gives minutes, we convert with the flow rate at sign-up. If they give minutes but no flow rate, we ask for litres instead.
8. **Monthly ET0 fallback comes from Open-Meteo archive data** (Liwa, 2015–2024), so the fallback table isn't made-up numbers.
9. **Kc is 0.95 and canopy cover is 0.45**, from published studies. The default well EC (4.0) and RO EC (0.5) are assumptions, used only until the farmer gives a reading. Sources are in [FORMULAS.md](FORMULAS.md#sources).
10. **Weather fetch gets yesterday and today in one call** (`past_days=1`), so the "why" line can compare the two days without a second request.
11. **Fallback weather is not cached.** If Open-Meteo is down, the advice uses the fallback, and the next request tries the live fetch again. Only live values are cached and used as "last good".
12. **UAE time uses a fixed UTC+4 offset.** The UAE has no daylight saving, and this avoids needing the `tzdata` package on Windows.
13. **The weather cache sits behind a small storage interface** (`WeatherStore`). Step 2 uses an in-memory store; step 3 swaps in the `weather_daily` database table with no change to the logic.
14. **SQLite for local dev and tests; Postgres (Supabase) in production.** Same code, chosen by `DATABASE_URL`. Tables are created on startup. There are no migrations yet, so a column change needs a fresh database or a manual `ALTER`.
15. **Advice is cached per farm per day** in `advice_daily`. It's reused only if it was built on live weather and the current `CONFIG_VERSION`. A new salinity reading recomputes today's advice. Past days keep the advice the farmer already followed, so past results don't change.
16. **Step-down weeks count from the farm's `start_date`** (the UAE date of sign-up).
17. **One Done log and one salinity reading per farm per day.** Sending again that day replaces the earlier value. A log can't be dated in the future or before sign-up.
18. **RO hours need the RO unit's output (L/h)**, so we added an optional `ro_output_lph` field to the farm. Without it, RO hours aren't shown. RO hours and brine avoided are counted only on logged days that have stored advice (we need that day's blend share), and never more than 24 hours a day.
19. **The salinity warning** compares the latest well EC with the oldest reading in the 28 days before it, and warns if it's more than 5% higher. The thresholds are in config.
20. **The CSV export is anonymised by default** (Farm A, Farm B, …). Add `?anonymize=false` to include names. Codes follow the farm id, so a farm keeps its code when another is deleted. The demo farm is left out. Contact names and phones are never exported.
21. **The team page is off unless `ADMIN_PASSWORD` is set.** The password goes in the `X-Admin-Password` header.
22. **The demo farm has a fixed token, `demo-liwa`**, so its link never changes. Re-running the seed resets it.
23. **Western digits (0–9) in both languages.** Numbers show as 160, not ١٦٠. They're common in the UAE and easier to match against pump timers and meters. Inputs still accept Arabic-Indic digits typed on Arabic keyboards.
24. **Number inputs are text fields with a decimal keypad** (`inputMode="decimal"`), not `type="number"`. Some phone browsers reject Arabic-Indic digits in number fields.
25. **Charts read left to right in Arabic too.** Time goes left to right on the salinity chart in both languages. The rest of the page is RTL.
26. **Language order:** a `?lang=ar` or `?lang=en` in the link, then the last choice on that device, then the browser language. The team can send Arabic links: `/f/<token>?lang=ar`.
27. **Arabic text is a first draft written by the developers.** A native speaker from the team should review `frontend/src/locales/ar.json`, especially the farming terms, before the final demo.
28. **The salinity, results and team pages load on demand**, so the Today screen loads quickly on a phone. The chart library is large.
29. **The Done button sits right under the main number**, so it's visible without scrolling on a small phone.
30. **On server start, the demo farm is created only if missing** (`python -m app.seed --if-missing`). Restarts on Render's free plan don't wipe it. Run `python -m app.seed` to reset it.
31. **The last RO salinity is kept.** The RO field is optional, so an empty field means "not measured", not "use the default".
32. **Only UAE locations are accepted** (a box, latitude 22.5 to 26.5 and longitude 51 to 56.6), because the constants are for farms here. It also covers some land just across the borders.
33. **At most 5,000 litres per palm per day**, for the usual amount and for logs. Higher is a typing mistake. The form also asks the farmer to confirm anything under 20 or over 1,000.
34. **A comma before three digits separates thousands** (`1,000` = 1000). Any other comma is a decimal (`4,5` = 4.5). The form shows how it read the number.
35. **Rate limits are kept in memory.** One free server doesn't need a shared store.
36. **Privacy choices** are in [PRIVACY.md](PRIVACY.md).
37. **Savings in dirhams use the farmer's own pumping cost.** We have no sourced price for pumped groundwater, so we show no money until the farmer gives a cost.
38. **Listen uses the phone's own voice.** It needs no service or key. If the phone has no voice for the language, the app says so.
39. **WhatsApp opens with the message ready** and the farmer sends it. Automatic messages would need a business account and the farmer's consent.
40. **Three features from the original out-of-scope list were added on the team's request:** frond pickup, the photo ripeness check, and the map at sign-up. None of them changes the water advice.
41. **Frond pickup is a request, not a live booking.** It appears on the team page, where someone must confirm the day and arrange the transport. A farm can have one open request at a time, up to 60 days ahead.
42. **The pickup phone number is shown only on the team page.** Anyone with a farm's link can open its pages, so the number isn't sent back there.
43. **The photo check uses Claude (`claude-opus-5-5`) and only picks a stage from a fixed list.** The advice for each stage comes from the translation files. If Claude declines a photo, the API may retry it on another Claude model (`fallbacks`).
44. **Photos aren't stored by our app.** The phone shrinks each photo first, which also removes hidden data such as GPS. The farmer is told it goes to an AI service.
45. **Photo checks have daily limits** (10 per farm, 100 in total) because each one costs money. Failed attempts count too.
46. **The colour guide always works,** even without an API key. The stage descriptions need review by a date expert.
47. **The map uses OpenStreetMap,** which is free and needs no key. It loads only when opened. It shows roads and place names, not satellite images.
48. **The photo check can also use Google Gemini, which has a free tier.** The team has no paid Claude account. If `GEMINI_API_KEY` is set, Gemini is used (model `gemini-flash-latest`, or `GEMINI_MODEL`; if it is busy or its free quota is used up, it tries `gemini-flash-lite-latest` once); otherwise Claude if its key is set; otherwise only the colour guide. Gemini gets the same prompt and the same fixed list of stages. On the free tier Google may use the photos to improve its products, so the privacy notice says so.
49. **Groq is a second free service for the photo check.** Gemini's free model was often too busy (error 503). With `GROQ_API_KEY` set, Groq is tried when Gemini fails, and Claude after that. Groq's default model is `qwen/qwen3.8-27b`, the one its vision docs name; `GROQ_MODEL` changes it without a code change.
50. **Live weather has a second route.** Open-Meteo limits requests per address, and Render's free plan shares its address with other apps. When the direct request is refused, the API repeats it through `/weather` on our own web app (`frontend/vercel.json`, `WEATHER_BACKUP_URL`). Only the rounded location is sent.
51. **The design comes from Liwa:** palm green, dune sand, irrigation water and ripe dates. The logo is a date palm whose trunk becomes a drop of water. El Messiri (headings) and Readex Pro (text) were drawn for Arabic and Latin together, and we serve them ourselves, so no font company sees our visitors.
52. **The palm on Today is a picture of the numbers, not a soil measurement.** The water level is today's advice and the dashed line is the farm's usual amount.
