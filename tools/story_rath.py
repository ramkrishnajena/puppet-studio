#!/usr/bin/env python3
"""Writes the story "Rath Ka Pahiya" (16:9, 10 scenes) as a folder: manifest.json, the pictures and the folders of the characters.

Run:  .venv/Scripts/python tools/story_rath.py PICTURES CHARACTERS OUT
PICTURES holds what paint25_places.py and paint25_props.py painted, CHARACTERS the <name>-character.zip files.
Then run build_zip.py of AI-STORY-GUIDE.md section 13 in OUT: it checks the story and makes the zip.
"""
import json
import os
import re
import shutil
import sys
import zipfile

PICS, PEOPLE, OUT = sys.argv[1:4]
SIZE = 84                                  # everybody has the same size: the real heights are in the pictures
WHO = {"Bapi": "Bapi", "Meena": "Meena", "Chhotu": "Chhotu", "Dadi": "Dadi Maa", "Sarpanch": "Sarpanch Babu", "Laxmi": "Laxmi"}
THINGS = {"Rath": ("rath", 184), "Khali": ("rath_khali", 184), "Dhancha": ("rath_dhancha", 184), "Toota": ("rath_toota", 188), "Pahiya": ("pahiya", 51), "Pahiya2": ("pahiya", 51),
          "Khaya": ("pahiya_khaya", 51), "Naya": ("pahiya_naya", 51), "Dher": ("purane_pahiye", 66), "Nishaan": ("khur_paas", 240), "Khur": ("khur", 24), "Auzaar": ("auzaar", 36), "Rassi": ("rassi", 78),
          "Saaya": ("saaya", 250), "Laddu": ("laddu", 22)}
ROLLS = {"Pahiya", "Pahiya2", "Naya", "Khaya"}
FLAT = {"Khur", "Nishaan", "Rassi", "Khali", "Saaya"}   # no shadow on the ground under these
DEFAULT = {"jump": .9, "turn": .4, "sit": .6, "stand": .6, "nod": 1, "shake": 1, "shrug": 1.2, "surprised": 1.2, "zoom": 1, "pan": 1.2, "follow": 1, "reset": 1, "fireworks": 3, "confetti": 3, "text": 3,
           "flash": .4, "place": 0, "hide": 0, "show": 0, "wait": 1, "look": 1, "bow": 1.2, "pose": 1, "blink": .35, "brows": 1, "raise": 1, "tilt": 1}
secs = lambda words: max(1.5, round((len(words.split()) / 2.3 + .5) * 10 + .49) / 10)
scenes = []


def scene(name, bg, cast, *script, trans="fade"):
    """script: "Name: move" lines, (who, words, tone, Hindi) for speech, and "~sound volume" to start a sound where the line above it starts."""
    lines, sounds, cur, prev, narr, run = [], [], 0., 0., 0., False
    for x in script:
        if isinstance(x, str) and x[0] == "~":
            f, v, *late = x[1:].split()
            sounds.append({"time": round(prev + (float(late[0]) if late else 0), 1), "file": f + ".wav", "volume": float(v)})
            continue
        plus = not isinstance(x, tuple) and x[0] == "+" or isinstance(x, tuple) and x[0][0] == "+"
        start, was, run = (prev if plus else cur), run, False
        if isinstance(x, tuple):
            who, words, tone, hindi = x
            if who == "Narrator":
                lines.append({"line": f"Narrator: {words}", "tone": tone, "voice_text": hindi})
                start = max(narr, start)
                narr = start + secs(words)
                if not was:
                    cur = max(cur, start)
                run, prev = True, start
                continue
            d = secs(words)
            lines.append({"line": f"{who}: say {words} {d:g}s", "tone": tone, "voice_text": hindi})
            if not plus:
                start = max(start, narr)
        else:
            lines.append(x)
            m = re.search(r"\s(\d+(?:\.\d+)?)s$", x)
            d = float(m[1]) if m else DEFAULT[x.split(":")[1].split()[0]]
        prev, cur = start, max(cur, start + d)
    people = []
    for who, x in cast:
        if who in WHO:
            people.append({"character": WHO[who], "as": who, "x": x, "size": SIZE})
        else:
            f, size = THINGS[who]
            people.append({"character": who, "image": f"images/{f}.png", "type": "prop", "x": x, "size": size, **({"rolls": True} if who in ROLLS else {}), **({"shadow": False} if who in FLAT else {})})
    scenes.append({"name": name, "background": f"images/{bg}.webp", "background_layers": [{"image": f"images/{bg}_mid.webp", "depth": .8}, {"image": f"images/{bg}_front.webp", "depth": 1.5}],
                   "transition": trans if scenes else "none", "transition_seconds": .6, "cast": people, "script": lines, "sounds": sounds})


scene("Pahiya gayab", "aangan", [("Bapi", 8), ("Meena", 34), ("Toota", 52), ("Chhotu", 71)],
      ("Chhotu", "Bapi bhaiya! Pahiya gayab hai!", "urgent, loud", "बापी भैया! पहिया गायब है!"), "+Chhotu: jump", "+Meena: surprised 2s", "+Bapi: run right 0.9s", "+Camera: shake 0.6s",
      ("Bapi", "Kya? Kal raat toh yahin tha!", "surprised", "क्या? कल रात तो यहीं था!"), "+Meena: look right 2s",
      ("Narrator", "Rath khada tha. Par ek pahiye ki jagah, sirf khaali dhura.", "mysterious", "रथ खड़ा था। पर एक पहिये की जगह, सिर्फ़ खाली धुरा।"), "Camera: zoom in on Toota 1.7 2.2s", "+Bapi: look right 2s", "~bleat 0.25 2.6", "Camera: reset 1.4s",
      ("Meena", "Kisi ne hamara pahiya chura liya!", "angry", "किसी ने हमारा पहिया चुरा लिया!"), "+Meena: point right 1.6s",
      ("Bapi", "Chor ko main dhoondh kar rahunga!", "serious", "चोर को मैं ढूँढ कर रहूँगा!"), "+Bapi: fingers fist 2.6s", "+Camera: pan to Bapi 1.2s",
      ("Narrator", "Gaon chhota tha. Par chor bada chaalaak. Ya shayad, bada bhookha.", "joking", "गाँव छोटा था। पर चोर बड़ा चालाक। या शायद, बड़ा भूखा।"), "Camera: reset 1s", "FX: text Rath Ka Pahiya 3.2s", "~dhol 0.35", "+Meena: hands on hips 2.5s", "+Chhotu: scratch head 2.5s")

scene("Talaab par plan", "talaab", [("Meena", 40), ("Chhotu", 56), ("Bapi", 72)],
      ("Narrator", "Kahani do din pehle shuru hui. Talaab ke kinare.", "calm", "कहानी दो दिन पहले शुरू हुई। तालाब के किनारे।"), "Camera: zoom in on Chhotu 1.2 3s", "+Bapi: wave left 1.5s", "+Meena: smile 2s",
      ("Bapi", "Is baar rath yatra dekhne Puri kaun jaayega?", "curious", "इस बार रथ यात्रा देखने पुरी कौन जाएगा?"), "+Meena: look right 2s",
      ("Meena", "Koi nahi. Baba ko khet mein kaam hai.", "sad", "कोई नहीं। बाबा को खेत में काम है।"), "+Meena: shake head 1.2s", "+Bapi: look left 2s",
      ("Narrator", "Teenon chup ho gaye. Phir Meena ki aankhein chamki.", "mysterious", "तीनों चुप हो गए। फिर मीना की आँखें चमकीं।"), "Bapi: sad 1.8s", "+Chhotu: sad 1.8s", "Meena: brows up 1s", "+Camera: zoom in on Meena 1.25 1.2s", "~ding 0.5",
      ("Meena", "Rath door hai, toh rath yahin banayenge!", "excited", "रथ दूर है, तो रथ यहीं बनाएँगे!"), "+Meena: raise arms 1.5s", "+Chhotu: surprised 1.5s",
      ("Chhotu", "Main raja banunga! Bas baith kar dekhunga!", "proud", "मैं राजा बनूँगा! बस बैठ कर देखूँगा!"), "+Chhotu: hands on hips 2.6s", "+Camera: zoom in on Chhotu 1.2 1s",
      ("Bapi", "Rath yatra mein raja jhaadu lagata hai, Chhotu!", "joking", "रथ यात्रा में राजा झाड़ू लगाता है, छोटू!"), "+Bapi: point left 1.6s", "+Meena: laugh 2s",
      ("Bapi", "Par pahiye kahan se aayenge?", "confused", "पर पहिये कहाँ से आएँगे?"), "+Bapi: scratch head 2s", "+Camera: reset 1s",
      ("Meena", "Jiske paas sab kuch milta hai. Dadi!", "mysterious", "जिसके पास सब कुछ मिलता है। दादी!"), "+Meena: point right 1.6s",
      "Meena: run right 1.6s", "+Chhotu: run right 1.6s", "+Bapi: run right 1.6s", "~steps 0.5", trans="white")

scene("Dadi ke purane pahiye", "aangan", [("Dher", 33), ("Laxmi", 14), ("Dadi", 50), ("Meena", 64), ("Chhotu", 76), ("Bapi", 89)],
      "Dher: hide", ("Meena", "Dadi! Dadi! Humein pahiye chahiye!", "excited", "दादी! दादी! हमें पहिये चाहिए!"), "+Chhotu: jump", "+Dadi: turn right", "+Meena: raise arms 1.2s", "+Laxmi: look down 3s",
      ("Dadi", "Pahiye? Gaadi chalani hai, ya mujhe?", "joking", "पहिये? गाड़ी चलानी है, या मुझे?"), "+Dadi: hands on hips 2.6s", "+Bapi: laugh 1.6s",
      ("Bapi", "Nahi Dadi! Hum apna rath banayenge!", "proud", "नहीं दादी! हम अपना रथ बनाएँगे!"), "+Bapi: raise arms 1.4s",
      ("Dadi", "Apna rath? Arre waah! Idhar aao!", "happy", "अपना रथ? अरे वाह! इधर आओ!"), "+Dadi: clap 1.6s", "+Camera: zoom in on Dadi 1.2 1.5s",
      "Camera: reset 0.8s", "+Dadi: turn left", "Dher: show", "+Dher: bounce 0.6s", "~pop 0.6", "+Meena: surprised 1.5s", "+Bapi: surprised 1.5s",
      ("Dadi", "Ye tumhare Dada ki gud wali gaadi ke hain.", "loving", "ये तुम्हारे दादा की गुड़ वाली गाड़ी के हैं।"), "+Dadi: point left 2s", "+Camera: zoom in on Dher 1.25 2.5s",
      ("Chhotu", "Tabhi inmein se mithai ki khushboo hai!", "curious", "तभी इनमें से मिठाई की खुशबू है!"), "+Camera: reset 0.8s", "+Chhotu: smile 2.5s", "+Dadi: smile 2s",
      ("Narrator", "Dadi ki bakri Laxmi ne bhi khushboo soonghi. Aur ek pahiya chaat liya!", "joking", "दादी की बकरी लक्ष्मी ने भी खुशबू सूँघी। और एक पहिया चाट लिया!"), "Laxmi: walk right 1s", "~goat_bell 0.4", "+Camera: zoom in on Laxmi 1.5 1.5s", "Laxmi: look down 2.5s", "~munch 0.4", "Laxmi: talk 0.9s", "~bleat 0.6",
      ("Dadi", "Hatt Laxmi! Ye khaane ki cheez nahi hai!", "angry", "हट लक्ष्मी! ये खाने की चीज़ नहीं है!"), "+Dadi: turn left", "+Dadi: raise right arm 1.6s", "+Camera: reset 1s", "+Chhotu: laugh 2.5s", "Laxmi: walk left 0.9s", trans="slide")

scene("Rath ban raha hai", "aangan", [("Auzaar", 22), ("Bapi", 35), ("Dhancha", 52), ("Rath", 52.1), ("Chhotu", 69), ("Meena", 80), ("Dadi", 92)],
      "Rath: hide", "+Meena: turn left", "+Dadi: turn left", "+Chhotu: turn left",
      ("Narrator", "Bas, kaam shuru ho gaya. Thak! Thak! Thak!", "excited", "बस, काम शुरू हो गया। ठक! ठक! ठक!"), "Bapi: rotate right arm 2.6s", "~hammer 0.5 0.2", "~hammer 0.45 1.8", "+Camera: zoom in on Dhancha 1.2 2.8s",
      ("Bapi", "Chhotu, jaldi se keel do!", "urgent", "छोटू, जल्दी से कील दो!"), "+Bapi: raise right arm 1.5s",
      ("Chhotu", "Ye lo bhaiya! Garam garam kela!", "happy", "ये लो भैया! गरम गरम केला!"), "+Chhotu: raise left arm 2s",
      ("Bapi", "Keel bola tha! Kela nahi!", "angry", "कील बोला था! केला नहीं!"), "+Bapi: angry 2s", "+Meena: laugh 2s", "~boing 0.4",
      ("Meena", "Dadi, rath ki chhat ke liye kapda chahiye.", "curious", "दादी, रथ की छत के लिए कपड़ा चाहिए।"), "+Meena: turn right", "+Meena: point left 2s",
      ("Dadi", "Meri shaadi ki saree le lo. Jagannath ke liye!", "loving", "मेरी शादी की साड़ी ले लो। जगन्नाथ के लिए!"), "+Dadi: smile 2.6s", "+Dadi: nod 1s", "+Camera: zoom in on Dadi 1.2 1.5s", "+Meena: surprised 1.5s",
      ("Narrator", "Laal peela kapda. Genda ke phool. Aur teen pyaare bhagwan.", "calm", "लाल पीला कपड़ा। गेंदा के फूल। और तीन प्यारे भगवान।"), "Camera: reset 1.2s", "+Meena: turn left", "Bapi: rotate right arm 2s", "~hammer 0.4", "FX: flash", "+Dhancha: hide", "+Rath: show", "~tada 0.5", "+Camera: zoom in on Rath 1.35 1.6s",
      ("Chhotu", "Waah! Bilkul Puri ke rath jaisa!", "excited", "वाह! बिल्कुल पुरी के रथ जैसा!"), "+Chhotu: jump", "+Bapi: clap 2s", "+Meena: clap 2s", "+FX: confetti 2.5s",
      ("Narrator", "Kisi aur ki nazar bhi us rath par thi.", "mysterious, slow", "किसी और की नज़र भी उस रथ पर थी।"), "Bapi: smile 1.5s", "~goat_bell 0.3 1.2", "+Dadi: look left 1.5s", "Camera: zoom in on Rath 1.5 1.6s", trans="wipe")

scene("Raat ki parchhai", "ghar_raat", [("Chhotu", 31), ("Bapi", 42), ("Rath", 65), ("Toota", 65.1), ("Pahiya", 59.5), ("Saaya", 96)],
      "Bapi: hide", "+Chhotu: hide", "+Toota: hide", "+Saaya: hide", "+Pahiya: hide",
      ("Narrator", "Raat ho gayi. Poora gaon so raha tha.", "calm, slow", "रात हो गई। पूरा गाँव सो रहा था।"), "Camera: zoom in on Rath 1.25 3.4s",
      ("Narrator", "Tabhi, kahin paas se ek ghanti baji.", "mysterious", "तभी, कहीं पास से एक घंटी बजी।"), "Camera: reset 1.6s", "~goat_bell 0.5 0.4", "Bapi: show", "~knock 0.4",
      ("Bapi", "Ye kaisi awaaz hai?", "scared, whispering", "ये कैसी आवाज़ है?"), "+Bapi: look right 2s", "+Camera: zoom in on Bapi 1.2 1.5s", "Chhotu: show",
      ("Chhotu", "Bhaiya, kahin bhoot toh nahi?", "scared", "भैया, कहीं भूत तो नहीं?"), "+Chhotu: shiver 2.6s",
      ("Narrator", "Andhere mein ek lamba saaya hila. Uske do seeng the!", "scared", "अँधेरे में एक लंबा साया हिला। उसके दो सींग थे!"), "Camera: reset 1s", "+Saaya: show", "+Saaya: turn left", "Saaya: walk left 2.4s", "~goat_bell 0.5", "+Bapi: tense 2.4s", "+Chhotu: shiver 2.4s",
      ("Bapi", "Kaun hai wahan? Saamne aao!", "scared, loud", "कौन है वहाँ? सामने आओ!"), "+Bapi: point right 1.8s", "+Chhotu: shiver 2.5s",
      "Chhotu: run right 0.8s", "~whoosh 0.5", "+Bapi: jump", "+Camera: reset 0.8s", "Chhotu: hide", ("Bapi", "Ruko! Main bhi aata hoon!", "scared, fast", "रुको! मैं भी आता हूँ!"), "+Bapi: shiver 1.5s", "Bapi: hide", "~knock 0.6",
      ("Narrator", "Dono ghar mein chhup gaye. Aur bahar se awaaz aayi. Karr, karr, karr!", "mysterious", "दोनों घर में छुप गए। और बाहर से आवाज़ आई। कर्र, कर्र, कर्र!"), "Saaya: walk left 1.6s", "~munch 0.7 1.2", "~munch 0.7 2.9", "+Camera: zoom in on Rath 1.3 2s", "Rath: hide", "+Toota: show", "+Pahiya: show", "~pop 0.6", "+Camera: shake 0.4s", "Saaya: turn right",
      "Saaya: walk right 3.4s", "+Pahiya: walk right 3.4s", "~goat_bell 0.5", "+Camera: reset 2s", trans="black")

scene("Gaon mein halla", "aangan", [("Sarpanch", 4), ("Bapi", 30), ("Toota", 46), ("Chhotu", 62), ("Meena", 75), ("Dadi", 89)],
      "Sarpanch: hide", ("Narrator", "Subah hote hi gaon mein halla mach gaya.", "urgent", "सुबह होते ही गाँव में हल्ला मच गया।"), "Camera: shake 0.6s", "~temple_bell 0.5", "+Bapi: raise arms 2s", "+Chhotu: jump", "+Meena: turn left",
      ("Bapi", "Dadi! Hamara pahiya chori ho gaya!", "urgent, loud", "दादी! हमारा पहिया चोरी हो गया!"), "+Bapi: point right 2s", "+Dadi: turn left",
      ("Chhotu", "Maine dekha! Seeng wala bhoot tha!", "scared", "मैंने देखा! सींग वाला भूत था!"), "+Chhotu: raise arms 2.4s", "+Camera: pan to Chhotu 1s",
      ("Meena", "Bhoot ko pahiye ka kya kaam, Chhotu?", "sarcastic", "भूत को पहिये का क्या काम, छोटू?"), "+Meena: hands on hips 2.6s",
      ("Chhotu", "Shayad uski gaadi puncture ho gayi thi!", "serious", "शायद उसकी गाड़ी पंक्चर हो गई थी!"), "+Chhotu: shrug 1.6s", "+Meena: laugh 2.5s", "+Dadi: laugh 2.5s", "~laugh 0.4 2",
      ("Sarpanch", "Hato, hato! Sarpanch Babu aa gaye!", "proud, loud", "हटो, हटो! सरपंच बाबू आ गए!"), "+Sarpanch: show", "+Sarpanch: walk right 1.8s", "+Camera: reset 1s", "+Bapi: turn left", "+Chhotu: look left 2s", "~steps 0.5",
      ("Sarpanch", "Pichle saal apni khoyi chappal dhoondhi thi!", "proud", "पिछले साल अपनी खोई चप्पल ढूँढी थी!"), "+Sarpanch: hands on hips 2.8s",
      ("Dadi", "Babu, woh aapke pair mein hi thi!", "joking", "बाबू, वो आपके पैर में ही थी!"), "+Dadi: laugh 2.4s", "+Chhotu: laugh 2.4s", "+Camera: reset 1s", "~boing 0.4 1.6",
      ("Sarpanch", "Bas! Sab mandir chowk chalo! Abhi!", "angry", "बस! सब मंदिर चौक चलो! अभी!"), "+Sarpanch: point right 1.8s", "+Bapi: surprised 1.5s", "+Dadi: shrug 1.5s", trans="white")

scene("Sab par shak", "mandir", [("Bapi", 14), ("Meena", 27), ("Sarpanch", 45), ("Chhotu", 61), ("Dadi", 77)],
      "Dadi: turn left", "+Chhotu: turn left", "~temple_bell 0.4",
      ("Sarpanch", "Khabardar! Chor yahin khada hai!", "angry, loud", "ख़बरदार! चोर यहीं खड़ा है!"), "+Sarpanch: point left 2s", "+Chhotu: surprised 1.5s", "+Bapi: surprised 1.5s",
      ("Sarpanch", "Dadi! Pahiye aapke the. Shak aap par!", "serious", "दादी! पहिये आपके थे। शक आप पर!"), "+Sarpanch: point right 2.4s", "+Sarpanch: turn right", "+Dadi: surprised 2s",
      ("Dadi", "Main apna hi pahiya kyun churaungi?", "angry", "मैं अपना ही पहिया क्यों चुराऊँगी?"), "+Dadi: hands on hips 2.6s", "+Camera: zoom in on Dadi 1.2 1s",
      ("Sarpanch", "Aur Meena! Tum itni chup kyun ho?", "mysterious", "और मीना! तुम इतनी चुप क्यों हो?"), "+Sarpanch: turn left", "+Sarpanch: point left 2s", "+Camera: pan to Meena 1.2s",
      ("Meena", "Main soch rahi hoon, Sarpanch Babu.", "calm", "मैं सोच रही हूँ, सरपंच बाबू।"), "+Meena: scratch head 2.2s",
      ("Sarpanch", "Sochna? Ye toh sabse bada saboot hai!", "surprised, loud", "सोचना? ये तो सबसे बड़ा सबूत है!"), "+Sarpanch: raise arms 2s", "+Bapi: laugh 2s", "+Dadi: shake head 1.5s", "~boing 0.4",
      ("Bapi", "Aur aap kal raat kahan the, Babu?", "curious", "और आप कल रात कहाँ थे, बाबू?"), "+Bapi: point right 1.8s", "+Camera: reset 1s",
      ("Sarpanch", "Main? Akela so raha tha. Koi gawah nahi!", "confused", "मैं? अकेला सो रहा था। कोई गवाह नहीं!"), "+Sarpanch: scratch head 2.4s",
      ("Sarpanch", "Main khud ko giraftaar karta hoon!", "serious, loud", "मैं ख़ुद को गिरफ़्तार करता हूँ!"), "+Sarpanch: cross arms 3s", "+Camera: zoom in on Sarpanch 1.25 1s", "+Chhotu: laugh 3s", "+Dadi: laugh 3s", "~laugh 0.5 1.6",
      ("Narrator", "Sab hans rahe the. Par Meena ne zameen par kuch dekh liya.", "mysterious", "सब हँस रहे थे। पर मीना ने ज़मीन पर कुछ देख लिया।"), "Camera: reset 1s", "+Dadi: laugh 2s", "+Bapi: laugh 2s", "Camera: zoom in on Meena 1.5 1.4s", "+Meena: look down 2.4s", "~ding 0.5", trans="slide")

scene("Khur ke nishaan", "khet", [("Khur", 18), ("Nishaan", 70), ("Meena", 34), ("Bapi", 20), ("Chhotu", 9)],
      "Nishaan: hide", ("Narrator", "Nishaan mandir se seedhe dhaan ke khet tak gaye.", "mysterious", "निशान मंदिर से सीधे धान के खेत तक गए।"), "Meena: walk right 2s", "+Bapi: walk right 2s", "+Chhotu: walk right 2s", "+Camera: zoom in on Meena 1.2 2s", "~steps 0.35", "Meena: look down 1.4s",
      ("Meena", "Bapi, ye dekho! Kisi ke paon ke nishaan!", "excited", "बापी, ये देखो! किसी के पाँव के निशान!"), "+Meena: point right 2s", "+Bapi: look down 2s", "+Camera: reset 0.8s",
      ("Meena", "Insaan ke nahi. Ye toh khur hain!", "serious", "इंसान के नहीं। ये तो खुर हैं!"), "+Nishaan: show", "~pop 0.6", "+Meena: fingers count 2 2.4s", "+Chhotu: surprised 1.5s", "+Bapi: look right 2s",
      ("Meena", "Aur ye dekho! Laal lakdi ke tukde!", "surprised", "और ये देखो! लाल लकड़ी के टुकड़े!"), "+Meena: point right 2s", "+Meena: look down 2.4s", "~ding 0.5",
      ("Bapi", "Ye rang toh hamare pahiye ka hai!", "surprised", "ये रंग तो हमारे पहिये का है!"), "+Bapi: jump", "+Camera: zoom in on Nishaan 1.2 1.2s",
      "Nishaan: hide", ("Meena", "Seeng. Ghanti. Khur. Aur gud ki khushboo!", "mysterious", "सींग। घंटी। खुर। और गुड़ की खुशबू!"), "+Meena: fingers count 4 3s", "+Camera: zoom in on Meena 1.25 2s", "+Bapi: brows up 2s",
      ("Chhotu", "Maine bola tha na! Seeng wala bhoot!", "proud", "मैंने बोला था ना! सींग वाला भूत!"), "+Chhotu: hands on hips 2s", "+Camera: reset 1s",
      ("Meena", "Nahi Chhotu. Ye chor ghaas khaata hai!", "joking", "नहीं छोटू। ये चोर घास खाता है!"), "+Meena: shake head 1.4s", "+Meena: smile 2.4s",
      ("Bapi", "Suno! Ghanti! Talaab ki taraf!", "urgent", "सुनो! घंटी! तालाब की तरफ़!"), "~goat_bell 0.6", "+Bapi: point right 1.8s", "+Meena: look right 1.8s",
      "Meena: run right 1.8s", "+Bapi: run right 1.8s", "+Chhotu: run right 1.8s", "~steps 0.5", "+Camera: pan right 1.5s", trans="wipe")

scene("Asli chor", "talaab", [("Naya", 5), ("Bapi", 21), ("Meena", 32), ("Chhotu", 43), ("Laxmi", 62), ("Khaya", 72.5), ("Sarpanch", 10), ("Dadi", 88)],
      "Naya: hide", "+Dadi: turn left", ("Narrator", "Talaab ke kinare khada tha, asli chor.", "mysterious", "तालाब के किनारे खड़ा था, असली चोर।"), "Camera: zoom in on Laxmi 1.5 2.4s", "+Laxmi: look down 3s", "~munch 0.7", "~munch 0.6 1.6",
      ("Bapi", "Laxmi? Tum?", "surprised, loud", "लक्ष्मी? तुम?"), "+Camera: reset 0.8s", "+Bapi: jump", "+Laxmi: look left 2s", "+Chhotu: surprised 1.5s",
      ("Laxmi", "Mehhh!", "proud", "में..."), "~bleat 0.7", "+Camera: zoom in on Laxmi 1.25 0.8s",
      ("Chhotu", "Ye bhoot toh meri dost hai!", "happy", "ये भूत तो मेरी दोस्त है!"), "+Chhotu: dance 2.5s", "+Laxmi: look down 2.5s", "+Camera: reset 1s",
      ("Meena", "Pahiye par gud laga tha. Isliye le gayi!", "relieved", "पहिये पर गुड़ लगा था। इसलिए ले गई!"), "+Meena: point right 2s", "+Dadi: surprised 2s", "+Laxmi: look down 3s", "~munch 0.5",
      ("Sarpanch", "Pakdo ise! Hathkadi lagao!", "angry, loud", "पकड़ो इसे! हथकड़ी लगाओ!"), "+Sarpanch: point right 2s", "+Laxmi: look left 2s",
      ("Dadi", "Chaar pair hain, Babu. Kismein lagaoge?", "joking", "चार पैर हैं, बाबू। किसमें लगाओगे?"), "+Dadi: fingers count 4 2.6s", "+Chhotu: laugh 2.5s", "+Bapi: laugh 2.5s", "~laugh 0.4 1.4",
      ("Sarpanch", "Maaf karna. Maine bewajah sab par shak kiya.", "shy", "माफ़ करना। मैंने बेवजह सब पर शक किया।"), "+Sarpanch: pose namaste 2s", "+Camera: zoom in on Sarpanch 1.2 1.2s",
      ("Bapi", "Koi baat nahi. Par rath ab kaise chalega?", "sad", "कोई बात नहीं। पर रथ अब कैसे चलेगा?"), "+Sarpanch: pose reset", "+Bapi: sad 2.6s", "+Camera: pan to Bapi 1s",
      ("Sarpanch", "Meri gaadi ka pahiya lagao! Ye lo!", "proud", "मेरी गाड़ी का पहिया लगाओ! ये लो!"), "+Naya: show", "+Naya: roll right 1.4s", "~pop 0.5", "+Camera: reset 1s", "+Bapi: surprised 2s", "+Meena: clap 2.4s",
      ("Meena", "Pahiya shak se nahi, saath se ghoomta hai!", "loving", "पहिया शक से नहीं, साथ से घूमता है!"), "+Meena: smile 3s", "+Camera: zoom in on Meena 1.2 1.5s", "+Dadi: nod 1.5s", "+Sarpanch: nod 1.5s",
      ("Narrator", "Aur Laxmi? Usne aakhri tukda bhi nahi chhoda!", "joking", "और लक्ष्मी? उसने आख़िरी टुकड़ा भी नहीं छोड़ा!"), "Camera: zoom in on Laxmi 1.5 1.6s", "+Laxmi: look down 2.6s", "~munch 0.7", "Khaya: hide", "~pop 0.5", "Laxmi: talk 0.9s", "~bleat 0.6", trans="circle")

scene("Jai Jagannath", "rathyatra", [("Sarpanch", 4), ("Khali", 8), ("Naya", 12.5), ("Pahiya", 21.1), ("Rassi", 32), ("Bapi", 40), ("Meena", 50), ("Chhotu", 60), ("Laxmi", 73), ("Dadi", 93)],
      "Dadi: turn left", ("Narrator", "Agle din Sarpanch Babu sabko Puri le aaye. Aur saath aaya, chhota rath!", "excited", "अगले दिन सरपंच बाबू सबको पुरी ले आए। और साथ आया, छोटा रथ!"), "FX: confetti 3s", "~conch 0.5", "~dhol 0.35 2.4", "+Camera: zoom in on Meena 1.15 4s", "+Dadi: clap 3s", "+Chhotu: wave right 2s", "Camera: reset 1.2s",
      ("Sarpanch", "Zor lagao! Haiya ho!", "excited, loud", "ज़ोर लगाओ! हैया हो!"), "+Sarpanch: raise arms 1.8s",
      *[("+" if i else "") + w + ": walk right 1.7s" for i, w in enumerate(("Khali", "Naya", "Pahiya", "Rassi", "Bapi", "Meena", "Chhotu", "Laxmi", "Sarpanch"))], "~dhol 0.45", "~goat_bell 0.35",
      ("Chhotu", "Dekho! Pahiya ghoom raha hai!", "excited", "देखो! पहिया घूम रहा है!"), "+Chhotu: point left 2s", "+Chhotu: turn left", "+Camera: zoom in on Bapi 1.15 1s",
      ("Bapi", "Laxmi! Ab ye pahiya mat khana!", "joking", "लक्ष्मी! अब ये पहिया मत खाना!"), "+Bapi: point right 1.8s", "+Dadi: pose reset", "+Camera: reset 1s",
      ("Laxmi", "Mehhh!", "happy", "में..."), "~bleat 0.7", "+Chhotu: laugh 1.5s", "+Meena: laugh 1.5s",
      ("Meena", "Jo saath kheenche, wahi parivaar hai!", "happy", "जो साथ खींचे, वही परिवार है!"), "+Meena: raise arms 2s", "+Camera: zoom in on Meena 1.2 1.2s",
      ("Narrator", "Chhota sa rath. Alag sa pahiya. Aur khushi, poore gaon ki.", "loving", "छोटा सा रथ। अलग सा पहिया। और ख़ुशी, पूरे गाँव की।"), "Camera: zoom in on Khali 1.3 2.2s", "Camera: reset 1.6s",
      ("Bapi", "Jai Jagannath!", "excited, loud", "जय जगन्नाथ!"), "+Bapi: raise arms 2.5s", "+Meena: raise arms 2.5s", "+Chhotu: jump", "+Dadi: pose hands up 1s", "+Sarpanch: raise arms 2.5s", "+FX: fireworks 4s", "~cheer 0.5", "~conch 0.5 0.3",
      ("Chhotu", "Jai Jagannath!", "excited, loud", "जय जगन्नाथ!"), "+FX: confetti 4s", "+Chhotu: raise arms 2s", "+Meena: clap 3s", "+FX: text Jai Jagannath! 4s", "~dhol 0.5", "~fireworks 0.4", "+Laxmi: jump", "+Bapi: dance 3.5s", "+Sarpanch: clap 3s", "+Dadi: smile 3s", trans="white")

story = {"puppet_studio_manifest": 1, "name": "Rath Ka Pahiya", "aspect": "16:9", "voice_mode": "characters",
         "narrator": {"voice": "Divya", "speaks": "kahani sunane wali pyaari awaaz, saaf aur dheere", "captions": True}, "scenes": scenes}
shutil.rmtree(os.path.join(OUT, "images"), ignore_errors=True)
os.makedirs(os.path.join(OUT, "images"))
json.dump(story, open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for s in scenes:
    for f in [s["background"]] + [x["image"] for x in s["background_layers"]] + [c["image"] for c in s["cast"] if "image" in c]:
        shutil.copy(os.path.join(PICS, os.path.basename(f)), os.path.join(OUT, f))
for who in WHO.values():
    zipfile.ZipFile(os.path.join(PEOPLE, who.lower().replace(" ", "_") + "-character.zip")).extractall(OUT)
print(len(scenes), "scenes,", sum("tone" in l for s in scenes for l in s["script"] if isinstance(l, dict)), "spoken lines")
