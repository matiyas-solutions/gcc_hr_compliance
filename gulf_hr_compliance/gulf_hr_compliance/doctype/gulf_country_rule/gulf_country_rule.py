# Copyright (c) 2026, Gulf HR Compliance contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class GulfCountryRule(Document):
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
