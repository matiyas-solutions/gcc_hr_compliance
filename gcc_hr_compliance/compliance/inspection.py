"""Inspection pack: one PDF per company with the app's compliance reports, for a labour inspection."""

import frappe
from frappe import _
from frappe.utils import add_months, getdate, today

REPORT_MODULE = "gcc_hr_compliance.gcc_hr_compliance.report.{0}.{0}.execute"
MAX_ROWS = 60  # keep the pack readable; the full lists are in the reports

# Arabic column headers for the reports in the pack (English is shown above each)
AR = {
	"Annual Limit (h)": "الحد السنوي (ساعة)", "Busiest Day (h)": "أطول يوم (ساعة)", "Category": "الفئة",
	"Company": "الشركة", "Country": "الدولة", "Currency": "العملة", "Daily Limit (h)": "الحد اليومي (ساعة)",
	"Days": "الأيام", "Days Late": "أيام التأخير", "Days Worked": "أيام العمل", "Days over Max": "أيام تجاوز الحد",
	"Days to Expiry": "الأيام حتى الانتهاء", "Deadline": "الموعد النهائي", "Department": "القسم", "Detail": "التفاصيل",
	"Document": "المستند", "Document Type": "نوع المستند", "Due Date": "تاريخ الاستحقاق", "Employee": "الموظف",
	"Employee Name": "اسم الموظف", "Est. Penalty / Month": "الغرامة التقديرية / شهر", "Expatriates": "الوافدون",
	"Expiry Date": "تاريخ الانتهاء", "Format": "الصيغة", "GCC Nationals": "مواطنو دول الخليج", "Headcount": "عدد الموظفين",
	"Hours": "الساعات", "Issues": "الملاحظات", "Longest Run in Period": "أطول فترة عمل متواصلة",
	"Missing Document": "المستند الناقص", "Month": "الشهر", "National %": "نسبة المواطنين",
	"Nationality Not Set": "الجنسية غير محددة", "Nationals": "المواطنون", "Nationals Counted": "المواطنون المحتسبون",
	"Nationals Needed": "المواطنون المطلوبون", "Net Wages": "صافي الأجور", "Number": "الرقم",
	"Overtime Hours": "ساعات العمل الإضافي", "Period": "الفترة", "Programme": "البرنامج",
	"Ramadan Days over": "أيام تجاوز ساعات رمضان", "Renewal Cost": "تكلفة التجديد", "Required %": "النسبة المطلوبة",
	"Slips": "القسائم", "Status": "الحالة", "Submitted On": "تاريخ التقديم", "Target %": "النسبة المستهدفة",
	"WPS File": "ملف حماية الأجور", "Wages Covered %": "نسبة الأجور المغطاة", "Week Starting": "بداية الأسبوع",
	"Year to Date (h)": "منذ بداية السنة (ساعة)",
}


def report_section(title: str, title_ar: str, report: str, filters: dict, hide: tuple = ()) -> dict:
	"""Columns and rows of one of the app's reports, formatted for the pack."""
	result = frappe.get_attr(REPORT_MODULE.format(report))(frappe._dict(filters))
	columns = [c for c in result[0] if not c.get("hidden") and c["fieldname"] not in hide]
	rows = [
		[frappe.format(r.get(c["fieldname"]), c, frappe._dict(r)) for c in columns]  # the row gives each amount its currency
		for r in result[1][:MAX_ROWS]
	]
	return {
		"title": title,
		"title_ar": title_ar,
		"headers": [(c["label"], AR.get(c["label"], "")) for c in columns],
		"rows": rows,
		"more": max(len(result[1]) - MAX_ROWS, 0),
	}


def insurance_cover(company: str, employees: int) -> dict:
	"""Active employees with valid health insurance, dependants covered and annual cost."""
	rows = frappe.db.sql(
		"""select count(distinct d.employee) insured, coalesce(sum(d.dependants_covered), 0) dependants,
			coalesce(sum(d.annual_cost), 0) cost
		from `tabEmployee Compliance Document` d join `tabEmployee` e on e.name = d.employee
		where d.company = %s and e.status = 'Active' and d.is_active = 1 and d.document_type like %s
			and (d.expiry_date is null or d.expiry_date >= curdate())""",
		(company, "%Insurance%"),
		as_dict=True,
	)[0]
	rows["uninsured"] = max(employees - int(rows.insured or 0), 0)
	return rows


@frappe.whitelist()
def download_inspection_pack(company: str):
	frappe.only_for(("HR Manager", "System Manager"))
	from frappe.utils.pdf import get_pdf

	from gcc_hr_compliance.compliance.utils import get_country_rule_for_company

	if not get_country_rule_for_company(company):
		frappe.throw(_("No enabled GCC Country Rule for the country of Company {0}").format(company))
	on = getdate(today())
	employees = frappe.get_all(
		"Employee",
		{"company": company, "status": "Active"},
		["gcc_nationality_category", "gcc_contract_registered"],
	)
	counts = {}
	for e in employees:
		counts[e.gcc_nationality_category or _("Not set")] = counts.get(e.gcc_nationality_category or _("Not set"), 0) + 1
	registered = sum(1 for e in employees if e.gcc_contract_registered)
	open_discipline = frappe.db.count("GCC Disciplinary Action", {"company": company, "docstatus": 0})

	sections = [
		report_section(_("Wage Protection (last 6 months)"), "حماية الأجور (آخر 6 أشهر)", "wps_compliance_status",
					   {"company": company, "from_date": add_months(on, -6), "to_date": on}),
		report_section(_("Nationalisation"), "التوطين", "nationalization_ratio",
					   {"company": company, "as_on_date": on, "group_by": "Company"}),
		report_section(_("Documents expired or expiring within 60 days"), "المستندات المنتهية أو التي تنتهي خلال 60 يوماً",
					   "expiring_employee_documents",
					   {"company": company, "report_type": "Expiring Documents", "days": 60, "include_expired": 1}),
		report_section(_("Missing mandatory documents"), "المستندات الإلزامية الناقصة", "expiring_employee_documents",
					   {"company": company, "report_type": "Missing Mandatory Documents"}),
		report_section(_("Overtime against legal limits ({0})").format(on.year), f"العمل الإضافي مقابل الحدود القانونية ({on.year})",
					   "overtime_compliance", {"company": company, "year": on.year}),
		report_section(_("Working-time issues (last 3 months)"), "ملاحظات ساعات العمل (آخر 3 أشهر)", "working_hours_compliance",
					   {"company": company, "from_date": add_months(on, -3), "to_date": on, "only_issues": 1}),
	]
	html = frappe.render_template(
		"gcc_hr_compliance/templates/inspection_pack.html",
		{
			"company": frappe.get_doc("Company", company),
			"on": frappe.utils.formatdate(on),
			"counts": counts,
			"headcount": len(employees),
			"registered": registered,
			"open_discipline": open_discipline,
			"insurance": insurance_cover(company, len(employees)),
			"currency": frappe.get_cached_value("Company", company, "default_currency"),
			"sections": sections,
		},
	)
	frappe.local.response.filename = f"Inspection Pack - {company} - {on}.pdf"
	frappe.local.response.filecontent = get_pdf(html, {"orientation": "Landscape"})
	frappe.local.response.type = "pdf"
