const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require(process.env.GHX_PLAYWRIGHT || "playwright");
const { login } = require("./browser.cjs");

async function main() {
    const [runtime, suite] = process.argv.slice(2);
    const data = path.join(runtime, suite, "data");
    const { port, modules } = JSON.parse(fs.readFileSync(path.join(data, "publisher.json"), "utf8"));
    const password = fs.readFileSync(path.join(runtime, "browser-password.local"), "utf8").trim();
    const origin = "http://127.0.0.1:" + port;
    const browser = await chromium.launch({ channel: "chrome" });
    const evidence = [];
    try {
        const page = await login(browser, origin, password, "admin");
        const errors = [];
        page.on("pageerror", (error) => errors.push(error.message));
        page.on("response", (response) => {
            if (response.status() >= 400 && response.url().startsWith(origin)) {
                errors.push(`${response.status()} ${response.url()}`);
            }
        });
        const apps = origin + "/odoo/action-base.open_module_tree";
        await page.goto(apps);
        const card = page.locator(".o_kanban_record").filter({ hasText: "HEXolution Accounting Suite" });
        const learnMore = card.getByRole("button", { name: "Learn More" });
        await learnMore.waitFor();
        assert.equal(await learnMore.getAttribute("href"), "https://hex-solution.com/");
        for (const module of modules) {
            await page.goto(apps + "/" + module.id);
            const form = page.locator(".o_module_form");
            await form.locator("[name=author]").waitFor();
            const author = (await form.locator("[name=author]").innerText()).trim();
            const website = await form.locator("[name=website] a").getAttribute("href");
            assert.equal(author, "HEXolution DX", module.name);
            assert.equal(website, "https://hex-solution.com/", module.name);
            assert.match(await form.innerText(), /HEXolution /);
            assert.doesNotMatch(await form.innerText(), /Odoo Mates|Odoo S\.?A\.?\b/i, module.name);
            evidence.push({ module: module.name, author, website });
        }
        await page.goto(origin + "/odoo/action-account.open_account_journal_dashboard_kanban");
        await page.locator(".o_kanban_view .o_kanban_record").first().waitFor();
        assert.deepEqual(errors, []);
        console.log(suite, evidence.length, "Apps and Accounting publisher checks passed");
    } finally {
        fs.writeFileSync(path.join(data, "publisher-browser.json"), JSON.stringify(evidence, null, 2));
        await browser.close();
    }
}

main().catch((error) => {
    console.error(error);
    process.exitCode = 1;
});
