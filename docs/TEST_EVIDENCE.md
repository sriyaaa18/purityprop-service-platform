# Testing evidence

## 1. Automated tests

Command: `python -m pytest -v` (re-run it yourself and paste your own output + date)

| File | What it covers |
|---|---|
| `tests/test_platform.py` | Search & filters, record validation, service requests, booking, status rules, double-booking, slots, audit log, Smart match |
| `tests/test_analytics.py` | Demand weighting, supply counts, gap table, KPIs, unmet needs, recommendations, report, search log, simulated data |
| `tests/test_texts.py` | Every on-screen text key used by the pages exists; category and status labels exist |

```
plugins: anyio-4.15.1, platformdirs-4.13.5
collecting ... collected 36 items

tests/test_analytics.py::test_requests_weigh_more_than_searches PASSED   [  2%]
tests/test_analytics.py::test_simulated_can_be_excluded PASSED           [  5%]
tests/test_analytics.py::test_supply_count_is_area_aware PASSED          [  8%]
tests/test_analytics.py::test_gap_table_flags_unserved_area_as_high PASSED [ 11%]
tests/test_analytics.py::test_kpis PASSED                                [ 13%]
tests/test_analytics.py::test_unmet_needs_detects_service_nobody_offers PASSED [ 16%]
tests/test_analytics.py::test_recommendations_and_report PASSED          [ 19%]
tests/test_analytics.py::test_log_and_simulate PASSED                    [ 22%]
tests/test_platform.py::TestSearch::test_filter_by_category_and_area PASSED [ 25%]
tests/test_platform.py::TestSearch::test_area_match_ignores_case_and_spaces PASSED [ 27%]
tests/test_platform.py::TestSearch::test_keyword_search PASSED           [ 30%]
tests/test_platform.py::TestSearch::test_no_results PASSED               [ 33%]
tests/test_platform.py::TestSearch::test_real_record_requires_source_and_date PASSED [ 36%]
tests/test_platform.py::TestSearch::test_demo_records_are_always_labelled PASSED [ 38%]
tests/test_platform.py::TestSearch::test_update_record PASSED            [ 41%]
tests/test_platform.py::TestRequests::test_new_request_is_requested_not_confirmed PASSED [ 44%]
tests/test_platform.py::TestRequests::test_lookup_needs_matching_contact PASSED [ 47%]
tests/test_platform.py::TestRequests::test_past_time_rejected PASSED     [ 50%]
tests/test_platform.py::TestRequests::test_missing_fields_rejected PASSED [ 52%]
tests/test_platform.py::TestRequests::test_slot_from_other_professional_rejected PASSED [ 55%]
tests/test_platform.py::TestBookingStatus::test_confirm_sets_appointment_and_books_slot PASSED [ 58%]
tests/test_platform.py::TestBookingStatus::test_no_double_booking PASSED [ 61%]
tests/test_platform.py::TestBookingStatus::test_reschedule_then_user_accepts PASSED [ 63%]
tests/test_platform.py::TestBookingStatus::test_reschedule_needs_new_time PASSED [ 66%]
tests/test_platform.py::TestBookingStatus::test_reschedule_releases_slot PASSED [ 69%]
tests/test_platform.py::TestBookingStatus::test_cancel_frees_slot PASSED [ 72%]
tests/test_platform.py::TestBookingStatus::test_user_cannot_confirm_own_request PASSED [ 75%]
tests/test_platform.py::TestBookingStatus::test_cancelled_is_final PASSED [ 77%]
tests/test_platform.py::TestBookingStatus::test_every_change_is_logged PASSED [ 80%]
tests/test_platform.py::TestMatching::test_service_text_ranks_right_lawyer_first PASSED [ 83%]
tests/test_platform.py::TestMatching::test_only_requested_category_is_ranked PASSED [ 86%]
tests/test_platform.py::TestMatching::test_freshness PASSED              [ 88%]
tests/test_texts.py::test_every_used_key_is_defined PASSED               [ 91%]
tests/test_texts.py::test_no_empty_text PASSED                           [ 94%]
tests/test_texts.py::test_all_categories_and_statuses_have_labels PASSED [ 97%]
tests/test_texts.py::test_t_fills_placeholders_and_shows_unknown_keys PASSED [100%]

============================== 36 passed in 1.67s ==============================
```

## 2. Manual test script

Run `streamlit run app.py`, do each step, and add screenshots to `docs/screenshots/`.

| # | Step | Expected | Actual | Screenshot |
|---|---|---|---|---|
| 1 | Home → click a category tile (e.g. Land Surveyor) | Find page opens with that category pre-selected | | |
| 2 | Find → Category "Builder / Contractor", Area "Tambaram" | Alayam Constructions shown | | |
| 3 | Find → keyword that matches nothing | "No professionals match" message | | |
| 4 | Find → turn on "Show demo" | DEMO profiles appear with orange badge | | |
| 5 | Find → click **View profile** on any card | Profile page opens: name, category, all services, areas, labelled public contact, source link, date checked, check status, disclaimer, next open slots | | |
| 5b | Profile → **Request service** | Request form opens with that professional already selected | | |
| 6 | Request a service → pick a slot, fill name + contact → Submit | Ref code shown, "Request sent – NOT yet confirmed" | | |
| 7 | Submit with name empty | Error, nothing saved | | |
| 8 | Track my request → ref + contact | Status Requested, appointment "not confirmed yet" | | |
| 9 | Track → wrong contact | "No request found" | | |
| 10 | Professional portal → act as that professional → Confirmed → Save | Status Confirmed; slot shows Booked | | |
| 11 | Second request for the same time → try to Confirm | "Double booking" error | | |
| 12 | Portal → Rescheduled with new time + message | User sees the new time + message | | |
| 13 | Track → Accept new time | Confirmed at the new time; timeline shows every change | | |
| 14 | Track → Cancel | Cancelled; slot freed | | |
| 15 | Manage directory → REAL record without source | Error: REAL records need a source | | |
| 16 | Smart match → Architect, Adyar, "need house design and planning" | Invent Architects first with a Best match tag and reasons; no numeric score | | |
| 17 | Market gaps → Generate simulated searches | Recommendations, heatmap, unmet needs, report download | | |
