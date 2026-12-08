/**
 * CarbonOS — Illustrative Sandbox Corporate Client Profiles (DEMO FIXTURES ONLY)
 * All organizations below are fictional sandbox profiles used to demonstrate
 * multi-tenant GHG accounting workflows. None represent live customers or audited data.
 */

export const CLIENT_PROFILES = [
  {
    id: "revoo-ev",
    isDemoFixture: true,
    name: "Dhaka EV Mobility (Demo)",
    legalName: "Dhaka EV Mobility Sandbox Ltd. [FICTIONAL DEMO]",
    logo: "/logo-mark-dark.png",
    logoTheme: "dark",
    website: null,
    sector: "Clean Electric Mobility",
    category: "mobility",
    headquarters: "Gazipur Industrial Zone, Dhaka (Sample)",
    founded: "2021",
    reportingStandard: "GHG Protocol Corporate Standard (Template)",
    assignedAuditor: "Unassigned (Demo Reviewer Persona)",
    facilities: [
      { name: "Sample EV Assembly Plant", location: "Gazipur", type: "Manufacturing & R&D" },
      { name: "Sample Battery Testing Lab", location: "Tejgaon, Dhaka", type: "Testing Hub" },
      { name: "Sample Charging Depot 01", location: "Uttara, Dhaka", type: "Charging Hub" }
    ],
    baselineInputs: {
      diesel: "1200",         // Minimal captive generator backup
      petrol: "800",          // Service rescue vans
      lpg: "450",
      electricity: "142000",  // Assembly lines, battery cell formation & pack charging
      employees: "165",       // Engineers, assembly technicians, field staff
      airTravel: "28000",     // International supplier procurement trips
      truckTransport: "46000",// Battery pack & chassis freight from port
      rawMaterials: "420"     // Aluminum alloys, copper, motor coils
    },
    sustainabilityHighlight: "Illustrative EV assembly Scope 1–3 modeling template (demo fixture)",
    activeInsets: 850,
    creditVintage: "2026",
    sampleInvoiceName: "DEMO_EV_Assembly_Substation_Sample_Bill.pdf",
    sampleInvoiceType: "Sample Industrial High-Tension (HT-3) Power Statement"
  },
  {
    id: "govaly",
    isDemoFixture: true,
    name: "Padma Apparel Circular (Demo)",
    legalName: "Padma Apparel Circular Sandbox Ltd. [FICTIONAL DEMO]",
    logo: "/logo-mark-dark.png",
    logoTheme: "dark",
    website: null,
    sector: "Fashion Marketplace",
    category: "fashion",
    headquarters: "Gulshan-2, Dhaka (Sample)",
    founded: "2020",
    reportingStandard: "GHG Protocol & ISO 14064-1 (Template)",
    assignedAuditor: "Unassigned (Demo Reviewer Persona)",
    facilities: [
      { name: "Sample HQ & Studio", location: "Gulshan-2, Dhaka", type: "Commercial Office" },
      { name: "Sample Garment Logistics Hub", location: "Tejgaon, Dhaka", type: "Distribution Center" }
    ],
    baselineInputs: {
      diesel: "1800",
      petrol: "2400",
      lpg: "250",
      electricity: "48000",
      employees: "85",
      airTravel: "25000",
      truckTransport: "65000",
      rawMaterials: "820"
    },
    sustainabilityHighlight: "Illustrative apparel supply chain Scope 3 modeling template (demo fixture)",
    activeInsets: 1200,
    creditVintage: "2026",
    sampleInvoiceName: "DEMO_Apparel_Logistics_Sample_Invoice.pdf",
    sampleInvoiceType: "Sample Apparel Supply Chain Freight Statement"
  },
  {
    id: "motorent",
    isDemoFixture: true,
    name: "Karnaphuli Fleet Leasing (Demo)",
    legalName: "Karnaphuli Fleet Leasing Sandbox Ltd. [FICTIONAL DEMO]",
    logo: "/logo-mark-dark.png",
    logoTheme: "dark",
    website: null,
    sector: "Two-Wheeler Rental & Fleet Leasing",
    category: "mobility",
    headquarters: "Dhanmondi, Dhaka (Sample)",
    founded: "2019",
    reportingStandard: "GHG Protocol Scope 3 Cat 13 (Template)",
    assignedAuditor: "Unassigned (Demo Reviewer Persona)",
    facilities: [
      { name: "Sample Maintenance & Fleet Hub", location: "Dhanmondi, Dhaka", type: "Depot & Workshop" },
      { name: "Sample Chittagong Hub", location: "Chittagong", type: "Rental Outpost" }
    ],
    baselineInputs: {
      diesel: "3600",
      petrol: "18500",
      lpg: "600",
      electricity: "42000",
      employees: "60",
      airTravel: "12000",
      truckTransport: "22000",
      rawMaterials: "80"
    },
    sustainabilityHighlight: "Illustrative leased fleet combustion modeling template (demo fixture)",
    activeInsets: 420,
    creditVintage: "2026",
    sampleInvoiceName: "DEMO_Fleet_Fuel_Waybill_Sample.pdf",
    sampleInvoiceType: "Sample Commercial Fleet Fuel & Workshop Power Statement"
  },
  {
    id: "east-delta-university",
    isDemoFixture: true,
    name: "Delta Campus Model (Demo)",
    legalName: "Delta Campus Energy Sandbox [FICTIONAL DEMO]",
    logo: "/logo-mark-light.png",
    logoTheme: "light",
    website: null,
    sector: "Higher Education & Campus Operations",
    category: "education",
    headquarters: "Khulshi, Chittagong (Sample)",
    founded: "2008",
    reportingStandard: "GHG Protocol Institutional Standard (Template)",
    assignedAuditor: "Unassigned (Demo Reviewer Persona)",
    facilities: [
      { name: "Sample Academic Complex & Labs", location: "Chittagong", type: "Academic Campus" },
      { name: "Sample Innovation Lab", location: "Chittagong", type: "Research Lab" }
    ],
    baselineInputs: {
      diesel: "8400",
      petrol: "2900",
      lpg: "1800",
      electricity: "210000",
      employees: "320",
      airTravel: "48000",
      truckTransport: "14000",
      rawMaterials: "120"
    },
    sustainabilityHighlight: "Illustrative institutional campus energy & solar net-metering template (demo fixture)",
    activeInsets: 1850,
    creditVintage: "2026",
    sampleInvoiceName: "DEMO_Campus_Utility_Solar_NetMeter_Bill.pdf",
    sampleInvoiceType: "Sample High-Tension Institutional Utility Bill"
  },
  {
    id: "schoolbus-bd",
    isDemoFixture: true,
    name: "Meghna Student Transit (Demo)",
    legalName: "Meghna Student Transit Sandbox Ltd. [FICTIONAL DEMO]",
    logo: "/logo-mark-light.png",
    logoTheme: "light",
    website: null,
    sector: "Student Transit & Fleet Logistics",
    category: "mobility",
    headquarters: "Mirpur, Dhaka (Sample)",
    founded: "2022",
    reportingStandard: "GHG Protocol Scope 1 Fleet Standard (Template)",
    assignedAuditor: "Unassigned (Demo Reviewer Persona)",
    facilities: [
      { name: "Sample Fleet Depot & Garage", location: "Mirpur, Dhaka", type: "Fleet Yard" }
    ],
    baselineInputs: {
      diesel: "28500",
      petrol: "1400",
      lpg: "850",
      electricity: "38000",
      employees: "140",
      airTravel: "6000",
      truckTransport: "9500",
      rawMaterials: "95"
    },
    sustainabilityHighlight: "Illustrative bulk diesel fleet activity template (demo fixture)",
    activeInsets: 620,
    creditVintage: "2026",
    sampleInvoiceName: "DEMO_Transit_Bulk_Diesel_Receipt.pdf",
    sampleInvoiceType: "Sample Commercial Fleet Bulk Fuel Receipt"
  },
  {
    id: "ezygo-bd",
    isDemoFixture: true,
    name: "Surma Urban Logistics (Demo)",
    legalName: "Surma Urban Logistics Sandbox Ltd. [FICTIONAL DEMO]",
    logo: "/logo-mark-light.png",
    logoTheme: "light",
    website: null,
    sector: "On-Demand Urban Logistics & Delivery",
    category: "mobility",
    headquarters: "Tejgaon I/A, Dhaka (Sample)",
    founded: "2021",
    reportingStandard: "GLEC Framework & Scope 3 Cat 4 (Template)",
    assignedAuditor: "Unassigned (Demo Reviewer Persona)",
    facilities: [
      { name: "Sample Sorting Facility", location: "Tejgaon, Dhaka", type: "Fulfillment Center" },
      { name: "Sample Port Transit Hub", location: "Chittagong", type: "Logistics Hub" }
    ],
    baselineInputs: {
      diesel: "16400",
      petrol: "9200",
      lpg: "750",
      electricity: "54000",
      employees: "190",
      airTravel: "18000",
      truckTransport: "62000",
      rawMaterials: "180"
    },
    sustainabilityHighlight: "Illustrative urban freight ton-km modeling template (demo fixture)",
    activeInsets: 780,
    creditVintage: "2026",
    sampleInvoiceName: "DEMO_Logistics_Freight_Waybill.pdf",
    sampleInvoiceType: "Sample Consolidated Freight Waybill"
  },
  {
    id: "polyjute-asia",
    isDemoFixture: true,
    name: "Jamuna Jute Biopolymer (Demo)",
    legalName: "Jamuna Jute Biopolymer Sandbox Ltd. [FICTIONAL DEMO]",
    logo: "/logo-mark-light.png",
    logoTheme: "light",
    website: null,
    sector: "Circular Bioplastics & Jute Packaging",
    category: "circular",
    headquarters: "Narayanganj & Dhaka (Sample)",
    founded: "2020",
    reportingStandard: "GHG Protocol Industrial Manufacturing (Template)",
    assignedAuditor: "Unassigned (Demo Reviewer Persona)",
    facilities: [
      { name: "Sample Jute Biopolymer Mill", location: "Narayanganj", type: "Manufacturing Facility" },
      { name: "Sample Packaging Works", location: "Narsingdi", type: "Processing Factory" }
    ],
    baselineInputs: {
      diesel: "9800",
      petrol: "1900",
      lpg: "3100",
      electricity: "285000",
      employees: "280",
      airTravel: "42000",
      truckTransport: "88000",
      rawMaterials: "950"
    },
    sustainabilityHighlight: "Illustrative industrial steam, natural gas & effluent template (demo fixture)",
    activeInsets: 2400,
    creditVintage: "2026",
    sampleInvoiceName: "DEMO_Jute_Mill_Gas_Boiler_Sample_Invoice.pdf",
    sampleInvoiceType: "Sample Industrial Gas, Steam & Effluent Statement"
  }
];

export const CLIENT_SECTORS = [
  { id: "all", label: "All Demo Profiles", count: 7 },
  { id: "mobility", label: "Clean Mobility & Fleet (Demo)", count: 4 },
  { id: "circular", label: "Circular Economy & Packaging (Demo)", count: 1 },
  { id: "education", label: "Campus Operations (Demo)", count: 1 },
  { id: "fashion", label: "Apparel & Logistics (Demo)", count: 1 }
];

export default CLIENT_PROFILES;
