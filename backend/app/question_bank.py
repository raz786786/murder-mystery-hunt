"""
Built-in General Knowledge Trivia & Famous Personalities Bank for Admin HQ.
All portrait URLs use verified direct Wikimedia Commons assets.
Admins can pick directly from this bank or add new entries during the event.
"""
import random
from typing import Any

DEFAULT_TRIVIA_BANK: list[dict[str, Any]] = [
    {
        "id": "tb1",
        "category": "Science",
        "question": "Which planet in our solar system is known as the 'Red Planet'?",
        "options": ["Venus", "Mars", "Jupiter", "Saturn"],
        "correct_index": 1,
    },
    {
        "id": "tb2",
        "category": "Technology",
        "question": "What does 'HTTP' stand for on the internet?",
        "options": [
            "High Tech Transfer Protocol",
            "Hyperlink Text Tracking Program",
            "HyperText Transfer Protocol",
            "Host Terminal Transport Path",
        ],
        "correct_index": 2,
    },
    {
        "id": "tb3",
        "category": "Geography",
        "question": "In which city is the Eiffel Tower located?",
        "options": ["Paris", "London", "Rome", "Berlin"],
        "correct_index": 0,
    },
    {
        "id": "tb4",
        "category": "Geography",
        "question": "Which country is home to the Great Wall?",
        "options": ["Japan", "China", "Thailand", "South Korea"],
        "correct_index": 1,
    },
    {
        "id": "tb5",
        "category": "Geography",
        "question": "How many continents are there on Earth?",
        "options": ["5", "6", "7", "8"],
        "correct_index": 2,
    },
    {
        "id": "tb6",
        "category": "Science",
        "question": "Which gas do plants absorb from the atmosphere during photosynthesis?",
        "options": ["Carbon Dioxide", "Oxygen", "Nitrogen", "Helium"],
        "correct_index": 0,
    },
    {
        "id": "tb7",
        "category": "Technology",
        "question": "Which company created the Android mobile operating system?",
        "options": ["Apple", "Microsoft", "Google", "IBM"],
        "correct_index": 2,
    },
    {
        "id": "tb8",
        "category": "Science",
        "question": "What is the chemical formula for water?",
        "options": ["CO2", "H2O", "O2", "NaCl"],
        "correct_index": 1,
    },
    {
        "id": "tb9",
        "category": "Sports",
        "question": "How many players are on a standard football (soccer) team on the field?",
        "options": ["9", "10", "11", "12"],
        "correct_index": 2,
    },
    {
        "id": "tb10",
        "category": "Geography",
        "question": "Which is the largest ocean on Earth?",
        "options": ["Atlantic Ocean", "Indian Ocean", "Arctic Ocean", "Pacific Ocean"],
        "correct_index": 3,
    },
    {
        "id": "tb11",
        "category": "Technology",
        "question": "What does 'CPU' stand for in a computer?",
        "options": [
            "Central Processing Unit",
            "Computer Personal Utility",
            "Core Program Interface",
            "Central Power Unit",
        ],
        "correct_index": 0,
    },
    {
        "id": "tb12",
        "category": "Science",
        "question": "Which organ pumps blood throughout the human body?",
        "options": ["Lungs", "Brain", "Heart", "Liver"],
        "correct_index": 2,
    },
    {
        "id": "tb13",
        "category": "Culture",
        "question": "Which country is famous for inventing sushi?",
        "options": ["China", "Japan", "Korea", "Vietnam"],
        "correct_index": 1,
    },
    {
        "id": "tb14",
        "category": "Geography",
        "question": "What is the capital city of Japan?",
        "options": ["Kyoto", "Osaka", "Seoul", "Tokyo"],
        "correct_index": 3,
    },
    {
        "id": "tb15",
        "category": "Science",
        "question": "What force keeps planets in orbit around the Sun?",
        "options": ["Magnetism", "Gravity", "Friction", "Electricity"],
        "correct_index": 1,
    },
    {
        "id": "tb16",
        "category": "Sports",
        "question": "In cricket, how many runs is a ball hit over the boundary without bouncing worth?",
        "options": ["4", "5", "6", "8"],
        "correct_index": 2,
    },
    {
        "id": "tb17",
        "category": "Technology",
        "question": "Which programming language is primarily used to style web pages?",
        "options": ["CSS", "Python", "SQL", "C++"],
        "correct_index": 0,
    },
    {
        "id": "tb18",
        "category": "History",
        "question": "In which year did humans first land on the Moon?",
        "options": ["1959", "1969", "1979", "1989"],
        "correct_index": 1,
    },
    {
        "id": "tb19",
        "category": "Engineering",
        "question": "What is the SI unit of electrical resistance?",
        "options": ["Volt", "Ampere", "Ohm", "Watt"],
        "correct_index": 2,
    },
    {
        "id": "tb20",
        "category": "Engineering",
        "question": "Which two digits are used in the binary number system?",
        "options": ["0 and 1", "1 and 2", "0 and 9", "A and B"],
        "correct_index": 0,
    },
    {
        "id": "tb21",
        "category": "Engineering",
        "question": "What does 'RAM' stand for in computing?",
        "options": [
            "Read Access Memory",
            "Random Access Memory",
            "Rapid Action Module",
            "Remote Array Machine",
        ],
        "correct_index": 1,
    },
    {
        "id": "tb22",
        "category": "Engineering",
        "question": "What does 'HTML' stand for?",
        "options": [
            "HyperText Markup Language",
            "High Tech Machine Logic",
            "Hyperlink Text Module List",
            "Home Tool Markup Layer",
        ],
        "correct_index": 0,
    },
    {
        "id": "tb23",
        "category": "Engineering",
        "question": "According to Ohm's Law, Voltage (V) equals Current (I) multiplied by what?",
        "options": ["Power (P)", "Resistance (R)", "Capacitance (C)", "Frequency (f)"],
        "correct_index": 1,
    },
    {
        "id": "tb24",
        "category": "Science",
        "question": "At standard atmospheric pressure, at what temperature does water boil?",
        "options": ["50°C", "90°C", "100°C", "120°C"],
        "correct_index": 2,
    },
    {
        "id": "tb25",
        "category": "Engineering",
        "question": "How many bits are in 1 byte?",
        "options": ["4", "8", "16", "32"],
        "correct_index": 1,
    },
    {
        "id": "tb26",
        "category": "Engineering",
        "question": "What does 'USB' stand for?",
        "options": [
            "Universal Serial Bus",
            "Unified System Bridge",
            "User Storage Block",
            "Ultra Speed Band",
        ],
        "correct_index": 0,
    },
]

DEFAULT_PERSONALITIES_BANK: list[dict[str, Any]] = [
    {
        "id": "fp1",
        "name": "Albert Einstein",
        "category": "Scientist",
        "image_url": "https://upload.wikimedia.org/wikipedia/commons/d/d3/Albert_Einstein_Head.jpg",
    },
    {
        "id": "fp2",
        "name": "Nikola Tesla",
        "category": "Scientist",
        "image_url": "https://upload.wikimedia.org/wikipedia/commons/7/79/Tesla_circa_1890.jpeg",
    },
    {
        "id": "fp3",
        "name": "Marie Curie",
        "category": "Scientist",
        "image_url": "https://upload.wikimedia.org/wikipedia/commons/c/c8/Marie_Curie_c._1920s.jpg",
    },
    {
        "id": "fp4",
        "name": "Isaac Newton",
        "category": "Scientist",
        "image_url": "https://upload.wikimedia.org/wikipedia/commons/3/3b/Portrait_of_Sir_Isaac_Newton%2C_1689.jpg",
    },
    {
        "id": "fp5",
        "name": "Charlie Chaplin",
        "category": "Cinema",
        "image_url": "https://upload.wikimedia.org/wikipedia/commons/0/00/Charlie_Chaplin.jpg",
    },
    {
        "id": "fp6",
        "name": "Wolfgang Mozart",
        "category": "Music",
        "image_url": "https://upload.wikimedia.org/wikipedia/commons/1/1e/Wolfgang-amadeus-mozart_1.jpg",
    },
    {
        "id": "fp7",
        "name": "William Shakespeare",
        "category": "Literature",
        "image_url": "https://upload.wikimedia.org/wikipedia/commons/a/a2/Shakespeare.jpg",
    },
    {
        "id": "fp8",
        "name": "Leonardo da Vinci",
        "category": "Art & Science",
        "image_url": "https://upload.wikimedia.org/wikipedia/commons/c/cb/Francesco_Melzi_-_Portrait_of_Leonardo.png",
    },
    {
        "id": "fp9",
        "name": "Abraham Lincoln",
        "category": "History",
        "image_url": "https://upload.wikimedia.org/wikipedia/commons/a/ab/Abraham_Lincoln_O-77_matte_collodion_print.jpg",
    },
    {
        "id": "fp10",
        "name": "Alan Turing",
        "category": "Computer Science",
        "image_url": "https://upload.wikimedia.org/wikipedia/commons/a/a1/Alan_Turing_Aged_16.jpg",
    },
    {
        "id": "fp11",
        "name": "Ada Lovelace",
        "category": "Computer Science",
        "image_url": "https://upload.wikimedia.org/wikipedia/commons/a/a4/Ada_Lovelace_portrait.jpg",
    },
    {
        "id": "fp12",
        "name": "Ludwig van Beethoven",
        "category": "Music",
        "image_url": "https://upload.wikimedia.org/wikipedia/commons/6/6f/Beethoven.jpg",
    },
]


def _make_text_gate_q(rng: random.Random, item: dict[str, Any], idx: int) -> dict[str, Any]:
    return {
        "id": f"gq_{idx}_{item['id']}",
        "kind": "text",
        "question": item["question"],
        "image_url": None,
        "options": list(item["options"]),
        "correct_index": int(item["correct_index"]),
    }


def _make_photo_gate_q(rng: random.Random, person: dict[str, Any], idx: int) -> dict[str, Any]:
    others = [p["name"] for p in DEFAULT_PERSONALITIES_BANK if p["id"] != person["id"]]
    distractors = rng.sample(others, 3)
    options = distractors + [person["name"]]
    rng.shuffle(options)
    return {
        "id": f"gq_{idx}_{person['id']}",
        "kind": "photo",
        "question": "Identify this famous personality:",
        "image_url": person["image_url"],
        "options": options,
        "correct_index": options.index(person["name"]),
    }


def generate_gate_questions(clue_id: str, team_id: str, attempt_seed: int = 0) -> list[dict[str, Any]]:
    """
    Generate 2 easy engineering GK / famous personality questions for a clue gate.
    Mixes: 2 text, 1 text + 1 photo, or 2 photo questions.
    """
    rng = random.Random(f"{team_id}:{clue_id}:{attempt_seed}")
    mix_mode = rng.choice(["text_text", "text_photo", "photo_photo"])

    easy_pool = [
        q for q in DEFAULT_TRIVIA_BANK if q["category"] in ("Engineering", "Science", "Technology", "Geography")
    ]
    if mix_mode == "text_text":
        picks = rng.sample(easy_pool, 2)
        return [_make_text_gate_q(rng, picks[0], 1), _make_text_gate_q(rng, picks[1], 2)]
    if mix_mode == "photo_photo":
        picks = rng.sample(DEFAULT_PERSONALITIES_BANK, 2)
        return [_make_photo_gate_q(rng, picks[0], 1), _make_photo_gate_q(rng, picks[1], 2)]

    # text_photo mix (random order)
    t_pick = rng.choice(easy_pool)
    p_pick = rng.choice(DEFAULT_PERSONALITIES_BANK)
    pair = [_make_text_gate_q(rng, t_pick, 1), _make_photo_gate_q(rng, p_pick, 2)]
    rng.shuffle(pair)
    return pair
