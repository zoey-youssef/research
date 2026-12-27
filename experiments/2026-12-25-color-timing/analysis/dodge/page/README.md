# The block for the page of 2026-12-26-power-habit

`page.py` writes `OUT/page/dodge.json` from `OUT/measured.json`, and `OUT/page/preview.html`: that page as it is, with the block in it, to look at. It changes nothing of the page itself.

To take it over:

1. `block.html` goes in as a section, after "Which change keeps the shot strong?".
2. `block.js` goes into the page's script block, before its last line. It uses the page's own helpers and colours and changes none.
3. After `show(d)`: `fetch("dodge.json", {cache: "no-store"}).then(r => r.ok ? r.json() : Promise.reject()).then(D => dodging(d, D)).catch(() => $("dodging").remove())`, so the page stays whole without the file.
4. `dodge.json` lies beside `data.json`. It needs a new `page.py` after every mark that was measured. A run without numbers in it is left out.
