from flask_cors import CORS
from flask import Flask, request, jsonify
import difflib
import json
SYNONYMS = {
    "sls": "sodium lauryl sulfate",
    "sodium lauryl sulphate": "sodium lauryl sulfate",
    "sles": "sodium laureth sulfate",
    "parfum": "fragrance",
    "perfume": "fragrance"
}


app = Flask(__name__)
CORS(app)

# Load ingredient database
with open("ingredients.json", "r") as file:
    INGREDIENT_DB = json.load(file)

@app.route("/")
def home():
    return "Ingredient Checker API is running"

ALL_INGREDIENTS = set()
for condition in INGREDIENT_DB.values():
    ALL_INGREDIENTS.update(condition["good"].keys())
    ALL_INGREDIENTS.update(condition["bad"].keys())

INGREDIENT_TOKENS = {
    ing: set(ing.split())
    for ing in ALL_INGREDIENTS
}


def normalize_ingredient(user_ing, ingredient_tokens):
    user_tokens = user_ing.split()

    best_match = user_ing
    best_score = 0

    for ing, tokens in ingredient_tokens.items():
        score = 0

        for ut in user_tokens:
            similarities = [
                difflib.SequenceMatcher(None, ut, t).ratio()
                for t in tokens
            ]
            score += max(similarities, default=0)

        score = score / max(len(tokens), 1)

        if score > best_score:
            best_score = score
            best_match = ing

    
    return best_match if best_score >= 0.5 else user_ing


def analyze_product(condition, ingredient_list):
    condition = condition.lower()
    raw_ingredients = [i.strip().lower() for i in ingredient_list.split(",")]

    ingredients = set()
    for ing in raw_ingredients:
        ing = SYNONYMS.get(ing, ing)  # synonym normalization
        ing = normalize_ingredient(ing, INGREDIENT_TOKENS)  # token-based correction
        ingredients.add(ing)


    good_info = INGREDIENT_DB[condition]["good"]
    bad_info = INGREDIENT_DB[condition]["bad"]

    score = 0
    good_found = {}
    bad_found = {}

    matched_good = set()
    matched_bad = set()

    for ingredient in ingredients:

        for g, reason in good_info.items():
            if g in ingredient and g not in matched_good:
                score += 2
                good_found[g] = reason
                matched_good.add(g)

        for b, reason in bad_info.items():
            if b in ingredient and b not in matched_bad:
                score -= 2
                bad_found[b] = reason
                matched_bad.add(b)


    if score >= 2:
        verdict = "Suitable"
    elif score >= 0:
        verdict = "Partially Suitable"
    else:
        verdict = "Not Recommended"

    return {
        "score": score,
        "verdict": verdict,
        "good_ingredients_found": good_found,
        "bad_ingredients_found": bad_found

    }

# ✅ THIS IS THE MISSING PART
@app.route("/analyze", methods=["POST"])
def analyze():
    data = request.get_json()

    condition = data.get("condition")
    ingredients = data.get("ingredients")

    result = analyze_product(condition, ingredients)

    return jsonify(result)

if __name__ == "__main__":
    app.run(debug=True)
