# 14. Protection of land and people

## Who sees what

| Role | Private site | Public example area |
|---|---|---|
| Can record or review | Outline, images, field records | All |
| Can only read | Name, area, number of images, state. **No outline, image, position or value of a field record** | All |
| Another organization | Nothing. The answer is the same as for a site that does not exist | Its own copy only |

The export of a summary contains the position rounded to about 1 km, never the outline.

## Layers

| Layer | What it does |
|---|---|
| Login and membership | Every route. The organization comes from the membership, never from the request |
| Query | Every read is limited to the organization |
| PostgreSQL | Row-level security on both new tables, tested with the role that the service uses |
| Files | Images are stored under organization and hash. The cache in memory asks with the organization, after access was checked |
| Pictures | Sent only with a login and with `private, no-store`. No public address |
| Browser | Pictures are kept in memory only and forgotten on a change of organization or sign-out |
| Audit | Saving, reviewing and exporting are recorded, without coordinates |

## Limits on input

Outline up to 2,000 corners and 20,000 ha, 200 sites, 60 images for a site, 20 requests a minute to the archives and 240 for pictures. Images from outside come from five named servers only. A stored image is opened only if its hash fits; a changed file shows nothing.

## Consent

A private site cannot be stored without the statement that the holder of the land agreed. The holder is written as a label ("Farmer 7"). The form says that names and phone numbers do not belong there. This is a statement of the user, not a signed agreement: **a data agreement with real farmers is still missing.**

## Photos

The browser makes a new, smaller copy of each photo without position and camera data before it is stored or sent. A test takes a photo that holds a position and the name of a camera and looks for both in the stored copy.

## Corrected in P08

| Finding | Correction |
|---|---|
| The map loaded its background from Esri for every site. Esri could see roughly where somebody looks | For a private site nothing is loaded until somebody asks for it. A test counts the requests: none |
| Closed old routes answered before asking for a login | Login first |
| The cache of images could grow with large sites | Limited by size |

## Tests

| Attack or fault | Test |
|---|---|
| Another organization asks for a site, image, layer, point, record, export | `test_another_organization_finds_nothing`, and the sweep over all routes with identifiers |
| The same directly in the database | Sweep with the database role |
| Somebody who may only read asks for a picture or a position | `test_a_viewer_learns_no_exact_place` |
| Changing or deleting a stored record | Refused by the database |
| Changed or foreign image file | `test_changed_file_shows_nothing` |
| Very large, broken or swapped outline | `test_refusals`, `test_geo_core.py` |
| Coordinates in error messages | Checked for every refusal of an outline |
| The same draft sent eight times at once | One record ([19](19_PERFORMANCE_AND_RESOURCE_USE.md)) |
| Old or changed model version | "Method changed", result untouched |

## Limits

- **Overlap with land of another organization is not reported.** Reporting it would reveal that land.
- Drafts lie unencrypted in the browser of the phone until they are sent. Whoever holds the unlocked phone can read them. The page says so.
- The archive can see which part of a public image is read.
- On SQLite only the service separates organizations.
- No outside penetration test.
