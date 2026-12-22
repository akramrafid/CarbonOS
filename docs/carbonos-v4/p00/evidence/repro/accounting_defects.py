"""P00 reproductions of suspected defects. Read-only: in-memory SQLite, no repo writes."""
import sys, datetime as dt
from pathlib import Path
from decimal import Decimal as D
sys.path.insert(0, str(Path(__file__).resolve().parents[5] / "inference"))
from esg_rag import accounting as A
def fac(**k): 
    d=dict(id="f1",region="BD",operational_control=True,financial_control=True,equity_share_pct=D(100)); d.update(k); return A.Facility(**d)
F=A.Factor("ef",1,"grid","electricity","kWh",D("0.6"),"BD","AR6","location",dt.date(2025,1,1),kind="grid_average",uncertainty_pct=D(10))
print("== R1 correlated factor uncertainty: 12 monthly lines, one shared grid factor at 10%")
acts=[]
for m in range(1,13):
    s=dt.date(2025,m,1); e=(s.replace(day=28)+dt.timedelta(days=4)).replace(day=1)-dt.timedelta(days=1)
    acts.append(A.Activity(f"a{m}","f1","electricity",D(100000),"kWh",s,e,data_quality="metered",uncertainty_pct=D(0)))
r=A.calculate(acts,{"f1":fac()},[F],"operational_control")
print("  reported scope2 location uncertainty %:",r.uncertainty["scope2_location"]["uncertainty_pct"]," correct (fully correlated factor):10.00")
one=A.calculate([A.Activity("y","f1","electricity",D(1200000),"kWh",dt.date(2025,1,1),dt.date(2025,12,31),data_quality="metered",uncertainty_pct=D(0))],{"f1":fac()},[F],"operational_control")
print("  same energy as ONE annual line:",one.uncertainty["scope2_location"]["uncertainty_pct"], "totals equal:",one.scope2_location_kg==r.scope2_location_kg)
print("== R2 GRI 302-1: on-site renewable generation and exports in total")
en=A.energy_consumption_summary([
 A.Activity("g","f1","electricity",D(100000),"kWh",dt.date(2025,1,1),dt.date(2025,12,31)),
 A.Activity("s","f1","onsite_renewable_generation",D(50000),"kWh",dt.date(2025,1,1),dt.date(2025,12,31)),
 A.Activity("x","f1","electricity_export",D(10000),"kWh",dt.date(2025,1,1),dt.date(2025,12,31))],{"f1":fac()},"operational_control")
print("  total_energy_mwh reported:",en["total_energy_mwh"]," 100 grid + 50 solar - 10 sold = 140")
print("== R3 captive electricity in energy summary (accounting blocks it, energy does not)")
en=A.energy_consumption_summary([
 A.Activity("c","f1","electricity",D(100000),"kWh",dt.date(2025,1,1),dt.date(2025,12,31),generator_ref="G1")],{"f1":fac()},"operational_control")
print("  electricity_purchased_gj:",en["electricity_purchased_gj"])
print("== R4 combined S123 uncertainty silently drops a scope with unknown uncertainty")
print("  ",A.combine_scope123_uncertainty(D(100),D(5),D(900),None,D(100),D(10)))
print("== R5 cumulative structural changes below threshold")
print("  4 changes of 4%:",[A.evaluate_base_year_recalculation(D(1000),D(40),"x")["recalculation_required"] for _ in range(4)],"cumulative 16%")
