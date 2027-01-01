# Copyright (c) 2026, Matiyas Solutions LLP
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class GCCCountryRule(Document):
	def validate(self):
		self.validate_bands("gratuity_slabs", _("Gratuity Slabs"))
		self.validate_bands("resignation_factors", _("Resignation Reduction Factors"))
		for row in self.resignation_factors:
			if not 0 <= flt(row.fraction) <= 1:
				frappe.throw(_("Row {0}: resignation fraction must be between 0 and 1").format(row.idx))
		if flt(self.month_days_divisor) <= 0 or flt(self.year_days) <= 0:
			frappe.throw(_("Days in Month and Days in Service Year must be greater than zero"))
		for row in self.social_insurance_rules:
			if row.from_date and row.to_date and row.from_date > row.to_date:
				frappe.throw(_("Contribution row {0}: Effective From is after Effective Till").format(row.idx))

	def onload(self):
		self.set_onload("has_overtime_slip", bool(frappe.db.exists("DocType", "Overtime Slip")))

	@frappe.whitelist()
	def create_overtime_types(self):
		"""HRMS 16: Overtime Types with this country's multipliers and daily limit."""
		frappe.only_for(("HR Manager", "System Manager"))
		if not frappe.db.exists("DocType", "Overtime Type"):
			frappe.throw(_("Overtime Types need Frappe HR version 16 or later"))
		if self.overtime_wage_basis == "Gross + Premium on Basic":
			frappe.throw(
				_(
					"HRMS Overtime Types multiply one set of components, so they cannot pay the wage plus a premium on "
					"basic ({0}). Enter overtime as hours on an Additional Salary instead: the app applies the exact formula."
				).format(self.country),
				title=_("Not supported for this country"),
			)
		component = frappe.db.get_single_value("GCC HR Settings", "overtime_salary_component")
		if not component:
			frappe.throw(_("Set the Overtime Earning Component in GCC HR Settings"))

		fixed = ("Basic",) if self.overtime_wage_basis == "Basic" else (
			"Basic", "Housing", "Transport", "Food", "Social Allowance", "Other Fixed"
		)
		# regular pay only: earnings that appear in this country's active salary structures
		companies = frappe.get_all("Company", {"country": self.country}, pluck="name")
		in_structures = set(
			frappe.get_all(
				"Salary Detail",
				filters={"parenttype": "Salary Structure", "parentfield": "earnings",
						 "parent": ("in", frappe.get_all("Salary Structure", {"company": ("in", companies or [""]),
							"docstatus": 1, "is_active": "Yes"}, pluck="name") or [""])},
				pluck="salary_component",
			)
		)
		components = [
			c for c in frappe.get_all(
				"Salary Component",
				filters={"type": "Earning", "disabled": 0, "gcc_wps_category": ("in", fixed)},
				pluck="name",
			)
			if c in in_structures
		]
		if not components:
			frappe.throw(
				_("No regular earnings found: set the WPS Earning Category on the components of your active salary structures")
			)

		done = []
		for label, rate in (("Normal", self.overtime_rate), ("Night", self.overtime_rate_night or self.overtime_rate)):
			name = f"{self.country} - {label}"
			doc = frappe.get_doc("Overtime Type", name) if frappe.db.exists("Overtime Type", name) else frappe.new_doc("Overtime Type")
			if doc.is_new():
				doc.name = name
				doc.flags.name_set = True
			doc.update(
				{
					"overtime_salary_component": component,
					"overtime_calculation_method": "Salary Component Based",
					"standard_multiplier": flt(rate) or 1,
					"applicable_for_weekend": 1,
					"weekend_multiplier": flt(self.overtime_rate_rest_day) or flt(rate) or 1,
					"applicable_for_public_holiday": 1,
					"public_holiday_multiplier": flt(self.overtime_rate_public_holiday)
					or flt(self.overtime_rate_rest_day)
					or flt(rate)
					or 1,
					"maximum_overtime_hours_allowed": flt(self.max_overtime_hours_per_day),
				}
			)
			doc.set("applicable_salary_component", [{"salary_component": c} for c in components])
			doc.save()
			done.append(doc.name)
		return done

	def on_update(self):
		frappe.clear_document_cache(self.doctype, self.name)

	def validate_bands(self, table, label):
		rows = sorted(self.get(table), key=lambda r: flt(r.from_year))
		for i, row in enumerate(rows):
			if row.to_year and flt(row.to_year) <= flt(row.from_year):
				frappe.throw(_("{0} row {1}: To Year must be greater than From Year").format(label, row.idx))
			nxt = rows[i + 1] if i + 1 < len(rows) else None
			if nxt and (not row.to_year or flt(nxt.from_year) < flt(row.to_year)):
				frappe.throw(_("{0}: rows {1} and {2} overlap").format(label, row.idx, nxt.idx))

	@frappe.whitelist()
	def import_filing_template(self, file_url, salary=0):
		"""Fill Filing File Columns (or, with salary, Bank File Columns) from the header row of the authority's template (Excel or CSV)."""
		import csv
		import io

		from gcc_hr_compliance.compliance.si_filing import columns_from_headers

		frappe.only_for(("HR Manager", "System Manager"))
		file = frappe.get_doc("File", {"file_url": file_url})
		content = file.get_content()
		if file.file_name.lower().endswith((".xlsx", ".xlsm")):
			from openpyxl import load_workbook

			ws = load_workbook(io.BytesIO(content), read_only=True).active
			headers = next(ws.iter_rows(max_row=1, values_only=True), ())
			file_type = "Excel"
		elif file.file_name.lower().endswith(".csv"):
			text = content.decode("utf-8-sig") if isinstance(content, bytes) else content
			headers = next(csv.reader(io.StringIO(text)), [])
			file_type = "CSV"
		else:
			frappe.throw(_("Upload the template as an Excel (.xlsx) or CSV file"))
		columns = columns_from_headers(list(headers), salary=bool(int(salary)))
		if not columns:
			frappe.throw(_("No column headers found in the first row of {0}").format(file.file_name))
		if int(salary):
			self.bank_layout_file_type = file_type
			self.set("bank_layout_columns", columns)
		else:
			self.si_filing_file_type = file_type
			self.set("si_filing_columns", columns)
		self.save()
		return {"columns": len(columns), "unmatched": [c["column_header"] for c in columns if c["source"] == "Fixed Value"]}

	@frappe.whitelist()
	def create_leave_types_and_policy(self):
		frappe.only_for(("HR Manager", "System Manager"))
		created = []
		for row in self.statutory_leaves:
			if frappe.db.exists("Leave Type", row.leave_type_name):
				continue
			frappe.get_doc(
				{
					"doctype": "Leave Type",
					"leave_type_name": row.leave_type_name,
					"is_lwp": row.is_lwp,
					"is_ppl": 0 if row.is_lwp else row.is_ppl,
					"fraction_of_daily_salary_per_leave": row.fraction_of_daily_salary if row.is_ppl else 0,
					"max_continuous_days_allowed": row.max_continuous_days,
					"applicable_after": row.applicable_after,
					"is_carry_forward": row.is_carry_forward,
					"maximum_carry_forwarded_leaves": row.max_carry_forward if row.is_carry_forward else 0,
					"include_holiday": row.include_holiday,
				}
			).insert()
			created.append(row.leave_type_name)

		allocations = [
			{"leave_type": r.leave_type_name, "annual_allocation": r.annual_allocation}
			for r in self.statutory_leaves
			if flt(r.annual_allocation) > 0
		]
		policy = None
		if allocations:
			if self.leave_policy and frappe.db.get_value("Leave Policy", self.leave_policy, "docstatus") == 0:
				policy = frappe.get_doc("Leave Policy", self.leave_policy)
				policy.set("leave_policy_details", allocations)
				policy.save()
			elif self.leave_policy and frappe.db.exists("Leave Policy", self.leave_policy):
				frappe.throw(
					_("Leave Policy {0} is already submitted. Cancel it or clear the link to create a new one.").format(
						frappe.bold(self.leave_policy)
					)
				)
			else:
				policy = frappe.get_doc(
					{
						"doctype": "Leave Policy",
						"title": _("{0} Statutory Leave Policy").format(self.country),
						"leave_policy_details": allocations,
					}
				).insert()
				self.db_set("leave_policy", policy.name)

		return {"leave_types": created, "leave_policy": policy.name if policy else None}
