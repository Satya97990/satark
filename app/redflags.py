import re

from app.linkcheck import check_links
from app.textutils import PHONE_RE

# Simple rules that look for the classic warning signs.
# Each rule gives a weight, and the matched words are sent to the
# frontend so we can highlight them inside the message.
# Patterns cover English, Hinglish, Hindi, Kannada, Tamil, Telugu.

I = re.I

SHARE_VERB = (r"\b(share|send|tell|reply|give|enter|type|verify|bata|batao|bata do|bata dijiye|dijiye|de do|bhejo|dalo|daal do)\b"
              r"|बताएं|बताइए|बताओ|डालें|ತಿಳಿಸಿ|ಕಳುಹಿಸಿ|ಹೇಳಿ|ಹಾಕಿ|சொல்லுங்கள்|சொல்லு|அனுப்ப|உள்ளிடு|చెప్పండి|పంపండి|ఎంటర్")
SECRET_WORDS = (r"\b(otp|o\.t\.p|m?pin|cvv|password|passcode|card number|card details|expiry)\b"
                r"|ओटीपी|पिन|ಒಟಿಪಿ|ಪಿನ್|பின்|పిన్")
NOT_SHARE = (r"(do not|don't|dont|never|not)\s+(share|disclose|tell)|only with the delivery|kisi (ko|ke saath).{0,20}(na|mat)"
             r"|साझा न करें|किसी को न|ಹಂಚಿಕೊಳ್ಳಬೇಡಿ|பகிர வேண்டாம்|పంచుకోవద్దు|including bank staff")

RECEIVE_WORDS = (r"\b(receive|to get the amount|claim|accept|to get|get the money|paise milenge|receive karne|scan)\b"
                 r"|पाने के लिए|ಪಡೆಯಲು|பெற|పొందడానికి")
APPROVE_REQ = (r"(approve|accept)\s+(it|the|my|this)?\s*(collect\s+|payment\s+)?(request)?|request (bheji|bheja).{0,25}approve"
               r"|रिक्वेस्ट.{0,25}अप्रूव|ರಿಕ್ವೆಸ್ಟ್ ಅಪ್ರೂವ್|ಕಲೆಕ್ಟ್ ರಿಕ್ವೆಸ್ಟ್|கோரிக்கையை ஏற்|கலெக்ட் கோரிக்கை|రిక్వెస్ట్ అప్రూవ్|కలెక్ట్ రిక్వెస్ట్")

FEE_WORDS = (r"\b(fee|fees|charge|charges|tax|deposit|duty|gst|processing|registration|clearance|security amount|"
             r"advance|booking amount|stamp duty|top-up|recharge your account|upgrade fee)\b"
             r"|\bpay\s+(rs\.?|inr|₹)?\s?\d"
             r"|शुल्क|फीस|टैक्स|चार्ज|जमा करें|ಶುಲ್ಕ|ಠೇವಣಿ|ಚಾರ್ಜ್|கட்டணம்|வைப்புத்தொகை|ఫీజు|ఛార్జ్|డిపాజిట్")
GET_WORDS = (r"\b(claim|receive|release|withdraw|get|unlock|disburs\w*|confirm|activate|prize|loan|job|offer letter|"
             r"delivery|interview|joining|milega|milenge|tabhi)\b"
             r"|पाने|जारी|मिलेगा|तभी|ऑफर लेटर|डिलीवरी|ಡೆಲಿವರಿ|ವಿತರಣೆ|டெலிவரி|డెలివరీ|ಪಡೆ|ಬಿಡುಗಡೆ|ಸಿಗುತ್ತದೆ|ಆಫರ್|பெற|விடுவிக்க|கிடைக்கும்|ஆஃபர்|పొంద|విడుదల|ఇస్తాము|ఆఫర్")

MONEY_ASK = r"\b(send|transfer|bhejo|bhej de|pay|jama)\b|भेज|ಕಳುಹಿಸ|அனுப்ப|పంపు|పంపండి"

RULES = [
    {
        "id": "asks_secret",
        "weight": 0.5,
        "all": [SECRET_WORDS, SHARE_VERB],
        "unless": NOT_SHARE,
    },
    {
        "id": "pin_to_receive",
        "weight": 0.5,
        "any": [r"(" + SECRET_WORDS + r").{0,60}(" + RECEIVE_WORDS + r")|(" + RECEIVE_WORDS + r").{0,60}(" + SECRET_WORDS + r")",
                APPROVE_REQ],
    },
    {
        "id": "remote_app",
        "weight": 0.5,
        "any": [r"anydesk|teamviewer|quick ?support|rustdesk|\.apk\b|screen ?share"
                r"|download (the |this |our )?[\w ]{0,20}app (from|using) (this|the|our) link|app download karo"
                r"|ऐप डाउनलोड|not available on play store|not play store"],
    },
    {
        "id": "arrest_threat",
        "weight": 0.4,
        "any": [r"\b(arrest|arrested|warrant|fir|cbi|enforcement directorate|narcotics|ncb|money laundering|pmla|"
                r"digital arrest|crime branch|cyber cell|cyber crime|police|terror funding|trafficking)\b"
                r"|गिरफ्तार|वारंट|डिजिटल अरेस्ट|सीबीआई|पुलिस|मनी लॉन्ड्रिंग|ಬಂಧನ|ಪೊಲೀಸ್|ಅರೆಸ್ಟ್|ಅಕ್ರಮ ಹಣ"
                r"|கைது|போலீஸ்|பணமோசடி|சட்டவிரோத|అరెస్ట్|పోలీస్|మనీ లాండరింగ్"],
    },
    {
        "id": "secrecy",
        "weight": 0.35,
        "any": [r"(don't|do not|dont) (tell|inform|discuss with) (anyone|anybody|your family|his parents)|keep (it|this) secret"
                r"|confidential|secret rakhna|kisi ko mat|mat batana|do not disconnect|don't disconnect|cut mat karna"
                r"|stay on (this|the) (video )?call|camera on|not allowed to talk"
                r"|किसी को मत|मत बताना|मत बताइए|किसी से बात न|मत काटिए|ಯಾರಿಗೂ ಹೇಳಬೇಡಿ|ಹೇಳಬೇಡ|ಕಟ್ ಮಾಡಬೇಡಿ"
                r"|யாரிடமும் சொல்ல|சொல்லாதே|துண்டிக்க வேண்டாம்|ఎవరికీ చెప్పవద్దు|చెప్పకు|కట్ చేయవద్దు"],
    },
    {
        "id": "fee_to_get",
        "weight": 0.4,
        "all": [FEE_WORDS, GET_WORDS],
        "unless": r"no fees? (are|is) charged|no payment is required",
    },
    {
        "id": "prize",
        "weight": 0.25,
        "any": [r"\b(win|won|winner|lottery|lucky draw|lucky winner|jackpot|kbc|bumper prize|prize|scratch card|inaam|jeete|jeeti)\b"
                r"|जीत|इनाम|लकी ड्रॉ|ಗೆದ್ದ|ಬಹುಮಾನ|ಲಕ್ಕಿ ಡ್ರಾ|வென்ற|பரிசு|லக்கி|గెలుచు|బహుమతి|లక్కీ"],
    },
    {
        "id": "too_good",
        "weight": 0.3,
        "any": [r"guaranteed|guarantee|zero risk|no risk|risk nahi|double your money|paisa double|\d+\s?% (returns?|profit|per day|daily|accuracy)"
                r"|profit pakka|pakka profit|naukri pakki|pakki naukri|मुनाफा पक्का|पक्का मुनाफा|सीट पक्की|दोगुना|कोई जोखिम नहीं"
                r"|ಗ್ಯಾರಂಟಿ|ಡಬಲ್|ಖಚಿತ ಲಾಭ|ಅಪಾಯವಿಲ್ಲ|லாபம் உறுதி|உறுதியான லாபம்|இரட்டிப்பு|ஆபத்தும் இல்லை"
                r"|గ్యారెంటీ|రెట్టింపు|ఖచ్చితమైన|రిస్క్ లేదు|earn \S+ (daily|per day|roz)|roz \d+|daily income"],
    },
    {
        "id": "urgency",
        "weight": 0.15,
        "any": [r"\b(urgent|urgently|immediately|right now|tonight|within \d+ (hours?|mins?|minutes)|in \d+ hours|last chance|final notice|"
                r"expire today|turant|jaldi|aaj raat|aaj hi)\b"
                r"|तुरंत|आज रात|आज ही|जल्दी|24 घंटे|अंतिम चेतावनी|ತಕ್ಷಣ|ತುರ್ತಾಗಿ|ಇಂದು ರಾತ್ರಿ|ಕೊನೆಯ ಎಚ್ಚರಿಕೆ"
                r"|உடனே|இன்றே|இன்று இரவு|அவசர|இறுதி எச்சரிக்கை|వెంటనే|ఈరోజే|ఈ రాత్రి|అర్జెంట్|చివరి హెచ్చరిక"],
    },
    {
        "id": "block_threat",
        "weight": 0.2,
        "any": [r"\b(blocked|suspended|disconnected|deactivated|frozen|freeze|blacklisted|will be cut|will be closed|"
                r"band ho jayega|band ho jayegi|kat jayegi|kat jayega)\b"
                r"|बंद कर दि|बंद हो जाएगा|काट दी|निलंबित|ब्लॉक|ಬ್ಲಾಕ್|ಕಡಿತ|ರದ್ದಾಗುತ್ತದೆ|ಸ್ಥಗಿತ|முடக்க|துண்டிக்கப்படும்|ரத்து"
                r"|బ్లాక్|కట్ అవుతుంది|రద్దు|లాక్ అయింది"],
    },
    {
        "id": "new_number",
        "weight": 0.35,
        "all": [r"new number|naya number|changed my number|my phone fell|old one is dead|नया नंबर|ಹೊಸ ನಂಬರ್|புது நம்பர்|కొత్త నంబర్",
                MONEY_ASK],
    },
    {
        "id": "account_changed",
        "weight": 0.35,
        "all": [r"new (bank )?account|old account (is )?closed|account (number )?(has )?changed|naya account"
                r"|नया खाता|ಹೊಸ ಖಾತೆ|புதிய கணக்கு|కొత్త ఖాతా",
                r"\b(pay|paid|transfer|send|deposit)\b|भेज|जमा|ಕಳುಹಿಸ|ಪಾವತಿ|அனுப்ப|செலுத்த|పంపు|చెల్లించ"],
    },
    {
        "id": "gift_card",
        "weight": 0.35,
        "any": [r"gift ?cards?|गिफ्ट कार्ड"],
    },
]

TITLES = {
    "qr_receive": {
        "en": "Asks you to scan a QR code to get money. A QR code only sends money from you.",
        "hinglish": "Paise paane ke liye QR scan karne ko keh raha hai. QR se sirf aapke paise jaate hain.",
        "hi": "पैसे पाने के लिए QR स्कैन करने को कह रहा है। QR से सिर्फ आपके पैसे जाते हैं।",
        "kn": "ಹಣ ಪಡೆಯಲು QR ಸ್ಕ್ಯಾನ್ ಮಾಡಲು ಹೇಳುತ್ತಿದೆ. QR ನಿಂದ ನಿಮ್ಮ ಹಣ ಮಾತ್ರ ಹೋಗುತ್ತದೆ.",
        "ta": "பணம் பெற QR ஸ்கேன் செய்யச் சொல்கிறது. QR மூலம் உங்கள் பணம் மட்டுமே போகும்.",
        "te": "డబ్బు పొందడానికి QR స్కాన్ చేయమంటోంది. QR తో మీ డబ్బే పోతుంది.",
    },
    "asks_secret": {
        "en": "Asks for your OTP, PIN or card details",
        "hinglish": "OTP, PIN ya card details maang raha hai",
        "hi": "आपका OTP, PIN या कार्ड की जानकारी माँग रहा है",
        "kn": "ನಿಮ್ಮ OTP, PIN ಅಥವಾ ಕಾರ್ಡ್ ವಿವರ ಕೇಳುತ್ತಿದೆ",
        "ta": "உங்கள் OTP, PIN அல்லது கார்டு விவரங்களைக் கேட்கிறது",
        "te": "మీ OTP, PIN లేదా కార్డ్ వివరాలు అడుగుతోంది",
    },
    "pin_to_receive": {
        "en": "Asks you to enter PIN or approve a request to 'receive' money",
        "hinglish": "Paise 'lene' ke liye PIN ya request approve karwa raha hai",
        "hi": "पैसे 'पाने' के लिए PIN डालने या रिक्वेस्ट अप्रूव करने को कह रहा है",
        "kn": "ಹಣ 'ಪಡೆಯಲು' PIN ಹಾಕಲು ಅಥವಾ ರಿಕ್ವೆಸ್ಟ್ ಒಪ್ಪಲು ಹೇಳುತ್ತಿದೆ",
        "ta": "பணம் 'பெற' PIN போட அல்லது கோரிக்கையை ஏற்கச் சொல்கிறது",
        "te": "డబ్బు 'పొందడానికి' PIN వేయమని లేదా రిక్వెస్ట్ అంగీకరించమని చెబుతోంది",
    },
    "remote_app": {
        "en": "Asks you to install an app or give screen access",
        "hinglish": "App install ya screen access maang raha hai",
        "hi": "ऐप इंस्टॉल करने या स्क्रीन एक्सेस देने को कह रहा है",
        "kn": "ಆ್ಯಪ್ ಇನ್‌ಸ್ಟಾಲ್ ಮಾಡಲು ಅಥವಾ ಸ್ಕ್ರೀನ್ ಪ್ರವೇಶ ಕೊಡಲು ಹೇಳುತ್ತಿದೆ",
        "ta": "ஆப் நிறுவ அல்லது திரை அணுகல் தரச் சொல்கிறது",
        "te": "యాప్ ఇన్‌స్టాల్ చేయమని లేదా స్క్రీన్ యాక్సెస్ ఇవ్వమని అడుగుతోంది",
    },
    "arrest_threat": {
        "en": "Threatens police case or arrest",
        "hinglish": "Police case ya arrest ki dhamki",
        "hi": "पुलिस केस या गिरफ्तारी की धमकी",
        "kn": "ಪೊಲೀಸ್ ಪ್ರಕರಣ ಅಥವಾ ಬಂಧನದ ಬೆದರಿಕೆ",
        "ta": "போலீஸ் வழக்கு அல்லது கைது மிரட்டல்",
        "te": "పోలీస్ కేసు లేదా అరెస్ట్ బెదిరింపు",
    },
    "secrecy": {
        "en": "Tells you to keep it secret or stay on the call",
        "hinglish": "Kisi ko na batane ya call pe bane rehne ko bol raha hai",
        "hi": "किसी को न बताने या कॉल पर बने रहने को कह रहा है",
        "kn": "ಯಾರಿಗೂ ಹೇಳಬೇಡಿ ಅಥವಾ ಕಾಲ್‌ನಲ್ಲೇ ಇರಿ ಎನ್ನುತ್ತಿದೆ",
        "ta": "யாரிடமும் சொல்லாதே அல்லது காலில் இரு என்கிறது",
        "te": "ఎవరికీ చెప్పవద్దని లేదా కాల్‌లోనే ఉండమని చెబుతోంది",
    },
    "fee_to_get": {
        "en": "Asks you to pay a fee first to get money, a prize, a loan or a job",
        "hinglish": "Paisa, inaam, loan ya job ke liye pehle fee maang raha hai",
        "hi": "पैसा, इनाम, लोन या नौकरी के लिए पहले फीस माँग रहा है",
        "kn": "ಹಣ, ಬಹುಮಾನ, ಸಾಲ ಅಥವಾ ಕೆಲಸಕ್ಕಾಗಿ ಮೊದಲು ಶುಲ್ಕ ಕೇಳುತ್ತಿದೆ",
        "ta": "பணம், பரிசு, கடன் அல்லது வேலைக்கு முதலில் கட்டணம் கேட்கிறது",
        "te": "డబ్బు, బహుమతి, లోన్ లేదా ఉద్యోగం కోసం ముందుగా ఫీజు అడుగుతోంది",
    },
    "prize": {
        "en": "Says you won a prize or lottery",
        "hinglish": "Bol raha hai aapne inaam ya lottery jeeti",
        "hi": "कह रहा है कि आपने इनाम या लॉटरी जीती है",
        "kn": "ನೀವು ಬಹುಮಾನ ಅಥವಾ ಲಾಟರಿ ಗೆದ್ದಿದ್ದೀರಿ ಎನ್ನುತ್ತಿದೆ",
        "ta": "நீங்கள் பரிசு அல்லது லாட்டரி வென்றீர்கள் என்கிறது",
        "te": "మీరు బహుమతి లేదా లాటరీ గెలిచారని చెబుతోంది",
    },
    "too_good": {
        "en": "Promises guaranteed or unreal earnings",
        "hinglish": "Pakka ya bahut zyada kamai ka vaada",
        "hi": "पक्की या बहुत ज़्यादा कमाई का वादा",
        "kn": "ಖಚಿತ ಅಥವಾ ಅಸಾಧ್ಯವಾದ ಲಾಭದ ಭರವಸೆ",
        "ta": "உறுதியான அல்லது நம்ப முடியாத லாபம் என்ற வாக்குறுதி",
        "te": "ఖచ్చితమైన లేదా నమ్మశక్యం కాని లాభం అనే హామీ",
    },
    "urgency": {
        "en": "Rushes you to act right now",
        "hinglish": "Turant kuch karne ka dabav",
        "hi": "तुरंत कुछ करने का दबाव",
        "kn": "ತಕ್ಷಣ ಏನಾದರೂ ಮಾಡುವಂತೆ ಒತ್ತಡ",
        "ta": "உடனே செயல்படச் சொல்லும் அழுத்தம்",
        "te": "వెంటనే ఏదో చేయమని ఒత్తిడి",
    },
    "block_threat": {
        "en": "Threatens to block or cut your account or service",
        "hinglish": "Account ya service band karne ki dhamki",
        "hi": "खाता या सेवा बंद करने की धमकी",
        "kn": "ಖಾತೆ ಅಥವಾ ಸೇವೆ ನಿಲ್ಲಿಸುವ ಬೆದರಿಕೆ",
        "ta": "கணக்கு அல்லது சேவையை நிறுத்துவதாக மிரட்டல்",
        "te": "ఖాతా లేదా సేవ ఆపేస్తామనే బెదిరింపు",
    },
    "new_number": {
        "en": "Says 'this is my new number' and asks for money",
        "hinglish": "'Naya number hai' bolkar paise maang raha hai",
        "hi": "'नया नंबर है' कहकर पैसे माँग रहा है",
        "kn": "'ಹೊಸ ನಂಬರ್' ಎಂದು ಹೇಳಿ ಹಣ ಕೇಳುತ್ತಿದೆ",
        "ta": "'புது நம்பர்' என்று சொல்லி பணம் கேட்கிறது",
        "te": "'కొత్త నంబర్' అని చెప్పి డబ్బు అడుగుతోంది",
    },
    "account_changed": {
        "en": "Says the bank account has changed and asks you to pay to a new one",
        "hinglish": "Bol raha hai account badal gaya, naye account me paise bhejo",
        "hi": "कह रहा है कि खाता बदल गया है, नए खाते में पैसे भेजें",
        "kn": "ಖಾತೆ ಬದಲಾಗಿದೆ, ಹೊಸ ಖಾತೆಗೆ ಹಣ ಕಳುಹಿಸಿ ಎನ್ನುತ್ತಿದೆ",
        "ta": "கணக்கு மாறிவிட்டது, புதிய கணக்கிற்கு பணம் அனுப்பு என்கிறது",
        "te": "ఖాతా మారింది, కొత్త ఖాతాకు డబ్బు పంపమని చెబుతోంది",
    },
    "gift_card": {
        "en": "Asks for gift cards",
        "hinglish": "Gift card maang raha hai",
        "hi": "गिफ्ट कार्ड माँग रहा है",
        "kn": "ಗಿಫ್ಟ್ ಕಾರ್ಡ್ ಕೇಳುತ್ತಿದೆ",
        "ta": "கிஃப்ட் கார்டு கேட்கிறது",
        "te": "గిఫ్ట్ కార్డులు అడుగుతోంది",
    },
    "bad_link": {
        "en": "Has a link that is not an official website",
        "hinglish": "Link official website ka nahi hai",
        "hi": "लिंक किसी आधिकारिक वेबसाइट का नहीं है",
        "kn": "ಲಿಂಕ್ ಅಧಿಕೃತ ವೆಬ್‌ಸೈಟ್‌ನದ್ದಲ್ಲ",
        "ta": "இணைப்பு அதிகாரப்பூர்வ இணையதளம் அல்ல",
        "te": "లింక్ అధికారిక వెబ్‌సైట్‌ది కాదు",
    },
    "fake_link": {
        "en": "Has a fake link that copies a real company or bank",
        "hinglish": "Nakli link hai jo asli company ya bank ki nakal karta hai",
        "hi": "नकली लिंक है जो असली कंपनी या बैंक की नकल करता है",
        "kn": "ನಿಜವಾದ ಕಂಪನಿ ಅಥವಾ ಬ್ಯಾಂಕ್ ಅನ್ನು ನಕಲು ಮಾಡುವ ನಕಲಿ ಲಿಂಕ್ ಇದೆ",
        "ta": "உண்மையான நிறுவனம் அல்லது வங்கியைப் போல நடிக்கும் போலி இணைப்பு உள்ளது",
        "te": "అసలైన కంపెనీ లేదా బ్యాంక్‌ను కాపీ చేసే నకిలీ లింక్ ఉంది",
    },
    "unknown_link": {
        "en": "Has a link to a website we don't know",
        "hinglish": "Aisi website ka link hai jise hum nahi jaante",
        "hi": "ऐसी वेबसाइट का लिंक है जिसे हम नहीं जानते",
        "kn": "ನಮಗೆ ಗೊತ್ತಿಲ್ಲದ ವೆಬ್‌ಸೈಟ್‌ನ ಲಿಂಕ್ ಇದೆ",
        "ta": "எங்களுக்குத் தெரியாத இணையதளத்தின் இணைப்பு உள்ளது",
        "te": "మాకు తెలియని వెబ్‌సైట్ లింక్ ఉంది",
    },
    "personal_number": {
        "en": "An 'officer' or 'customer care' gives a personal mobile number",
        "hinglish": "'Officer' ya 'customer care' personal mobile number de raha hai",
        "hi": "'अधिकारी' या 'कस्टमर केयर' निजी मोबाइल नंबर दे रहा है",
        "kn": "'ಅಧಿಕಾರಿ' ಅಥವಾ 'ಕಸ್ಟಮರ್ ಕೇರ್' ವೈಯಕ್ತಿಕ ಮೊಬೈಲ್ ನಂಬರ್ ಕೊಡುತ್ತಿದೆ",
        "ta": "'அதிகாரி' அல்லது 'கஸ்டமர் கேர்' தனிப்பட்ட மொபைல் எண் தருகிறது",
        "te": "'అధికారి' లేదా 'కస్టమర్ కేర్' వ్యక్తిగత మొబైల్ నంబర్ ఇస్తోంది",
    },
}


def _spans(pattern, text):
    return [[m.start(), m.end()] for m in re.finditer(pattern, text, I) if m.end() > m.start()]


def check_personal_number(text):
    official = r"officer|executive|customer care|manager|helpline|cyber cell|अधिकारी|ಅಧಿಕಾರಿ|அதிகாரி|అధికారి"
    if not re.search(official, text, I):
        return []
    return [[m.start(), m.end()] for m in PHONE_RE.finditer(text)]


# how much each kind of link adds to the rule score (see app/linkcheck.py).
# before 17 Dec every link that was not in a short list got 0.3, so normal
# Amazon / Flipkart tracking links were counted as a warning sign
LINK_WEIGHTS = {"fake": ("fake_link", 0.45), "risky": ("bad_link", 0.3), "unknown": ("unknown_link", 0.15)}


def link_flags(links):
    flags = []
    for status in ["fake", "risky", "unknown"]:
        spans = [l["span"] for l in links if l["status"] == status and not (status == "unknown" and l.get("code"))]
        if spans:
            fid, weight = LINK_WEIGHTS[status]
            flags.append({"id": fid, "weight": weight, "spans": spans})
            break  # only the worst kind of link counts
    return flags


def find_flags(text, lang="en", links=None):
    found = []
    for rule in RULES:
        if rule.get("unless") and re.search(rule["unless"], text, I):
            continue
        spans = []
        if "all" in rule:
            parts = [_spans(p, text) for p in rule["all"]]
            if all(parts):
                for p in parts:
                    spans += p
        else:
            for p in rule["any"]:
                spans += _spans(p, text)
        if spans:
            found.append({"id": rule["id"], "weight": rule["weight"], "spans": spans})

    if links is None:
        links = check_links(text)
    found += link_flags(links)
    num_spans = check_personal_number(text)
    if num_spans:
        found.append({"id": "personal_number", "weight": 0.25, "spans": num_spans})

    for f in found:
        f["title"] = TITLES[f["id"]].get(lang, TITLES[f["id"]]["en"])
    found.sort(key=lambda f: -f["weight"])
    return found


def rule_score(flags):
    return min(0.95, sum(f["weight"] for f in flags))
