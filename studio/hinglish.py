"""Turns Roman Hinglish ("kaise ho bhai") into Hindi script for Hindi Piper voices.

It uses a list of common words first (hinglish_words.py, then the older list here), then simple sound rules for the rest.
It is a best effort: unusual words or English words not in the list may sound a bit off.
If a word sounds wrong, write it the way it sounds in the "Say it like" box in the Audio tab.
Text that is already in Hindi script is left as it is.
"""
import re

from . import odia
from .hinglish_words import STEMS, WORDS as MORE

# WORDS and _rules are the first version. Do not change them: first_version() needs them to tell which saved clips were made with
# an old spelling. New words and corrections go in hinglish_words.py.
WORDS = {
    # Hindi / Hinglish
    "hai": "है", "hain": "हैं", "hei": "है", "kya": "क्या", "kaise": "कैसे", "kaisa": "कैसा", "kaisi": "कैसी",
    "ho": "हो", "main": "मैं", "mai": "मैं", "mein": "में", "me": "में", "tum": "तुम", "tu": "तू", "aap": "आप",
    "hum": "हम", "nahi": "नहीं", "nahin": "नहीं", "nai": "नहीं", "haan": "हाँ", "han": "हाँ", "ha": "हाँ",
    "accha": "अच्छा", "acha": "अच्छा", "achha": "अच्छा", "acchha": "अच्छा", "achhi": "अच्छी", "acchi": "अच्छी",
    "achi": "अच्छी", "achhe": "अच्छे", "acche": "अच्छे", "ache": "अच्छे", "theek": "ठीक", "thik": "ठीक",
    "bhai": "भाई", "bhaiya": "भैया", "behen": "बहन", "behan": "बहन", "didi": "दीदी", "dost": "दोस्त",
    "doston": "दोस्तों", "dosto": "दोस्तों", "yaar": "यार", "yar": "यार", "mubarak": "मुबारक", "naya": "नया",
    "nayi": "नई", "naye": "नए", "saal": "साल", "sal": "साल", "ka": "का", "ki": "की", "ke": "के", "ko": "को",
    "se": "से", "par": "पर", "pe": "पे", "aur": "और", "ya": "या", "bhi": "भी", "to": "तो", "toh": "तो",
    "abhi": "अभी", "kab": "कब", "kahan": "कहाँ", "kaha": "कहाँ", "kaun": "कौन", "kon": "कौन", "kyun": "क्यों",
    "kyon": "क्यों", "kyu": "क्यों", "kyunki": "क्योंकि", "chalo": "चलो", "chal": "चल", "chaliye": "चलिए",
    "aao": "आओ", "aaja": "आजा", "jao": "जाओ", "dekho": "देखो", "dekhiye": "देखिए", "suno": "सुनो",
    "bolo": "बोलो", "karo": "करो", "kar": "कर", "karte": "करते", "karta": "करता", "karti": "करती",
    "raha": "रहा", "rahi": "रही", "rahe": "रहे", "tha": "था", "thi": "थी", "the": "थे", "hoga": "होगा",
    "hogi": "होगी", "honge": "होंगे", "mera": "मेरा", "meri": "मेरी", "mere": "मेरे", "tera": "तेरा",
    "teri": "तेरी", "tere": "तेरे", "tumhara": "तुम्हारा", "tumhari": "तुम्हारी", "tumhe": "तुम्हें",
    "tumhein": "तुम्हें", "apna": "अपना", "apni": "अपनी", "apne": "अपने", "sab": "सब", "sabko": "सबको",
    "sabhi": "सभी", "log": "लोग", "logon": "लोगों", "bahut": "बहुत", "bohot": "बहुत", "bahot": "बहुत",
    "bohat": "बहुत", "zyada": "ज़्यादा", "jyada": "ज़्यादा", "kam": "कम", "pyaar": "प्यार", "pyar": "प्यार",
    "khushi": "ख़ुशी", "khush": "ख़ुश", "din": "दिन", "raat": "रात", "aaj": "आज", "kal": "कल",
    "ek": "एक", "do": "दो", "teen": "तीन", "chaar": "चार", "char": "चार", "paanch": "पाँच", "panch": "पाँच",
    "wala": "वाला", "wali": "वाली", "wale": "वाले", "ji": "जी", "namaste": "नमस्ते", "namaskar": "नमस्कार",
    "shukriya": "शुक्रिया", "dhanyavad": "धन्यवाद", "dhanyavaad": "धन्यवाद", "swagat": "स्वागत",
    "maza": "मज़ा", "mazaa": "मज़ा", "maja": "मज़ा", "masti": "मस्ती", "patakhe": "पटाखे", "patakha": "पटाखा",
    "mithai": "मिठाई", "khana": "खाना", "paani": "पानी", "pani": "पानी", "ghar": "घर", "baat": "बात",
    "kuch": "कुछ", "kuchh": "कुछ", "koi": "कोई", "sach": "सच", "sahi": "सही", "galat": "ग़लत",
    "jaldi": "जल्दी", "ruko": "रुको", "ruk": "रुक", "wah": "वाह", "waah": "वाह", "arre": "अरे", "are": "अरे",
    "oye": "ओए", "haha": "हाहा", "mat": "मत", "jaise": "जैसे", "waise": "वैसे", "yeh": "ये", "ye": "ये",
    "woh": "वो", "wo": "वो", "yahan": "यहाँ", "yaha": "यहाँ", "wahan": "वहाँ", "waha": "वहाँ",
    "idhar": "इधर", "udhar": "उधर", "upar": "ऊपर", "neeche": "नीचे", "niche": "नीचे", "andar": "अंदर",
    "bahar": "बाहर", "phir": "फिर", "fir": "फिर", "sirf": "सिर्फ़", "bas": "बस", "badhai": "बधाई",
    "shubh": "शुभ", "varsh": "वर्ष", "hamesha": "हमेशा", "chahiye": "चाहिए", "sakte": "सकते", "sakta": "सकता",
    "sakti": "सकती", "gaya": "गया", "gayi": "गई", "gaye": "गए", "aaya": "आया", "aayi": "आई", "aaye": "आए",
    "jaana": "जाना", "jana": "जाना", "aana": "आना", "ana": "आना", "milte": "मिलते", "milenge": "मिलेंगे",
    "mummy": "मम्मी", "papa": "पापा", "beta": "बेटा", "chacha": "चाचा", "dadi": "दादी", "nani": "नानी",
    "kaam": "काम", "naam": "नाम", "pehle": "पहले", "baad": "बाद", "saath": "साथ", "sath": "साथ",
    "liye": "लिए", "lie": "लिए", "matlab": "मतलब", "samjha": "समझा", "samjhe": "समझे", "pata": "पता",
    "dekh": "देख", "sun": "सुन", "bol": "बोल", "chup": "चुप", "hasna": "हँसना", "ro": "रो", "khelo": "खेलो",
    "naacho": "नाचो", "nacho": "नाचो", "gaana": "गाना", "gana": "गाना", "tayyar": "तैयार", "taiyar": "तैयार",
    "ginti": "गिनती", "shuru": "शुरू", "khatam": "ख़त्म", "ab": "अब", "jab": "जब", "tab": "तब",
    "Ravi": "रवि", "ravi": "रवि", "meera": "मीरा", "mira": "मीरा", "golu": "गोलू",
    # English words that often come in Hinglish
    "happy": "हैप्पी", "new": "न्यू", "year": "ईयर", "years": "ईयर्स", "birthday": "बर्थडे", "party": "पार्टी",
    "hello": "हैलो", "hi": "हाय", "hey": "हे", "bye": "बाय", "ok": "ओके", "okay": "ओके", "thank": "थैंक",
    "thanks": "थैंक्स", "you": "यू", "sorry": "सॉरी", "please": "प्लीज़", "plz": "प्लीज़", "subscribe": "सब्सक्राइब",
    "like": "लाइक", "share": "शेयर", "comment": "कमेंट", "video": "वीडियो", "videos": "वीडियोज़",
    "channel": "चैनल", "friends": "फ्रेंड्स", "friend": "फ्रेंड", "guys": "गाइज़", "welcome": "वेलकम",
    "good": "गुड", "morning": "मॉर्निंग", "night": "नाइट", "evening": "ईवनिंग", "ready": "रेडी",
    "countdown": "काउंटडाउन", "one": "वन", "two": "टू", "three": "थ्री", "four": "फ़ोर", "five": "फ़ाइव",
    "dance": "डांस", "music": "म्यूज़िक", "phone": "फ़ोन", "mobile": "मोबाइल", "school": "स्कूल",
    "game": "गेम", "cake": "केक", "wow": "वॉव", "yes": "यस", "no": "नो", "super": "सुपर", "cool": "कूल",
    "best": "बेस्ट", "time": "टाइम", "family": "फ़ैमिली", "gift": "गिफ़्ट", "selfie": "सेल fie".replace(" fie", "्फ़ी"),
    "photo": "फ़ोटो", "fun": "फ़न", "let's": "लेट्स", "lets": "लेट्स", "go": "गो", "and": "एंड", "my": "माय",
    "love": "लव", "all": "ऑल", "everyone": "एवरीवन", "eve": "ईव", "cheers": "चीयर्स", "fireworks": "फ़ायरवर्क्स",
    "sir": "सर", "madam": "मैडम", "please.": "प्लीज़",
}

CONS = [("chh", "छ"), ("ksh", "क्ष"), ("ch", "च"), ("kh", "ख"), ("gh", "घ"), ("jh", "झ"), ("th", "थ"),
        ("dh", "ध"), ("ph", "फ"), ("bh", "भ"), ("sh", "श"), ("k", "क"), ("g", "ग"), ("j", "ज"), ("t", "त"),
        ("d", "द"), ("n", "न"), ("p", "प"), ("b", "ब"), ("m", "म"), ("y", "य"), ("r", "र"), ("l", "ल"),
        ("v", "व"), ("w", "व"), ("s", "स"), ("h", "ह"), ("f", "फ़"), ("z", "ज़"), ("q", "क"), ("c", "क"),
        ("x", "क्स")]
VOW = [("aa", "आ", "ा"), ("ai", "ऐ", "ै"), ("au", "औ", "ौ"), ("ee", "ई", "ी"), ("ii", "ई", "ी"),
       ("oo", "ऊ", "ू"), ("uu", "ऊ", "ू"), ("ei", "ऐ", "ै"), ("ou", "औ", "ौ"), ("a", "अ", ""),
       ("i", "इ", "ि"), ("u", "उ", "ु"), ("e", "ए", "े"), ("o", "ओ", "ो")]
HAL = "्"


def _tokens(w):
    out, i = [], 0
    while i < len(w):
        for k, iv, m in VOW:
            if w.startswith(k, i):
                out.append(("V", k, iv, m)); i += len(k); break
        else:
            for k, c in CONS:
                if w.startswith(k, i):
                    out.append(("C", k, c)); i += len(k); break
            else:
                i += 1  # unknown letter: skip
    return out


def _rules(w):
    t = _tokens(w)
    s = []
    for j, tok in enumerate(t):
        prev = t[j - 1] if j else None
        nxt = t[j + 1] if j + 1 < len(t) else None
        if tok[0] == "V":
            if prev is None or prev[0] == "V":
                s.append(tok[2])
            continue
        if tok[1] in ("n", "m") and prev and prev[0] == "V" and nxt and nxt[0] == "C" and nxt[1] not in ("y", "h", "r"):
            s.append("ं"); continue
        if tok[1] == "n" and nxt is None and prev and prev[0] == "V" and prev[1] in ("ai", "ei", "ee", "i", "aa", "oo"):
            s.append("ं"); continue
        s.append(tok[2])
        if nxt is None:
            continue
        if nxt[0] == "V":
            k = nxt[1]
            if k == "a" and j + 2 == len(t) and len(t) > 2:
                s.append("ा")  # final "a" is usually long: kya, accha, tha
            elif k == "i" and j + 2 == len(t):
                s.append("ी")  # final "i" is usually long: bhi, sahi
            else:
                s.append(nxt[3])
        else:
            s.append(HAL)
    return "".join(s)


# ---- second version: word endings and better sound rules ----
_AFTER_CONS = {"": "", "a": "ा", "aa": "ा", "e": "े", "i": "ी", "ee": "ी", "o": "ो", "ta": "ता", "te": "ते", "ti": "ती", "na": "ना",
               "ne": "ने", "ni": "नी", "kar": "कर", "ke": "के", "ko": "को", "iye": "िए", "iyega": "िएगा", "ega": "ेगा", "egi": "ेगी",
               "enge": "ेंगे", "engi": "ेंगी", "oge": "ोगे", "ogi": "ोगी", "unga": "ूँगा", "oonga": "ूँगा", "ungi": "ूँगी", "oongi": "ूँगी",
               "un": "ूँ", "oon": "ूँ", "en": "ें", "ein": "ें", "on": "ों", "newala": "नेवाला", "newale": "नेवाले", "newali": "नेवाली"}
_AFTER_VOWEL = {"": "", "ta": "ता", "te": "ते", "ti": "ती", "na": "ना", "ne": "ने", "ni": "नी", "kar": "कर", "ke": "के", "ya": "या",
                "ye": "ए", "yi": "ई", "e": "ए", "i": "ई", "o": "ओ", "iye": "इए", "iyega": "इएगा", "ega": "एगा", "yega": "एगा",
                "egi": "एगी", "yegi": "एगी", "enge": "एंगे", "yenge": "एंगे", "engi": "एंगी", "yengi": "एंगी", "oge": "ओगे", "ogi": "ओगी",
                "unga": "ऊँगा", "oonga": "ऊँगा", "ungi": "ऊँगी", "oongi": "ऊँगी", "un": "ऊँ", "oon": "ऊँ", "en": "एं", "yen": "एं",
                "newala": "नेवाला", "newale": "नेवाले", "newali": "नेवाली"}
_SUFFIX = ("ta", "te", "ti", "na", "ne", "ni", "kar", "ka", "ki", "ke", "ko", "se")  # a word part of its own: chal-te, not chalt-e
_A_END = re.compile(r"(?<=[^aeiou])a(?=(?:ya|ye|yi|yega|yenge|yegi|ta|te|ti|na|ne|ni|ra|re|ri)$)")


def _stem(w):
    for k in range(len(w), 1, -1):  # the longest start that is known wins
        dev = STEMS.get(w[:k])
        if dev:
            end = (_AFTER_VOWEL if w[k - 1] in "aeiou" else _AFTER_CONS).get(w[k:])
            if end is not None:
                return dev + end
    return None


def _spell(w):
    """Sound rules for a word that is in no list."""
    w = re.sub("ck", "k", w.replace("cch", "chch").replace("chchh", "chch"))
    m = _A_END.search(w)
    if m and re.search("[aeiou]", w[:m.start()]):
        w = w[:m.start()] + "aa" + w[m.end():]  # banaya, purana, hamara: this a is long
    if re.search("[aeiou].*[^aeiou]ai$", w):
        w = w[:-2] + "aa" + "i"  # likhai, safai
    t = _tokens(w)
    vowels = sum(x[0] == "V" for x in t)
    s = []
    for j, tok in enumerate(t):
        prev, nxt = t[j - 1] if j else None, t[j + 1] if j + 1 < len(t) else None
        after = t[j + 2] if j + 2 < len(t) else None
        if tok[0] == "V":
            k, last = tok[1], nxt is None
            sign, letter = tok[3], tok[2]
            if k == "a" and (last and len(t) > 2 or nxt and nxt[0] == "V"):
                sign = "ा"  # final "a" is usually long, and so is the one in lagao
            elif k == "i" and last:
                sign, letter = "ी", "ई"
            elif k == "u" and last:
                sign, letter = "ू", "ऊ"
            s.append(letter if prev is None or prev[0] == "V" else sign)
            continue
        k, tail = tok[1], "".join(x[1] for x in t[j + 1:])
        if prev and prev[0] == "V":
            if nxt is None and k == "n":
                if prev[1] in ("ai", "ei", "oo") or vowels > 1 and prev[1] in ("o", "e", "u"):
                    if prev[1] == "u":
                        s[-1] = "ऊ" if s[-1] == "उ" else "ू"
                    s.append("ं")  # hain, mein, hoon, logon, kitaben, karun
                    continue
            if nxt and nxt[0] == "C":
                if k == "m" and nxt[1] in ("p", "b", "ph", "bh") or k == "n" and tail not in _SUFFIX and nxt[2] in "कखगघचछजझतथदधसश":
                    s.append("ं")
                    continue
        s.append(tok[2])
        if nxt is None or nxt[0] == "V":
            continue
        n = nxt[1]
        joined = (prev is None or prev[0] == "C" and j == 1 or after is None or n[0] == k[0] or n == "y" or n == "r" and k in ("t", "d", "k", "g", "p", "b", "dh", "bh", "sh")
                  or n in ("v", "w") and k in ("s", "sh", "t", "d", "dh") or k == "s" and n in ("t", "th", "k", "p") or k == "sh" and n in "tkmn"
                  or k == "r" or k in ("n", "m") and n == "h")
        if joined and (tail not in _SUFFIX or prev is None or k == "s" and n == "t" or n[0] == k[0] and k != "n"):
            s.append(HAL)  # elsewhere Hindi writes no joint: chalta, sabka, khidki
    return "".join(s)


def _known(low):
    dev = MORE.get(low) or WORDS.get(low) or _stem(low)
    if not dev and len(low) > 6 and low[-4:] in ("wala", "wale", "wali", "waal"):  # bikewala
        dev = _known(low[:-4]) or _spell(low[:-4])
        dev += {"wala": "वाला", "wale": "वाले", "wali": "वाली", "waal": "वाल"}[low[-4:]]
    return dev


def _word(m):
    low = m.group(0).lower().strip("'")
    before, after = m.string[:m.start()], m.string[m.end():]
    if low == "hi" and not re.search(r"\w\s*$", before):
        return "हाय"  # "Hi Ravi!", but "main hi"
    if low == "ha" and (re.search(r"\bha[\s,!]*$", before, re.I) or re.match(r"[\s,!]*ha\b", after, re.I)):
        return "हा"  # laughing
    return _known(low) or _spell(low)


def to_devanagari(text):
    text = odia.to_devanagari(text)  # a line in Odia script can still be read by a Hindi voice
    return re.sub(r"[A-Za-z']+", _word, text)


def first_version(text):
    """How the first version of this file spelt the line."""
    def word(m):
        low = m.group(0).lower()
        return WORDS[low] if low in WORDS else _rules(low)
    return re.sub(r"[A-Za-z']+", word, odia.to_devanagari(text))


def respelt(text):
    """The line in Hindi script if it is now spelt differently than in the first version, else "". It is part of a saved clip's
    name, so a clip with a wrongly read word is made again and every other clip is kept."""
    new = to_devanagari(text)
    return "" if new == first_version(text) else new


if __name__ == "__main__":
    import sys
    print(to_devanagari(" ".join(sys.argv[1:]) or "Naya saal mubarak ho doston! Kaise ho bhai, chalo dance karte hain"))
