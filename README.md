# lekhanhr.online

My portfolio. Six projects stand on one table as six objects, and the red part of each object is the idea.

https://www.lekhanhr.online

It is plain HTML, CSS and one script, with no build step and no packages. Vercel serves the folder `site` as it is.

| | |
|---|---|
| `site/index.html` | all texts; change them here |
| `site/style.css`, `site/walk.js` | the look, and the walk along the table |
| `site/art/1/` | the pictures: day and night, large and small |
| `making/` | how the objects were modelled in Blender and turned into pictures |
| `vercel.json` | headers and caching, written by `making/headers.py` |

See it on your machine, with the same headers as the real site:

```sh
node making/serve.mjs
```

After changing the small script at the top of the pages, run `python3 making/headers.py`, because the security policy names it by its hash. After changing pictures, put them in a new folder `art/2` and change the number in `walk.js` and the pages, because browsers keep the old ones for a year.

To make the pictures again, with Blender 5.3:

```sh
blender -b -P making/shoot.py -- seq beads 44 840 40 26 site
blender -b -P making/shoot.py -- seq beads 44 840 40 26 dark night
python3 making/pack.py making/frames beads
```

The board "One year" is drawn from the real numbers in `making/github.json`.

Type: Zen Old Mincho and Albert Sans, both under the SIL Open Font License (`site/fonts`). The code is under the [MIT license](LICENSE).
