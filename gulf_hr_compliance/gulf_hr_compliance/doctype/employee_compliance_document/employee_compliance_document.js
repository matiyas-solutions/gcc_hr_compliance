// Copyright (c) 2026, Gulf HR Compliance contributors
// For license information, please see license.txt

frappe.ui.form.on("Employee Compliance Document", {
	setup(frm) {
		frm.set_query("document_type", () => ({
			query: "gulf_hr_compliance.compliance.queries.document_type_query",
			filters: { employee: frm.doc.employee },
		}));
	},
	refresh(frm) {
		const colors = { Valid: "green", "Expiring Soon": "orange", Expired: "red" };
		if (frm.doc.status && colors[frm.doc.status]) {
			frm.page.set_indicator(__(frm.doc.status), colors[frm.doc.status]);
		}
		if (!frm.is_new() && frm.doc.is_active) {
			frm.add_custom_button(__("Renew"), () => {
				frappe.new_doc("Employee Compliance Document", {
					employee: frm.doc.employee,
					document_type: frm.doc.document_type,
					issuing_country: frm.doc.issuing_country,
				});
			});
		}
	},
});
