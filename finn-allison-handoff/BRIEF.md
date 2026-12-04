# Finn Allison Art: rebuild brief for Claude Code

Rebuild https://finnallisonart.com (currently WordPress, theme "underscores-child") on EmDash CMS.
The `design/` folder holds the layout reference from Claude Design. Read this brief first, then the design files.

## Reference files (design/)

| File | Template | Live example |
| --- | --- | --- |
| Main.dc.html | Home, with #about section | https://finnallisonart.com/ |
| Gallery.dc.html | Projects archive with filters | https://finnallisonart.com/gallery/ |
| Project.dc.html | Project single, long block layout | https://finnallisonart.com/gallery/true-humans/ |
| Project2.dc.html | Project single, short block layout | https://finnallisonart.com/gallery/auckland-museum-gallery-concepts/ |

These are Claude Design artboards: plain HTML with inline styles inside an `<x-dc>` wrapper. Use them for structure, spacing and colour. Ignore `support.js`, `<x-dc>`, `<helmet>` and the `data-dc-script` block.

Not in the design files:
- Images. Every image is a labelled grey box. Pull the real images from the live site (`/wp-content/uploads/...`).
- Body copy. Bracketed text is a content slot, not final copy. Migrate the real copy from the live site.
- Live widths. The artboards are 1440 wide and content was scaled down to suit. Build to the live values below.

## Design tokens (live site)

Colours
- Page background: #292B2F
- Nav and footer background: #181B1D
- Gallery filter bar background: #40444B
- Primary text: #FFFFFF
- Secondary text and footer icon buttons: #B2B6BF
- Tags and muted labels: #A2A2A2
- Link in body copy (PDF link): blue, bold, underlined

Type
- Font: the theme declares Poppins, but it was not loading during capture and fell back to the system sans-serif. Decide which to ship (open decision 1).
- Base: 16px / 1.5
- Home H1 "FINN ALLISON": 40px, weight 400, letter-spacing 5px, line-height 60px, white underline
- Home subtitle "ART PORTFOLIO": about 20px, letter-spacing about 3px, #B2B6BF
- About H2: 24px bold
- Nav links: 18px, uppercase. The active item has a 2px white underline.
- Project H1: 48px bold, centred
- Project tag line: 16px, uppercase, letter-spacing about 2.5px, #A2A2A2, items joined by " / "
- Gallery card title (hover overlay): 28px / 32px bold, uppercase
- Gallery card tags: 16px uppercase #A2A2A2
- Filter buttons: 16px uppercase, 2px border #181B1D, radius 10px
- Footer copyright: 14px #B2B6BF. Footer disclaimer: about 11px.

Layout
- Section inner container: 1340px max, 15px side padding
- Body text measure: 800px
- Standard image width: 750px. Narrow image: 500px. Wide image and gallery width: 1300px.
- Image corner radius: 10px. Gallery gap: 8px.
- Nav bar: 80px tall. Centre logo: 115px circle that overlaps the bar edge.

## Templates

### Home
1. Hero: full-viewport background artwork with a dark overlay. Centred 150px circular logo, the H1 and the subtitle.
2. Nav sits below the hero and becomes sticky once scrolled: GALLERY | logo | ABOUT. ABOUT links to `/#about`.
3. About (#about): 200px circular portrait on the left, then the H2, two paragraphs and a bold closing line.
4. Footer (shared by all templates).

### Gallery archive (/gallery/)
1. Nav.
2. Filter bar with four dropdowns: All Types, All Subjects, All Stages, All Media.
3. Three-column grid of square cards (thumbnails cropped to 720x720). Hover shows a dark overlay with the uppercase title and tags.
4. Footer.

### Project single (/gallery/{slug}/)
1. Nav.
2. Header: centred H1 and tag line (every term across all four taxonomies, joined by " / ").
3. Full-width 2px white divider.
4. Body: an ordered stack of blocks, built in the editor (see below).
5. Pagination: previous project | BACK TO GALLERY | next project. Prev and next are #181B1D boxes with chevrons, sized to their title up to a max width. They are not equal columns.
6. Footer.

## Content model

Collection: projects (slug base `/gallery/`)
- title
- slug
- thumbnail (square crop for the archive grid)
- order (drives the archive order and prev/next)
- body (block content, see below)
- taxonomies: types, subjects, stages, media

Terms seen on the live site. Only Types was confirmed from its dropdown. The other three are inferred from card tags, so confirm them against the live dropdowns.
- Types (confirmed): 3D, Concept Art, Illustration, Narrative, Study
- Subjects (inferred): Character, Object / Vehicle, Scene / Environment, World / Narrative
- Stages (inferred): Development, Working Concept, Full Project, Final Deliverable, Study
- Media (inferred): Digital, Traditional, Other Media, Writing

Projects (12, in live order): Auckland Museum — Marine Reptiles of Aotearoa Display; Auckland Museum — Gallery Concepts; True Humans; Pokémon AutoChess — Update Posters; True Humans: オーバードライブ; Oil Painting Studies; The World of RIVET; Yixist Character Avatar; Illusionaires; The Garthim Queen; Charcoal Studies; The Tin Man.

### Body blocks

The project page layouts look complex, but they use only five block types. Each body is these blocks in sequence:

1. Paragraph. 800px measure, left aligned. Variants: default; small italic (about 13px, used for narrative passages); centred.
2. Image. Width option: narrow 500 / standard 750 / wide 1300. 10px radius. Links to the full-size file.
3. Gallery. 1300px wide, 8px gap, cropped tiles, column count option (2, 3 and 8 are used). Each tile links to the full-size file.
4. Inline links inside paragraphs (for example the PDF download link on True Humans).
5. File link to an uploaded PDF (True Humans links one from a paragraph).

Check how EmDash supports custom block types and per-block options (image width, gallery columns) before building the content model. This brief does not assume a specific EmDash API.

## Site settings (global)
- Copyright line: "Copyright © Finn Allison {year}"
- Footer disclaimer text (editable)
- Instagram URL: https://www.instagram.com/yixist/
- Contact email. The live site uses Cloudflare email obfuscation. Use a mailto link or a contact form instead.
- Logo (PNG on a dark circle) and home hero image

## Open decisions
1. Font: Poppins (as the theme intends) or the system sans-serif (as it currently renders)?
2. Gallery filters: client-side filtering, or query-string URLs that can be shared?
3. Lightbox for full-size images, or plain links to the file as on the live site?
