# Port Window

[Open Port Window](https://coolcode.ca/portwindow/) · Published cruise schedules with clear source years and personal planning buffers.

<!-- coolcode:guide -->
Choose a port and its published schedule year, search any vessel in that source, and filter dates. Pacific coverage includes Vancouver, Victoria and Juneau. Maritime coverage includes Halifax, Charlottetown, Saint John, Sydney and Louisbourg, with an explicit availability notice when an official schedule cannot yet be downloaded.

Choose Halifax and check the source panel before planning a visit. An automated access problem leaves the number of calls unknown. Compare Charlottetown or Saint John, where a release notice can explain why a schedule is missing. For Halifax or Vancouver, open Harbour Now to check vessel observations separately.

Compare cruise ship pilotage fees for the same ship in Halifax, Saint John, Sydney and Charlottetown. Try one trip or both directions, then pick a bar to see which charge applies. The June 2026 examples exclude extras and cannot establish a particular operator’s bill.

Each port keeps its own year and last successful check. Sydney and Louisbourg currently publish 2026 schedules, while the Pacific sources publish 2027. Past sailing dates are labelled as a prior season. A fresh download of an old schedule does not turn it into an upcoming schedule. Halifax's public source is currently inaccessible to the collector; Charlottetown says its schedule is coming soon, and Saint John says the 2027 release is expected in January. Their official links stay prominent.

Use the daily calendar to compare scheduled entries and peak overlap among intervals with both times. It does not estimate crowds or passenger numbers. Set your own minutes after arrival and before departure to estimate a planning window; your operator decides disembarkation and all-aboard times. Blank times remain unknown, 24:00 means the end of that date, and separate overnight rows remain separate.

Favourites stay in this tab until you explicitly save them on this device. Export complete filtered intervals as an ICS calendar file, including source years, source links and each port's real check time. Historical captures retain their original coverage. The changes view records observed additions, removals and time changes.

Sources are checked independently every day. If one fails, its earlier verified rows and their original check time remain visible while other ports can update. An unavailable port without a prior capture shows no fabricated calls. Always confirm plans with the official port source and your cruise operator.
<!-- /coolcode:guide -->

[Compare cruise ship pilotage fees](https://coolcode.ca/portwindow/cruise-ship-pilotage-fees/)

The schedule and daily calendar distinguish a missing source (call count unknown), dates outside that port’s captured schedule and a search with no matches. The results count shows how many entries can be exported. The calendar button stays disabled when none have a complete interval. Season labels use the local date at the port, including on the last sailing day.

## Comparing a day

The schedule opens a timeline on the earliest matching date with the highest known overlap. Change the preview date without narrowing the calendar export. The timeline follows the active filters and preserves the date while it still matches. Each ship links to the port source. Incomplete times stay visible without an invented bar.

[Compare Vancouver calls on May 14, 2027](https://coolcode.ca/portwindow/?port=VAN&date=2027-05-14#timeline). A day link opens the latest schedule for that port and date with all ships included. It excludes private favourites, search text and planning buffers. Historical captures have no latest-day link.

## Build and check

No paid service or API key is required. Python 3.12+, PyMuPDF 1.26.6 for collection/tests and Node 24 are used in CI.

    python3 -m pip install -r scripts/requirements.txt
    python3 scripts/refresh.py
    node --test tests/*.test.mjs
    python3 -m unittest discover -s tests -v
    python3 scripts/build.py
    python3 -m http.server 8000 --directory dist

The builder is offline. It gives HTML-referenced CSS, JavaScript imports and the public capture one deterministic content version, preventing a returning browser from mixing old modules with a newly published interface. Browser checks use tests/browser-requirements.txt and CHROMIUM_PATH; CI uses installed google-chrome on Ubuntu 24.04. Do not commit dist.

## Actual source coverage

These are observations from the November 25, 2026 integration check, not fixed future counts:

| Port | Official source | Published coverage |
| --- | --- | --- |
| Vancouver | [CLAA schedule index](https://claalaska.com/?page_id=1250) | 369 entries, 2027; October 2, 2026 edition |
| Victoria | [CLAA schedule index](https://claalaska.com/?page_id=1250) | 320 entries, 2027; October 2, 2026 edition |
| Juneau | [CLAA schedule index](https://claalaska.com/?page_id=1250) | 699 entries, 2027; October 2, 2026 edition |
| Halifax | [Port Halifax](https://www.porthalifax.ca/cruise/cruise-schedule/) | No complete verified capture; normal collection returns HTTP 403 |
| Charlottetown | [Port Charlottetown](https://portcharlottetown.com/upcoming-cruise/) | Official page says the schedule is coming soon |
| Saint John | [Port Saint John](https://www.sjport.com/cruise-schedule) | 2026 season ended; official page expects its 2027 schedule in January |
| Sydney | [Port of Sydney](https://www.sydneyport.ca/cruiseschedule) | 90 entries, April 9–November 3, 2026; tentative April 29 edition |
| Louisbourg | [Port of Sydney / Louisbourg](https://www.sydneyport.ca/cruiseschedule) | Six entries, September 9–October 15, 2026; no edition date printed |

On December 18, 2026 both official Halifax hosts returned HTTP 403 for `robots.txt`. The collector stopped there. This result cannot establish whether the schedule itself is available. The Halifax browser attempt also failed. Earlier indexed search excerpts were incomplete and were not used to fabricate a full snapshot. Charlottetown's vendor retail hours are not vessel arrival/departure times and are not ingested. No current reliable official call schedule was found for Digby or Summerside; Pictou's reviewed page still described 2025, so those ports are not represented as current coverage.

Each source organization owns its original publication. Port Window normalizes factual dates/times with attribution and links, does not mirror PDFs, and does not claim endorsement or a blanket open-data licence. Source access uses ordinary public requests and respects robots.txt. It does not bypass authentication or challenges.

## Collection and failure handling

config/ports.json declares each port's adapter, source, IANA timezone and record floor. The CLAA adapter discovers the current linked PDF, verifies port/year/weekday alignment and reads positioned calendar blocks. The Sydney/Louisbourg adapter follows the current labelled download links, reads explicit full-year rows and verifies the named PDF title. The public HTML adapter accepts dated vessel tables with arrival/departure headers; ambiguous schedule years are rejected. If the Halifax page announces that a future schedule will be available soon, the collector treats the release as pending. The announced year cannot date a table containing only months and days. A failed access check still leaves publication unknown. Missing values stay null. Ship labels preserve source abbreviations and footnotes.

For a blocked port, run `python3 scripts/refresh.py --only SYD LOU` on a network with access. Use any configured port codes with the existing capture. This checks the same publisher links, robots policy and schedule rows as a full run. Other ports retain their own dates and records. Review the changes, run the normal tests and build, then commit the updated files under `web/data/`. A later failed run keeps the separate successful check date and displays the failure. Use a full run when changing coverage.

Sources fail independently. On HTTP 429 the collector honours short Retry-After delays before retrying. Longer delays defer that source to the next run. A malformed PDF, access denial, robots restriction, unknown layout or unexpected count drop retains that port's earlier verified rows. Its status becomes retained, its last successful checked_at stays unchanged, and its attempted_at advances. A newly configured failed source is unavailable with zero rows and no successful check. A verified release notice is pending: its availability-check time is recorded separately from a nonexistent schedule check. No valid source and no prior rows means the refresh fails without writing public files.

When a port has posted a release notice and the next request fails, the previous notice and its check date remain visible alongside the new failure. A confirmed notice never supplies a schedule date or a sailing. Each Sydney and Louisbourg PDF page must account for its printed time ranges, even if one date is malformed. The build verifies saved call IDs and calendar timestamps against each port’s local dates, times and timezone. It also matches every port’s published status and counts to the same capture before producing the Harbour Now feeds.

web/data/index.json uses schema 2 with per-port season, status, checked_at, attempted_at, availability_checked_at, source edition and coverage count. Historical schema-1 Pacific captures remain readable. web/data/status.json is a small hashed probe with:

- checked_at: the **oldest successful check among ports with available schedules**, including retained data.
- attempted_at: the latest collector attempt; this is not a data-freshness timestamp.
- state: ok only when every configured source has a successfully checked schedule; otherwise partial.
- successful_count, failed_count and pending_count, plus per-port status and real check times.

For checks without a new table, `check_outcome` distinguishes an explicit release notice (`pending`), access policy (`policy`), transport (`download`) and rejected data (`validation`). The row state stays `retained` if a prior season exists. A new release notice counts only as pending, even when that earlier season is shown. A later failure keeps any last verified notice separately with its date. Summary files for Harbour Now carry these optional fields. Legacy captures remain readable. To retry the three Maritime HTML sources, run `python3 scripts/refresh.py --only HAL CHT SJN`. Inspect the individual results. An unavailable rules file stops the collector before it requests the schedule.
- count, port_count, configured_port_count and the actual published seasons.

Thus a blocked source cannot silently receive a fresh check date. If all sources fail but old rows exist, the public availability report can update while the schedule check remains old. The homepage/watchdog uses checked_at, never attempted_at. The app warns when an available schedule is older than 72 hours.

Up to six earlier changed captures and 100 observed differences are retained. Captures retain original seasons and port coverage. Source editions are not replaced by run dates. Ship-name/date changes appear as removal/addition; pagination changes alone are not time changes.

## Expand or customize

Pilotage is a dated reference. The [Atlantic Pilotage Authority guide](https://www.atlanticpilotage.com/pilotage-and-other-charges/customer-guide-to-charges/) effective 1 June 2026 was reviewed on 6 December 2026. The existing Pages job checks the listed guide and PDF digest separately from schedules. A change or failed check produces a warning and leaves the dated edition in place. This check never advances the manual review date or the schedule probe.

When a guide changes, check Table 1, appendices A/B, and sections B.2.d–i. Edit rates by schedule code in `web/pilotage.mjs`. Each new entry gets a bar, breakdown and port link. Update the examples, preset measurements (length, breadth, moulded depth in metres and GT), exclusions, exceptions, review date and source links in `web/cruise-ship-pilotage-fees/index.html`. Presets are hypothetical and visitor measurements stay in memory. Verify the new PDF before replacing its SHA-256 in `scripts/check_pilotage.py`. Run that script, update expected amounts in tests, tool.json and this guide, run the checks above, then push to main for Pages and sync the catalogue and sitemap. Arithmetic keeps full precision until display, so two trips can differ by a dollar from twice the rounded figure. No ship or tariff is inferred from a schedule date.

Edit config/ports.json to add a reviewed official port with a unique code, display name, region, IANA timezone, adapter and defensible minimum_calls floor. The CLAA source has an explicit configured year; Maritime PDF/HTML adapters derive the year from the actual publication. A new HTML layout or ambiguous season must be reviewed before its data is accepted. The frontend derives ports, years, searches and counts from the source data, not a starter list.

Run collection, tests and build; review the per-port outcomes and commit source/configuration/captures to main. Successful main builds deploy through GitHub Actions. Historical captures preserve earlier coverage when changing sources or seasons. A pending release will be accepted automatically only if its resulting publication matches the validated adapter; otherwise it remains visibly unavailable for review.

Personal search text, buffers and favourites stay in the visitor's browser. Storage happens only when Save is clicked. Sources and standard CoolCode aggregate visit reporting make ordinary public requests.

## Schedules and integration

.github/workflows/pages.yml runs daily at 10:43 UTC. Its source step is “Refresh official port schedules”. It reports individual source failures as visible workflow warnings, tests, commits the validated capture/status and deploys Pages. The independent CoolCode scheduler should dispatch pages.yml daily. The separate allowlisted schedule guard renews managed schedules; a successful guard is not evidence of fresh source data.

tool.json supplies the card, source note and /portwindow/data/status.json probe. The probe paths checked_at and count are unchanged, but the label is now “Oldest available schedule checked”. Central integration must update the guide and named collection step. The existing /portwindow/ Cloudflare route needs no secret or additional API.

## Limits

This is a published-call planning tool, not a live arrival board, booking engine, fare finder or occupancy service. Past seasons are historical information. Unknown or non-same-day intervals are excluded from timed overlap and calendar export. Calendar files are dated exports, not subscriptions; re-export after checking for changes.


A link such as `https://coolcode.ca/portwindow/?port=VAN` opens the corresponding port. The offline build also derives one `data/ports/CODE.json` from each port in the checked capture. Each file contains that port's calls, source URL, local timezone, coverage state and per-port timestamps. These files also publish a port's pending or unavailable state when it has no verified calls. Harbour Now reads this smaller file when a visitor chooses the corresponding harbour. The daily Port Window collection updates both views.
