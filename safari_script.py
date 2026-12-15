"""Zawi & Tawi Safari Adventures - Episode 1: "Meet Twiga!"
Each entry is a beat. ("line", who, caption, spoken_text) or (beat_name, seconds).
`spoken_text` uses phonetic spellings so the Swahili words are pronounced right.
"""
VOICES = {
    # who: (kokoro voice, pitch factor, speed)
    "Z": ("af_heart", 1.30, 0.98),   # Zawi (girl) - soft, sweet, curious
    "T": ("af_sarah", 1.20, 1.00),   # Tawi (boy) - soft, warm, playful (same gentle voice family as Twiga)
    "G": ("af_sarah", 0.94, 0.92),   # Twiga the giraffe - gentle, kind
}

BEATS = [
    ("title", 2.8),
    ("line", "T", "Jambo, friends! That means HELLO in Swahili!", "Jahmbo, friends! That means hello, in Swahili!"),
    ("line", "Z", "Today we're going on a safari adventure!", "Today, we're going on a safari adventure!"),
    ("line", "T", "Twende! Let's go!", "Twenday! Let's go!"),
    ("walk", 3.6),
    ("line", "Z", "Ooh, look! Those spots are moving!", "Ooh, look! Those spots are moving!"),
    ("giraffe_enter", 2.2),
    ("line", "T", "Whoa! You're SO tall!", "Whoa! You're so tall!"),
    ("giraffe_lower", 1.4),
    ("line", "G", "Jambo, little ones! I'm Twiga!", "Jahmbo, little ones! I'm Tweega!"),
    ("line", "Z", "Twiga means GIRAFFE in Swahili!", "Tweega means giraffe, in Swahili!"),
    ("tongue", 1.2),
    ("line", "T", "Ewww! Your tongue is BLUE!", "Eww! Your tongue is blue!"),
    ("line", "G", "Hee hee! My long tongue grabs leaves from thorny acacia trees!", "Hee hee! My long tongue grabs leaves, from thorny acacia trees!"),
    ("fact", 3.4),
    ("nibble", 1.8),
    ("line", "T", "Hey! Those are MY leaves!", "Hey! Those are my leaves!"),
    ("line", "Z", "Ha ha! Silly Twiga!", "Ha ha ha! Silly Tweega!"),
    ("line", "ZT", "Asante, Twiga!", "Ahsahntay, Tweega!"),
    ("line", "Z", "Asante means THANK YOU!", "Ahsahntay means thank you!"),
    ("line", "G", "Kwaheri, friends! That means goodbye!", "Kwah-heh-ree, friends! That means goodbye!"),
    ("end", 4.5),
]
