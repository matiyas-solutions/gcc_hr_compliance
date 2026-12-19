// Copyright (c) 2026, Gulf HR Compliance contributors
// For license information, please see license.txt

frappe.ui.form.on("Gulf Gratuity Calculation", {
	setup(frm) {
		frm.set_query("employee", () => ({ filters: { company: frm.doc.company || undefined } }));
	},
	refresh(frm) {
		if (frm.doc.docstatus === 1 && !frm.doc.additional_salary && frm.doc.gratuity_amount > 0) {
			frm.add_custom_button(__("Create Additional Salary"), () => {
				frm.call("create_additional_salary").then(({ message }) => {
					frm.reload_doc();
					frappe.set_route("Form", "Additional Salary", message);
				});
			});
		}
		if (frm.doc.calculation_note) {
			frm.dashboard.set_headline(frm.doc.calculation_note);
		}
	},
	employee(frm) {
		if (!frm.doc.employee) return;
		frappe.db.get_value("Employee", frm.doc.employee, "relieving_date").then(({ message }) => {
			if (message && message.relieving_date) frm.set_value("relieving_date", message.relieving_date);
		});
	},
});
