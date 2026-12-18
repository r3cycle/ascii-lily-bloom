<div align="center">

# ASCII Lily Bloom

A lily bouquet that grows, blooms and sways in braille dot art<br>
Written in Python with pygame

<br>

![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-4084FF?style=for-the-badge&logo=python&logoColor=white)
![pygame](https://img.shields.io/badge/pygame-2.1%2B-4EB65C?style=for-the-badge)
![numpy](https://img.shields.io/badge/numpy-1.21%2B-FF8C1E?style=for-the-badge)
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

## 🫧 Quick start

You need **Python 3.9 or newer**<br>
On Windows, tick **Add Python to PATH** when you install it

```bash
git clone https://github.com/lumeirene/ascii-lily-bloom.git
cd ascii-lily-bloom
pip install -r requirements.txt
python lily_bloom.py
```

On macOS or Linux, type `python3` instead of `python`

To start with another window size:

```bash
python lily_bloom.py --size 800x500
```

**Using VS Code?** Install the Python extension, open the folder and press **F5**

<br>

## 🫧 Controls

| Key | What it does |
|:---:|---|
| `Space` | Grow a new bouquet |
| `+` / `-` | Make the window bigger / smaller |
| `F` or `F11` | Fullscreen on / off |
| `S` | Save a screenshot (PNG) |
| `T` | Save the frame as braille text you can paste anywhere |
| `Esc` / `Q` | Quit |

You can also drag the window edge and the bouquet resizes to fit<br>
Saved files go into a `screenshots/` folder

<br>

## 🫧 Make it yours

Open `lily_bloom.py` and look at the top of the file<br>
Each setting there has a short comment<br>
Good ones to try first:

| Setting | What it changes |
|---|---|
| `PALETTE` | All the colors |
| `LILY_COLORS` | How many lilies are white and how many are blue |
| `BOUQUET` | Where each flower sits and which way it faces |
| `WIND_STRENGTH` | How hard the wind blows |
| `GROW_TIME` / `BLOOM_TIME` | How fast the lilies grow and open |
| `INTRO` | Butterfly intro on or off |
| `SPARKLES` | Number of floating specks in the background |

**Running slow?** Make the window smaller, set `GLOW = False`, or lower `MAX_RENDER_PIXELS`

<br>

## 🫧 Credits

<div align="center">

Made by **[@lumeirene](https://github.com/lumeirene)**

Using this in a video or project? Please credit @lumeirene, I'd love to see it! 

<sub>Released under the MIT License</sub>

</div>
