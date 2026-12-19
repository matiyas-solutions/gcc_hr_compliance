"""Product renamed from "Gulf HR Compliance" to "GCC HR Compliance".

The new workspace, sidebar and desktop icon are installed by the regular sync; this removes
the old-named records so the desk does not show both. Internal names (the app
`gulf_hr_compliance`, its module and DocTypes) are unchanged.
"""

import frappe

OLD = "Gulf HR Compliance"


def execute():
	for doctype in ("Workspace", "Sidebar", "Workspace Sidebar", "Desktop Icon"):
		if frappe.db.exists("DocType", doctype) and frappe.db.exists(doctype, OLD):
			frappe.delete_doc(doctype, OLD, force=True, ignore_permissions=True, ignore_missing=True)
	frappe.clear_cache()
