<div align="center">

# ASCII Lily Bloom

A lily bouquet that grows, blooms and sways in braille dot art<br>
An animated browser app made with JavaScript and Canvas

<br>

![JavaScript](https://img.shields.io/badge/JavaScript-Canvas-4084FF?style=for-the-badge&logo=javascript&logoColor=white)
[![by @lumeirene](https://img.shields.io/badge/by-%40lumeirene-E091B5?style=for-the-badge&labelColor=000000)](https://github.com/lumeirene)

<br>

<!-- preview -->

<sub>𖦹 made by <a href="https://github.com/lumeirene"><b>@lumeirene</b></a> 𖦹</sub>

</div>

<br>

## 🫧 What you'll see

1. A blue butterfly flies in and lands on a single bud
2. Dot-art swirls curl out from that spot, with a small burst of sparks
3. Stems, leaves and buds grow up from the bottom of the window
4. The lilies turn toward you and open into six-petal stars
5. The butterfly circles the bouquet and flies away
6. The bouquet sways in the wind, fades out, and grows again

Every shape is made of braille dots (2 × 4 dots per text cell) in white, blue, orange and green on black<br>
You don't need a special font

<br>

## 🫧 Run in a browser

Open `index.html` in a browser, or deploy this repository to Vercel as a static site. No build command or output directory is required; the site entry point is in the repository root.

For Vercel, import the GitHub repository and use the **Other** framework preset. Leave the build command empty and set the output directory to `.` if Vercel asks for one.

<br>

## 🫧 Controls

| Key | What it does |
|:---:|---|
| `Space` | Grow a new bouquet |
| `+` / `-` | Zoom in / out |
| `F` or `F11` | Fullscreen on / off |
| `S` | Save a screenshot (PNG) |
| `T` | Save the frame as braille text |
| `Esc` | Exit fullscreen |

Saved screenshots and braille text are downloaded by your browser.

<br>

## 🫧 Make it yours

Open `app.js` and look near the top of the file<br>
The bouquet, colors, and animation timing are configured there<br>
Good ones to try first:

| Setting | What it changes |
|---|---|
| `COLORS` | The flower, stem, and butterfly colors |
| `BOUQUET` | Where each flower sits and which way it faces |
| `STEM_GROW_TIME` / `BLOOM_TIME` | How fast the lilies grow and open |
| `HOLD_TIME` | How long the full bouquet stays on screen |

The canvas scales to the browser window and caps its render resolution to keep animation smooth.

<br>

## 🫧 Credits

<div align="center">

Made by **[@lumeirene](https://github.com/lumeirene)**

Using this in a video or project? Please credit @lumeirene, I'd love to see it! 

<sub>Released under the MIT License</sub>

</div>
