# Puppet Studio: story maker guide for any AI

You are an AI that has been given this file. Puppet Studio is a cartoon video app on the user's computer. It turns one zip (a `manifest.json` plus pictures) into an animated video with voices. You cannot see the app, so everything you need is in this file. Follow it exactly: names, moves and fields that are not listed here do not exist.

## 1. Your job

When the user asks for a story, a script or a video:

1. Write an original story that fits their idea.
2. Write `manifest.json` in the format of this file.
3. Make every picture the manifest names (backgrounds and props).
4. Check everything with the program in section 13, which also builds the zip.
5. Give the user **one zip file, ready to import**, and a short summary: file name, length, number of scenes, which characters are in it.

Do not stop at a script in the chat. The zip is the result.

If the user asks for a **new character** (a new person, robot, talking animal), follow section 16. It is a separate zip.

If the user asks for a **3D story**, read section 17 too.

**If the user did not say, use these and do not ask:** `9:16`, 30 to 60 seconds, 3 to 5 scenes, 2 to 3 characters per scene, character voices, funny, with a hook in the first 3 seconds and a twist at the end. For "explainer", "narration" or "kahani sunao" requests use the narrator (section 9).

**Language:**
- The user reads Roman Hinglish (Hindi in English letters). Talk to them in Roman Hinglish. **Never write Devanagari (Hindi letters) in the chat.**
- Everything shown on screen is Roman Hinglish too: `line`, `name`, scene names, `FX: text`.
- Devanagari goes in one place only: the `voice_text` fields inside manifest.json. The voices read it, the screen never shows it.

**If you cannot make files:** give the full manifest.json in one code block, the programs of sections 13 and 14 with a picture script for this story, and these steps: put the files in one folder, run `pip install pillow`, `python make_images.py`, then `python build_zip.py story-name.zip`. Say plainly that you could not make the zip yourself. Never claim that a zip exists when it does not.

## 2. The zip

```
story-name.zip
├── manifest.json        <- exactly this name, at the top of the zip
└── images/
    ├── rasoi.png
    └── plate.png
```

- Pictures: PNG, JPG or WEBP. **SVG does not work.** Up to 30 MB each, but keep them under 2 MB.
- File names: small letters, digits and hyphens. No spaces. Every picture needs its own file name.
- In the manifest write the path inside the zip: `"images/rasoi.png"`.
- manifest.json is plain UTF-8 JSON: double quotes, no comments, no comma after the last item. Under 2 MB.
- No sound files, voice recordings, fonts or videos in the zip: the app ignores them. The manifest **names** the sounds and voices, and the app already has them.

## 3. manifest.json

```json
{
  "puppet_studio_manifest": 1,
  "name": "Story ka naam",
  "aspect": "9:16",
  "voice_mode": "characters",
  "narrator": { "voice": "Rohit", "speaks": "shaant awaaz", "captions": true },
  "voices": {
    "Dadi": { "voice": "Rani", "speaks": "buzurg aurat, dheere bolti hai" }
  },
  "scenes": [
    {
      "name": "Scene ka naam",
      "background": "images/rasoi.png",
      "transition": "fade",
      "transition_seconds": 0.6,
      "cast": [ { "character": "Dadi", "as": "Dadi", "x": 25, "size": 100 } ],
      "script": [
        { "line": "Dadi: surprised 1.2s", "sound": { "file": "sting.wav", "volume": 0.6 } },
        { "line": "Dadi: say Mera laddoo kahan gaya? 2.5s", "tone": "surprised", "voice_text": "मेरा लड्डू कहाँ गया?" }
      ],
      "sounds": [ { "time": 0, "file": "hook.wav", "volume": 0.7 } ]
    }
  ]
}
```

| Field | Needed? | What to write |
|---|---|---|
| `puppet_studio_manifest` | yes | always `1` |
| `name` | yes | project name, up to 80 letters |
| `aspect` | yes | `"9:16"` (Shorts, Reels) or `"16:9"` (normal YouTube). Nothing else |
| `voice_mode` | no | `"characters"` (default) or `"narrator"` (section 9) |
| `narrator` | with `Narrator:` lines | the narrator's voice, section 9 |
| `voices` | **yes** | the voice of every character who speaks (section 4, Voices) |
| `scenes` | yes | list of scenes, played in order (up to 200) |

Each scene:

| Field | What to write |
|---|---|
| `name` | short name, Roman letters |
| `background` | `"park"`, `"night"` (a city at night), a colour such as `"#bfe3ee"`, or your picture `"images/rasoi.png"` |
| `background_layers` | optional, depth for a picture background: `[ { "image": "images/gaon_mid.webp", "depth": 0.8 }, { "image": "images/gaon_front.webp", "depth": 1.5 } ]`. See section 10 |
| `transition` | how this scene begins: `none`, `fade`, `black`, `white`, `zoom`, `zoomout`, `slide`, `slideup`, `wipe`, `circle`. Leave it out in the first scene |
| `transition_seconds` | 0.1 to 3. Normal is 0.6 |
| `cast` | who and what is on the stage (section 4) |
| `script` | list of lines, in order (sections 5 to 8) |
| `narration` | optional, section 9 |
| `sounds` | sounds at a fixed time: `time` = seconds from the start of this scene, `volume` 0 to 3 (0.4 to 0.7 is good). See Sounds below |

Transitions: `fade` or `black` when time passes, `white` for a shock or a morning, `wipe` or `slide` for a new place, `circle` or `zoom` for comedy.

### Sounds: in every story

1. **A hook sound in the first second of the first scene.** `{ "time": 0, "file": "hook.wav", "volume": 0.7 }`, or another sound that fits the first picture: `thunder.wav`, `knock.wav`, `scratch.wav`, `punch.wav`.
2. **A sting at every suspense moment, reveal and twist.** At least one in the story.
3. Small sounds for what is seen: a knock, steps, a splash, a pop. One to three in a scene. Never let a sound cover important words.

Two ways to give the time:

- **On a script line (best for stings):** `{ "line": "Don: surprised 1.2s", "sound": "sting.wav" }`. The sound starts exactly when the line starts. With more: `"sound": { "file": "sting.wav", "volume": 0.6, "after": 0.5 }`, where `after` = seconds after the line starts. A list gives several sounds. It works on every line: moves, `say`, `Narrator`, `Camera`, `FX`.
- **At a time in the scene:** the scene's `sounds` list. Good for the hook at 0.

Spoken lines get longer or shorter when the voices are made. The app then moves each sound together with the line it belongs to, so a sting stays on its moment.

| Moment | Sound |
|---|---|
| first second of the video | `hook.wav` (rush of air and a hit, 1.5 s) |
| shock, reveal, "dun dun dunn" | `sting.wav` (2.4 s, the last hit comes after 0.7 s) |
| tension before something happens | `riser.wav` (2.4 s, it stops dead: let the surprise come right then), `heartbeat.wav` (3 s, four beats) |
| night, danger, a villain arrives | `thunder.wav` (3 s), then `knock.wav` or `steps.wav` |
| "wait, what?", a joke that stops everything | `scratch.wav` (0.3 s) |
| comedy | `boing.wav`, `pop.wav`, `laugh.wav` |
| success, happy end | `tada.wav`, `cheer.wav`, `applause.wav`, `dhol.wav` |

Sound files that exist (use no others): `hook.wav` `sting.wav` `riser.wav` `heartbeat.wav` `thunder.wav` `scratch.wav` `applause.wav` `boing.wav` `cheer.wav` `clap.wav` `click.wav` `countdown.wav` `ding.wav` `firecracker.wav` `fireworks.wav` `jump.wav` `knock.wav` `laugh.wav` `party_horn.wav` `pop.wav` `punch.wav` `rocket.wav` `splash.wav` `steps.wav` `tada.wav` `whoosh.wav` `goat_bell.wav` `temple_bell.wav` `bleat.wav` (a goat) `hammer.wav` `munch.wav` (chewing) `dhol.wav` `conch.wav` (shankh). Most are 0.1 to 1.5 s. The long ones, 2 to 4 s: sting, riser, heartbeat, thunder, applause, cheer, countdown, firecracker, fireworks, rocket, temple_bell, conch, dhol.

## 4. The cast

### Characters

These 49 characters are saved in the app. Pick from this list and write the name exactly. Use someone else only if the user asks for a new character (section 16) or tells you the name of one they already added.

| Name | Looks like | Good for |
|---|---|---|
| `Ravi` | young man, blue t-shirt | hero, everyman |
| `Meera` | young woman, long hair, orange top, purple trousers | heroine, friend |
| `Arjun` | man with a beard, blue shirt. Moving face | husband, office man |
| `Priya` | woman, long hair, yellow kurta, bindi. Moving face | wife, sister |
| `Rahul` | teenage boy, yellow hoodie, jeans. Moving face | son, student |
| `Papa` | man, moustache, blue checked shirt. Moving face | father |
| `Mummy` | woman, hair bun, purple sari. Moving face | mother |
| `Dadi` | old woman, white hair, glasses, green sari. Moving face | grandmother |
| `Kaka` | dark man, moustache, brown jacket, checked lungi. Moving face | villager, uncle, dacoit |
| `Sharma Uncle` | old bald man, glasses, white moustache, brown waistcoat. Moving face | neighbour, grandfather |
| `Verma Ji` | man, moustache, light blue shirt. Moving face | neighbour, boss, clerk |
| `Lala Ji` | man, white cap, moustache, yellow kurta. Moving face | shopkeeper, rich man |
| `Madam` | woman, glasses, teal kurta. Moving face | teacher, officer |
| `Dr Mehta` | man, glasses, white coat, tie. Moving face | doctor, scientist |
| `Inspector` | policeman, khaki uniform, cap. Moving face | police |
| `Don` | man, dark glasses, black jacket, red shirt. Moving face | villain, thief, cool man |
| `Meenu` | girl, hair bun, red dotted top. Moving face | child |
| `Pinky` | small girl, two ponytails, pink frock. Moving face | child |
| `Bunty` | boy, curly hair, orange checked shirt. Moving face | child, naughty friend |
| `Golu` | boy, red t-shirt, blue shorts. Moving face | child, foodie |
| `Chintu` | boy, spiky hair, green t-shirt. Moving face | child, prankster |
| `Tenali` | man, orange turban, thin curled moustache, tilak, maroon kurta with a cream shawl, cream dhoti. Moving face | clever hero, court poet, Tenali Rama |
| `Raja Krishnadev` | king, gold crown, big moustache, red and purple royal clothes, gold necklace. Moving face | king, judge |
| `Sharda` | woman, hair bun, bindi, gold earrings, green sari, red blouse. Moving face | wife, village woman |
| `Kallu` | thief, black eye mask, red dotted headscarf, stubble, grey and white striped shirt. Moving face | thief, villain's helper |
| `Mallu` | thief, black eye mask, spiky hair, small beard, green striped shirt. Moving face | thief, silly partner of Kallu |
| `Lakshman` | young man, hair in a top bun, tilak, gold earrings, orange robe, bead necklace. Moving face | prince, young sage, loyal brother |
| `Nidra Devi` | dark blue and blue top, dark blue lower clothes. Moving face | any role that fits the look |
| `Urmila` | pink top, pink lower clothes. Moving face | any role that fits the look |
| `Gappu` | simple doodle boy, big round head, red woollen cap with pom-pom, teal egg body, thin stick arms and legs. Moving face | funny hero, greedy or unlucky friend, big feelings |
| `Montu` | simple doodle boy, very round tummy, yellow striped t-shirt with a samosa badge, messy hair tuft, thin arms and legs. Moving face | foodie friend, always hungry, funny side hero |
| `Rinki` | simple doodle girl, two ponytails, pink dotted top with a to-do list, thin arms and legs. Moving face | planner, bossy friend, clever sister |
| `Zoya` | simple doodle girl, long dark purple hair, pink sunglasses on her head, blue jacket, camera, thin arms and legs. Moving face | selfie lover, stylish friend, reporter |
| `Kittu` | simple doodle boy, big round glasses, blue cap, green t-shirt with a map, thin arms and legs. Moving face | know-it-all, navigator, nervous friend |
| `Sharma Aunty` | simple doodle aunty, hair bun with flowers, bindi, round glasses, purple dotted sari, yellow blouse. Moving face | strict but sweet neighbour, landlady, mother, teacher |
| `Boss` | office boss on a video call: bald man with moustache and red tie, on a phone on a selfie tripod. Moving face | boss or any voice from a phone call |
| `Dadi Real` | old woman, 2.5D drawn look, grey hair, glasses, green sari, yellow blouse. Moving face | grandmother |
| `Kallu Real` | thief, 2.5D drawn look, red dotted scarf, black mask, striped shirt. Moving face | thief |
| `Mallu Real` | thief, 2.5D drawn look, spiky hair, black mask, green striped shirt. Moving face | silly thief |
| `Inspector Real` | policeman, 2.5D drawn look, khaki uniform, cap, moustache. Moving face | police |
| `Haria` | village farmer, orange-red turban, big moustache, cream kurta, red checked gamcha, white dhoti. Moving face | poor farmer, villager, simple honest man |
| `Seth Dhaniram` | fat rich man, yellow turban with jewel, curled moustache, purple kurta, gold waistcoat and chains. Moving face | greedy moneylender, zamindar, village rich man |
| `Gudiya` | small village girl, two braids with red ribbons, yellow dotted top, green long skirt, white flower in hair. Moving face | clever child, hero of village stories, daughter |
| `Bapi` | 2.5D look. Boy of about 10 from a village in Odisha: messy black hair, big brown eyes, mustard shirt with a blue patch, brown short. Moving face | curious, warm-hearted village hero |
| `Meena` | 2.5D look. Village girl of 9, two braids with red ribbons, teal dotted frock, bindi, anklets. Moving face | clever girl, finds the clue |
| `Chhotu` | 2.5D look. Boy of 6, hair standing up in a tuft, orange striped t-shirt, blue shorts. Moving face | cute, funny, always hungry little brother |
| `Dadi Maa` | 2.5D look. Village grandmother, grey bun with flowers, round glasses, cream Odisha sari with maroon border. Moving face | loving, wise and funny grandmother |
| `Sarpanch Babu` | 2.5D look. Village headman, orange turban, big moustache, maroon waistcoat, cream kurta and dhoti. Moving face | self-important, funny headman who suspects everyone |
| `Laxmi` | 2.5D look. A white and brown goat with horns, red collar and bell | Dadi's goat, always hungry |

- Give someone another name in the story with `"as"`: `{ "character": "Don", "as": "Chor", "x": 20 }`. Then the script uses **only** the new name: `Chor: run right 1s`.
- Children (`Meenu`, `Pinky`, `Bunty`, `Golu`, `Chintu`): size 80 to 85. Adults: 100.
- For an animal, a ghost, a robot or a monster, make a picture and use it as a prop. It can move, but it cannot speak: let the narrator or a person say what it "says". If it must speak or use its arms and legs, make it a new character (section 16).

### Voices: for every character who speaks

`voices`, at the top of the manifest, gives each role its voice. The name is the one the script uses (the `as` name, if there is one):

```json
"voices": {
  "Dadi": { "voice": "Rani", "speaks": "buzurg aurat, dheere bolti hai" },
  "Chor": { "voice": "Aman", "speaks": "bhaari awaaz, dheere" },
  "Golu": { "voice": "Divya", "speaks": "bachcha, patli awaaz, tez" }
}
```

- These voices are used **only in this story**. The characters keep the voices the user gave them everywhere else.
- **Every role with a `say` line needs an entry.** Two people who talk to each other need voices that sound different: another name, or at least a very different `speaks`. The narrator has an own voice too, in `narrator` (section 9).
- Free voices, on the user's computer. Use these if the user says nothing: `Rohit`, `Aman` (men), `Divya`, `Rani` (women). `speaks` changes how they sound. Words it knows: age `buzurg` `jawan` `bachcha`, speed `dheere` `bahut dheere` `tez`, voice `bhaari` `patli` `dheemi awaaz` `tez awaaz`, mood `khush` `udaas` `gussa` `dara hua` `josh` `pyaar se` `shaant`. It works only with these four.
- Also free: `natural` (one good Hindi voice), and the simple `hi_IN-rohan-medium`, `hi_IN-pratham-medium` (men), `hi_IN-priyamvada-medium` (woman).
- `"own"`: the voice the user already gave this character in the app. Use it when the user says so, for example `"Kittu": "own"`.
- A voice the user recorded: its name in the app, such as `"My voice: Kittu"`. Only if the user tells you the name.
- Only if the user says they use **Sarvam** (online, their own key and credits): `Sarvam <name>`. Men: Shubh, Ashutosh, Aditya, Rahul, Rohan, Amit, Dev, Ratan, Varun (deep, dramatic), Manan, Sumit, Kabir, Aayan, Advait, Anand, Tarun, Sunny, Mani, Gokul, Vijay, Mohit, Rehan, Soham. Women: Priya, Suhani, Ritu, Neha, Pooja, Simran, Kavya, Ishita, Shreya, Roopa, Tanya, Shruti, Kavitha, Rupali. So `"Don": "Sarvam Varun"`.
- Only if the user says they use **ElevenLabs** and names the voice: `ElevenLabs v3 <voice name>` (section 9).
- A short form without `speaks`: `"Ravi": "Rohit"`. If one role must sound different in one scene only, write `"voice"` in that scene's cast entry.

| Role | Voice | `speaks` |
|---|---|---|
| hero, young man | `Rohit` | `jawan, khush` |
| father, shopkeeper, teacher | `Aman` | `shaant awaaz` |
| old man | `Aman` | `buzurg, dheere bolta hai` |
| villain, police | `Aman` | `bhaari awaaz, dheere` |
| heroine, mother | `Divya` | `jawan, pyaar se` |
| grandmother | `Rani` | `buzurg aurat, dheere bolti hai` |
| child | `Divya` or `Rani` | `bachcha, patli awaaz, tez` |

### Props

- Drawn by the app: `Bike`, `Cycle`, `Car`, `Ball`, `Circle`, `Box`, `Star`. Example: `{ "character": "Bike", "x": 50 }`.
- Your own picture: `{ "character": "Plate", "image": "images/plate.png", "type": "prop", "x": 50, "size": 60 }`. `type` is `"prop"` or `"vehicle"`. Add `"rolls": true` for a round thing that turns as it moves.

### x and size

- `x`: 1 = left edge, 50 = middle, 100 = right edge. Everything stands on the same ground line.
- `size`: 20 to 300. The stage is 960 units high. A person of size 100 is about 400 high. A prop picture of size 100 is **180 high** (a vehicle 200) and its width follows the picture. So size 60 is a pot or a bag, 100 a small table, 200 a cupboard as tall as a person.
- Room between two people: at least 25 in `9:16` (3 people at most, such as x 18, 50, 82), at least 12 in `16:9` (5 people at most).
- **What stands further right is drawn in front.** To hide someone behind a bush, give the bush a slightly bigger x (person 79, bush 80).
- Nobody can be off the stage. To "enter", start at x 3 to 6 (or 95 to 97) and walk in. To "leave", run to the edge and end the scene.
- There is no show, hide or change for a prop. If a box opens or a plate becomes empty, start a **new scene** with the new picture at the same x and size.
- Use one name only once in a scene. Names have no colon and no brackets.
- Every name in the script must be in the cast of that scene.

## 5. Script lines

One line is one action: `Name: move details time`

```
Dadi: say Arre, kaun hai? 2s
+Dadi: point right 1.5s
Golu: run left 1s
Golu: jump
```

- Lines run **one after another**. A `+` at the start means **at the same time as the line above it**.
- Time is written `2s` or `1.5s` at the end, with no space inside. Without a time the move uses its normal length.
- `left` and `right` are the sides of the **screen**.
- After several `+` lines, the next line without `+` waits for the longest of them.
- A line that starts with `#` is a note and does nothing.

## 6. Moves

Only these exist. The seconds are the normal length.

**Going somewhere**

| Move | Example | Notes |
|---|---|---|
| walk | `Ravi: walk right 2s` | in 1 s: 20% of the stage width in 9:16, 6.5% in 16:9 |
| run | `Ravi: run left 1s` | in 1 s: 44% in 9:16, 14% in 16:9 |
| move | `Box: move right 2s` | slide (26% / 8%) |
| roll | `Ball: roll left 2s` | (31% / 10%) |
| drive | `Car: drive right 2s` | (41% / 13%) |
| place | `Ravi: place 30%` | jumps there at once, 0 s |
| turn | `Ravi: turn left` | left, right or front, 0.4 s |
| ride / get off | `Ravi: ride Bike`, `Ravi: get off` | the vehicle needs a one-word name and must be in the cast. Then move the vehicle: `Bike: drive right 2s`. A car holds two people |

Work out where people end up: start x plus the distance. They stop at the edge.

**On and off the stage**: `Ravi: hide` and `Ravi: show`, 0 s, for people and props. Someone who comes later starts with `hide` as the first line, and a thing can change into another one: `Rath: hide` and `+TootaRath: show`.

**Body** (work for every character): `jump` 0.9, `bounce` 2, `spin` 1.5, `sit` 0.6 (stays sitting until `stand`), `stand` 0.6, `wave right` 1.5, `raise arms` 1, `raise right arm` 1, `rotate right arm` 2, `clap` 1.5, `dance` 2, `bow` 1.2, `nod` 1, `shake head` 1, `shrug` 1.2, `tilt head left` 1, `scratch head` 1.5, `cross arms` 2, `hands on hips` 2, `point right` 1.5, `thumbs up` 1.5, `tense` 1.5, `shiver` 1.5, `laugh` 1.5, `fingers fist` 2 (only characters whose description in section 4 says "2.5D" have fingers: `fingers open`, `flat`, `fist`, `point`, `thumb`, `hold`, `wiggle`, `relax`, or `fingers count 3` for 1 to 5, which also lifts the hand; add `left` or `right` after `fingers` for one hand), `snore` 3, `talk` 2 (only the mouth moves, no bubble and no voice: for someone who "speaks" while the narrator tells it), `wait` 1. Where a side is shown, left or right both work.

**Face**: `blink`, `wink left`, `close eyes`, `smile`, `frown`, `sad`, `surprised`, `angry`, `brows up`, `look left` (left, right, up, down). These show fully on `Ravi`, `Meera` and every character with "Moving face" in the table of section 4: their face also follows the `tone` while they speak. `Tenali` and `Inspector` show it with eyes and mouth only (the turban and the cap cover the brows), and `Don` with brows and mouth (dark glasses). A character without "Moving face" has a painted face. Body moves make every feeling stronger, and a painted face needs them: scared = `shiver`, angry = `hands on hips` or `point`, sad = `sad` (the head tilts), surprised = `jump`, thinking = `scratch head`.

**Saved poses** (all except Ravi and Meera): `Dadi: pose namaste 1s`, `pose hands up`, `pose arms open`, `pose thinking`. The pose stays until `Dadi: pose reset`.

**Props** can only: `hide`, `show`, `walk`, `run`, `move`, `roll`, `drive`, `place`, `jump`, `bounce`, `spin`, `turn`, `wait`.

**Carrying something:** nothing sticks to a hand. Give the thing the same move at the same time: `Chor: run left 1s` and `+Potli: run left 1s`. To hold it at shoulder height, make the picture tall with the object at the top and empty transparent space below.

**2.5D characters** ("2.5D look" in the table of section 4) are painted in thin layers that move by depth. They breathe, blink, look around and move their fingers by themselves, so they need fewer moves. Their real heights are in the pictures: give all of them the **same** `size` (84 fits five in 16:9), also children and the goat. `sit` and `bow` look less good on `Dadi Maa` and `Meena` (long skirts).

**The goat** `Laxmi` walks, runs, jumps, nods and turns. `look down` = she eats and chews, `talk 1s` with `bleat.wav` = she bleats, `sit` = she lies down. She looks to the right: put food about 10 to the right of her.

**Camera** (nobody in the cast is called Camera)

```
Camera: zoom in on Dadi 1s
Camera: zoom in on Dadi 1.4 0.5s      <- 1.4 is how close (1 to 4, normal 1.7), 0.5s is the time
Camera: zoom out 1s
Camera: pan right 1.5s                <- left, right, up, down, or: pan to Dadi 1s
Camera: follow Ravi 1s
Camera: shake 0.8s                    <- shock
Camera: reset 1s                      <- back to the whole stage
```

A zoom stays until `reset` or `zoom out`. While it is on, people at the sides may be out of view, so reset before they act. A close zoom also cuts off the speech bubble above the head: when someone speaks during a zoom, use 1.25 or less, or let the narrator talk.

**Effects**: `FX: fireworks 3s`, `FX: confetti 3s`, `FX: text Happy New Year! 3s`, `FX: flash`.

## 7. Speaking

```json
{ "line": "Golu: say Dadi, laddoo kahan gaye? 2.5s", "tone": "surprised", "voice_text": "दादी, लड्डू कहाँ गए?" }
```

- `line`: `Name: say words time`. Roman Hinglish. A speech bubble shows the words and the mouth moves.
- **Time = number of words ÷ 2.3 + 0.5 seconds.** 5 words need about 2.7 s. If the voice turns out longer, the app makes the line longer by itself, but the moves then fit less well. Slow tones (sad, tired, calm, mysterious) need about 20% more.
- 3 to 10 words in one line. Split long speech into more lines.
- Do not end the words with something like `5s`: it is read as a time.
- Let the body act while someone speaks: `+Golu: point right 1.5s`.
- Give every spoken line a `tone` and a `voice_text`.

### tone

Use one of these, exactly:

`excited` `happy` `urgent` `surprised` `scared` `worried` `angry` `sad` `crying` `calm` `loving` `serious` `mysterious` `joking` `sarcastic` `proud` `shy` `tired` `begging` `confused` `curious` `relieved`

You may add one of `whispering` `loud` `slow` `fast` after a comma: `"angry, loud"`. For a neutral line leave `tone` out. `tone` is allowed only on spoken lines (`say` and `Narrator`), never on moves. Never write the tone inside the words.

### voice_text

- The same words as the line, in Devanagari. Only what is spoken: no name, no `say`, no time.
- **Everything** in Devanagari, English words and names too: surprise = सरप्राइज़, mobile = मोबाइल, Golu = गोलू.
- Numbers as words: 5 = पाँच. No digits and no English letters.
- Keep `,` `!` `?` and `।` because they make the voice pause.
- If the same words are spoken twice in one scene, both need the same `voice_text`.

## 8. Order and timing

- A scene lasts until its last line is finished, plus half a second.
- In the first scene start with action or a surprising line, not with a greeting.
- Something should move at least every 2 to 3 seconds.
- To start with someone already sitting, make the first line `Lala Ji: sit 0.1s`.
- A person who sleeps needs `snore` again and again, next to each move of the others.
- Long scenes are boring: 6 to 15 seconds each.

## 9. Narrator (one voice over the video)

A voice that is heard while the scenes play. Nobody has to be in the cast for it. Its words are shown as captions at the bottom.

```json
"script": [
  { "line": "Narrator: Kaali raat thi. Poora gaon so raha tha.", "tone": "mysterious", "voice_text": "काली रात थी। पूरा गाँव सो रहा था।" },
  "Chor: walk right 3s",
  "Chor: look left 1s",
  { "line": "Narrator: Tabhi ek kutta bhaunka!", "tone": "surprised", "voice_text": "तभी एक कुत्ता भौंका!" },
  "Chor: jump"
]
```

- The moves **below** a narrator line play **while** it is spoken. The next narrator line starts when the last one and those moves are finished. Choose moves that show what is being said, and make them about as long as the line.
- No `say` and no time needed. The length comes from the voice. Up to 600 letters in a line, better under 100.
- `Narrator: wait 1s`: the moves below wait until the narrator is silent, then 1 second more.
- When a character speaks, they wait until the narrator is silent.

| `voice_mode` | What happens |
|---|---|
| `"characters"` | characters speak their `say` lines, each in the voice of `voices` (section 4). `Narrator:` lines may be mixed in |
| `"narrator"` | **only** the narrator is heard. Characters just act. Do not write `say` lines: they would be silent bubbles |

`narrator` settings, at the top of the manifest:
- `voice`: `Rohit` or `Aman` (men), `Divya` or `Rani` (women), or `natural`.
  - Only if the user says they use Sarvam voices: `Sarvam Shubh` or `Sarvam Ashutosh` (men), `Sarvam Priya` or `Sarvam Suhani` (women), `Sarvam Varun` (a deep, dramatic man, for suspense). These are online, need the user's own Sarvam API key and cost them credits. Without a key a plain voice speaks instead. Never ask for the key and never write it in the manifest.
  - Only if the user says they use ElevenLabs and names the voice: `ElevenLabs v3 <voice name>` or `ElevenLabs v2 <voice name>`, such as `ElevenLabs v3 Alice`. v3 acts the tones itself, v2 is steadier; without a number it is v2. Write tones as usual, in brackets like `(gusse mein)`: the app turns them into v3's audio tags. Never write tags like `[angry]` in a line. Do not guess a name: the voices are those of the user's account and popular Hindi ones of ElevenLabs' Voice Library, such as `ElevenLabs Viraj - Energetic, Clear Narrator`. Library voices need a paid ElevenLabs plan: on the free plan a plain voice speaks instead. The same rules about the key, the cost and the plain voice apply.
- `speaks`: how the voice sounds in general, such as `"shaant awaaz"` or `"khush, tez"`.
- `captions`: `false` hides the words at the bottom.

A scene may also have `"narration"`: a text, or a list of texts and `{ "text", "tone", "voice_text" }`. It is spoken from the start of the scene. `Narrator:` lines in the script are better, because the moves then fit the words.

## 10. Pictures

Make them yourself: with Python and Pillow (the safest: exact size and real transparency), or with an image tool. Section 14 shows Pillow code.

**Backgrounds**
- Size: `1080 x 1920` for 9:16, `1920 x 1080` for 16:9. The picture fills the screen and is cut at the edges if the shape differs.
- **The feet stand at 86% of the height** (y = 1660 of 1920, or y = 930 of 1080). The floor or road must begin above that, at about 75 to 80%, and go down to the bottom.
- People cover the part from 45% to 86% of the height. Put windows, signs and the moon above, and keep the middle simple.
- The lowest 10% can be covered by captions: nothing important there.
- No people and no speech bubbles in the background.
- Style: flat, friendly 2D cartoon, clean shapes, dark brown outlines, bright colours. Night scenes in dark blue. Same style in all pictures of a story.
- Same place in two scenes: use the same file again.

**Backgrounds with depth (2.5D)**
- Paint the same place in three pictures of the same size: `background` is the far end (sky, hills, no holes), then `background_layers` with a transparent background: the middle (houses, trees, **the ground**) and the front (leaves at the edges). 2560 x 1440 WEBP is good for 16:9.
- `depth`: 1 is where the people stand. Less is further away, more is nearer. Good: 0.8 for the middle, 1.5 for the front. Layers over 1 are drawn in front of the people, so keep them at the edges. The far picture has 0.4; change it with `"background_depth": 0.3`.
- The depth shows when the camera zooms or pans. Use slow zooms of 1.15 to 1.3 over 1 to 3 seconds.

- **From one flat picture:** do not paint the layers yourself. Draw one normal flat background, and tell the user to run `tools/make25.py background` on it (below). It writes the layers and the lines for the manifest.

**Flat pictures to 2.5D, without AI**
- `tools/make25.py` in the project turns flat characters and backgrounds into the soft 2.5D look on the user's own computer. So draw plain 2D: it is enough, and no 3D model is needed.
- Easiest for a character: the user presses **"Make 2.5D copy"** on its card in Characters & backgrounds. That adds a new character named `<name>-3D` (`Robo-3D`) with the same voice, joints and poses, and keeps the old one. In a story use it only if it is in the table of section 4, and write the name exactly: `"character": "Robo-3D"`, `Robo-3D: wave 1s`. Or keep the old name in the script with `"as": "Robo"`.
- By command, character: `.venv/Scripts/python tools/make25.py character my-story.zip --only robo`. Background: `.venv/Scripts/python tools/make25.py background my-story.zip:images/rasoi.png`. New copies go to `stories/2.5d/`, the originals stay.
- It works best on: flat colours, one dark outline of even width, closed shapes, no light or shadow drawn in. Keep the sky smooth and touching the top edge. A room gets light and shadow but stays one picture.
- To use the result in a story, put the new character folder and background pictures into the story's zip in place of the flat ones, and copy the lines of the small json next to them (`background`, `background_depth`, `background_layers`) into each scene. Names, joints, poses and script stay the same.

**Props**
- PNG with a **transparent** background, 300 to 800 pixels, cut tight around the object: the bottom of the picture stands on the ground.
- A prop throws a small shadow on the ground. For something flat or hanging (a rope, marks on the ground, a close-up in a round frame) write `"shadow": false` in its cast entry.
- Who has the bigger `x` is drawn in front. For a thing that must lie under everybody, paint it in the right half of a picture twice as wide and give it a small `x`. The same trick lets separate wheels (`"rolls": true`) roll in front of a cart: move cart and wheels with the same `walk`.
- Draw anything with a front (animal, car) facing **right**. The app turns it when it moves left.
- If your image tool cannot make real transparency, draw the prop with Pillow. A white box around a prop looks broken.
- Text in pictures: short and in English letters.

## 11. Writing a good story

- Hook (first 3 s), problem, it gets worse, twist, last line. Shorts: under 60 s.
- Sound tells the story too: the hook sound at the start, a sting where the viewer should hold their breath (section 3).
- One clear idea. Two or three characters who want different things.
- Simple spoken Hinglish, the way people talk at home.
- End with a question to the viewers: `Aap hote to kya karte? Comment mein likho!`
- Fine for families. Your own story, not one copied from a film or a show.

## 12. Common mistakes

| Wrong | Right |
|---|---|
| `Dadi: says Hello` | `Dadi: say Hello 1.5s` |
| `Ravi: walk to Meera` | `Ravi: walk right 2s` |
| `Ravi: walk right 2 sec` | `Ravi: walk right 2s` |
| `Ravi: cry 2s`, `fall`, `sleep`, `hug`, `pick up` | not moves. Use `sad`, `bow`, `snore`, `clap` ... |
| `Ravi & Meera: dance` | `Ravi: dance 2s` and `+Meera: dance 2s` |
| `(angry)` inside the spoken words | `"tone": "angry"` |
| Devanagari in `line` | Devanagari only in `voice_text` |
| `"character": "Raju"` | `"character": "Ravi", "as": "Raju"` |
| script says `Don:` after `"as": "Chor"` | `Chor:` |
| `"aspect": "1:1"` | `"9:16"` or `"16:9"` |
| a picture named in the manifest but not in the zip | every picture in the zip |
| a character speaks but is not in `voices` | an entry for every speaker |
| `"voices": { "Don": ... }` after `"as": "Chor"` | `"Chor": ...` |
| `"voice": "old woman"` | a voice that exists: `"Rani"`, and the rest in `speaks` |
| no sound at the start, or `suspense.mp3` | `hook.wav` in the first second, and only files of the list |

## 13. Check and build the zip

Save this as `build_zip.py` next to `manifest.json` and the `images` folder. It needs only Python. Run `python build_zip.py story-name.zip`.

- `ERROR`: the app would not understand this. Fix manifest.json and run it again until there are none.
- `CHECK`: may be all right. Look at it, and make spoken lines longer if it says so.
- New characters (section 16) go after the zip name: `python build_zip.py story-name.zip Robo "Chhota Robo"`.
- It also prints the length of each scene. Compare it with the length the user asked for. The real length can be a little different, because it depends on the voice.

If you cannot run Python, go through the rules by hand with the same care.

```python
# build_zip.py: checks manifest.json, then makes the zip. Run: python build_zip.py story-name.zip [names of new characters]
import json, os, re, sys, zipfile

CHARS = """Ravi|Meera|Arjun|Priya|Rahul|Papa|Mummy|Dadi|Kaka|Sharma Uncle|Verma Ji|Lala Ji|Madam|Dr Mehta|Inspector|Don|Meenu|Pinky|Bunty|Golu|Chintu|Tenali|Raja Krishnadev|Sharda|Kallu|Mallu|Lakshman|Nidra Devi|Urmila|Gappu|Montu|Rinki|Zoya|Kittu|Sharma Aunty|Boss|Dadi Real|Kallu Real|Mallu Real|Inspector Real|Haria|Seth Dhaniram|Gudiya|Bapi|Meena|Chhotu|Dadi Maa|Sarpanch Babu|Laxmi""".lower().split("|") + [x.lower() for x in sys.argv[2:]]
C3D = {}  # 3D stories only, section 17
BUILTIN = "bike cycle car ball circle box star".split()
TRANS = "none fade black white zoom zoomout slide slideup wipe circle".split()
SOUNDS = "hook sting riser heartbeat thunder scratch applause boing cheer clap click countdown ding firecracker fireworks jump knock laugh party_horn pop punch rocket splash steps tada whoosh goat_bell temple_bell bleat hammer munch dhol conch".split()
VOICE = r"(own|natural|rohit|aman|divya|rani|hi_in-(rohan|pratham|priyamvada)-medium|sarvam [a-z]+|eleven ?labs (v[23] )?\S.*|my voice: \S.*)$"
NARR = ("narrator", "sutradhar", "voiceover", "voice over")
LR, POSES = ("left", "right"), ("hands up", "namaste", "arms open", "thinking")
# move: (default seconds, allowed first word or None)
MOVES = {"place": (0, None), "walk": (2, LR), "run": (1.5, LR), "move": (2, LR), "drive": (2, LR), "roll": (2, LR), "jump": (.9, None),
  "bounce": (2, None), "spin": (1.5, None), "turn": (.4, LR + ("front",)), "face": (.4, LR + ("front",)), "sit": (.6, None), "stand": (.6, None),
  "wait": (1, None), "ride": (.6, None), "get": (.6, ("off",)), "wave": (1.5, None), "raise": (1, None), "rotate": (2, None), "clap": (1.5, None),
  "dance": (2, None), "bow": (1.2, None), "nod": (1, None), "shake": (1, None), "shrug": (1.2, None), "tilt": (1, None), "scratch": (1.5, None),
  "cross": (2, None), "hands": (2, None), "point": (1.5, None), "thumbs": (1.5, None), "tense": (1.5, None), "shiver": (1.5, None),
  "snore": (3, None), "talk": (2, None), "laugh": (1.5, None), "blink": (.35, None), "wink": (.6, None), "close": (1.5, None), "smile": (1.5, None),
  "frown": (1.5, None), "sad": (2, None), "surprised": (1.2, None), "angry": (1.5, None), "look": (1, LR + ("up", "down")), "brows": (1, None), "fingers": (2, LR + ("open", "flat", "fist", "point", "thumb", "hold", "wiggle", "relax", "count")),
  "pose": (1, None), "hide": (0, None), "show": (0, None)}
PROP_MOVES = "hide show place walk run move drive roll jump bounce spin turn face wait".split()
CAMERA, FX = {"zoom": 1, "pan": 1.2, "follow": 1, "shake": .8, "reset": 1}, {"fireworks": 3, "confetti": 3, "text": 3, "flash": .4, "wait": 1}
bad, warn = [], []
low = lambda s: str(s or "").strip().lower()
speech = lambda t: max(1.5, len(t.split()) / 2.3 + .5)  # seconds needed to say it
m = json.load(open("manifest.json", encoding="utf-8"))
if m.get("mode", "2d") not in ("2d", "3d"): bad.append('mode must be "3d", or leave it out')
IS3D = m.get("mode") == "3d"
if IS3D:
    C3D = {low(k): v for k, v in m.get("characters_3d", {}).items()}
    CHARS = ["chiku", "mithi", "bablu", "sheikh badar", "noor"] + list(C3D) + [x.lower() for x in sys.argv[2:]]
    for k, v in C3D.items():
        if low(v.get("model")) not in ("chiku", "mithi", "bablu", "sheikh badar", "noor"): bad.append(f"characters_3d {k}: model must be chiku, mithi, bablu, sheikh badar or noor")
        for c, h in v.get("tint", {}).items():
            if c not in "skin shirt pants hair shoe trim".split() or not re.match(r"#[0-9a-fA-F]{6}$", str(h)): bad.append(f"characters_3d {k}: wrong tint {c}")
elif "characters_3d" in m: bad.append('characters_3d needs "mode": "3d"')
pics, total, narrator_only = set(), 0, m.get("voice_mode") == "narrator"
if m.get("aspect") not in ("9:16", "16:9"): bad.append('aspect must be "9:16" or "16:9"')
if m.get("voice_mode", "characters") not in ("characters", "narrator"): bad.append("voice_mode must be characters or narrator")

def voice(v, who):
    name = v if isinstance(v, str) else v.get("voice") if isinstance(v, dict) else None
    if not name or not isinstance(name, str): bad.append(f"voices: {who} needs a voice, like \"Rohit\" or {{ \"voice\": \"Rani\", \"speaks\": \"buzurg aurat\" }}")
    elif not re.match(VOICE, low(name)): bad.append(f"voices: {who}: there is no voice called {name}")
    elif isinstance(v, dict) and v.get("speaks") and low(name) not in ("rohit", "aman", "divya", "rani"): warn.append(f"voices: {who}: speaks works only with Rohit, Aman, Divya and Rani")
    return (low(name), low(v.get("speaks")) if isinstance(v, dict) else "")

VOICES = {low(k): voice(v, k) for k, v in m.get("voices", {}).items()}
speakers, hook, stings = set(), False, 0
if m.get("narrator"): voice(m["narrator"], "narrator")

def sound(x, where):
    x = {"file": x} if isinstance(x, str) else x
    f = low(x.get("file"))
    if not f.endswith(".wav") or f[:-4] not in SOUNDS: bad.append(f"{where}: unknown sound {x.get('file')}")
    for k in ("time", "after", "volume"):
        if not isinstance(x.get(k, 0), (int, float)) or x.get(k, 0) < 0: bad.append(f"{where}: {k} of a sound must be a number")
    return f[:-4], x

def picture(name, where):
    if not re.search(r"\.(png|jpe?g|webp)$", name, re.I): return bad.append(f"{where}: {name} must be PNG, JPG or WEBP")
    if not os.path.isfile(name): return bad.append(f"{where}: the file {name} does not exist")
    pics.add(name)

for n, s in enumerate(m["scenes"], 1):
    w = f"Scene {n} ({s.get('name')})"
    bg = str(s.get("background", "park"))
    if low(bg) not in ("park", "night") and not re.match(r"#[0-9a-fA-F]{6}$", bg): picture(bg, w)
    for l in s.get("background_layers", []):
        picture(str(l.get("image", "")), w)
        if not isinstance(l.get("depth"), (int, float)) or not .05 <= l["depth"] <= 3: bad.append(f"{w}: every background layer needs a depth from 0.05 to 3")
    if s.get("background_layers") and low(bg) not in {low(p) for p in pics}: bad.append(f"{w}: background_layers need a picture as background")
    if s.get("transition", "none") not in TRANS: bad.append(f"{w}: unknown transition {s['transition']}")
    heard = [(name, x.get("time", 0)) for name, x in (sound(x, w) for x in s.get("sounds", []))]  # every sound of the scene, with its time
    cast = {}
    for c in s.get("cast", []):
        c = {"character": c} if isinstance(c, str) else c
        who = low(c["character"]); alias = low(c.get("as") or c["character"])
        if alias in cast: bad.append(f"{w}: two cast entries are called {alias}")
        if c.get("image"): picture(c["image"], w)
        elif who not in CHARS and who not in BUILTIN: bad.append(f"{w}: no character called {c['character']}")
        if not 1 <= c.get("x", 50) <= 100 or not 20 <= c.get("size", 100) <= 300: bad.append(f"{w}: {alias} needs x 1-100 and size 20-300")
        if c.get("voice"): VOICES.setdefault(alias, voice(c["voice"], alias))
        cast[alias] = "prop" if c.get("image") or who in BUILTIN else who
    lines = [{"line": "Narrator: " + (t if isinstance(t, str) else t["text"]), **({} if isinstance(t, str) else t)}
             for t in ([s["narration"]] if isinstance(s.get("narration"), (str, dict)) else s.get("narration", []))]
    lines += [x if isinstance(x, dict) else {"line": x} for x in s.get("script", [])]
    cur = prev = narr_end = 0; run = False; said = {}
    for x in lines:
        t = x["line"].strip(); at = f"{w}: \"{t}\""
        if not t or t[0] == "#": continue
        plus = t[0] == "+"; t = t.lstrip("+ ")
        g = re.match(r"([^:()]+?)\s*(\([^()]*\))?\s*:\s*(.+)$", t)
        if not g: bad.append(f"{at}: write it as Name: move"); continue
        who, how, rest = low(g[1]), g[2], g[3].strip(); was, run = run, False
        if re.search("[\u0900-\u097f]", x["line"]): bad.append(f"{at}: Hindi letters belong in voice_text only")
        sec = re.search(r"(?:^|\s)(\d+(?:\.\d+)?)s$", rest); d = float(sec[1]) if sec else None
        text = rest[:sec.start()].strip() if sec else rest
        first, *args = text.split() or [""]; first = first.lower(); a0 = low(args[0]) if args else ""
        start = prev if plus else cur
        spoken = who in NARR or first == "say" or bool(how)
        if (x.get("tone") or x.get("voice_text")) and not spoken: bad.append(f"{at}: tone and voice_text are only for spoken lines")
        if spoken:
            v = x.get("voice_text", "")
            if not v: warn.append(f"{at}: no voice_text")
            elif re.search("[A-Za-z0-9]", v): bad.append(f"{at}: voice_text must be all Hindi letters, numbers as words")
            if said.setdefault(text, v) != v: bad.append(f"{at}: same words twice in a scene need the same voice_text")
        here = [(name, z.get("after", 0)) for name, z in (sound(z, at) for z in (x["sound"] if isinstance(x.get("sound"), list) else [x["sound"]] if x.get("sound") else []))]
        if spoken and not (who in NARR and first == "wait"): speakers.add("narrator" if who in NARR else who)
        if who in NARR:
            if first == "wait" and here: bad.append(f"{at}: a wait line cannot have a sound")
            if first == "wait": cur = narr_end = prev = max(cur, narr_end) + (d or 0); continue
            if len(text) > 600: bad.append(f"{at}: over 600 letters")
            start = max(narr_end, start); narr_end = start + max(d or 0, speech(text))
            if not was: cur = max(cur, start)
            heard += [(name, start + after) for name, after in here]
            run, prev = True, start; continue
        if who in ("camera", "fx"):
            table = CAMERA if who == "camera" else FX
            if first not in table: bad.append(f"{at}: unknown {who} line"); continue
            plain = " ".join(z for z in text.split() if not re.match(r"\d+(\.\d+)?x?$", z))  # without the zoom number
            on = re.search(r"\bon (.+)$|^(?:follow|pan to) (.+)$", plain, re.I) if who == "camera" else None
            if who == "camera" and first == "zoom" and not re.match(r"zoom( in| out)?( on .+)?$", plain, re.I): bad.append(f"{at}: write zoom in on Name")
            if on and low(on[1] or on[2]) not in cast: bad.append(f"{at}: that name is not in the cast")
            if first == "pan" and a0 not in LR + ("up", "down", "to"): bad.append(f"{at}: pan needs left, right, up, down or to Name")
            d = d if d is not None else table[first]
        elif who not in cast: bad.append(f"{at}: {g[1]} is not in the cast of this scene"); continue
        elif first == "say" or how:
            words = text[4:] if first == "say" else text
            if not words.strip(): bad.append(f"{at}: say needs words")
            if cast[who] == "prop": bad.append(f"{at}: a prop cannot speak")
            d = d or 2
            if narrator_only: warn.append(f"{at}: silent in narrator mode, only a bubble")
            elif d < speech(words) - .6: warn.append(f"{at}: too short, give it about {speech(words):.1f}s")
            if not narrator_only and not plus: start = max(start, narr_end)
        else:
            if first == "motion" and IS3D:
                if not args: bad.append(f"{at}: motion needs the name of a saved motion")
                if cast[who] == "prop": bad.append(f"{at}: a prop cannot do a motion")
                warn.append(f"{at}: works only if the user has a motion with this name"); prev = start; cur = max(cur, start + (d or 4)); continue
            if first not in MOVES: bad.append(f"{at}: unknown move {first}"); continue
            need = MOVES[first][1]
            if need and a0 not in need: bad.append(f"{at}: {first} needs one of {', '.join(need)}")
            if first == "place" and not re.match(r"\d+(\.\d+)?%?$", a0): bad.append(f"{at}: place needs a spot like 30%")
            if first == "ride" and cast.get(a0) != "prop": bad.append(f"{at}: ride needs a one-word vehicle name from the cast")
            if first == "pose" and "=" not in text and a0 != "reset" and (low(" ".join(args)) not in POSES or cast[who] in ("ravi", "meera") or IS3D):
                bad.append(f"{at}: unknown saved pose for this character")
            if cast[who] == "prop" and first not in PROP_MOVES: bad.append(f"{at}: props can only {', '.join(PROP_MOVES)}")
            d = d if d is not None else MOVES[first][0]
        heard += [(name, start + after) for name, after in here]
        prev = start; cur = max(cur, start + d)
    for name, t in heard:
        if t > max(cur, narr_end): bad.append(f"{w}: {name}.wav at {t:.1f}s comes after the end of the scene")
    hook = hook or n == 1 and any(t <= 1 for name, t in heard)
    stings += sum(name in ("sting", "riser", "heartbeat", "thunder", "scratch") and (n > 1 or t > 1) for name, t in heard)
    if not heard: warn.append(f"{w}: no sound at all")
    secs = max(cur, narr_end, .5) + (.5 if len(m["scenes"]) > 1 else 0); total += secs
    print(f"{w}: about {secs:.1f}s")
print(f"Whole video: about {total:.0f}s")
if not hook: bad.append("the first scene needs a hook sound in its first second, like hook.wav at time 0")
if not stings: warn.append("no suspense sound (sting, riser, heartbeat, thunder, scratch) after the start")
if "narrator" in speakers and not (m.get("narrator") or {}).get("voice"): bad.append("there are Narrator lines, but narrator has no voice")
talk = {x for x in speakers if x != "narrator"} if not narrator_only else set()
for x in sorted(talk):  # a voice under the character's own name is fine too
    real = {low(c.get("character")) for s in m["scenes"] for c in s.get("cast", []) if isinstance(c, dict) and low(c.get("as")) == x}
    if x not in VOICES and not real & set(VOICES): bad.append(f"voices: {x} speaks, but has no voice")
same = {}
for x in talk & set(VOICES): same.setdefault(VOICES[x], []).append(x)
for v, l in same.items():
    if len(l) > 1 and v[0] != "own": warn.append(f"voices: {' and '.join(sorted(l))} sound the same. Give one another voice or speaks")
people = []   # folders of new characters (section 16) go into the same zip
for x in sys.argv[2:]:
    d = x.lower().replace(" ", "_")
    if not os.path.isdir(d): warn.append(f"no folder {d}, so {x} must already be in the app"); continue
    people += [f"{d}/{f}" for f in sorted(os.listdir(d)) if not f.startswith(".") and f != "preview.png"]
for x in warn: print("CHECK ", x)
for x in bad: print("ERROR ", x)
if bad: sys.exit("Fix every ERROR in manifest.json and run this again. No zip was made.")
out = sys.argv[1] if len(sys.argv) > 1 else "story.zip"
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    z.write("manifest.json")
    for p in sorted(pics) + people: z.write(p)
print("Made", out)
```

## 14. Full example

A complete story: 9:16, 3 scenes, about 32 seconds. It has a voice for every character, a hook sound and stings, narrator lines, tones, voice_text, its own background and props, camera, sounds, transitions and an effect.

`manifest.json`:

```json
{
  "puppet_studio_manifest": 1,
  "name": "Samose ka chor",
  "aspect": "9:16",
  "voice_mode": "characters",
  "narrator": { "voice": "Rohit", "speaks": "shaant awaaz", "captions": true },
  "voices": {
    "Dadi": { "voice": "Rani", "speaks": "buzurg aurat, dheere bolti hai" },
    "Golu": { "voice": "Divya", "speaks": "bachcha, patli awaaz, tez" },
    "Meenu": { "voice": "Rani", "speaks": "bachcha, patli awaaz, josh" }
  },
  "scenes": [
    {
      "name": "Garam samose",
      "background": "images/rasoi.png",
      "cast": [
        { "character": "Dadi", "x": 22, "size": 100 },
        { "character": "Plate", "image": "images/plate-bhari.png", "type": "prop", "x": 52, "size": 90 },
        { "character": "Golu", "x": 85, "size": 82 }
      ],
      "script": [
        { "line": "Narrator: Dadi ne paanch garam samose banaye.", "tone": "mysterious", "voice_text": "दादी ने पाँच गरम समोसे बनाए।" },
        "Dadi: point right 1.5s",
        "+Golu: clap 1.5s",
        { "line": "Dadi: say Koi haath nahi lagayega! 2.5s", "tone": "serious", "voice_text": "कोई हाथ नहीं लगाएगा!" },
        "+Golu: nod 1s",
        { "line": "Golu: say Theek hai Dadi. 2s", "tone": "shy", "voice_text": "ठीक है दादी।" }
      ],
      "sounds": [ { "time": 0, "file": "hook.wav", "volume": 0.7 } ]
    },
    {
      "name": "Samose gayab",
      "background": "images/rasoi.png",
      "transition": "black",
      "transition_seconds": 0.6,
      "cast": [
        { "character": "Meenu", "x": 12, "size": 82 },
        { "character": "Plate", "image": "images/plate-khaali.png", "type": "prop", "x": 52, "size": 90 },
        { "character": "Golu", "x": 88, "size": 82 }
      ],
      "script": [
        { "line": "Narrator: Paanch minute baad plate khaali thi!", "tone": "surprised", "voice_text": "पाँच मिनट बाद प्लेट ख़ाली थी!", "sound": { "file": "sting.wav", "volume": 0.5 } },
        "Meenu: run right 0.5s",
        { "line": "Meenu: jump", "sound": { "file": "boing.wav", "volume": 0.6 } },
        "+Camera: shake 0.8s",
        { "line": "Meenu: say Golu, tumne saare samose kha liye? 3.5s", "tone": "angry", "voice_text": "गोलू, तुमने सारे समोसे खा लिए?" },
        "+Meenu: point right 2s",
        { "line": "Golu: say Nahi! Maine to chhua bhi nahi. 3.5s", "tone": "scared", "voice_text": "नहीं! मैंने तो छुआ भी नहीं।" },
        "+Golu: shake head 2s"
      ]
    },
    {
      "name": "Asli chor",
      "background": "images/rasoi.png",
      "transition": "circle",
      "cast": [
        { "character": "Dadi", "x": 24, "size": 100 },
        { "character": "Meenu", "x": 58, "size": 82 },
        { "character": "Golu", "x": 86, "size": 82 }
      ],
      "script": [
        { "line": "Camera: zoom in on Dadi 1.25 2.4s", "sound": { "file": "riser.wav", "volume": 0.4 } },
        { "line": "Dadi: say Namak check karte karte, saare main hi kha gayi! 4.5s", "tone": "joking", "voice_text": "नमक चेक करते करते, सारे मैं ही खा गई!" },
        "Camera: reset 0.8s",
        { "line": "+Dadi: laugh 2s", "sound": { "file": "laugh.wav", "volume": 0.5 } },
        "+Meenu: laugh 2s",
        "+Golu: laugh 2s",
        { "line": "Golu: say Aapke ghar ka samosa chor kaun hai? 3.5s", "tone": "curious", "voice_text": "आपके घर का समोसा चोर कौन है?" },
        "+Golu: shrug 1.5s",
        { "line": "FX: confetti 2s", "sound": { "file": "tada.wav", "volume": 0.5 } },
        "+Golu: wave left 2s"
      ]
    }
  ]
}
```

`make_images.py`, the pictures of this story:

```python
# make_images.py: draws the pictures of the example. Needs: pip install pillow
import os
from PIL import Image, ImageDraw
os.makedirs("images", exist_ok=True)
INK = (60, 36, 24)

# background, 1080x1920 for 9:16. The feet of the characters stand at 86% of the height (y = 1660)
im = Image.new("RGB", (1080, 1920), (255, 226, 178)); d = ImageDraw.Draw(im)
for y in range(700, 1480, 90):  # tiles
    for x in range(0, 1080, 90): d.rectangle((x, y, x + 86, y + 86), fill=(250, 240, 222))
d.rounded_rectangle((90, 330, 430, 720), 20, fill=(150, 210, 240), outline=INK, width=12)  # window
d.line((260, 330, 260, 720), fill=INK, width=10); d.line((90, 525, 430, 525), fill=INK, width=10)
d.rectangle((560, 430, 1000, 462), fill=(150, 96, 56), outline=INK, width=6)  # shelf
for i, c in enumerate([(214, 74, 60), (240, 180, 60), (90, 160, 90), (90, 130, 200)]):
    d.rounded_rectangle((585 + i * 104, 330, 665 + i * 104, 430), 14, fill=c, outline=INK, width=7)
d.rectangle((0, 1250, 1080, 1500), fill=(176, 112, 66), outline=INK, width=8)  # counter
d.rectangle((0, 1215, 1080, 1262), fill=(236, 232, 226), outline=INK, width=8)
d.rectangle((0, 1500, 1080, 1920), fill=(206, 150, 104))  # floor
for x in range(-200, 1080, 220): d.line((x, 1920, x + 200, 1500), fill=(186, 130, 88), width=6)
im.save("images/rasoi.png")

# prop on a small table: transparent background, cropped tight, the bottom of the picture stands on the ground
def table(samose, name):
    im = Image.new("RGBA", (520, 460), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for x in (90, 400): d.rectangle((x, 230, x + 30, 456), fill=(140, 84, 48), outline=INK, width=6)
    d.rounded_rectangle((40, 200, 480, 246), 12, fill=(176, 112, 66), outline=INK, width=8)
    d.ellipse((120, 160, 400, 214), fill=(240, 240, 246), outline=INK, width=8)
    for i in range(samose):
        x, y = 150 + (i % 3) * 74, 180 - (i // 3) * 62
        d.polygon([(x, y), (x + 80, y), (x + 40, y - 80)], fill=(226, 160, 70), outline=INK, width=6)
    if not samose:
        for x in (200, 250, 310): d.ellipse((x, 180, x + 14, 190), fill=(200, 140, 60))
    im.save("images/" + name)
table(5, "plate-bhari.png"); table(0, "plate-khaali.png")
```

Then `python make_images.py` and `python build_zip.py samose-ka-chor.zip`. The zip holds `manifest.json`, `images/rasoi.png`, `images/plate-bhari.png` and `images/plate-khaali.png`.

This example shows the format. Do not copy its story.

### The same format with only a narrator

These parts are different, the rest stays the same. Nobody else speaks, so there is no `voices`, but the sounds stay:

```json
{
  "puppet_studio_manifest": 1,
  "name": "Barish kaise hoti hai",
  "aspect": "16:9",
  "voice_mode": "narrator",
  "narrator": { "voice": "Divya", "speaks": "shaant awaaz", "captions": true },
  "scenes": [
    {
      "name": "Sawaal",
      "background": "park",
      "cast": [ { "character": "Ravi", "x": 30 }, { "character": "Pinky", "x": 60, "size": 82 } ],
      "script": [
        { "line": "Narrator: Ek din Pinky ne poocha, barish kahan se aati hai?", "tone": "curious", "voice_text": "एक दिन पिंकी ने पूछा, बारिश कहाँ से आती है?" },
        "Pinky: walk left 1.5s",
        { "line": "Pinky: point left 1.5s", "sound": { "file": "thunder.wav", "volume": 0.5 } },
        "+Ravi: scratch head 1.5s"
      ],
      "sounds": [ { "time": 0, "file": "hook.wav", "volume": 0.6 } ]
    }
  ]
}
```

## 15. Before you send it

1. `build_zip.py` ran with no `ERROR`, and the zip exists.
2. You looked at every picture: the floor is under the feet, props are transparent.
3. Every spoken line has a `voice_text` in Devanagari, and nothing else is in Devanagari.
   Every speaker has a voice in `voices`, the narrator in `narrator`. There is a hook sound in the first second and a sting at the suspense moments.
4. The length fits what the user asked for.
5. The message to the user is in Roman Hinglish and tells them how to use the zip:

> 1. Puppet Studio ke home page par "Import manifest" dabao aur ye zip chuno.
> 2. "Prepare audio" dabao aur awaaz banne do.
> 3. Play karke dekho, phir Record karo aur "Make final video" dabao.

If the user sends back a "Please check" list from the app, fix exactly those lines and give a new zip.

## 16. A new character

Only when the user asks for one. A character is **8 pictures and one json file in a zip of its own**. The user imports it once, and it stays in the app for every story. If the user wants the story and its new characters in one file, see "One zip with everything" at the end of this section.

**Rules**
- **Take a new name.** If the name is already in the app (section 4, or one the user added), the import replaces the pictures of that character.
- The name comes from the file names: `robo_head.png` becomes `Robo`, `chhota_robo_head.png` becomes `Chhota Robo`. Small letters, `_` between words, no digits. The name must not have words like head, body, arm, hand, leg, foot, eyes, mouth, left, right, upper, lower, `l` or `r`.
- Give every person, animal or robot that speaks a moving face.
- An original design. Not a film, TV or cartoon character, and not a living person. People from history and folk tales (Tenali Rama, Akbar, Birbal) are fine with a design of your own.

### The zip

```
robo-character.zip
└── robo/                  <- one folder, the name in small letters
    ├── robo.json          <- joints and poses
    ├── robo_head.png
    ├── robo_body.png
    ├── robo_upperarm.png
    ├── robo_forearm.png
    ├── robo_hand.png
    ├── robo_thigh.png
    ├── robo_shin.png
    └── robo_foot.png
```

Face pictures (`robo_eyes_normal.png`, `robo_mouth_talk.png` ...) go in the same folder: see "The face pictures" below.

One picture is used for both sides, and it is **not** mirrored. If the two sides differ, give both: `robo_left_hand.png` and `robo_right_hand.png` (json keys `hand_l` and `hand_r`). Left means the left side of the picture.

All 8 are needed. The app draws a missing piece itself, in plain colours that do not match. **The face:** give the character face pictures (next part), so that it blinks, talks and shows feelings. Without them the face is painted on the head and never changes.

**Simple doodle style** (big round head, egg body, stick arms and legs) works well: `head` with `s` 1.5, limbs as one thick line (about 20 px wide), `look` `"flat"`. `check_character.py` may then say that a limb looks thin: that is fine.

### The face pictures

Draw the `head` **without eyes and mouth**. Then draw the eyes and the mouths alone, each on a transparent canvas of **exactly the size of the head picture**, at the place where they belong on the face. The app lays them over the head. They need no entry in the json.

| File | When the app shows it | Needed? |
|---|---|---|
| `robo_eyes_normal.png` | normally | yes |
| `robo_eyes_closed.png` | `blink`, `close eyes`, `snore`, a wink, and a blink now and then by itself | yes |
| `robo_eyes_happy.png` | `smile`, `thumbs up`, `clap`, `dance`, and tones like happy, excited, joking, proud, loving, relieved | should |
| `robo_eyes_laugh.png` | `laugh`. Eyes shut tight, like > < | should |
| `robo_eyes_surprised.png` | `surprised`, `brows up`, tones surprised, confused, curious | should |
| `robo_eyes_angry.png` | `angry`, `frown`, tones angry, sarcastic. With eyebrows | should |
| `robo_eyes_sad.png` | `sad`, tones sad, crying, tired, begging, shy | should |
| `robo_eyes_scared.png` | `shiver`, `tense`, tones scared, worried, urgent | optional |
| `robo_mouth_normal.png` | normally | yes |
| `robo_mouth_talk.png` | while speaking, in turn with the mouth of the feeling | yes |
| `robo_mouth_shout.png` | instead of talk when the tone has `loud` | optional |
| `robo_mouth_happy.png`, `_laugh`, `_surprised`, `_angry`, `_sad`, `_scared` | together with the eyes of the same name | should |

- Eyebrows belong to the eyes pictures. Use only these names.
- A missing `laugh` uses `happy`, a missing `scared` uses `surprised`, a missing `shout` uses `talk`, everything else uses `normal`.
- The two eyes stand left and right of the middle of the picture: for a wink the app closes one half.
- Make the feelings very different from each other. They are small on a phone.
- A one-picture character cannot have them.

### The pictures

PNG (or WEBP) with a **transparent** background. Use these canvas sizes and joints: they are the ones of the characters in the app, so the proportions come out right.

| Piece | Canvas (px) | Joints: `[x, y]`, 0 to 1 from the left and top of the picture | Draw |
|---|---|---|---|
| `head` | 400 x 400 | `a` neck [0.5, 0.835] | hair, ears, hat, nose, cheeks. No eyes and no mouth if you make face pictures. The chin is at about 84% of the height |
| `body` | 300 x 450 | `a` neck [0.5, 0.0756], `b` middle of the hips [0.5, 0.9333], `sl` `sr` shoulders [0.1267, 0.1756] [0.8733, 0.1756], `hl` `hr` hips [0.3133, 0.9333] [0.6867, 0.9333] | neck, chest, belly, hips. No arms or legs |
| `upperarm` | 84 x 242 | `a` shoulder [0.5, 0.149], `b` elbow [0.5, 0.851] | sleeve |
| `forearm` | 74 x 219 | `a` elbow [0.5, 0.146], `b` wrist [0.5, 0.854] | no hand on it |
| `hand` | 90 x 112 | `a` wrist [0.5, 0.1] | fingers pointing down |
| `thigh` | 94 x 277 | `a` hip [0.5, 0.148], `b` knee [0.5, 0.852] | |
| `shin` | 84 x 262 | `a` knee [0.5, 0.137], `b` ankle [0.5, 0.863] | no foot on it |
| `foot` | 150 x 84 | `a` ankle [0.3, 0.25] | shoe from the side, toes to the **right** |

- Draw every arm and leg piece **hanging straight down**, filling its canvas from top to bottom, with **round ends** that go a little past the joints. The round ends hide the gap when the elbow or knee bends.
- Body from the front. Head from the front or turned a little to the **right**: the app flips the head and feet when the character faces left.
- The app draws the legs first, then the body, the arms, and the head on top.
- The same outline (about 5 px, dark brown), light and colours on all pieces. No shadow: the app adds shading and a ground shadow.
- A long skirt or sari: paint it on the thighs and shins, or keep it short on the body. The legs move under it.
- An image AI usually cannot draw 8 matching pieces. Draw them with Pillow as in the example below, or make one figure and cut it into pieces.

### robo.json

Same name as the folder. Plain JSON, under 64 KB. The example program below writes a full one.

| Field | Meaning |
|---|---|
| `looks_like` | who it is and what it wears, in English, up to 120 letters: `"robot, teal body, red shoes, antenna"`. The app copies it into the character table of this file (section 4) |
| `good_for` | roles that fit, up to 120 letters: `"helper, funny friend"`. Copied into the same table |
| `look` | `"3d"` (soft shading, like the others) or `"flat"`. `"2.5d"` is written by `tools/make25.py`, see below |
| `joints` | one entry for each picture, with the letters of the table above |
| `joints` > `s` | optional, 0.3 to 3, normal 1: size of the head, hand or foot, thickness of the others. A child's head: 1.1 |
| `joints` > `faces` | only for the foot: where the toes point, `"right"` |
| `poses` | named poses. Copy the four of the example, so `pose namaste` and the others work |

**Voice:** do not put it in the json. A new character starts with the app's natural Hindi voice (Chatterbox). The user picks another one in the app: character > Edit > Voice. Tell the user which kind of voice fits.

### Example: Robo

Save as `make_robo.py` and run it. For another character change the name, the colours and the drawing. Keep the canvas sizes and the joints.

```python
# make_robo.py: draws the example character. Needs: pip install pillow. Run: python make_robo.py
import json, os
from PIL import Image, ImageDraw
os.makedirs("robo", exist_ok=True)
Z, DARK, TEAL, LIGHT, GREY = 4, "#2b1d1a", "#2a9d8f", "#7fd8cb", "#c9d1d9"   # drawn 4 times bigger, then made smaller: smooth edges

def pic(part, w, h, draw):
    im = Image.new("RGBA", (w * Z, h * Z), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    def box(x1, y1, x2, y2, fill, r=0, line=5): d.rounded_rectangle([v * Z for v in (x1, y1, x2, y2)], r * Z, fill, DARK, line * Z)
    def dot(x, y, r, fill, line=0): d.ellipse([v * Z for v in (x - r, y - r, x + r, y + r)], fill, DARK if line else None, line * Z)
    draw(box, dot); im.resize((w, h), Image.LANCZOS).save(f"robo/robo_{part}.png")

def head(box, dot):
    box(192, 40, 208, 90, GREY); dot(200, 34, 18, "#e94f37", 5)              # antenna
    box(44, 170, 80, 240, GREY, 12); box(320, 170, 356, 240, GREY, 12)       # ears
    box(64, 80, 336, 336, TEAL, 60); box(96, 130, 304, 270, "#12343b", 40)   # head and screen
# the face, on the same canvas as the head: robo_eyes_happy.png, robo_mouth_talk.png ...
def eyes(r, look=(7, 3), brow=0, shut=0):
    def f(box, dot):
        for x, side in ((156, 1), (252, -1)):
            if shut: box(x - 24, 182, x + 24, 192, LIGHT, 5, 0); continue
            dot(x, 185, r, "white"); dot(x + look[0], 185 + look[1], 11, "#12343b")
            for i in range(-26, 27, 2): brow and dot(x + i, 146 + side * i * brow, 5, LIGHT)
    return f
def mouth(w, h, bend=0):          # bend: + smiles, - is sad
    def f(box, dot):
        if bend: [dot(204 + i, 240 - bend * (i / w) ** 2, 6, LIGHT) for i in range(-w, w + 1, 2)]
        else: box(204 - w, 238 - h, 204 + w, 238 + h, LIGHT, min(w, h), 0)
    return f
def body(box, dot):
    box(120, 6, 180, 70, GREY, 10); box(34, 44, 266, 440, TEAL, 46)          # neck, body
    box(80, 120, 220, 230, LIGHT, 18)
    for x, c in ((110, "#e94f37"), (150, "#f4c430"), (190, "#2f7de1")): dot(x, 175, 13, c, 3)
def limb(w, h, color): return lambda box, dot: box(8, 3, w - 8, h - 3, color, (w - 16) // 2)
def hand(box, dot): box(18, 4, 72, 60, GREY, 14); dot(45, 66, 30, GREY, 5)
def foot(box, dot): box(6, 6, 146, 80, "#e94f37", 26)

pic("head", 400, 400, head); pic("body", 300, 450, body)
for n, f in {"normal": eyes(24), "closed": eyes(0, shut=1), "happy": eyes(24, (0, -8)), "surprised": eyes(32, (0, 0)), "angry": eyes(20, brow=.4), "sad": eyes(22, (0, 9), brow=-.4)}.items(): pic("eyes_" + n, 400, 400, f)
for n, f in {"normal": mouth(48, 6), "talk": mouth(26, 16), "shout": mouth(44, 22), "happy": mouth(50, 0, 26), "surprised": mouth(14, 18), "angry": mouth(30, 6), "sad": mouth(44, 0, -24)}.items(): pic("mouth_" + n, 400, 400, f)
pic("upperarm", 84, 242, limb(84, 242, TEAL)); pic("forearm", 74, 219, limb(74, 219, GREY)); pic("hand", 90, 112, hand)
pic("thigh", 94, 277, limb(94, 277, TEAL)); pic("shin", 84, 262, limb(84, 262, GREY)); pic("foot", 150, 84, foot)

json.dump({
  "looks_like": "robot, teal body, grey hands, red shoes, antenna",
  "good_for": "helper, funny friend",
  "look": "3d",
  "joints": {
    "head": {"a": [0.5, 0.835], "s": 1},
    "body": {"a": [0.5, 0.0756], "b": [0.5, 0.9333], "sl": [0.1267, 0.1756], "sr": [0.8733, 0.1756], "hl": [0.3133, 0.9333], "hr": [0.6867, 0.9333]},
    "upperarm": {"a": [0.5, 0.149], "b": [0.5, 0.851]}, "forearm": {"a": [0.5, 0.146], "b": [0.5, 0.854]}, "hand": {"a": [0.5, 0.1]},
    "thigh": {"a": [0.5, 0.148], "b": [0.5, 0.852]}, "shin": {"a": [0.5, 0.137], "b": [0.5, 0.863]},
    "foot": {"a": [0.3, 0.25], "faces": "right"}
  },
  "poses": [
    {"name": "hands up", "v": {"sL": -2.9, "eL": -0.2, "sR": 2.9, "eR": 0.2}},
    {"name": "namaste", "v": {"sL": -0.3, "eL": 2.62, "sR": 0.3, "eR": -2.62}},
    {"name": "arms open", "v": {"sL": -1.3, "eL": -0.25, "sR": 1.3, "eR": 0.25}},
    {"name": "thinking", "v": {"sR": 0.4, "eR": -2.6, "headTilt": 0.15}}
  ]
}, open("robo/robo.json", "w"), indent=2)
print("Made the folder robo")
```

### Check and build the character zip

Save as `check_character.py` next to the folder. Run `python check_character.py robo`.

- `ERROR`: fix it and run again. `CHECK`: look at it.
- It draws `robo/preview.png`, the pieces put together the way the app does it, in three poses, and with each feeling when there are face pictures. **Look at it**: no gaps at the elbows and knees, the head sits on the neck, the feet are on the ground.
- Then it makes `robo-character.zip`. The preview is not in the zip.
- It knows the characters that were in the app when the user gave you this file, not later ones. Ask the user if you are not sure that the name is free.

```python
# check_character.py: checks one character folder, draws preview.png, makes the zip. Needs: pip install pillow. Run: python check_character.py robo
import json, math, os, re, sys, zipfile
from PIL import Image

TAKEN = """Ravi|Meera|Arjun|Priya|Rahul|Papa|Mummy|Dadi|Kaka|Sharma Uncle|Verma Ji|Lala Ji|Madam|Dr Mehta|Inspector|Don|Meenu|Pinky|Bunty|Golu|Chintu|Tenali|Raja Krishnadev|Sharda|Kallu|Mallu|Lakshman|Nidra Devi|Urmila|Gappu|Montu|Rinki|Zoya|Kittu|Sharma Aunty|Boss|Dadi Real|Kallu Real|Mallu Real|Inspector Real|Haria|Seth Dhaniram|Gudiya|Bapi|Meena|Chhotu|Dadi Maa|Sarpanch Babu|Laxmi
|Bike|Cycle|Car|Ball|Circle|Box|Star|Narrator|Sutradhar|Voiceover|Voice Over|Camera|FX""".replace("\n", "").lower().split("|")
WORDS = """left right upper lower l r lft rgt lt rt head face eyes mouth body torso chest trunk arm arms upperarm bicep biceps forearm lowerarm hand hands palm fist
leg legs thigh thighs upperleg shin shins calf lowerleg foot feet shoe shoes""".split()
NEED = {"head": "a", "body": "a b sl sr hl hr", "upperarm": "a b", "forearm": "a b", "hand": "a", "thigh": "a b", "shin": "a b", "foot": "a"}
LENGTH = {"body": 120, "upperarm": 68, "forearm": 62, "thigh": 78, "shin": 76}   # how long the app draws joint a to joint b
WIDTH = {"body": (55, 150), "upperarm": (6, 45), "forearm": (6, 42), "thigh": (6, 55), "shin": (6, 50)}
FEEL = "normal happy laugh surprised angry sad scared".split()
FACES = ["eyes_" + x for x in FEEL + ["closed"]] + ["mouth_" + x for x in FEEL + ["talk", "shout"]]
KEYS = "sL eL sR eR hL kL hR kR lean headTilt".split()
bad, warn, ims, J = [], [], {}, {}
folder = sys.argv[1].rstrip("/\\"); base = os.path.basename(os.path.abspath(folder)); name = base.replace("_", " ").title()

if not re.fullmatch(r"[a-z]+(_[a-z]+)*", base): bad.append("the folder name must be small letters, with _ between words, like chhota_robo")
if name.lower() in TAKEN: bad.append(f"{name} is taken. A character with that name would lose its own pictures. Pick a new name")
for x in base.split("_"):
    if x in WORDS or re.match("(left|right|upper|lower)..", x): bad.append(f'the name must not have the word "{x}": the app reads it as a body part or a side')
try:
    pack = json.load(open(os.path.join(folder, base + ".json"), encoding="utf-8")); J = pack.get("joints", {})
except (OSError, ValueError) as e:
    pack = {}; bad.append(f"{base}.json: {e}")
if "voice" in pack: warn.append("the voice is picked in the app (Edit > Voice). Leave voice out of the json")
for k in ("looks_like", "good_for"):
    if not isinstance(pack.get(k), str) or not 3 <= len(pack[k].strip()) <= 120: bad.append(f"{base}.json: write {k}, 3 to 120 letters, in English")
if pack.get("look", "3d") not in ("3d", "flat", "2.5d"): bad.append('look must be "3d", "flat" or "2.5d"')
for z in pack.get("poses", []):
    if not z.get("name") or not z.get("v") or any(k not in KEYS or not isinstance(v, (int, float)) for k, v in z["v"].items()): bad.append(f"pose {z.get('name')}: v can only have {', '.join(KEYS)}, with numbers")

for f in sorted(os.listdir(folder)):
    if f.startswith(".") or f in (base + ".json", "preview.png"): continue
    g = re.fullmatch(re.escape(base) + "_(" + "|".join(FACES) + r")\.(png|webp)", f)
    if g:   # eyes or a mouth: the same canvas as the head, nothing else on it
        im = ims[g[1]] = Image.open(os.path.join(folder, f)).convert("RGBA"); box = im.getchannel("A").getbbox()
        if not box: bad.append(f"{f}: the picture is empty")
        elif (box[2] - box[0]) * (box[3] - box[1]) > im.width * im.height * .5: bad.append(f"{f}: only the eyes or the mouth, on a transparent background, not a whole face")
        continue
    g = re.fullmatch(re.escape(base) + r"_(?:(left|right)_)?(" + "|".join(NEED) + r")\.(png|webp)", f)
    if not g: bad.append(f"{f}: name it like {base}_head.png or {base}_left_hand.png"); continue
    key = g[2] + ("_" + g[1][0] if g[1] else "")
    im = ims[key] = Image.open(os.path.join(folder, f)).convert("RGBA"); w, h = im.size; alpha = im.getchannel("A")
    if os.path.getsize(os.path.join(folder, f)) > 2e6 or max(w, h) > 2000: warn.append(f"{f}: too big, about 400 pixels is enough")
    if max(w, h) < 80: warn.append(f"{f}: very small, it will look blurred")
    if not alpha.getbbox(): bad.append(f"{f}: the picture is empty"); continue
    if alpha.getextrema()[0] > 0 or sum(alpha.getpixel(p) > 40 for p in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1))) > 1: bad.append(f"{f}: the background is not transparent")
    j = J.get(key)
    if not isinstance(j, dict): bad.append(f'{base}.json: joints need "{key}"'); continue
    if not 0.3 <= j.get("s", 1) <= 3: bad.append(f"{key}: s must be 0.3 to 3")
    if j.get("faces", "right") not in ("right", "left", "front"): bad.append(f"{key}: faces must be right, left or front")
    for n in NEED[g[2]].split():
        v = j.get(n)
        if not (isinstance(v, list) and len(v) == 2 and all(isinstance(q, (int, float)) and 0 <= q <= 1 for q in v)): bad.append(f"{key}: joint {n} must be two numbers from 0 to 1, like [0.5, 0.1]"); continue
        x, y = v[0] * w, v[1] * h; r = max(3, w * .06)
        if not alpha.crop((int(x - r), int(y - r), int(x + r) + 1, int(y + r) + 1)).getbbox(): bad.append(f"{key}: joint {n} is on an empty spot of the picture")
if not bad or not any("joint" in b for b in bad):
    for key, im in ims.items():
        t = key.split("_")[0]; j = J.get(key)
        if t not in LENGTH or not j: continue
        px = math.dist([j["a"][0] * im.width, j["a"][1] * im.height], [j["b"][0] * im.width, j["b"][1] * im.height])
        if px < 10: bad.append(f"{key}: joints a and b are too close"); continue
        if j["a"][1] >= j["b"][1]: bad.append(f"{key}: joint a must be above joint b (draw the piece hanging straight down)")
        box = im.getchannel("A").getbbox(); wide = (box[2] - box[0]) * LENGTH[t] / px * j.get("s", 1)
        if not WIDTH[t][0] <= wide <= WIDTH[t][1]: warn.append(f"{key}: will look too {'thin' if wide < WIDTH[t][0] else 'fat'} (width {wide:.0f}, usual {WIDTH[t][0]} to {WIDTH[t][1]})")
        if t == "body" and not (j["sl"][0] < j["sr"][0] and j["hl"][0] < j["hr"][0]): bad.append("body: sl and hl are on the left side of the picture, sr and hr on the right side")
for p in NEED:
    if p not in ims and not (p + "_l" in ims and p + "_r" in ims): bad.append(f"the picture {base}_{p}.png is missing")

faces = [k for k in ims if k in FACES]
if faces:
    for k in ("eyes_normal", "eyes_closed", "mouth_normal", "mouth_talk"):
        if k not in ims: bad.append(f"the picture {base}_{k}.png is missing: a face needs it")
    for k in faces:
        if "head" in ims and ims[k].size != ims["head"].size: bad.append(f"{base}_{k}.png must be as big as the head picture, {ims['head'].size}")
    for k in ("happy", "surprised", "angry", "sad"):
        for t in ("eyes_", "mouth_"):
            if t + k not in ims: warn.append(f"no {base}_{t}{k}.png: the normal one is shown for this feeling")
else: warn.append("no eyes and mouth pictures: the face will never move")

def figure(v, feel="normal"):   # puts the pieces together the way the app does
    S, W, H = 1.3, 500, 700; out = Image.new("RGBA", (W, H), "#bfe3f7"); O = (W / 2, H - 50)
    get = lambda t, i: next(k for k in (t + "_" + "lr"[i], t) if k in ims)
    def put(key, A, P, k, a1=0, a2=0, wide=1, flip=1):   # the point A of the picture lands on P
        im = ims[key]; c1, s1, c2, s2 = math.cos(a1), math.sin(a1), math.cos(a2), math.sin(a2); k *= S; q = k * wide * flip
        a, b = c1 * c2 / k + s1 * s2 / q, c1 * s2 / k - s1 * c2 / q; d, e = s1 * c2 / k - c1 * s2 / q, s1 * s2 / k + c1 * c2 / q
        x, y = O[0] + P[0] * S, O[1] + P[1] * S
        out.alpha_composite(im.transform((W, H), Image.AFFINE, (a, b, A[0] * im.width - a * x - b * y, d, e, A[1] * im.height - d * x - e * y), Image.BICUBIC))
    def seg(key, P1, P2):
        im, j = ims[key], J[key]; dx, dy = (j["b"][0] - j["a"][0]) * im.width, (j["b"][1] - j["a"][1]) * im.height
        put(key, j["a"], P1, math.dist(P1, P2) / math.hypot(dx, dy), math.atan2(dy, dx), math.atan2(P2[1] - P1[1], P2[0] - P1[0]), j.get("s", 1))
    go = lambda P, n, a: (P[0] + n * math.sin(a), P[1] + n * math.cos(a))
    b, B = J["body"], ims["body"]; k = 120 / (math.dist([b["a"][0] * B.width, b["a"][1] * B.height], [b["b"][0] * B.width, b["b"][1] * B.height])); hip, neck = -162, -282
    spot = lambda n: ((b[n][0] - b["a"][0]) * B.width * k * b.get("s", 1), neck + (b[n][1] - b["a"][1]) * B.height * k)
    for i, n in enumerate(("hl", "hr")):
        P = (spot(n)[0], hip); K = go(P, 78, v.get("hLhR"[i * 2:i * 2 + 2], 0)); F = go(K, 76, v.get("hLhR"[i * 2:i * 2 + 2], 0) + v.get("kLkR"[i * 2:i * 2 + 2], 0))
        seg(get("shin", i), K, F); seg(get("thigh", i), P, K); f = get("foot", i); put(f, J[f]["a"], F, 54 * J[f].get("s", 1) / ims[f].width)
    seg("body", (0, neck), (0, hip))
    for i, n in enumerate(("sl", "sr")):
        a1 = v.get("sLsR"[i * 2:i * 2 + 2], 0); a2 = a1 + v.get("eLeR"[i * 2:i * 2 + 2], 0); P = spot(n); E = go(P, 68, a1); H1 = go(E, 62, a2)
        seg(get("forearm", i), E, H1); seg(get("upperarm", i), P, E); h = get("hand", i); put(h, J[h]["a"], H1, 36 * J[h].get("s", 1) / ims[h].width, 0, -a2)
    for key in ["head"] + [next((k for k in (t + feel, t + "normal") if k in ims), None) for t in ("eyes_", "mouth_")]:
        if key: put(key, J["head"]["a"], (0, neck - 6), 130 * J["head"].get("s", 1) / ims["head"].width, 0, v.get("headTilt", 0))
    return out

for x in warn: print("CHECK ", x)
for x in bad: print("ERROR ", x)
if bad: sys.exit("Fix every ERROR and run this again. No zip was made.")
show = [{"sL": -.12, "eL": .1, "sR": .12, "eR": -.1, "hL": -.05, "hR": .05}, {"sL": -1.3, "eL": -1, "sR": .5, "eR": 1.4, "hL": -.5, "kL": .8, "hR": .3}, {"sL": -.3, "eL": 2.62, "sR": .3, "eR": -2.62}]
look = ["normal", "happy", "surprised", "angry", "sad", "scared", "laugh"] if faces else ["normal"] * 3
sheet = Image.new("RGB", (500 * len(look), 700))
for i, x in enumerate(look): sheet.paste(figure(show[i % 3], x).convert("RGB"), (i * 500, 0))
sheet.save(os.path.join(folder, "preview.png")); out = base + "-character.zip"
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(os.listdir(folder)):
        if not f.startswith(".") and f != "preview.png": z.write(os.path.join(folder, f), f"{base}/{f}")
print(f"Made {out}. In the app the character will be called: {name}. Now look at {folder}/preview.png")
```

If you cannot run Python, give the user both programs and these steps: `pip install pillow`, `python make_robo.py`, `python check_character.py robo`. Do not say that the zip exists.

### Give it to the user

With a story too: use one zip for both (below). To give the character alone, or if you make two zips, the character goes first. In the story write `{ "character": "Robo", "x": 70 }`, and build it with `python build_zip.py story-name.zip Robo`. In Roman Hinglish:

> 1. Koi bhi project kholo (ya New project), "Characters & backgrounds" mein "Import a zip" dabao aur `robo-character.zip` chuno.
> 2. Robo par Edit dabao, Voice mein awaaz chuno, "Listen" se suno aur Save karo.
> 3. Ab home page par "Import manifest" se story ki zip chuno.

If the story is imported first, the app says that no character is called Robo and leaves it out. Import the character, then the story again.

### One zip with everything

A story and its new characters can share one zip. The user imports it once, with "Import manifest": the app adds the new characters and makes the scenes. **This is the best way to give a story with new characters.**

```
tenali-rama.zip
├── manifest.json
├── images/
│   ├── darbar.png           <- backgrounds and props
│   └── balti.png
├── tenali/                  <- one folder for each new character
│   ├── tenali.json
│   └── tenali_head.png ...
└── raja_krishnadev/
```

- The app takes a character from its folder when the cast of the story uses that name. The name in the cast is the one the app makes from the file names: `raja_krishnadev_head.png` is `"character": "Raja Krishnadev"`.
- If the user already has a character with that name, theirs is used and nothing of it changes.
- Check every character with `check_character.py` first. Then keep the character folders next to `manifest.json` and run `python build_zip.py tenali-rama.zip Tenali "Raja Krishnadev"`: it puts the folders in the zip.
- Steps for the user, in Roman Hinglish:

> 1. Home page par "Import manifest" dabao aur ye zip chuno. Naye characters aur story dono aa jaayenge.
> 2. "Prepare audio" dabao, Play karke dekho, phir Record karo.
> 3. Awaazein story ke saath aati hain. Badalni ho to Audio tab > "Voices of imported stories".

**One picture only** (a ghost, a fish): a zip with `bhoot/bhoot.png` and nothing else also makes a character. It can speak, walk, jump and tilt as a whole, but it has no arms, legs or poses. Full figure, transparent, cut tight with the feet at the bottom edge, facing right. No json, and `check_character.py` does not check this kind.

## 17. A 3D story

Only when the user asks for 3D. The app has a separate 3D Studio. Everything in sections 2 to 15 stays the same: scenes, script lines, moves, face, camera, effects, tone, `voice_text`, narrator, backgrounds and props (both stay flat pictures). Only the characters are 3D. These are the differences:

1. Add `"mode": "3d"` to the manifest, after `"puppet_studio_manifest": 1`.
2. The cast uses the 3D characters below, **not** the table of section 4.
3. There are no ready saved poses (`pose namaste` and so on). Use the moves.

### 3D characters

| Name | Looks like | Good for |
|---|---|---|
| `Chiku` | 3D cartoon boy, dark hair with a tuft, blue t-shirt, dark blue trousers, red shoes. Moving face | hero, friend, son |
| `Mithi` | 3D cartoon girl, brown hair with two buns, orange t-shirt, purple trousers, white shoes. Moving face | heroine, friend, sister |
| `Bablu` | realistic tea seller: moustache, swept-up hair, teal shirt, orange apron, checked towel, slippers. Moving face | tea seller, shopkeeper, hard-working hero |
| `Sheikh Badar` | realistic Dubai sheikh: white beard, round gold glasses, white headscarf, green and gold cloak. Moving face | rich, kind, clever elder |
| `Noor` | realistic manager: lilac hijab, plum and rose gold abaya. Moving face | manager, sister, strict but funny |

Do not mix the realistic three with the cartoon two in one story: the styles are different. Use size 75 to 84 in `9:16`. Show Sheikh Badar and Noor with respect: the joke is never about their clothes, faith or country.

**More people.** Chiku and Mithi can play other roles in other colours. List each role in `characters_3d`, and use its name in the cast and the script:

```json
{
  "puppet_studio_manifest": 1,
  "mode": "3d",
  "name": "Laddoo ka raaz",
  "aspect": "9:16",
  "characters_3d": {
    "Raju": { "model": "chiku", "tint": { "shirt": "#22aa44", "pants": "#553311" } },
    "Tara": { "model": "mithi", "tint": { "shirt": "#e03a6d" } }
  },
  "voices": {
    "Raju": { "voice": "Rohit", "speaks": "jawan, josh" },
    "Tara": { "voice": "Divya", "speaks": "jawan, khush" }
  },
  "scenes": [
    {
      "name": "Shuruaat",
      "background": "park",
      "cast": [ { "character": "Raju", "x": 25 }, { "character": "Tara", "x": 72 } ],
      "script": [
        { "line": "Raju: say Tara! Laddoo kahan gaye? 2.7s", "tone": "surprised", "voice_text": "तारा! लड्डू कहाँ गए?", "sound": { "file": "sting.wav", "volume": 0.5, "after": 2 } },
        "+Raju: shrug 1.5s",
        { "line": "Tara: laugh 1.5s", "sound": "laugh.wav" },
        { "line": "Tara: say Mere pet mein! 1.8s", "tone": "joking", "voice_text": "मेरे पेट में!" }
      ],
      "sounds": [ { "time": 0, "file": "hook.wav", "volume": 0.7 } ]
    }
  ]
}
```

- `model` is `chiku` or `mithi` (also `bablu`, `sheikh badar` or `noor`, without `tint`). `tint` parts, in small letters: `skin`, `shirt`, `pants`, `hair`, `shoe`, `trim` (the collar). Colours as `#rrggbb`.
- **Motions.** `Chiku: motion bhangra 6s` plays a movement the user recorded with the webcam. Use it only when the user tells you the name of a saved motion. You cannot make one.
- You cannot make 3D models. The user imports their own GLB, glTF or VRM files. Then use the name they tell you, and give it to `build_zip.py` after the zip name.
- Check and build the zip with the program of section 13. It knows 3D.
- In the message to the user, the first step is: `Puppet Studio mein upar "3D Studio" dabao, phir "Import manifest" se ye zip chuno.`
