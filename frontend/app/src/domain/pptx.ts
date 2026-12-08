// PowerPoint fra de valgte plancher. Dannes i browseren (pptxgenjs, indlejret i den selvstændige fil): intet sendes
// ud af maskinen. 16:9, Samba-farver, enkel opsætning; bankens egen skabelon kan lægges ind senere [LSB leverer].

import type { Slide } from './slides'

const C = { text: '1F1F1F', body: '4A4A4A', muted: '6F6F6F', teal: '39645D', panel: 'E2E8E7', band: 'C6D1CF', track: 'EEF1F0', line: 'DFE4E3' }
const FONT = 'Lato'

export async function slidesToPptx(slides: Slide[], fileName: string, write = true): Promise<Blob | void> {
  const { default: PptxGenJS } = await import('pptxgenjs')
  const pptx = new PptxGenJS()
  pptx.layout = 'LAYOUT_16x9'   // 10 × 5,625 tommer
  // pptxgenjs escaper ikke metadata (docProps): et '&' her gør filen ugyldig i PowerPoint/LibreOffice
  const safe = (x: string) => x.replace(/&/g, 'og').replace(/[<>"']/g, '')
  pptx.company = safe('Lån & Spar (prototype)')
  pptx.title = safe(fileName.replace(/\.pptx$/, ''))
  for (const s of slides) {
    const p = pptx.addSlide()
    p.background = { color: 'FFFFFF' }
    p.addText(s.kicker.toUpperCase(), { x: 0.6, y: 0.4, w: 8.8, h: 0.3, fontFace: FONT, fontSize: 11, bold: true, color: C.teal, charSpacing: 1 })
    p.addText(s.title, { x: 0.6, y: 0.7, w: 8.8, h: 0.7, fontFace: FONT, fontSize: s.kind === 'cover' ? 32 : 26, bold: true, color: C.text })
    let y = 1.6
    if (s.kind === 'cover') {
      if (s.lead) p.addText(s.lead, { x: 0.6, y: 1.6, w: 8.8, h: 0.5, fontFace: FONT, fontSize: 18, color: C.body })
      if (s.note) p.addText(s.note, { x: 0.6, y: 2.1, w: 8.8, h: 0.4, fontFace: FONT, fontSize: 14, color: C.muted })
    } else if (s.kind === 'request') {
      p.addText(s.lead ?? '', { x: 0.6, y: 1.7, w: 8.8, h: 1.6, fontFace: FONT, fontSize: 22, italic: true, color: C.text, valign: 'top' })
    } else if (s.tiles) {
      const w = 2.8, gap = 0.2
      s.tiles.forEach((t, i) => {
        const x = 0.6 + (i % 3) * (w + gap), yy = 1.7 + Math.floor(i / 3) * 1.2
        p.addShape('rect', { x, y: yy, w, h: 1.0, fill: { color: C.panel }, line: { color: C.panel } })
        p.addText(t.label, { x: x + 0.15, y: yy + 0.08, w: w - 0.3, h: 0.3, fontFace: FONT, fontSize: 11, color: C.body })
        p.addText(t.value, { x: x + 0.15, y: yy + 0.4, w: w - 0.3, h: 0.5, fontFace: FONT, fontSize: 20, bold: true, color: C.text })
      })
    } else if (s.bullets) {
      const colW = s.bullets.length > 1 ? 4.2 : 8.8
      s.bullets.forEach((g, i) => {
        const x = 0.6 + i * (colW + 0.4)
        if (g.head) p.addText(g.head, { x, y: 1.6, w: colW, h: 0.4, fontFace: FONT, fontSize: 14, bold: true, color: C.teal })
        const numbered = s.kind === 'agenda' || s.kind === 'recommend'
        p.addText(g.items.map((t) => ({ text: t, options: { bullet: numbered ? { type: 'number' as const } : true, breakLine: true } })), { x, y: g.head ? 2.05 : 1.6, w: colW, h: g.head ? 2.6 : 3.3, fontFace: FONT, fontSize: numbered ? 17 : 13, color: C.body, valign: 'top', paraSpaceAfter: 4 })
      })
    } else {
      if (s.big) {
        p.addText(s.big, { x: 0.6, y: 1.5, w: 4.4, h: 0.9, fontFace: FONT, fontSize: 44, bold: true, color: C.text })
        if (s.lead) p.addText(s.lead, { x: 0.6, y: 2.4, w: 4.4, h: 0.6, fontFace: FONT, fontSize: 14, color: C.body, valign: 'top' })
        if (s.note) p.addText(s.note, { x: 5.3, y: 1.6, w: 4.1, h: 1.2, fontFace: FONT, fontSize: 14, color: C.body, valign: 'top' })
        y = 3.1
      } else if (s.lead) {
        p.addText(s.lead, { x: 0.6, y: 1.6, w: 8.8, h: 0.8, fontFace: FONT, fontSize: 16, color: C.body, valign: 'top' })
        if (s.note) p.addText(s.note, { x: 0.6, y: 2.4, w: 8.8, h: 0.6, fontFace: FONT, fontSize: 14, color: C.muted, valign: 'top' })
        y = 3.1
      }
      if (s.scale) {
        const X = 0.6, W = 8.8, sy = y
        p.addShape('rect', { x: X, y: sy, w: W, h: 0.18, fill: { color: C.track }, line: { color: C.track } })
        p.addShape('rect', { x: X + W * s.scale.low / 100, y: sy, w: W * (s.scale.high - s.scale.low) / 100, h: 0.18, fill: { color: C.band }, line: { color: C.band } })
        p.addShape('rect', { x: X + W * Math.min(100, s.scale.actual) / 100 - 0.03, y: sy - 0.1, w: 0.06, h: 0.38, fill: { color: C.teal }, line: { color: C.teal } })
        p.addText('0 %', { x: X, y: sy + 0.25, w: 1, h: 0.25, fontFace: FONT, fontSize: 10, color: C.muted })
        p.addText(s.scale.label, { x: X + W * s.scale.low / 100, y: sy + 0.25, w: 2.5, h: 0.25, fontFace: FONT, fontSize: 10, color: C.muted })
        p.addText('100 %', { x: X + W - 1, y: sy + 0.25, w: 1, h: 0.25, fontFace: FONT, fontSize: 10, color: C.muted, align: 'right' })
        y = sy + 0.65
      }
      if (s.question) {
        p.addShape('rect', { x: 0.6, y: Math.max(y, 3.6), w: 8.8, h: 0.7, fill: { color: C.track }, line: { color: C.track } })
        p.addText(`Til drøftelse: ${s.question}`, { x: 0.75, y: Math.max(y, 3.6), w: 8.5, h: 0.7, fontFace: FONT, fontSize: 13, color: C.text, valign: 'middle' })
      }
    }
    p.addShape('line', { x: 0.6, y: 5.05, w: 8.8, h: 0, line: { color: C.line, width: 0.75 } })
    p.addText(s.footer, { x: 0.6, y: 5.1, w: 8.8, h: 0.3, fontFace: FONT, fontSize: 9, color: C.muted })
  }
  if (write) { await pptx.writeFile({ fileName }); return }
  return (await pptx.write({ outputType: 'blob' })) as Blob
}
