/**
 * Illustrative Bangladesh sector profiles (demo baselines) for the homepage Sector Reference Profiles section.
 * These are generic archetypes, not real organisations: no company names, logos, websites or named people.
 * Footprints are modelled from the illustrative inputs below with demo factors (see computeProfileScopeShares).
 */

export const SECTOR_REFERENCE_PROFILES = [
  {
    id: 'ev-assembler',
    name: 'Electric two-wheeler assembler',
    sector: 'Clean Electric Mobility',
    category: 'mobility',
    headquarters: 'Gazipur',
    reportingStandard: 'GHG Protocol Scope 1–3 (illustrative)',
    reviewerRole: 'Fleet decarbonisation reviewer',
    facilities: [
      { name: 'Central EV Assembly Plant', location: 'Gazipur' },
      { name: 'Lithium Battery Testing Lab', location: 'Tejgaon, Dhaka' },
      { name: 'Fast-Charging Network Depot 01', location: 'Uttara, Dhaka' },
    ],
    baselineInputs: {
      diesel: 1200,
      petrol: 800,
      lpg: 450,
      electricity: 142000,
      airTravel: 28000,
      truckTransport: 46000,
      rawMaterials: 420,
    },
    sustainabilityHighlight: 'Electric two-wheeler assembly with a fast-charging depot',
    sampleInvoiceName: 'ev-assembly-ht-power-bill.sample.pdf',
    sampleInvoiceType: 'Industrial High-Tension (HT-3) Power & Battery Charging',
  },
  {
    id: 'fashion-marketplace',
    name: 'Online fashion marketplace',
    sector: 'Fashion Marketplace',
    category: 'fashion',
    headquarters: 'Dhaka',
    reportingStandard: 'GHG Protocol Scope 1–3 (illustrative)',
    reviewerRole: 'Scope 3 and logistics reviewer',
    facilities: [
      { name: 'Corporate HQ & Digital Studio', location: 'Gulshan-2, Dhaka' },
      { name: 'Fulfilment & Garment Logistics Hub', location: 'Tejgaon, Dhaka' },
    ],
    baselineInputs: {
      diesel: 1800,
      petrol: 2400,
      lpg: 250,
      electricity: 48000,
      airTravel: 25000,
      truckTransport: 65000,
      rawMaterials: 820,
    },
    sustainabilityHighlight: 'Apparel resale with outsourced freight and packaging',
    sampleInvoiceName: 'apparel-freight-packaging-statement.sample.pdf',
    sampleInvoiceType: 'Apparel Supply Chain Freight & Eco-Packaging Materials Statement',
  },
  {
    id: 'vehicle-rental-fleet',
    name: 'Vehicle rental fleet',
    sector: 'Two-Wheeler Rental & Fleet Leasing',
    category: 'mobility',
    headquarters: 'Dhaka',
    reportingStandard: 'GHG Protocol Scope 1–3 (illustrative)',
    reviewerRole: 'Leased-assets GHG reviewer',
    facilities: [
      { name: 'Central Maintenance & Fleet Hub', location: 'Dhanmondi, Dhaka' },
      { name: 'Chittagong Tourism Hub', location: 'GEC Circle, Chittagong' },
      { name: "Cox's Bazar Beach Coastal Hub", location: "Kolatoli, Cox's Bazar" },
    ],
    baselineInputs: {
      diesel: 3600,
      petrol: 18500,
      lpg: 600,
      electricity: 42000,
      airTravel: 12000,
      truckTransport: 22000,
      rawMaterials: 80,
    },
    sustainabilityHighlight: 'Mixed petrol and electric rental fleet',
    sampleInvoiceName: 'rental-fleet-fuel-invoice.sample.pdf',
    sampleInvoiceType: 'Commercial Fleet Fuel Waybill & Workshop Power',
  },
  {
    id: 'university-campus',
    name: 'Private university campus',
    sector: 'Higher Education & Sustainable Campus',
    category: 'education',
    headquarters: 'Chattogram',
    reportingStandard: 'GHG Protocol Scope 1–3 (illustrative)',
    reviewerRole: 'Campus sustainability reviewer',
    facilities: [
      { name: 'Main Academic Complex & Labs', location: 'Khulshi, Chittagong' },
      { name: 'Student Innovation & Tech Hub', location: 'Chittagong' },
      { name: 'Central Library & Auditorium', location: 'Chittagong' },
    ],
    baselineInputs: {
      diesel: 8400,
      petrol: 2900,
      lpg: 1800,
      electricity: 210000,
      airTravel: 48000,
      truckTransport: 14000,
      rawMaterials: 120,
    },
    sustainabilityHighlight: 'Campus electricity, standby generators and rooftop solar',
    sampleInvoiceName: 'campus-electricity-net-meter-bill.sample.pdf',
    sampleInvoiceType: 'High-Tension Institutional Utility Bill with Solar Net Metering',
  },
  {
    id: 'school-transport',
    name: 'School transport operator',
    sector: 'Smart Student Transit & Fleet Logistics',
    category: 'mobility',
    headquarters: 'Dhaka',
    reportingStandard: 'GHG Protocol Scope 1–3 (illustrative)',
    reviewerRole: 'Transport fuel reviewer',
    facilities: [
      { name: 'Central Fleet Depot & Service Garage', location: 'Mirpur, Dhaka' },
      { name: 'Route Telemetry Dispatch Command', location: 'DOHS, Dhaka' },
    ],
    baselineInputs: {
      diesel: 28500,
      petrol: 1400,
      lpg: 850,
      electricity: 38000,
      airTravel: 6000,
      truckTransport: 9500,
      rawMaterials: 95,
    },
    sustainabilityHighlight: 'Diesel school-bus routes',
    sampleInvoiceName: 'bulk-diesel-receipt.sample.pdf',
    sampleInvoiceType: 'Commercial Fleet Bulk Fuel Purchase & Dispatch Log',
  },
  {
    id: 'urban-delivery-fleet',
    name: 'Urban delivery fleet',
    sector: 'On-Demand Urban Logistics & Delivery',
    category: 'mobility',
    headquarters: 'Dhaka',
    reportingStandard: 'GHG Protocol Scope 1–3 (illustrative)',
    reviewerRole: 'Urban logistics reviewer',
    facilities: [
      { name: 'Tejgaon Central Sorting Facility', location: 'Tejgaon, Dhaka' },
      { name: 'Chittagong Port Transit Hub', location: 'Agrabad, Chittagong' },
    ],
    baselineInputs: {
      diesel: 16400,
      petrol: 9200,
      lpg: 750,
      electricity: 54000,
      airTravel: 18000,
      truckTransport: 62000,
      rawMaterials: 180,
    },
    sustainabilityHighlight: 'Last-mile delivery and inter-district freight',
    sampleInvoiceName: 'inter-district-freight-waybill.sample.pdf',
    sampleInvoiceType: 'Consolidated Freight Ton-Km & Logistics Hub Fuel Waybill',
  },
  {
    id: 'jute-biopolymer-mill',
    name: 'Jute biopolymer mill',
    sector: 'Circular Bioplastics & Jute Packaging',
    category: 'circular',
    headquarters: 'Narayanganj',
    reportingStandard: 'GHG Protocol Scope 1–3 (illustrative)',
    reviewerRole: 'Industrial process reviewer',
    facilities: [
      { name: 'Narayanganj Jute Biopolymer Mill', location: 'Narayanganj' },
      { name: 'Eco-Packaging Extrusion Works', location: 'Narsingdi' },
      { name: 'Corporate Sales & Export Office', location: 'Motijheel, Dhaka' },
    ],
    baselineInputs: {
      diesel: 9800,
      petrol: 1900,
      lpg: 3100,
      electricity: 285000,
      airTravel: 42000,
      truckTransport: 88000,
      rawMaterials: 950,
    },
    sustainabilityHighlight: 'Gas-fired boiler steam for jute biopolymer processing',
    sampleInvoiceName: 'mill-gas-boiler-steam-invoice.sample.pdf',
    sampleInvoiceType: 'Industrial Gas, Saturated Steam & WASA Effluent Treatment Statement',
  },
];

export const SECTOR_REFERENCE_CATEGORIES = [
  { id: 'all', label: 'All illustrative profiles', count: 7 },
  { id: 'mobility', label: 'Clean Mobility & Fleet', count: 4 },
  { id: 'circular', label: 'Circular Economy & Packaging', count: 1 },
  { id: 'education', label: 'Higher Education & Campus', count: 1 },
  { id: 'fashion', label: 'Fashion Marketplace', count: 1 },
];

export function computeProfileScopeShares(profile) {
  const b = profile?.baselineInputs || {};
  const dieselKg = Number(b.diesel || 0) * 2.68;
  const petrolKg = Number(b.petrol || 0) * 2.31;
  const lpgKg = Number(b.lpg || 0) * 2.98;
  // Demo factors (kgCO2e per L / kWh / km / t), the same placeholders as the workspace demo fixture; no floors added.
  const scope1 = Math.round((dieselKg + petrolKg + lpgKg) / 1000);
  const scope2 = Math.round((Number(b.electricity || 0) * 0.634) / 1000);
  const scope3 = Math.round(
    (Number(b.truckTransport || 0) * 0.14 + Number(b.airTravel || 0) * 0.18 + Number(b.rawMaterials || 0) * 1.4) / 1000
  );
  const total = scope1 + scope2 + scope3 || 1;
  const s1Pct = Math.round((scope1 / total) * 100);
  const s2Pct = Math.round((scope2 / total) * 100);
  const s3Pct = Math.max(0, 100 - s1Pct - s2Pct);
  return { scope1, scope2, scope3, total: scope1 + scope2 + scope3, s1Pct, s2Pct, s3Pct };
}
