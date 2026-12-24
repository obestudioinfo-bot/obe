# How we made Premier

Premier Real Estate is a 3D explorer for two residence towers on a golf course. The idea in one sentence: **you do not scroll past the building, you go into it.** You turn the towers with your hand, pick a floor, watch the storeys above lift away, step into a room and look round in 360 degrees.

It is a concept. The towers, the residences and the company are made up. This document explains how it was put together. There is no source code here. The mechanics are in [pseudocode.md](pseudocode.md). To build it yourself with an AI coding agent, use [prompts.md](prompts.md).

![The first screen: both towers at dusk with the city behind them](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/01-hero.jpg)

## Contents

1. [Five decisions that shaped everything](#1-five-decisions-that-shaped-everything)
2. [The design](#2-the-design)
3. [Part by part](#3-part-by-part)
4. [Preparing the pictures](#4-preparing-the-pictures)
5. [Making it smooth](#5-making-it-smooth)
6. [Phones](#6-phones)
7. [How it was tested](#7-how-it-was-tested)
8. [What we would tell someone starting today](#8-what-we-would-tell-someone-starting-today)

---

## 1. Five decisions that shaped everything

### One screen, no scrolling
There is one full screen and four views of the same place: the towers, an open floor, a room and the arrival court. The camera travels between them, so you always know where you are.

### 3D outside, pictures inside
Outside you want to turn the building freely, so the towers are real 3D. Inside you want light that looks real: soft shadows, reflections in marble, a glow behind a stone wall. That kind of light is too slow to work out live on a phone. So every room was rendered beforehand as a 360 degree picture, and looking round only means drawing that one picture.

### We tried pictures outside too, and went back
One version showed the outside from almost a hundred rendered views around the towers. It looked good standing still. But you could only move where a view had been rendered, and it no longer felt like a building you hold in your hand. The live 3D building came back, and the renders became the target it had to match in colour and light.

### One set of measurements
Every size is in metres and comes from one data file: floor heights, room positions, the point where your eyes are. The 3D scene, the rendered pictures and the texts all read it. That is why the camera can land in a room and hand over to a picture without the furniture moving.

### Never fade where you can fly
Clicking a floor does not change to another image. The storeys above really lift off, the glass opens, and you look down into the flat. The only soft change is at the very end, when the camera already stands still in the room.

---

## 2. The design

**Colours.** The 3D world is the colour, so the panels stay quiet: warm black glass (`#0d0b09`), cream text and buttons (`#efe9df`), a pale gold for small accents (`#d8b98a`). The nav bar is white because the logo is navy (`#0a1c3a`) and gold (`#c39a49`).

**Type.** Cormorant Garamond for names and titles, Inter for everything you need to read quickly. Labels are tiny spaced capitals.

**Details from the logo.** The current link wears the logo's gold roof with its chimney. The booking button has a small door that opens when you point at it.

**Motion.** One curve for the panels: a fast start and a long, soft stop. Big things, such as storeys and the camera, start slowly as well, because heavy things do.

---

## 3. Part by part

### Preloader
A white page and the logo, nothing else. A gold tile falls, lands, turns and splits into the four panes of a window. The view pulls back while the roofs are painted round that window and the letters rise. If the site needs longer, the window lights go round.

![Four moments of the preloader](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/02-preloader.jpg)

At the end the white page folds up into the nav bar and the logo flies to its place in it. Both are drawn from the same formula, so there is no moment where one is swapped for the other.

### The towers
33 residences in two towers, 15 and 18 floors high, joined by a dark spine. One floor is built from its outline and repeated. The windows are the part we like best: behind each pane is a real room, although there is no furniture there. The site works out where your line of sight would hit the wall of that room and reads that spot from a small picture.

### Time of day
The slider runs from 3:30 PM to 10 PM, and the site opens at 7:45 PM, when the sky still has colour and the lamps are already on.

![The towers from the side in golden evening light](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/03-golden-hour.jpg)

Four photographed skies melt into each other. Sun, haze, shadows, windows and garden lamps follow the same clock. After dusk the moon becomes the light that casts the shadows.

![The towers at 9:40 PM with the lit city behind them](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/04-night.jpg)

### Land, city and trees
The course has 18 holes with fairways, greens, bunkers, lakes and paths. It is described as shapes and drawn once into a map when the site starts. The city on the horizon has about 420 buildings, all in one model.

The trees took several tries. Leaves made of simple shapes looked like toys. Now scanned trees are photographed from eight sides and lit from six directions, and the site mixes those six pictures for the sun of the moment. Each tree is a single flat picture, but its leaves shade each other and glow against the sun. Only near the entrance do real 3D trees stand.

### Choosing a floor
Point at a floor and it lights up, with a card beside it. Or open the list, where every residence has a dot for available, reserved or sold.

![Floor 13B lit up, with its card beside the tower](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/05-choose-a-floor.jpg)

![The list of residences](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/06-floor-list.jpg)

### The building opens
Lift, glass, furniture, in that order. Floors appear in a growing ring that starts at the lift door, walls grow up, and the furniture drops into place a moment later.

![Residence 13B from above, with numbered rooms](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/07-open-floor.jpg)

There are two floor plans: the residence and the penthouse. The second tower uses the residence plan mirrored, with its own sunlight, because its windows face the other way.

![The penthouse floor with its pool and round sofa](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/11-penthouse.jpg)

### The rooms
Nine rooms. Drag to look round, scroll to come closer. Small markers float where the other rooms are.

![The living room with its round sunken lounge and the city outside](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/08-living-room.jpg)

![The kitchen with a green stone island](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/09-kitchen.jpg)

![The master bedroom with a glowing stone wall](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/10-master-bedroom.jpg)

Going to the next room feels like walking. The eye point moves inside both pictures while one melts into the other, so near things pass by faster than far ones.

![The grand salon of the penthouse](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/12-grand-salon.jpg)

![The sky spa with its pool above the golf course](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/13-sky-spa.jpg)

The window glass in these pictures is see-through. Behind it lies a second picture: the view from that tower at that height.

### Arrival
A round fountain court, a glass lobby and a covered drive. The fountain has a ring of 16 arcing jets, a curtain of water and a tall plume. Nothing is simulated; every drop follows from the time alone. The two cars, a saloon and an off-roader, were built from cross-sections for this site and carry no badge.

![The fountain court in the evening](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/14-fountain-court.jpg)

![The entrance under its wide canopy](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/15-entrance.jpg)

### Booking
A short form with the chosen residence already filled in. It checks the fields kindly and thanks you by first name. Nothing is sent anywhere, and the form says so.

![The booking form for 13B](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/16-book-a-viewing.jpg)

---

## 4. Preparing the pictures

- **Rooms.** The furnished floors are exported from the site and rendered in a 3D program that follows light like a camera does. 14 room views at 4 times of day make 56 pictures, each 4096 by 2048 pixels.
- **Size.** All 56 together weigh about 16 MB, and a visitor only loads the rooms and hours they look at. A small version comes first and the sharp one melts in over it.
- **Views through the windows.** Rendered separately, for a few heights of each tower.
- **Colour.** The live scene uses the same photographic colour curve as the renders, stored in a small table. That did more for realism than any extra detail.
- **Skies, trees, furniture and surfaces** come from free scans and photos that anyone may use. The towers, the floor plans, the city, the course, the fountain and the cars were made for this site.

---

## 5. Making it smooth

| Problem | What fixed it |
|---|---|
| The first click on a floor stuttered | Each furnished floor is drawn once, tiny and unseen, behind the preloader |
| Large room pictures stopped a drag | They go to the graphics chip in 16 strips, one per frame |
| Slow graphics chips fell behind in motion | While something moves the picture is drawn a little smaller; at rest every pixel is drawn |
| Shadows cost time in every frame | They are drawn again only when something moved |
| Adding lamps made everything pause | Five lamps exist all the time and move to the open floor |
| Soft corner shading cost as much as the rest of the picture | We removed it, and could hardly see the difference |
| The camera snapped at the end of a flight | Your own turn is added during the flight, not after it |

---

## 6. Phones

![Four phone screens: the towers, an open floor, the living room and the fountain](https://raw.githubusercontent.com/alagappan567/resort-3d-website-showcase/4350ea49c993dec952d28f77fa856978de382bf1/screenshots/17-phone.jpg)

A phone shows the same towers and the same rooms. The panels move to the bottom, within reach of a thumb, the room list becomes a row you can swipe, and the bar keeps the logo's sign and a short "Book" button. The surface pictures are loaded at half size, which cannot be seen on a small screen. Two fingers zoom.

---

## 7. How it was tested

- A script walked through the site and took pictures: every view, several floors in both towers, all rooms, laptop and phone.
- Rude orders were tried on purpose, for example jumping from a room straight into another tower's penthouse. That is how we found a floor that stayed empty.
- The whole visit was recorded, and a script listed every frame that differed suddenly from the one before it. This found jumps in the camera and in the light that nobody had noticed at full speed.

---

## 8. What we would tell someone starting today

1. **Decide early what must be 3D and what may be a picture.** Things you turn: 3D. Places you stand in: a picture.
2. **Get the light and the colours right before adding detail.** A simple model in good light beats a detailed one in flat light.
3. **Keep one source for all measurements.** Every handover between 3D and pictures depends on it.
4. **Look at the slowest device first.** It decides what you can afford.
5. **Record your site and go through it frame by frame.** You will see things you have been ignoring.
6. **Trees and glass decide whether it looks real.** Plan time for both.
