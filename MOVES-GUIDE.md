# Puppet Studio - Script and Moves Guide (version 8)

Ye file Puppet Studio ki script likhne ke saare rules aur moves batati hai.
Kisi bhi insaan ya AI ko ye file aur ek normal Hindi/English kahani do,
aur bolo: "Is guide ke hisaab se Puppet Studio script banao."

**Kisi AI (ChatGPT, Gemini, Claude...) se poori story ki zip banwani ho to use `AI-STORY-GUIDE.md` do**, ye file nahi. Section 16 dekho.

## 1. Basic rules

- Har line: `Naam: move [details] [time]`  jaise `Ravi: walk right 2s`
- Naam wahi hona chahiye jo scene ke cast mein alias hai (jaise Ravi, Meera, Bunty, Kaka, Verma Ji, Meenu).
- Cast apne aap: agar naam kisi saved character ka hai aur wo scene ke cast mein nahi hai, to line likhte hi
  (jaise `Dadi: say Namaste 2s`) wo khud cast mein jud jata hai, stage par khaali jagah par. Chhote-bade akshar se
  fark nahi padta, aur doosre scenes ka "Name in script" bhi chalta hai. `Camera` aur `FX` character nahi hain.
  Naam match na ho to script ke neeche hint dikhta hai. Props (Bike, Ball) Scene setup se khud jodo.
- Time seconds mein: `2s`, `1.5s`. Na likho to move ka default time lagta hai.
- Line ke shuru mein `+` lagao to wo pichli line ke SAATH chalti hai.
  Bina `+` ke line pichli line khatam hone ke BAAD chalti hai.
- `#` se shuru line sirf note hai (title), chalti nahi.
- Dialogue hamesha Roman Hinglish mein likho (English letters), Devanagari nahi.
- Ek scene ka total time = saari bina `+` wali lines ka time jod do.

Example:
```
Ravi: say Hello Meera! 2s
+Ravi: wave right 2s      <- hello bolte hue haath hilayega
Meera: nod 1s             <- uske baad Meera sar hilayegi
```

## 2. Body moves

| Move | Example | Kya karta hai |
|---|---|---|
| place | `Ravi: place 30%` | Character ko stage par us jagah rakho (0% left, 100% right) |
| walk | `Ravi: walk right 2s` | Chalna (left/right) |
| run | `Ravi: run left 1.5s` | Daudna |
| jump | `Ravi: jump` | Koodna |
| wave | `Ravi: wave right 1.5s` | Haath hilana |
| raise | `Ravi: raise arms 1s` / `raise right arm 1s` | Haath upar |
| rotate | `Ravi: rotate right arm 2s` | Haath ghumana |
| turn | `Ravi: turn left` | Us taraf muh karna |
| face front | `Ravi: face front` | Saamne dekhna |
| nod | `Ravi: nod 1s` | Haan mein sar hilana |
| shake | `Ravi: shake head 1s` | Na mein sar hilana |
| clap | `Ravi: clap 1.5s` | Taali |
| dance | `Ravi: dance 2s` | Naachna |
| bow | `Ravi: bow 1.2s` | Jhukna |
| sit / stand | `Ravi: sit` / `Ravi: stand` | Baithna / khade hona |
| bounce | `Ravi: bounce 2s` | Uchhalna |
| spin | `Ravi: spin 1.5s` | Ghoomna |
| wait | `Ravi: wait 1s` | Kuch nahi, ruko |

## 3. Bolna

| Move | Example |
|---|---|
| say | `Ravi: say Arre yaar, kya baat hai! 2s` |
| talk | `Ravi: talk 2s`: sirf muh chalta hai, na bubble na awaaz. Jab narrator bol raha ho aur character bolta hua dikhna chahiye (`+Ravi: talk 2s`) |
| say, bhaav ke saath | `Ravi (gusse mein): say Tum kahan the? 2s` (section 13 mein poora format) |

Bubble dikhta hai, muh chalta hai, aur Prepare audio dabane par awaaz banti hai. Awaaz likhe hue time se lambi ho to line apne aap utni lambi ho jaati hai, taaki agli line uske upar na bole. Sound effects bhi saath mein khisak jaate hain.
Lambi line ke liye zyada time do (lagbhag 3-4 shabd = 1 second).

### Narrator (poori video par ek awaaz)

YouTube ki explainer ya kahani wali video ki tarah: ek awaaz samjhati rehti hai aur scenes chalte rehte hain.

```
Narrator: Ek gaon mein Ravi naam ka ladka rehta tha.
Ravi: walk right 2s
Ravi: wave
Narrator (hairan): Ek din use raaste mein ek dabba mila!
Ravi: look down 1s
```

- Cast mein jodna nahi hai, screen par koi nahi dikhta. `Sutradhar:` aur `Voiceover:` bhi chalte hain. `say` likhna zaroori nahi.
- Narrator line ke neeche ki moves usi line ke SAATH shuru hoti hain. Agli `Narrator` line tab shuru hoti hai jab pichli khatam ho aur beech ki moves bhi ho jaayein.
- Lagataar kai `Narrator` lines ek ke baad ek bolti hain, aur neeche ki moves pehli line ke saath shuru hoti hain.
- Time (`3s`) likhna zaroori nahi: Prepare audio ke baad line asli awaaz jitni lambi ho jaati hai, aur scene narrator ke khatam hone tak chalta hai. `5s` likhoge to line kam se kam 5 second lambi rahegi.
- `Narrator: wait 1s`: neeche ki moves narrator ke chup hone tak rukti hain, phir 1 second aur.
- Character ki `say` line narrator ke chup hone ka intezaar karti hai, taaki dono ek saath na bolein. Jaan-boojhkar saath chahiye to `+` lagao.
- Bhaav (`Narrator (raaz bhari): ...`) characters jaisa hi chalta hai. Ek line mein 600 akshar tak.
- Awaaz, caption aur "sirf narrator" wali setting: section 13. Manifest mein: section 14.

## 4. Face and body (expressions)

| Move | Example |
|---|---|
| blink | `Ravi: blink` |
| wink | `Ravi: wink left` |
| close eyes | `Ravi: close eyes 1.5s` |
| smile | `Ravi: smile 1.5s` |
| frown | `Ravi: frown 1.5s` |
| sad | `Ravi: sad 2s` |
| surprised | `Ravi: surprised 1.2s` |
| angry | `Ravi: angry 1.5s` |
| laugh | `Ravi: laugh 1.5s` |
| look | `Ravi: look left 1s` (left/right/up/down) |
| brows up | `Ravi: brows up 1s` |
| shrug | `Ravi: shrug 1.2s` |
| tilt head | `Ravi: tilt head left 1s` |
| scratch head | `Ravi: scratch head 1.5s` |
| cross arms | `Ravi: cross arms 2s` |
| hands on hips | `Ravi: hands on hips 2s` |
| point | `Ravi: point right 1.5s` |
| thumbs up | `Ravi: thumbs up 1.5s` |
| tense | `Ravi: tense 1.5s` |
| shiver | `Ravi: shiver 1.5s` |
| snore | `Ravi: snore 3s` (Zzz ke saath) |
| fingers (sirf 2.5D characters) | `Bapi: fingers fist 2s`, `Bapi: fingers count 3 2s`, `Bapi: fingers left point 1s` |

**fingers** ke shabd: `open`, `flat`, `fist`, `point`, `thumb`, `hold`, `wiggle`, `relax`, aur `count 1` se `count 5` (haath khud upar uthta hai). `left` ya `right` likho to sirf wahi haath. Ravi jaise purane characters ki ungliyan alag nahi hoti, isliye unpar `count` se sirf haath uthta hai.

Ye moves Ravi, Meera aur **chalte chehre wale characters** par poore dikhte hain. App ke saare purane characters
(Arjun, Dadi, Golu, Tenali, Urmila aur baaki, kul 27) aur Gappu ka chehra ab chalta hai. Unka normal chehra pehle jaisa hi hai.
Tenali aur Inspector ki bhaunh pagdi aur topi ke neeche hai, isliye wahan sirf aankhein aur muh badalte hain. Don ke kaale chashme ke
peeche aankhein nahi dikhti, uski bhaunh aur muh badalte hain.
Jis naye character ka chehra sir ki picture mein hi bana ho (aankh-muh ki alag pictures na hon), uske chehre par
blink/smile/frown jaise moves nahi dikhte. Tilt, shrug, laugh, haath-pair wale moves chalte hain.

**Chalta chehra (naye characters ke liye):** sir ki picture bina aankh aur muh ke banao, aur aankhein aur muh alag pictures mein, sir ki picture jitne hi canvas par, transparent background.

- Aankhein: `naam_eyes_normal.png`, `_closed`, `_happy`, `_laugh`, `_surprised`, `_angry`, `_sad`, `_scared`
- Muh: `naam_mouth_normal.png`, `_talk`, `_shout`, `_happy`, `_laugh`, `_surprised`, `_angry`, `_sad`, `_scared`
- Zaroori: `eyes_normal`, `eyes_closed`, `mouth_normal`, `mouth_talk`. Baaki na hon to milta-julta ya normal chehra dikhta hai.
- Bolte waqt muh khud chalta hai, aur line ka bhaav (`tone`) chehra chunta hai: happy, excited, joking = `happy`; surprised, confused = `surprised`; angry = `angry`; sad, crying = `sad`; scared, worried = `scared`. `loud` ho to `shout` wala muh. Calm, serious aur mysterious mein chehra normal rehta hai.
- `smile`, `laugh`, `surprised`, `angry`, `frown`, `sad`, `blink`, `wink`, `close eyes`, `look` seedhe chehra badalte hain. `shiver` aur `tense` dara hua, `clap`, `dance` aur `thumbs up` khush chehra dikhate hain.
- Beech-beech mein aankhein khud jhapakti hain.
- **Record** dabane par app pehle saari pictures load hone ka intezaar karti hai ("Loading the pictures…"), taaki kisi frame mein chehra gayab na ho. Phir kuch second "Getting the recorder ready…" dikhta hai (section 17).
- Pictures character ke folder ki zip mein daalo, ya app mein Edit > Body part pictures > Piece mein "Eyes" ya "Mouth" chunkar jodo.
- Example: `stories/gappu-ka-note.zip` ("Gappu ka note", 9:16, 3 scenes). Isme naya character Gappu, do detailed backgrounds (`Bazaar Gali`, `Samosa Dukaan`), saare chehre aur camera zoom hain. Pictures banane ke niyam: `AI-STORY-GUIDE.md` section 16, "The face pictures".
- Bada example: `stories/bangalore-ka-signal.zip` ("Bangalore ka Signal", 9:16, 8 scenes, sirf narrator). Isme chaar naye chalte chehre wale dost hain: `Montu` (hamesha bhookha), `Rinki` (plan wali), `Zoya` (camera wali), `Kittu` (map wala). Saath mein Bangalore ke 4 backgrounds, taxi, signal, ghongha, dosa aur chhata.
- Naye saal ki story: `stories/naye-saal-ka-countdown.zip` ("Naye Saal ka Countdown", 9:16, 11 scenes, lagbhag 70 second, characters ki apni awaaz). Wahi chaar dost, aur do naye: `Sharma Aunty` (padosan, chappal wali) aur `Boss` (phone ki video call par, takla, moochh wala). Import ke baad in dono ki awaaz Audio tab mein chuno.
- `stories/naye-saal-layers.zip`: usi story ke backgrounds alag-alag parat mein (aasmaan, door ki building, deewar, lights). Ye story nahi hai, import mat karo. Video editor mein parallax banane ke liye hai. App mein hi parallax chahiye to parat ko manifest ke `background_layers` mein do (section 11).
- Tip: haath mein cheez pakdani ho to `Ravi: pose sR=2.5 eR=0.3 0.1s` (haath upar) lagao, aur cheez ki picture lambi banao: cheez upar, neeche khaali transparent jagah. Andhera dikhana ho to poore stage jitni, aadhi-transparent kaali picture prop banakar x 100 par rakho.
- Tip: jo zyada right mein khada hai wo aage dikhta hai. Isliye overtake karne wali cheez ka x thoda bada rakho (taxi 20, ghongha 22). Cheez ko sir ke upar tairana ho to picture lambi banao aur neeche khaali transparent jagah chhodo (jaise chhata).

## 5. Poses

- Haath se banaya pose: `Ravi: pose 1s sR=1.2 eR=0.5` (Pose mode se ye line apne aap banti hai)
- Naam se saved pose: `Arjun: pose hands up 1s` (Edit > Poses mein naam se save karo)
- Normal par wapas: `Ravi: pose reset`
- Character pack (puppet-characters-v8.zip) ke har character mein ye 4 pose pehle se saved hain: `hands up`, `namaste`, `arms open`, `thinking`. Jaise `Dadi: pose namaste 1s` ya `Don: pose arms open 1s`.

## 6. Props aur gaadi

| Move | Example |
|---|---|
| ride | `Ravi: ride Bike` (bike, cycle, car). Car mein pehla banda aage ki khidki mein, doosra peeche ki khidki mein dikhta hai |
| get off | `Ravi: get off` |
| drive / roll | prop ke liye, jaise `Ball: roll right 2s` |
| hide / show | `Rath: hide`, `Rath: show`. Turant gayab ya haazir, character par bhi chalta hai. Baad mein aane wale ke liye scene ki pehli line `Naam: hide` likho |

Note (Car): car mein baithne par sirf chehra aur kandhe khidki mein dikhte hain, pair bahar nahi nikalte. Car mein 2 khidkiyan hain, to ek car mein 2 hi log baithao:
pehle jiski `ride Car` line aaye wo aage, doosra peeche. Teesra banda aage wale ke upar aa jayega, use `Cycle` ya `Bike` do. Ek picture wale character bhi car mein baith sakte hain.

## 7. Camera

| Line | Kya karta hai |
|---|---|
| `Camera: zoom in on Ravi 1s` | Ravi par zoom |
| `Camera: zoom 2 1s` | 2 guna zoom |
| `Camera: zoom out 1s` | Zoom out |
| `Camera: pan right 1.5s` / `pan left` | Camera khiskana |
| `Camera: follow Ravi 1s` | Ravi ke saath chalna |
| `Camera: shake 0.8s` | Jhatka (shock wala moment) |
| `Camera: reset 1s` | Normal view |

## 8. Screen effects (FX)

| Line | Kya karta hai |
|---|---|
| `FX: fireworks 3s` | Pataake |
| `FX: confetti 3s` | Rangeen kagaz |
| `FX: text Happy New Year! 3s` | Badi text screen par |
| `FX: flash` | Safed chamak |

## 9. Scene transitions (Scene setup mein chuno, script mein nahi)

None (cut), Fade, Fade through black, White flash, Zoom in, Zoom out, Slide left, Slide up, Wipe, Circle open.

## 10. Characters (version 8 pack)

Purane (naye shading ke saath, same naam): Arjun, Priya, Verma Ji, Meenu, Kaka, Bunty, Golu, Pinky, Chintu, Sharma Uncle.
Naye: Dadi (grandma), Papa, Mummy, Madam (teacher), Dr Mehta (doctor), Lala Ji (dukaandaar), Inspector (police), Don (villain), Rahul (teenager).
Cartoon (drawn by the app): Ravi, Meera.
Baad mein jode gaye: Tenali, Raja Krishnadev, Sharda, Kallu, Mallu, Lakshman. Poori aur taaza list `AI-STORY-GUIDE.md` ke section 4 mein hai, app use khud update karti hai.
Bachche (Meenu, Bunty, Golu, Pinky, Chintu) ke liye cast mein Size 80-85% rakho, bade 100%.
Har character ka "Look" Edit mein: 3D shading (default) ya Flat.

### 2.5D character: Bapi

Bapi (Odisha ke gaon ka 10 saal ka ladka) pehla **2.5D character** hai. Ye 2D Studio mein chalta hai, 3D model nahi hai: 30 paint ki hui layers (baal, chehra, aankh ki putli, naak, gamucha, aasteen, hatheli...) apni-apni gehrai se hilti hain, naram roshni aur parchhai ke saath.
- **Jodna:** project kholo > Characters & backgrounds > "Import a zip" > `stories/bapi-character.zip`. Phir Edit > Voice mein awaaz chuno. "Import manifest" button se bhi chalega: story ki jagah sirf character wali zip ho to app character hi jodta hai (dashboard par ho to naya project bana kar). Naye version ke baad pehli baar page reload karo (Ctrl+R).
- **Apne aap hota hai:** saans, palak jhapakna, nazar ghoomna, sir aur ungliyon ka halka hilna, bolte waqt haath ke ishaare, gamucha ka jhoolna. Script mein kuch likhna nahi padta.
- **Moves:** baaki characters wale saare moves, poses aur tone chalte hain. Haath move ke hisaab se khud badalta hai (wave = khula, point = ek ungli, thumbs up = angutha, angry = mutthi). Ungliyan khud chalani ho to `fingers` (section 4).
- **Size:** purane characters ke saath 70-75% rakho. Rath Ka Pahiya ke 2.5D dost (neeche) sab ek hi size par rakho. Close-up mein bhi saaf rehta hai.
- Iski pictures Edit mein ek-ek karke nahi badalti. Layers code se banti hain: `.venv/Scripts/python tools/paint25.py bapi` (`torch` aur `scipy` chahiye). Jodne aur hilane wala code `web/3d/rig25.js` mein hai.

### Rath Ka Pahiya: paanch aur 2.5D characters

Bapi jaisi hi paint ki hui layers, apni saans, palak, ungliyan aur aankhein:

| Naam | Kaun |
|---|---|
| `Meena` | 9 saal ki samajhdar ladki, do chotiyan, teal frock |
| `Chhotu` | 6 saal ka bhookha chhota bhai, dhaari wali t-shirt |
| `Dadi Maa` | dadi, chashma, Odisha wali saree. App mein purani `Dadi` pehle se hai, isliye naam alag hai |
| `Sarpanch Babu` | pagdi aur moochh wale sarpanch |
| `Laxmi` | Dadi ki bakri, gale mein ghanti |

- **Sabka size ek jaisa rakho** (story mein 84). Asli lambai picture mein hi hai: Chhotu sabse chhota, Sarpanch sabse lamba.
- Chaaron named pose chalte hain: `hands up`, `namaste`, `arms open`, `thinking` (Laxmi ke nahi). Bapi ke liye purani zip import ki thi to naya `bapi-character.zip` dobara import karo, tab uske pose bhi aa jaayenge.
- **Laxmi:** walk, run, jump, nod, turn chalte hain. `look down` = khaati aur chabaati hai, `talk` = muh kholti hai (saath mein `bleat.wav`), `sit` = let jaati hai. Haath wale moves uspar kuch nahi karte.
- Lambi saree aur frock mein `sit` aur `bow` utne achhe nahi dikhte.
- Inhe badalna ho: `.venv/Scripts/python tools/paint25_village.py meena chhotu dadi sarpanch laxmi`. Kisi character ki lambai, sir, haath ka size json ke `"rig"` mein hota hai, bakri ke liye `"body": "goat"`.
- **Story:** `stories/rath-ka-pahiya.zip` ("Rath Ka Pahiya", 16:9, 10 scenes, lagbhag 5 minute 40 second, narrator aur dialogue). Chhe characters isi zip mein hain. Import ke baad har character ki awaaz Edit > Voice mein chuno, warna sab ek hi awaaz mein bolenge. Kahani badalni ho to `tools/story_rath.py`.

### Apne 2D character ko 2.5D banana (`tools/make25.py`)

Purane flat character (8 PNG + `naam.json`) ko Bapi jaisi naram roshni, chamak aur parchhai deta hai. AI nahi hai, internet nahi chahiye, sab laptop par hota hai. Naya 3D character banane ki zaroorat nahi: seedha 2D banao aur button dabao.

**App mein (sabse aasan):** Characters & backgrounds > character ke card par **"Make 2.5D copy"**.
- Naya character `<naam>-3D` banta hai, jaise `Rinki-3D`. **Purana character waisa hi rehta hai.** Awaaz, joints aur poses naye mein bhi wahi hote hain.
- Card par progress dikhti hai ("Painting 7 of 25…"), lagbhag aadha minute. Tab tak page khula rakho. Galti ho to wajah card par hi likhi aati hai, saath mein "Try again".
- Script mein naya naam likho: `Rinki-3D: walk right 2s`. Ya cast mein use purana naam de do (alias), tab script badalni nahi padti.
- Button import kiye hue characters par aata hai (body parts ya ek picture). Cartoon (Ravi, Meera), 3D model aur jo pehle se 2.5D hain (Bapi, naya Montu) un par nahi aata.
- `<naam>-3D` pehle se ho to dobara nahi banta: pehle use hatao. Saved characters mein ho to wahan "Add here" dabao.
- Ek picture wale character ka background transparent hona chahiye.
- Jin characters mein shading pehle se bani hai (Arjun, Dadi...) unme farak kam dikhta hai. Flat doodle wale (Rinki, Zoya, Kittu) mein sabse zyada.

**Command se (zip ke liye):**

```powershell
.venv/Scripts/python tools/make25.py character stories/bangalore-ka-signal.zip --only montu
```

- Folder, character zip ya poori story ki zip, teeno chalte hain. `--only` na do to us zip ke saare characters bante hain. Ek character mein lagbhag aadha minute.
- **Asli pictures nahi badalti.** Nayi copy `stories/2.5d/montu-character.zip` mein banti hai, saath mein pehle/baad ki picture `montu-before-after.png`. Pehle use dekho.
- **Jodna:** Characters & backgrounds > "Import a zip". Naam wahi hai, isliye us project aur characters ki library mein Montu ki pictures nayi ho jaayengi. Awaaz, script aur joints wahi rehte hain. Purana look wapas chahiye to purani zip dobara import karo.
- App khud jodta hai: haath ki parchhai pet par, sir ki parchhai gale par, halki saans. Ye Edit > Look > "2.5D" se hota hai (button ye khud laga deta hai), json mein `"look": "2.5d"`.
- **Bapi se farak:** ungliyan, putli ka ghoomna aur kapde ka jhoolna nahi aata, kyunki 8 tukdon mein wo alag nahi hain. Patle kaale haath-pair (Montu jaise) patle hi rehte hain, bas gol dikhte hain.
- Sabse achha result: saaf flat rang, ek jaisi kaali outline, picture mein pehle se shading na ho.

**Naya character jodna:** ek zip chahiye jismein ek folder ho, 8 pictures (head, body, upperarm, forearm, hand, thigh, shin, foot) aur ek `naam.json` (joints aur poses). Chehra hilana ho to aankh aur muh ki alag pictures bhi (section 4). Pictures PNG, transparent background. File naam jaise `robo_head.png`, usi se character ka naam `Robo` banta hai. Poore niyam, sizes, joints aur Robo ka example `AI-STORY-GUIDE.md` ke section 16 mein hain.
- Import: project kholo > Characters & backgrounds > "Import a zip". Phir Edit > Voice mein awaaz chuno (shuru mein natural Hindi voice hoti hai, json se voice nahi lagti).
- **Naam naya rakho.** Pehle se maujood naam doge to us character ki pictures badal jaayengi.

## 11. Backgrounds (built in)

Park, Night city. Apne background Characters & backgrounds mein upload kar sakte ho.

**Gehrai wala background (2.5D parallax):** ek jagah ki teen picture: door ka hissa, beech ka (ghar, ped, zameen) aur saamne ka (kinare ke patte). Camera zoom ya pan kare to door wala kam hilta hai aur saamne wala zyada, aur patte logon ke aage aate hain. Manifest mein:

```json
"background": "images/aangan.webp",
"background_layers": [ { "image": "images/aangan_mid.webp", "depth": 0.8 }, { "image": "images/aangan_front.webp", "depth": 1.5 } ]
```

- **Ek flat picture se parat banana:** `tools/make25.py` aasmaan ko alag parat banata hai, peeche ki khaali jagah bharta hai aur roshni daalta hai. Kamre (jahan aasmaan nahi) ko sirf roshni milti hai, parat nahi:

```powershell
.venv/Scripts/python tools/make25.py background stories/bangalore-ka-signal.zip:images/road-day.jpg
```

  Parat, manifest ki lines (`road-day.json`) aur `road-day-before-after.png` `stories/2.5d/` mein bante hain. Nayi pictures story zip ke `images/` mein daalo aur lines scene mein. Farsh galat jagah mile to `--ground 0.72`, kamre mein galti se aasmaan mile to `--no-sky`, shaam ka narangi aasmaan na mile to `--sky`. Khambha, ped ya kamre ka saaman alag parat mein chahiye to uske kone `--cut` file mein do (`python tools/make25.py background -h`).
- `depth` 1 = jahan log khade hain, 1 se kam = door, 1 se zyada = logon ke aage. Door wali picture 0.4 par hai, badalna ho to `"background_depth"`.
- Abhi ye sirf manifest se judta hai, upload button se nahi. Purane ek-picture wale background bilkul pehle jaise hain.
- Rath Ka Pahiya ke chhe background: aangan (jhoti chita), Bapi ka ghar raat mein, dhaan ke khet, talaab, mandir chowk (pattachitra), Rath Yatra road. Banane wala code: `tools/paint25_places.py`, saamaan (rath, pahiye...): `tools/paint25_props.py`.

## 12. Normal kahani ko script mein badalne ka tarika

1. Kahani ko 2-4 scenes mein todo. Har scene ka naam, background, transition aur cast likho.
2. Har dialogue ko `Naam: say ... Xs` banao, Roman Hinglish mein.
3. Dialogue ke saath bhaav (emotion) ke liye `+Naam: smile/sad/angry ...` same time ka.
4. Shock ya twist par `Camera: zoom in on Naam` aur `Camera: shake`, phir `Camera: reset`.
5. Pehle 3 second mein hook rakho (koi surprise ya sawaal).
6. End mein audience se sawaal: `Naam: say Aap hote to kya karte? Comment karo! 3s`
7. Total time jodkar check karo (Shorts ke liye 60 second se kam).
8. Explainer ya kahani sunane wali video ho to `Narrator: ...` lines likho (section 3), aur har line ke neeche uske saath chalne wali moves.

## 13. Awaaz (voices)

Sab characters, naye bhi, shuru se `Hindi, natural` mein bolte hain. Jise `My voice` di hai wo waisi hi rehti hai.

**Sabse aasaan: "Voice" window**
- **Scenes tab > "Voices":** is scene ke har character aur narrator ki awaaz yahan dikhti hai. "Change" dabao.
- **Characters & backgrounds > character ke card par "Voice".**
- **Ready voices:** model chuno (Parler, Chatterbox, Piper, Sarvam, ElevenLabs...), phir awaaz. "Listen" se pehle sun lo.
- **Custom: my own voice:** naam likho, permission par tick karo, phir "Record (15 seconds)" ya "Upload a clip". Nayi awaaz apne aap chun li jaati hai.
- **Kahan lage:** "Only in this project" = sirf is project mein, character ki apni awaaz wahi rehti hai. "Everywhere" = character ki apni awaaz badal jaati hai, sab projects mein. Narrator ki awaaz poore project mein lagti hai.
- Save dabane tak kuch nahi badalta. Save ke baad Prepare audio dabao: sirf badli hui lines nayi banti hain.
- "Only in this project" wali awaaz baad mein jode gaye naye scene mein bhi lagti hai.

Awaaz Audio tab ya character ke Edit mein bhi chun sakte ho:
- `Hindi, natural (Chatterbox)`: sabse natural Hindi awaaz, monetized videos ke liye free (MIT license). Ek baar Audio tab mein "Set up natural voices" dabana padta hai. Ye model kabhi kabhi aakhri shabd ke baad bhi badbadata hai, isliye app use wahin rok kar clip ko chuppi par kaat deti hai.
- `My voice: ...`: Audio tab mein "Record my voice (15 seconds)" se apni awaaz copy karo, aur "Use it for" mein character chuno. Sirf apni awaaz, ya jiski permission ho.
  - **Voice balance (`http://127.0.0.1:8765/voice-balance`, or Audio tab > Custom voices > "Open the voice balance page"):** cleans the recording of a copied voice, evens out its tone, makes it higher or lower, and plays a line before and after. Pick a **Tone** there to hear it in that voice. **Tone strength** sets how much a tone may change the voice: lower it if the voice stops sounding like the person. Press **Use this for the voice** to keep it, then Prepare audio again. New recordings start with balance on; older voices stay as they are until you change them. The recording itself is never changed.
- Dhyan do: `Hindi, natural` ek hi awaaz hai, to sab characters ek jaise sunte hain. Alag awaaz ke liye `My voice` ya Piper chuno.
- `Hindi, Rohit / Divya / Aman / Rani (Parler)`: chaar alag Hindi awaazein (Rohit, Aman mard; Divya, Rani aurat), monetized videos ke liye free (Apache 2.0). Kaise bole ye bhi likh sakte ho:
  - Character ke Edit mein Parler voice chuno. Neeche "How this voice speaks" mein likho, jaise `buzurg aurat, dheere bolti hai` ya `jawan, tez bolta hai, khush`.
  - Samajhne wale shabd: umar (`buzurg`, `jawan`, `bachcha`), speed (`dheere`, `bahut dheere`, `tez`), awaaz (`bhaari`, `patli`, `dheemi awaaz`, `tez awaaz`), mood (`khush`, `udaas`, `gussa`, `dara hua`, `josh`, `pyaar se`, `shaant`). Poori English line bhi chalti hai.
  - Field ke neeche dikhta hai model ko English mein kya bataya jayega, aur kaunsa shabd samajh nahi aaya.
  - Description badloge to us character ki lines nayi banengi. Purani description wapas likhoge to purani awaaz turant milegi.
  - Mood sirf ishaara hai: Hindi mein emotion is model par poori tarah test nahi hua. Model banane walon ki salah Hindi ke liye Rohit aur Divya hai.
  - Setup ek baar: Audio tab > Voice > "Parler" tab mein "Set up Parler voices", ya Mac par `setup_parler_mac.command`, Windows par `setup_parler_windows.bat`. Hugging Face login zaroori hai (steps README mein).
- `Hindi, Swara / Madhur (Microsoft Edge), testing only`: Microsoft ki online awaazein (Swara aurat, Madhur mard). English India ke liye Neerja aur Prabhat bhi hain, `Language` = `English` mein.
  - **Sirf test ke liye.** Ye Microsoft ki awaazein use karne ka unofficial tarika hai. Monetized video ke liye saaf ijazat nahi hai, isliye publish karne wali video mein doosri voice chuno. App mein har jagah "testing only" likha hai, aur Make final video ke note mein bhi yaad dilaya jaata hai.
  - Internet chahiye, aur har line Microsoft ko bheji jaati hai. Nayi line aam taur par 2 se 10 second leti hai, kabhi zyada. Service kabhi bhi band ho sakti hai.
  - Kahan: voice test page par Swara aur Madhur ke card par tick lagao, ya character ke Edit > Voice mein chuno. Narrator ki voice mein bhi hai. Kisi purane character ki voice apne aap nahi badalti.
  - Tone chalta hai: app bani hui clip ki pitch, raftaar aur zor badalti hai. Ek line Microsoft se ek hi baar mangni padti hai, phir har tone turant banta hai, bina internet ke bhi.
  - Internet na ho ya service jawab na de to line normal Piper voice bolti hai aur note mein wajah aati hai. Phir se try karne ke liye page reload karo aur Prepare audio dabao.
  - Odia nahi hai: Microsoft Edge ki list mein koi Odia awaaz nahi, aur naam se maangne par bhi mana kar deta hai. Odia ke liye Parler ki Manas / Debjani use karo.
  - Doosre computer par pehle se laga app ho to ek baar package lagao: Mac par `.venv/bin/python -m pip install edge-tts`, Windows par `.venv\Scripts\python -m pip install edge-tts`. Naye setup mein ye apne aap lagta hai.
- `Hindi, Shubh / Priya / ... (Sarvam), online`: Sarvam AI ke Bulbul v3 ki 37 Hindi awaazein (23 mard, 14 aurat). Internet aur apni Sarvam API key chahiye.
  - Sarvam Hindi ke liye Shubh, Ashutosh (mard) aur Priya, Suhani (aurat) ki salah deta hai, isliye wo list mein sabse upar hain. Varun ki awaaz bhaari aur dramatic hai: villain ya suspense ke liye.
  - **API key kaise lein:** https://indus.sarvam.ai/key-management kholo, account banao ya login karo, nayi API key banao aur copy karo.
  - **Key kahan daalein:** Audio tab > Voice > "Sarvam" tab > "Sarvam voices: Hindi, online" mein paste karo aur "Save key" dabao. Ya Puppet Studio folder ki `.env` file mein khud likho: `SARVAM_API_KEY=tumhari_key`. Ye file git mein nahi jaati, aur app key ko dobara kabhi nahi dikhati. Key kisi ko mat bhejo.
  - Paise: har nayi line Sarvam ko bheji jaati hai aur tumhare Sarvam credits kharch karti hai (January 2027 mein Bulbul v3 ka daam 3 rupaye per 1,000 akshar + GST tha, naya daam Sarvam ki site par dekho). Bani hui line save rehti hai, dobara paise nahi lagte.
  - Kahan: character ke Edit > Voice, Audio tab ki Voices list, Narrator's voice, aur voice test page (ek mard aur ek aurat wala card, speaker list se chuno). Kisi purane character ki voice apne aap nahi badalti.
  - Tone chalta hai: app bani hui clip ki pitch, raftaar aur zor badalti hai. Ek line Sarvam se ek hi baar mangni padti hai, phir har tone turant aur muft banta hai.
  - Key na ho, galat ho, credits khatam hon ya internet na ho to line normal Piper voice bolti hai aur note mein wajah aati hai. Theek karke page reload karo aur Prepare audio dabao.
- `Hindi, <name> (ElevenLabs v3)` and `(ElevenLabs v2)`, online: the voices of your own ElevenLabs account, speaking Hindi. Needs the internet and your own ElevenLabs API key.
  - **Two models, every voice has both:**
    - **v3** (Eleven v3): acts each tone itself. The app puts an audio tag before the line: `gusse mein` [angry], `josh mein` [excited], `dukhi` [sad], `rote hue` [crying], `phusphusa ke` [whispers], `zor se` [shouting], `dheere` [slowly], `jaldi` [rushed]. The tag is not spoken, but its letters use a few credits. Lively, and it can sound a little different each time a new line is made.
    - **v2** (Multilingual v2): steadier. Tones are made with its settings and by the app.
    - Lists, cards and notes always say v2 or v3. Voices you picked before v3 came stay on v2. Compare both on the voice test page. All tags are in `studio/eleven.py`, `TAGS`.
  - **Get a key:** open https://elevenlabs.io/app/developers/api-keys, log in, create a key and copy it. If the page asks what the key may do, allow Text to Speech and reading Voices.
  - **Where to put it:** Audio tab > Voice > the tab "ElevenLabs v3" or "ElevenLabs v2" > "ElevenLabs voices: Hindi, online", paste it and press "Save key". The app tries the key at once and loads your voices. The key goes into the `.env` file (`ELEVENLABS_API_KEY=...`), which git leaves out, and the app never shows it again. Never send the key to anyone.
  - Voices that ElevenLabs has checked in Hindi are at the top, marked "speaks Hindi". Added a voice on their site? Press "Refresh voices".
  - Where: a character's Edit > Voice, the Voices list in the Audio tab, Narrator's voice, and the voice test page. No character's voice changes by itself.
  - **Voice Library (popular Hindi voices):** the 50 Hindi voices that most people saved on ElevenLabs, such as "Viraj - Energetic, Clear Narrator", are in every voice list too. "Refresh voices" loads them again.
    - Audio tab > Voice > an ElevenLabs tab > "Voice Library": press "Play sample" to hear a voice (free). Search by name or style to find more, and press "Add" to put one in the app's lists. This changes nothing in your ElevenLabs account.
    - **Free plan limit:** ElevenLabs does not let free plans use Voice Library voices in apps (through the API). The app then marks them "needs a paid plan", and a normal Piper voice speaks those lines. Saving the voice to your ElevenLabs account does not change this. Samples still play, and ElevenLabs' own voices in your account (Alice, Brian, ...) still work. After an upgrade just use the voice: the mark goes away once a line works.
  - Tone with v2 works in two steps: ElevenLabs gets other voice settings (angry, scared, excited, crying, loud: low stability and strong style; calm, serious, tired, soft: high stability; `dheere` and `jaldi`: its speed), then the app changes the pitch, speed and loudness as for every voice. ElevenLabs has no setting that is called "angry", so listen and compare.
  - Cost: each new line uses your ElevenLabs credits. Unlike Sarvam, the same line in another tone can be charged again, because the settings differ. Finished lines are kept and cost nothing again.
  - ElevenLabs' free plan has no commercial license: use a paid plan for videos that earn money.
  - No key, a wrong key, no credits (quota used up) or no internet: a normal Piper voice speaks the line, and the note says why. Fix it, reload the page and press Prepare audio.
- **Voices by model (Audio tab > Voice):** each model has a tab: ElevenLabs v3, ElevenLabs v2, IndicF5, Parler, Chatterbox, My voices, Piper, Sarvam, Microsoft Edge. Click one, and the list for each character shows only that model's voices, with the setup or API key card of that model below it.
  - Opening a tab changes nobody's voice. The voice a character has stays on top as "Now: ..." until you pick another one. The number on a tab shows how many characters use that model.
  - A character's Edit window, the Narrator and the tone test have the same filter: choose `Model` first, then the voice.
- `Odia, Manas / Debjani (Parler)`: Odia awaazein (Manas mard, Debjani aurat). Model card par Odia ke yahi do speakers hain. Wahi Parler setup chalta hai, alag download nahi.
  - Character ke Edit mein `Language` = `Odia` chuno, phir `Voice`. "How this voice speaks" aur "Listen" isme bhi chalte hain, aur bani hui lines save rehti hain.
  - Line Roman Odia mein likho (`Rahul: say Tame kemiti achha? 2s`) ya seedha Odia script mein (`Rahul: say ତମେ କେମିତି ଅଛ? 2s`). Roman wali line khud Odia script mein badalti hai.
  - "Try the voice" ke neeche `Read as:` mein dikhta hai line kaise padhi jayegi. Roman mein kuch akshar ek jaise likhte hain (t = ତ ya ଟ), isliye galat shabd ko Odia script mein likho, ya Audio tab ke "Say it like" mein. Shabd ke beech mein bade akshar bhi chalte hain: `T` ଟ, `D` ଡ଼, `N` ଣ, `L` ଳ.
  - 0 se 20 tak, 30, 40 … 100 aur 1000 ke number Odia mein padhe jaate hain. Baaki number shabdon mein likho.
  - Odia voice sirf Odia bolti hai, wo Hindi line ko Odia mein translate nahi karti. Dialogue Odia mein hi likho.
  - Setup na ho ya awaaz fail ho to line Hindi Piper voice padhti hai, aur app ye bata deta hai.
- Roman se Hindi: Hindi voices ke liye app har Roman line ko pehle Hindi letters mein badalti hai (`surprise`, `bike`, `Bunty`, `gayab` jaise shabd aur aam English shabd bhi). Scripts Roman mein hi likho.
  - Koi naya shabd ya naam galat bole to use Audio tab ke "Say it like" mein Hindi letters mein likho. Hamesha ke liye theek karna ho to `studio/hinglish_words.py` ki `WORDS` list mein `roman=हिंदी` jodo aur app dobara chalao.
  - Roman mein `t` aur `d` do tarah ke hote hain (त/ट, द/ड/ड़), isliye list ke bahar ke shabd mein yahi galti sabse zyada ho sakti hai.
  - Kisi line ke shabd ab alag padhe jaayenge to sirf wahi line Prepare audio mein "new" dikhegi aur dobara banegi. Baaki saved lines waisi hi rehti hain.
  - `hi` line ya vaakya ke shuru mein "Hi" (hello) hai, beech mein "hi" (`main hi`).
- Piper voices (Rohan, Pratham, Priyamvada): bina setup ke aur tez chalti hain, par thodi machine jaisi. 8 GB RAM wale Mac par natural awaaz ki har nayi line mein lagbhag 1 minute lagta hai.
- **Video mein kaun bolega:** Audio tab mein "Who speaks in this video" (har project ki apni setting):
  - `Characters, each in their own voice`: pehle jaisa, har character apni awaaz mein. Script mein `Narrator:` lines hon to wo bhi bolti hain. Shuru se yahi chuna hota hai.
  - `Only the narrator`: poori video mein sirf narrator ki awaaz. Characters ki `say` lines sirf bubble mein dikhti hain, awaaz nahi aati. Characters ki voices badalti nahi, wapas pehla option chuno to phir bolne lagte hain.
  - Wahin **Narrator's voice** chuno (characters wali saari voices hain), Parler ho to "How this voice speaks" likho, aur "Listen" se suno. Shuru mein `Hindi, natural` hoti hai.
  - "Show the narrator's words at the bottom of the video": narrator ke shabd neeche caption mein dikhte hain. Nahi chahiye to tick hata do.
  - Record se pehle Prepare audio dabao, tabhi scenes ko pata chalta hai narrator aur characters kitna lamba bolenge. Bhool jao to Record yaad dilata hai.
- Awaaz sunkar dekhna: character ke Edit mein Voice ke neeche "Try the voice" mein koi line likho aur "Listen" dabao. Jo voice upar chuni hai usi mein bolega, Save se pehle bhi.
  Voice badalkar phir Listen dabao to dono compare kar sakte ho. Rakhni ho to Save, warna Cancel. Ek baar bani line usi voice mein dobara turant chalti hai.
- Voice test page: Audio tab mein "Open the voice test page", ya `http://127.0.0.1:8765/voice-test`. Ek line likho aur Rohit, Divya, Aman, Rani, IndicF5, Chatterbox, Sarvam, ElevenLabs aur Microsoft Edge (Swara, Madhur) mein sunkar compare karo. Isse kisi character ki voice nahi badalti.
  - **Tone**: dropdown se bhaav chuno (jaise `Angry (gusse mein)`) aur Make dabao. Pehle "Normal" banao, phir doosra bhaav: har bhaav ka player voice ke card par rehta hai, to farak sun sakte ho. "Play all" sabko ek ke baad ek bajata hai. Bracket wale shabd hi script mein likhne hain. Farak har voice mein sunai deta hai.
  - **Tone test: one voice, several tones** (lower on the same page): pick a character or any voice, type one line, tick the tones (Normal, Happy, Angry, ...) and press "Make the ticked tones". Choose `Model` first (Characters, ElevenLabs v3, Parler, ...) to shorten the voice list. Each tone gets its own player, side by side, and "Play all" plays them one after another. A character is heard in its own voice, with its "How this voice speaks". If a voice fails, its card says why. Nothing is changed in your characters.
  - "What the voices will read" mein line Hindi script mein dikhti hai. Galat shabd wahin theek karo, warna har voice galat padhegi. Number shabdon mein likho.
  - IndicF5 (MIT license, Apple Silicon Mac ya NVIDIA card wala Windows) ek chhoti clip ki awaaz copy karta hai. Clip 5 se 12 second ki ho, aur uske shabd bilkul wahi likho jo clip mein bole hain. Sirf apni awaaz, ya jiski permission ho.
  - Clip ke shabd page Hindi script mein dikhata hai. Roman mein likho to "Change to Hindi letters" dabao (ya Make dabate hi badal jayega), phir clip sunkar galat shabd theek karo aur Make dobara dabao.
  - Shabd clip ki lambai se bahut kam ya zyada hon to IndicF5 line nahi banata aur card par wajah likhta hai ("The words do not match the sample clip"). Clip mein jo bhi bola hai sab likho, ya doosri clip chuno. Ye jaanch sirf lambai dekhti hai, isliye ek-do galat shabd khud hi pakadne honge.
  - Clip ke aage-peeche ki khamoshi aur lambe pause apne aap hat jaate hain (asli clip file nahi badalti). Bani hui line zyada khaali ho to app ek baar dobara banata hai, phir bhi khaali rahe to "Failed" dikhata hai.
  - IndicF5 characters ke liye bhi hai, neeche dekho. Theek kiye hue shabd clip ke saath yaad rehte hain, aur agli baar wo clip chunne par khud aa jaate hain. Jo character us clip ko pehle se use kar raha hai, uske shabd uske Edit mein badlo.
  - Prepare audio chalte waqt ye page mat chalao, dono ek hi memory use karte hain.
- **Line kaise bolni hai (bhaav):** naam ke baad bracket mein likho. Sirf wahi line waise bolegi, baaki lines character ki normal awaaz mein.
  ```
  Ravi (gusse mein): say Tum kahan the? 2s
  Meera (dukhi, dheere): say Main thak gayi hoon. 3s
  +Golu (phusphusa ke): say Chup! Koi aa raha hai. 2s
  Ravi: say Theek hai, chalo. 2s
  ```
  - Bracket ke saath `say` chhod bhi sakte ho: `Ravi (gusse mein): Tum kahan the? 2s`. Line kisi move ke shabd (jaise look, run, jump) se shuru ho to `say` likhna zaroori hai.
  - Bhaav: gusse mein, dukhi, rote hue, khush, hanste hue, josh mein, darte hue, ghabra kar, pareshan, hairan, pyaar se, sharma kar, taana maarte hue, garv se, thak kar, gidgida kar, shaant, gambhir, raaz bhari. English bhi chalta hai: angry, sad, happy, excited, scared, worried, sarcastic, tired.
  - Raftaar aur zor: dheere, bahut dheere, jaldi, bahut tez, zor se, chilla kar, dheemi awaaz mein, phusphusa ke. Comma se jod sakte ho: `(gusse mein, zor se)`.
  - Bracket ka shabd screen ke bubble mein nahi dikhta aur bola bhi nahi jaata. Jo shabd app na samjhe, use chhod kar note mein bata deta hai.
  - Tone do hisson mein lagta hai, har voice mein (Parler, Chatterbox, IndicF5, Piper, Sarvam, ElevenLabs, Edge, "My voice"):
    1. Voice model ko bhaav bataya jaata hai: Parler ko shabdon mein, Chatterbox ko josh ya shaanti ke roop mein, IndicF5 aur Piper ko sirf raftaar. Hindi mein model bhaav thoda hi dikhata hai.
    2. Isliye app bani hui clip ki pitch, raftaar, zor aur tez-pan bhi badalti hai. Gussa aur josh: oonchi, tez, zor se. Dukhi aur thaka: neechi, dheere, dheemi. Dara hua aur rota hua: kaanpti awaaz. Phusphusana: bina sur ki saans wali awaaz.
    3. Parler aur Chatterbox har baar thodi alag pitch mein bolte hain, isliye kabhi gusse wali line normal se neechi aa jaati thi. App ab clip ko naapti hai aur us voice ki normal awaaz ke hisaab se theek karti hai. Usi line ki bina bhaav wali clip bani ho to usi se milati hai, isse farak sabse saaf hota hai.
  - Bina bhaav wali line mein kuch nahi badalta, aur character ki voice wahi rehti hai.
  - Pehle bani clips dobara voice model se nahi banti: app unhi par tone laga deti hai. Kitna badalna hai, wo `studio/tone.py` ki `FEEL` list mein hai.
  - Character ke "How this voice speaks" aur line ke bhaav mein takraav ho to line ka bhaav chalta hai.
  - Sunkar dekhna: Edit ke "Try the voice" mein `(gusse mein) Tum kahan the?` likho aur Listen dabao. Audio tab ka Hear aur Prepare audio script se khud lete hain. Bhaav badloge to sirf wahi line nayi banegi.
- `Hindi, IndicF5 (copies a sample clip)`: character ki awaaz ek chhoti clip jaisi (Apple Silicon Mac ya NVIDIA card wala Windows, setup voice test page se). Purane characters apne aap isme nahi badalte, har character ke liye khud chuno.
  - Character ke Edit mein `Voice` mein ise chuno. Phir `Sample clip` mein clip chuno: model ki apni example (ek aurat), "My voice" wali awaaz, ya voice test page par jodi hui clip. Clip wahin sun sakte ho.
  - "Exactly what is said in the clip" mein clip ke saare shabd likho. Roman mein likhoge to Listen ya Save dabate hi Hindi letters mein badal kar rukta hai: galat shabd theek karo, phir button dobara dabao.
  - Listen aur Prepare audio dono isme chalte hain, aur bani hui lines save rehti hain. Clip ya uske shabd badloge to us character ki lines nayi banengi.
  - Jaanch wahi hai jo test page par hai: shabd clip ki lambai se match na karein to "Failed" aur wajah, khaali jagah apne aap hatti hai, kharab line ek baar dobara banti hai. Prepare audio mein Failed line khaali rehti hai aur button phir se dikhta hai.
  - Final video banate waqt koi IndicF5 line fail ho to video nahi rukta: wo line normal Hindi voice bolti hai aur note mein wajah aati hai. IndicF5 ka setup na ho (jaise bina NVIDIA card wale Windows par) to bhi normal voice bolti hai.
  - Audio tab ki Voices list mein bhi har clip ke naam se milta hai. Custom voice delete karoge to use copy karne wale character normal voice par laut jaate hain.

## 14. Manifest: poori story ek file se

`manifest.json` mein saare scenes ek saath likho: naam, background, transition, cast aur script. Import karte hi sab ban jaata hai.

**Import:** Home page par "Import manifest" se naya project banta hai. Project ke andar Scenes tab mein "Import manifest" us project ke aakhir mein scenes jodta hai, purane scenes nahi badalte.
Teen tarike: ek zip (manifest.json + images), ya manifest.json aur images ek saath select karke, ya sirf manifest.json. Sirf manifest.json chuno aur usme images ke naam hon to app khud un images ko maangta hai ("Choose pictures").
Import se pehle page purana ho (app update hui par tab khula raha) to app "Reload the page" kehti hai: Cmd+R dabao aur dobara import karo. Script mein `[object Object]` dikhe to wajah yahi hai: wo project delete karo, page reload karo aur zip dobara import karo.
**Play:** import ke baad "Play all scenes, one after another" apne aap on hota hai, to Play dabate hi saare scenes chalte hain. Drag ya Pose mode ke liye ise off karo.

**Scenes list saath chalti hai:** Play ya recording ke dauraan left ki scenes list mein wahi scene chuna hua dikhta hai jo abhi chal raha hai, aur list apne aap us tak scroll hoti hai. Scenes tab mein uska setup aur script bhi khulta hai.
- Kisi scene mein kuch likh rahe ho to wo scene khula rehta hai, sirf chalte scene ka number laal hota hai.
- Record & export tab mein bhi ab ye list hai. Scene par click karo to video wahan pahunchta hai (recording ke dauraan click band).
**Export:** Scenes tab mein "Export manifest". Project mein apni images hain to zip banti hai, warna .json file.

Ready example: `stories/dadi-ki-dawai.zip` (4 scenes). Khuli files `stories/dadi-ki-dawai/` mein hain.
Saare bhaav ek saath sunne ke liye `stories/saare-tone-test.zip` import karo: 26 lines, har line par screen par bhaav ka naam aata hai.

`stories/` ki sabhi stories mein ab bhaav hai: `dadi-gayab`, `dadi-ki-dawai`, `band-ghar-ka-raaz`, `new-year-surprise`, `awaaz-test` aur `hindi-awaaz-test`.
Bhaav wala example: `stories/new-year-surprise.zip` (3 scenes). Har dialogue mein bracket mein likha hai ki line kaise bolni hai, jaise `Bunty (dukhi): say Iss saal New Year akele? 2.5s`.
Train wali story: `stories/hilta-hua-bag.zip` ("Hilta hua bag", 9:16, 6 scenes, lagbhag 73 second). Dadi ke bag mein "achaar" hai, par bag khud hil raha hai. Dadi, Golu, Sharma Uncle aur Verma Ji (TT Babu bane hain) apni saved voice mein bolte hain. Har line mein bhaav aur Hindi `voice_text` hai.
- Iske 4 backgrounds: `Platform Subah`, `Platform Shaam`, `Train Ke Andar`, `Khet Aur Patri`. Iske 6 items: chai ka thela, band bag, khula bag (bakri ke saath), ticket khaati bakri, suitcase, train (vehicle).
- Import ke baad ye us project ke "Characters & backgrounds" mein dikhte hain. Doosri story ke manifest mein bhi `"background": "Train Ke Andar"` likh sakte ho, jab tak ye project app mein hai.
Awaaz jaanchne ke liye: `stories/awaaz-test.zip` (1 scene, 7 chhoti-badi lines, bhaav ke saath). Ravi, Meera aur Priya apni saved voice mein bolte hain. Ye saaf sunai de par koi purani story nahi, to dikkat us story ke shabdon mein hai, voice mein nahi. Bina bhaav ke sunna ho to bracket hata do. Galat bola shabd Audio tab ke "Say it like" mein Hindi letters mein likhkar theek karo.

```json
{
  "puppet_studio_manifest": 1,
  "name": "Dadi ki dawai",
  "aspect": "16:9",
  "narrator": { "voice": "Rohit", "speaks": "shaant awaaz" },
  "voices": {
    "Dadi": { "voice": "Rani", "speaks": "buzurg aurat, dheere bolti hai" },
    "Beta": { "voice": "Aman", "speaks": "jawan, pareshan" }
  },
  "scenes": [
    {
      "name": "Dadi beemar hai",
      "background": "ghar.png",
      "transition": "fade",
      "transition_seconds": 0.6,
      "cast": [
        { "character": "Dadi", "x": 45, "size": 100 },
        { "character": "Rahul", "as": "Beta", "x": 78, "size": 95 },
        { "character": "Bike", "x": 15 }
      ],
      "script": [
        "Dadi: say Arre beta, sar dard kar raha hai. 3s",
        "+Dadi: sad 3s",
        { "line": "Beta: run right 1.5s", "sound": { "file": "sting.wav", "volume": 0.6 } },
        "Beta: say Dadi! Kya hua? 2s"
      ],
      "sounds": [ { "time": 0, "file": "hook.wav", "volume": 0.7 } ]
    }
  ]
}
```

| Field | Kya likhna hai |
|---|---|
| name (sabse upar) | Project ka naam |
| aspect | `9:16` (Shorts) ya `16:9`. Na likho to `9:16` |
| background | `park`, `night`, ek color jaise `#bfe3ee`, image file ka naam jaise `ghar.png`, ya kisi project mein pehle se upload kiye background ka naam. Na likho to `park` |
| transition | `none`, `fade`, `black`, `white`, `zoom`, `zoomout`, `slide`, `slideup`, `wipe`, `circle` |
| transition_seconds | 0.1 se 3 |
| cast: character | Saved character ka naam, ya `Bike`, `Cycle`, `Car`, `Ball`, `Circle`, `Box`, `Star` |
| cast: as | Script mein alag naam chahiye to (zaroori nahi) |
| cast: x | Jagah: 1 (left) se 100 (right). Na likho to khaali jagah |
| cast: size | 20 se 300. Na likho to 100 |
| cast: image, type, rolls | Apna prop: `"image": "thela.png"`, `"type": "prop"` ya `"vehicle"`, gol cheez ke liye `"rolls": true`, neeche parchhai na chahiye (rassi, zameen ke nishaan) to `"shadow": false` |
| background_layers | Zaroori nahi. Gehrai wala background, section 11 |
| script | Lines ki list, isi guide ke rules se. Har item seedhi line hai, ya `{ "line": ..., "tone": ..., "voice_text": ... }` (neeche dekho) |
| script: tone | Line kaise bolni hai, jaise `"excited"`. Zaroori nahi (neeche dekho) |
| voices | Har bolne wale ki awaaz, sirf isi story ke liye (neeche dekho) |
| sounds | time (scene shuru hone ke kitne second baad), file, volume. File pehle se app mein honi chahiye. Hook aur suspense ki sounds neeche hain. Gaon wali sounds: `goat_bell`, `temple_bell`, `bleat`, `hammer`, `munch`, `dhol`, `conch` (sab `.wav`) |
| script: sound | Us line ke shuru hote hi bajne wali sound: `"sound": "sting.wav"` (neeche dekho) |
| say_like | Zaroori nahi. Bolne ka tarika: `{ "likhi line": "jaise bolna hai" }` |

**Sound effects: har story mein**

- Pehle second mein hook: `{ "time": 0, "file": "hook.wav", "volume": 0.7 }` pehle scene ke `sounds` mein.
- Suspense, khulasa ya twist par sting, seedha us line par: `{ "line": "Don: surprised 1.2s", "sound": "sting.wav" }`. Awaaz kam-zyada ya thodi der se: `"sound": { "file": "sting.wav", "volume": 0.6, "after": 0.5 }`. Ek line par do sounds ho to list `[ ... ]`.
- Prepare audio ke baad lines lambi-chhoti hoti hain. Sound apni line ke saath khisak jaati hai, apne moment par hi rehti hai.
- Time baad mein badalna ho: Audio tab > us scene ka "Sound effects".

| Nayi sound | Kab |
|---|---|
| `hook.wav` | Video ka pehla second: hawa aur dhamaka |
| `sting.wav` | "Dun dun dunn", jhatka, khulasa |
| `riser.wav` | Kuch hone se pehle badhta tanaav (2.4s), phir ekdum chup |
| `heartbeat.wav` | Darr, intezaar |
| `thunder.wav` | Raat, khatra, villain ki entry |
| `scratch.wav` | "Ruko, kya?!" wala mazaak |

Ye bhi code se bani hain (`tools/make_sounds.py`), monetized video mein free.

**Har character ki awaaz (`voices`): har story mein**

```json
"voices": {
  "Dadi": { "voice": "Rani", "speaks": "buzurg aurat, dheere bolti hai" },
  "Chor": "Sarvam Varun",
  "Kittu": "own"
}
```

- Naam wahi jo script mein hai (`as` wala). Narrator ki awaaz `narrator` mein.
- **Sirf is story ke scenes mein lagti hai.** Character ki apni awaaz, library aur purane projects nahi badalte. Purane project mein import karo to sirf naye scenes mein lagti hai, narrator ki bhi.
- Kya likh sakte ho: `Rohit`, `Aman`, `Divya`, `Rani` (`speaks` inhi chaar mein chalta hai), `natural`, `hi_IN-rohan-medium`, `Sarvam <naam>`, `ElevenLabs v3 <naam>`, `My voice: <naam>`. `own` = character ki apni awaaz.
- Awaaz na mile to character apni awaaz mein bolta hai, aur "Please check" mein likha aata hai. Key ya setup baaki ho to wo bhi.
- Badalna ho: Scenes tab > **Voices** > "Change". Ya Audio tab > Voice > **"Voices only in this project"**: wahin "Use own voice" se story wali awaaz hatao.
- Kisi ek scene mein alag awaaz: us scene ke cast mein `"voice"`.
- "Export manifest" sabki awaaz `voices` mein likhta hai.

**Narrator (poori video par ek awaaz), zaroori nahi:**

```json
{
  "puppet_studio_manifest": 1,
  "name": "Barish kaise hoti hai",
  "voice_mode": "narrator",
  "narrator": { "voice": "Rohit", "speaks": "shaant awaaz", "captions": true },
  "scenes": [
    {
      "name": "Sawaal",
      "cast": ["Ravi", "Meera"],
      "narration": [
        "Ek din Ravi aur Meera park mein khel rahe the.",
        { "text": "Tabhi kaale baadal aa gaye!", "tone": "surprised" }
      ],
      "script": ["Ravi: run right 1.5s", "Meera: clap 1.5s", "Narrator: Ravi ne upar dekha.", "Ravi: look up 2s"]
    }
  ]
}
```

| Field | Kya likhna hai |
|---|---|
| voice_mode | `characters` (na likho to yahi) ya `narrator` (sirf narrator bolega, `say` lines sirf bubble) |
| narrator: voice | `Rohit`, `Divya`, `Aman`, `Rani`, `natural`, apni recorded voice ka naam, `Sarvam Shubh` (koi bhi Sarvam speaker, API key chahiye), `ElevenLabs v3 <name>` or `ElevenLabs v2 <name>` (API key needed; without v2 or v3 it is v2), ya Piper ka naam jaise `hi_IN-rohan-medium`. Seedha `"narrator": "Rohit"` bhi chalta hai |
| narrator: speaks | Parler voice kaise bole, jaise `shaant awaaz, dheere` |
| narrator: captions | `false` likho to neeche shabd nahi dikhte |
| narration (scene mein) | Scene shuru hote hi chalne wali baat: ek text, ya list. List ka item text ya `{ "text", "tone", "voice_text" }`. Lamba text vaakyon mein khud toot jaata hai |

- `narration` import ke baad script ke shuru mein `Narrator:` lines ban jaata hai. Beech mein bolwana ho to `script` mein seedha `Narrator: ...` likho.
- Pehle se bane project mein import karo to us project ki narrator setting nahi badalti.
- Ready example: `stories/narrator-example.zip` (3 scenes, sirf narrator, Rohit ki awaaz).
- Poori kahani: `stories/chor-aur-daaku.zip` ("Chor aur Daaku", 16:9, 7 scenes, 24 narration lines, sirf narrator, Rohit ki awaaz). Characters sirf acting karte hain. Har line mein bhaav aur Hindi `voice_text` hai. Don chor bana hai aur Kaka daaku.

**Tone (`tone`), har dialogue ka bhaav, zaroori nahi:**

```json
"script": [
  { "line": "Rahul: say Dadi, main aa gaya! 2s", "tone": "excited" },
  { "line": "+Mummy: say Jaldi dawai lao! 2s", "tone": "urgent, loud" },
  "Dadi (calm): say Arre, main theek hoon. 2.5s",
  "Dadi: smile 1s"
]
```

- `tone` aur naam ke baad ka bracket ek hi cheez hai. Import ke baad script mein `Rahul (excited): say ...` dikhta hai, aur wahin badal sakte ho.
- Alag se kuch dabana nahi padta: Hear, Prepare audio aur final video sab tone khud laga lete hain. Tone na ho to line character ki normal awaaz mein.
- Ek se zyada shabd comma se: `"scared, whispering"`. List bhi chalti hai: `["scared", "whispering"]`.
- `tone` sirf `say` wali line par. Move, Camera ya FX line par ho to chhod diya jaata hai aur "Please check" mein dikhta hai.
- Line ke bracket mein aur `tone` mein alag bhaav ho to bracket wala chalta hai.
- "Export manifest" har bhaav wali line ko `tone` ke saath likhta hai.

Tones jo app samajhti hai (English ya Hinglish, dono chalte hain):

| Tone | Hinglish mein | Kab |
|---|---|---|
| `excited` | `josh mein` | Khushkhabri, plan, hook |
| `happy` | `khush` | Normal khushi, hello |
| `urgent` | `hadbadi mein` | Jaldi karo wali line (thodi tez bhi bolti hai) |
| `surprised` | `hairan` | Twist, "Kya?!" |
| `scared` | `darte hue` | Horror, khatra |
| `worried` | `pareshan` | Chinta |
| `angry` | `gusse mein` | Daant, jhagda |
| `sad` | `dukhi` | Udaas line |
| `crying` | `rote hue` | Rona |
| `calm` | `shaant` | Samjhana, tasalli |
| `loving` | `pyaar se` | Dadi, Mummy |
| `serious` | `gambhir` | Chetavni, zaroori baat |
| `mysterious` | `raaz bhari` | Raaz, suspense |
| `joking` | `mazaak mein` | Comedy |
| `sarcastic` | `taana maarte hue` | Taana |
| `proud` | `garv se` | Shekhi |
| `shy` | `sharma kar` | Jhijhak |
| `tired` | `thak kar` | Thakaan |
| `begging` | `gidgida kar` | Vinti |
| `confused` | `uljhan mein` | Samajh nahi aaya |
| `curious` | `utsuk` | Sawaal |
| `relieved` | `raahat se` | Bach gaye |

Saath mein jodne wale: `whispering` (`phusphusa ke`), `loud` (`zor se`), `slow` (`dheere`), `fast` (`jaldi`).
Ek line mein ek bhaav aur zyada se zyada ek-do jodne wale shabd rakho, jaise `angry, loud`.

Tone har voice mein sunai deta hai: model bhaav ke saath bolta hai, phir app clip ki pitch, raftaar aur zor badalti hai (section 13). Asli acting jaisa rona ya hansna nahi hota: sunkar dekho.

**Hindi voice text (`voice_text`), har line ke liye alag, zaroori nahi:**

```json
"script": [
  { "line": "Golu: say Namaste Meera! 2s", "voice_text": "नमस्ते मीरा!" },
  "Meera: say Kaise ho? 2s"
]
```

- `line` wahi Roman line hai jo screen aur bubble mein dikhti hai. `voice_text` sirf voice padhti hai, seedha, bina Roman se Hindi badle. Bhaav (`Golu (khush): say ...`) pehle jaisa chalta hai.
- `voice_text` na ho to line pehle ki tarah Roman se Hindi mein badalti hai.
- `voice_text` mein sirf bola jaane wala hissa likho: naam, `say` aur time nahi.
- Audio tab mein us line par "Hindi voice text is set" likha aata hai, Hindi letters nahi dikhte. "Remove Hindi voice text" se hatao, ya box mein naya likhkar badlo.
- Script mein Roman line ke shabd badloge to purana `voice_text` us line par nahi lagta, aur line phir Roman se badalti hai.
- Ek scene mein wahi line do baar ho to dono ka `voice_text` ek hi hota hai.
- "Export manifest" ise saath le jaata hai.
- Example: `stories/hindi-awaaz-test.zip` (1 scene, 7 lines, sab mein `voice_text` aur bhaav, jaise `Golu (khush): say Namaste Meera! 2s`; Golu, Meera aur Rahul).

- Sirf `scenes` zaroori hai. Script mein likha saved character cast mein na ho to khud jud jaata hai.
- Characters sirf naam se jaate hain, unki pictures manifest mein nahi hoti. Doosre computer par wo characters pehle se saved hone chahiye. `My voice` wali awaaz bhi usi computer par chalti hai jahan record hui.
- Kuch na mile (image, character, sound) to baaki story phir bhi banti hai, aur "Please check" list mein dikhta hai.

## 15. Git mein kya nahi jaata

`.gitignore` in cheezon ko git se bahar rakhti hai: `data/` (projects, images, recorded awaaz, bani clips, videos, voice models), `.venv` folders, `__pycache__`, `*.new`, logs, login/key files, Mac/editor ki files, aur `stories/tenali-rama/` (khula hua folder, uski zip `stories/tenali-rama.zip` git mein hai). Story git mein rakhni ho to "Export manifest" karke file `stories/` mein rakho.

3D ki files git mein jaati hain: `web/3d` (3D ka code), `web/models` (Chiku, Mithi, Bablu, Sheikh Badar, Noor) aur `web/vendor` (three.js aur MediaPipe, lagbhag 27 MB, taaki 3D bina internet ke chale). Aapke import kiye 3D characters aur record kiye motions `data/` mein rehte hain, git mein nahi.

Koi file git se hatani ho to use sirf git ki list se hatao (`git rm --cached`) aur turant commit karo. File computer par rehti hai.

## 16. Kisi bhi AI se ready zip banwana (`AI-STORY-GUIDE.md`)

`AI-STORY-GUIDE.md` mein AI ke liye sab kuch hai (ab har story mein hook aur suspense sounds aur har character ki awaaz bhi): manifest ka format, saare characters, moves, tone, Hindi `voice_text`, narrator, transitions, sounds, images ke niyam, ek poora example, aur ek chhota program jo galtiyan pakadta hai aur zip banata hai.

1. AI ki chat mein `AI-STORY-GUIDE.md` attach karo.
2. Likho, jaise: `Is file ke hisaab se ek 45 second ki funny story banao: Golu aur gayab laddoo. 9:16. Mujhe ready zip do.` Narrator chahiye to likho: `sirf narrator ki awaaz mein`.
3. Zip download karo, app mein "Import manifest" se chuno, phir Prepare audio, Record aur "Make final video".

- AI file na bana paye to wo manifest.json aur Python program chat mein dega, aur chalane ke steps bhi.
- Import ke baad "Please check" mein kuch aaye to wahi list AI ko wapas do, wo theek karke nayi zip dega.
- **Naya character guide mein apne aap jud jaata hai.** Character save hote hi ("Import manifest", "Import a zip", "Import a folder" ya "Add character") app `AI-STORY-GUIDE.md` mein uska naam, roop aur kaam section 4 ki table mein likhti hai, aur naam section 13 ki `CHARS` aur section 16 ki `TAKEN` list mein. App start hote waqt bhi jaanchti hai, taaki koi chhoot na jaaye. Terminal mein `AI-STORY-GUIDE.md: added ...` dikhta hai.
  - Roop aur kaam character ki json ke `looks_like` aur `good_for` se aate hain. Ye na hon to app pictures ke kapdon ke rang likhti hai.
  - App sirf jodti hai. Table mein pehle se likhi line kabhi nahi badalti, to aap roop apne shabdon mein sudhaar sakte ho. Character delete karo ya naam badlo to purani line rehti hai: use khud hatao.
  - Naam mein `|`, `"`, `:`, bracket, backtick, `<`, `>` ya backslash ho to wo guide mein nahi judta.
  - AI ko har baar nayi `AI-STORY-GUIDE.md` do, purani chat wali file mein naye characters nahi honge.
- Naya character bhi AI se banwa sakte ho. Likho, jaise: `Is file ke section 16 se ek naya character banao: Bholu, ek mota haathi. Mujhe character ki zip do.` AI `check_character.py` se jaanch karke `bholu-character.zip` dega. Pehle character ki zip import karo, phir story ki.
- **Sab kuch ek hi zip mein:** naye characters aur story ek zip mein aa sakte hain. Home page par "Import manifest" se ek hi baar import karo: naye characters bhi jud jaate hain aur scenes bhi ban jaate hain. Us naam ka character pehle se ho to aapka wala hi rehta hai, badalta nahi. Import ke baad har naye character ki awaaz Edit > Voice mein chuno. Example: `stories/tenali-rama.zip` (5 naye characters, 5 scenes).
- App mein nayi move, tone, sound ya transition jude to `AI-STORY-GUIDE.md` bhi badalna hai.

## 17. Record aur video quality

| Cheez | Kitni |
|---|---|
| Video size | 9:16 = 1080 x 1920, 16:9 = 1920 x 1080 |
| Recording | H.264 High (browser na de paye to normal H.264 ya WebM), 18 Mbps maangi jaati hai, 30 fps tak |
| Final MP4 ("Make final video") | H.264, CRF 17, preset medium, 30 fps |

- Script, `place 30%`, Size aur camera moves pehle jaise hi hain. Sirf picture zyada saaf hui hai, kisi cheez ki jagah nahi badli.
- **Record dabane ke baad kuch second ruko.** "Getting the recorder ready…" ke dauran app poori story ek baar chhupkar chala leti hai, taaki recording ke shuru mein ya nayi picture aane par video na atke. Uske baad recording khud shuru hoti hai. Is dauran bhi ye tab saamne rakho.
- **Upload ke liye "Make final video" wala MP4 lo.** Usme rang sahi rehte hain aur file chhoti hoti hai. "Download this recording" wali file badi hoti hai, aur kuch players mein uske rang thode tez dikh sakte hain.
- "Done. The final video is playing above" dikhe to video ban chuka hai aur `data/renders` mein save hai. Uske baad "Make final video" button apne aap hat jaata hai, aur "Download the MP4" se file le sakte ho.
- Files pehle se badi hain: 1 minute ki recording lagbhag 130-140 MB, final MP4 lagbhag 50 MB. "Make final video" mein bhi pehle se zyada time lagta hai.
- Purane videos apne aap saaf nahi honge. Project kholkar dobara Record karo.
- **Zoom mein bhi saaf picture chahiye?** Jis background par `zoom 1.7` ya zyada karna ho use lagbhag 1620 x 2880 (9:16) banao, aur naye character ka sir (aur uski aankh/muh ki pictures) 800 x 800. Chhoti pictures chalti hain, bas zoom mein thodi soft dikhti hain.

## 18. 3D Studio

Page khulte hi 2D Studio aata hai, pehle jaisa. Upar **3D Studio** dabao to 3D ki alag screen khulti hai. 2D aur 3D ke projects aur characters alag rehte hain: 2D ki list mein 3D nahi dikhta, 3D ki list mein 2D nahi.

**Jo 2D jaisa hi hai:** script, saare moves (sections 2 se 8), dialogue, tone, narrator, pose, camera, FX, transitions, props, gaadi, backgrounds, voices, manifest, Record aur "Make final video" (1080 x 1920). Background aur props pictures hi rehte hain, sirf characters 3D hain.

**Jaldi try karo:**
1. 3D Studio > "Import manifest" > `stories/3d-test.zip` (3 scenes, Chiku aur Mithi, ek bhangra motion).
2. Asli jaisi dikhne wali story, Dubai mein: **"Chai aur Chabi"** (10 scenes, lagbhag 63 second). Do version hain, dono alag project bante hain:
   - `stories/chai-aur-chabi-awaaz.zip`: har character apni awaaz mein bolta hai.
   - `stories/chai-aur-chabi-narrator.zip`: shuru se aakhir tak ek hi narrator ki awaaz. Characters ka sirf muh chalta hai (`talk`).
3. Scenes mein Play. Phir "Prepare audio", "Record & export" > Record > "Make final video".

### App ke apne 3D characters

| Naam | Kaisa dikhta hai |
|---|---|
| `Chiku`, `Mithi` | cartoon ladka aur ladki. Kapdon aur baalon ke rang badal sakte ho |
| `Bablu` | chaiwala: moochh, upar kiye baal, neeli shirt, orange apron, kandhe par gamchha, chappal |
| `Sheikh Badar` | safed daadhi, gol chashma, safed ghutra, hara-sunehra choga |
| `Noor` | manager: lilac hijab, jaamuni abaya, sunehri patti |

- Teeno naye characters mein asli jaisa chehra aur kapde hain: palak, muh, smile, dukh aur bhaunh sab chalte hain. Ye kisi asli insaan par nahi bane. Inki files badi hain (9 se 15 MB), pehli baar khulne mein 2-3 second lagte hain.
- Ye code se bante hain: `.venv/Scripts/python tools/make_real3d.py` (ek hi banana ho to `bablu`, `badar` ya `noor` likho). Iske liye `torch` chahiye.
- **Roshni background ke hisaab se:** background apni picture ho to 3D character par roshni uske rang jaisi padti hai: shaam mein naarangi, raat mein kam. Park, Night aur plain background par pehle jaisi hi hai.

### 3D character import karna

- 3D Studio > "3D characters" > **Import 3D character**. Project ke andar "Characters & backgrounds" mein bhi yahi button hai.
- File: rigged **GLB**, **glTF** (uski .bin aur pictures saath chuno, ya "Import a folder") ya **VRM**. Ek file 200 MB tak. Zip ya folder mein kai characters ek saath aa sakte hain.
- **FBX, OBJ, BLEND nahi chalti.** Blender mein kholo, phir File > Export > glTF 2.0 (GLB).
- File ka naam hi character ka naam hai: `raju.glb` = `Raju`.
- Bones naam se apne aap milti hain: Mixamo, VRM, Blender Rigify, Unreal. Koi haath-pair galat hile to Edit > **Bones** mein sahi bone chuno.
- Ulta dikhe to Edit > **Turn**. Rang badalne ho to Edit ke color boxes (sirf un hisson ke jinpar picture nahi lagi).
- Palak, muh aur smile tabhi hilte hain jab model mein blend shapes (shape keys) hon. Import ke baad "The face can move" likha aata hai. Warna sir aur body hilte hain, chehra nahi.
- Bina skeleton wala model bhi chalta hai, par poora ek saath hilta hai (murti jaisa).
- Model ke apne animations use nahi hote. Moves script se, ya motion capture se aate hain.
- Zip mein model ke saath `naam.json` rakh sakte ho: `turn`, `bones`, `tint`, `poses`, `looks_like`, `good_for`.

### Motion capture: camera ke saamne hilo, character waise hi hilega

1. 3D Studio > **Motion capture** > "Turn on camera", aur Chrome mein Allow dabao.
2. 2 se 3 metre door seedhe khade ho, poora shareer dikhe, roshni saamne se ho, ek hi insaan ho. Upar **Body, Legs, Feet** hare ho jaate hain.
3. **Stand straight (set up)** dabao: haath neeche, camera ki taraf dekho, ek second mat hilo. Isse app aapka size aur pairon ki lambai jaanti hai, isliye kadam, jump aur haath-pair ki gehraai sahi hoti hai. Ye zaroor karo, **pair bilkul seedhe rakh kar**: isi se app samajhti hai ki seedha pair kaisa dikhta hai. Camera ya jagah badlo to dobara dabao.
4. "2. Your character" mein character chuno. Aapki aur character ki har bone ek hi rang ki hai ("Show bones"). Galat jude to **Match the bones** mein badlo aur save karo.
5. Length chuno, **Record** dabao, 3-2-1 ke baad hilo. Character par chalkar dikhta hai. Naam do aur Save.
6. 3D story ki script mein likho:

```
Chiku: motion bhangra          <- poora motion, jitna record hua
Chiku: motion bhangra 6s       <- 6 second tak, khatam ho to dobara
+Mithi: motion bhangra 6s      <- wahi motion doosre character par bhi
```

- `motion` sirf 3D story mein chalta hai. Saved motions move list ke **Motions** tab mein hain.
- **Mirror** on: aap daayan haath uthao to screen par usi taraf ka haath uthta hai, sheeshe jaisa. **Smooth** zyada karo to kaanpna kam, par thoda der se.
- Camera na ho to **Use a video file**: kisi insaan ki poori body wali video chuno.
- Camera ki picture kahin nahi jaati aur save nahi hoti, sirf movement save hota hai.
- Ungliyan aur chehra capture nahi hote. Chehra script se chalao: `+Chiku: smile 3s`.
- **Seedhe pair seedhe hi rehte hain** (set up ke baad). Ghutna tabhi mudta hai jab picture mein pair sach mein muda ya chhota dikhe. Camera ki taraf seedha aage uthaya pair ya ghutna andaaze se banta hai, side se wahi move zyada sahi aata hai.
- **Ghoomna:** camera kabhi kabhi daayan-baayan ulta samajh leta hai. App us galti ko pakad kar character ko saamne hi rakhti hai. Sach mein ghoomna ho to aaram se ghoomo (aadha chakkar lagbhag 1 second mein), bahut tez ghoomne par character saamne hi dekhta reh sakta hai.
- Der tak peeth karke khada hona, zameen par letna, ya haath shareer ke peeche chhupana theek se nahi pakda jaata.
- Record karte waqt ye tab saamne rakho, warna browser ise dheema kar deta hai.

### 2D ki story 3D mein

3D Studio mein 2D ka manifest import karo: naya 3D project banta hai, 2D wala waise ka waisa rehta hai. Jis role ka 3D character nahi hai use Chiku ya Mithi nibhaate hain (usi naam se, aur 2D character ki poses aur awaaz ke saath). Apna model lagane ke liye us character ka Edit > "Choose another 3D file". Ulta nahi hota: 3D ka manifest 2D Studio mein import nahi hota.

### Manifest mein 3D

Sirf do cheezein nayi hain, baaki section 14 jaisa:

```json
{
  "puppet_studio_manifest": 1,
  "mode": "3d",
  "name": "3D kahani",
  "aspect": "9:16",
  "characters_3d": { "Raju": { "model": "chiku", "tint": { "shirt": "#22aa44" } } },
  "scenes": []
}
```

- `"mode": "3d"`: ye 3D story hai.
- `characters_3d` (zaroori nahi): is role ko Chiku (`chiku`) ya Mithi (`mithi`) kis rang mein nibhaye. `bablu`, `sheikh badar` aur `noor` bhi likh sakte ho (inke rang ke naam Edit mein dikhte hain). Rang ke naam chhote akshar mein: `skin`, `shirt`, `pants`, `hair`, `shoe`, `trim`.
- "Export manifest" 3D models aur motions bhi zip mein daal deta hai, to doosre computer par sab kuch chalta hai.

### Dashboard

Home page par ab har project ki badi picture, shape (9:16), lambaai aur "kab badla" dikhta hai. 6 se zyada projects hon to search bhi aata hai.
