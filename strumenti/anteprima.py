#!/usr/bin/env python3
"""Crea la cartella anteprima/ partendo dall'app attuale, per far provare una modifica senza toccare l'app vera.

L'anteprima usa una copia dei dati (chiavi flowa-prova:*), non sincronizza, non registra il service worker
e, se non trova i dati veri (es. Safari su iPhone), usa dati di esempio inventati.

Uso:  python3 strumenti/anteprima.py "Cosa c'è da provare" [cartella-di-uscita]
"""
import pathlib, re, shutil, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
what = sys.argv[1] if len(sys.argv) > 1 else 'una novità'
out = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / 'anteprima'

if out.exists():
    shutil.rmtree(out)
out.mkdir(parents=True)
shutil.copytree(ROOT / 'assets', out / 'assets')
for f in ('version.json',):
    shutil.copy(ROOT / f, out / f)

PREVIEW_JS = """// ANTEPRIMA: lavora su una copia dei dati, non sincronizza e non tocca l'app vera.
const DATA_KEY = 'flowa-prova:data';
const SYNC_KEY = 'flowa-prova:sync';
const UI_KEY = 'flowa-prova:ui';
let PREVIEW_SOURCE = 'copia';
try {
  if (!localStorage.getItem(DATA_KEY)) {
    if (localStorage.getItem('flowa:data')) localStorage.setItem(DATA_KEY, localStorage.getItem('flowa:data'));
    else { PREVIEW_SOURCE = 'esempio'; localStorage.setItem('flowa-prova:source', 'esempio'); }
  } else if (localStorage.getItem('flowa-prova:source') === 'esempio') PREVIEW_SOURCE = 'esempio';
} catch (e) {}
// Dati di esempio (inventati) per provare l'anteprima dove non ci sono i dati veri, es. Safari su iPhone.
function demoData() {
  const R = [['Aldi', 'spesa', 4, 30, 'carta'], ['Mercadona', 'spesa', 6, 35, 'contanti'], ['Voi', 'trasporti', 0.9, 1.7, 'carta'], ['Condis', 'spesa', 1, 8, 'carta'], ['Bar Pepe', 'uscite', 2, 9, 'contanti'], ['Glovo', 'uscite', 12, 25, 'carta'], ['Bazar', 'casa', 2, 20, 'carta'], ['Cinema', 'svago', 7, 12, 'carta']];
  let seed = 7; const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const tx = []; const t = today();
  for (let i = 0; i < 70; i++) {
    const [m, c, a, b, meth] = R[Math.floor(Math.pow(rnd(), 1.6) * R.length)];
    const d = addDays(t, -Math.floor(rnd() * 60) - 1);
    tx.push({ id: 'demo' + i, type: 'expense', amount: round2(a + rnd() * (b - a)), date: d, category: c, merchant: m, note: null, method: meth, createdAt: d + 'T12:00:00Z', updatedAt: d + 'T12:00:00Z' });
  }
  tx.push({ id: 'demo-in', type: 'income', amount: 1200, date: addDays(t, -20), category: 'stipendio', merchant: 'Lavoro', note: 'Stipendio', method: 'bonifico', updatedAt: nowIso() });
  return { ...emptyData(), transactions: tx };
}
"""

def sub(text, old, new, label):
    if text.count(old) != 1:
        sys.exit(f'Non trovo il punto da modificare: {label}')
    return text.replace(old, new)

js = (ROOT / 'assets/js/app.js').read_text()
js = sub(js, "const DATA_KEY = 'flowa:data';\nconst SYNC_KEY = 'flowa:sync';\nconst UI_KEY = 'flowa:ui';\n", PREVIEW_JS, 'chiavi')
js = sub(js, "  data: store.get(DATA_KEY, null) || emptyData(),\n  sync: store.get(SYNC_KEY, {}),",
         "  data: store.get(DATA_KEY, null) || (PREVIEW_SOURCE === 'esempio' ? demoData() : emptyData()),\n  sync: {},", 'stato')
js = sub(js, "if ('serviceWorker' in navigator && location.protocol === 'https:') navigator.serviceWorker.register('sw.js').catch(() => {});",
         "// (anteprima: niente service worker)", 'service worker')
js = sub(js, "if (!location.hash) history.replaceState(null, '', '#/home');",
         "if (!location.hash) history.replaceState(null, '', '#/home');\n"
         "if (PREVIEW_SOURCE === 'esempio') { const pb = document.querySelector('.previewbar'); if (pb) pb.innerHTML += ' <b>Dati di esempio</b> inventati.'; }", 'avvio')
(out / 'assets/js/app.js').write_text(js)

html = (ROOT / 'index.html').read_text()
html = sub(html, '<title>Flowa</title>', '<title>Flowa · anteprima</title>', 'titolo')
html = re.sub(r'\s*<link rel="manifest"[^>]*>', '', html)
html = sub(html, '    <main class="main">',
           f'    <main class="main">\n      <div class="previewbar">👀 <b>Anteprima</b>: {what}. Lavora su una <b>copia</b> dei dati: qui niente viene salvato nella tua app.</div>', 'barra')
(out / 'index.html').write_text(html)
print(f'Anteprima creata in {out}')
