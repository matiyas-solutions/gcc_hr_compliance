// Copyright (c) 2026, Gulf HR Compliance contributors
// For license information, please see license.txt

frappe.ui.form.on("Gulf HR Settings", {
	refresh(frm) {
		frm.add_custom_button(__("Sync Countries with Companies"), () => {
			frappe.confirm(
				__(
					"Create rules for Gulf countries your Companies are in, and delete rules and document types for countries with no Company (records already in use are kept). Continue?"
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
