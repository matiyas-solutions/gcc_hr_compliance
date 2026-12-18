// Inspection pack: the app's compliance reports for this company in one PDF.
frappe.ui.form.on("Company", {
	refresh(frm) {
		if (frm.is_new() || !frappe.user.has_role(["HR Manager", "System Manager"])) return;
		frm.add_custom_button(
			__("Download Inspection Pack"),
			() =>
				window.open(
					"/api/method/gcc_hr_compliance.compliance.inspection.download_inspection_pack?company=" +
						encodeURIComponent(frm.doc.name)
				),
			__("GCC HR Compliance")
		);
	},
});
