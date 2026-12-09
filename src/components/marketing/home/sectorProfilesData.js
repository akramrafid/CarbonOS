/**
 * Illustrative Bangladesh Sector Reference Profiles (Demo Baselines)
 * Restored for the homepage Sector Reference Profiles section.
 */

export const SECTOR_REFERENCE_PROFILES = [
  {
    id: 'revoo-ev',
    name: 'Revoo EV',
    logo: '/Reevo.svg',
    logoTheme: 'dark',
    website: 'https://www.revoo-ev.com.bd/',
    sector: 'Clean Electric Mobility',
    category: 'mobility',
    headquarters: 'Gazipur Industrial Zone, Dhaka',
    reportingStandard: 'GHG Protocol & UNEP Electric Mobility',
    assignedAuditor: 'Md. Aminul Islam · Senior Fleet Decarbonization Lead',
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
    sustainabilityHighlight:
      '100% Tailpipe Zero-Emission Electric 2-Wheeler & Fleet Telemetry Tracking',
    activeInsets: 850,
    sampleInvoiceName: 'Revoo_EV_Assembly_DESCO_Substation_Bill.pdf',
    sampleInvoiceType: 'Industrial High-Tension (HT-3) Power & Battery Charging',
  },
  {
    id: 'govaly',
    name: 'Govaly',
    logo: '/govaly.png',
    logoTheme: 'dark',
    website: 'https://govaly.com.bd/',
    sector: 'Fashion Marketplace',
    category: 'fashion',
    headquarters: 'Gulshan-2, Dhaka',
    reportingStandard: 'Sustainable Apparel Coalition (Higg Index) & ISO 14064',
    assignedAuditor: 'Farhana Ahmed, MBA · Sustainable Fashion & Scope 3 Lead',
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
    sustainabilityHighlight:
      'Circular Fashion Resale & Low-Impact Eco-Apparel Logistics',
    activeInsets: 1200,
    sampleInvoiceName: 'Govaly_Fashion_Logistics_EcoPackaging_Invoice.pdf',
    sampleInvoiceType: 'Apparel Supply Chain Freight & Eco-Packaging Materials Statement',
  },
  {
    id: 'motorent',
    name: 'MotoRent',
    logo: '/Motorent.svg',
    logoTheme: 'dark',
    website: 'https://www.motorent.com.bd/',
    sector: 'Two-Wheeler Rental & Fleet Leasing',
    category: 'mobility',
    headquarters: 'Dhanmondi, Dhaka',
    reportingStandard: 'ISO 14064-1 & Leased Asset GHG Protocol Scope 3 Cat 13',
    assignedAuditor: 'Tanvir Rahman, CISA · Leased Assets GHG Specialist',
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
    sustainabilityHighlight:
      'Electric Fleet Transition Tracker & Rental Emission Offset Passports',
    activeInsets: 420,
    sampleInvoiceName: 'MotoRent_Fleet_Fuel_Logistics_Padma_Oil_Invoice.pdf',
    sampleInvoiceType: 'Commercial Fleet Fuel Waybill & Workshop Power',
  },
  {
    id: 'east-delta-university',
    name: 'East Delta University',
    logo: '/East_Delta_University_clean.png',
    logoTheme: 'light',
    website: 'https://www.eastdelta.edu.bd/',
    sector: 'Higher Education & Sustainable Campus',
    category: 'education',
    headquarters: 'East Delta University Campus, Khulshi, Chittagong',
    reportingStandard: 'AASHE STARS & UN Race to Zero for Universities',
    assignedAuditor: 'Dr. Kazi Mostafa · Director of Campus Environmental Sustainability',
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
    sustainabilityHighlight:
      'Net-Zero Campus Road-Map, Solar Rooftop Micro-Grid & Green Education',
    activeInsets: 1850,
    sampleInvoiceName: 'EDU_Campus_BPDB_Chittagong_Solar_NetMeter_Bill.pdf',
    sampleInvoiceType: 'High-Tension Institutional Utility Bill with Solar Net Metering',
  },
  {
    id: 'schoolbus-bd',
    name: 'SchoolBus BD',
    logo: '/School_Bus_clean.png',
    logoTheme: 'light',
    website: 'https://schoolbus.com.bd/',
    sector: 'Smart Student Transit & Fleet Logistics',
    category: 'mobility',
    headquarters: 'Mirpur DOHS, Dhaka',
    reportingStandard: 'GHG Protocol Scope 1 Fleet Standard & Clean Air Initiative',
    assignedAuditor: 'Rezaul Karim · Municipal Transport Sustainability Auditor',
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
    sustainabilityHighlight:
      'Urban Route Optimization Displacing 2,400+ Daily Private Car School Trips',
    activeInsets: 620,
    sampleInvoiceName: 'SchoolBus_BD_Meghna_Petroleum_Bulk_Diesel_Receipt.pdf',
    sampleInvoiceType: 'Commercial Fleet Bulk Fuel Purchase & Dispatch Log',
  },
  {
    id: 'ezygo-bd',
    name: 'EzyGo BD',
    logo: '/ezygo_clean.png',
    logoTheme: 'light',
    website: 'https://www.ezygobd.com/',
    sector: 'On-Demand Urban Logistics & Delivery',
    category: 'mobility',
    headquarters: 'Tejgaon I/A, Dhaka',
    reportingStandard: 'Smart Freight Centre GLEC Framework & Scope 3 Cat 4',
    assignedAuditor: 'Sabbir Hossain · Urban Logistics GHG Lead',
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
    sustainabilityHighlight:
      'Last-Mile Green Dispatch, Electric Cargo Trikes & Consolidated Delivery',
    activeInsets: 780,
    sampleInvoiceName: 'EzyGo_Logistics_InterDistrict_Freight_Waybill.pdf',
    sampleInvoiceType: 'Consolidated Freight Ton-Km & Logistics Hub Fuel Waybill',
  },
  {
    id: 'polyjute-asia',
    name: 'PolyJute Asia',
    logo: '/polyjute_clean.png',
    logoTheme: 'light',
    website: 'https://polyjute.asia/',
    sector: 'Circular Bioplastics & Jute Packaging',
    category: 'circular',
    headquarters: 'Narayanganj & Dhaka',
    reportingStandard: 'ISO 14040 Life Cycle Assessment (LCA) & Ellen MacArthur Circularity',
    assignedAuditor: 'Dr. Nabila Chowdhury · Circular Economy & Biopolymer LCA Specialist',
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
    sustainabilityHighlight:
      '100% Biodegradable Jute Biopolymer Displacing Fossil-Fuel Plastics',
    activeInsets: 2400,
    sampleInvoiceName: 'PolyJute_Mill_Karnaphuli_Gas_Boiler_Steam_Invoice.pdf',
    sampleInvoiceType: 'Industrial Gas, Saturated Steam & WASA Effluent Treatment Statement',
  },
];

export const SECTOR_REFERENCE_CATEGORIES = [
  { id: 'all', label: 'All Enterprise Clients', count: 7 },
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
  const scope1 = Math.max(4, Math.round((dieselKg + petrolKg + lpgKg) / 1000));
  const scope2 = Math.max(8, Math.round((Number(b.electricity || 0) * 0.634) / 1000));
  const scope3 = Math.max(
    12,
    Math.round(
      (Number(b.truckTransport || 0) * 0.14 +
        Number(b.airTravel || 0) * 0.18 +
        Number(b.rawMaterials || 0) * 1.4) /
        1000
    )
  );
  const total = scope1 + scope2 + scope3 || 1;
  const s1Pct = Math.round((scope1 / total) * 100);
  const s2Pct = Math.round((scope2 / total) * 100);
  const s3Pct = Math.max(4, 100 - s1Pct - s2Pct);
  return { scope1, scope2, scope3, s1Pct, s2Pct, s3Pct };
}
