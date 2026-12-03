# Odoo 20 Community parity

The comparison uses Odoo Mates Accounting Community 20.0.1.7.8 and the Odoo 17 GHX baseline at `46c6e47`. The two packages run with separate PostgreSQL databases, add-ons paths and filestores. Each browser context signs in to one local instance, and the fixture uses synthetic contacts and amounts.

The dependencies below are direct. Names without a `ghx_` prefix are Odoo Community modules. Each module has install and update coverage through the umbrella. The verification column identifies the tests and screens for its feature coverage.

| Reference add-on | GHX add-on | Dependencies | Workflows, reports and exports | Verification |
|---|---|---|---|---|
| `om_account_accountant` | `ghx_account_accountant` | The other 19 GHX add-ons | Accounting and Review menus, journal creation, invoice signature, credit limits and overrides, split journal items, invoice and bill posting | Accountant, credit-limit, split-line and menu tests. Browser dashboard, invoice and bill workflows. |
| `accounting_pdf_reports` | `ghx_account_pdf_reports` | `account` | Annual report, profit and loss, balance sheet, cash flow, aged receivables and payables, partner and general ledgers, trial balance, journal audit, tax grids and closing | Report calculation, branch scoping, opening balance, aging and tax tests. Browser aging PDF and ledger comparison. |
| `om_account_asset` | `ghx_account_asset` | `account` | Asset acquisition, depreciation board, batch and scheduled posting, pause, revaluation, disposal, depreciation schedule and asset analysis | Asset lifecycle and journal-entry tests. Depreciation schedule and asset list. |
| `om_account_budget` | `ghx_account_budget` | `account` | Positions, analytic and account budgets, approval, forecasts, commitments, actuals, audit and budget-vs-actual PDF | Budget computation, state and migration tests. Budget list and analysis. |
| `om_fiscal_year` | `ghx_account_fiscal_year` | `account`, `mail` | Fiscal years, period tasks, year-end closing and retained earnings, tax and fiscal lock dates | Lock, period, fiscal date and year-end tests. Closing tools. |
| `om_recurring_payments` | `ghx_account_recurring_payments` | `account`, `mail` | Templates, scheduled payment generation, skipped or failed payments, automatic posting | Recurrence, failure activity and posting tests. Recurring payments list. |
| `om_account_daily_reports` | `ghx_account_daily_reports` | `account`, `ghx_account_pdf_reports` | Day, cash and bank books with report periods and running balances | Daily-books calculations, rendering and menu access tests. Day Book wizard. |
| `om_account_followup` | `ghx_account_followup` | `account`, `mail`, Python `xlsxwriter` | Levels, exclusions, due and promised dates, email/reminder and manual follow-up, customer/vendor statements in PDF and Excel | Follow-up, statement, reminders and access tests. Browser customer statement export, validated against posted entries. |
| `om_account_reconcile` | `ghx_account_reconcile` | `account` | Statement reconciliation and undo, open items and split/partial matching, rules, automatic matching and reconciliation statement PDF | Matching, dashboard, statement and browser tour tests. Playwright payment-to-bank reconciliation. |
| `om_account_bank_statement_import` | `ghx_account_bank_statement_import` | `account`, Python `openpyxl` | CAMT, MT940, OFX/QFX, QIF, CSV and Excel import, reusable mappings, deduplication and journal routing | Parser, routing and duplicate-import tests. Bank Import Statement wizard. |
| `om_account_bill_ocr` | `ghx_account_bill_ocr` | `account`, Python `pypdf`. Optional Tesseract and Poppler. | Text PDF extraction, scan and photo OCR, vendor matching, taxes, bill lines and vendor profiles | Synthetic PDF extraction and OCR parser tests, scan/photo fixtures, profile view. |
| `om_account_cash_forecast` | `ghx_account_cash_forecast` | `account` | Weekly/monthly liquidity forecast, overdue and in-transit amounts, recurring projected flows, cash forecast PDF | Forecast rows and balances, overdue and recurrence tests. Cash Forecast wizard. |
| `om_account_check_printing` | `ghx_account_check_printing` | `account_check_printing` | Per-journal cheque format and field placement, check numbers, payment check PDFs | Format, journal setting and report tests. Cheque Formats view. |
| `om_currency_rate_update` | `ghx_currency_rate_update` | `account`, `mail` | Scheduled and manual updates, fallback, change thresholds, source selection, alerts and provider credentials | Mocked provider data, configuration, policy and scheduler tests. |
| `om_currency_revaluation` | `ghx_currency_revaluation` | `account` | Closing rate, open foreign balances, unrealized gain/loss, report, adjustment and reversal | Foreign balance, cutoff, uncovered rates and adjustment/reversal tests. Currency Revaluation wizard. |
| `om_print_journal_entry` | `ghx_print_journal_entry` | `account` | Journal voucher PDFs and Print-menu binding, optional columns and tax summary | Print binding, content and optional-column tests. |
| `om_spreadsheet_account` | `ghx_spreadsheet_account` | `spreadsheet_dashboard_account` | Accounting overview, balance sheet, profit/loss, cash, receivables/payables, fiscal filters and account balance formulas | Dashboard formula, fiscal date and aged balance tests. Accounting dashboard view. |
| `om_spreadsheet_account_asset` | `ghx_spreadsheet_account_asset` | `ghx_spreadsheet_account`, `ghx_account_asset` | Gross value, depreciation, net book value and asset dashboard drill-down | Dashboard definitions, permissions and asset dashboard view. |
| `om_spreadsheet_account_budget` | `ghx_spreadsheet_account_budget` | `ghx_spreadsheet_account`, `ghx_account_budget` | Budget plan, actual, expected, variances and drill-down | Budget dashboard definitions, permissions and view. |
| `om_spreadsheet_account_followup` | `ghx_spreadsheet_account_followup` | `ghx_spreadsheet_account`, `ghx_account_followup`, `ghx_account_cash_forecast` | Overdue balances, receipts, payments and cash forecast dashboard | Follow-up dashboard definitions, permissions and view. |

## Baseline decisions

- The eight company copies matched the eight add-on trees at `46c6e47` after line-ending normalization. The company checkout also contained an untracked license directory. Both were left in place.
- The eight GHX module names and company contact metadata carry forward. The 20.0 accounting flows supersede the 17.0 asset depreciation-line, budget, follow-up, recurring payment and fiscal lock implementations. Current report, ACL and cron definitions come from the reference.
- The 17.0 Account Groups menu referenced the retired `account.group` model. Odoo 20 Community uses the chart's parent accounts. The Odoo 20 journal-entry PDF and its tax summary are provided by the separate print module.
- The former Settings promo blocks were replaced by HEXolution support. The reference's advertised Dynamic Reports and separate full financial Excel package are outside the 20 add-ons. The suite ships the spreadsheet dashboards and XLSX customer/vendor statements that are present in the reference.
- Cross-module XML IDs, resource paths, translations, runtime imports, report model names and the XLSX endpoint use the GHX namespace. Local XML IDs within modules, stable model fields and upstream JS registry keys retain their names where the module qualifier does not change.
- The spreadsheet builder preserves the upstream UUID seed so all eight published dashboards rebuild with exactly the shipped IDs. This string is independent of the add-on namespace and also keeps the shipped samples compatible.

## Reference finding

The untouched reference's `om_account_reconcile` browser tour fails at step 10 when a bank fee follows an automatically advanced receipt. With auto-reconciliation disabled, post a customer invoice for $420 dated January 10, 2026. Add a $420 bank receipt dated January 20 and a $7 bank fee dated January 21. Configure the **Tour Bank Fees** reconciliation model with a 100% expense counterpart and a partner condition for **Tour Bank Ltd**. Reconcile the receipt, immediately select the fee, open Reconciliation Models and choose that partner.

The partner should stay selected and highlight the matching model. In the failing tour the partner field becomes empty and the model remains unhighlighted. The screenshot and trace are in the local reference test evidence (`ref-b/verify.log`, `sc_20261203_005505_169855_test_bank_reconciliation_screen.png`). Two transaction data requests overlap just before the partner selection. A late response can reset the proposal in `applyData`. The proposed fix is to coalesce duplicate selection requests and reject a response for an older selection, then retest the bank-fee write-off and undo. The parity port retains the snapshot's reconciliation behavior.

## Reviewed baseline verification

The local final run used the existing Odoo 20 Community source, interpreter and project configuration. Playwright MCP reached the login page, and the installed Playwright and Chrome ran the scripted scenarios in separate browser contexts.

| Check | Result |
|---|---|
| Clean GHX installation | Installed all 20 GHX modules through the umbrella. The original package was absent from the GHX add-ons path. |
| GHX module update | Updated all 20 with a posted fixture. Before/after IDs and amounts matched for 264 menus, 26 scheduled jobs, 7 moves, 14 journal lines and 2 payments. |
| Odoo regression | GHX reported 494 post-tests, zero failures and zero errors. An administrator-role test skipped itself based on this Odoo version. The four dashboard rebuild tests passed. The reference clean run reported 496 post-tests, one bank-fee tour failure and zero errors. That tour also failed on the first GHX run and passed on the final run. The intermittent reference finding remains open. |
| Posting and reconciliation | Playwright posted the $1,000 invoice and registered a $400 payment, then posted and paid the $240 vendor bill. It matched both payments to their bank transactions. The six journal entries, debit and credit amounts, payment states, invoice residual of $600, bill residual of $0 and aged receivable of $600 matched the reference. |
| Import, exports and permissions | Playwright imported a $7.25 QIF fee. Both databases contained one imported transaction and identical fixture amounts. The opened statement XLSX contained $1,000 invoiced and $600 open. The accounting user completed the flows, and the restricted user lacked the Accounting menu and invoice read access. |
| Feature screens | Playwright opened Assets, Depreciation Schedule, Budgets, Period Closing, Lock Dates, Recurring Payments, Day Book, Follow-Ups, Bank Import, Cash Forecast, Currency Revaluation, Cheque Formats and OCR Profiles. It rendered Accounting Overview, Assets, Budgets and Follow-ups/Cash Forecast dashboards. |
| PDF and RTL | The aged receivable PDF displayed $600. The Arabic ledger PDF rendered with joined Arabic text and mirrored columns, and its rendered image matched the reference byte for byte. The web client loaded RTL CSS. The cheque sample PDF contained the synthetic payee and amount on a 202 × 92 mm page. |
| After-update browser checks | Reopened the Accounting dashboard, feature screens and spreadsheet dashboards, regenerated the aging and Arabic PDFs and downloaded the workbook. Playwright recorded zero page errors, browser console errors or failed essential requests in the final run. |

Verification ran with cron scheduling and external traffic isolated. Automated tests exercised cron handlers, reminder generation, provider fixtures and text PDF OCR. Live currency-rate providers, outbound delivery, native Tesseract OCR on scans/photos and physical cheque printing remain unverified. The representative Arabic journal PDF retains some English labels from the reference catalog.

The repeatable workflow is in [verification/README.md](verification/README.md). Local evidence is under `%LOCALAPPDATA%/Temp/ghx-accounting-parity`. The final install, update and browser artifacts are under `ghx-d`, the reference browser artifacts are under `ref-a`, and the two native test summaries are in `ghx-b/test.log` and `ref-b/verify.log`.

## Promotion review against `c2622cd`

The tested add-on code is in `4c1efc9`. The clean run installed all 20 GHX modules in `accounting_parity_ghx_e`. The update used the populated reviewed database `accounting_parity_ghx_d`. Both ran the existing Odoo 20 Community and Python 3.12 configuration. The reference ran at its original add-ons path. The before/after update snapshots matched byte for byte across 18 moves, 42 move lines, 5 partial and 4 full reconciliations, 9 statement lines, 2 payments, 264 menus and 26 scheduled jobs.

The final Odoo regression reported 494 post-tests, zero failures and zero errors. The test for an administrator without accounting features skipped because this Community build grants those features to administrators. The reference's 496-case run had one failure, the bank-fee tour described above. An initial browser run on the clean GHX database lost its Odoo session during concurrent test fixture work. Invoice and bill posting, payment and matching had already completed. The remaining browser checks were repeated from a fresh login. The independent tax and lock check also retried after a serialization conflict from overlapping test writes.

### Bank-fee regression

The Playwright regression failed against both reviewed GHX and the unmodified reference. It held the two fee snapshots, released the auto-advance response, selected the partner and waited for the matching rule, then released the second snapshot. In both suites the second response carried a false partner, overwrote the proposal and cleared the field. Odoo had reconciled the $420 receipt, and the $7 fee remained on suspense. The journal and partner data in the trace establish which step failed.

GHX now coalesces duplicate selections while a request is pending, discards responses from superseded selections, and disables validation while the selected and loaded rows differ. Twenty fresh cases passed on the updated GHX database, ten normal and ten delayed. In every case the $420 invoice residual was zero, the reloaded fee retained the bank partner, the existing posted bank entry contained one $7 credit and one $7 expense debit, and a double click sent one validation request. The delayed cases each made one fee snapshot request during the forced overlap. Two equivalent reference cases also passed under normal timing.

### Business evidence by add-on

The expected amounts below come from the synthetic input and the fixture arithmetic. Runtime comparisons used the original package where available and the reference's native tests for individual features. Browser pages are evidence of the workflow entry point. Assertions on ledger records, PDFs, exports or spreadsheet cells establish amounts.

| GHX add-on | Expected result and observed evidence |
|---|---|
| `ghx_account_accountant` | On a $1,000 sale a $400 payment leaves $600, and paying a $240 bill leaves $0. Browser and ledger fixtures matched. The independent sale of 3 × $19.99 at 7.25% posted $59.97 net, $4.35 tax, and $64.32 gross. Reversal left both residuals and combined account balances at zero. Restricted read was denied. |
| `ghx_account_pdf_reports` | Aging and the XLSX source entries showed $600. The selected sales journal contained one $1,000 debit and one $1,000 credit, with equal totals in both report languages. Native tests compared tax grids, cash flow, annual statements and opening balances, including branch/company filtering. |
| `ghx_account_asset` | $1,200 over 12 months gives twelve $100 lines, with a $100 depreciation debit and accumulated depreciation credit. Native tests cover posted moves, gain on sale, partial disposal, and repeated disposal rejection. |
| `ghx_account_budget` | $250 actual against $1,000 planned gives 25%. Native tests verify actuals from posted entries, analytics, approval and company scope. |
| `ghx_account_fiscal_year` | The Lock Dates wizard saved the sales lock. The accountant's attempt to reset the posted credit note was blocked. Native tests verify year-end retained earnings, periods, and reasoned and time-limited exceptions. |
| `ghx_account_recurring_payments` | Creating the payment twice and running the scheduler still yields one payment. Native tests cover locked-period rescheduling, failure isolation, foreign currency and company scope. |
| `ghx_account_daily_reports` | Cash book opening $1,000 plus $300 less $50 closes at $1,250. Bank book $250 less $75 closes at $175. Native reports matched the underlying entries. |
| `ghx_account_followup` | The statement workbook agreed with the underlying $1,000 and $600 balances. The SMTP sink accepted the Arabic reminder to the one synthetic recipient and its $125 invoice PDF. Odoo marked the notification sent. Tests cover exclusions, promises, cron reruns and branch scope. |
| `ghx_account_reconcile` | Payments matched bank entries. The twenty $7 fee tests proved persistence and balanced write-offs. Native reconciliation tests checked undo, partial matching, wrong-company rejection and balance statements. |
| `ghx_account_bank_statement_import` | The browser QIF added one $7.25 fee. Native parsers confirmed fixture amounts, duplicate rejection and journal/company routing across supported formats. |
| `ghx_account_bill_ocr` | Poppler and native Tesseract read Northwind `NW-26-0977` dated September 29, 2026 with EUR 143.16 tax and EUR 824.86 total. The Lakeside photo yielded `LC-2026-311` dated October 5, 2026 with USD 154.70 tax and USD 1,974.70 total. Both vendor records and amounts matched the originals. A separate ambiguous raster date was flagged and corrected while the bill stayed in draft. |
| `ghx_account_cash_forecast` | From $5,000 opening cash, the scheduled receipts, bills and recurring outflows yield $5,300, $4,300, $1,500 and $9,500 at each cutoff. Native forecast cells and rendered totals matched. |
| `ghx_account_check_printing` | The 202 × 92 mm sample PDF showed Sample Supplier Ltd, $12,345.67 in figures and words, and the date in the configured date box. The text positions were inside the page. Format, sequencing and country selection tests passed. Physical stock alignment was unavailable. |
| `ghx_currency_rate_update` | Frankfurter returned USD 1.0856 per EUR for December 2, 2026. Both suites stored EUR 0.9211495946941785 per USD. GHX now converts USD 100 to EUR 92.11 on December 2 when that quote is available, and EUR 50.00 with only the November 25 quote. The reference uses EUR 50.00 on December 2. Duplicate, stale and failed responses were checked in both suites. |
| `ghx_currency_revaluation` | The native fixture revalued 1,000 foreign units with a carrying value of 500 to 625, posted a balanced 125 gain, and reversed it the next day. Cutoffs, partially settled invoices and losses on bills also passed. |
| `ghx_print_journal_entry` | The actual English and Arabic vouchers each showed $1,000 debit and $1,000 credit. Native tests cover the Print binding, taxes and optional columns. |
| `ghx_spreadsheet_account` | Native spreadsheet cells identified 1,000 capital and 300 current earnings and matched total equity to assets less liabilities. Browser displayed the Accounting Overview with the other finance dashboards. |
| `ghx_spreadsheet_account_asset` | The browser test evaluated gross assets of 1,200 and one running asset from the seeded laptop record. |
| `ghx_spreadsheet_account_budget` | The browser test evaluated 1,000 planned and 300 posted actual from a matching vendor bill. |
| `ghx_spreadsheet_account_followup` | The browser test evaluated 500 expected customer receipts and 300 vendor payments from the posted open items. |

### Report language

The Arabic General Ledger retained the untranslated `JRNL` catalog term. Eight journal voucher labels had translations for bare text while Odoo QWeb looked up complete `<strong>…</strong>` terms. The Arabic catalog keys now match the templates, and the ledger uses the document language's date format for line dates. The Arabic and English ledger and voucher pages were rendered and visually inspected. The Arabic text joins correctly, columns mirror, the dollar amounts retain their signs and totals, and partner names, journal codes and entry references remain the data saved on the journal items.

### Approved exchange-rate decision

The reviewed baseline `23d0810f1e9e6150377f25b5744b911a817251f1` failed the source-day regression with EUR 50.00 against EUR 92.11. The GHX policy includes the transaction date, uses earlier history when that date has no quote and keeps the existing root-company rate precedence and conversion direction. Posting that needs an automatic conversion now requests an eligible rate. The reference retains the Community lookup. This is an intentional parity difference.

The native fixtures cover late quote arrival, weekend fallback, absence of history, future-only quotes, company isolation, manual rates and reset, and both customer and vendor entries. The USD 100 invoice originally booked at EUR 50.00 retained that value after the new quote arrived. The EUR 92.11 settlement cleared the foreign residual and booked a balanced EUR 42.11 exchange gain. The closing fixture valuing 1,000 foreign units at 625 used the quote on the closing date, posted a balanced 125 gain, and reversed it the next day.

The browser previously sent a displayed automatic rate as part of saving a new draft. The invoice form now marks a rate as manual only when the user edits the rate field. Playwright saved both an automatic draft and a manually edited draft, inserted a same-day quote and posted both from the form. After reload, their company-currency amounts were 92.11 and 40.00.

The populated update preserved all 80 moves, 166 journal items, 25 partial and 24 full reconciliations, 49 bank statement lines, two payments, 264 menus and 26 scheduled jobs. The before and after snapshots have identical SHA-256 digests. Drafts created at the reviewed commit kept their pre-update values. The automatic draft posted at 92.11 after upgrade and the manual draft retained 40.00. The reviewed version did not store the origin of a draft rate. The migration therefore preserves any existing draft value that differs from the rate the old policy would select.

A second update from the reviewed code used invoices and payments posted and reconciled through Playwright. Its snapshots matched for all accounting rows, including 8 moves, 16 journal items, four partial and three full reconciliations, two bank lines and two payments. Menu and scheduled-job IDs also matched.

### Release publisher and demo data

The Apps author and maintainer are HEXolution DX across all twenty manifests. The company website and support mailbox are the only published contacts. The fresh demo install loaded the GHX follow-up demo records. The package audit found the two trainee names and addresses in one manifest at the reviewed baseline and no matching aliases or demo data elsewhere in the package. Source notices and owner attribution remain in [ATTRIBUTION.md](ATTRIBUTION.md) and [NOTICE](NOTICE).

Playwright checked the publisher and website on all twenty installed Apps forms, the suite card link and the Accounting dashboard after a fresh demo install and an update. The two company-specific OCR posting fixtures now supply eligible FX rates. The vendor learning fixtures use a distinct name so importing the separate native OCR sample cannot create a duplicate supplier match inside those tests.

### Current browser and PDF regression

Twenty fresh bank fees passed, ten with normal timing and ten with forced delays. Every fee kept the selected partner, posted one balanced USD 7 adjustment and accepted one validation request for a double click. The delayed cases also proved that an older To Reconcile search response cannot replace the Reconciled results after reload. The first run exposed this list race with a posted fee that disappeared from the filtered list while its stored move and partner remained correct.

Playwright reran the Accounting dashboard, invoice and bill paths, aging PDF, customer XLSX, restricted menus and the four spreadsheet dashboards. Both General Ledger and journal voucher PDFs were rendered in Arabic and English. The visual check confirmed RTL columns, joined Arabic text, date formatting, retained partner names and two matching USD 1,000 totals. Native OCR verified the scanned and photographed invoices and the ambiguous draft review. The local SMTP sink accepted the Arabic reminder and its PDF attachment.

### External verification required for promotion

Local SMTP delivery to the synthetic sink and cheque PDF rendering are verified. No authorized external test mailbox and relay were available. External delivery requires a received follow-up at an authorized synthetic recipient, with its recipient, language, attachment and delivery status checked. The only configured Windows printer was Microsoft Print to PDF. Physical alignment requires an authorized printer, blank test stock and a clearly marked void print checked against the configured paper and field positions. Branch promotion remains pending these checks or explicit acceptance of the specific gaps.

Evidence is in `%LOCALAPPDATA%/Temp/ghx-accounting-parity`. Earlier bank failure traces are in `ghx-d/data/bank-fee-reviewed-evidence.json` and `ref-a/data/bank-fee-reviewed-evidence.json`. The reviewed source-day failure is in `ghx-b/test.log`. Current live quotes are in `ghx-f/data/currency-live.json` and `ref-a/data/currency-live.json`. The populated update snapshots are `ghx-d/data/promotion-release-fx-before.json` and `ghx-d/data/promotion-release-fx-after.json`. Earlier native OCR and local SMTP evidence is in `native-ocr.json` and `smtp-followup.json` under the relevant instance, with the received test message in `smtp-sink/`.

The second populated update is in `ghx-b/data/promotion-exact-before.json` and `ghx-b/data/promotion-exact-after.json`. Current Apps evidence is in `ghx-h/data/publisher-browser.json` and `ghx-d/data/publisher-browser.json`. The new search race was captured in `ghx-d/data/bank-fee-release-evidence.json`; the passing final cases are spread across `bank-fee-release-final-evidence.json` and `bank-fee-release-finish-evidence.json` after a test-session interruption. The current PDFs and rendered pages are in `ghx-d/data/locales-release/`. The latest native OCR and local SMTP results are in `ghx-i/data/native-ocr.json` and `ghx-d/data/smtp-followup.json`.

The invoice form posting proof is in `ghx-b/data/fx-web-evidence.json`. The exact candidate SHA is recorded in `release-candidate-sha.txt` alongside the native regression log at `ghx-g/test.log`. The release test fixtures and browser runners are in [verification](verification/).
