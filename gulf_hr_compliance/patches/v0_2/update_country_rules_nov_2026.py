"""Apply the Nov 2026 legal review to existing Gulf Country Rules (GOSI new-entrant steps,
GPSSA law versions, PIFSS bands, SIO 2026-2028 rates, SPF branches, notice / probation,
Bahrain LMRA WPS, Bahrain gratuity cut-off, ...)."""

from gulf_hr_compliance.install import update_country_rules


def execute():
	update_country_rules()
