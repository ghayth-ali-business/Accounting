const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require(process.env.GHX_PLAYWRIGHT || "playwright");
const { login } = require("./browser.cjs");

async function rpc(page, origin, model, method, args) {
    const response = await page.request.post(origin + "/web/dataset/call_kw/" + model + "/" + method, {
        data: { jsonrpc: "2.0", method: "call", params: { model, method, args, kwargs: {} } },
    });
    const body = await response.json();
    assert(!body.error, body.error?.data?.message);
    return body.result;
}

async function saveDraft(page, actionUrl, manual) {
    await page.goto(actionUrl + "/new");
    const rate = page.locator('button[title="Click to swap currencies"]').locator("..").locator("input");
    await rate.waitFor();
    assert.equal(Number(await rate.inputValue()), 2);
    if (manual) {
        await rate.fill("2.5");
        await rate.press("Tab");
    }
    const save = page.waitForResponse((response) => response.url().includes("/account.move/web_save"));
    await page.locator("button.o_form_button_save").click();
    const response = await save;
    const values = response.request().postDataJSON().params.args[1];
    const body = await response.json();
    assert(!body.error, body.error?.data?.message);
    if (manual) {
        assert.equal(values.ghx_manual_invoice_rate, true);
        assert.equal(values.invoice_currency_rate, 2.5);
    } else {
        assert.equal(values.invoice_currency_rate, undefined, "A displayed rate must remain automatic");
    }
    return body.result[0].id;
}

async function main() {
    const [runtime, suite] = process.argv.slice(2);
    const folder = path.join(runtime, suite, "data");
    const fixture = JSON.parse(fs.readFileSync(path.join(folder, "fx-web.json"), "utf8"));
    const origin = "http://127.0.0.1:" + fixture.port;
    const actionUrl = origin + "/odoo/action-" + fixture.action;
    const password = fs.readFileSync(path.join(runtime, "browser-password.local"), "utf8").trim();
    const browser = await chromium.launch({ channel: "chrome" });
    try {
        const page = await login(browser, origin, password, "parity-accountant");
        const automatic = await saveDraft(page, actionUrl, false);
        const manual = await saveDraft(page, actionUrl, true);
        const admins = await login(browser, origin, password, "admin");
        await rpc(admins, origin, "res.currency.rate", "create", [{
            currency_id: fixture.currency, company_id: fixture.company, name: fixture.date,
            rate: 1.0856, rate_source: "GHX invoice form fixture",
        }]);
        const evidence = [];
        for (const [id, expected, isManual] of [[automatic, 92.11, false], [manual, 40, true]]) {
            const invoiceUrl = origin + "/odoo/action-account.action_move_out_invoice_type/" + id;
            await page.goto(invoiceUrl);
            await page.locator("button[name=action_post]:visible").click();
            await page.locator("button[name=action_register_payment]:visible").first().waitFor();
            await page.reload();
            await page.locator(".o_form_view").waitFor();
            const [move] = await rpc(page, origin, "account.move", "read", [[id], [
                "state", "amount_total_signed", "ghx_manual_invoice_rate", "line_ids",
            ]]);
            assert.equal(move.state, "posted");
            assert.equal(move.ghx_manual_invoice_rate, isManual);
            assert.equal(move.amount_total_signed, expected);
            const lines = await rpc(page, origin, "account.move.line", "read", [move.line_ids, ["balance"]]);
            assert.equal(lines.reduce((balance, line) => balance + line.balance, 0), 0);
            evidence.push({ date: fixture.date, move, lines });
        }
        fs.writeFileSync(path.join(folder, "fx-web-evidence.json"), JSON.stringify(evidence, null, 2));
        console.log("The browser kept the automatic rate current and honored the manual override.");
    } finally {
        await browser.close();
    }
}

main().catch((error) => {
    console.error(error);
    process.exitCode = 1;
});
