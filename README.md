# Bruce Quick Look

An interactive test drive of Bruce for prospective customers, in three screens:

1. **Choose a sample team:** three sample schools, with "Just a sample." beneath, noting that the full version of Bruce includes every high school in America.
2. **Choose a design:** that school's artwork gallery. The toolbar holds Sample Teams (back), the mascot (also back)
   and the sport filters. The last card says there are hundreds more designs and 80+ sports and activities.
3. **See it on products:** three equal cards.
   - **Artwork:** the design by itself, with its colour options shown as small copies of the design.
     Download Vector Artwork sits beneath it.
   - **T-shirt** and **Sweatshirt:** the design printed on each, with each garment's colour chosen independently. Both are built from the supplied layered Photoshop TIFFs by `build/garments.py` (shape, Linear Burn shadows, Screen highlights).
     Download Image saves exactly what the card shows as a transparent PNG.
   - Beneath the cards: "Apparel, headwear, drinkware, bags and more.", with Try Bruce Free at the top.

Back buttons and the browser's Back button always go one screen back. Returning from products keeps the
school, sport and gallery scroll position.

## Running it

`app/` is the complete site; copy that folder to any web host. To try it locally:

```
cd app && python3 -m http.server 8000
```


## Where things live

| What | File |
|---|---|
| Schools, sports, templates, products, garment colours, print placement, call-to-action | `app/data/catalog.js` |
| Which colourway prints on which garment colour (Bruce Builder's colour tests) | `app/colorways.js` |
| Production-ready vector files | `app/data/downloads.js` (files in `app/downloads/`) |
| What was imported from the supplied files, and from where | `ARTWORK-IMPORT.csv` |
| Artwork images (main and colourways, one 1000 px image each; an artifact holds at most 512 files) | `app/img/art/` |
| Blank garment layers | `app/img/products/` |
| Layout and screens | `app/index.html` |

## Artwork

All artwork is the Bruce design team's, supplied as FileQuickLook.zip: one vector PDF per design, plus transparent
PNGs of it in its main colours and in alternative colourways. `build/import_artwork.py` imports it:

- matches every PNG to its PDF by shape;
- takes the PNG whose colours match the PDF as the main one, and treats the others as alternatives;
- groups designs by school and sport (11 per sport);
- writes the images to `app/img/art` and the PDFs to `app/downloads`.

`ARTWORK-IMPORT.csv` lists what went where. Four designs had been exported twice; one copy of each is used.
Colfax had a 12th baseball design (the home-plate burst, `white-20261218-122027`) that the other schools don't
have, so it is left out.

- **Gallery and artwork card:** each design in its main colours. The 12th place in each sport is the "more in
  Bruce" card.
- **Colourways:** the artwork card offers the main design and each supplied alternative. Each thumbnail sits
  on the garment colour it is used for.
- **Garments:** `colorways.js` picks, for each garment colour, the supplied colourway that stays visible. It
  uses Bruce Builder's own tests, so nothing is recoloured:
  - colours are "the same" when their RGB distance is under 70;
  - a main design colour needs contrast 2.4 on dark garments.
- **Print size:** the supplied artwork sits about 4.5% smaller in its square than the earlier artwork the print
  sizes were approved with. `printScale` in `catalog.js` keeps the printed size where it was approved.

**Review sheet:** serve the project folder and open `build/colorway_review.html?school=colfax`. It shows every
design's colourways and the one used on each garment colour.

## Vector downloads

The 99 main-colour PDFs are listed in `downloads.js`. All are pure vector; none embeds a raster image. The
artwork card downloads the PDF for the main colours. Alternative colourways don't have vector files yet, so
they show "Prototype: the vector file for this colorway hasn't been added yet." To add them:

```
'bb01/colfax': { pdf: 'colfax/bb01.pdf', colorways: { 2: { pdf: 'colfax/bb01-2.pdf' } } }
```

## Products

Each product is a blank garment stored as two grayscale layers with its shape in alpha:

- **shade** is multiplied over the garment colour;
- **light** is screened on top.

`print` in `catalog.js` places the artwork card on the garment. The current layers are rebuilt from the
commercial's flat-lay photo (`build/products.py`, then `build/smoothprint.py`). To use new photography:

1. Make the two layers the same way.
2. Set `size` and `print` in `catalog.js`.

## Links

```
?sport=baseball                                    sample teams; the visitor lands in baseball after picking a school
?school=colfax&sport=baseball                      Colfax's baseball designs
?school=colfax&design=bs01                         a design on products
?school=moscow&design=bb03&tee=black&sweatshirt=team&art=2
```

- `tee` and `sweatshirt`: `white`, `heather`, `black`, `team` or `team2` (older links with `hoodie` still work).
- `bg`: `heather` or `black` shows the artwork on that colour.
- `art`: the colourway shown on the artwork card (1 is the main design; 2, 3, … are the alternatives).

When the visitor changes colours, the page address updates, so it can be copied as a link.

## Build scripts (`build/`)

These prepared assets; the site doesn't need them.

- `products.py` and `smoothprint.py`: build the garment layers.
- `import_artwork.py` then `write_catalog.py`: import a new artwork delivery into the site.
- `colorway_review.html`: the colourway review sheet.
- `qa5.py`: the end-to-end test.

## Downloads inside Claude

Claude shows the page in a sandbox that blocks ordinary downloads, so the page declares Claude's `downloads`
capability and saves files through it (the viewer confirms each save). Opened on its own, the page downloads normally.
