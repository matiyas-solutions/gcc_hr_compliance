"""Step 2 of moving a site from the old app `gulf_hr_compliance` to `gcc_hr_compliance`.

Run after migrate_from_gulf.sql and a Redis cache flush, before `bench migrate`:

	bench --site <site> execute gcc_hr_compliance.setup.migrate_from_gulf.run

Renames, keeping all data and links:
- module / app references left in other tables
- the 16 "Gulf ..." DocTypes to "GCC ..." (tables, Link fields and dynamic links follow)
- custom fields gulf_* to gcc_* (columns renamed, values kept)
- demo records named "Gulf ..." (companies, holiday lists, salary structures, appraisal template)
- workspace and sidebar labels "Gulf ..."

Safe to run again: anything already renamed is skipped.
"""

import frappe

OLD_APP, NEW_APP = "gulf_hr_compliance", "gcc_hr_compliance"
OLD_MODULE, NEW_MODULE = "Gulf HR Compliance", "GCC HR Compliance"

DOCTYPES = [
	"Country Rule",
	"Document Type",
	"Government Fee",
	"Gratuity Calculation",
	"Gratuity Calculation Detail",
	"Gratuity Resignation Factor",
	"Gratuity Slab",
	"HR Settings",
	"Increment Rule",
	"Minimum Wage Rule",
	"Nationalisation Target",
	"Nationalisation Weight",
	"Profession Quota",
	"Salary Component Item",
	"Social Insurance Rule",
	"Statutory Leave",
]


def log(msg):
	print(msg)


def run():
	frappe.flags.in_patch = True  # allows renaming standard DocTypes without touching files on disk
	frappe.set_user("Administrator")

	rename_column_values("module", OLD_MODULE, NEW_MODULE)
	rename_column_values("app", OLD_APP, NEW_APP)

	for suffix in DOCTYPES:
		old, new = f"Gulf {suffix}", f"GCC {suffix}"
		if frappe.db.exists("DocType", old) and not frappe.db.exists("DocType", new):
			frappe.rename_doc("DocType", old, new, force=True, show_alert=False, rebuild_search=False)
			log(f"DocType {old} -> {new}")
	frappe.db.commit()

	rename_custom_fields()
	frappe.db.commit()

	rename_demo_records()
	rename_labels()
	frappe.db.commit()
	frappe.clear_cache()
	log("done: now run bench migrate")


def rename_column_values(column: str, old: str, new: str):
	"""Replace a value in every table that has the column (module, app ...)."""
	tables = frappe.db.sql(
		"""select table_name from information_schema.columns
		where table_schema = database() and column_name = %s and table_name like 'tab%%'""",
		column,
		pluck=True,
	)
	for table in tables:
		count = frappe.db.sql(f"select count(*) from `{table}` where `{column}` = %s", old)[0][0]
		if count:
			frappe.db.sql(f"update `{table}` set `{column}` = %s where `{column}` = %s", (new, old))
			log(f"{table}.{column}: {count} row(s) {old} -> {new}")


def rename_labels():
	"""rename_doc updates link targets but not their labels (workspace links, shortcuts, sidebar items)."""
	for table in ("Workspace Link", "Workspace Shortcut", "Workspace Sidebar Item", "Sidebar Item"):
		if not frappe.db.table_exists(table):
			continue
		frappe.db.sql(
			f"update `tab{table}` set label = concat('GCC ', substring(label, 6)) where label like %s",
			("Gulf %",),
		)
	log("workspace labels renamed")


def rename_custom_fields():
	fields = frappe.db.sql(
		"""select name, dt, fieldname, insert_after from `tabCustom Field` where fieldname like %s""",
		"gulf\\_%",
		as_dict=True,
	)
	for cf in fields:
		new = "gcc_" + cf.fieldname[len("gulf_"):]
		if frappe.db.exists("Custom Field", {"dt": cf.dt, "fieldname": new}):
			continue
		if frappe.db.has_column(cf.dt, cf.fieldname):
			frappe.db.rename_column(cf.dt, cf.fieldname, new)
		insert_after = cf.insert_after or ""
		if insert_after.startswith("gulf_"):
			insert_after = "gcc_" + insert_after[len("gulf_"):]
		frappe.db.sql(
			"update `tabCustom Field` set name = %s, fieldname = %s, insert_after = %s where name = %s",
			(f"{cf.dt}-{new}", new, insert_after, cf.name),
		)
	frappe.db.sql(
		"""update `tabProperty Setter` set field_name = concat('gcc_', substring(field_name, 6))
		where field_name like 'gulf\\_%%'"""
	)
	for dt in {cf.dt for cf in fields}:
		frappe.clear_cache(doctype=dt)
	log(f"custom fields renamed: {len(fields)}")


def rename_demo_records():
	"""Demo data created by setup.demo under the old name."""
	renames = []
	for company in frappe.get_all("Company", filters={"name": ("like", "Gulf Demo %")}, pluck="name"):
		renames.append(("Company", company, "GCC" + company[len("Gulf"):]))
	for hl in frappe.get_all("Holiday List", filters={"name": ("like", "Gulf Demo %")}, pluck="name"):
		renames.append(("Holiday List", hl, "GCC" + hl[len("Gulf"):]))
	for ss in frappe.get_all("Salary Structure", filters={"name": ("like", "% Gulf Structure %")}, pluck="name"):
		renames.append(("Salary Structure", ss, ss.replace(" Gulf Structure ", " GCC Structure ")))
	if frappe.db.exists("Appraisal Template", "Gulf Demo Annual Review"):
		renames.append(("Appraisal Template", "Gulf Demo Annual Review", "GCC Demo Annual Review"))

	for doctype, old, new in renames:
		if frappe.db.exists(doctype, new):
			continue
		frappe.rename_doc(doctype, old, new, force=True, show_alert=False, rebuild_search=False)
		log(f"{doctype} {old} -> {new}")
		frappe.db.commit()
