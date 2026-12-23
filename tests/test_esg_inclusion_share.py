"""Which share of a record counts, from the ownership in force on the record's own dates (P00 H-03). No database."""
import datetime as dt
import os
import sys
import unittest
from decimal import Decimal as D

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "inference"))
from esg_rag import accounting as acc, energy  # noqa: E402


def span(start, end=None, control=True, pct="100", financial=None, facility="F"):
    return acc.FacilityOwnershipPeriod(facility, dt.date.fromisoformat(start), dt.date.fromisoformat(end) if end else None,
                                       control, control if financial is None else financial, D(pct))


class InclusionShareTest(unittest.TestCase):
    """The pure rule, record by record."""
    fac = acc.Facility("F", "G", True, True, D(100), "LE")

    def share(self, start, end, *spans, method="equity_share"):
        a = acc.Activity(id="A", facility_id="F", activity_type="electricity", quantity=D(1), unit="kWh",
                         period_start=dt.date.fromisoformat(start), period_end=dt.date.fromisoformat(end), factor_id=None)
        return acc.activity_inclusion_share(a, self.fac, method, spans)

    def test_facility_flags_apply_only_without_dated_rows(self):
        self.assertEqual(self.share("2025-01-01", "2025-01-31"), (D(1), None, ""))
        self.assertEqual(self.share("2025-01-01", "2025-01-31", span("2025-01-01", pct="0", facility="OTHER"))[0], D(1))

    def test_share_in_force_on_the_record_dates(self):
        spans = (span("2025-01-01", "2025-06-30", pct="60"), span("2025-07-01", pct="100"))
        self.assertEqual(self.share("2025-06-01", "2025-06-30", *spans)[0], D("0.6"))
        self.assertEqual(self.share("2025-07-01", "2025-07-31", *spans)[0], D(1))
        self.assertEqual(self.share("2025-06-30", "2025-06-30", *spans)[0], D("0.6"))

    def test_record_crossing_a_change_is_refused_with_the_date(self):
        spans = (span("2025-01-01", "2025-06-30", pct="60"), span("2025-07-01", pct="100"))
        for start, end in (("2025-06-15", "2025-07-14"), ("2025-06-30", "2025-07-01")):
            share, code, detail = self.share(start, end, *spans)
            self.assertEqual((share, code), (None, "OWNERSHIP_CHANGES_WITHIN_RECORD"))
            self.assertIn("2025-07-01", detail)
            self.assertNotIn("2025-06-", detail)

    def test_renewal_without_a_change_does_not_need_a_split(self):
        spans = (span("2025-01-01", "2025-06-30", pct="60"), span("2025-07-01", pct="60"))
        self.assertEqual(self.share("2025-06-15", "2025-07-14", *spans)[0], D("0.6"))

    def test_days_outside_every_span_are_outside_the_boundary(self):
        s = span("2025-03-01", "2025-06-30")
        self.assertEqual(self.share("2025-02-01", "2025-02-28", s)[0], D(0))
        self.assertEqual(self.share("2025-07-01", "2025-07-31", s)[0], D(0))
        self.assertEqual(self.share("2025-02-15", "2025-03-14", s)[1], "OWNERSHIP_CHANGES_WITHIN_RECORD")
        self.assertEqual(self.share("2025-06-15", "2025-07-14", s)[1], "OWNERSHIP_CHANGES_WITHIN_RECORD")
        self.assertEqual(self.share("2025-03-01", "2025-06-30", s)[0], D(1))

    def test_contradictory_spans_are_ambiguous_but_only_if_the_share_differs(self):
        spans = (span("2025-01-01", pct="60"), span("2025-03-01", pct="80"))
        self.assertEqual(self.share("2025-01-01", "2025-01-31", *spans)[0], D("0.6"))
        share, code, detail = self.share("2025-03-01", "2025-03-31", *spans)
        self.assertEqual((share, code), (None, "AMBIGUOUS_OWNERSHIP"))
        self.assertIn("2025-03-01", detail)
        self.assertEqual(self.share("2025-03-01", "2025-03-31", *spans, method="operational_control")[0], D(1))

    def test_each_boundary_method_reads_its_own_field(self):
        s = span("2025-01-01", control=True, financial=False, pct="25")
        got = {m: self.share("2025-01-01", "2025-01-31", s, method=m)[0]
               for m in ("operational_control", "financial_control", "equity_share")}
        self.assertEqual(got, {"operational_control": D(1), "financial_control": D(0), "equity_share": D("0.25")})

    def test_energy_summary_uses_the_same_share(self):
        a = acc.Activity(id="A", facility_id="F", activity_type="electricity", quantity=D(1000), unit="kWh",
                         period_start=dt.date(2025, 1, 1), period_end=dt.date(2025, 1, 31), factor_id=None)
        def total(*spans):
            s = energy.balance([a], {"F": self.fac}, "equity_share", dt.date(2025, 1, 1), dt.date(2025, 1, 31), spans)
            return D(str(s["total_energy_mwh"]))
        self.assertEqual(total(span("2025-01-01", pct="60")) / total(), D("0.6"))
        self.assertEqual(total(span("2025-02-01")), 0)


if __name__ == "__main__":
    unittest.main()
