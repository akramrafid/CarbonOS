/**
 * Pure Client-Side ESG & PDF Document Extractor
 * Reads and decompresses PDF, TXT, CSV, JSON, and XLSX files in modern browsers and Node environments.
 * Identifies document types (Electricity Bills, Fuel/Petroleum Invoices, Freight Waybills,
 * Flights/Travel, Raw Materials/Procurement, and Multi-Scope Corporate ESG Audits).
 * Extracts quantitative GHG activity metrics across Scope 1, Scope 2, and Scope 3
 * with verbatim snippets. Output is unreviewed input data, never an assured or verified result.
 */

// Helper to sanitize and parse numbers with commas
export function cleanNumber(str) {
  if (!str) return 0;
  const cleaned = String(str).replace(/,/g, '').trim();
  const val = parseFloat(cleaned);
  return isNaN(val) ? 0 : val;
}

const MAX_CLIENT_FILE_BYTES = 25 * 1024 * 1024;
const MAX_DECOMPRESSED_BYTES = 30 * 1024 * 1024;

async function readBoundedStream(stream) {
  const reader = stream.getReader();
  const chunks = [];
  let total = 0;
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    total += value.byteLength;
    if (total > MAX_DECOMPRESSED_BYTES) {
      await reader.cancel();
      throw new Error('Decompressed document stream exceeds 30 MB safety limit');
    }
    chunks.push(value);
  }
  const merged = new Uint8Array(total);
  let offset = 0;
  for (const c of chunks) {
    merged.set(c, offset);
    offset += c.byteLength;
  }
  return merged;
}

// Universal FlateDecode decompressor using browser native DecompressionStream with Node fallback
async function decompressStreamBytes(bytes) {
  // 1. Node.js runtime fallback (using process.getBuiltinModule so client bundlers never trace node:zlib)
  if (typeof process !== 'undefined' && process?.versions?.node) {
    try {
      const zlib = typeof process.getBuiltinModule === 'function' ? /** @type {any} */ (process.getBuiltinModule('zlib')) : null;
      if (zlib && (zlib.inflateSync || zlib.default?.inflateSync)) {
        const inflateSync = zlib.inflateSync || zlib.default.inflateSync;
        const inflateRawSync = zlib.inflateRawSync || zlib.default.inflateRawSync;
        try {
          return new Uint8Array(inflateSync(Buffer.from(bytes), { maxOutputLength: MAX_DECOMPRESSED_BYTES }));
        } catch {
          try {
            return new Uint8Array(inflateRawSync(Buffer.from(bytes), { maxOutputLength: MAX_DECOMPRESSED_BYTES }));
          } catch {
            // fall through
          }
        }
      }
    } catch {
      // fall through
    }
  }

  // 2. Browser native DecompressionStream with output byte budget
  if (typeof DecompressionStream !== 'undefined') {
    try {
      const ds = new DecompressionStream('deflate');
      const blob = new Blob([bytes]);
      return await readBoundedStream(blob.stream().pipeThrough(ds));
    } catch {
      try {
        const dsRaw = new DecompressionStream('deflate-raw');
        const blob = new Blob([bytes]);
        return await readBoundedStream(blob.stream().pipeThrough(dsRaw));
      } catch {
        return bytes;
      }
    }
  }

  return bytes;
}

// Decodes Adobe ASCII85 encoded byte streams
function decodeAscii85(str) {
  let clean = str.replace(/\s+/g, '');
  if (clean.startsWith('<~')) clean = clean.slice(2);
  if (clean.endsWith('~>')) clean = clean.slice(0, -2);
  const out = [];
  let i = 0;
  while (i < clean.length) {
    if (clean[i] === 'z') {
      out.push(0, 0, 0, 0);
      i++;
      continue;
    }
    let count = 0;
    let val = 0;
    for (let j = 0; j < 5; j++) {
      if (i + j < clean.length) {
        val = val * 85 + (clean.charCodeAt(i + j) - 33);
        count++;
      } else {
        val = val * 85 + 84;
      }
    }
    for (let k = 0; k < count - 1; k++) {
      out.push((val >> ((3 - k) * 8)) & 0xff);
    }
    i += 5;
  }
  return new Uint8Array(out);
}

// Unescape standard PDF text string characters
function unescapePdfString(str) {
  if (!str) return '';
  return str
    .replace(/\\([()\\])/g, '$1')
    .replace(/\\n/g, '\n')
    .replace(/\\r/g, '\r')
    .replace(/\\t/g, '\t')
    .replace(/\\([0-7]{1,3})/g, (_, oct) => String.fromCharCode(parseInt(oct, 8)));
}

/**
 * Extracts human-readable text from a binary PDF ArrayBuffer
 * Preserves newlines across text blocks to maintain table columns and invoice rows
 */
export async function extractTextFromPDF(arrayBuffer) {
  const bytes = new Uint8Array(arrayBuffer);
  const latin1Decoder = new TextDecoder('latin1');
  const fullContent = latin1Decoder.decode(bytes);

  const extractedLines = [];
  const streamRegex = /stream\r?\n([\s\S]*?)\r?\nendstream/g;
  let match;

  while ((match = streamRegex.exec(fullContent)) !== null) {
    const streamRaw = match[1];
    let bytesToDecompress = new Uint8Array(streamRaw.length);
    for (let i = 0; i < streamRaw.length; i++) {
      bytesToDecompress[i] = streamRaw.charCodeAt(i);
    }

    const rawTrimmed = streamRaw.trim();
    if (rawTrimmed.endsWith('~>') || rawTrimmed.startsWith('<~') || /^Gau[`U]|^[!-u]{20,}/.test(rawTrimmed)) {
      try {
        bytesToDecompress = decodeAscii85(rawTrimmed);
      } catch {
        // fallback to streamBytes
      }
    }

    let decodedStream = '';
    try {
      const decompressed = await decompressStreamBytes(bytesToDecompress);
      decodedStream = latin1Decoder.decode(decompressed);
    } catch {
      try {
        const decompressed = await decompressStreamBytes(new Uint8Array(streamRaw.length).map((_, i) => streamRaw.charCodeAt(i)));
        decodedStream = latin1Decoder.decode(decompressed);
      } catch {
        decodedStream = streamRaw;
      }
    }

    let lineBuffer = [];

    // 1. Text blocks with operators: (Text) Tj, ' (Text), " (Text)
    const tjRegex = /\(([^)]*)\)\s*(?:Tj|'|")/g;
    let tjMatch;
    while ((tjMatch = tjRegex.exec(decodedStream)) !== null) {
      const unesc = unescapePdfString(tjMatch[1]);
      if (unesc.trim()) lineBuffer.push(unesc);
    }

    // 2. Arrays: [(Text) 20 (more)] TJ
    const arrayRegex = /\[(.*?)\]\s*TJ/g;
    let arrMatch;
    while ((arrMatch = arrayRegex.exec(decodedStream)) !== null) {
      const inner = arrMatch[1];
      const partRegex = /\(([^)]*)\)/g;
      let pMatch;
      let combined = '';
      while ((pMatch = partRegex.exec(inner)) !== null) {
        combined += unescapePdfString(pMatch[1]);
      }
      if (combined.trim()) lineBuffer.push(combined);
    }

    // 3. Hex strings: <48656c6c6f> Tj
    const hexRegex = /<([0-9a-fA-F]+)>\s*(?:Tj|'|")/g;
    let hexMatch;
    while ((hexMatch = hexRegex.exec(decodedStream)) !== null) {
      try {
        const hex = hexMatch[1];
        let str = '';
        for (let k = 0; k < hex.length; k += 2) {
          str += String.fromCharCode(parseInt(hex.substr(k, 2), 16));
        }
        if (str.trim()) lineBuffer.push(str);
      } catch {
        // ignore hex parse error
      }
    }

    if (lineBuffer.length > 0) {
      extractedLines.push(lineBuffer.join(' '));
    }
  }

  // Fallback: search for printable text if stream extraction returned minimal text
  if (extractedLines.length === 0) {
    const textMatches = fullContent.match(/[A-Za-z0-9\s:.,\-_\/()৳$%]{4,}/g) || [];
    const filtered = textMatches.filter(s => 
      !s.startsWith('/Root') && 
      !s.startsWith('/Catalog') && 
      !s.startsWith('/Length') && 
      !s.startsWith('/Filter')
    );
    if (filtered.length > 0) {
      extractedLines.push(filtered.join('\n'));
    }
  }

  return extractedLines.join('\n');
}

/**
 * Parses raw text from a document, classifies the document type,
 * and extracts GHG Protocol activity metrics across Scopes 1, 2, and 3.
 */
export function parseDocumentTextToEsgParams(text, fileName = 'sample.pdf') {
  const normText = (text || '').replace(/\r\n/g, '\n').replace(/\r/g, '\n');
  const details = [];

  // Determine if document contains multi-scope corporate ESG audit markers
  const hasMultiScopeMarkers = /scope\s*1|scope\s*2|scope\s*3|esg audit|sustainability report|annual audit statement/i.test(normText);

  // 1. Electricity Bill Identification
  const isElectricityBill = !hasMultiScopeMarkers && (
    /electricity bill|electric bill|power development board|bpdb|desco|dpdc|breb|wzpdcl|nesco|reb\b|palli bidyut|substation meter|metered power|active power|units consumed/i.test(normText) ||
    (/reading\s*\(\s*kwh\s*\)/i.test(normText) && /demand charge|meter no/i.test(normText)) ||
    fileName.toLowerCase().includes('electricity') ||
    fileName.toLowerCase().includes('bpdb') ||
    fileName.toLowerCase().includes('desco') ||
    fileName.toLowerCase().includes('dpdc')
  );

  // 2. Fuel / Petroleum Bill Identification
  const isFuelBill = !hasMultiScopeMarkers && !isElectricityBill && (
    /petroleum|fuel delivery|diesel|hsd|octane|petrol|bulk fuel|filling station/i.test(normText) &&
    /liters?|litres?|ltrs?|gallons?/i.test(normText)
  );

  // 3. Gas Bill Identification
  const isGasBill = !hasMultiScopeMarkers && !isElectricityBill && !isFuelBill && (
    /lpg|natural gas|titas|karnaphuli gas|jamuna gas|gas bill|cylinders?/i.test(normText) &&
    /kg|m3|cubic meters?/i.test(normText)
  );

  // 4. Freight / Logistics Identification
  const isFreightBill = !hasMultiScopeMarkers && !isElectricityBill && !isFuelBill && !isGasBill && (
    /transport bill|port city logistics|waybill|freight|drayage|haulage|cargo|truck transport|logistics|covered van|ton-km|t-km|ton-kilometers?/i.test(normText)
  );

  // 5. Air Travel / Flight Identification
  const isFlightBill = !hasMultiScopeMarkers && !isElectricityBill && !isFuelBill && !isGasBill && !isFreightBill && (
    /air travel|passenger-km|passenger distance|flight|airline|biman|ticket spend|itinerary/i.test(normText)
  );

  // 6. Raw Materials / Procurement Identification
  const isRawMaterialsBill = !hasMultiScopeMarkers && !isElectricityBill && !isFuelBill && !isGasBill && !isFreightBill && !isFlightBill && (
    /raw materials?|yarn|fabric|cotton|polymers?|chemicals?|metric tons?|textile inputs?|purchase order|po no/i.test(normText)
  );

  let docType = 'MULTI_SCOPE_AUDIT';
  let primaryCategory = 'multi_category';

  if (isElectricityBill) {
    docType = 'ELECTRICITY_BILL';
    primaryCategory = 'electricity_energy';
  } else if (isFuelBill) {
    docType = 'FUEL_BILL';
    primaryCategory = 'transport';
  } else if (isGasBill) {
    docType = 'GAS_BILL';
    primaryCategory = 'electricity_energy';
  } else if (isFreightBill) {
    docType = 'FREIGHT_BILL';
    primaryCategory = 'transport';
  } else if (isFlightBill) {
    docType = 'FLIGHT_BILL';
    primaryCategory = 'transport';
  } else if (isRawMaterialsBill) {
    docType = 'RAW_MATERIALS_BILL';
    primaryCategory = 'shopping_products';
  }

  // Spend extraction (Financial Amount in BDT)
  let spendBdt = 0;
  const spendLabels = [
    'Total Amount Due', 'Total Payable', 'Grand Total', 'Net Payable',
    'Total Invoiced Spend Amount', 'Total Invoiced Spend', 'Total Invoiced Amount',
    'Total Invoiced Freight Charges', 'Total Invoiced Ticket Spend', 'Total Bill Amount',
    'Net Bill Amount', 'Total Commercial Value', 'Net Amount Due', 'Amount Due',
    'Amount Payable', 'Total Cost', 'Total Expense'
  ];
  for (const label of spendLabels) {
    const re = new RegExp(`${label}[^0-9]{0,160}?([0-9]{1,3}(?:,[0-9]{3})+(?:\\.[0-9]+)?|[0-9]+\\.[0-9]{2}|[0-9]{3,})`, 'i');
    const sm = normText.match(re);
    if (sm) {
      spendBdt = cleanNumber(sm[1]);
      break;
    }
  }
  if (!spendBdt) {
    const fallbackSpend = normText.match(/(?:BDT|Tk\.?|৳)\s*([0-9]{1,3}(?:,[0-9]{3})+(?:\.[0-9]+)?|[0-9]+\.[0-9]{2})/i);
    if (fallbackSpend) spendBdt = cleanNumber(fallbackSpend[1]);
  }

  // Parameters initialization
  let electricity = 0;
  let diesel = 0;
  let petrol = 0;
  let lpg = 0;
  let employees = 0;
  let airTravel = 0;
  let truckTransport = 0;
  let rawMaterials = 0;

  // -------------------------------------------------------------
  // CLASSIFICATION-DRIVEN TARGETED EXTRACTION
  // -------------------------------------------------------------
  if (docType === 'ELECTRICITY_BILL') {
    // 1. Sum of all "Units Consumed" lines (e.g. Academic Block: 14,120 + Hostel Block: 4,520 = 18,640 kWh)
    const unitMatches = [...normText.matchAll(/Units Consumed(?:\s*\([^)]*\))?[\s:]*(\d+[\d,]*)/gi)];
    if (unitMatches.length > 0) {
      electricity = unitMatches.reduce((acc, m) => acc + cleanNumber(m[1]), 0);
      details.push({
        param_name: "electricity",
        value: electricity,
        unit: "kWh",
        scope: "Scope 2",
        source_page: 1,
        raw_snippet: `Units Consumed Summation (${unitMatches.map(m => cleanNumber(m[1]).toLocaleString()).join(' + ')}): ${electricity.toLocaleString()} kWh`,
        confidence: null
      });
    }

    // 2. If electricity is still 0, check Difference between Current and Previous Reading
    if (electricity === 0) {
      const prevMatch = normText.match(/Previous Reading[\s:]*(\d+[\d,]*)/i);
      const currMatch = normText.match(/Current Reading[\s:]*(\d+[\d,]*)/i);
      if (prevMatch && currMatch) {
        const prev = cleanNumber(prevMatch[1]);
        const curr = cleanNumber(currMatch[1]);
        const diff = curr - prev;
        if (diff > 0) {
          electricity = diff;
          details.push({
            param_name: "electricity",
            value: electricity,
            unit: "kWh",
            scope: "Scope 2",
            source_page: 1,
            raw_snippet: `Calculated from Meter Readings: Present (${curr.toLocaleString()}) - Previous (${prev.toLocaleString()}) = ${electricity.toLocaleString()} kWh`,
            confidence: null
          });
        }
      }
    }

    // 3. Fallback: Check standard billed energy and kWh patterns
    if (electricity === 0) {
      const eMatch = normText.match(/(?:billed energy consumed|active energy|energy consumed|power draw|active power|consumption|electricity)[:\s]+(\d+[\d,]*\.?\d*)/i) ||
                     normText.match(/(\d+[\d,]*\.?\d*)\s*(?:kwh|units|mwh)\b/i);
      if (eMatch) {
        electricity = cleanNumber(eMatch[1]);
        details.push({
          param_name: "electricity",
          value: electricity,
          unit: "kWh",
          scope: "Scope 2",
          source_page: 1,
          raw_snippet: eMatch[0].trim().slice(0, 140),
          confidence: null
        });
      }
    }


    if (spendBdt > 0) {
      details.push({
        param_name: "spendBdt",
        value: spendBdt,
        unit: "BDT",
        scope: "Financial",
        source_page: 1,
        raw_snippet: `Total Amount Due Invoiced: BDT ${spendBdt.toLocaleString()}`,
        confidence: 1.0
      });
    }

  } else if (docType === 'FUEL_BILL') {
    const dMatch = normText.match(/(?:high speed diesel|hsd|diesel|fuel quantity|quantity dispatched)[^\d\n]*(\d+[\d,]*\.?\d*)\s*(?:liters?|litres?|ltrs?|l\b)/i) ||
                   normText.match(/(\d+[\d,]*\.?\d*)\s*(?:liters?|litres?|ltrs?|l\b)/i);
    if (dMatch) {
      diesel = cleanNumber(dMatch[1]);
      details.push({
        param_name: "diesel",
        value: diesel,
        unit: "Liters",
        scope: "Scope 1",
        source_page: 1,
        raw_snippet: dMatch[0].trim().slice(0, 140),
        confidence: null
      });
    }
  } else if (docType === 'GAS_BILL') {
    const gMatch = normText.match(/(\d+[\d,]*\.?\d*)\s*(?:kg|cylinders?|m3)/i);
    if (gMatch) {
      lpg = cleanNumber(gMatch[1]);
      details.push({
        param_name: "lpg",
        value: lpg,
        unit: "kg",
        scope: "Scope 1",
        source_page: 1,
        raw_snippet: gMatch[0].trim().slice(0, 140),
        confidence: null
      });
    }
  } else if (docType === 'FREIGHT_BILL') {
    const tMatch = normText.match(/(\d+[\d,]*\.?\d*)\s*(?:ton-kilometers?|tonne-kilometers?|t-km|ton-km)/i) ||
                   normText.match(/transport[^\d\n]*(\d+[\d,]*\.?\d*)/i);
    if (tMatch) {
      truckTransport = cleanNumber(tMatch[1]);
      details.push({
        param_name: "truckTransport",
        value: truckTransport,
        unit: "T-Km",
        scope: "Scope 3",
        source_page: 1,
        raw_snippet: tMatch[0].trim().slice(0, 140),
        confidence: null
      });
    }

    // Trips extraction (e.g. 5-Ton Covered Van: 2 Trips, 3-Ton Open Bed Truck: 3 Trips)
    const tripMatches = [...normText.matchAll(/(\d+(?:\.\d+)?)\s*-?\s*Ton[\s\S]{0,200}?(\d+)\s*Trips?/gi)];
    for (const tm of tripMatches) {
      details.push({
        param_name: "freightTrips",
        value: cleanNumber(tm[2]),
        unit: `trips (${tm[1]} t vehicle)`,
        scope: "Scope 3",
        source_page: 1,
        raw_snippet: tm[0].replace(/\s+/g, ' ').trim().slice(0, 140),
        confidence: null
      });
    }

    // Vehicle-km extraction (e.g. 120 km)
    const kmMatches = [...normText.matchAll(/(?:m\s*icrobus|van|truck|vehicle|car|bus)[\s\S]{0,200}?\b([0-9][0-9,]*(?:\.[0-9]+)?)\s*km\b/gi)];
    for (const km of kmMatches) {
      details.push({
        param_name: "vehicleKm",
        value: cleanNumber(km[1]),
        unit: "vehicle-km",
        scope: "Scope 3",
        source_page: 1,
        raw_snippet: km[0].replace(/\s+/g, ' ').trim().slice(0, 140),
        confidence: null
      });
    }

    // Derive truckTransport from spend if direct T-Km is not stated
    if (truckTransport === 0 && spendBdt > 0) {
      truckTransport = Math.round((spendBdt / 18.0) * 10) / 10;
      details.push({
        param_name: "truckTransport",
        value: truckTransport,
        unit: "T-Km",
        scope: "Scope 3",
        source_page: 1,
        raw_snippet: `Derived freight activity from spend (৳${spendBdt.toLocaleString()} @ 18 BDT/T-Km freight tariff benchmark): ${truckTransport.toLocaleString()} T-Km`,
        confidence: 0.85
      });
    }

    if (spendBdt > 0) {
      details.push({
        param_name: "spendBdt",
        value: spendBdt,
        unit: "BDT",
        scope: "Financial",
        source_page: 1,
        raw_snippet: `Total Payable Invoiced: BDT ${spendBdt.toLocaleString()}`,
        confidence: 1.0
      });
    }
  } else if (docType === 'FLIGHT_BILL') {
    const fMatch = normText.match(/(\d+[\d,]*\.?\d*)\s*(?:passenger-kilometers?|passenger-km|p-km|km)/i);
    if (fMatch) {
      airTravel = cleanNumber(fMatch[1]);
      details.push({
        param_name: "airTravel",
        value: airTravel,
        unit: "km",
        scope: "Scope 3",
        source_page: 1,
        raw_snippet: fMatch[0].trim().slice(0, 140),
        confidence: null
      });
    }
  } else if (docType === 'RAW_MATERIALS_BILL') {
    const rMatch = normText.match(/(\d+[\d,]*\.?\d*)\s*(?:metric tons?|tons?|tonnes?|mts?)/i);
    if (rMatch) {
      rawMaterials = cleanNumber(rMatch[1]);
      details.push({
        param_name: "rawMaterials",
        value: rawMaterials,
        unit: "Tons",
        scope: "Scope 3",
        source_page: 1,
        raw_snippet: rMatch[0].trim().slice(0, 140),
        confidence: null
      });
    }
  } else {
    // -------------------------------------------------------------
    // MULTI-SCOPE ESG AUDIT STATEMENT
    // -------------------------------------------------------------
    const eM = normText.match(/(?:electricity|grid power|desco|dpdc|reb|power draw|active power|consumption)\D{0,35}?(\d+[\d,]*\.?\d*)\s*(?:kwh|units|mwh)/i) ||
               normText.match(/(\d+[\d,]*\.?\d*)\s*(?:kwh|units|mwh)\b/i);
    if (eM) {
      electricity = cleanNumber(eM[1]);
      details.push({ param_name: "electricity", value: electricity, unit: "kWh", scope: "Scope 2", source_page: 1, raw_snippet: eM[0].trim().slice(0, 140), confidence: null });
    }

    const dM = normText.match(/(?:high\s*speed\s*diesel|hsd|generator diesel|backup power|diesel fuel|diesel)\D{0,40}?(\d+[\d,]*\.?\d*)\s*(?:liters?|litres?|ltrs?|l\b)/i);
    if (dM) {
      diesel = cleanNumber(dM[1]);
      details.push({ param_name: "diesel", value: diesel, unit: "Liters", scope: "Scope 1", source_page: 1, raw_snippet: dM[0].trim().slice(0, 140), confidence: null });
    }

    const pM = normText.match(/(?:octane(?:-?95|-?92)?|petrol|fleet transport|motor spirit|gasoline)\D{0,35}?(\d+[\d,]*\.?\d*)\s*(?:liters?|litres?|ltrs?|l\b)/i);
    if (pM) {
      petrol = cleanNumber(pM[1]);
      details.push({ param_name: "petrol", value: petrol, unit: "Liters", scope: "Scope 1", source_page: 1, raw_snippet: pM[0].trim().slice(0, 140), confidence: null });
    }

    const lM = normText.match(/(?:lpg|liquefied petroleum gas|commercial lpg|canteen lpg|boiler auxiliary)\D{0,35}?(\d+[\d,]*\.?\d*)\s*(?:kg|kilograms?|cylinders?|m3)/i);
    if (lM) {
      lpg = cleanNumber(lM[1]);
      details.push({ param_name: "lpg", value: lpg, unit: "kg", scope: "Scope 1", source_page: 1, raw_snippet: lM[0].trim().slice(0, 140), confidence: null });
    }

    const empM = normText.match(/(?:workforce|personnel|permanent factory personnel|staff|headcount|employees?|workers?)\D{0,35}?(\d+[\d,]*)/i);
    if (empM) {
      employees = cleanNumber(empM[1]);
      details.push({ param_name: "employees", value: employees, unit: "Staff", scope: "Scope 3", source_page: 1, raw_snippet: empM[0].trim().slice(0, 140), confidence: null });
    }

    const fM = normText.match(/(?:executive flights?|air travel|marketing trips?|flights?|overseas travel|sales air travel)\D{0,35}?(\d+[\d,]*\.?\d*)\s*(?:passenger-kilometers?|p-km|km|kilometers?)/i);
    if (fM) {
      airTravel = cleanNumber(fM[1]);
      details.push({ param_name: "airTravel", value: airTravel, unit: "km", scope: "Scope 3", source_page: 1, raw_snippet: fM[0].trim().slice(0, 140), confidence: null });
    }

    const trkM = normText.match(/(?:freight|truck transport|container shipments?|logistics|cargo|haulage)\D{0,35}?(\d+[\d,]*\.?\d*)\s*(?:ton-kilometers?|tonne-kilometers?|t-km|ton-km)/i);
    if (trkM) {
      truckTransport = cleanNumber(trkM[1]);
      details.push({ param_name: "truckTransport", value: truckTransport, unit: "T-Km", scope: "Scope 3", source_page: 1, raw_snippet: trkM[0].trim().slice(0, 140), confidence: null });
    }

    const rawM = normText.match(/(?:raw materials?|yarn|fabric|cotton|polymers?|textile inputs?|purchased goods|steel)\D{0,35}?(\d+[\d,]*\.?\d*)\s*(?:metric tons?|tons?|tonnes?|mts?)/i);
    if (rawM) {
      rawMaterials = cleanNumber(rawM[1]);
      details.push({ param_name: "rawMaterials", value: rawMaterials, unit: "Tons", scope: "Scope 3", source_page: 1, raw_snippet: rawM[0].trim().slice(0, 140), confidence: null });
    }

  }

  const finalParams = {
    diesel,
    petrol,
    lpg,
    electricity,
    employees,
    airTravel,
    truckTransport,
    rawMaterials
  };

  return {
    filename: fileName,
    documentType: docType,
    primaryCategory: primaryCategory,
    parameters: finalParams,
    details,
    spendBdt
  };
}

/**
 * Main entry point: extracts text and calculates ESG parameters from any uploaded File object
 */
export async function extractESGFromDocument(file) {
  if (!file) {
    throw new Error("No file provided for ESG extraction");
  }
  if (typeof file.size === 'number' && file.size > MAX_CLIENT_FILE_BYTES) {
    throw new Error("Document exceeds 25 MB browser extraction safety limit");
  }

  const fileName = file.name || "uploaded_statement.pdf";
  const fileExt = fileName.split('.').pop().toLowerCase();
  let text = '';

  try {
    if (fileExt === 'pdf') {
      const buffer = await file.arrayBuffer();
      text = await extractTextFromPDF(buffer);
    } else {
      text = await file.text();
    }
  } catch (readErr) {
    throw new Error(`Could not read text from ${fileName}`);
  }

  const parsed = parseDocumentTextToEsgParams(text, fileName);

  return {
    filename: fileName,
    overall_confidence: null,
    extraction_method: "client-regex",
    review_status: "REVIEW_REQUIRED",
    extracted_at: new Date().toISOString().replace('T', ' ').substring(0, 16) + " UTC",
    summary: `Rule-based parser matched ${parsed.details.length} activity value(s) in ${fileName}. Review before use.`,
    documentType: parsed.documentType,
    primaryCategory: parsed.primaryCategory,
    parameters: parsed.parameters,
    details: parsed.details,
    spendBdt: parsed.spendBdt,
    rawText: text.slice(0, 1000)
  };
}
