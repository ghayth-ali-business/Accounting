// Use an installed Playwright package and Chrome. Each suite gets its own context.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require(process.env.GHX_PLAYWRIGHT || "playwright");

async function login(browser, origin, password, user) {
    const context = await browser.newContext({ acceptDownloads: true });
    await context.route("**/*", (route) =>
        route.request().url().startsWith(origin + "/") ? route.continue() : route.abort()
    );
    const page = await context.newPage();
    page.setDefaultTimeout(90_000);
    page.setDefaultNavigationTimeout(120_000);
    await page.goto(origin + "/web/login");
    await page.locator("input[name=login]").fill(user);
    await page.locator("input[name=password]").fill(password);
    await page.getByRole("button", { name: "Log in", exact: true }).click();
    await page.waitForURL(/\/odoo/);
    await page.locator(".o_main_navbar").waitFor();
    return page;
}

async function report(page, origin, externalId, filename) {
    await page.goto(origin + "/odoo/action-" + externalId);
    const dialog = page.getByRole("dialog");
    await dialog.waitFor();
    const downloaded = page.waitForEvent("download", { timeout: 120_000 });
    await dialog.getByRole("button", { name: "Print", exact: true }).click();
    await (await downloaded).saveAs(filename);
    assert.equal(fs.readFileSync(filename).subarray(0, 5).toString(), "%PDF-");
}

async function pay(page, origin, fixture, key, amount) {
    const action = key === "invoice" ? "action_move_out_invoice_type" : "action_move_in_invoice_type";
    await page.goto(origin + "/odoo/action-account." + action + "/" + fixture[key]);
    await page.locator(".o_form_view").waitFor();
    await page.locator("button[name=action_post]:visible").click();
    await page.locator("button[name=action_register_payment]:visible").first().click();
    const dialog = page.getByRole("dialog");
    await dialog.locator(".o_field_widget[name=amount] input").fill(String(amount));
    await dialog.locator("button[name=action_create_payments]:visible").click();
    await dialog.waitFor({ state: "hidden" });
    await page.reload();
    await page.locator(".o_form_view").waitFor();
    assert.match(await page.locator(".o_form_view").innerText(), /Parity /);
    console.log("Posted, registered payment, reloaded", key, amount);
}

async function reconcile(page, origin, module) {
    await page.goto(origin + "/odoo/action-" + module + ".action_bank_reconciliation");
    await page.locator(".o_om_bank_rec_list").waitFor();
    for (const reference of ["Parity customer receipt", "Parity vendor disbursement"]) {
        const transaction = page.locator(".o_om_bank_rec_transaction").filter({ hasText: reference });
        if (process.env.GHX_PARITY_RESUME === "1" && !await transaction.count()) continue;
        await transaction.click();
        await page.locator(".o_om_bank_rec_header").filter({ hasText: reference }).waitFor();
        const validate = page.getByRole("button", { name: "Validate", exact: true });
        await validate.click();
        await transaction.waitFor({ state: "hidden" });
        console.log("Reconciled", reference);
    }
}

async function featureViews(page, origin, module, fiscalYear) {
    const views = [
        [module("account_asset") + ".action_account_asset_asset_form", ".o_list_view,.o_kanban_view"],
        [module("account_asset") + ".action_asset_depreciation_schedule", ".o_form_view"],
        [module("account_budget") + ".action_account_budget", ".o_list_view,.o_kanban_view"],
        [fiscalYear + ".action_account_period_closing", ".o_list_view,.o_kanban_view"],
        [fiscalYear + ".action_view_change_lock_date", ".o_form_view"],
        [module("recurring_payments") + ".action_account_recurring_payment", ".o_list_view,.o_kanban_view"],
        [module("account_daily_reports") + ".action_account_daybook_menu", ".o_form_view"],
        [module("account_followup") + ".action_customer_followup", ".o_list_view,.o_kanban_view"],
        [module("account_bank_statement_import") + ".action_statement_import", ".o_form_view"],
        [module("account_cash_forecast") + ".action_cash_forecast_report", ".o_form_view"],
        [module("currency_revaluation") + ".action_currency_revaluation", ".o_form_view"],
        [module("account_check_printing") + ".action_check_format", ".o_list_view,.o_kanban_view"],
        [module("account_bill_ocr") + ".action_om_bill_ocr_profile", ".o_list_view,.o_kanban_view"],
    ];
    for (const [action, selector] of views) {
        await page.goto(origin + "/odoo/action-" + action);
        await page.locator(selector).first().waitFor();
        console.log("Opened", action);
    }

    await page.goto(origin + "/odoo/dashboards");
    const sidebar = page.locator(".o_spreadsheet_dashboard_search_panel");
    await sidebar.waitFor();
    for (const name of ["Accounting Overview", "Assets", "Budgets", "Follow-ups and Cash Forecast"]) {
        const dashboard = sidebar.locator(".o_dashboard_name").filter({ hasText: new RegExp("^" + name + "$", "i") });
        await dashboard.click();
        await page.locator(".o_spreadsheet_dashboard_action .o_renderer canvas").first().waitFor();
        console.log("Rendered dashboard", name);
    }
}

async function importStatement(page, origin, module) {
    await page.goto(origin + "/odoo/action-" + module("account_bank_statement_import") + ".action_statement_import");
    const dialog = page.getByRole("dialog");
    const journal = dialog.locator(".o_field_widget[name=journal_id] input");
    await journal.fill("Bank");
    await dialog.locator(".o-autocomplete--dropdown-item").getByText("Bank", { exact: true }).click();
    await dialog.locator("input[type=file]").setInputFiles({
        name: "parity-import.qif",
        mimeType: "application/octet-stream",
        buffer: Buffer.from("!Type:Bank\nD13/02/2026\nT-7.25\nPParity imported fee\n^\n"),
    });
    await dialog.getByRole("button", { name: "Import", exact: true }).click();
    await dialog.waitFor({ state: "hidden" });
    console.log("Imported QIF bank statement");
}

async function arabicReport(browser, origin, password, module, fixture, evidence) {
    const page = await login(browser, origin, password, "parity-arabic");
    try {
        await page.locator("body.o_rtl").waitFor();
        assert(await page.locator("link[rel=stylesheet][href*='web.assets_web.rtl']").count());
        const pdf = await page.request.get(
            origin + "/report/pdf/" + module("print_journal_entry") + ".report_journal_entries/" + fixture.invoice,
            { timeout: 120_000 }
        );
        assert.equal(pdf.status(), 200);
        const bytes = await pdf.body();
        assert.equal(bytes.subarray(0, 5).toString(), "%PDF-");
        fs.writeFileSync(path.join(evidence, "arabic-journal.pdf"), bytes);
        await page.screenshot({ path: path.join(evidence, "arabic-web.png") });
        console.log("Arabic RTL web client and journal-entry PDF");
    } finally {
        await page.context().close();
    }
}

async function run(browser, runtime, suite) {
    const isGhx = suite.startsWith("ghx");
    const fixture = JSON.parse(fs.readFileSync(path.join(runtime, suite, "data", "fixture.json"), "utf8"));
    const password = fs.readFileSync(path.join(runtime, "browser-password.local"), "utf8").trim();
    const evidence = path.join(runtime, suite, "data");
    const origin = "http://127.0.0.1:" + fixture.port;
    const module = (name) => {
        if (isGhx && name === "recurring_payments") return "ghx_account_recurring_payments";
        return (isGhx ? "ghx_" : "om_") + name;
    };
    const pdfModule = isGhx ? "ghx_account_pdf_reports" : "accounting_pdf_reports";
    const page = await login(browser, origin, password, "parity-accountant");
    const errors = [];
    page.on("pageerror", (error) => errors.push(error.message));
    page.on("console", (message) => {
        if (message.type() === "error") errors.push(message.text());
    });
    page.on("requestfailed", (request) => {
        if (request.url().startsWith(origin) && request.failure()?.errorText !== "net::ERR_ABORTED")
            errors.push(request.failure()?.errorText + " " + request.url());
    });
    page.on("response", async (response) => {
        if (!response.url().startsWith(origin)) return;
        if (response.status() >= 400) errors.push(response.status() + " " + response.url());
        if (response.request().method() === "POST" && response.headers()["content-type"]?.includes("json")) {
            const body = await response.json().catch(() => null);
            if (body?.error) errors.push(response.url() + " " + body.error.message);
        }
    });
    try {
        await page.goto(origin + "/odoo/action-account.open_account_journal_dashboard_kanban");
        await page.locator(".o_kanban_view .o_kanban_record").first().waitFor();
        await page.getByText("Accounting", { exact: true }).first().waitFor();
        if (process.env.GHX_PARITY_READ_ONLY !== "1") {
            if (process.env.GHX_PARITY_RESUME !== "1") {
                await pay(page, origin, fixture, "invoice", 400);
                await pay(page, origin, fixture, "bill", 240);
            }
            await reconcile(page, origin, module("account_reconcile"));
        }
        await report(page, origin, pdfModule + ".action_account_aged_receivable", path.join(evidence, "aged-receivable.pdf"));
        const partner = await page.evaluate(async (id) => {
            const response = await fetch("/web/dataset/call_kw/account.move/read", {
                method: "POST",
                headers: { "content-type": "application/json" },
                body: JSON.stringify({ jsonrpc: "2.0", method: "call", params: {
                    model: "account.move", method: "read", args: [[id], ["partner_id"]], kwargs: {},
                } }),
            });
            return (await response.json()).result[0].partner_id[0];
        }, fixture.invoice);
        const workbook = await page.request.get(
            origin + "/" + module("account_followup") + "/statement/customer/xlsx?partner_ids=" + partner
        );
        assert.equal(workbook.status(), 200);
        fs.writeFileSync(path.join(evidence, "customer.xlsx"), await workbook.body());
        const restricted = await login(browser, origin, password, "parity-restricted");
        try {
            const menus = await restricted.request.get(origin + "/web/webclient/load_menus");
            assert.equal(menus.status(), 200);
            assert(!JSON.stringify(await menus.json()).includes("account.menu_finance"));
        } finally {
            await restricted.context().close();
        }
        if (process.env.GHX_PARITY_FEATURES === "1") {
            const fiscalYear = isGhx ? "ghx_account_fiscal_year" : "om_fiscal_year";
            await featureViews(page, origin, module, fiscalYear);
            if (process.env.GHX_PARITY_IMPORT === "1") await importStatement(page, origin, module);
            await arabicReport(browser, origin, password, module, fixture, evidence);
        }
        assert.deepEqual(errors, []);
        console.log("Passed", suite, "Accounting dashboard, payment workflow, aging PDF, export and restricted menu");
    } catch (error) {
        await page.screenshot({ path: path.join(evidence, "browser-failure.png") }).catch(() => {});
        console.error((await page.locator("body").innerText()).slice(0, 2500));
        throw error;
    } finally {
        fs.writeFileSync(path.join(evidence, "browser-errors.json"), JSON.stringify(errors, null, 2));
        await page.context().close();
    }
}

async function main() {
    const [runtime, ...suites] = process.argv.slice(2);
    assert(runtime && suites.length, "Usage: node browser.cjs RUNTIME SUITE...");
    const browser = await chromium.launch({ channel: "chrome" });
    try {
        for (const suite of suites) await run(browser, runtime, suite);
    } finally {
        await browser.close();
    }
}

if (require.main === module) {
    main().catch((error) => {
        console.error(error);
        process.exitCode = 1;
    });
}

module.exports = { login, report };
