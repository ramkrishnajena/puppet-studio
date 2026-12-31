# Puppet Studio - Script and Moves Guide (version 8)

Ye file Puppet Studio ki script likhne ke saare rules aur moves batati hai.
Kisi bhi insaan ya AI ko ye file aur ek normal Hindi/English kahani do,
aur bolo: "Is guide ke hisaab se Puppet Studio script banao."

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

Bubble dikhta hai, muh chalta hai, aur Prepare audio dabane par awaaz banti hai.
Lambi line ke liye zyada time do (lagbhag 3-4 shabd = 1 second).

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

Note: jin characters ka head ek picture hai (jaise Arjun, Priya), unke chehre par
blink/smile/frown jaise moves nahi dikhte. Tilt, shrug, laugh, haath-pair wale moves chalte hain.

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
Bachche (Meenu, Bunty, Golu, Pinky, Chintu) ke liye cast mein Size 80-85% rakho, bade 100%.
Har character ka "Look" Edit mein: 3D shading (default) ya Flat.

## 11. Backgrounds (built in)

Park, Night city. Apne background Characters & backgrounds mein upload kar sakte ho.

## 12. Normal kahani ko script mein badalne ka tarika

1. Kahani ko 2-4 scenes mein todo. Har scene ka naam, background, transition aur cast likho.
2. Har dialogue ko `Naam: say ... Xs` banao, Roman Hinglish mein.
3. Dialogue ke saath bhaav (emotion) ke liye `+Naam: smile/sad/angry ...` same time ka.
4. Shock ya twist par `Camera: zoom in on Naam` aur `Camera: shake`, phir `Camera: reset`.
5. Pehle 3 second mein hook rakho (koi surprise ya sawaal).
6. End mein audience se sawaal: `Naam: say Aap hote to kya karte? Comment karo! 3s`
7. Total time jodkar check karo (Shorts ke liye 60 second se kam).

## 13. Awaaz (voices)

Sab characters, naye bhi, shuru se `Hindi, natural` mein bolte hain. Jise `My voice` di hai wo waisi hi rehti hai.
Awaaz badalni ho to Audio tab ya character ke Edit mein chuno:
- `Hindi, natural (Chatterbox)`: sabse natural Hindi awaaz, monetized videos ke liye free (MIT license). Ek baar Audio tab mein "Set up natural voices" dabana padta hai.
- `My voice: ...`: Audio tab mein "Record my voice (15 seconds)" se apni awaaz copy karo, aur "Use it for" mein character chuno. Sirf apni awaaz, ya jiski permission ho.
- Dhyan do: `Hindi, natural` ek hi awaaz hai, to sab characters ek jaise sunte hain. Alag awaaz ke liye `My voice` ya Piper chuno.
- `Hindi, Rohit / Divya / Aman / Rani (Parler)`: chaar alag Hindi awaazein (Rohit, Aman mard; Divya, Rani aurat), monetized videos ke liye free (Apache 2.0). Kaise bole ye bhi likh sakte ho:
  - Character ke Edit mein Parler voice chuno. Neeche "How this voice speaks" mein likho, jaise `buzurg aurat, dheere bolti hai` ya `jawan, tez bolta hai, khush`.
  - Samajhne wale shabd: umar (`buzurg`, `jawan`, `bachcha`), speed (`dheere`, `bahut dheere`, `tez`), awaaz (`bhaari`, `patli`, `dheemi awaaz`, `tez awaaz`), mood (`khush`, `udaas`, `gussa`, `dara hua`, `josh`, `pyaar se`, `shaant`). Poori English line bhi chalti hai.
  - Field ke neeche dikhta hai model ko English mein kya bataya jayega, aur kaunsa shabd samajh nahi aaya.
  - Description badloge to us character ki lines nayi banengi. Purani description wapas likhoge to purani awaaz turant milegi.
  - Mood sirf ishaara hai: Hindi mein emotion is model par poori tarah test nahi hua. Model banane walon ki salah Hindi ke liye Rohit aur Divya hai.
  - Setup ek baar: Audio tab mein "Set up Parler voices", ya Mac par `setup_parler_mac.command`, Windows par `setup_parler_windows.bat`. Hugging Face login zaroori hai (steps README mein).
- `Odia, Manas / Debjani (Parler)`: Odia awaazein (Manas mard, Debjani aurat). Model card par Odia ke yahi do speakers hain. Wahi Parler setup chalta hai, alag download nahi.
  - Character ke Edit mein `Language` = `Odia` chuno, phir `Voice`. "How this voice speaks" aur "Listen" isme bhi chalte hain, aur bani hui lines save rehti hain.
  - Line Roman Odia mein likho (`Rahul: say Tame kemiti achha? 2s`) ya seedha Odia script mein (`Rahul: say ତମେ କେମିତି ଅଛ? 2s`). Roman wali line khud Odia script mein badalti hai.
  - "Try the voice" ke neeche `Read as:` mein dikhta hai line kaise padhi jayegi. Roman mein kuch akshar ek jaise likhte hain (t = ତ ya ଟ), isliye galat shabd ko Odia script mein likho, ya Audio tab ke "Say it like" mein. Shabd ke beech mein bade akshar bhi chalte hain: `T` ଟ, `D` ଡ଼, `N` ଣ, `L` ଳ.
  - 0 se 20 tak, 30, 40 … 100 aur 1000 ke number Odia mein padhe jaate hain. Baaki number shabdon mein likho.
  - Odia voice sirf Odia bolti hai, wo Hindi line ko Odia mein translate nahi karti. Dialogue Odia mein hi likho.
  - Setup na ho ya awaaz fail ho to line Hindi Piper voice padhti hai, aur app ye bata deta hai.
- Piper voices (Rohan, Pratham, Priyamvada): bina setup ke aur tez chalti hain, par thodi machine jaisi. 8 GB RAM wale Mac par natural awaaz ki har nayi line mein lagbhag 1 minute lagta hai.
- Awaaz sunkar dekhna: character ke Edit mein Voice ke neeche "Try the voice" mein koi line likho aur "Listen" dabao. Jo voice upar chuni hai usi mein bolega, Save se pehle bhi.
  Voice badalkar phir Listen dabao to dono compare kar sakte ho. Rakhni ho to Save, warna Cancel. Ek baar bani line usi voice mein dobara turant chalti hai.
- Voice test page: Audio tab mein "Open the voice test page", ya `http://127.0.0.1:8765/voice-test`. Ek line likho aur Rohit, Divya, Aman, Rani, IndicF5 aur Chatterbox mein sunkar compare karo. Isse kisi character ki voice nahi badalti.
  - "What the voices will read" mein line Hindi script mein dikhti hai. Galat shabd wahin theek karo, warna har voice galat padhegi. Number shabdon mein likho.
  - IndicF5 (MIT license, sirf Apple Silicon Mac) ek chhoti clip ki awaaz copy karta hai. Clip 5 se 12 second ki ho, aur uske shabd bilkul wahi likho jo clip mein bole hain. Sirf apni awaaz, ya jiski permission ho.
  - IndicF5 abhi sirf is test page par hai, characters ke liye nahi.
  - Prepare audio chalte waqt ye page mat chalao, dono ek hi memory use karte hain.

## 14. Manifest: poori story ek file se

`manifest.json` mein saare scenes ek saath likho: naam, background, transition, cast aur script. Import karte hi sab ban jaata hai.

**Import:** Home page par "Import manifest" se naya project banta hai. Project ke andar Scenes tab mein "Import manifest" us project ke aakhir mein scenes jodta hai, purane scenes nahi badalte.
Teen tarike: ek zip (manifest.json + images), ya manifest.json aur images ek saath select karke, ya sirf manifest.json. Sirf manifest.json chuno aur usme images ke naam hon to app khud un images ko maangta hai ("Choose pictures").
**Play:** import ke baad "Play all scenes, one after another" apne aap on hota hai, to Play dabate hi saare scenes chalte hain. Drag ya Pose mode ke liye ise off karo.
**Export:** Scenes tab mein "Export manifest". Project mein apni images hain to zip banti hai, warna .json file.

Ready example: `stories/dadi-ki-dawai.zip` (4 scenes). Khuli files `stories/dadi-ki-dawai/` mein hain.

```json
{
  "puppet_studio_manifest": 1,
  "name": "Dadi ki dawai",
  "aspect": "16:9",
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
        "Beta: run right 1.5s"
      ],
      "sounds": [ { "time": 2, "file": "ding.wav", "volume": 0.6 } ]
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
| cast: image, type, rolls | Apna prop: `"image": "thela.png"`, `"type": "prop"` ya `"vehicle"`, gol cheez ke liye `"rolls": true` |
| script | Lines ki list, isi guide ke rules se |
| sounds | time (second), file, volume. File pehle se app mein honi chahiye |
| say_like | Zaroori nahi. Bolne ka tarika: `{ "likhi line": "jaise bolna hai" }` |

- Sirf `scenes` zaroori hai. Script mein likha saved character cast mein na ho to khud jud jaata hai.
- Characters sirf naam se jaate hain, unki pictures aur awaaz manifest mein nahi hoti. Doosre computer par wo characters pehle se saved hone chahiye.
- Kuch na mile (image, character, sound) to baaki story phir bhi banti hai, aur "Please check" list mein dikhta hai.
