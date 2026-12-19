"""After import_artwork.py: write the new templates into app/data/catalog.js and the vector files into app/data/downloads.js."""
import json, re
APP = '/home/claude/ql3/app/'
T = json.load(open('/tmp/qlimport/templates.json'))
# gallery order: by sport, then design number
lines = []
for t in T:
    art = {}
    for s, a in t['art'].items():
        art[s] = {'pdf': a['pdf'], 'variants': [{'sm': v['sm'], 'lg': v['lg'], 'colors': v['colors']} for v in a['variants']]}
    lines.append('    ' + json.dumps({'id': t['id'], 'sport': t['sport'], 'art': art}, separators=(', ', ': ')))
c = open(APP + 'data/catalog.js').read()
i = c.index('  templates: ['); j = c.index('\n  ],', i) + len('\n  ],')
c = c[:i] + """  // 11 designs per sport for each school (the 12th place in a sport's gallery is the "more in Bruce" card).
  // art[school]: pdf = the production vector (main colours); variants[0] = the main artwork (shown in the gallery and
  // on the artwork card), variants[1…] = its alternative colourways, used on garments where the main one would vanish.
  // colors = the colours printed in each, with their share of the ink (measured by build/import_artwork.py).
  templates: [
""" + ',\n'.join(lines) + '\n  ],' + c[j:]
c = re.sub(r"  assets: \{[^\n]*\},\n", "  printScale: 1.045,   // the supplied artwork sits ~4.5% smaller in its square than the artwork the print sizes were approved with\n", c)
c = c.replace('''   Artwork files for a template are found by its file key ("C1-1" etc.):
     preview (gallery, artwork view):    assets.preview      e.g. img/art/C1-1.webp
     transparent (printed on products):  assets.transparent  e.g. img/ink/C1-1.webp
''', '''   Artwork is the Bruce design team's: transparent images in img/art (main colours and alternative colourways),
   made from the supplied files by build/import_artwork.py.
''')
open(APP + 'data/catalog.js', 'w').write(c)
d = """/* Bruce Quick Look — production-ready vector downloads.
   One entry per design per school: '<template id>/<school id>': { pdf, svg, eps, ai } for the main colours.
   A supplied alternative colourway's vector goes under `colorways`, by its number as the artwork card counts them
   (the main design is 1, its alternatives 2, 3, …):
     'bb01/colfax': { pdf: 'colfax/bb01.pdf', colorways: { 2: { pdf: 'colfax/bb01-2.pdf' } } }
   Paths are relative to `base`. Only true vector files belong here (no raster images wrapped in SVG/EPS/PDF);
   a colourway with no file shows "hasn't been added yet" rather than offering anything else. */
window.BRUCE_DOWNLOADS = {
  base: 'downloads/',
  files: {
""" + ',\n'.join(f"    '{t['id']}/{s}': {{ pdf: '{a['pdf']}' }}" for t in T for s, a in t['art'].items()) + "\n  }\n};\n"
open(APP + 'data/downloads.js', 'w').write(d)
print(len(T), 'templates written')
