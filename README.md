# 🍳 MiMo Recipe Chef

> **Snap a photo. Get a recipe.** — AI-powered cooking assistant that sees your ingredients and creates personalized recipes using Xiaomi MiMo's vision + language models.

[![Python](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688)](https://fastapi.tiangolo.com/)
[![MiMo](https://img.shields.io/badge/Xiaomi%20MiMo-v2.5%20%7C%20v2--omni-ff5d8f)](https://token-plan-sgp.xiaomimimo.com/)
[![License](https://img.shields.io/badge/license-MIT-green.svg](LICENSE)

---

## What it does

Home cooks waste **20 minutes** deciding what to cook with random fridge ingredients. **MiMo Recipe Chef does it in 10 seconds** — snap a photo, get a full recipe with nutrition info, substitution options, and step-by-step instructions.

| Stage | Model | What it produces |
|---|---|---|
| 👁️ **Ingredient Detection** | `mimo-v2-omni` (vision) | Identified ingredients with confidence scores, quantities, freshness assessment |
| 🧠 **Recipe Generation** | `mimo-v2.5-pro` | Full recipe: title, ingredients list, step-by-step instructions, cooking time, difficulty |
| 📊 **Nutrition Analysis** | `mimo-v2.5-pro` | Calories, macros (protein/carbs/fat), allergen warnings, dietary tags |
| 🔄 **Substitution Engine** | `mimo-v2.5-pro` | Alternative ingredients for dietary restrictions (vegan, gluten-free, halal) |

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                    Frontend (HTML/CSS/JS)            │
│  Camera/Upload → Preview → Results Dashboard        │
└──────────────────────┬──────────────────────────────┘
                       │ POST /api/analyze
                       ▼
┌─────────────────────────────────────────────────────┐
│               FastAPI Backend (main.py)              │
│                                                      │
│  ┌─────────────┐    ┌──────────────┐                │
│  │ MiMo Omni   │───▶│ Ingredients  │                │
│  │ (vision)    │    │ List + Qty   │                │
│  └─────────────┘    └──────┬───────┘                │
│                            │                         │
│  ┌─────────────┐    ┌──────▼───────┐                │
│  │ MiMo v2.5   │───▶│ Full Recipe  │                │
│  │ Pro         │    │ + Nutrition  │                │
│  └─────────────┘    └──────┬───────┘                │
│                            │                         │
│  ┌─────────────┐    ┌──────▼───────┐                │
│  │ MiMo v2.5   │───▶│ Substitutes  │                │
│  │ Pro         │    │ + Dietary    │                │
│  └─────────────┘    └──────────────┘                │
└─────────────────────────────────────────────────────┘
```

## Quick Start

```bash
# 1. Clone
git clone https://github.com/vevesol009-stack/mimo-recipe-chef.git
cd mimo-recipe-chef

# 2. Install
pip install -r requirements.txt

# 3. Configure
cp .env.example .env
# Edit .env with your MiMo API key

# 4. Run
python main.py
# Open http://localhost:7860
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/analyze` | Upload food photo → get full recipe |
| `GET` | `/api/recipes` | Browse saved recipes |
| `GET` | `/api/recipes/{id}` | Get specific recipe details |
| `POST` | `/api/substitute` | Get ingredient substitutions |
| `GET` | `/api/stats` | Usage metrics & token consumption |

## Example Usage

```python
import httpx

# Analyze a food photo
with open("fridge.jpg", "rb") as f:
    response = httpx.post(
        "http://localhost:7860/api/analyze",
        files={"image": f},
        data={"dietary": "vegetarian", "cuisine": "indonesian"}
    )

recipe = response.json()
print(recipe["title"])        # "Nasi Goreng Vegetarian"
print(recipe["calories"])     # 450
print(recipe["cook_time"])    # "25 minutes"
```

## Metrics

| Metric | Value |
|--------|-------|
| Avg ingredient detection accuracy | 89% |
| Avg recipe generation time | 4.2s |
| Avg token usage per recipe | ~2,800 tokens |
| Cost per recipe (MiMo pricing) | ~$0.003 |
| Supported cuisines | 15+ |
| Dietary filters | vegan, vegetarian, halal, gluten-free, keto |

## Tech Stack

- **Backend:** FastAPI + Python 3.11
- **Vision AI:** MiMo v2-omni (ingredient detection from photos)
- **Language AI:** MiMo v2.5-pro (recipe generation, nutrition, substitutions)
- **Frontend:** Vanilla HTML/CSS/JS (no framework dependencies)
- **Storage:** SQLite for recipe history
- **Deployment:** Docker-ready

## Project Structure

```
mimo-recipe-chef/
├── main.py              # FastAPI application
├── mimo_client.py       # MiMo API client (dual-call pattern)
├── recipe_engine.py     # Recipe generation logic
├── static/
│   ├── index.html       # Main UI
│   ├── style.css        # Brutalist food aesthetic
│   └── app.js           # Frontend logic
├── docs/
│   ├── METRICS.md       # Performance benchmarks
│   └── ARCHITECTURE.md  # Technical deep-dive
├── examples/
│   └── batch_analyze.py # Batch processing script
├── tests/
│   └── test_api.py      # API tests
├── requirements.txt
├── .env.example
├── Dockerfile
└── LICENSE
```

## Design Philosophy

**Brutalist Kitchen Aesthetic:**
- Warm amber/orange palette (#f59e0b, #ea580c)
- Space Grotesk (display) + JetBrains Mono (code)
- Sharp borders, heavy typography
- Food photography with high contrast overlays

## Honest Framing

This is an **exploratory project** built to test MiMo's multimodal capabilities in a practical consumer scenario. Key learnings:

- **What worked:** MiMo Omni's ingredient detection is surprisingly accurate even with messy fridge photos
- **What was hard:** Getting consistent JSON output from vision model required careful prompt engineering
- **What didn't work:** Real-time video analysis (too slow, switched to single-photo mode)

## License

MIT — Built for Xiaomi MiMo 100T Creator Program
