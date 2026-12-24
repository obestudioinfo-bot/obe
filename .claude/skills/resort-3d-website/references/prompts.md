# Prompts: build your own Premier

Short prompts for an AI coding agent, one for each part of the site, in the order to paste them.
They say what to build and how it should feel. The details are yours to decide, so your site
will not be a copy.

**Tips**

- Paste the master brief first, then one prompt at a time, and check the result before the next.
- Give the agent the matching screenshot from the table below.
- Look at every step on a laptop and on a phone.
- For the hard parts, give the agent the matching part of [pseudocode.md](pseudocode.md).

## What you need to bring

| What | Details |
|---|---|
| Four skies | Panorama photos of one place: afternoon, sunset, dusk, night. Free ones exist. |
| Trees | A few scanned 3D trees, a palm and a bush. Free ones exist. |
| Furniture and surfaces | Some free chairs, lamps, vases and plants, plus marble, wood and leather photos. |
| A logo | As a vector drawing, so its parts can move. |
| A 3D program | One that renders light like a camera does, for the room pictures (prompt 13). |

## Contents

| # | Prompt | Screenshot |
|---|---|---|
| 0 | [Master brief](#0-master-brief-paste-this-first) | [01-hero.jpg](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/01-hero.jpg) |
| 1 | [Residences and design](#1-residences-and-design) | · |
| 2 | [Preloader: the house that draws itself](#2-preloader-the-house-that-draws-itself) | [02-preloader.jpg](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/02-preloader.jpg) |
| 3 | [Nav bar with a hanging sign](#3-nav-bar-with-a-hanging-sign) | [01-hero.jpg](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/01-hero.jpg) |
| 4 | [One screen, four views](#4-one-screen-four-views) | · |
| 5 | [The twin towers](#5-the-twin-towers) | [01-hero.jpg](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/01-hero.jpg) |
| 6 | [Rooms behind the glass](#6-rooms-behind-the-glass) | [05-choose-a-floor.jpg](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/05-choose-a-floor.jpg) |
| 7 | [Sky and time of day](#7-sky-and-time-of-day) | [03-golden-hour.jpg](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/03-golden-hour.jpg) |
| 8 | [Golf course and city](#8-golf-course-and-city) | [04-night.jpg](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/04-night.jpg) |
| 9 | [Real trees](#9-real-trees) | [03-golden-hour.jpg](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/03-golden-hour.jpg) |
| 10 | [Turn the building, choose a floor](#10-turn-the-building-choose-a-floor) | [05-choose-a-floor.jpg](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/05-choose-a-floor.jpg) |
| 11 | [The building opens](#11-the-building-opens) | [07-open-floor.jpg](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/07-open-floor.jpg) |
| 12 | [Two furnished floors](#12-two-furnished-floors) | [11-penthouse.jpg](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/11-penthouse.jpg) |
| 13 | [Room pictures in 360 degrees](#13-room-pictures-in-360-degrees) | [08-living-room.jpg](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/08-living-room.jpg) |
| 14 | [Looking round a room](#14-looking-round-a-room) | [10-master-bedroom.jpg](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/10-master-bedroom.jpg) |
| 15 | [Walking to the next room](#15-walking-to-the-next-room) | [09-kitchen.jpg](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/09-kitchen.jpg) |
| 16 | [Arrival court](#16-arrival-court) | [14-fountain-court.jpg](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/14-fountain-court.jpg) |
| 17 | [Book a viewing](#17-book-a-viewing) | [16-book-a-viewing.jpg](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/16-book-a-viewing.jpg) |
| 18 | [Smooth on every device](#18-smooth-on-every-device) | [17-phone.jpg](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/17-phone.jpg) |
| 19 | [Final check](#19-final-check) | · |

---

## 0. Master brief (paste this first)

```text
Build a 3D explorer for a luxury residence: twin glass towers on a golf course in front of a city.
It is one full screen that never scrolls. The visitor turns the building, picks a floor, watches the
floors above lift away, steps into a room, looks round in 360 degrees and books a viewing.
A slider moves the light from afternoon to night in every view. Everything must look photographed.
The towers are real 3D; the rooms are pictures rendered beforehand. Smooth on phones and old laptops.
Frontend only, with made-up data. Set up the empty project, then wait for the next prompt.
```

---

## 1. Residences and design

```text
One data file for the building: 33 residences in two towers, with floor, name, size, terrace, beds,
height and a status (available, reserved, sold), and the rooms of each floor plan with an eye point.
All sizes in metres, so the building, the furniture, the cameras and the texts share one truth.
Design: warm black glass panels with thin cream lines, cream text, a quiet gold, one soft ease-out.
A classic serif for names and titles, a clean sans for the rest, tiny spaced capitals for labels.
```

---

## 2. Preloader: the house that draws itself

```text
A plain white page with nothing but the logo, drawn in code. No bar, no percentage, no lines.
A gold tile drops in close-up, lands softly, turns and splits into the four panes of a window.
Then the view pulls back while the roofs are painted round that window and the name rises.
While the site still loads, the window lights go round. When it is ready, the white page folds into
the shape of the nav bar and the logo flies to its place in it, without a visible swap (pseudocode 1).
```

---

## 3. Nav bar with a hanging sign

```text
A floating white bar at the top. The logo hangs from its middle like a sign, with soft shoulders.
Links: Residences, Penthouse, Arrival, and a navy button "Book a viewing" with a small door in it
that opens when you point at it.
The current link wears a gold roof with a chimney. Point at another link: the roof flattens into a
line, slides over and folds up again there, chimney last. On phones keep the sign and the button.
```

---

## 4. One screen, four views

```text
Four views share one 3D scene: tower, floor, room and arrival. One small store holds the view, the
chosen residence, the room and the time. Buttons only change the store; the camera and the building
listen to it, so every way in (click, list, menu, keys) behaves the same (pseudocode 2).
The camera flies on a curve between views. Dragging works during the flight and nothing jumps when
it lands (pseudocode 3). Panels slide in after the camera has set off and leave before it does.
```

---

## 5. The twin towers

```text
Two towers with rounded corners, joined by a dark spine: 15 floors in one, 18 in the other.
Build one floor from its outline (slab, glass, slim bronze frames, balcony rail, warm light under
the slab) and repeat it, so the whole building costs only a few drawing steps (pseudocode 4).
Every floor can move on its own, because later the ones above the chosen floor must lift away.
Add a bronze crown on the tall tower, a roof garden on the other, plants on some balconies.
```

---

## 6. Rooms behind the glass

```text
Behind every window you must see a real room, not a flat colour, without building any furniture.
For each point of glass, work out where the line of sight hits the walls of the room behind it and
read that spot from a small picture of our own rooms (pseudocode 5). Mix the rooms from floor to
floor, leave some lamps off, and add curtains.
By day the glass mostly mirrors the sky. After sunset the rooms glow, each a little differently.
```

---

## 7. Sky and time of day

```text
A slider from 3:30 PM to 10 PM with a small clock on its handle; the site opens at 7:45 PM.
Four photographed skies melt into each other. Sun, haze, shadows, windows and garden lamps all
follow one clock value, and the light glides to the new hour instead of switching (pseudocode 6).
Turn every sky so that its photographed sun stands where our sun stands. Haze gets warmer towards
the sun and hides the horizon. After dusk the moon takes over as the light that casts shadows.
```

---

## 8. Golf course and city

```text
The land is one huge ground: an 18-hole course with fairways, greens, bunkers, lakes and paths.
Describe it as shapes, draw it once into a map when the site starts, and only read that map
afterwards (pseudocode 7). Add mowing stripes, grass up close and water that mirrors the skyline.
On the horizon a city of about 400 towers in one single model, with floors, windows and spires.
At night its windows light up and red lamps blink on the highest roofs.
```

---

## 9. Real trees

```text
Thousands of trees that look real and stay cheap. Take scanned trees and photograph each kind in a
3D program from eight sides and two heights, once for each direction the light can come from.
In the site a tree is one flat picture that faces the camera and mixes those lights for the sun of
the moment (pseudocode 8). Lay the same pictures on the lawn as shadows.
Close to the entrance use real 3D trees. Plant in groups with clearings, never on a fairway.
```

---

## 10. Turn the building, choose a floor

```text
Drag to turn the towers all the way round, with a soft glide after letting go; wheel or pinch zooms.
Point at a floor: it lights up with a glowing edge, and a card beside it shows "Choose your floor",
the number, the name, size, height, beds and status, ending in "Click to enter".
A drag must never count as a click. The card follows the floor on screen and never leaves the edge.
Add a "Choose a floor" list with all residences in groups and a coloured dot for each status.
```

---

## 11. The building opens

```text
Click a floor: the storeys above lift away, the glass of that floor opens and the furnished flat
appears inside, seen from above. Nothing fades to a picture; it is the same building all the time.
Order matters: lift first, then the glass, then the furniture, walls growing from the floor and
pieces dropping into place in a wave that starts at the lift door (pseudocode 9).
Choosing another floor closes this one completely first. A card lists size, rooms and "Step inside".
```

---

## 12. Two furnished floors

```text
Two floor plans: a residence (round sunken lounge with a fire, green stone kitchen island, master
bedroom with a glowing stone wall, guest suite, spa bath) and a penthouse (grand salon, sky spa with
a pool, dining gallery, master suite). The second tower uses the same plan, mirrored.
Merge all pieces of one material into one, and keep one fixed set of five lamps that moves to
whichever floor is open (pseudocode 10). Numbered dots mark the rooms; each opens a small card.
```

---

## 13. Room pictures in 360 degrees

```text
Send the furnished floors from the site to a 3D program and render every room as a 360 degree
picture from eye height, at four times of day, with real light and soft shadows.
Take the eye points from the same data file, so the picture matches the 3D view to the centimetre.
Leave the window glass see-through in the picture. Render the view outside separately, for a few
heights of each tower, and put it behind the windows (pseudocode 11).
Export a small and a full version of each picture.
```

---

## 14. Looking round a room

```text
Click a room: the camera dives from above down to eye height, and the room picture takes over only
once it stands still at exactly the same spot, so nothing shows double (pseudocode 11).
Drag to look round; the picture sticks to the finger and glides on after a flick (pseudocode 12).
Scroll or pinch zooms, arrow keys turn, a double click moves closer, and after a while it drifts.
Show a compass that counts 360 degrees, the room's name in large serif type and a way back.
```

---

## 15. Walking to the next room

```text
In each room, small markers float where the other rooms lie. They follow the view, hide at the
edges of the screen, and stack when two rooms lie in the same direction.
Going to the next room must feel like walking, not like changing a slide: move the eye point inside
both pictures while one melts into the other, and turn to the new room's best view (pseudocode 13).
Start only when the new picture has arrived. Also add arrows, number keys and a row of room names.
```

---

## 16. Arrival court

```text
The ground level in front of the towers: a bronze and glass lobby, a round fountain court, a covered
drive with timber ceiling, clipped hedges, palms and a few parked luxury cars without any badge.
The fountain is the star: a stone basin, a ring of 16 arcing jets, a curtain of water over a drum and
a tall white plume, all moved by time alone (pseudocode 14).
Three cards with small pictures lead to Entrance, Fountain court and Porte-cochere.
```

---

## 17. Book a viewing

```text
A dialog in two halves: a picture of the chosen residence with its name and size, and a short form
titled "Visit at the hour you choose": name, email, phone, date, residence and a time of day.
The residence is already filled in when you come from a floor. Sold ones cannot be chosen.
Check the fields kindly, shake only the wrong ones, then draw a tick and thank them by first name.
Nothing is sent anywhere; say so under the button. Keep keyboard focus inside; Escape closes it.
```

---

## 18. Smooth on every device

```text
Prepare everything behind the preloader: draw each furnished floor once, tiny and unseen, so the
first click is as smooth as the tenth (pseudocode 15).
At rest, draw every pixel of the screen. While something moves, and only on slow graphics chips,
draw the picture a little smaller (pseudocode 16). Redraw shadows only when something moved.
Hand large pictures to the graphics chip in strips, one per frame (pseudocode 17).
On phones halve the surface pictures and move the panels to the bottom, within reach of a thumb.
```

---

## 19. Final check

```text
Go through the whole site on a laptop and a phone: preloader, all links, turn, hover, open five
floors in both towers, every room of both plans, all three arrival spots, the slider, the booking.
Try rude orders too: another floor while one is opening, the menu from inside a room, a drag in
the middle of a flight. Nothing may stay open, stay empty or jump.
Record the visit and let a script list every frame that differs suddenly from the one before it.
Check reduced motion, keyboard use and a narrow phone. Fix what you find and test again.
```
