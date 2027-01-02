# Puppet Studio (local version 8)

Ye Puppet Studio ka local version hai. Ye tumhare laptop par chalta hai. Tum ek file double-click karte ho, Chrome mein page khulta hai, aur jab tum **Hear** ya **Make final video** dabate ho, Python wahi par Piper se awaaz bana deta hai, sounds jod deta hai aur MP4 bana deta hai. Koi alag script chalane ki zarurat nahi.

Sab kuch tumhare computer par rehta hai, `data` folder mein. Kuch bhi upload nahi hota.

## Ek baar ka setup

### Python install karo (dono laptops par, ek baar)
- https://www.python.org/downloads/ se Python 3.12 install karo.
- Windows par install karte waqt **"Add python.exe to PATH"** wala box zaroor tick karna.

### MacBook (M2 Air)
1. Zip kholo, `puppet-studio` folder kahin bhi rakh do (jaise Documents).
2. `start_mac.command` par **right-click > Open** karo (pehli baar Mac poochega, Open dabana).
3. Pehli baar wo setup karega (internet chahiye, 2-5 minute). Uske baad Chrome mein Puppet Studio khul jayega.

### Windows gaming laptop
1. Zip kholo, `puppet-studio` folder kahin bhi rakh do.
2. `start_windows.bat` par double-click karo.
3. Pehli baar setup hoga (internet chahiye). Phir Chrome mein page khul jayega. Agar na khule to Chrome mein `http://127.0.0.1:8765` kholo.

Kaala window (terminal) khula rehne do jab tak kaam kar rahe ho. Band karna ho to us window mein **Ctrl+C** dabao.

ffmpeg alag se install nahi karna padta, wo setup ke saath aa jata hai.

## Kaise use karein

1. **New project** ya **New Year sample** dabao.
2. **Characters & backgrounds** tab: naye characters banao (cartoon, ek image, ya body parts) aur background images upload karo. Jitne chaho utne.
3. **Scenes** tab: scene banao, background chuno, cast mein characters daalo, right side mein script likho. Play dabake dekho.
4. **Audio** tab: har character ki voice chuno, **Hear** dabake line suno, aur har scene mein sound effects lagao (built-in library se ya apni MP3/WAV upload karke).
5. **Record & export** tab: **Record** dabao. Recording ke dauran ye tab saamne rakho. Phir review window mein **Make final video with voices and sounds** dabao. MP4 `data/renders` mein save ho jati hai.

### 3D Studio (naya)

Page 2D mein hi khulta hai. Upar **3D Studio** dabao:
- **3D characters:** apna rigged GLB, glTF ya VRM model import karo. Chiku, Mithi, Bablu, Sheikh Badar aur Noor pehle se hain.
- **Motion capture:** webcam ke saamne hilo, 3D character waise hi hilega. Use record karke script mein `Chiku: motion naam` likho.
- Script, manifest, voices, camera aur export 2D jaise hi hain.

Try karne ke liye 3D Studio mein `stories/3d-test.zip` ya Dubai wali story `stories/chai-aur-chabi-awaaz.zip` import karo. Poori jaankari `MOVES-GUIDE.md` section 18 mein. Update ke baad Puppet Studio ek baar band karke dobara chalao.

### Naya version 8 mein

**3D jaisa look.** Har character ab halki shading, roshni wala kinara (light from top left) aur zameen par soft shadow ke saath dikhta hai, chahe cartoon ho, body parts ho ya ek image. Edit mein "Look" se Flat bhi chun sakte ho.

**Naye aur sudhre characters.** `puppet-characters-v8.zip` mein 19 characters hain, shading ke saath, alag upper arm, forearm, hand, thigh, shin aur foot pieces ke saath (joints pehle se marked):
- Purane naam, naya look: Arjun, Priya, Verma Ji, Meenu, Kaka, Bunty, Golu, Pinky, Chintu, Sharma Uncle.
- Naye: Dadi, Papa, Mummy, Madam (teacher), Dr Mehta, Lala Ji (dukaandaar), Inspector, Don (villain), Rahul.
Characters tab > Import a zip se zip do. Jis naam ka character pehle se hai, usme nayi pictures lag jaati hain, to purani scripts chalti rehti hain. Har character ke saath 4 pose saved aate hain: hands up, namaste, arms open, thinking.

**Character pack file.** Folder mein `naam.json` rakh sakte ho jisme joints, poses, voice aur look ho. Import usko padh leta hai.

**Natural awaaz, ek button se.** Audio tab mein "Set up natural voices" dabao: Puppet Studio khud free tools (PyTorch aur Chatterbox, MIT license) download karta hai, Windows par lagbhag 4 GB, Mac par lagbhag 3 GB, 10 se 30 minute. Phir:
- Kisi bhi character ke liye voice "Hindi, natural (Chatterbox)" chuno. Ye monetized YouTube videos ke liye free hai.
- "Record my voice (15 seconds)" dabao, permission wala box tick karo, aur "Use it for" mein character chuno: copy ki hui awaaz seedha us character ko mil jaati hai.
Windows gaming laptop (NVIDIA) par ye Mac se kaafi tez chalta hai. Purani setup files (`setup_custom_voices_*`) bhi abhi kaam karti hain.

Script ke saare moves ki list `MOVES-GUIDE.md` mein hai.

### Naya version 7 mein

**Poori story ek file se.** "Import manifest" mein `manifest.json` ya zip do, saare scenes ban jaate hain. Example: `stories/dadi-ki-dawai.zip`. Format MOVES-GUIDE.md ke section 14 mein hai.

**Bahut saare characters ek saath import karo.** Characters tab mein "Import a folder" ya "Import a zip" dabao. Har character ka apna folder ho, aur pictures ke naam aise hon: `arjun_head.png`, `arjun_body.png`, `arjun_arm.png`, `arjun_leg.png`. Ye naam bhi samajh aate hain: `upperarm`, `forearm`, `hand`, `thigh`, `shin`, `foot`, aur `left` / `right` (jaise `arjun_left_hand.png`). `preview.png` chhod diya jata hai. Ek folder mein sirf ek picture ho (bina part naam ke) to woh "One image" character banta hai.

**Characters hamesha saved rehte hain.** Jo character upload ya save karte ho, woh database mein "Saved characters" mein rehta hai, har project ke liye, jab tak tum khud ✕ se delete na karo. Kisi project se "Remove from project" karne par bhi woh saved rehta hai, aur "Add here" se kisi bhi project mein wapas aa jata hai. Ek project mein character edit karoge to baaki projects mein bhi update ho jata hai.

**Koi bhi character, alag alag parts ke saath.** Edit > Body part pictures mein piece chuno (head, body, whole arm, upper arm, forearm, hand, whole leg, thigh, shin, foot), side chuno (dono, left ya right), phir picture do. Jo piece nahi diya, woh cartoon colors mein banta hai.

**Joints mark karo.** Har picture ke saamne "Mark joints" dabao. Picture par dots ko sahi jagah kheencho: shoulder, elbow, wrist, hip, knee, ankle, neck, aur body par dono shoulders aur hips. Poore haath ya pair ki picture ho to "The whole arm, cut at the elbow" chuno, picture elbow / knee par kat ke mudegi. Thickness / size slider se motai badlo. Left preview mude hue haath pair ke saath dikhata hai.

**Pose banao aur naam se save karo.** Edit > Poses mein preview par dots kheencho ya sliders chalao, naam likho (jaise `hands up`) aur Save pose dabao. Stage par Pose mode mein "Save as named pose" se bhi ho jata hai. Script mein likho:

```
Arjun: pose hands up 1s
Arjun: hands up
```

Pose us character ke saath save hota hai, to har project aur har scene mein kaam karta hai.

**Scenes ke beech transition.** Scene setup kholo (doosre scene se aage): Transition chuno (Fade, Fade through black, White flash, Zoom in, Zoom out, Slide left, Slide up, Wipe, Circle open) aur length. "Preview" pichle scene ka end aur transition dikhata hai. Recording mein bhi transition aata hai.

**Camera moves.** Script mein `Camera:` lines:

```
Camera: zoom in on Arjun 1s
Camera: zoom 2 1s
Camera: pan right 1.5s
Camera: follow Priya 1s
Camera: shake 0.8s
Camera: zoom out 1s
Camera: reset 1s
```

**Chhota, saaf Scenes tab.** Scenes ki list chhoti hai, upar neeche / copy / delete chhote buttons mein. Scene setup ek line mein band rehta hai, kholne par background, transition aur cast. Script ke neeche moves ab groups mein hain (Moves, Face & body, Saved poses, Camera, Effects), "Find a move" se dhoondo, aur "for" se chuno kis character ke liye line jude.

### Naya version 2 mein
- **Hindi awaaz default:** Ravi ki awaaz Rohan, Meera ki Priyamvada, naye characters ki Pratham. Tumhari Roman Hinglish line ("Kaise ho bhai") Hindi awaaz ke liye apne aap Hindi mein badal jati hai. Bubble mein wahi dikhta hai jo tumne likha.
- **Local database:** sab kuch `data/puppet_studio.db` (SQLite) mein save hota hai: projects, scenes, characters, assets, dialogue, sounds, banaye gaye videos. Images aur sounds `data` folder mein files ke roop mein rehti hain.
- **Asset type:** upload karte waqt type chuno (Background, Prop, Vehicle, Sticker, Other). Assets type ke hisaab se list hote hain.
- **Props:** Bike, Cycle, Car, Ball, Circle, Box, Star pehle se hain. Scene ke cast mein daalo aur chalao: `Bike: drive right 3s`, `Ball: roll left 2s`, `Ball: bounce 2s`, `Star: spin 1s`. Chakke apne aap ghoomte hain. Character baith sakta hai: `Ravi: ride Bike`, phir `Ravi: get off`.
- **Drag karke script:** Scenes tab mein stage par character ya prop ko side mein drag karo, matching line (jaise `Ravi: walk right 1.4s`) script mein apne aap jud jati hai. Upar drag = jump, neeche drag = sit/stand.

### Play mein awaaz (version 5)
- Stage ke neeche **Prepare audio** dabao. Ye scene ki saari voice lines bana deta hai aur sound effects load kar leta hai. Button par likha hota hai kitni lines baaki hain.
- Uske baad **Play** dabao: animation ke saath bubble ki awaaz aur sound effects saath mein bajte hain, beech se seek karke chalane par bhi.
- Script mein koi line badli to button phir se dikhayega, jaise "Prepare audio (1 voice line new)". Sirf nayi line banti hai, baaki pehle se save hain.
- Bani hui awaazein `data/work` mein save rehti hain. Project dobara kholne ya app restart ke baad wo apne aap load ho jaati hain, Prepare audio nahi dabana padta. Line ka text ya character ki voice badle tabhi nayi awaaz banti hai; sirf time (jaise `3s` se `4s`) badalne se nahi.
- Record & export mein Prepare audio karke Record dabao, to recording mein awaaz bhi aa jati hai. "Make final video" ab bhi sabse saaf sound ke saath MP4 banata hai.
- "Sound on" box se awaaz band ya chalu karo.

### Face and body moves (version 6)
Scenes tab mein purana **Moves** section waisa hi hai. Uske neeche naya **Face and body** section hai:
- Chehra: `blink`, `wink left`, `close eyes 1.5s`, `smile 1.5s`, `frown`, `sad`, `surprised`, `angry`, `laugh`, `look left/right/up/down`, `brows up`
- Body: `shrug`, `tilt head left`, `scratch head`, `cross arms`, `hands on hips`, `point right`, `thumbs up`, `tense`, `shiver`
- Neend: `snore 3s` (aankhein band, Zzz upar udte hain, dheemi saans)
- Example: `Ravi: snore 3s`, `Priya: hands on hips 2s`

Chehre wale moves (blink, smile, wink, frown, surprised, angry, look, brows) cartoon characters ke chehre par dikhte hain. Jinka head ek uploaded picture hai (body-parts ya one-image characters), un par ye picture nahi badal sakte. Tilt, tense, shiver, shrug, laugh aur snore unpar bhi dikhte hain. Haath-pair wale moves cartoon aur body-parts dono par chalte hain.

### Pose mode: har body part haath se hilao
1. Scenes tab mein stage ke neeche **Pose mode** tick karo.
2. Kisi cartoon ya body-parts character par click karo. Uske joints par peele dots aate hain: upper arm, forearm, thigh, shin, head aur body.
3. Dots ko drag karo. Hila hua part hara dikhta hai.
4. Time (jaise 1s) chuno aur **Add pose to script** dabao. Script mein line judti hai, jaise `Ravi: pose 1s sR=2.8 eR=0.3 head=0.2`. Character us pose mein rehta hai jab tak agla pose na aaye.
5. **Back to normal** se `pose reset` line judti hai.

Pose ke naam: sL/sR = left/right upper arm, eL/eR = left/right forearm, hL/hR = thigh, kL/kR = knee (shin), head = sir jhukana, lean = body jhukana.

### Purane version se projects laana
Agar pehle wale version mein projects banaye the, to purane folder ka `data` folder naye `puppet-studio` folder mein copy kar do. Pehli start par wo apne aap database mein aa jayenge.

### Script ke examples
```
Ravi: walk right 2s
+Meera: walk left 2s
Ravi: say Hello Meera! 2s
Meera: jump
FX: fireworks 4s
+FX: text Happy New Year 2027! 4s
FX: confetti 3s
```
- `+` se line upar wali line ke saath ek saath chalti hai.
- Moves: place, walk, run, jump, wave, raise, rotate, turn, face, nod, shake, say, clap, dance, bow, sit, stand, wait, drive, roll, move, bounce, spin, ride, get off.
- Screen effects (`FX:`): fireworks, confetti, text, flash.

## Voices (Piper)
- Audio tab mein har character ki voice list se chuno: Hindi (Rohan, Pratham, Priyamvada) ya English. "Other voice" se Piper ki koi bhi voice ka naam likh sakte ho.
- Pehli start par Hindi voices apne aap download hone lagti hain (internet chahiye, terminal mein dikhega). Uske baad offline chalti hain.
- Koi shabd galat bole to Audio tab mein us line ke "Say it like" box mein waise likho jaise bolna chahiye (Roman mein hi), aur Hear dabake suno.
- Naye characters ki default voice "Hindi, natural" (Chatterbox) hai. "Use the natural Hindi voice for everyone" button Piper wale sab characters ko natural awaaz de deta hai; "My voice" wale waise hi rehte hain.
- Awaaz CPU par banti hai, M2 aur gaming laptop dono par jaldi ban jati hai. GPU ki zarurat nahi.

## Voice test page (Parler aur IndicF5 compare karna)
`http://127.0.0.1:8765/voice-test` kholo (ya Audio tab > **Open the voice test page**). Ek Hindi line kai voices mein suno. Projects aur characters nahi badalte.

IndicF5 ka setup ek baar hota hai, Apple Silicon Mac par ya NVIDIA card wale Windows par: https://huggingface.co/ai4bharat/IndicF5 par terms accept karo, phir page par **Set up IndicF5** dabao (ya `.venv/bin/python setup_indicf5.py`, Windows par `.venv\Scripts\python setup_indicf5.py`). Lagbhag 2 GB disk lagti hai. Mac par tools `.venv-indicf5` folder mein jaate hain. Windows par natural voices wala PyTorch hi chalta hai, isliye pehle wahi setup kar lo. Page par record ki hui clips `data/voice_test` mein rehti hain.

Setup ke baad IndicF5 characters ko bhi de sakte ho: character ke Edit mein Voice = **Hindi, IndicF5 (copies a sample clip)**, phir clip aur uske shabd. Poori jaankari MOVES-GUIDE.md mein.

IndicF5 AI4Bharat ka hai (MIT). Mac wala code indic-f5-mlx (Yogen Ghodke, MIT) aur f5-tts-mlx (Lucas Newman, MIT) par bana hai. Windows wala code (`studio/indicf5_torch.py`) F5-TTS, IndicF5 aur Vocos ke MIT code par bana hai.

## Parler voices (Hindi: Rohit, Divya, Aman, Rani. Odia: Manas, Debjani)
Chaar Hindi awaazein aur do Odia awaazein (Manas, Debjani), AI4Bharat ke Indic Parler-TTS se (Apache 2.0). Har character ke Edit mein likh sakte ho ki awaaz kaisi ho, jaise "buzurg aurat, dheere bolti hai".

**Setup (har computer par ek baar):**
1. https://huggingface.co/ai4bharat/indic-parler-tts par login karke terms accept karo.
2. Audio tab mein **Set up Parler voices** dabao. Ya Mac par `setup_parler_mac.command` (right-click > Open), Windows par `setup_parler_windows.bat` chalao.
3. Agar computer Hugging Face mein login nahi hai to setup ruk kar exact command dikhata hai (`hf auth login`). https://huggingface.co/settings/tokens se **Read** token banao, Terminal mein wo command chalao, token wahin paste karo. Token Puppet Studio mein kabhi mat daalo.
4. Setup dobara chalao. Jahan ruka tha wahin se aage badhega.

Setup pehle khaali disk dekhta hai aur kam ho to kuch download nahi karta. Shuru mein Mac par lagbhag 8 GB khaali chahiye, NVIDIA wale Windows laptop par lagbhag 15 GB. Tools alag folder `.venv-parler` mein jaate hain, isliye baaki awaazon par asar nahi padta. Natural/My voice aur Parler ek saath memory mein nahi rehte, isliye ek se doosre par jaate waqt thoda ruk sakta hai.

## Custom voices (apni awaaz ki copy)
Kisi character ko tumhari ya tumhare dost ki jaisi awaaz de sakte ho. Ye tumhare computer par hi chalta hai, **Chatterbox** (Resemble AI) se. Iska license MIT hai, jo YouTube monetization jaise commercial use ki permission deta hai. Ye Hindi aur English dono bolta hai. Har bani hui clip mein ek chhupa hua watermark hota hai, jo sunai nahi deta.

**Sirf apni awaaz use karo, ya us insaan ki jisne permission di ho.**

Setup (ek baar, internet chahiye, bada download):
- **Windows gaming laptop (NVIDIA):** pehle `start_windows.bat` ek baar chalao, phir `setup_custom_voices_windows.bat` double-click karo. Ye NVIDIA card wala version install karta hai, isliye awaaz jaldi banti hai. Isi laptop par custom voices chalana best hai.
- **MacBook M2 Air:** pehle `start_mac.command` ek baar chalao, phir `setup_custom_voices_mac.command` (right-click > Open). Mac par ye chalega, lekin har line mein zyada time lagega.
- Pehli baar custom voice bolte waqt model download hota hai (kuch GB), phir offline chalta hai.

Use kaise karein:
1. Audio tab > Custom voices: naam likho, permission wala box tick karo.
2. **Record 12 seconds** dabao aur di gayi line saaf awaaz mein padho, ya ek clip upload karo (8-15 second, bina background noise).
3. Voices list mein character ke liye "My voice: naam" chuno, aur Hear dabao.

**Awaaz saaf aur barabar karna (Voice balance):** `http://127.0.0.1:8765/voice-balance` kholo (ya Audio tab > Custom voices > **Open the voice balance page**). Wahan recording ka shor kam karo, tone theek karo, awaaz thodi moti ya patli karo, aur ek line pehle aur baad mein suno. **Tone** (khush, gusse mein, mazaak mein...) bhi wahin sun sakte ho: tone se awaaz bigde to **Tone strength** kam karo. Pasand aaye to **Use this for the voice** dabao. Nayi recordings par ye apne aap chalu rehta hai, purani awaazein tab tak waisi hi rehti hain jab tak tum khud na badlo. Asli recording kabhi nahi badalti. Code `studio/balance.py` mein hai.

Agar custom voice setup nahi hua ya fail ho jaye, character apne aap normal Hindi awaaz (Piper) mein bolega, aur page par ek note dikhega.

**XTTS ke baare mein:** XTTS-v2 bhi Hindi mein awaaz copy karta hai, lekin uska license (Coqui Public Model License) sirf non-commercial use ki permission deta hai, isliye monetized channel ke liye maine use nahi joda.

## Built-in sounds
Ye sab code se banaye gaye hain, isliye videos mein free use kar sakte ho:
- **Common:** clap, jump, boing, steps, knock, pop, whoosh, punch, ding, tada, click, splash, laugh
- **Gaon aur mela:** goat_bell, temple_bell, bleat, hammer, munch, dhol, conch
- **Hook aur suspense:** hook, sting, riser, heartbeat, thunder, scratch
- **New Year:** firecracker, rocket, fireworks, cheer, applause, party_horn, countdown

Apni sounds Audio tab se upload karo, wo `data/sounds` mein jati hain.

## Files kahan hain
- `data/puppet_studio.db` - database: projects, scenes, characters, assets, dialogue, videos ki list
- `data/uploads` - characters aur background images
- `data/sounds` - tumhari sounds
- `data/motions` - webcam se record kiye motions
- `data/voices` - downloaded Piper voices
- `data/renders` - final MP4 aur sound track

Backup lena ho to `data` folder copy kar lo.

## Problem aaye to
- **"Voices need setup"** dikhe: terminal band karo, `.venv` folder delete karo, start file dobara chalao.
- **Page nahi khula:** Chrome mein `http://127.0.0.1:8765` kholo.
- **Recording khali ya ruk-ruk ke:** recording ke time ye tab saamne rakho, doosra tab mat kholo.
- **Port busy:** `python run.py --port 8800` se chalao aur `http://127.0.0.1:8800` kholo.
