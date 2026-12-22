// Prints the fictional bills in inference/esg_rag/demo_fixture/bills from fixture.json.
// Run only when the fixture changes, then update CHECKSUMS: node scripts/demo/build_bills.mjs
// Chromium writes Bangla vowel signs in drawing order, so each value sits on the line of its English label.
import fs from 'node:fs';
import path from 'node:path';
import { chromium } from '@playwright/test';

const DIR = 'inference/esg_rag/demo_fixture';
const fx = JSON.parse(fs.readFileSync(path.join(DIR, 'fixture.json'), 'utf8'));
const bn = (s) => String(s).replace(/\d/g, (d) => '০১২৩৪৫৬৭৮৯'[d]);
const group = (n, indian) => Number(n).toLocaleString(indian ? 'en-IN' : 'en-US');
const lastDay = (ym) => new Date(Date.UTC(Number(ym.slice(0, 4)), Number(ym.slice(5)), 0)).getUTCDate();

function html(bill) {
  const isBn = bill.language === 'bn';
  const num = (v) => (isBn ? bn(group(v, true)) : group(v, false));
  const txt = (v) => (isBn ? bn(v) : v);
  const type = bill.kind === 'gas' ? 'natural_gas' : 'electricity';
  const series = fx.monthly.find((m) => m.facility === bill.facility && m.type === type);
  const quantity = series.values[bill.month];
  const facility = fx.facilities.find((f) => f.key === bill.facility).name;
  const [y, m] = bill.month.split('-');
  const rows = [
    ['গ্রাহক', 'Customer', `${fx.legal_entity.name}, ${facility}`],
    ['হিসাব নম্বর', 'Account No', bill.kind === 'gas' ? `DG-A-${bill.facility === 'dyeing' ? 22 : 11}` : series.meter_ref],
    ['বিল নম্বর', 'Bill No', bill.number],
    ['বিলের সময় শুরু', 'Period From', txt(`01-${m}-${y}`)],
    ['বিলের সময় শেষ', 'Period To', txt(`${lastDay(bill.month)}-${m}-${y}`)],
    ...(bill.kind === 'gas'
      ? [['মিটার নম্বর', 'Meter No', series.meter_ref], ['মাপা গ্যাস', 'Measured Volume', `${num(quantity)} m3`],
        ['সংশোধন গুণক', 'Correction Factor', txt('1.000')], ['বিলযোগ্য গ্যাস', 'Corrected Volume', `${num(quantity)} m3`]]
      : [['মোট বিদ্যুৎ ব্যবহার', 'Total Energy', `${num(quantity)} kWh`]]),
    ['প্রদেয় টাকা', 'Amount Payable', `${num(bill.amount)} BDT`],
  ];
  const issuer = bill.kind === 'gas' ? ['প্রদর্শনী গ্যাস কোম্পানি', 'DEMONSTRATION GAS CO'] : ['প্রদর্শনী বিদ্যুৎ কোম্পানি', 'DEMONSTRATION GRID CO'];
  return `<!doctype html><html lang="${bill.language}"><meta charset="utf-8"><style>
    @page{size:A4;margin:0} body{margin:0;padding:56px;font:14px/1.45 'Noto Sans Bengali','Bangla Sangam MN',Arial,sans-serif;color:#16201b;position:relative;min-height:1010px}
    header{border-bottom:3px solid #16201b;padding-bottom:14px;margin-bottom:26px} h1{font-size:24px;margin:0} .en{font-size:13px}
    .notice{border:2px solid #a33;color:#8a1f1f;padding:10px 14px;margin:0 0 26px;font-weight:700}
    dl{margin:0} dl div{display:flex;justify-content:space-between;align-items:last baseline;padding:8px 0;border-bottom:1px solid #cfd6d1} dt,dd{margin:0} dd{font-weight:700;font-size:13px}
    .lb{display:block;font-size:14px} .le{display:block;font-size:12px;color:#4b574f}
    .mark{margin-top:26px;font-size:68px;line-height:1.3;font-weight:800;color:rgba(163,51,51,.28);white-space:nowrap}
    footer{margin-top:22px;font-size:12px;color:#4b574f}</style>
    <header>${isBn ? `<h1>${issuer[0]}</h1><div class="en">${issuer[1]}</div>` : `<h1>${issuer[1]}</h1>`}</header>
    <div class="notice">${isBn ? '<div>শুধু প্রদর্শনীর জন্য। এটি কোনো আসল বিল নয়।</div>' : ''}<div>FOR DEMONSTRATION ONLY. NOT A REAL BILL.</div></div>
    <dl>${rows.map(([b, e, v]) => `<div><dt>${isBn ? `<span class="lb">${b}</span>` : ''}<span class="le">${e}</span></dt><dd>${v}</dd></div>`).join('')}</dl>
    <footer>Fictional document, dataset ${fx.dataset} ${fx.version}. No utility issued it.</footer>
    <div class="mark">${isBn ? 'প্রদর্শনী কপি' : 'DEMONSTRATION'}</div></html>`;
}

const browser = await chromium.launch();
const page = await browser.newPage();
for (const bill of fx.bills) {
  await page.setContent(html(bill), { waitUntil: 'load' });
  await page.pdf({ path: path.join(DIR, 'bills', bill.file), format: 'A4', printBackground: true });
}
await browser.close();
