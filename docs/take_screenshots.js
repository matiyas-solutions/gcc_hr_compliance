// Retakes the manual's changed screenshots from a running site (1440x900, like the existing ones).
//
//   node docs/take_screenshots.js http://gulfhr16.localhost:8000 Administrator '<password>'
//
// Needs Playwright (npm i playwright; npx playwright install chromium) and a site that has the app
// migrated, the demo data (bench --site <site> execute gcc_hr_compliance.setup.demo.create_demo_data) and at least one
// Employee and Employee Compliance Document. Forms are filled on screen and never saved.
// If a shot fails the script logs it and carries on; fix that selector and rerun.

const { chromium } = require("playwright");
const path = require("path");

const [base, user = "Administrator", password] = process.argv.slice(2);
if (!base || !password) {
	console.error("usage: node docs/take_screenshots.js <site url> <user> <password>");
	process.exit(1);
}
const out = path.join(__dirname, "screenshots");
const wait = (page, ms = 1500) => page.waitForTimeout(ms);

async function login(page) {
	// API login: the login page buttons differ between Frappe 15 and 16
	const r = await page.context().request.post(`${base}/api/method/login`, { form: { usr: user, pwd: password } });
	if (!r.ok()) throw new Error(`login failed: ${r.status()}`);
	await page.goto(`${base}/desk`);
	if (page.url().includes("/login") || !/\/(app|desk)/.test(page.url())) await page.goto(`${base}/app`);
}

async function first(context, doctype, filters = "") {
	const r = await context.request.get(`${base}/api/resource/${doctype}?limit_page_length=1${filters}`);
	const rows = (await r.json()).data || [];
	if (!rows.length) throw new Error(`no ${doctype} on the site`);
	return rows[0].name;
}

async function form(page, desk, doctype, name) {
	await page.goto(`${base}/${desk}/${doctype}/${encodeURIComponent(name)}`);
	await page.waitForFunction((n) => window.cur_frm && cur_frm.doc && cur_frm.doc.name === n, name, { timeout: 30000 });
	await wait(page);
}

(async () => {
	const browser = await chromium.launch();
	const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
	const page = await context.newPage();
	await login(page);
	const desk = page.url().includes("/desk") ? "desk" : "app"; // Frappe 16 uses /desk, 15 uses /app
	const shot = (file) => page.screenshot({ path: path.join(out, file) });
	const clickTab = (label) => page.locator(`.form-tabs .nav-link:has-text("${label}")`).first().click().then(() => wait(page, 500));

	const shots = {
		// updated: the dashboard number cards sit at the top of the workspace
		"02-workspace.png": async () => {
			await page.goto(`${base}/${desk}/gcc-hr-compliance`);
			await wait(page, 4000);
			await shot("02-workspace.png");
		},
		// updated: the Employee tab now has DIFC DEWS Member (ticked on screen only)
		"06-employee-gcc-tab.png": async () => {
			await form(page, desk, "employee", await first(context, "Employee"));
			await clickTab("GCC Compliance");
			await page.evaluate(() => cur_frm.set_value("gcc_dews_member", 1));
			await wait(page, 500);
			await shot("06-employee-gcc-tab.png");
		},
		// updated: UAE rule with the two DIFC DEWS contribution rows
		"05-country-rule-social-insurance.png": async () => {
			await form(page, desk, "gcc-country-rule", "United Arab Emirates");
			await clickTab("Social Insurance");
			await page.evaluate(() => document.querySelector('[data-fieldname="social_insurance_rules"]').scrollIntoView({ block: "end" }));
			await wait(page, 500);
			await shot("05-country-rule-social-insurance.png");
		},
		// updated: fees report now has Make Journal Entry
		"15-report-government-fees.png": async () => {
			await page.goto(`${base}/${desk}/query-report/Government%20Fees%20Forecast`);
			await wait(page, 4000);
			await shot("15-report-government-fees.png");
		},
		// new: hire or pay planner
		"26-report-nationalization-cost-planner.png": async () => {
			await page.goto(`${base}/${desk}/query-report/Nationalization%20Cost%20Planner?company=GCC%20Demo%20KSA%20Co&as_on_date=2026-11-30&cost_per_national=15000`);
			await wait(page, 4000);
			await shot("26-report-nationalization-cost-planner.png");
		},
		// new: an approval form filled in on screen
		"27-compliance-exception.png": async () => {
			await page.goto(`${base}/${desk}/gcc-compliance-exception/new`);
			await page.waitForFunction(() => window.cur_frm && cur_frm.doc, null, { timeout: 30000 });
			const employee = await first(context, "Employee");
			await page.evaluate(async (employee) => {
				await cur_frm.set_value("employee", employee);
				await cur_frm.set_value("check_type", "Minimum Wage");
				await cur_frm.set_value("from_date", frappe.datetime.month_start());
				await cur_frm.set_value("to_date", frappe.datetime.month_end());
				await cur_frm.set_value("reason", "Apprentice on a registered training contract; ministry approval attached.");
			}, employee);
			await page.keyboard.press("Escape"); // close the employee dropdown
			await page.locator(".form-layout").click({ position: { x: 5, y: 5 } });
			await wait(page);
			await shot("27-compliance-exception.png");
		},
		// new: Hijri expiry next to the Gregorian one
		"28-document-hijri-expiry.png": async () => {
			await form(page, desk, "employee-compliance-document", await first(context, "Employee Compliance Document", "&filters=[[\"expiry_date\",\"is\",\"set\"]]"));
			await page.evaluate(() => cur_frm.scroll_to_field("expiry_date_hijri"));
			await wait(page, 500);
			await shot("28-document-hijri-expiry.png");
		},
		// new: custom bank layout columns on a country rule (filled on screen, not saved)
		"29-custom-bank-layout.png": async () => {
			await form(page, desk, "gcc-country-rule", "Kuwait");
			await clickTab("WPS");
			await page.evaluate(async () => {
				await cur_frm.set_value("wps_format", "Custom Bank Layout");
				cur_frm.clear_table("bank_layout_columns");
				[["IBAN", "IBAN / Account"], ["Civil ID", "National / Residence ID"], ["Employee Name", "Employee Name"], ["Amount (KWD)", "Net Pay"]].forEach(
					([column_header, source]) => Object.assign(cur_frm.add_child("bank_layout_columns"), { column_header, source })
				);
				cur_frm.refresh_fields();
				cur_frm.scroll_to_field("bank_layout_columns");
			});
			await wait(page, 800);
			await shot("29-custom-bank-layout.png");
		},
	};

	let failed = 0;
	for (const [file, run] of Object.entries(shots)) {
		try {
			await run();
			console.log("ok  ", file);
		} catch (e) {
			failed++;
			console.log("FAIL", file, "-", e.message.split("\n")[0]);
		}
	}
	await browser.close();
	process.exit(failed ? 2 : 0);
})();
