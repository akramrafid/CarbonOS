"""Switch off the eligibility rules CarbonOS used to create for itself.

They cited government documents nobody had checked. The rows are kept (is_active=False) with a
note, and every project they made "positive_list" goes back to "pending_review".
"""
from django.db import migrations

SHIPPED = (
    ("Forestry", "Afforestation", "Bangladesh NDC 3.0 Annex 2 - Priority AFOLU Mitigation"),
    ("Forestry", "Reforestation", "MoEFCC Article 6 DNA Pilot Guideline 2024"),
    ("Agriculture", "Methane Avoidance", "Bangladesh Climate Change Strategy and Action Plan (BCCSAP)"),
    ("Energy", "Solar Irrigation", "SREDA National Solar Irrigation Roadmap 2030"),
    ("Energy", "Clean Cookstoves", "National Action Plan for Clean Cooking (2020-2030)"),
    ("Energy", "Fossil Efficiency Upgrade", "UNFCCC Article 6.2 Environmental Integrity Guidance (COP26/28)"),
    ("Waste", "Landfill Gas Incineration", "DOE National Solid Waste Management Rules"),
    ("Energy", "Utility Solar PV", "Power Division Renewable Energy Policy 2024"),
)
NOTE = "Switched off: created by CarbonOS, never confirmed with the body it cites."


def retire(apps, _schema):
    Rule = apps.get_model("national_registry_bridge", "PositiveNegativeRule")
    Project = apps.get_model("national_registry_bridge", "RegistryProject")
    for sector, mitigation, reference in SHIPPED:
        rules = Rule.objects.filter(sector=sector, mitigation_type=mitigation, regulatory_reference=reference, is_active=True)
        if rules.exists():
            rules.update(is_active=False, notes=NOTE)
            Project.objects.filter(sector__iexact=sector, mitigation_type__iexact=mitigation).update(eligibility_status="pending_review")


class Migration(migrations.Migration):
    dependencies = [("national_registry_bridge", "0003_article62_loa_aef_cad_overlap")]
    operations = [migrations.RunPython(retire, migrations.RunPython.noop)]
