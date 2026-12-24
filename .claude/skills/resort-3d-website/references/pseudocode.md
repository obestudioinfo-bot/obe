# Pseudocode: how the moving parts of Premier work

Language-agnostic steps that explain the logic. This is not the source code and is not copied from
it. Each part is named in the matching prompt in [prompts.md](prompts.md).

**Conventions:** `dt` is the time since the last frame. `→` means "leads to". `#` starts a note on
why. "Ease" means a value moves quickly at first and settles softly.

## Contents

1. [The white page becomes the bar](#1-the-white-page-becomes-the-bar)
2. [One store, many listeners](#2-one-store-many-listeners)
3. [Camera flights that never jump](#3-camera-flights-that-never-jump)
4. [One floor, repeated](#4-one-floor-repeated)
5. [Rooms behind flat glass](#5-rooms-behind-flat-glass)
6. [One clock for all light](#6-one-clock-for-all-light)
7. [A golf course on a map](#7-a-golf-course-on-a-map)
8. [Trees lit from six sides](#8-trees-lit-from-six-sides)
9. [Opening a floor](#9-opening-a-floor)
10. [Furniture that lands in a wave](#10-furniture-that-lands-in-a-wave)
11. [From 3D into the picture](#11-from-3d-into-the-picture)
12. [Looking round with weight](#12-looking-round-with-weight)
13. [Walking between two pictures](#13-walking-between-two-pictures)
14. [Water from time alone](#14-water-from-time-alone)
15. [Everything ready before the first click](#15-everything-ready-before-the-first-click)
16. [Sharp at rest, light in motion](#16-sharp-at-rest-light-in-motion)
17. [Big pictures in strips](#17-big-pictures-in-strips)

---

## 1. The white page becomes the bar

```text
the bar's outline is one formula: position, size, corner radius, sign ; bar and preloader share it
WHEN loaded: measure the real bar and the logo's place in it
    page outline = blend from full screen to the bar's outline
    the logo flies by moving its own drawing window, not by scaling    # stays sharp at every size
at the end show the real bar, wait two frames, then remove the preloader    # no flash between them
```

---

## 2. One store, many listeners

```text
store = view, residence, room, arrival spot, time
a click, the list, the menu and the keys only write to the store
camera listens → starts a flight ; building listens → opens or closes ; panels listen → slide
WHILE a flight is on, the building ignores pointing and clicking
# no part tells another what to do, so a new button can never forget a step
```

---

## 3. Camera flights that never jump

```text
WHEN the store changes: from = where the camera is NOW, to = the new pose, k goes 0 → 1 with ease
    path = a curve through a point above the middle ; into a room: first over it, then straight down
EVERY FRAME: add the visitor's own turn and zoom to the pose, also while k < 1
    # if the turn were added only after landing, the view would snap by that amount
into a room, the end pose is worked out again each frame, so the head can already turn on the way
```

---

## 4. One floor, repeated

```text
outline = a rectangle with round corners ; slab, glass, frames, rail and light strip follow it
draw each part once and repeat it for all floors in a single step
height of floor n = its place in the tower + lift, IF n lies above the opened floor
rewrite the heights only when lift, floor or tower changed       # a resting building costs nothing
the higher the floor, the further it lifts, so the stack fans out a little
```

---

## 5. Rooms behind flat glass

```text
FOR a point on the glass: which room of the real floor plan lies behind it?
    follow the line of sight to the first wall, floor or ceiling of that room
    direction from the room's centre to that hit → read it from the room's own small 360 picture
strength = day row or night row of the picture, by the clock ; a few rooms stay dark
IF the line of sight leaves through a far window → show the horizon   # you can look through a corner
```

---

## 6. One clock for all light

```text
clock eases towards the slider ; sun height, colours, strength and haze are read from it
sky = mix of the two nearest of four photographed skies, never more than two
IF the sun is weaker than the moon → the shadow light becomes the moon
the slider holds each photographed hour for a while    # at rest you see one clean picture, not a mix
an opened floor has its own light ; ease between the two, never switch
```

---

## 7. A golf course on a map

```text
ONCE at the start, on the graphics chip:
    FOR each spot of land: distance to the nearest fairway, green, bunker, lake and path → a map
EVERY FRAME: read the map ; a distance gives a clean edge at any zoom
    add stripes, blades of grass and sand from small repeating pictures
the planting reads the same shapes, so no tree ever stands on a fairway
```

---

## 8. Trees lit from six sides

```text
BEFORE: photograph each tree from 8 sides at 2 heights, lit from one direction at a time, six times
        store only how bright each leaf is in each of the six lights
IN THE SITE: a tree = one flat picture facing the camera ; choose the side you are looking at
    colour = sum of the six lights, each weighted by where the sun and sky are now
sort far to near                         # soft leaf edges must lie over what is behind them
```

---

## 9. Opening a floor

```text
IF another floor is still open: furniture away → floors down → only then open the new one
lift the floors above (slow start, slow end)
    a moment later: slide the glass of the chosen floor open
    a moment after that: start the furniture
WHEN entering a room: bring the floors back only once the camera is already below them
```

---

## 10. Furniture that lands in a wave

```text
all pieces of one material are merged into one mesh, but each keeps its own delay and centre
delay = distance from the lift door          # the wave runs through the flat like someone walking in
one value r from 0 to 1 drives it: floors appear in a growing ring, walls grow up, pieces drop
five lamps exist all the time ; an opened floor only moves and dims them
    # adding a lamp would make the graphics chip prepare every material again, which stutters
```

---

## 11. From 3D into the picture

```text
WHEN a floor opens: fetch the small pictures of all its rooms in advance
WHEN a room is chosen: fly to the picture's exact eye point ; wait for landing AND for the picture
    then melt it in ; from now on draw only this picture, the 3D world rests
the glass in the picture is see-through: behind it lies a 360 view from this tower and height
IF the view is late → show a plain evening sky, never hold the visitor at the door
```

---

## 12. Looking round with weight

```text
drag → the wanted direction moves by exactly the angle under the finger    # the picture sticks to it
shown direction follows the wanted one: tightly while held, softly after letting go
on release keep the last speed and let it fade ; a pause before letting go means no glide
left alone for some seconds → drift slowly
a turn the site makes by itself starts gently, and stops at once in the visitor's hand
```

---

## 13. Walking between two pictures

```text
two room pictures, one real distance between their eye points
WHILE walking, w = 0 → 1 with ease:
    in the old picture the eye moves forward, in the new one it arrives from behind
    look up each pixel as if the room were a shell around the eye      # near things pass by
    melt old into new only in the middle part of the walk
turn towards the new room's best view by the shorter way round
```

---

## 14. Water from time alone

```text
a jet is a thin strip bent along the path of a thrown ball ; 16 jets, one shape
time slides a noise pattern along it, so it breaks into drops near the end
the pool's waves are a formula of place and time, stronger where jets land
at night lamps under water light the jets from below
# nothing is simulated or stored, so the fountain costs the same after an hour
```

---

## 15. Everything ready before the first click

```text
BEHIND THE PRELOADER: load models → let the graphics chip prepare all materials in the background
    draw each furnished floor once into a tiny hidden picture        # uploads its shapes and surfaces
    a phone or a small device: halve the large surface pictures first
start the logo film only when the heaviest moment is over
never wait forever: after some seconds open the site anyway
```

---

## 16. Sharp at rest, light in motion

```text
moving = the camera, a floor, the furniture or the light changed since the last frame
at rest for a moment → draw every pixel of the screen
WHILE moving: average the frame times ; IF too slow → one step fewer pixels ; IF very fast → one more
wait a few frames after each step before judging again
# the eye does not notice fewer pixels in motion, but it does notice a late frame
```

---

## 17. Big pictures in strips

```text
fetch and unpack a picture away from the main work
cut it into 16 strips ; reserve its place on the graphics chip
EVERY FRAME: hand over one strip, or one small picture       # a whole one would stop the drag
WHEN complete: let the sharp version melt in over the small one
keep only the few pictures used last ; the packed files stay in memory, so coming back is quick
```
