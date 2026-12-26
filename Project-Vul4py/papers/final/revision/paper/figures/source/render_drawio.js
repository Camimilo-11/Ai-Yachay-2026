// Renders a draw.io (mxGraph) model to a standalone SVG with mxGraph's own renderer, so the SVG matches the
// diagram that draw.io opens. usage: node render_drawio.js <model.xml> <out.svg> <mxClient.js> [mxfile to embed]
const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const [model, out, client, mxfile] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.setContent('<html><body><div id="c" style="width:1700px;height:800px"></div></body></html>');
  await page.evaluate(() => { window.mxLoadResources = false; window.mxLoadStylesheets = false; window.mxBasePath = '.'; });
  await page.addScriptTag({ content: fs.readFileSync(client, 'utf8') });
  const svg = await page.evaluate((xml) => {
    const graph = new mxGraph(document.getElementById('c'));
    const doc = mxUtils.parseXml(xml);
    new mxCodec(doc).decode(doc.documentElement, graph.getModel());
    const b = graph.getGraphBounds(), pad = 6;
    const root = document.createElementNS(mxConstants.NS_SVG, 'svg');
    root.setAttribute('xmlns', mxConstants.NS_SVG);
    root.setAttribute('width', Math.ceil(b.width + 2 * pad));
    root.setAttribute('height', Math.ceil(b.height + 2 * pad));
    root.setAttribute('viewBox', `0 0 ${Math.ceil(b.width + 2 * pad)} ${Math.ceil(b.height + 2 * pad)}`);
    const bg = document.createElementNS(mxConstants.NS_SVG, 'rect');
    bg.setAttribute('width', '100%'); bg.setAttribute('height', '100%'); bg.setAttribute('fill', '#FFFFFF');
    root.appendChild(bg);
    const g = document.createElementNS(mxConstants.NS_SVG, 'g'); root.appendChild(g);
    const canvas = new mxSvgCanvas2D(g);
    canvas.foEnabled = false;          // plain <text>, so any SVG/PDF tool renders it
    canvas.translate(-b.x + pad, -b.y + pad);
    new mxImageExport().drawState(graph.getView().getState(graph.model.root), canvas);
    return mxUtils.getXml(root);
  }, fs.readFileSync(model, 'utf8'));
  // draw.io writes embedded images as data:image/svg+xml,<base64>; standard SVG needs ';base64'
  let s = svg.replace(/data:image\/svg\+xml,(?!%)/g, 'data:image/svg+xml;base64,');
  if (mxfile) {   // embed the diagram so draw.io re-opens the SVG as an editable diagram (.drawio.svg)
    const esc = fs.readFileSync(mxfile, 'utf8').replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    s = s.replace('<svg ', `<svg content="${esc}" `);
  }
  fs.writeFileSync(out, '<?xml version="1.0" encoding="UTF-8"?>\n' + s);
  await browser.close();
})();
