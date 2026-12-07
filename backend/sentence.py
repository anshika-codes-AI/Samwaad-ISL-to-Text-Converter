"""Turn recognised sign words (ISL gloss, e.g. "I WATER WANT") into a natural sentence,
in English plus one Indian language of the user's choice.

ISL word order differs from English (often subject-object-verb, question word at the end),
and signs leave out "is/am/the". Providers, picked by SAMWAAD_SENTENCE_PROVIDER:

  auto (default)  Gemini if GEMINI_API_KEY is set, else Claude if ANTHROPIC_API_KEY is set,
                  else the offline rules
  gemini          Google Gemini (free tier: key from aistudio.google.com); SAMWAAD_GEMINI_MODEL
  claude          Anthropic Claude (ANTHROPIC_API_KEY or `ant auth login`); SAMWAAD_CLAUDE_MODEL
  rules           offline grammar rules: English, plus Hindi word by word

If the chosen provider fails (no key, no internet, rate limit), the offline rules answer instead,
so the app never breaks.
"""

import json
import os
import re

GEMINI_MODEL = os.environ.get("SAMWAAD_GEMINI_MODEL", "gemini-3.5-flash-lite")
CLAUDE_MODEL = os.environ.get("SAMWAAD_CLAUDE_MODEL", "claude-opus-5-5")

# code -> (name used in the prompt, speech-synthesis locale)
LANGUAGES = {
    "en": ("English", "en-IN"),
    "hi": ("Hindi", "hi-IN"),
    "bn": ("Bengali", "bn-IN"),
    "mr": ("Marathi", "mr-IN"),
    "te": ("Telugu", "te-IN"),
    "ta": ("Tamil", "ta-IN"),
    "gu": ("Gujarati", "gu-IN"),
    "kn": ("Kannada", "kn-IN"),
    "ml": ("Malayalam", "ml-IN"),
    "pa": ("Punjabi", "pa-IN"),
    "or": ("Odia", "or-IN"),
    "ur": ("Urdu", "ur-IN"),
}

# ---------------------------------------------------------------------------
# Rule-based builder
# ---------------------------------------------------------------------------

SUBJECTS = {
    "I": ("I", "am", "मैं", "हूँ"),
    "YOU": ("you", "are", "आप", "हैं"),
    "HE": ("he", "is", "वह", "है"),
    "SHE": ("she", "is", "वह", "है"),
    "WE": ("we", "are", "हम", "हैं"),
    "THEY": ("they", "are", "वे", "हैं"),
}
POSSESSIVE = {"MY": "my", "YOUR": "your"}
STATES = {"HAPPY", "SAD", "AFRAID", "CONFUSED", "TIRED", "HUNGRY", "THIRSTY", "SICK", "DIZZY", "FINE", "GOOD"}
VERBS = {
    "CALL", "CLOSE", "COME", "EXPLAIN", "GIVE", "GO", "HEAR", "KNOW", "LIVE", "OPEN", "READ",
    "REPEAT", "SIT", "SLEEP", "SPEAK", "STAND", "STOP", "STUDY", "TAKE", "UNDERSTAND", "WAIT",
    "WANT", "WORK", "WRITE", "EAT", "DRINK", "LIKE", "HELP",
}
# Said to someone else when no subject is signed: "DOCTOR CALL" -> "Please call the doctor."
COMMANDS = {"CALL", "CLOSE", "COME", "EXPLAIN", "GIVE", "OPEN", "REPEAT", "SIT", "STAND", "STOP", "WAIT", "HELP", "WRITE", "SPEAK"}
NOUN_STATES = {"PAIN": "in pain", "DANGER": "in danger"}  # "I PAIN" -> "I am in pain"
PEOPLE = {"DOCTOR", "POLICE", "INTERPRETER", "DOOR", "BUS"}  # take "the": "call the doctor", "open the door"
QUESTIONS = {"WHEN", "WHERE", "WHICH", "WHO", "WHY", "HOW"}
PLACES = {"HOME", "SCHOOL", "CLASS", "HOSPITAL"}  # "go home", "go to school"
PHRASES = {
    ("GOOD", "MORNING"): "Good morning",
    ("GOOD", "NIGHT"): "Good night",
    ("THANKYOU",): "Thank you",
    ("HELLO",): "Hello",
    ("BYE",): "Bye",
    ("SORRY",): "Sorry",
    ("PLEASE",): "Please",
    ("YES",): "Yes",
    ("NO",): "No",
}
ENGLISH = {"THANKYOU": "thank you", "INDIAN": "Indian", "AGE": "age"}

HINDI = {
    "AFRAID": "डरा हुआ", "AGE": "उम्र", "BOOK": "किताब", "BUS": "बस", "BYE": "अलविदा", "CALL": "बुलाओ",
    "CLASS": "कक्षा", "CLOSE": "बंद करो", "COME": "आओ", "CONFUSED": "उलझन में", "DANGER": "खतरा",
    "DIZZY": "चक्कर आ रहा", "DOCTOR": "डॉक्टर", "DOOR": "दरवाज़ा", "DOWN": "नीचे", "DRINK": "पीना",
    "EAT": "खाना", "EMERGENCY": "आपातकाल", "EXPLAIN": "समझाओ", "FINE": "ठीक", "GIVE": "दो", "GO": "जाना",
    "GOOD": "अच्छा", "HAPPY": "खुश", "HE": "वह", "HEAR": "सुनना", "HELLO": "नमस्ते", "HELP": "मदद",
    "HERE": "यहाँ", "HOME": "घर", "HOSPITAL": "अस्पताल", "HOW": "कैसे", "HUNGRY": "भूखा", "I": "मैं",
    "INDIAN": "भारतीय", "INTERPRETER": "दुभाषिया", "KNOW": "जानना", "LANGUAGE": "भाषा", "LEFT": "बाएँ",
    "LIKE": "पसंद", "LIVE": "रहना", "MEDICINE": "दवा", "MORNING": "सुबह", "MY": "मेरा", "NAME": "नाम",
    "NIGHT": "रात", "NO": "नहीं", "OPEN": "खोलो", "PAIN": "दर्द", "PLEASE": "कृपया", "POLICE": "पुलिस",
    "QUESTION": "सवाल", "READ": "पढ़ना", "REPEAT": "दोहराओ", "RIGHT": "दाएँ", "SAD": "दुखी",
    "SCHOOL": "स्कूल", "SHE": "वह", "SICK": "बीमार", "SIGN": "संकेत", "SIT": "बैठो", "SLEEP": "सोना",
    "SORRY": "माफ़ कीजिए", "SPEAK": "बोलना", "STAND": "खड़े हो", "STOP": "रुको", "STRAIGHT": "सीधा",
    "STUDY": "पढ़ाई", "TAKE": "लो", "THANKYOU": "धन्यवाद", "THERE": "वहाँ", "THEY": "वे",
    "THIRSTY": "प्यासा", "TIRED": "थका हुआ", "UNDERSTAND": "समझना", "UP": "ऊपर", "WAIT": "रुको",
    "WANT": "चाहिए", "WATER": "पानी", "WE": "हम", "WHEN": "कब", "WHERE": "कहाँ", "WHICH": "कौन सा",
    "WHO": "कौन", "WHY": "क्यों", "WORK": "काम", "WRITE": "लिखना", "YES": "हाँ", "YOU": "आप",
    "YOUR": "आपका",
}


def _cap(s):
    return s[:1].upper() + s[1:] if s else s


def _en(word):
    return ENGLISH.get(word, word.lower())


def _rules_english(words):
    words = [w for i, w in enumerate(words) if i == 0 or w != words[i - 1]]  # drop accidental repeats
    out = []

    # Leading greetings / fixed phrases become their own short sentences
    while words:
        for key, text in sorted(PHRASES.items(), key=lambda kv: -len(kv[0])):
            if tuple(words[: len(key)]) == key and (key != ("PLEASE",) or len(words) == 1):
                out.append(text + ("!" if key == ("HELLO",) else "."))
                words = words[len(key):]
                break
        else:
            break
    if not words:
        return " ".join(out)

    question = next((w for w in words if w in QUESTIONS), None)
    rest = [w for w in words if w != question]
    please = "PLEASE" in rest
    rest = [w for w in rest if w != "PLEASE"]

    subject = next((w for w in rest if w in SUBJECTS), None)
    owner = next((w for w in rest if w in POSSESSIVE), None)
    state = next((w for w in rest if w in STATES), None)
    if state is None and subject:
        state = next((w for w in rest if w in NOUN_STATES), None)
    verbs = [w for w in rest if w in VERBS]
    others = [w for w in rest if w not in (subject, owner, state) and w not in VERBS and w not in SUBJECTS]

    if owner and "NAME" in others:  # MY NAME ... -> "My name is ..."
        others.remove("NAME")
        tail = " ".join(_en(w) for w in others)
        if question:
            s = f"what is {POSSESSIVE[owner]} name?"
        else:
            s = f"{POSSESSIVE[owner]} name is {tail}." if tail else f"{POSSESSIVE[owner]} name."
        out.append(_cap(s))
        return " ".join(out)

    if "INDIAN" in others:  # adjective goes first: "Indian sign language"
        others.remove("INDIAN")
        others.insert(0, "INDIAN")
    noun = " ".join(_en(w) for w in others)
    if noun and owner:
        noun = f"{POSSESSIVE[owner]} {noun}"
    elif noun and others[-1] in PEOPLE:
        noun = f"the {noun}"
    extra = ""
    subj, be = (SUBJECTS[subject][0], SUBJECTS[subject][1]) if subject else (None, None)

    if question:
        q = question.lower()
        if q == "how" and state is None and not verbs:
            s = f"how are {subj or 'you'}"
        elif verbs:
            do = "does" if subj in ("he", "she") else "do"
            s = f"{q} {do} {subj or 'you'} {' '.join(_en(v) for v in verbs)} {noun}"
        elif state:
            s = f"{q} {be or 'are'} {subj or 'you'} {_en(state)}"
        elif noun:
            s = f"{q} is the {noun}" if not owner else f"{q} is {noun}"
        else:
            s = q
        s = (s + " " + extra).strip() + "?"
    elif verbs and state:  # "I DIZZY HELP" -> "I am dizzy. Please help me."
        subj = subj or "I"
        s = f"{subj} {be or 'am'} {NOUN_STATES.get(state) or _en(state)}. " + (
            "please help me" if "HELP" in verbs else f"I {' '.join(_en(v) for v in verbs)} {noun}") + "."
    elif verbs and not subject and verbs[0] in COMMANDS:
        v = verbs[0]
        if v == "HELP":
            s = "please help me." if not noun else f"please help, {noun}."
            please = False
        else:
            s = f"please {_en(v)} {noun}".strip() + "."
            please = False
    elif verbs:
        v = verbs[0]
        subj = subj or "I"
        if v == "GO" and noun.split()[-1:] and noun.split()[-1].upper() in PLACES:
            target = "home" if noun == "home" else f"to the {noun}" if noun == "hospital" else f"to {noun}"
            s = f"{subj} want to go {target}" if "WANT" in verbs else f"{subj} {'goes' if subj in ('he', 'she') else 'go'} {target}"
        elif v == "WANT" and len(verbs) > 1:
            s = f"{subj} {'wants' if subj in ('he', 'she') else 'want'} to {_en(verbs[1])} {noun}"
        else:
            verb = _en(v)
            if subj in ("he", "she"):
                verb = verb[:-1] + "ies" if verb.endswith("y") and verb[-2:-1] not in "aeiou" else verb + "s"
            s = f"{subj} {verb} {noun}"
        s = (s + " " + extra).strip() + "."
    elif state:
        subj = subj or "I"
        be = be or "am"
        s = f"{subj} {be} {NOUN_STATES.get(state) or _en(state)}".strip() + "."
    elif subject or noun:
        s = " ".join(x for x in (subj, noun, extra) if x) + "."
        if not subject and len(others) == 1:
            s = _en(others[0]) + "!"  # single alert word: "Doctor!", "Danger!"
    else:
        s = " ".join(_en(w) for w in rest) + "."

    s = " ".join(s.split())
    out.append(_cap(s) + (" Please." if please else ""))
    text = " ".join(out).replace(" i ", " I ")
    return re.sub(r"([.!?] )([a-z])", lambda m: m.group(1) + m.group(2).upper(), text)


HINDI_PHRASES = {
    ("GOOD", "MORNING"): "सुप्रभात", ("GOOD", "NIGHT"): "शुभ रात्रि", ("THANKYOU",): "धन्यवाद",
    ("HELLO",): "नमस्ते", ("BYE",): "अलविदा", ("SORRY",): "माफ़ कीजिए", ("PLEASE",): "कृपया",
    ("YES",): "हाँ", ("NO",): "नहीं",
}
# Dative subject for "want"/"like": मुझे पानी चाहिए, आपको किताब पसंद है
HINDI_DATIVE = {"I": "मुझे", "YOU": "आपको", "HE": "उसे", "SHE": "उसे", "WE": "हमें", "THEY": "उन्हें"}
# Present-tense ending after the verb stem: मैं पढ़ता हूँ, आप पढ़ते हैं, वह पढ़ती है
HINDI_PRESENT = {"I": "ता हूँ", "YOU": "ते हैं", "HE": "ता है", "SHE": "ती है", "WE": "ते हैं", "THEY": "ते हैं"}
# Polite commands, said to someone else: कृपया डॉक्टर को बुलाओ
HINDI_COMMAND = {"HELP": "मदद करो", "WRITE": "लिखो", "SPEAK": "बोलो"}
HINDI_NOUN_STATES = {"PAIN": "{dat} दर्द है", "DANGER": "{sj} खतरे में {cop}", "DIZZY": "{dat} चक्कर आ रहा है"}
# Verb forms used in sentences where the gloss word reads as a noun (STUDY = पढ़ाई)
HINDI_VERB = {"STUDY": "पढ़ना", "EAT": "खाना खाना", "DRINK": "पीना", "WORK": "काम करना", "HELP": "मदद करना"}
HINDI_PERSONS = {"DOCTOR", "POLICE", "INTERPRETER"}  # take को as objects: डॉक्टर को बुलाओ


def _hi(word):
    return HINDI.get(word, word.lower())


def _rules_hindi(words):
    # ISL gloss is close to Hindi order (subject-object-verb), but Hindi still needs its own
    # grammar: मुझे पानी चाहिए, आप कैसे हैं, कृपया डॉक्टर को बुलाओ.
    seen, uniq = set(), []
    for w in words:  # drop repeats ("I HUNGRY I HUNGRY")
        if w not in seen:
            seen.add(w)
            uniq.append(w)
    words = uniq

    out = []
    while words:  # leading greetings become their own short sentences
        for key, text in sorted(HINDI_PHRASES.items(), key=lambda kv: -len(kv[0])):
            if tuple(words[: len(key)]) == key and (key != ("PLEASE",) or len(words) == 1):
                out.append(text + ("!" if key == ("HELLO",) else "।"))
                words = words[len(key):]
                break
        else:
            break
    if not words:
        return " ".join(out)

    question = next((w for w in words if w in QUESTIONS), None)
    rest = [w for w in words if w != question]
    please = "PLEASE" in rest
    rest = [w for w in rest if w != "PLEASE"]
    subject = next((w for w in rest if w in SUBJECTS), None)
    state = next((w for w in rest if w in STATES or (subject and w in HINDI_NOUN_STATES)), None)
    verbs = [w for w in rest if w in VERBS]
    nouns = [w for w in rest if w != state and w not in VERBS and w not in SUBJECTS]
    if "INDIAN" in nouns:  # adjective first: भारतीय सांकेतिक भाषा
        nouns.remove("INDIAN")
        nouns.insert(0, "INDIAN")
    noun = " ".join(_hi(w) for w in nouns)

    who = subject or ("YOU" if question else "I")
    sj, cop = SUBJECTS[who][2], SUBJECTS[who][3]
    dat = HINDI_DATIVE[who]
    q = _hi(question) if question else ""

    def state_text():
        if state in HINDI_NOUN_STATES:
            return HINDI_NOUN_STATES[state].format(sj=sj, cop=cop, dat=dat)
        return f"{sj} {q} {_hi(state)} {cop}"

    if verbs and not subject and not question and verbs[0] in COMMANDS:
        v = verbs[0]
        if v == "HELP" and not noun:
            s = "मेरी मदद करो"
        else:
            obj = noun + (" को" if nouns and nouns[-1] in HINDI_PERSONS else "")
            s = f"{obj} {HINDI_COMMAND.get(v, _hi(v))}"
        s = "कृपया " + s
        please = False
    elif state and not verbs:
        s = state_text()
    elif state:  # "I DIZZY HELP" -> मुझे चक्कर आ रहा है। कृपया मेरी मदद करो
        s = state_text() + "। " + ("कृपया मेरी मदद करो" if "HELP" in verbs else noun)
    elif verbs and verbs[0] in ("WANT", "LIKE"):
        more = [v for v in verbs[1:] if v not in ("WANT", "LIKE")]
        if verbs[0] == "WANT":
            tail = f"{HINDI_VERB.get(more[0], _hi(more[0]))} है" if more else "चाहिए"  # मुझे घर जाना है / मुझे पानी चाहिए
        else:
            tail = f"{_hi(more[0])} पसंद है" if more else "पसंद है"
        s = f"{dat} {q} {noun} {tail}"
    elif verbs:
        *head, v = HINDI_VERB.get(verbs[0], _hi(verbs[0])).split()  # "काम करना" -> काम + करता है
        verb = " ".join(head + [v[:-2] + HINDI_PRESENT[who] if v.endswith("ना") else v])
        s = f"{sj} {q} {noun} {verb}"
    elif question:
        if question == "HOW" and not noun:
            s = f"{sj} कैसे {cop}"
        else:
            s = f"{noun} {q} है" if noun else q  # अस्पताल कहाँ है?
    elif subject:
        s = f"{sj} {noun}"
    else:
        s = noun

    s = " ".join(s.split())
    if please:
        s = "कृपया " + s
    if s.endswith("।"):
        s = s[:-1]
    out.append(s + ("?" if question else "!" if len(nouns) == 1 and not subject and not verbs and not state else "।"))
    return " ".join(out)


def rules_sentence(words, lang="hi"):
    result = {"english": _rules_english(words), "translation": "", "language": lang,
              "alternatives": [], "source": "rules"}
    if lang == "hi":
        result["translation"] = _rules_hindi(words)
    elif lang != "en":
        result["note"] = "Offline mode translates to Hindi only"
    return result


# ---------------------------------------------------------------------------
# AI providers (same prompt and output format for both)
# ---------------------------------------------------------------------------

SYSTEM = """You turn Indian Sign Language (ISL) glosses into natural sentences.

The input is a sequence of signed words recognised by a camera model, in signing order. ISL grammar
differs from English: it often puts the verb last and question words at the end, and leaves out
articles, "is/am/are", tense markers and prepositions. Recognition can also add an accidental
repeated word.

Write what the signer most likely meant:
- english: one short, natural English sentence (or two if the signs clearly form two, e.g. a greeting
  followed by a request). Keep the signer's meaning; do not add facts, names or details that were
  not signed. Use the first person when no subject was signed and the meaning is a need or feeling.
- translation: the same meaning in natural, everyday speech in the requested language, in its usual
  script. An empty string if the requested language is English.
- alternatives: up to two other plausible English readings, only if the glosses are genuinely
  ambiguous; otherwise an empty list."""

SCHEMA = {
    "type": "object",
    "properties": {
        "english": {"type": "string"},
        "translation": {"type": "string"},
        "alternatives": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["english", "translation", "alternatives"],
    "additionalProperties": False,
}


def _prompt(words, lang):
    return f"Glosses: {' '.join(words)}\nRequested language: {LANGUAGES[lang][0]}"


def _clean(data, lang, source):
    return {
        "english": data["english"].strip(),
        "translation": "" if lang == "en" else data["translation"].strip(),
        "language": lang,
        "alternatives": [a.strip() for a in data.get("alternatives", [])[:2] if a.strip()],
        "source": source,
    }


_clients = {}


def gemini_sentence(words, lang):
    from google import genai
    from google.genai import types

    if "gemini" not in _clients:
        # Reads GEMINI_API_KEY (or GOOGLE_API_KEY) from the environment
        _clients["gemini"] = genai.Client(http_options=types.HttpOptions(timeout=30_000))
    response = _clients["gemini"].models.generate_content(
        model=GEMINI_MODEL,
        contents=_prompt(words, lang),
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM,
            response_mime_type="application/json",
            response_json_schema=SCHEMA,
            temperature=0.2,
        ),
    )
    return _clean(json.loads(response.text), lang, "gemini")


def claude_sentence(words, lang):
    if "claude" not in _clients:
        import anthropic

        _clients["claude"] = anthropic.Anthropic(timeout=30.0, max_retries=1)
    response = _clients["claude"].messages.create(
        model=CLAUDE_MODEL,
        max_tokens=2000,
        system=SYSTEM,
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
        messages=[{"role": "user", "content": _prompt(words, lang)}],
    )
    if response.stop_reason != "end_turn":
        raise RuntimeError(f"Claude stopped early: {response.stop_reason}")
    text = next(b.text for b in response.content if b.type == "text")
    return _clean(json.loads(text), lang, "claude")


def provider():
    choice = os.environ.get("SAMWAAD_SENTENCE_PROVIDER", "auto").lower()
    if choice != "auto":
        return choice
    if os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"):
        return "gemini"
    if os.environ.get("ANTHROPIC_API_KEY"):
        return "claude"
    return "rules"


def make_sentence(words, lang="hi"):
    """The configured AI provider; the offline rules if there is none or it fails."""
    if lang not in LANGUAGES:
        lang = "hi"
    name = provider()
    build = {"gemini": gemini_sentence, "claude": claude_sentence}.get(name)
    if build is None:
        result = rules_sentence(words, lang)
        result.setdefault("note", "No AI key set; built offline with grammar rules")
        return result
    try:
        return build(words, lang)
    except Exception as e:  # no key, no internet, rate limit, ...
        result = rules_sentence(words, lang)
        msg = str(e).lower()
        reason = "no API key set" if "api key" in msg or "authentication" in msg else type(e).__name__
        result["note"] = f"{name.title()} unavailable ({reason}); built offline with grammar rules"
        return result
