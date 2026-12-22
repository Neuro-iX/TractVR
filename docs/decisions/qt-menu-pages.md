date: 2026-12-22
sources: grill of 2026-12-22, answers Q1 to Q12; Slicer_5.12.3_34627_20261222_161554_291.log; TractVRV1/TractVRV1Lib/vr_menu.py
status: built on feat/controller-grip, frame time passed in the headset with the sharp tiles, hint size pending a headset check

# Menu pages painted by Qt

TractVR paints each VR menu panel as a Qt page image shown on one VTK plane, and keeps the selection bar, tabs and arrows as VTK shapes on top. This rejects drawing the menu above the fibers, which fe8f448 tried and was reverted (Q2). It also rejects repainting the page on every move, which would cost about 7 ms per stick step.

## Why

In the headset on 2026-12-22, each text label cost about 0.3 ms of render per frame. Opening the main menu added about 2 ms, and the menu with hints took 6.7 to 7.8 ms against 3.0 ms with the menu closed. Offscreen, one textured page draws in about 0.04 ms. In Slicer, Qt paints a 13-row page and converts it to a VTK image in about 6.5 ms, plus about 0.8 ms to upload it. The goal is both a better layout and frame time, and frame time decides (Q1).

## Settled

- Every menu panel becomes a Qt page: the main menu, the submenus and the detail lists, the file explorer included (Q3, Q9). The name keyboard and the command hints stay as they are for now.
- TractVR keeps all menu logic: the stick, the ray, rows and tabs. Qt only paints (Q4).
- A changed value repaints only its row in the page image (Q5).
- The pages keep today's sizes in metres, colours and tab meanings, with better typography and right-aligned values (Q6).
- Pages are painted at 4 px per mm of the menu as drawn, so text stays sharp when leaning in (Q7). The menu is drawn at twice its size in metres, so the page holds 8 px per mm of its own size. Mipmaps are off.
- A long list is one tall image, and scrolling shows another window of it without a repaint (Q8).
- Each panel is painted the first time it opens, then cached for the session (Q10).
- Every row shows its value in the page. The moving value label beside the bar goes away (Q12).
- The log times each page paint, row repaint and explorer folder repaint on its own line (Q9).

## Done when

A headset session shows the open menu with no text labels of its own, its render within 0.5 ms of the closed menu, and no visible stutter on a press that changes a value (Q11). The 16:15 session of 2026-12-22 is the baseline: 5.1 ms with the menu open and hints off, 3.0 ms with the menu closed.

## Built

TractVRV1Lib/menu_page.py paints each row with QPainter into one RGBA image per panel. Three textured quads show the title and pinned rows, the scroll window and the footer. A list longer than 48 rows keeps a band of 48 painted rows, and the band shifts by copying pixels, so only rows new to the band are painted. The page is transparent outside the text, so the background box, band and blue bar stay VTK shapes behind it.

Values split at the first ": " and sit on the right, except in the Voice commands and Keyboard+Mouse keys lists and in detail panels. Panel widths stay as they were, and a value that does not fit is cut with an ellipsis.

Offscreen in Slicer at 1400 x 1000: a 13-row main page paints in about 7 to 16 ms the first time, and one row repaints in about 0.5 ms. With nothing changed, a render with the main menu and a 43-row Structures list takes 0.43 ms. The render right after a row change takes 3.5 ms, because VTK re-uploads the whole 960 x 3960 Structures image and rebuilds its mipmaps.

The log prints "Menu page: full paint", "Menu page: row repaint" and "Menu page: explorer folder paint" lines. Upload time is not in them. It shows in the max of the "Render, both eyes" line.

## Headset, 16:48 session of 2026-12-22

The open menu passed Q11. With hints off, the render took 1.67 to 1.79 ms with the menu open, against about 1.5 ms closed. Frames held the 13.9 ms budget, against 21 ms in the baseline. With hints on, the render took 3.64 to 3.70 ms open and 2.87 ms closed, because four hint labels stay text actors.

Row repaints took 0.44 to 3.2 ms, mostly under 1 ms. A first paint reached 42.7 ms once, and render max reached 20 to 33 ms around presses. The Load explorer logged a full paint, because opening a detail resizes its page.

The menu and hints looked soft. The first build painted 4 px per mm of the menu's metre constants, which the twice-size menu stretches to 2 px per mm in the room. An offscreen render at the headset's 20 px per degree scored edges at 150 at 0.7 m and 100 at 0.35 m. Doubling the density raised that to 141 and 145.

## Tiles

Each page is now stacked tiles of 8 rows, each its own texture, so a row change re-uploads one tile and not the whole list. A long list paints a row the first time it scrolls into view, and never again. Offscreen, the render right after a row change fell from 3.5 ms to 0.89 ms, and a row repaint takes about 2 ms.

The hints are bold, on an opaque card, with 15 mm letters. At hand distance, about 0.45 m, those look as large as the menu's 24 mm letters at 0.7 m. The 80 % card drew over its own text and dimmed white to 46 % grey.

## Before and after, passthrough

Render of both eyes, then the average frame interval, from the 16:15 session (VTK text), the 16:48 session (first Qt build) and the 17:01 session (sharp tiles).

| State | VTK text | Qt, first build | Qt, sharp tiles |
|---|---|---|---|
| Menu closed, hints on | 3.0 ms | 2.9 ms, 14.8 to 15.7 ms | 2.6 to 3.0 ms, 15.3 to 16.8 ms |
| Menu open, hints off | 5.1 ms, 21 ms | 1.7 to 1.8 ms, 13.9 to 14.3 ms | 1.7 ms, 13.9 to 14.0 ms |
| Menu open, hints on | 6.7 to 7.8 ms, 24 to 28 ms | 3.6 to 3.7 ms, 15.9 to 16.1 ms | 3.2 ms, 14.0 to 14.3 ms |

The sharp tiles cost no render time. A press repainted its row in 2.3 to 6.7 ms in the headset.
