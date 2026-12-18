// Copyright (c) 2026, Matiyas Solutions LLP
// For license information, please see license.txt

frappe.ui.form.on("GCC Disciplinary Action", {
	refresh(frm) {
		if (frm.doc.compliance_notes) {
			frm.set_intro(frm.doc.compliance_notes.replace(/\n/g, "<br>"), "orange");
		}
		if (frm.doc.docstatus === 1 && frm.doc.penalty === "Fine" && !frm.doc.additional_salary) {
			frm.add_custom_button(__("Create Fine Deduction"), () =>
				frm.call("create_fine_deduction").then(({ message }) => {
					frm.reload_doc();
					frappe.set_route("Form", "Additional Salary", message);
				})
			);
		}
	},
});
