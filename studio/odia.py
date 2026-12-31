"""Turns Roman Odia ("mu bhala achhi") into Odia script for the Odia Parler voices.

A list of common words comes first, then word endings (gharaku = ghara + ku), then simple sound rules.
It is a best effort, because Roman letters do not show every Odia sound (t is both ତ and ଟ).
If a word sounds wrong, write that word in Odia script, or use the "Say it like" box in the Audio tab.
Text that is already in Odia script is left as it is.
"""
import re

WORDS = {}
for _line in """
mu ମୁଁ|mun ମୁଁ|muu ମୁଁ|mo ମୋ|mora ମୋର|mote ମୋତେ|mate ମତେ|ame ଆମେ|aame ଆମେ|ama ଆମ|aama ଆମ|amara ଆମର|amaku ଆମକୁ
tu ତୁ|to ତୋ|tora ତୋର|tote ତୋତେ|tate ତତେ|tame ତମେ|tume ତୁମେ|tama ତମ|tuma ତୁମ|tamara ତମର|tumara ତୁମର|tamaku ତମକୁ|tumaku ତୁମକୁ
apana ଆପଣ|aapana ଆପଣ|apananka ଆପଣଙ୍କ|apanankara ଆପଣଙ୍କର|apananku ଆପଣଙ୍କୁ|se ସେ|semane ସେମାନେ|taa ତା|tara ତାର|taku ତାକୁ|tanka ତାଙ୍କ|tankara ତାଙ୍କର|tanku ତାଙ୍କୁ
ee ଏ|e ଏ|eha ଏହା|ehi ଏହି|ei ଏଇ|sehi ସେହି|sei ସେଇ|seita ସେଇଟା|eita ଏଇଟା|eithi ଏଇଠି|ethi ଏଠି|ethare ଏଠାରେ|sethi ସେଠି|sethare ସେଠାରେ|ethiki ଏଠିକି|sethiki ସେଠିକି
kana କଣ|kan କଣ|kana' କଣ|kie କିଏ|kiye କିଏ|kaha କହ|kahaku କାହାକୁ|kahara କାହାର|kahinki କାହିଁକି|kahin କାହିଁ|kahi କାହିଁ|kahiki କାହିଁକି|kemiti କେମିତି|kipari କିପରି|kete କେତେ|kebe କେବେ|kethi କେଉଁଠି
keunthi କେଉଁଠି|kouthi କୋଉଠି|kouthare କେଉଁଠାରେ|keun କେଉଁ|kou କୋଉ|kounthi କେଉଁଠି|koutha କୋଉଠା|kounasi କୌଣସି|emiti ଏମିତି|semiti ସେମିତି|jemiti ଯେମିତି|je ଯେ|jie ଯିଏ|jaha ଯାହା|jadi ଯଦି|jete ଯେତେ|jebe ଯେବେ|sete ସେତେ|ete ଏତେ|jouthi ଯେଉଁଠି|jeunthi ଯେଉଁଠି
achhi ଅଛି|achi ଅଛି|acchi ଅଛି|achha ଅଛ|acha ଅଛ|accha ଆଚ୍ଛା|achhanti ଅଛନ୍ତି|achanti ଅଛନ୍ତି|achhu ଅଛୁ|achu ଅଛୁ|thila ଥିଲା|thili ଥିଲି|thile ଥିଲେ|thilu ଥିଲୁ|thiba ଥିବ|thibe ଥିବେ|heba ହେବ|hebe ହେବେ|hebi ହେବି|hela ହେଲା|hele ହେଲେ|heli ହେଲି|hei ହେଇ|hoi ହୋଇ|hauchi ହେଉଛି|heuchi ହେଉଛି|heuchhi ହେଉଛି|hauchhi ହେଉଛି
nahi ନାହିଁ|nahin ନାହିଁ|nai ନାଇଁ|naahi ନାହିଁ|na ନା|naa ନା|nuhe ନୁହେଁ|nuhen ନୁହେଁ|nuha ନୁହଁ|nahanti ନାହାନ୍ତି|han ହଁ|haan ହଁ|hanji ହଁ|hau ହଉ|heu ହେଉ|ha ହଁ|nahile ନହେଲେ|nohile ନହେଲେ
bhala ଭଲ|bhalo ଭଲ|bhal ଭଲ|kharap ଖରାପ|bahut ବହୁତ|bahuta ବହୁତ|tike ଟିକେ|tikie ଟିକିଏ|tikiye ଟିକିଏ|thik ଠିକ୍|theek ଠିକ୍|sundar ସୁନ୍ଦର|sundara ସୁନ୍ଦର|bada ବଡ଼|bado ବଡ଼|badi ବଡ଼ି|chhota ଛୋଟ|chota ଛୋଟ|sana ସାନ|nua ନୂଆ|nuaa ନୂଆ|puruna ପୁରୁଣା|mitha ମିଠା|garam ଗରମ|thanda ଥଣ୍ଡା|jaldi ଜଲ୍ଦି|sighra ଶୀଘ୍ର|dhire ଧୀରେ|satya ସତ୍ୟ|sata ସତ|sate ସତେ|michha ମିଛ|micha ମିଛ
aau ଆଉ|au ଆଉ|aou ଆଉ|o ଓ|ebam ଏବଂ|ebang ଏବଂ|kintu କିନ୍ତୁ|bi ବି|madhya ମଧ୍ୟ|pai ପାଇଁ|pain ପାଇଁ|paain ପାଇଁ|sahita ସହିତ|saha ସହ|sange ସାଙ୍ଗେ|sanga ସାଙ୍ଗ|sangare ସାଙ୍ଗରେ|sange ସାଙ୍ଗରେ|bina ବିନା|parjyanta ପର୍ଯ୍ୟନ୍ତ|tenu ତେଣୁ|tebe ତେବେ|tapare ତାପରେ|tahele ତାହେଲେ|ta ତ|re ରେ|lo ଲୋ|he ହେ|ho ହୋ|go ଗୋ|are ଆରେ|arey ଆରେ|aare ଆରେ|hey ହେ|oho ଓହୋ|chhi ଛି
aji ଆଜି|aaji ଆଜି|kali କାଲି|kaali କାଲି|ebe ଏବେ|sabubele ସବୁବେଳେ|sabu ସବୁ|samaste ସମସ୍ତେ|samastanku ସମସ୍ତଙ୍କୁ|samastankara ସମସ୍ତଙ୍କର|sabuthu ସବୁଠୁ|sabudina ସବୁଦିନ|dina ଦିନ|din ଦିନ|rati ରାତି|raati ରାତି|sakala ସକାଳ|sakale ସକାଳେ|sandhya ସନ୍ଧ୍ୟା|bele ବେଳେ|bela ବେଳ|samaya ସମୟ|masa ମାସ|barsa ବର୍ଷ|barsha ବର୍ଷ|ghanta ଘଣ୍ଟା|thare ଥରେ|puni ପୁଣି|punithare ପୁଣିଥରେ|agaru ଆଗରୁ|age ଆଗେ|agare ଆଗରେ|pachhare ପଛରେ|pachare ପଛରେ|pachhe ପଛେ|upare ଉପରେ|tale ତଳେ|bhitare ଭିତରେ|bahare ବାହାରେ|pakhare ପାଖରେ|pakhaku ପାଖକୁ|dura ଦୂର|dure ଦୂରେ
ghara ଘର|ghar ଘର|gharaku ଘରକୁ|ghare ଘରେ|gaon ଗାଁ|gaan ଗାଁ|gan ଗାଁ|gaanre ଗାଁରେ|gaonre ଗାଁରେ|sahara ସହର|rasta ରାସ୍ତା|bata ବାଟ|dokana ଦୋକାନ|dukana ଦୋକାନ|bajar ବଜାର|bajara ବଜାର|mandira ମନ୍ଦିର|mandir ମନ୍ଦିର|gadi ଗାଡ଼ି|gaadi ଗାଡ଼ି|pani ପାଣି|paani ପାଣି|bhata ଭାତ|dali ଡାଲି|khana ଖାନା|chaha ଚାହା|cha ଚା|phala ଫଳ|machha ମାଛ|macha ମାଛ|kukura କୁକୁର|bilei ବିଲେଇ|gai ଗାଈ|gaai ଗାଈ|gachha ଗଛ|gacha ଗଛ|phula ଫୁଲ|kabata କବାଟ|chabi ଚାବି|tala ତାଲା|paisa ପଇସା|tanka' ଟଙ୍କା|tankaa ଟଙ୍କା|kama କାମ|kaama କାମ|katha କଥା|kathaa କଥା|nama ନାମ|naa' ନାଁ|naan ନାଁ|galpa ଗପ|gapa ଗପ|gita ଗୀତ|bahi ବହି|jaga ଜାଗା|jinisa ଜିନିଷ
bapa ବାପା|baapa ବାପା|bou ବୋଉ|bau ବୋଉ|maa ମା|ma ମା|bhai ଭାଇ|bhaina ଭାଇନା|bhauni ଭଉଣୀ|bhouni ଭଉଣୀ|nani ନାନୀ|apa ଅପା|jeje ଜେଜେ|jejema ଜେଜେମା|jejebapa ଜେଜେବାପା|aai ଆଈ|aja ଅଜା|mausi ମାଉସୀ|mousi ମାଉସୀ|mamu ମାମୁ|dada ଦାଦା|khudi ଖୁଡ଼ୀ|pua ପୁଅ|jhia ଝିଅ|jhiaa ଝିଅ|pila ପିଲା|pilamane ପିଲାମାନେ|loka ଲୋକ|lokamane ଲୋକମାନେ|sanga' ସାଙ୍ଗ|bandhu ବନ୍ଧୁ|bandhumane ବନ୍ଧୁମାନେ|budha ବୁଢ଼ା|budhi ବୁଢ଼ୀ|raja ରାଜା|rani ରାଣୀ|chora ଚୋର|police ପୋଲିସ|sir ସାର୍|sar ସାର୍|babu ବାବୁ|bhagaban ଭଗବାନ|thakura ଠାକୁର|jagannath ଜଗନ୍ନାଥ|jagannatha ଜଗନ୍ନାଥ|jay ଜୟ|jaya ଜୟ
namaskar ନମସ୍କାର|namaskara ନମସ୍କାର|juhar ଜୁହାର|juhara ଜୁହାର|dhanyabad ଧନ୍ୟବାଦ|dhanyabada ଧନ୍ୟବାଦ|dhanyavad ଧନ୍ୟବାଦ|swagata ସ୍ୱାଗତ|swagat ସ୍ୱାଗତ|subha ଶୁଭ|shubha ଶୁଭ|nababarsa ନବବର୍ଷ|nababarsha ନବବର୍ଷ|abhinandana ଅଭିନନ୍ଦନ|khusi ଖୁସି|khushi ଖୁସି|dukha ଦୁଃଖ|raga ରାଗ|dara ଡର|bhaya ଭୟ|kshama କ୍ଷମା|maaf ମାଫ୍|odia ଓଡ଼ିଆ|oriya ଓଡ଼ିଆ|odisha ଓଡ଼ିଶା|orissa ଓଡ଼ିଶା|bhasa ଭାଷା|bhasha ଭାଷା|bharat ଭାରତ|bharata ଭାରତ|bhubaneswar ଭୁବନେଶ୍ୱର|bhubaneshwar ଭୁବନେଶ୍ୱର|katak କଟକ|cuttack କଟକ|puri ପୁରୀ|sambalpur ସମ୍ବଲପୁର
asa ଆସ|aasa ଆସ|asi ଆସି|asu ଆସୁ|asiba ଆସିବ|asibi ଆସିବି|asibe ଆସିବେ|asila ଆସିଲା|asili ଆସିଲି|asile ଆସିଲେ|asuchi ଆସୁଛି|asuchhi ଆସୁଛି|asuchanti ଆସୁଛନ୍ତି|asichi ଆସିଛି|asichhi ଆସିଛି|asanti ଆସନ୍ତି|asantu ଆସନ୍ତୁ
ja ଯା|jaa ଯା|jaao ଯାଅ|jao ଯାଅ|jai ଯାଇ|jau ଯାଉ|jauchi ଯାଉଛି|jauchhi ଯାଉଛି|jaucha ଯାଉଛ|jauchha ଯାଉଛ|jauchu ଯାଉଛୁ|jauchanti ଯାଉଛନ୍ତି|jiba ଯିବା|jibi ଯିବି|jibe ଯିବେ|jibu ଯିବୁ|jaichi ଯାଇଛି|jaichhi ଯାଇଛି|jaithila ଯାଇଥିଲା|jaithili ଯାଇଥିଲି|jaanti ଯାଆନ୍ତି|jantu ଯାଆନ୍ତୁ|gala ଗଲା|gali ଗଲି|gale ଗଲେ|galu ଗଲୁ|chala ଚାଲ|chaala ଚାଲ|chali ଚାଲି|chalantu ଚାଲନ୍ତୁ|chaliba ଚାଲିବା
kara କର|kari କରି|karu କରୁ|kare କରେ|karuchi କରୁଛି|karuchhi କରୁଛି|karucha କରୁଛ|karuchha କରୁଛ|karuchu କରୁଛୁ|karuchanti କରୁଛନ୍ତି|karantu କରନ୍ତୁ|karanti କରନ୍ତି|karani କରନି|karana କରନା|kala କଲା|kali' କଲି|kale କଲେ|kalu କଲୁ
kaha' କହ|kahi' କହି|kuha କୁହ|kuhantu କୁହନ୍ତୁ|kahantu କହନ୍ତୁ|kahuchi କହୁଛି|kahuchhi କହୁଛି|kahucha କହୁଛ|kahuchha କହୁଛ|kahila କହିଲା|kahili କହିଲି|kahile କହିଲେ|kahibi କହିବି|kahiba କହିବା|dekha ଦେଖ|dekhi ଦେଖି|dekhantu ଦେଖନ୍ତୁ|suna ଶୁଣ|shuna ଶୁଣ|suni ଶୁଣି|sunantu ଶୁଣନ୍ତୁ|sunila ଶୁଣିଲା|sunili ଶୁଣିଲି|sunuchi ଶୁଣୁଛି|sunucha ଶୁଣୁଛ|jana ଜାଣ|jaani ଜାଣି|jani ଜାଣି|janichi ଜାଣିଛି|janichhi ଜାଣିଛି|jane ଜାଣେ|janini ଜାଣିନି|janina ଜାଣିନି|janila ଜାଣିଲା|januchi ଜାଣୁଛି
kha ଖା|khaa ଖା|khaao ଖାଅ|khai ଖାଇ|khaiba ଖାଇବା|khaibi ଖାଇବି|khaila ଖାଇଲା|khaili ଖାଇଲି|khauchi ଖାଉଛି|khauchhi ଖାଉଛି|khaucha ଖାଉଛ|khantu ଖାଆନ୍ତୁ|khaichi ଖାଇଛି|pia ପିଅ|piiba ପିଇବା|pii ପିଇ|dia ଦିଅ|de ଦେ|dei ଦେଇ|deba ଦେବ|debi ଦେବି|debe ଦେବେ|dela ଦେଲା|deli ଦେଲି|dele ଦେଲେ|diantu ଦିଅନ୍ତୁ|neba ନେବ|nebi ନେବି|nela ନେଲା|nei ନେଇ|nia ନିଅ|nianti ନିଅନ୍ତି|rakha ରଖ|rakhi ରଖି|rakhantu ରଖନ୍ତୁ|basa ବସ|basi ବସି|basantu ବସନ୍ତୁ|utha ଉଠ|uthi ଉଠି|uthila ଉଠିଲା|raha ରୁହ|ruha ରୁହ|ruhantu ରୁହନ୍ତୁ|rahi ରହି|rahiba ରହିବା|rahuchi ରହୁଛି|para ପାର|pari ପାରି|paribi ପାରିବି|pariba ପାରିବ|paribe ପାରିବେ|paruni ପାରୁନି|parila ପାରିଲା|darkar ଦରକାର|darakara ଦରକାର|darakar ଦରକାର|chahen ଚାହେଁ|chahe ଚାହେଁ|chahuchi ଚାହୁଁଛି|chahuchhi ଚାହୁଁଛି|laguchi ଲାଗୁଛି|laguchhi ଲାଗୁଛି|lagila ଲାଗିଲା|lagi ଲାଗି|lage ଲାଗେ|mila ମିଳ|milila ମିଳିଲା|miliba ମିଳିବ|miluchi ମିଳୁଛି|khola ଖୋଲ|kholila ଖୋଲିଲା|pala ପଳା|palao ପଳାଅ|palaila ପଳାଇଲା|darani ଡରନି|dhara ଧର|dhari ଧରି|chhada ଛାଡ଼|chhadi ଛାଡ଼ି|hasa ହସ|hasuchi ହସୁଛି|kanda କାନ୍ଦ|kanduchi କାନ୍ଦୁଛି|nacha ନାଚ|naachiba ନାଚିବା|nachiba ନାଚିବା|gaiba ଗାଇବା|khela ଖେଳ|kheliba ଖେଳିବା|padha ପଢ଼|padhiba ପଢ଼ିବା|padhuchi ପଢ଼ୁଛି|lekha ଲେଖ|bujhi ବୁଝି|bujhili ବୁଝିଲି|bujhila ବୁଝିଲା|bhuli ଭୁଲି|bhuligali ଭୁଲିଗଲି
eka ଏକ|gote ଗୋଟେ|gotie ଗୋଟିଏ|gotiye ଗୋଟିଏ|dui ଦୁଇ|duita ଦୁଇଟା|tini ତିନି|chari ଚାରି|pancha ପାଞ୍ଚ|panch ପାଞ୍ଚ|chha ଛଅ|chhaa ଛଅ|sata' ସାତ|saata ସାତ|aatha ଆଠ|atha ଆଠ|naa'a ନଅ|nao ନଅ|dasa ଦଶ|dasha ଦଶ|sahe ଶହେ|hajara ହଜାର|hajare ହଜାରେ|lakhya ଲକ୍ଷ|lakha ଲକ୍ଷ
hello ହେଲୋ|hi ହାଏ|bye ବାଏ|happy ହାପି|new ନ୍ୟୁ|year ଇୟର|birthday ବର୍ଥଡେ|party ପାର୍ଟି|phone ଫୋନ୍|mobile ମୋବାଇଲ୍|video ଭିଡିଓ|school ସ୍କୁଲ୍|car କାର୍|bike ବାଇକ୍|bus ବସ୍|train ଟ୍ରେନ୍|doctor ଡାକ୍ତର|hospital ହସ୍ପିଟାଲ୍|please ପ୍ଲିଜ୍|sorry ସରି|thank ଥ୍ୟାଙ୍କ|thanks ଥ୍ୟାଙ୍କ୍ସ|you ୟୁ|ok ଓକେ|okay ଓକେ|yes ୟେସ୍|no ନୋ|plan ପ୍ଲାନ୍|time ଟାଇମ୍|light ଲାଇଟ୍|surprise ସରପ୍ରାଇଜ୍|cake କେକ୍|comment କମେଣ୍ଟ|like ଲାଇକ୍|share ସେୟାର|subscribe ସବସ୍କ୍ରାଇବ୍|channel ଚ୍ୟାନେଲ୍|dance ଡାନ୍ସ|music ମ୍ୟୁଜିକ୍|photo ଫଟୋ|gift ଗିଫ୍ଟ|good ଗୁଡ୍|morning ମର୍ଣ୍ଣିଂ|night ନାଇଟ୍|locker ଲକର୍|uncle ଅଙ୍କଲ୍|aunty ଆଣ୍ଟି|inspector ଇନସ୍ପେକ୍ଟର|don ଡନ୍|meera ମୀରା|mira ମୀରା|rahul ରାହୁଲ|sharma ଶର୍ମା|lala ଲାଲା|bunty ବଣ୍ଟି|golu ଗୋଲୁ|ravi ରବି|ji ଜୀ
""".strip().splitlines():
    for _pair in _line.split("|"):
        _r, _o = _pair.split(" ", 1)
        if not _r.endswith("'"):  # marked: the same Roman spelling is used for a more common word
            WORDS.setdefault(_r, _o)

ENDINGS = [("manankara", "ମାନଙ୍କର"), ("mananku", "ମାନଙ୍କୁ"), ("mananka", "ମାନଙ୍କ"), ("mane", "ମାନେ"), ("nkara", "ଙ୍କର"), ("nku", "ଙ୍କୁ"),
           ("nka", "ଙ୍କ"), ("thiki", "ଠିକି"), ("tharu", "ଠାରୁ"), ("tike", "ଟିକେ"), ("ku", "କୁ"), ("ru", "ରୁ"), ("re", "ରେ"), ("ra", "ର"), ("ta", "ଟା"), ("ti", "ଟି")]
STEMS = dict(x.split() for x in "sun ଶୁଣ|shun ଶୁଣ|jan ଜାଣ|as ଆସ|an ଆଣ|nach ନାଚ|dak ଡାକ|uth ଉଠ|jal ଜଳ|mil ମିଳ|khel ଖେଳ|padh ପଢ଼|chhad ଛାଡ଼|bhang ଭାଙ୍ଗ|kand କାନ୍ଦ|mar ମାର|par ପାର|lag ଲାଗ|chal ଚାଲ|kin କିଣ|har ହାର|dar ଡର|jag ଜାଗ|bhab ଭାବ|man ମାନ|bach ବଞ୍ଚ|banch ବଞ୍ଚ|rag ରାଗ|bandh ବାନ୍ଧ|mag ମାଗ|kat କାଟ|bat ବାଟ|pit ପିଟ|phat ଫାଟ|tan ଟାଣ|shikh ଶିଖ|sikh ଶିଖ|sho ଶୋ|pathe ପଠେ|lekh ଲେଖ|gad ଗଢ଼|pad ପଡ଼|chadh ଚଢ଼|ud ଉଡ଼|daud ଦୌଡ଼|doud ଦୌଡ଼|jit ଜିତ".split("|"))
VERBS = [("ipariba", "ିପାରିବା"), ("iparibi", "ିପାରିବି"), ("iparibe", "ିପାରିବେ"), ("iparila", "ିପାରିଲା"), ("iparili", "ିପାରିଲି"), ("igala", "ିଗଲା"), ("igali", "ିଗଲି"), ("igale", "ିଗଲେ"),
         ("idela", "ିଦେଲା"), ("ideli", "ିଦେଲି"), ("idele", "ିଦେଲେ"), ("ideba", "ିଦେବ"), ("idebi", "ିଦେବି"), ("ijiba", "ିଯିବ"), ("ijibi", "ିଯିବି"), ("ithilu", "ିଥିଲୁ"), ("uthilu", "ୁଥିଲୁ"),
         ("uchhanti", "ୁଛନ୍ତି"), ("uchanti", "ୁଛନ୍ତି"), ("ichhanti", "ିଛନ୍ତି"), ("ichanti", "ିଛନ୍ତି"), ("ithila", "ିଥିଲା"), ("ithili", "ିଥିଲି"),
         ("ithile", "ିଥିଲେ"), ("uthila", "ୁଥିଲା"), ("uthili", "ୁଥିଲି"), ("uthile", "ୁଥିଲେ"), ("uchhi", "ୁଛି"), ("uchi", "ୁଛି"), ("uchha", "ୁଛ"), ("ucha", "ୁଛ"),
         ("uchhu", "ୁଛୁ"), ("uchu", "ୁଛୁ"), ("ichhi", "ିଛି"), ("ichi", "ିଛି"), ("ichha", "ିଛ"), ("icha", "ିଛ"), ("iba", "ିବା"), ("ibi", "ିବି"), ("ibe", "ିବେ"),
         ("ibu", "ିବୁ"), ("ila", "ିଲା"), ("ili", "ିଲି"), ("ile", "ିଲେ"), ("ilu", "ିଲୁ"), ("antu", "ନ୍ତୁ"), ("anti", "ନ୍ତି")]
CONS = [("chh", "ଛ"), ("ksh", "କ୍ଷ"), ("kh", "ଖ"), ("gh", "ଘ"), ("ch", "ଚ"), ("jh", "ଝ"), ("th", "ଥ"), ("dh", "ଧ"), ("ph", "ଫ"), ("bh", "ଭ"), ("sh", "ଶ"),
        ("Th", "ଠ"), ("Dh", "ଢ଼"), ("T", "ଟ"), ("D", "ଡ଼"), ("N", "ଣ"), ("L", "ଳ"), ("S", "ଷ"),
        ("k", "କ"), ("g", "ଗ"), ("j", "ଜ"), ("t", "ତ"), ("d", "ଦ"), ("n", "ନ"), ("p", "ପ"), ("b", "ବ"), ("m", "ମ"), ("y", "ୟ"), ("r", "ର"), ("l", "ଲ"),
        ("v", "ଭ"), ("w", "ୱ"), ("s", "ସ"), ("h", "ହ"), ("f", "ଫ"), ("z", "ଜ"), ("q", "କ"), ("c", "କ"), ("x", "କ୍ସ")]
VOW = [("aa", "ଆ", "ା"), ("ee", "ଈ", "ୀ"), ("ii", "ଈ", "ୀ"), ("oo", "ଊ", "ୂ"), ("uu", "ଊ", "ୂ"), ("a", "ଅ", ""), ("i", "ଇ", "ି"), ("u", "ଉ", "ୁ"), ("e", "ଏ", "େ"), ("o", "ଓ", "ୋ")]
HAL = "୍"
NASAL = {"k": "ଙ", "kh": "ଙ", "g": "ଙ", "gh": "ଙ", "c": "ଙ", "ch": "ଞ", "chh": "ଞ", "j": "ଞ", "jh": "ଞ", "T": "ଣ", "Th": "ଣ", "D": "ଣ", "Dh": "ଣ"}
NUMBERS = dict(zip([*range(21), 30, 40, 50, 60, 70, 80, 90, 100, 1000],
                   "ଶୂନ ଏକ ଦୁଇ ତିନି ଚାରି ପାଞ୍ଚ ଛଅ ସାତ ଆଠ ନଅ ଦଶ ଏଗାର ବାର ତେର ଚଉଦ ପନ୍ଦର ଷୋହଳ ସତର ଅଠର ଊଣେଇଶ କୋଡ଼ିଏ ତିରିଶ ଚାଳିଶ ପଚାଶ ଷାଠିଏ ସତୁରି ଅଶୀ ନବେ ଶହେ ହଜାରେ".split()))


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


def _rules(w, open_end=False):
    """Sound by sound. open_end: an ending with its own vowel sign follows, so the last consonant stays bare."""
    t, s = _tokens(w), []
    for j, tok in enumerate(t):
        prev, nxt = t[j - 1] if j else None, t[j + 1] if j + 1 < len(t) else None
        if tok[0] == "V":
            if prev is None or prev[0] == "V":
                last_a = tok[1] == "a" and prev is not None and nxt is not None  # kiaa..., siana: long after a vowel
                s.append("ଆ" if last_a or (tok[1] == "a" and nxt and nxt[0] == "V") else tok[2])
            continue
        if nxt is None:
            if tok[1] == "g" and prev and prev[1] == "n":
                s[-1] = "ଂ"  # ebang
            else:
                s.append(tok[2] + ("" if open_end else HAL))
        elif nxt[0] == "V":
            after = t[j + 2] if j + 2 < len(t) else None
            s.append(tok[2] + ("ା" if nxt[1] == "a" and after and after[0] == "V" else nxt[3]))  # khai: a before a vowel is long
        else:
            s.append((NASAL.get(nxt[1], tok[2]) if tok[1] == "n" else tok[2]) + HAL)
    return "".join(s)


def _word(w):
    low = w.lower()
    if low in WORDS:
        return WORDS[low]
    for e, o in ENDINGS:
        if low.endswith(e) and len(low) - len(e) >= 3 and low[:-len(e)] in WORDS:
            return WORDS[low[:-len(e)]] + o
    # capital T D N L inside a word mean ଟ ଡ଼ ଣ ଳ (paTa); a capital first letter is only the start of a sentence
    w = low if w.isupper() else low[0] + re.sub(r"[^TDNLS]", lambda m: m.group(0).lower(), w[1:])
    for e, o in VERBS:
        stem = w[:-len(e)]
        if w.endswith(e) and len(stem) >= 2:
            if stem[-1] not in "aeiou":
                return (STEMS.get(stem.lower()) or _rules(stem, True)) + o
            if e[0] in "iu":  # gaiba, khauchi: the ending starts with a full vowel
                return _rules(stem[:-1], True) + {"a": "ା", "e": "େ", "o": "ୋ", "i": "ି", "u": "ୁ"}[stem[-1]] + {"ି": "ଇ", "ୁ": "ଉ"}[o[0]] + o[1:]
    return _rules(w)


def _number(m):
    d = m.group(0)
    return NUMBERS.get(int(d), d)


def from_devanagari(text):
    """Hindi script to Odia script, letter by letter (the two alphabets have the same order)."""
    text = text.replace("ॉ", "ो").replace("ऑ", "ओ").replace("य़", "य").replace("व", "ଵ")
    out = re.sub(r"[\u0900-\u0963\u0966-\u096f]", lambda m: chr(ord(m.group(0)) + 0x200), text)
    return re.sub("[କଖଗଜଫ]଼", lambda m: m.group(0)[0], out).replace("ଵ", "ୱ").replace("ଯ", "ୟ")


def to_devanagari(text):
    """Odia script to Hindi script, so that a Hindi voice can read an Odia line when no Odia voice is there."""
    text = text.replace("ୟ", "ଯ").replace("ୱ", "ଵ").replace("\u0b57", "").replace("\u0b56", "")
    return re.sub(r"[\u0b01-\u0b63\u0b66-\u0b6f]", lambda m: chr(ord(m.group(0)) - 0x200), text)


def to_odia(text):
    text = re.sub(r"[A-Za-z']+", lambda m: _word(m.group(0).strip("'")) if m.group(0).strip("'") else "", from_devanagari(text))
    text = re.sub(r"(\d) ?ତ(?= )", r"\1ଟା", text)  # 2 ta
    return re.sub(r"(?<![\d.,:])\d+(?![\d:]|[.,]\d)", _number, text)


if __name__ == "__main__":
    import sys
    print(to_odia(" ".join(sys.argv[1:]) or "Namaskar bandhumane! Tame kemiti achha? Mu bhala achhi."))
