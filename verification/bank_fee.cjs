// A response barrier makes the auto-advance/manual-selection race reproducible.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require(process.env.GHX_PLAYWRIGHT || "playwright");
const { login } = require("./browser.cjs");

function barrier() {
    let release;
    const wait = new Promise((resolve) => { release = resolve; });
    return { wait, release };
}

async function read(page, origin, model, ids, fields) {
    const response = await page.request.post(origin + "/web/dataset/call_kw/" + model + "/read", {
        data: { jsonrpc: "2.0", method: "call", params: { model, method: "read", args: [ids, fields], kwargs: {} } },
    });
    const body = await response.json();
    assert(!body.error, JSON.stringify(body.error));
    return body.result;
}

async function records(page, origin, item) {
    const [[fee], [receipt], [invoice]] = await Promise.all([
        read(page, origin, "account.bank.statement.line", [item.fee], ["partner_id", "is_reconciled", "move_id"]),
        read(page, origin, "account.bank.statement.line", [item.receipt], ["is_reconciled"]),
        read(page, origin, "account.move", [item.invoice], ["amount_residual", "payment_state"]),
    ]);
    const [move] = await read(page, origin, "account.move", [fee.move_id[0]], ["state", "line_ids", "partner_id"]);
    const lines = await read(page, origin, "account.move.line", move.line_ids, [
        "debit", "credit", "account_id", "partner_id",
    ]);
    return { fee, receipt, invoice, move, lines };
}

async function runCase(page, origin, suiteModule, fixture, item, delayed, log) {
    const first = barrier();
    const second = barrier();
    const firstSeen = barrier();
    const secondSeen = barrier();
    const secondDelivered = barrier();
    const olderListSeen = barrier();
    const releaseOlderList = barrier();
    const olderListDelivered = barrier();
    let feeRequests = 0;
    let validationRequests = 0;
    let traceActive = false;
    let holdOlderList = false;
    const add = (event, details = {}) => log.events.push({ event, at: Date.now(), ...details });
    const pattern = "**/web/dataset/call_kw/account.bank.statement.line/**";
    const observe = async (route) => {
        const request = route.request();
        const params = request.postDataJSON()?.params || {};
        if (holdOlderList && params.method === "om_bank_rec_search_transactions" &&
            params.kwargs?.search === item.prefix && params.kwargs?.state === "to_reconcile") {
            olderListSeen.release();
            const response = await route.fetch();
            await releaseOlderList.wait;
            add("older To Reconcile search delivered after new filter");
            await route.fulfill({ response });
            olderListDelivered.release();
            return;
        }
        const id = params.args?.[0]?.[0];
        if (id !== item.fee && id !== item.receipt) return route.continue();
        if (traceActive && params.method === "om_bank_rec_validate" && id === item.fee) validationRequests++;
        if (!delayed || !traceActive || params.method !== "om_bank_rec_get_data" || id !== item.fee) {
            add("request", { method: params.method, id, partner: params.args?.[1]?.partner_id ?? params.args?.[1] });
            return route.continue();
        }
        const index = ++feeRequests;
        add("fee snapshot requested", { index, id });
        if (index === 1) firstSeen.release();
        if (index === 2) secondSeen.release();
        const response = await route.fetch();
        if (index === 1) await first.wait;
        if (index === 2) await second.wait;
        const payload = await response.json();
        add("fee snapshot delivered", { index, partner: payload.result?.transaction?.partner_id, status: response.status() });
        await route.fulfill({ response });
        if (index === 2) secondDelivered.release();
    };
    const watchResponse = async (response) => {
        const request = response.request();
        if (!request.url().includes("/account.bank.statement.line/")) return;
        const params = request.postDataJSON()?.params || {};
        const id = params.args?.[0]?.[0];
        if (id !== item.fee && id !== item.receipt) return;
        const payload = await response.json().catch(() => null);
        add("response", {
            method: params.method, id, status: response.status(),
            partner: payload?.result?.transaction?.partner_id,
            applicableRules: Array.isArray(payload?.result) && params.method === "om_bank_rec_models"
                ? payload.result.filter((model) => model.applicable).map((model) => model.name) : undefined,
            reconciled: payload?.result?.transaction?.is_reconciled,
            error: payload?.error?.message,
        });
    };
    page.on("response", watchResponse);
    await page.route(pattern, observe);
    try {
        await page.goto(origin + "/odoo/action-" + suiteModule + ".action_bank_reconciliation");
        await page.locator(".o_om_bank_rec_search").fill(item.prefix);
        const receiptRow = page.locator(".o_om_bank_rec_transaction").filter({ hasText: item.prefix + " receipt" });
        const feeRow = page.locator(".o_om_bank_rec_transaction").filter({ hasText: item.prefix + " bank fee" });
        const feeHeader = page.locator(".o_om_bank_rec_header").filter({ hasText: item.prefix + " bank fee" });
        await receiptRow.click();
        await page.locator(".o_om_bank_rec_header").filter({ hasText: item.prefix + " receipt" }).waitFor();
        const validate = page.getByRole("button", { name: "Validate", exact: true });
        traceActive = true;
        add("validate receipt");
        await validate.click();
        await receiptRow.waitFor({ state: "hidden" });
        if (delayed) {
            await Promise.race([
                firstSeen.wait,
                page.waitForTimeout(5000).then(() => { throw new Error("Auto-advance never requested fee"); }),
            ]);
        }
        add("manually select the auto-advanced fee");
        await feeRow.click();
        if (delayed) {
            await Promise.race([secondSeen.wait, page.waitForTimeout(300)]);
            first.release();
        }
        await feeHeader.waitFor();
        await page.locator("a[data-tab=models]").click();
        const rule = page.locator(".o_om_bank_rec_models button").filter({ hasText: fixture.rule });
        assert.match((await rule.getAttribute("class")), /btn-secondary/);
        const partner = page.locator(".o_om_bank_rec_partner input");
        await partner.fill(fixture.partner_name);
        add("select fee partner", { partner: fixture.partner });
        await page.locator(".o-autocomplete--dropdown-item").filter({ hasText: fixture.partner_name }).click();
        const applicable = page.locator(".o_om_bank_rec_models button.btn-primary").filter({ hasText: fixture.rule });
        await applicable.waitFor();
        add("matching rule highlighted", { partner: await partner.inputValue() });
        second.release();
        if (feeRequests > 1) {
            await secondDelivered.wait;
            // This response used to issue a fresh preview and reset the proposal.
            await page.waitForTimeout(250);
        }
        add("selection after late response", { partner: await partner.inputValue(), highlighted: await applicable.count() });
        assert.equal(await partner.inputValue(), fixture.partner_name, "Bank-fee partner cleared by the late snapshot");
        assert.equal(await applicable.count(), 1, "The selected partner must keep the rule highlighted");
        await applicable.click();
        await page.locator(".o_om_bank_rec_writeoff_row").filter({ hasText: "Parity Race Bank Charges" }).waitFor();
        add("click fee validation twice");
        await validate.dblclick();
        await feeRow.waitFor({ state: "hidden" });
        assert.equal(validationRequests, 1, "Repeated clicks must send one validation");
        traceActive = false;
        await page.reload();
        holdOlderList = delayed;
        await page.locator(".o_om_bank_rec_search").fill(item.prefix);
        if (holdOlderList) {
            await Promise.race([
                olderListSeen.wait,
                page.waitForTimeout(10000).then(() => { throw new Error("Missing debounced bank search"); }),
            ]);
        }
        await page.locator("button[data-filter=reconciled]").click();
        await feeRow.click();
        await feeHeader.getByText(fixture.partner_name, { exact: true }).waitFor();
        if (holdOlderList) {
            releaseOlderList.release();
            await olderListDelivered.wait;
        }
        log.records = await records(page, origin, item);
        assert(await feeHeader.getByText(fixture.partner_name, { exact: true }).isVisible(),
            "The older To Reconcile search must leave the selected Reconciled transaction visible");
        const { fee, receipt, invoice, move, lines } = log.records;
        assert.equal(invoice.amount_residual, 0);
        assert(receipt.is_reconciled && fee.is_reconciled);
        assert.equal(fee.partner_id[0], fixture.partner);
        assert.equal(move.state, "posted");
        assert.equal(move.partner_id[0], fixture.partner);
        assert.equal(fee.move_id[0], item.fee_move);
        assert.equal(lines.length, 2);
        assert.equal(lines.reduce((sum, line) => sum + line.debit, 0), 7);
        assert.equal(lines.reduce((sum, line) => sum + line.credit, 0), 7);
        assert(lines.some((line) => line.account_id[0] === fixture.account && line.debit === 7 &&
            line.credit === 0 && line.partner_id[0] === fixture.partner));
        log.pass = true;
    } catch (error) {
        log.error = error.message;
        log.records = await records(page, origin, item).catch(() => null);
        throw error;
    } finally {
        first.release();
        second.release();
        releaseOlderList.release();
        await page.unroute(pattern, observe);
        page.off("response", watchResponse);
    }
}

async function main() {
    const [runtime, suite, batch, timing = "both"] = process.argv.slice(2);
    assert(runtime && suite && batch, "Usage: node bank_fee.cjs RUNTIME SUITE BATCH [normal|delayed|both]");
    assert(["normal", "delayed", "both"].includes(timing));
    const evidence = path.join(runtime, suite, "data");
    const fixture = JSON.parse(fs.readFileSync(path.join(evidence, "bank-fee-" + batch + ".json"), "utf8"));
    const password = fs.readFileSync(path.join(runtime, "browser-password.local"), "utf8").trim();
    const origin = "http://127.0.0.1:" + fixture.port;
    const suiteModule = suite.startsWith("ghx") ? "ghx_account_reconcile" : "om_account_reconcile";
    const browser = await chromium.launch({ channel: "chrome" });
    const results = [];
    try {
        const page = await login(browser, origin, password, "parity-accountant");
        for (const [index, item] of fixture.cases.entries()) {
            const delayed = timing === "delayed" || (timing === "both" && index % 2 === 1);
            const log = { case: item.prefix, timing: delayed ? "delayed" : "normal", events: [] };
            results.push(log);
            try {
                await runCase(page, origin, suiteModule, fixture, item, delayed, log);
                console.log("Passed", item.prefix, log.timing);
            } catch (error) {
                await page.screenshot({ path: path.join(evidence, "bank-fee-" + batch + "-failure.png") }).catch(() => {});
                throw error;
            }
        }
    } finally {
        fs.writeFileSync(path.join(evidence, "bank-fee-" + batch + "-evidence.json"), JSON.stringify(results, null, 2));
        await browser.close();
    }
}

main().catch((error) => {
    console.error(error);
    process.exitCode = 1;
});
