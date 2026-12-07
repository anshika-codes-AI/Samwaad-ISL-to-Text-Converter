// Every word the current model recognises (matches label_map.json), grouped by topic.
// Signs with a reference video in public/dictionary/ list it under `video`.

const VIDEOS = {
  HELLO: "/dictionary/hello.mp4",
  PLEASE: "/dictionary/please.mp4",
  YES: "/dictionary/yes.mp4",
  NO: "/dictionary/no.mp4",
  WATER: "/dictionary/water.mp4"
};

const GROUPS = {
  Greetings: ["HELLO", "BYE", "GOOD", "MORNING", "NIGHT", "THANKYOU", "SORRY", "PLEASE", "FINE"],
  People: ["I", "YOU", "YOUR", "MY", "HE", "SHE", "WE", "THEY", "NAME", "AGE", "DOCTOR", "POLICE", "INTERPRETER"],
  Questions: ["WHEN", "WHERE", "WHICH", "WHO", "WHY", "HOW", "QUESTION"],
  Feelings: ["HAPPY", "SAD", "AFRAID", "CONFUSED", "TIRED", "HUNGRY", "THIRSTY", "LIKE"],
  Health: ["SICK", "PAIN", "DIZZY", "MEDICINE", "HOSPITAL", "HELP", "EMERGENCY", "DANGER"],
  "Food & Drink": ["EAT", "DRINK", "WATER"],
  Actions: [
    "CALL", "CLOSE", "COME", "EXPLAIN", "GIVE", "GO", "HEAR", "KNOW", "LIVE", "OPEN",
    "READ", "REPEAT", "SIT", "SLEEP", "SPEAK", "STAND", "STOP", "STUDY", "TAKE",
    "UNDERSTAND", "WAIT", "WANT", "WORK", "WRITE", "SIGN"
  ],
  Places: ["HOME", "SCHOOL", "CLASS", "BUS", "DOOR", "BOOK"],
  Everyday: [
    "YES", "NO", "HERE", "THERE", "UP", "DOWN", "LEFT", "RIGHT", "STRAIGHT",
    "LANGUAGE", "INDIAN"
  ]
};

const DISPLAY = { THANKYOU: "Thank you" };

export function displayWord(word) {
  if (DISPLAY[word]) return DISPLAY[word];
  return word.charAt(0) + word.slice(1).toLowerCase();
}

export const dictionarySigns = Object.entries(GROUPS)
  .flatMap(([category, words]) =>
    words.map((word) => ({
      word,
      label: displayWord(word),
      category,
      video: VIDEOS[word] || null
    }))
  )
  .sort((a, b) => a.label.localeCompare(b.label));

export const categories = ["All", ...Object.keys(GROUPS)];

export const VOCABULARY_SIZE = dictionarySigns.length;
