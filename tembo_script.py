"""Zawi & Tawi Safari Adventures - Episode 2: "Meet Tembo!"
Each entry is a beat. ("line", who, caption, spoken_text) or (beat_name, seconds).
`spoken_text` uses phonetic spellings so the Swahili words are pronounced right.
"""
VOICES = {
    "Z": ("af_heart", 1.30, 0.98),   # Zawi (girl)
    "T": ("af_sarah", 1.20, 1.00),   # Tawi (boy)
    "E": ("af_bella", 1.02, 0.94),   # Tembo the baby elephant - warm, giggly, a bit slower
}

BEATS = [
    ("title", 2.8),
    ("line", "Z", "Jambo, friends! Phew... it's SO hot today!", "Jahmbo, friends! Phew... it's so hot today!"),
    ("line", "T", "I'm thirsty! Let's find some maji. That means WATER!", "I'm thirsty! Let's find some mahjee. That means water!"),
    ("line", "Z", "Twende! Let's go!", "Twenday! Let's go!"),
    ("walk", 4.2),
    ("line", "T", "Look! A watering hole!", "Look! A watering hole!"),
    ("rumble", 1.6),
    ("line", "Z", "Who's making that big BOOM, BOOM?", "Who's making that big boom, boom?"),
    ("tembo_enter", 2.4),
    ("line", "E", "Jambo! I'm Tembo, the baby elephant!", "Jahmbo! I'm Tembo, the baby elephant!"),
    ("line", "T", "Tembo means ELEPHANT in Swahili!", "Tembo means elephant, in Swahili!"),
    ("line", "E", "Watch my trunk! Slurrrp...", "Watch my trunk! Slurrrp..."),
    ("drink", 1.4),
    ("line", "E", "...and SPLASH!", "and SPLASH!"),
    ("splash", 1.6),
    ("line", "Z", "Hee hee! Tembo, we're all wet!", "Hee hee hee! Tembo, we're all wet!"),
    ("line", "E", "Now we're nice and cool! Elephants love water and mud baths!", "Now we're nice and cool! Elephants love water, and mud baths!"),
    ("fact", 3.4),
    ("line", "T", "Tembo, will you be our rafiki?", "Tembo, will you be our rah-fee-kee?"),
    ("line", "Z", "Rafiki means FRIEND!", "Rah-fee-kee means friend!"),
    ("line", "E", "Yes! Rafiki forever!", "Yes! Rah-fee-kee forever!"),
    ("line", "ZT", "Kwaheri, Tembo!", "Kwah-heh-ree, Tembo!"),
    ("end", 4.5),
]
WORDS = [("MAJI", "Water"), ("TWENDE", "Let's go"), ("TEMBO", "Elephant"), ("RAFIKI", "Friend"), ("KWAHERI", "Goodbye")]
FACT = "An elephant's trunk has about 40,000 muscles!"
