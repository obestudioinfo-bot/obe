---
name: resort-3d-website
description: Guides building an immersive 3D real-estate or resort website, with a rotatable building, floor picker, storeys that lift away, 360-degree room tours, a time-of-day slider and a booking dialog. Use when the user asks for a 3D property, tower, hotel or resort explorer, or for one of those parts. Not for ordinary 2D page edits.
---

# Resort 3D website

Build recipes from https://github.com/alagappan567/resort-3d-website-showcase
(commit 4350ea49c993dec952d28f77fa856978de382bf1). The upstream repo has no source code and no
SKILL.md; this file is a wrapper around its guides.

## References

- [references/prompts.md](references/prompts.md): master brief (0), 18 build prompts and a final check (19), in build order, plus the assets the user must bring.
- [references/pseudocode.md](references/pseudocode.md): logic for 17 hard parts. Prompts cite them as "pseudocode N".
- [references/how-we-made.md](references/how-we-made.md): design decisions, performance fixes, phones, testing.

Screenshots are linked from the references, not stored here. Download one to look at when a prompt has a matching image.

## Workflow

1. Settle the scope: the full explorer or only some parts. Read the matching prompts, and only the pseudocode they cite.
2. Check "What you need to bring" in prompts.md. Say which assets (skies, trees, furniture, logo, pre-rendered 360 rooms) are missing and agree on stand-ins before building the parts that need them.
3. Use the user's own project name, building, floor data, colours and type. The names, sizes and residences in the references are made-up examples. Never present invented property facts as real.
4. In an existing site, keep its stack and content; add the 3D view without replacing what works.
5. Build one prompt at a time, in order. Check each on a laptop and a phone viewport before the next.
6. Finish with prompt 19, including reduced motion, keyboard use and a narrow phone.
