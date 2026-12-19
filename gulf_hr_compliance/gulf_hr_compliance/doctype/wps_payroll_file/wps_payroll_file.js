// Copyright (c) 2026, Gulf HR Compliance contributors
// For license information, please see license.txt

frappe.ui.form.on("WPS Payroll File", {
	setup(frm) {
		frm.set_query("payroll_entry", () => ({
			filters: { company: frm.doc.company, docstatus: 1 },
		}));
	},
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Get Salary Slips"), () => {
			frm.call({ method: "get_salary_slips", doc: frm.doc, freeze: true }).then(() => frm.reload_doc());
		});
		if (frm.doc.employees && frm.doc.employees.length) {
			frm.add_custom_button(__("Generate File"), () => {
				frm.call({ method: "generate_file", doc: frm.doc, freeze: true }).then(({ message }) => {
					frm.reload_doc();
					if (message) window.open(message);
				});
			}).addClass("btn-primary");
		}
		if (frm.doc.generated_file && !frm.doc.submitted_on) {
			frm.add_custom_button(__("Mark as Submitted"), () => {
				frm.set_value("submitted_on", frappe.datetime.get_today());
				frm.save();
			});
		}
		const colors = { Submitted: "green", "Submitted Late": "orange", Overdue: "red", Generated: "blue" };
		if (frm.doc.submission_status && colors[frm.doc.submission_status]) {
			frm.page.set_indicator(__(frm.doc.submission_status), colors[frm.doc.submission_status]);
		}
		if (frm.doc.validation_messages) {
			frm.dashboard.set_headline_alert(
				`<div class="text-danger">${frappe.utils.escape_html(frm.doc.validation_messages).replace(/\n/g, "<br>")}</div>`
			);
		}
	},
	company(frm) {
		if (!frm.doc.company) return;
		frappe.db.get_value("Company", frm.doc.company, "country").then(({ message }) => {
			if (!message || !message.country) return;
			frappe.db.get_value("Gulf Country Rule", message.country, "wps_format").then((r) => {
				if (r.message && r.message.wps_format) frm.set_value("wps_format", r.message.wps_format);
			});
		});
	},
	payroll_entry(frm) {
		if (!frm.doc.payroll_entry) return;
		frappe.db
			.get_value("Payroll Entry", frm.doc.payroll_entry, ["start_date", "end_date", "company"])
			.then(({ message }) => {
				frm.set_value({
					from_date: message.start_date,
					to_date: message.end_date,
					company: message.company,
				});
			});
	},
});
