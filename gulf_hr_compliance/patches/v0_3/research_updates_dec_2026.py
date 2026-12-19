"""Refresh Gulf Country Rules with the Dec 2026 follow-up research: KSA Nitaqat bands for
2027-2028, KSA fee notes, Bahrain WPS deadline, Kuwait bank salary file format."""

from gulf_hr_compliance.install import update_country_rules


def execute():
	update_country_rules(["Saudi Arabia", "Bahrain", "Kuwait"])
