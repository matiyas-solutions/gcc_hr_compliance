// Split a sick leave across the country's tiers (full pay, partial pay, unpaid) in order.
// Works on an unsaved form: HRMS will not save a sick leave longer than the full-pay balance.
frappe.ui.form.on("Leave Application", {
	refresh(frm) {
		frm.trigger("sick_leave_button");
	},
	leave_type(frm) {
		frm.trigger("sick_leave_button");
	},
	sick_leave_button(frm) {
		frm.remove_custom_button(__("Split into Sick Leave Tiers"));
		if (frm.doc.docstatus !== 0 || !(frm.doc.leave_type || "").startsWith("Sick Leave")) return;
		frm.add_custom_button(__("Split into Sick Leave Tiers"), () => {
			const d = frm.doc;
			if (!d.employee || !d.from_date || !d.to_date) return frappe.msgprint(__("Set the Employee and the dates first"));
			const values = {
				name: frm.is_new() ? null : d.name,
				employee: d.employee,
				company: d.company,
				leave_type: d.leave_type,
				from_date: d.from_date,
				to_date: d.to_date,
				leave_approver: d.leave_approver,
				description: d.description,
				posting_date: d.posting_date,
			};
			frappe
				.call("gcc_hr_compliance.compliance.queries.split_sick_leave", { values })
				.then(({ message: names }) => {
					frappe.msgprint(__("Created {0} draft application(s): {1}", [names.length, names.join(", ")]));
					frappe.set_route("List", "Leave Application", { employee: d.employee, docstatus: 0 });
				});
		});
	},
});
