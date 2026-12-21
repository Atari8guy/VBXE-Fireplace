# VBXE Fireplace

A virtual fireplace for the Atari 8-bit with a VBXE, in the spirit of
VBXE Fish Tank and VBXE Ant Farm. Logs burn in a brick fireplace, sparks
rise, snow falls past the window, and POKEY plays eight Christmas tunes
over a crackling fire.

Game design: Atari8guy. AI-coded by Claude Opus 5.5.

## Requirements

- Atari XL/XE with 64K
- VBXE with the FX core
- NTSC or PAL (detected automatically)
- Runs from SpartaDOS X, MyDOS or a FujiNet .xex launcher

## Running

Load `FIREPLAC.XEX`. Press **Esc** to return to DOS.

## Keys

| Key | Action |
|---|---|
| SELECT | Open or close the settings page |
| 1 / 2 / 3 | Small, medium or roaring fire |
| M | Music on/off |
| N | Next tune |
| C | Crackle on/off |
| Esc | Exit (closes the settings page if it is open) |

## Settings page

Press **SELECT**. Move with the arrow keys (- = + \*, with or without
Ctrl) or the joystick. Change a setting with Left/Right, Return, Space
or the fire button.

- Fire size: Small, Medium, Roaring
- Music: Off, In order, Shuffle
- Crackle: On/Off
- Snow: On/Off
- Stockings: On/Off
- Garland: On/Off
- Candles: On/Off
- Save settings

Settings are saved only when you choose **Save settings**. They are
written to `FIREPLAC.CFG` on the current drive and loaded at startup.
Without DOS, the defaults are used and saving shows "Failed".

## The tunes

All are traditional or from the 18th and 19th centuries, and in the
public domain.

1. Jingle Bells (James Pierpont, 1857)
2. Deck the Halls (Welsh traditional)
3. We Wish You a Merry Christmas (English traditional)
4. O Christmas Tree (German traditional)
5. Joy to the World (Isaac Watts, 1719; Lowell Mason, 1839)
6. Silent Night (Franz Gruber, 1818)
7. Away in a Manger ("Mueller", James R. Murray, 1887)
8. Good King Wenceslas (Piae Cantiones, 1582; J. M. Neale, 1853)

## How it works

- 336x240 VBXE overlay, 256 colours. ANTIC is off while the fireplace is
  showing, to leave more CPU time for the fire.
- The fire is a 48x40 cell "push" fire computed by the 6502 in VBXE
  memory (through the MEMAC window), zoomed 3x by the blitter.
- One blitter chain per frame restores the firebox, then draws the fire,
  the stockings in front of it, the logs, the sparks, the window glass,
  the snowflakes and the window crossbars.
- Embers, candle flames, garland bulbs and the firelight on the room
  flicker by palette changes in vertical blank.
- Music: a deferred VBI player. The melody uses POKEY 1+2 joined
  (16-bit, 1.79 MHz) and the bass uses POKEY 3. The crackle is noise on
  POKEY 4.
- The room, logs, decorations, palette and blit chains load straight
  into VBXE memory as the XEX loads, using INI segments.
- The settings page is ANTIC text shown over the VBXE picture, using the
  XDL priority setting.

## Building

Assemble with MADS:

    mads fireplace.asm -o:FIREPLAC.XEX

`assets.asm`, `fire_const.asm`, `music.asm` and `scene_chunks1-3.asm` are
generated from the Python scripts and are included, so Python is only
needed to change the art or the music:

    python3 music.py          # writes music.asm
    python3 gen_assets.py     # writes assets.asm, fire_const.asm,
                              # scene_chunks1-3.asm (uses logs_art.py,
                              # decor_art.py)

Python needs numpy and Pillow.

## Files

| File | Contents |
|---|---|
| fireplace.asm | Main program |
| assets.asm, fire_const.asm | Generated tables and constants |
| music.asm | Generated tune data |
| scene_chunks1-3.asm | Generated load-time data (room, logs, decorations, palette, blit chains) |
| gen_assets.py | Room art, fire tables, VRAM layout, blit chains |
| logs_art.py | Logs, ember bed and grate |
| decor_art.py | Stockings, garland, candles and one more surprise |
| music.py | The eight tunes and pitch tables |
