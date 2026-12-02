# Destination clues

**Current file: 40 clues — 16 Tier 1, 16 Tier 2, and 8 Tier 3.**
Revised on 2026-12-02 after a searchability review. Searchable transport and
address identifiers are reserved for Tier 3; lower tiers supply broader pieces.
Synced through the Supabase data API on 2026-12-02: read-back verified all 40
player-facing titles and bodies, with counts 16 / 16 / 8. All 27 existing clue
IDs were retained and 13 missing entries were added; existing unlocks and
challenge bindings were preserved. Migration
`20260101000040_refresh_clue_catalog.sql` contains this same revision for
reproducibility and was applied through Supabase MCP as hosted migration
`20261202100713`. All 40 records were verified again after migration application.

The original 24 player-facing titles and bodies were loaded into the active **Game 2**
session (`PSA62S`, `6f783270-30ed-483d-a52b-6950ae0013a8`) in Supabase project
`ceqfgjqwvuqhtsbmxfdn`. Read-back verified eight per tier and 24 exact content
matches. Host-only notes were excluded; the other lobby session was untouched.
On 2026-11-12, reward selection was updated through migration 19: every approved
challenge randomly awards one clue in its tier that the team does not already
own. Challenge-to-clue assignments do not override this draw.

The difficulty direction supersedes the
earlier macro / landmark / exact-pin approach:

- **Tier 1:** real information stripped of context. Weak alone, useful when
  another clue explains what the fragment belongs to.
- **Tier 2:** strange riddle fragments. Three or four should start forming a
  useful picture; one should be difficult to place.
- **Tier 3:** explicit solving instructions and a concrete answer to search or
  use. A single solved clue should materially advance the team. The encrypted
  destination-name clue is intentionally the strongest reward in this draft.

Clues can be collected in any order. The host-only material below explains the
intended connections; it must not appear in player-facing clue content.

## Tier 1 — useful fragments, missing context

| ID | Title | Player-facing clue |
|---|---|---|
| T1-01 | Yellow Yellow, there she goes! | Yellow. |
| T1-02 | A familiar sound of man's best friend | Woof Woof. |
| T1-03 | Net, net, what did we get? | Net. |
| T1-04 | A little letter, a little number, a little trouble! | C. |
| T1-05 | Green, green, what could it mean? | Green. |
| T1-06 | Someone's singing, but who's listening? | Siren. |
| T1-07 | A little grit in the mystery! | Sand. |
| T1-08 | Where the View Runs Out | Horizon. |
| T1-09 | A Cutting Remark | Blades |
| T1-10 | An Old Habit | Check Left Right Left |
| T1-11 | Just a Pair of Digits | 26 |
| T1-12 | The Taste of Somewhere | Salt. |
| T1-13 | Something Stuck in Time | Resin. |
| T1-14 | An Early Appearance | Dawn. |
| T1-15 | Double Trouble | Two tails. |
| T1-16 | A Softer Landing | Lawn. |

Each fragment is genuinely relevant, but its title and body do not say whether
it represents a colour, route, address, stop, parking area or part of a name.
The longer, playful titles echo the fragments without explaining them. Adding
a label such as "Bus stop" would supply context the player is meant to discover.

## Tier 2 — strange pieces, shared meaning

| ID | Title | Player-facing clue |
|---|---|---|
| T2-01 | The Morning Tenant | Borrow the sunrise's address. Leave the sunset to somebody else. |
| T2-02 | An Unwritten Letter | The wind has licked an envelope with salt. The reply stays on this island. |
| T2-03 | Old Sunshine | Yesterday's light has left its colour behind. Keep the shade; it has forgotten what wore it. |
| T2-04 | A Silent Conversation | One neighbour speaks to travellers who never set foot on these paths. Look nearby, not beneath it. |
| T2-05 | An Argument in the Air | An argument is stretched tight between two sides. Its punctuation travels through air; the floor remembers the shore. |
| T2-06 | A Song with No Sound | Two tails wait inside a circle. Nobody here has come to hear the song. |
| T2-07 | A Place to Stop | Some arrivals finish their journey before their passengers do. What rests here has no feet, and what leaves it does. |
| T2-08 | The Name's Last Breath | The name ends where blue and yellow stop being separate. Find the beginning elsewhere. |
| T2-09 | Guests with Collars | The guests arrive wearing collars, but nobody has laid a table. Their introductions are made nose first. |
| T2-10 | Knives on Holiday | These blades have forgotten kitchens and ice. They carry their owners along a ribbon beside the salt. |
| T2-11 | A Rehearsal for Elsewhere | Small streets teach a large lesson. Before the journey begins, the eyes must perform their little dance. |
| T2-12 | A Thread Beneath the Map | A brown thread joins an old surname to a salty edge. It can bring you closer, but its underground rooms are not the answer. |
| T2-13 | The Sea's Former Room | The sea once had the floor here. Someone changed the arrangement, and now shoes stand where water used to be. |
| T2-14 | An Unequal Neighbourhood | On one side, the ground keeps its shape. On the other, the view cannot hold still. |
| T2-15 | A Room Without a Roof | The floor is living, the ceiling is borrowed, and the guests bring their own places to sit. |
| T2-16 | A Shared Pace | Fast feet, slow feet, small wheels, tall wheels: nobody owns the whole ribbon. |

These fragments should become more useful together. They deliberately avoid
proper place names, explicit station or bus codes, coordinates and exact ranges.
Some describe the wider park or approaches to it rather than the finish itself.
They are location evidence, not instructions to visit every feature in order.

## Tier 3 — decode a strong lead

| ID | Title | Player-facing clue |
|---|---|---|
| T3-01 | Two Words, One Tower | Solve two words: fossilised tree resin; a light that guides ships. Put them together and search for the tower with that name in Singapore. The finish is nearby, not at the tower. |
| T3-02 | Build the Park | Solve these three words in order: opposite of WEST; where the sea meets the land; a public recreation space. Read them as one place name. That is the park containing the finish. Now mix blue and yellow: the resulting colour is the final word of your destination's name. |
| T3-03 | Park the Answer | Use A=1, B=2, C=3. Decode 3, then place the digit 1 after it. In the coastal park, this is your carpark reference. Search its surrounding recreation area, not the parking bays. |
| T3-04 | Name the Game | Unscramble BEACH + L L V O E Y B A L L. Find the court for that sport near the finish. The court and a coffee outlet with a two-tailed logo are both nearby. |
| T3-05 | Read the Starts | Take the first letter of each word: Sailors Trade Amber Rings Before Unusual Coastal Kings Sing. Search the resulting coffee brand in the coastal park; the finish is near that outlet. |
| T3-06 | Three Steps Back | SDUNODQG JUHHQ. Every letter has moved three places forward in the alphabet. Move each one three places back, keeping the space. The answer is the destination's name. |
| T3-07 | Five Answers, One Stop | Calculate separately: 3 squared; 1+1; 6 divided by 3; 10 divided by 2; 4 minus 3. Join the five answers in order. Look up that Singapore bus-stop code: its name identifies the area opposite the finish. Service 401 serves that stop; you do not need to board a bus. |
| T3-08 | An Address in Pieces | Nine hundred plus twenty gives the street number. Take the initials of East Coast Parkway for the road. Search the number and initials together in Singapore: the finish is in that recreation and dining area. |

Tier 2 asks players to interpret imagery and combine fragments. Tier 3 supplies
an operation, an answer category and an action to take after solving. It should
feel like winning a usable tool rather than another cryptic fragment.

This revision deliberately raises Tier 3's reward: T3-06 decodes to the full
destination name; T3-07 identifies a specific stop; T3-08 reconstructs an address
search. None supplies a finish pin or exact on-site check-in spot. The user
subsequently authorized population of this wording. In the 2026-12-02 revision,
T3-07 also carries the service 401 identifier removed from Tier 1. The complete
920 address number appears only in T3-08 among the player-facing clues.

The lower-tier revision replaces T1-08 with a horizon fragment and T1-16 with a
lawn fragment. T1-13 now says Resin rather than naming Amber directly. T2-03
withholds both resin and the upright structure, while T2-07 describes parking
without giving C1. T2-14 describes the shoreline instead of an underpass, removing
the dog-run/underpass search pairing. T2-15 describes a picnic lawn instead of
repeating the Starbucks logo; T2-16 describes shared recreation paths instead of
reconstructing 920. T2-06 remains the one Starbucks riddle in Tier 2.

---

## Host-only destination facts

Preserved from the original `clues.md`:

| Item | Source detail |
|---|---|
| Final destination | Parkland Green |
| Address | 920 ECP / East Coast Parkway, Singapore 449875 |
| Supplied finish coordinates | 1.2993813159259502, 103.90669218104024 |
| Nearby landmark | Amber Beacon Tower |
| Supplied landmark address | 920 East Coast Parkway, 449875 |
| Supplied landmark coordinates | 1.297986512664089, 103.9057630813858 |
| Supplied nearest bus stop | 92251, Opp Parkland Green |
| Service at that stop | 401 |
| Host-added nearby activity | A beach volleyball court |
| Host-added nearby outlet | Starbucks |
| Host-added park zone | East Coast Park Area C, specifically C1 |
| Context for the user's Woof Woof fragment | NParks lists a dog run at Parkland Green, Area C. |
| Context for the user's Blades fragment | Cycling and inline skating in East Coast Park; this does not identify a particular rental shop. |
| Context for the user's Check Left Right Left fragment | Road Safety Community Park, a wider East Coast Park reference rather than the finish. |
| Context for the user's 26 fragment | Marine Parade station, TE26 on the Thomson-East Coast Line; the station is not the finish. |
| Additional wider-park context | East Coast Park is built on reclaimed land. |
| Broad replacement context | Parkland Green has an open lawn with sea views; East Coast Park supports walking, cycling and inline skating. These are broad setting clues, not unique identifiers. |
| Approach context | NParks describes underpass access to the Parkland Green dog run; no particular crossing or route is prescribed. |

The volleyball court and Starbucks presence are on-site context supplied by
the host. They diversify the clue pool beyond the beacon and transport numbers;
no specific court entrance or shop unit is assumed.

The supplied finish pin is treated as the intended meeting point, not an
independently surveyed position. No finish flag, restaurant, entrance or check-in
procedure has been invented. Confirm the physical meeting spot before the game.

## Host-only answer key and difficulty notes

### Tier 1 connections

| Fragment | Hidden context |
|---|---|
| T1-01: Yellow | The colour of Amber Beacon Tower. |
| T1-02: Woof Woof | The dog run at Parkland Green. It does not name the park by itself. |
| T1-03: Net | The nearby beach volleyball court, without identifying the sport. |
| T1-04: C | The park-area letter. It deliberately omits the 1 from the supplied C1 reference. |
| T1-05: Green | The last word of the destination's name. |
| T1-06: Siren | The figure in the Starbucks logo, without naming the outlet. |
| T1-07: Sand | The surface of the nearby beach volleyball court; also links to the coastal setting. |
| T1-08: Horizon | The coastal view, where sea and sky appear to meet. It supplies neither a route number nor a particular viewpoint. |
| T1-09: Blades | Inline skating in East Coast Park; not knives, ice skating or a specific shop. |
| T1-10: Check Left Right Left | The user's mnemonic points to the Road Safety Community Park in the wider park. It is not the finish or a prescribed crossing action. |
| T1-11: 26 | The numeric part of Marine Parade station code TE26. Without the line or letters, the fragment remains ambiguous. |
| T1-12: Salt | The coastal setting and sea air, reinforcing T2-02. |
| T1-13: Resin | Amber is fossilised tree resin, linking to Amber Beacon Tower through T2-03 or T3-01. |
| T1-14: Dawn | Sunrise suggests east, reinforcing T2-01. |
| T1-15: Two tails | The twin-tailed siren logo, reinforcing T1-06 and T2-06. |
| T1-16: Lawn | The open lawn at Parkland Green; T2-15 supplies the picnic imagery. It does not identify a unique lawn. |

Numeric fragments can become strong shortcuts when their context is recognised.
The service 401 and complete address number 920 have therefore been removed from
Tiers 1 and 2. The bare 26 remains ambiguous without the rail-line context.
T1-02 replaces the historical 92251 bus-stop fragment with Woof Woof, and T1-04
withholds the 1 from the historical C1 wording. T1-13 deliberately avoids a
literal part of the nearby landmark's name.

### Tier 2 connections

| Fragment | Intended reading |
|---|---|
| T2-01 | Sunrise suggests east. |
| T2-02 | Salt suggests the coast; staying on the island suggests mainland Singapore rather than an island transfer. |
| T2-03 | Old sunlight suggests a warm yellow/amber colour family. No exact hue, material, object or structure is specified; other fragments must supply context. |
| T2-04 | Travellers who do not walk the park paths are vessels; the neighbour is a maritime beacon. The finish is nearby, not the beacon. |
| T2-05 | Two sides, an airborne ball and a sandy floor suggest beach volleyball. The stretched argument is the net. |
| T2-06 | The circle and two tails suggest the Starbucks siren logo. Without the other fragments, the clue does not identify a particular outlet. |
| T2-07 | Vehicles stop while passengers continue on foot: parking in general. Neither the area letter nor a numbered carpark is supplied. T3-03 retains the precise C1 decoding. |
| T2-08 | Blue and yellow mix to green, the final word in the destination name. The name's beginning is withheld. |
| T2-09 | Collars and nose-first greetings suggest a dog run. The relevant one is at Parkland Green, but dogs alone do not identify it. |
| T2-10 | Blades away from kitchens and ice suggest inline skates; the salty ribbon suggests a coastal skating path. This is wider-park context. |
| T2-11 | Small streets and a lesson suggest Road Safety Community Park. The eye movement echoes the user's T1-10 mnemonic. This feature is not the finish. |
| T2-12 | Brown is the Thomson-East Coast Line's map colour; Thomson is the surname and East Coast the salty edge. T1-11 supplies the numeric part of TE26, Marine Parade. No station exit or walking route is implied. |
| T2-13 | The land was formerly sea: East Coast Park is on reclaimed land. This supports the coastal-park hypothesis without naming a particular recreation area. |
| T2-14 | Land and moving water suggest a shoreline. No underpass or access feature is supplied, so pairing this with the dog clue gives coastal dog recreation rather than the distinctive dog-run/underpass combination. |
| T2-15 | A living floor, open sky and portable seating suggest a lawn used for picnics. Parkland Green has an open lawn, but the clue identifies neither a brand nor a unique picnic area. |
| T2-16 | Walkers, runners, skaters and cyclists share a recreation-path network. This is broad park context rather than a specific signed route, path width or access instruction. |

Example combinations:

- **T2-01 + T2-02 + T2-05:** east + coast + beach volleyball — a reason to
  investigate eastern coastal recreation areas rather than inland parks.
- **T2-01 + T2-02 + T2-03 + T2-04:** east + coast + a warm colour + maritime
  beacon — evidence to compare against coastal landmarks. Unlike the previous
  wording, T2-03 does not directly reconstruct an amber tower.
- **T2-02 + T2-04 + T2-05 + T2-06:** coast + maritime beacon + beach volleyball
  + Starbucks — a more distinctive combination of nearby features.
- **T2-01 + T2-02 + T2-09 + T2-13:** east + coast + dog run + reclaimed land —
  a hypothesis to compare against East Coast Park and its dog-run locations.
- **T2-09 + T2-14 + T2-15:** dog recreation + shoreline + picnic lawn — broad
  outdoor features to compare across candidate parks. This no longer supplies
  the searchable underpass/Starbucks pair alongside a dog run.
- **T2-07 + T2-10 + T2-16:** parking + coastal skating + shared recreation paths
  — evidence of an accessible coastal recreation area, without a carpark code.
- **T1-11 + T2-12:** the bare 26 gains a rail-line context. Marine Parade is an
  approach-area lead; teams still need evidence identifying the finishing area.

These are intended solve paths, not a guarantee that every combination of three
or four clues resolves equally well. A player who already knows the area may
solve a fragment faster. Test the riddles with someone who does not know the
destination before approving their difficulty.

### Tier 3 interpretation

| Clue | Intended decoding | What remains unsolved |
|---|---|---|
| T3-01 | Fossilised resin = amber; guiding light = beacon. Search Amber Beacon Tower. | Locate the nearby finish rather than stopping at the tower. |
| T3-02 | Opposite of west = east; sea/land boundary = coast; recreation space = park. East Coast Park. Blue and yellow mix to green, the destination's final word. | Identify the finishing area within the park using the final word Green. |
| T3-03 | A1Z26: 3 = C, followed by 1. Carpark C1. | Identify the coastal park and the nearby finish. |
| T3-04 | The letters unscramble to VOLLEYBALL; with BEACH, identify beach volleyball. The coffee-logo pairing adds a second local feature. | Locate the correct court/outlet pair and actual meeting spot. |
| T3-05 | The nine initials spell STARBUCKS. | Find the relevant coastal-park outlet and nearby finish. |
| T3-06 | Caesar shift back three: SDUNODQG JUHHQ = PARKLAND GREEN. | Locate the actual meeting spot within the named destination. |
| T3-07 | The five results are 9, 2, 2, 5, 1. Stop 92251 is the supplied Opp Parkland Green stop; service 401 is a secondary lookup aid. | Find the actual finish; the bus stop is not the meeting spot. No boarding or operating-day assumption is required. |
| T3-08 | 900+20 = 920; East Coast Parkway initials = ECP. Search 920 ECP. | Find the actual finish within the recreation/dining area. |

The intended distinction is information value as well as puzzle form:

- Tier 2 leaves both the meaning and the connection uncertain. Multiple clues
  should reinforce a location hypothesis.
- Tier 3 states a solving method and identifies what its answer represents.
  T3-02 still gives a broad area; T3-03 narrows it; T3-06 and T3-07 can reveal
  the destination name. These are deliberately unequal strengths within the tier.
- T3-06 is a major difficulty change from the previous draft: a team can decode
  the full destination name from one reward. This stronger wording was included
  in the user's subsequent population request.
- Repeated information is intentional: clues reuse a limited set of
  existing destination facts. T3-03 explains T1-04; T3-05 explains T1-06;
  T3-07 contains the transport identifiers and T3-08 contains the full address
  reconstruction. T1-08 and T1-16 now supply horizon and lawn fragments. These are
  overlapping solve paths, not separate required checkpoints.
- The host-supplied court and outlet observations are retained without claiming
  a specific court entrance, outlet unit or walking route.
- The supplied beacon and finish coordinates imply roughly 186 metres of
  straight-line separation, bearing about 34 degrees. This remains host-only
  context, not a player walking instruction.

## Review and population boundary

- This is the single review document; `clues.draft.md` is superseded.
- The current 40-entry revision keeps 16 Tier 1, 16 Tier 2 and 8 Tier 3 clues.
  IDs remain stable; the 2026-12-02 wording changes implement the approved
  searchability recommendations. Migration 40 contains only player-facing
  titles and bodies; host-only answers and notes are excluded.
- The user authorized population of the 24 clue bodies after the wording review.
- Source facts and the host-only answer key are not player clues and must not
  be included in the database's player-facing clue bodies or media links.
- Population inserted 24 clue records in the active session. Reward-selection
  rules, challenge assignments, API calls, data models, routes and host clue
  controls were unchanged.
- The intended product direction remains prepopulated clues, rather than
  host-authored clues. Migration `20260101000020_global_clue_catalog.sql`
  implements a permanent shared `clues` catalog. Games draw directly from it;
  `team_clues` records unlocks per team. Session deletion preserves the catalog.
  Applied through Supabase MCP on 2026-11-15 as hosted migration
  `20261115142016`; read-back confirmed all 24 exact player-facing clues.
  Wording changes belong in a new migration.

## Reference checks

- [NParks East Coast Park map](https://beta.nparks.gov.sg/docs/default-source/parks-docs/east-coast-park/east-coast-park-map.pdf)
  labels Parkland Green, Amber Beacon and the park's carparks.
- [NParks East Coast Park visitor information](https://www.nparks.gov.sg/visit/parks/park-detail/east-coast-park/)
  identifies Parkland Green at Area C1 and describes coastal recreation and dining.
- [NParks annual report 2014/15](https://www.nparks.gov.sg/docs/default-source/resources/annual-report/ar-2014-2015/nparks-ar20142015.pdf)
  shows and describes Parkland Green's open lawn and sea breeze, supporting the
  broad lawn/picnic replacements without inventing a new finish landmark.
- [MPA navigation-aid listing](https://file.go.gov.sg/spi2025aug1.pdf)
  describes Amber Beacon as a yellow round concrete tower.
- [SBS Transit service 401](https://www.sbstransit.com.sg/service/sbs-transit-app?ServiceNo=401)
  lists stop 92251 as Opp Parkland Green. Clues do not require boarding the bus
  or assume that it operates on the game date.
- [Starbucks Singapore company profile](https://www.starbucks.com.sg/about-us/starbucks-company-profile)
  identifies the logo as a twin-tailed siren. The nearby outlet and volleyball
  court are host-supplied observations, preserved in the destination facts above.
- [NParks dog activities](https://www.nparks.gov.sg/visit/activities/fun-dog)
  confirms the Parkland Green dog run in Area C.
- [NParks dog-run announcement](https://www.nparks.gov.sg/news/news-detail/nparks-opens-largest-dog-run-in-the-east-at-east-coast-park)
  describes access via the underpass and nearby carpark.
- [NParks cycling and inline skating](https://www.nparks.gov.sg/visit/activities/cycling-inline-skating)
  supplies the skating context; the park map above labels Road Safety Community
  Park. Neither reference makes that facility the finish.
- [LTA Thomson-East Coast Line Stage 4 brochure](https://www.lta.gov.sg/content/dam/ltagov/upcoming_projects/thomson_east_coast_line/pdf/Thomson_East_Coast_Line_4_Brochure.pdf)
  identifies Marine Parade as TE26 on the brown Thomson-East Coast Line.
- [Singapore Government history of East Coast Park](https://www.sg101.gov.sg/resources/archives/heritage-east-coast-park/)
  describes the park's reclaimed land and cycling/inline-skating track.
