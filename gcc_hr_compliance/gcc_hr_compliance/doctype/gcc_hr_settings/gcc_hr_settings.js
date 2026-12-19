// Copyright (c) 2026, Matiyas Solutions LLP
// For license information, please see license.txt

frappe.ui.form.on("GCC HR Settings", {
	refresh(frm) {
		frm.add_custom_button(__("Apply Ramadan Hours"), () => {
			if (frm.is_dirty()) return frappe.msgprint(__("Save the settings first"));
			frappe.confirm(
				__(
					"Assign a shift of each country's Ramadan hours from {0} to {1} to active employees with Reduced Ramadan Hours ticked. Continue?",
					[frappe.datetime.str_to_user(frm.doc.ramadan_start), frappe.datetime.str_to_user(frm.doc.ramadan_end)]
				),
				() =>
					frm.call("apply_ramadan_hours").then(({ message: r }) =>
						frappe.msgprint(
							[__("Shift assignments created: {0}", [r.created])]
								.concat(r.skipped.length ? [__("Skipped:"), ...r.skipped.map(frappe.utils.escape_html)] : [])
								.join("<br>")
						)
					)
			);
		});
		frm.add_custom_button(__("Sync Countries with Companies"), () => {
			frappe.confirm(
				__(
					"Create rules for GCC countries your Companies are in, and delete rules and document types for countries with no Company (records already in use are kept). Continue?"
				),
				() =>
					frm.call("sync_countries").then(({ message: r }) => {
						const list = (a) => (a.length ? a.join(", ") : __("none"));
						frappe.msgprint(
							[
								__("Countries in use: {0}", [list(r.in_use)]),
								__("Added: {0}", [list(r.added)]),
								__("Removed: {0}", [list(r.removed)]),
								r.kept.length ? __("Kept (already referenced): {0}", [list(r.kept)]) : "",
							]
								.filter(Boolean)
								.join("<br>")
						);
					})
			);
		});
	},
});
