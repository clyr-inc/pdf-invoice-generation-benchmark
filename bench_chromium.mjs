import fs from 'node:fs';
import path from 'node:path';
import { performance } from 'node:perf_hooks';
import puppeteer from 'puppeteer-core';

const mode = process.argv[2] || 'warm'; // cold1 | warm10 | batch50 | multipage
const data = JSON.parse(fs.readFileSync('/work/data/invoices.json', 'utf8'));
fs.mkdirSync('/work/out/chromium', { recursive: true });

const yen = (n) => `¥${n.toLocaleString('ja-JP')}`;
const esc = (s) =>
  String(s)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');

function buildHtml(inv) {
  const rows = inv.items
    .map(
      (it) => `
      <tr>
        <td class="num">${it.no}</td>
        <td>${esc(it.name)}</td>
        <td class="num">${it.qty} ${esc(it.unit)}</td>
        <td class="num">${yen(it.unit_price)}</td>
        <td class="num">${it.tax_rate}%</td>
        <td class="num">${yen(it.amount)}</td>
      </tr>`
    )
    .join('\n');

  return `<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<style>
  @page {
    size: A4 portrait;
    margin: 15mm 14mm 18mm 14mm;
  }
  * { box-sizing: border-box; }
  body {
    font-family: "Noto Sans CJK JP", sans-serif;
    font-size: 9.2pt;
    line-height: 1.45;
    color: #1f2937;
    margin: 0;
  }
  .header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    border-bottom: 2px solid #1e3a5f;
    padding-bottom: 8px;
    margin-bottom: 14px;
  }
  h1 {
    font-size: 20pt;
    letter-spacing: 0.2em;
    margin: 0;
    color: #1e3a5f;
  }
  .meta {
    text-align: right;
    font-size: 8.5pt;
    color: #4b5563;
  }
  .parties {
    display: flex;
    justify-content: space-between;
    gap: 16px;
    margin-bottom: 14px;
  }
  .client { width: 54%; }
  .client-name {
    font-size: 12pt;
    font-weight: 700;
    border-bottom: 1px solid #374151;
    padding-bottom: 4px;
    margin-bottom: 6px;
  }
  .issuer {
    width: 42%;
    font-size: 8.5pt;
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    padding: 8px 10px;
  }
  .total-box {
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: #f1f5f9;
    border-left: 4px solid #1e3a5f;
    padding: 8px 12px;
    margin-bottom: 12px;
  }
  .total-amount {
    font-size: 15pt;
    font-weight: 700;
    color: #1e3a5f;
  }
  table {
    width: 100%;
    border-collapse: collapse;
    margin-bottom: 12px;
  }
  thead { display: table-header-group; }
  tr { break-inside: avoid; }
  th {
    background: #1e3a5f;
    color: #fff;
    font-weight: 700;
    font-size: 8.5pt;
    padding: 5px 6px;
    text-align: left;
    border: 1px solid #1e3a5f;
  }
  td {
    padding: 4.5px 6px;
    border: 1px solid #cbd5e1;
    font-size: 8.6pt;
  }
  td.num, th.num {
    text-align: right;
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }
  .summary-wrap {
    display: flex;
    justify-content: flex-end;
    margin-bottom: 10px;
    break-inside: avoid;
  }
  .summary {
    width: 52%;
    margin-bottom: 0;
  }
  .summary td { padding: 4px 8px; }
  .notes {
    border: 1px solid #cbd5e1;
    padding: 8px 10px;
    font-size: 8.2pt;
    color: #475569;
    break-inside: avoid;
  }
</style>
</head>
<body>
  <div class="header">
    <h1>請求書</h1>
    <div class="meta">
      <div>請求書番号: ${esc(inv.invoice_no)}</div>
      <div>発行日: ${esc(inv.issue_date)}</div>
      <div>お支払期限: ${esc(inv.due_date)}</div>
    </div>
  </div>
  <div class="parties">
    <div class="client">
      <div class="client-name">${esc(inv.client_name)}</div>
      <div>${esc(inv.client_zip)} ${esc(inv.client_addr)}</div>
      <div style="margin-top:6px;">件名: ${esc(inv.subject)}</div>
    </div>
    <div class="issuer">
      <div style="font-weight:700;margin-bottom:3px;">${esc(inv.issuer_name)}</div>
      <div>登録番号: ${esc(inv.issuer_reg)}</div>
      <div>${esc(inv.issuer_addr)}</div>
    </div>
  </div>
  <div class="total-box">
    <div>ご請求金額（税込）</div>
    <div class="total-amount">${yen(inv.total)}</div>
  </div>
  <table>
    <thead>
      <tr>
        <th class="num" style="width:7%;">No</th>
        <th style="width:45%;">品目・作業内容</th>
        <th class="num" style="width:12%;">数量</th>
        <th class="num" style="width:14%;">単価</th>
        <th class="num" style="width:8%;">税率</th>
        <th class="num" style="width:14%;">金額</th>
      </tr>
    </thead>
    <tbody>
      ${rows}
    </tbody>
  </table>
  <div class="summary-wrap">
    <table class="summary">
      <tr><td>10%対象小計</td><td class="num">${yen(inv.sub_10)}</td></tr>
      <tr><td>消費税（10%）</td><td class="num">${yen(inv.tax_10)}</td></tr>
      <tr><td>8%対象小計</td><td class="num">${yen(inv.sub_8)}</td></tr>
      <tr><td>消費税（8%）</td><td class="num">${yen(inv.tax_8)}</td></tr>
      <tr><td><strong>合計（税込）</strong></td><td class="num"><strong>${yen(inv.total)}</strong></td></tr>
    </table>
  </div>
  <div class="notes">
    <strong>備考:</strong> ${esc(inv.notes)}
  </div>
</body>
</html>`;
}

function readPeakMemoryMB() {
  try {
    const v = fs.readFileSync('/sys/fs/cgroup/memory.peak', 'utf8').trim();
    return Number(v) / (1024 * 1024);
  } catch {
    return null;
  }
}

async function launchBrowser() {
  return puppeteer.launch({
    executablePath: process.env.CHROMIUM_PATH || '/usr/bin/chromium',
    headless: true,
    args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage'],
  });
}

async function renderOne(browser, inv, outFile) {
  const page = await browser.newPage();
  try {
    await page.setContent(buildHtml(inv), { waitUntil: 'load' });
    await page.pdf({
      path: outFile,
      format: 'A4',
      printBackground: true,
      displayHeaderFooter: true,
      headerTemplate: '<span></span>',
      footerTemplate: '<div style="width:100%;font-size:8px;text-align:right;padding-right:14mm;color:#555;"><span class="pageNumber"></span> / <span class="totalPages"></span></div>',
      margin: { top: '15mm', right: '14mm', bottom: '18mm', left: '14mm' },
    });
  } finally {
    await page.close();
  }
}

const t0 = performance.now();

if (mode === 'cold1') {
  const browser = await launchBrowser();
  const out = '/work/out/chromium/cold1.pdf';
  await renderOne(browser, data.standard[0], out);
  await browser.close();
  const elapsed = performance.now() - t0;
  const sizeKB = fs.statSync(out).size / 1024;
  console.log(JSON.stringify({ engine: 'chromium', mode, elapsed_ms: +elapsed.toFixed(1), size_kb: +sizeKB.toFixed(1), peak_mem_mb: +readPeakMemoryMB().toFixed(1) }));
} else if (mode === 'warm10') {
  const browser = await launchBrowser();
  await renderOne(browser, data.standard[0], '/work/out/chromium/warmup.pdf');
  const times = [];
  for (let i = 0; i < 10; i++) {
    const s = performance.now();
    await renderOne(browser, data.standard[i], `/work/out/chromium/warm_${i}.pdf`);
    times.push(performance.now() - s);
  }
  await browser.close();
  times.sort((a, b) => a - b);
  const median = times[Math.floor(times.length / 2)];
  const p95 = times[Math.min(times.length - 1, Math.ceil(times.length * 0.95) - 1)];
  const sizeKB = fs.statSync('/work/out/chromium/warm_0.pdf').size / 1024;
  console.log(JSON.stringify({ engine: 'chromium', mode, median_ms: +median.toFixed(1), p95_ms: +p95.toFixed(1), min_ms: +times[0].toFixed(1), max_ms: +times[times.length - 1].toFixed(1), size_kb: +sizeKB.toFixed(1), peak_mem_mb: +readPeakMemoryMB().toFixed(1) }));
} else if (mode === 'batch50') {
  const browser = await launchBrowser();
  const s = performance.now();
  for (let i = 0; i < 50; i++) {
    await renderOne(browser, data.standard[i], `/work/out/chromium/batch_${i}.pdf`);
  }
  const elapsed = performance.now() - s;
  await browser.close();
  console.log(JSON.stringify({ engine: 'chromium', mode, total_ms: +elapsed.toFixed(1), per_doc_ms: +(elapsed / 50).toFixed(1), peak_mem_mb: +readPeakMemoryMB().toFixed(1) }));
} else if (mode === 'multipage') {
  const browser = await launchBrowser();
  const out = '/work/out/chromium/multipage.pdf';
  const s = performance.now();
  await renderOne(browser, data.multipage, out);
  const elapsed = performance.now() - s;
  await browser.close();
  const sizeKB = fs.statSync(out).size / 1024;
  console.log(JSON.stringify({ engine: 'chromium', mode, elapsed_ms: +elapsed.toFixed(1), size_kb: +sizeKB.toFixed(1), peak_mem_mb: +readPeakMemoryMB().toFixed(1) }));
} else if (mode === 'concurrent5') {
  const browser = await launchBrowser();
  await renderOne(browser, data.standard[0], '/work/out/chromium/warmup_c.pdf');
  const s = performance.now();
  await Promise.all(
    data.standard.slice(0, 5).map((inv, i) => renderOne(browser, inv, `/work/out/chromium/conc_${i}.pdf`))
  );
  const elapsed = performance.now() - s;
  await browser.close();
  console.log(JSON.stringify({ engine: 'chromium', mode, total_ms: +elapsed.toFixed(1), peak_mem_mb: +readPeakMemoryMB().toFixed(1) }));
}
