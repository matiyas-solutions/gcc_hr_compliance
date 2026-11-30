frappe.ui.form.on("Payroll Entry", {
	refresh(frm) {
		if (frm.doc.docstatus !== 1 || !frm.doc.salary_slips_submitted) return;
		frm.add_custom_button(
			__("WPS Salary File"),
			() => {
				frappe.new_doc("WPS Payroll File", {
					company: frm.doc.company,
					payroll_entry: frm.doc.name,
					from_date: frm.doc.start_date,
					to_date: frm.doc.end_date,
					payment_date: frm.doc.posting_date,
				});
			},
			__("Create")
		);
	},
});
