// Copyright (c) 2026, Matiyas Solutions LLP
// For license information, please see license.txt

frappe.ui.form.on("GCC Country Rule", {
	refresh(frm) {
		frm.set_intro(
			__(
				"Defaults are based on published law but rates and rules change often. Have them confirmed by your legal or payroll advisor."
			),
			"yellow"
		);
		if (frm.is_new()) return;

		const import_template = (label, salary) =>
			frm.add_custom_button(label, () => {
				new frappe.ui.FileUploader({
					doctype: frm.doctype,
					docname: frm.doc.name,
					restrictions: { allowed_file_types: [".xlsx", ".csv"] },
					on_success: (file) =>
						frm.call("import_filing_template", { file_url: file.file_url, salary }).then(({ message: r }) => {
							frm.reload_doc();
							frappe.msgprint(
								__("{0} columns imported.", [r.columns]) +
									(r.unmatched.length
										? "<br>" +
										  __("Choose the value for: {0}", [r.unmatched.map(frappe.utils.escape_html).join(", ")])
										: "")
							);
						}),
				});
			});
		import_template(__("Import Filing Columns from Template"), 0);
		if (frm.doc.wps_format === "Custom Bank Layout") import_template(__("Import Bank Columns from Template"), 1);

		frm.add_custom_button(__("Create Leave Types & Policy"), () => {
			frm.call("create_leave_types_and_policy").then(({ message }) => {
				const types = message.leave_types.length
					? message.leave_types.join(", ")
					: __("none (all existed)");
				frappe.msgprint(
					__("Leave Types created: {0}", [types]) +
						(message.leave_policy
							? "<br>" +
							  __("Leave Policy {0} is ready for review and submission.", [
									`<a href="/app/leave-policy/${message.leave_policy}">${message.leave_policy}</a>`,
							  ])
							: "")
				);
				frm.reload_doc();
			});
		});
		if (frm.doc.__onload && frm.doc.__onload.has_overtime_slip) {
			frm.add_custom_button(__("Create Overtime Types"), () => {
				frm.call("create_overtime_types").then(({ message }) => {
					frappe.msgprint(
						__("Overtime Types ready: {0}. Use them on Attendance / Overtime Slips.", [message.join(", ")])
					);
				});
			});
		}
		frm.add_custom_button(
			__("Gratuity Provision"),
			() => frappe.set_route("query-report", "Gratuity Provision"),
			__("View")
		);
		frm.add_custom_button(
			__("Nationalization Ratio"),
			() => frappe.set_route("query-report", "Nationalization Ratio"),
			__("View")
		);
	},
});
