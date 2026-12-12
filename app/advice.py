# Fixed text shown to the user. These are written by hand on purpose:
# helpline numbers and websites must never come from the AI model.
#
# Official sources for the steps:
#   Chakshu (Sanchar Saathi) - report suspected fraud calls/SMS/WhatsApp
#   1930 / cybercrime.gov.in  - if money is already lost

CHAKSHU_URL = "https://sancharsaathi.gov.in/sfc/"
CYBERCRIME_URL = "https://cybercrime.gov.in"
HELPLINE = "1930"

LANGS = ["en", "hinglish", "hi", "kn", "ta", "te"]

VERDICT_TEXT = {
    "scam": {"en": "Scam", "hinglish": "Scam hai", "hi": "धोखा है (स्कैम)", "kn": "ವಂಚನೆ (ಸ್ಕ್ಯಾಮ್)",
             "ta": "மோசடி (ஸ்கேம்)", "te": "మోసం (స్కామ్)"},
    "suspicious": {"en": "Suspicious", "hinglish": "Shaq wala message", "hi": "संदिग्ध", "kn": "ಸಂಶಯಾಸ್ಪದ",
                   "ta": "சந்தேகத்திற்குரியது", "te": "అనుమానాస్పదం"},
    "safe": {"en": "Looks safe", "hinglish": "Theek lag raha hai", "hi": "सुरक्षित लगता है",
             "kn": "ಸುರಕ್ಷಿತವಾಗಿ ಕಾಣುತ್ತದೆ", "ta": "பாதுகாப்பானதாகத் தெரிகிறது", "te": "సురక్షితంగా కనిపిస్తోంది"},
}

TYPE_NAMES = {
    "digital_arrest": {"en": "Digital arrest / fake police", "hinglish": "Digital arrest / nakli police",
                       "hi": "डिजिटल अरेस्ट / नकली पुलिस", "kn": "ಡಿಜಿಟಲ್ ಅರೆಸ್ಟ್ / ನಕಲಿ ಪೊಲೀಸ್",
                       "ta": "டிஜிட்டல் அரெஸ்ட் / போலி போலீஸ்", "te": "డిజిటల్ అరెస్ట్ / నకిలీ పోలీస్"},
    "bank_kyc": {"en": "Fake bank / KYC alert", "hinglish": "Nakli bank / KYC message", "hi": "नकली बैंक / केवाईसी संदेश",
                 "kn": "ನಕಲಿ ಬ್ಯಾಂಕ್ / KYC ಸಂದೇಶ", "ta": "போலி வங்கி / KYC செய்தி", "te": "నకిలీ బ్యాంక్ / KYC సందేశం"},
    "parcel_courier": {"en": "Fake parcel / courier", "hinglish": "Nakli parcel / courier", "hi": "नकली पार्सल / कूरियर",
                       "kn": "ನಕಲಿ ಪಾರ್ಸೆಲ್ / ಕೊರಿಯರ್", "ta": "போலி பார்சல் / கூரியர்", "te": "నకిలీ పార్సిల్ / కొరియర్"},
    "job_task": {"en": "Fake job / online task", "hinglish": "Nakli job / online task", "hi": "नकली नौकरी / ऑनलाइन टास्क",
                 "kn": "ನಕಲಿ ಉದ್ಯೋಗ / ಆನ್‌ಲೈನ್ ಟಾಸ್ಕ್", "ta": "போலி வேலை / ஆன்லைன் டாஸ்க்", "te": "నకిలీ ఉద్యోగం / ఆన్‌లైన్ టాస్క్"},
    "investment": {"en": "Investment / trading scam", "hinglish": "Investment / trading scam", "hi": "निवेश / ट्रेडिंग धोखा",
                   "kn": "ಹೂಡಿಕೆ / ಟ್ರೇಡಿಂಗ್ ವಂಚನೆ", "ta": "முதலீடு / டிரேடிங் மோசடி", "te": "పెట్టుబడి / ట్రేడింగ్ మోసం"},
    "bill_payment": {"en": "Fake bill or fine (power, gas, challan)", "hinglish": "Nakli bill ya challan",
                     "hi": "नकली बिल या चालान", "kn": "ನಕಲಿ ಬಿಲ್ ಅಥವಾ ದಂಡ", "ta": "போலி பில் அல்லது அபராதம்",
                     "te": "నకిలీ బిల్లు లేదా జరిమానా"},
    "upi_refund": {"en": "UPI 'refund' / wrong-transfer trick", "hinglish": "UPI refund / galti se paise wala trick",
                   "hi": "यूपीआई रिफंड / गलती से पैसे वाली चाल", "kn": "UPI ರಿಫಂಡ್ / ತಪ್ಪಾಗಿ ಹಣ ಕಳುಹಿಸಿದ ತಂತ್ರ",
                   "ta": "UPI ரீஃபண்ட் / தவறாக அனுப்பிய பண தந்திரம்", "te": "UPI రీఫండ్ / పొరపాటున పంపిన డబ్బు ట్రిక్"},
    "lottery_prize": {"en": "Lottery / prize scam", "hinglish": "Lottery / inaam scam", "hi": "लॉटरी / इनाम धोखा",
                      "kn": "ಲಾಟರಿ / ಬಹುಮಾನ ವಂಚನೆ", "ta": "லாட்டரி / பரிசு மோசடி", "te": "లాటరీ / బహుమతి మోసం"},
    "loan_offer": {"en": "Fake loan offer", "hinglish": "Nakli loan offer", "hi": "नकली लोन ऑफर",
                   "kn": "ನಕಲಿ ಸಾಲದ ಆಫರ್", "ta": "போலி கடன் சலுகை", "te": "నకిలీ లోన్ ఆఫర్"},
    "impersonation": {"en": "Someone pretending to be family, friend or boss", "hinglish": "Family/dost/boss banke dhokha",
                      "hi": "परिवार, दोस्त या बॉस बनकर धोखा", "kn": "ಕುಟುಂಬ, ಸ್ನೇಹಿತ ಅಥವಾ ಬಾಸ್ ಎಂದು ನಟಿಸಿ ವಂಚನೆ",
                      "ta": "குடும்பம், நண்பர் அல்லது பாஸ் போல் நடித்து மோசடி", "te": "కుటుంబం, స్నేహితుడు లేదా బాస్‌లా నటించి మోసం"},
}

TYPE_TIPS = {
    "digital_arrest": {
        "en": "Police, CBI or courts never arrest anyone on a video call. 'Digital arrest' does not exist in Indian law.",
        "hinglish": "Police, CBI ya court kabhi video call pe arrest nahi karte. 'Digital arrest' naam ki cheez kanoon me hai hi nahi.",
        "hi": "पुलिस, सीबीआई या कोर्ट कभी वीडियो कॉल पर गिरफ्तार नहीं करते। 'डिजिटल अरेस्ट' नाम की कोई चीज़ कानून में नहीं है।",
        "kn": "ಪೊಲೀಸ್, ಸಿಬಿಐ ಅಥವಾ ನ್ಯಾಯಾಲಯ ಎಂದಿಗೂ ವಿಡಿಯೋ ಕಾಲ್‌ನಲ್ಲಿ ಬಂಧಿಸುವುದಿಲ್ಲ. 'ಡಿಜಿಟಲ್ ಅರೆಸ್ಟ್' ಎಂಬುದು ಕಾನೂನಿನಲ್ಲಿ ಇಲ್ಲ.",
        "ta": "போலீஸ், சிபிஐ அல்லது நீதிமன்றம் ஒருபோதும் வீடியோ காலில் கைது செய்யாது. 'டிஜிட்டல் அரெஸ்ட்' என்பது சட்டத்தில் இல்லை.",
        "te": "పోలీస్, సీబీఐ లేదా కోర్టు ఎప్పుడూ వీడియో కాల్‌లో అరెస్ట్ చేయవు. 'డిజిటల్ అరెస్ట్' అనేది చట్టంలో లేదు.",
    },
    "bank_kyc": {
        "en": "Banks never ask for OTP, PIN or KYC updates through SMS links. Use only your bank's official app or branch.",
        "hinglish": "Bank kabhi SMS link se OTP, PIN ya KYC nahi maangte. Sirf bank ka official app ya branch use karo.",
        "hi": "बैंक कभी SMS लिंक से OTP, PIN या केवाईसी नहीं माँगते। सिर्फ बैंक का आधिकारिक ऐप या शाखा इस्तेमाल करें।",
        "kn": "ಬ್ಯಾಂಕ್‌ಗಳು ಎಂದಿಗೂ SMS ಲಿಂಕ್ ಮೂಲಕ OTP, PIN ಅಥವಾ KYC ಕೇಳುವುದಿಲ್ಲ. ಬ್ಯಾಂಕಿನ ಅಧಿಕೃತ ಆ್ಯಪ್ ಅಥವಾ ಶಾಖೆಯನ್ನೇ ಬಳಸಿ.",
        "ta": "வங்கிகள் ஒருபோதும் SMS இணைப்பு மூலம் OTP, PIN அல்லது KYC கேட்காது. வங்கியின் அதிகாரப்பூர்வ ஆப் அல்லது கிளையை மட்டும் பயன்படுத்துங்கள்.",
        "te": "బ్యాంకులు ఎప్పుడూ SMS లింక్ ద్వారా OTP, PIN లేదా KYC అడగవు. బ్యాంక్ అధికారిక యాప్ లేదా బ్రాంచ్‌నే వాడండి.",
    },
    "parcel_courier": {
        "en": "Courier companies don't ask for fees through random links or WhatsApp. Track the parcel on the official website.",
        "hinglish": "Courier company kabhi random link ya WhatsApp se fee nahi maangti. Official website pe tracking number se check karo.",
        "hi": "कूरियर कंपनियाँ अनजान लिंक या व्हाट्सएप से फीस नहीं माँगतीं। आधिकारिक वेबसाइट पर ट्रैकिंग नंबर से जाँचें।",
        "kn": "ಕೊರಿಯರ್ ಕಂಪನಿಗಳು ಅಪರಿಚಿತ ಲಿಂಕ್ ಅಥವಾ ವಾಟ್ಸಾಪ್ ಮೂಲಕ ಶುಲ್ಕ ಕೇಳುವುದಿಲ್ಲ. ಅಧಿಕೃತ ವೆಬ್‌ಸೈಟ್‌ನಲ್ಲಿ ಪರಿಶೀಲಿಸಿ.",
        "ta": "கூரியர் நிறுவனங்கள் தெரியாத இணைப்பு அல்லது வாட்ஸ்அப் மூலம் கட்டணம் கேட்காது. அதிகாரப்பூர்வ இணையதளத்தில் பாருங்கள்.",
        "te": "కొరియర్ కంపెనీలు తెలియని లింక్ లేదా వాట్సాప్ ద్వారా ఫీజు అడగవు. అధికారిక వెబ్‌సైట్‌లో చూడండి.",
    },
    "job_task": {
        "en": "Real jobs never ask you to pay to join or to 'unlock' your earnings.",
        "hinglish": "Asli job me kabhi join karne ya kamai 'unlock' karne ke liye paise nahi dene padte.",
        "hi": "असली नौकरी में कभी जॉइन करने या कमाई 'अनलॉक' करने के लिए पैसे नहीं देने पड़ते।",
        "kn": "ನಿಜವಾದ ಕೆಲಸಕ್ಕೆ ಸೇರಲು ಅಥವಾ ಗಳಿಕೆಯನ್ನು 'ಅನ್‌ಲಾಕ್' ಮಾಡಲು ಎಂದಿಗೂ ಹಣ ಕಟ್ಟಬೇಕಿಲ್ಲ.",
        "ta": "உண்மையான வேலையில் சேர அல்லது வருமானத்தை 'அன்லாக்' செய்ய பணம் கட்ட வேண்டியதில்லை.",
        "te": "నిజమైన ఉద్యోగంలో చేరడానికి లేదా సంపాదనను 'అన్‌లాక్' చేయడానికి డబ్బు కట్టాల్సిన అవసరం లేదు.",
    },
    "investment": {
        "en": "No one can guarantee returns. Check if the adviser is SEBI-registered and invest only through known apps.",
        "hinglish": "Koi bhi pakka profit guarantee nahi kar sakta. Advisor SEBI-registered hai ya nahi check karo.",
        "hi": "कोई भी पक्का मुनाफा गारंटी नहीं कर सकता। सलाहकार सेबी-रजिस्टर्ड है या नहीं, जाँचें।",
        "kn": "ಯಾರೂ ಲಾಭವನ್ನು ಖಚಿತಪಡಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ. ಸಲಹೆಗಾರ SEBI ನೋಂದಾಯಿತರೇ ಎಂದು ಪರಿಶೀಲಿಸಿ.",
        "ta": "யாரும் லாபத்தை உறுதி செய்ய முடியாது. ஆலோசகர் SEBI-யில் பதிவு செய்தவரா என்று பாருங்கள்.",
        "te": "ఎవరూ లాభాన్ని గ్యారెంటీ చేయలేరు. సలహాదారు SEBI రిజిస్టర్డ్ అవునో కాదో చూడండి.",
    },
    "bill_payment": {
        "en": "Power, gas and water companies don't send an officer's mobile number. Pay bills only on the official app or website.",
        "hinglish": "Bijli, gas, paani vibhag kabhi officer ka mobile number nahi bhejte. Bill sirf official app ya website pe bharo.",
        "hi": "बिजली, गैस और पानी विभाग अधिकारी का मोबाइल नंबर नहीं भेजते। बिल सिर्फ आधिकारिक ऐप या वेबसाइट पर भरें।",
        "kn": "ವಿದ್ಯುತ್, ಗ್ಯಾಸ್, ನೀರಿನ ಇಲಾಖೆಗಳು ಅಧಿಕಾರಿಯ ಮೊಬೈಲ್ ನಂಬರ್ ಕಳುಹಿಸುವುದಿಲ್ಲ. ಬಿಲ್ ಅನ್ನು ಅಧಿಕೃತ ಆ್ಯಪ್‌ನಲ್ಲೇ ಕಟ್ಟಿ.",
        "ta": "மின்சாரம், கேஸ், தண்ணீர் துறைகள் அதிகாரியின் மொபைல் எண்ணை அனுப்பாது. பில்லை அதிகாரப்பூர்வ ஆப்பில் மட்டும் செலுத்துங்கள்.",
        "te": "కరెంట్, గ్యాస్, నీటి శాఖలు అధికారి మొబైల్ నంబర్ పంపవు. బిల్లును అధికారిక యాప్‌లోనే చెల్లించండి.",
    },
    "upi_refund": {
        "en": "You never need to enter your UPI PIN or scan a QR to receive money. The PIN is only for paying.",
        "hinglish": "Paise lene ke liye kabhi UPI PIN dalna ya QR scan nahi karna padta. PIN sirf paise bhejne ke liye hai.",
        "hi": "पैसे पाने के लिए कभी यूपीआई पिन डालने या QR स्कैन करने की ज़रूरत नहीं होती। पिन सिर्फ पैसे भेजने के लिए है।",
        "kn": "ಹಣ ಪಡೆಯಲು ಎಂದಿಗೂ UPI ಪಿನ್ ಹಾಕುವ ಅಥವಾ QR ಸ್ಕ್ಯಾನ್ ಮಾಡುವ ಅಗತ್ಯವಿಲ್ಲ. ಪಿನ್ ಹಣ ಕಳುಹಿಸಲು ಮಾತ್ರ.",
        "ta": "பணம் பெற UPI பின் போடவோ QR ஸ்கேன் செய்யவோ தேவையில்லை. பின் பணம் அனுப்ப மட்டுமே.",
        "te": "డబ్బు పొందడానికి UPI పిన్ వేయాల్సిన లేదా QR స్కాన్ చేయాల్సిన అవసరం లేదు. పిన్ డబ్బు పంపడానికి మాత్రమే.",
    },
    "lottery_prize": {
        "en": "You can't win a lottery you never entered. Real prizes never ask for a fee or tax first.",
        "hinglish": "Jis lottery me hissa hi nahi liya, wo jeet nahi sakte. Asli inaam ke liye pehle fee ya tax nahi dena padta.",
        "hi": "जिस लॉटरी में आपने भाग नहीं लिया, उसे आप जीत नहीं सकते। असली इनाम के लिए पहले फीस या टैक्स नहीं देना पड़ता।",
        "kn": "ನೀವು ಭಾಗವಹಿಸದ ಲಾಟರಿಯನ್ನು ಗೆಲ್ಲಲು ಸಾಧ್ಯವಿಲ್ಲ. ನಿಜವಾದ ಬಹುಮಾನಕ್ಕೆ ಮೊದಲು ಶುಲ್ಕ ಕೇಳುವುದಿಲ್ಲ.",
        "ta": "நீங்கள் பங்கேற்காத லாட்டரியை வெல்ல முடியாது. உண்மையான பரிசுக்கு முன்கூட்டியே கட்டணம் கேட்க மாட்டார்கள்.",
        "te": "మీరు పాల్గొనని లాటరీని గెలవలేరు. నిజమైన బహుమతికి ముందుగా ఫీజు అడగరు.",
    },
    "loan_offer": {
        "en": "Real lenders never take a fee on UPI before giving the loan. Never give a loan app access to your contacts.",
        "hinglish": "Asli lender loan se pehle UPI pe fee nahi lete. Loan app ko kabhi contacts ka access mat do.",
        "hi": "असली लोन देने वाले लोन से पहले यूपीआई पर फीस नहीं लेते। लोन ऐप को कभी कॉन्टैक्ट्स की अनुमति न दें।",
        "kn": "ನಿಜವಾದ ಸಾಲದಾತರು ಸಾಲಕ್ಕೆ ಮುಂಚೆ UPI ಮೂಲಕ ಶುಲ್ಕ ಪಡೆಯುವುದಿಲ್ಲ. ಲೋನ್ ಆ್ಯಪ್‌ಗೆ ಕಾಂಟ್ಯಾಕ್ಟ್ ಅನುಮತಿ ಕೊಡಬೇಡಿ.",
        "ta": "உண்மையான கடன் நிறுவனங்கள் கடனுக்கு முன் UPI மூலம் கட்டணம் வாங்காது. கடன் ஆப்புக்கு காண்டாக்ட் அனுமதி தராதீர்கள்.",
        "te": "నిజమైన లోన్ సంస్థలు లోన్‌కు ముందు UPI ద్వారా ఫీజు తీసుకోవు. లోన్ యాప్‌కు కాంటాక్ట్స్ అనుమతి ఇవ్వకండి.",
    },
    "impersonation": {
        "en": "Call the person on their old number before sending money. Scammers say 'new number' and 'don't tell anyone'.",
        "hinglish": "Paise bhejne se pehle us insaan ko purane number pe call karo. Thug 'naya number' aur 'kisi ko mat batana' bolte hain.",
        "hi": "पैसे भेजने से पहले उस व्यक्ति को पुराने नंबर पर कॉल करें। ठग 'नया नंबर' और 'किसी को मत बताना' कहते हैं।",
        "kn": "ಹಣ ಕಳುಹಿಸುವ ಮೊದಲು ಆ ವ್ಯಕ್ತಿಗೆ ಹಳೆಯ ನಂಬರ್‌ಗೆ ಕರೆ ಮಾಡಿ. ವಂಚಕರು 'ಹೊಸ ನಂಬರ್', 'ಯಾರಿಗೂ ಹೇಳಬೇಡ' ಎನ್ನುತ್ತಾರೆ.",
        "ta": "பணம் அனுப்பும் முன் அந்த நபரை பழைய எண்ணில் அழையுங்கள். மோசடிக்காரர்கள் 'புது நம்பர்', 'யாரிடமும் சொல்லாதே' என்பார்கள்.",
        "te": "డబ్బు పంపే ముందు ఆ వ్యక్తికి పాత నంబర్‌కి కాల్ చేయండి. మోసగాళ్లు 'కొత్త నంబర్', 'ఎవరికీ చెప్పకు' అంటారు.",
    },
}

STEPS = {
    "en": [
        "Do not pay, do not share any OTP or PIN, and do not open links or apps from this message.",
        "Report the number on Chakshu (Sanchar Saathi website or app).",
        "Already paid or shared details? Call 1930 right away or complain at cybercrime.gov.in. Also call your bank to block your card or account.",
    ],
    "hinglish": [
        "Paise mat bhejo, OTP ya PIN kisi ko mat do, aur is message ka link ya app mat kholo.",
        "Number ko Chakshu pe report karo (Sanchar Saathi website ya app).",
        "Paise chale gaye ya details de di? Turant 1930 pe call karo ya cybercrime.gov.in pe complaint karo. Bank ko call karke card/account block karwao.",
    ],
    "hi": [
        "पैसे न भेजें, कोई OTP या PIN न बताएं, और इस संदेश के लिंक या ऐप न खोलें।",
        "इस नंबर की शिकायत चक्षु पर करें (संचार साथी वेबसाइट या ऐप)।",
        "पैसे चले गए या जानकारी दे दी? तुरंत 1930 पर कॉल करें या cybercrime.gov.in पर शिकायत करें। बैंक को कॉल करके कार्ड/खाता ब्लॉक करवाएं।",
    ],
    "kn": [
        "ಹಣ ಕಳುಹಿಸಬೇಡಿ, ಯಾವುದೇ OTP ಅಥವಾ PIN ಹೇಳಬೇಡಿ, ಈ ಸಂದೇಶದ ಲಿಂಕ್ ಅಥವಾ ಆ್ಯಪ್ ತೆರೆಯಬೇಡಿ.",
        "ಈ ನಂಬರ್ ಬಗ್ಗೆ ಚಕ್ಷುನಲ್ಲಿ ದೂರು ನೀಡಿ (ಸಂಚಾರ್ ಸಾಥಿ ವೆಬ್‌ಸೈಟ್ ಅಥವಾ ಆ್ಯಪ್).",
        "ಹಣ ಹೋಗಿದೆಯೇ ಅಥವಾ ವಿವರ ಕೊಟ್ಟಿದ್ದೀರಾ? ತಕ್ಷಣ 1930 ಗೆ ಕರೆ ಮಾಡಿ ಅಥವಾ cybercrime.gov.in ನಲ್ಲಿ ದೂರು ನೀಡಿ. ಬ್ಯಾಂಕ್‌ಗೆ ಕರೆ ಮಾಡಿ ಕಾರ್ಡ್/ಖಾತೆ ಬ್ಲಾಕ್ ಮಾಡಿಸಿ.",
    ],
    "ta": [
        "பணம் அனுப்பாதீர்கள், எந்த OTP அல்லது PIN-ஐயும் சொல்லாதீர்கள், இந்த செய்தியின் இணைப்பு அல்லது ஆப்பைத் திறக்காதீர்கள்.",
        "இந்த எண்ணை சக்ஷுவில் புகார் செய்யுங்கள் (சஞ்சார் சாத்தி இணையதளம் அல்லது ஆப்).",
        "பணம் போய்விட்டதா அல்லது விவரங்களைக் கொடுத்துவிட்டீர்களா? உடனே 1930-ஐ அழையுங்கள் அல்லது cybercrime.gov.in-ல் புகார் செய்யுங்கள். வங்கியை அழைத்து கார்டு/கணக்கை முடக்குங்கள்.",
    ],
    "te": [
        "డబ్బు పంపకండి, ఏ OTP లేదా PIN చెప్పకండి, ఈ సందేశంలోని లింక్ లేదా యాప్ తెరవకండి.",
        "ఈ నంబర్‌పై చక్షులో ఫిర్యాదు చేయండి (సంచార్ సాథీ వెబ్‌సైట్ లేదా యాప్).",
        "డబ్బు పోయిందా లేదా వివరాలు ఇచ్చేశారా? వెంటనే 1930కి కాల్ చేయండి లేదా cybercrime.gov.inలో ఫిర్యాదు చేయండి. బ్యాంక్‌కి కాల్ చేసి కార్డ్/ఖాతా బ్లాక్ చేయించండి.",
    ],
}

SAFE_NOTE = {
    "en": "This looks like a normal message. Still, never share your OTP or PIN with anyone.",
    "hinglish": "Ye normal message lag raha hai. Phir bhi apna OTP ya PIN kabhi kisi ko mat batana.",
    "hi": "यह सामान्य संदेश लगता है। फिर भी अपना OTP या PIN कभी किसी को न बताएं।",
    "kn": "ಇದು ಸಾಮಾನ್ಯ ಸಂದೇಶದಂತೆ ಕಾಣುತ್ತದೆ. ಆದರೂ ನಿಮ್ಮ OTP ಅಥವಾ PIN ಅನ್ನು ಯಾರಿಗೂ ಹೇಳಬೇಡಿ.",
    "ta": "இது சாதாரண செய்தி போல் தெரிகிறது. இருந்தாலும் உங்கள் OTP அல்லது PIN-ஐ யாரிடமும் சொல்லாதீர்கள்.",
    "te": "ఇది సాధారణ సందేశంలా ఉంది. అయినా మీ OTP లేదా PIN ఎవరికీ చెప్పకండి.",
}

SUMMARY = {
    "scam": {"en": "This looks like a scam", "hinglish": "Ye scam lag raha hai", "hi": "यह धोखा लगता है",
             "kn": "ಇದು ವಂಚನೆಯಂತೆ ಕಾಣುತ್ತದೆ", "ta": "இது மோசடி போல் தெரிகிறது", "te": "ఇది మోసంలా కనిపిస్తోంది"},
    "suspicious": {"en": "Be careful, parts of this message look like a scam",
                   "hinglish": "Dhyaan se, is message ke kuch hisse scam jaise lagte hain",
                   "hi": "सावधान रहें, इस संदेश के कुछ हिस्से धोखे जैसे लगते हैं",
                   "kn": "ಎಚ್ಚರಿಕೆ, ಈ ಸಂದೇಶದ ಕೆಲವು ಭಾಗಗಳು ವಂಚನೆಯಂತೆ ಕಾಣುತ್ತವೆ",
                   "ta": "கவனமாக இருங்கள், இந்த செய்தியின் சில பகுதிகள் மோசடி போல் தெரிகின்றன",
                   "te": "జాగ్రత్త, ఈ సందేశంలోని కొన్ని భాగాలు మోసంలా కనిపిస్తున్నాయి"},
}


def pick(table, lang):
    return table.get(lang) or table["en"]


def build_advice(verdict, scam_type, lang):
    """Returns the fixed (non-AI) part of the answer."""
    out = {
        "verdict_text": pick(VERDICT_TEXT[verdict], lang),
        "type_name": pick(TYPE_NAMES[scam_type], lang) if scam_type else None,
        "steps": [],
        "tip": None,
        "summary": None,
    }
    if verdict == "safe":
        out["summary"] = pick(SAFE_NOTE, lang)
        return out

    summary = pick(SUMMARY[verdict], lang)
    if out["type_name"]:
        summary += f" ({out['type_name']})"
    out["summary"] = summary + ("।" if lang == "hi" else ".")
    out["tip"] = pick(TYPE_TIPS[scam_type], lang) if scam_type else None

    texts = pick(STEPS, lang)
    out["steps"] = [
        {"text": texts[0]},
        {"text": texts[1], "link": CHAKSHU_URL, "link_label": "sancharsaathi.gov.in"},
        {"text": texts[2], "link": "tel:" + HELPLINE, "link_label": "Call 1930",
         "link2": CYBERCRIME_URL, "link2_label": "cybercrime.gov.in"},
    ]
    return out
