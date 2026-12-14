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
9. **Placeholders for Kc (0.9), cover factor (0.5), default well EC (4.0) and default RO EC (0.5).** The app needs these values to run. Each one is marked `PLACEHOLDER` in config and must be replaced with a justified value before the final MVP.
10. **Weather fetch gets yesterday and today in one call** (`past_days=1`), so the "why" line can compare the two days without a second request.
11. **Fallback weather is not cached.** If Open-Meteo is down, the advice uses the fallback, and the next request tries the live fetch again. Only live values are cached and used as "last good".
12. **UAE time uses a fixed UTC+4 offset.** The UAE has no daylight saving, and this avoids needing the `tzdata` package on Windows.
13. **The weather cache sits behind a small storage interface** (`WeatherStore`). Step 2 uses an in-memory store; step 3 swaps in the `weather_daily` database table with no change to the logic.
