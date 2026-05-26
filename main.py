"""
MiMo Recipe Chef — AI Recipe Generator from Food Photos
Uses MiMo Omni for vision + MiMo v2.5 Pro for recipe generation
"""

import os
import json
import base64
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

import httpx
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="MiMo Recipe Chef", version="1.0.0")

# MiMo API config
MIMO_API_URL = os.getenv("MIMO_API_URL", "https://token-plan-sgp.xiaomimimo.com/v1/chat/completions")
MIMO_API_KEY = os.getenv("MIMO_API_KEY", "")

# Database setup
DB_PATH = Path("recipes.db")

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS recipes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            ingredients TEXT NOT NULL,
            instructions TEXT NOT NULL,
            nutrition TEXT,
            cook_time TEXT,
            difficulty TEXT,
            cuisine TEXT,
            dietary TEXT,
            calories INTEGER,
            image_path TEXT,
            tokens_used INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

init_db()

async def call_mimo_omni(image_b64: str, prompt: str) -> dict:
    """Call MiMo Omni for vision tasks"""
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            MIMO_API_URL,
            headers={
                "Authorization": f"Bearer {MIMO_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": "mimo-v2-omni",
                "messages": [{
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}}
                    ]
                }],
                "max_tokens": 1500,
                "temperature": 0.2,
                "chat_template_kwargs": {"enable_thinking": False}
            }
        )
        response.raise_for_status()
        return response.json()

async def call_mimo_pro(prompt: str) -> dict:
    """Call MiMo v2.5 Pro for text generation"""
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            MIMO_API_URL,
            headers={
                "Authorization": f"Bearer {MIMO_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": "mimo-v2.5-pro",
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 2000,
                "temperature": 0.7,
                "chat_template_kwargs": {"enable_thinking": False}
            }
        )
        response.raise_for_status()
        return response.json()

async def detect_ingredients(image_b64: str) -> list:
    """Stage 1: Detect ingredients from food photo using MiMo Omni"""
    prompt = """Analyze this food photo and identify ALL visible ingredients.

Return a JSON array with this exact format:
[
  {"name": "ingredient name", "quantity": "estimated amount", "confidence": 0.95, "freshness": "fresh/ripe/overripe"},
  ...
]

Be specific (e.g., "chicken breast" not just "chicken"). Estimate quantities realistically.
Return ONLY the JSON array, no other text."""

    result = await call_mimo_omni(image_b64, prompt)
    content = result["choices"][0]["message"]["content"]
    
    # Parse JSON from response
    try:
        # Try to extract JSON from response
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]
        return json.loads(content.strip())
    except json.JSONDecodeError:
        return [{"name": "mixed ingredients", "quantity": "various", "confidence": 0.5, "freshness": "unknown"}]

async def generate_recipe(ingredients: list, dietary: str = "", cuisine: str = "") -> dict:
    """Stage 2: Generate full recipe using MiMo v2.5 Pro"""
    ingredient_list = ", ".join([i["name"] for i in ingredients])
    
    prompt = f"""Create a detailed recipe using these ingredients: {ingredient_list}

{f"Dietary requirement: {dietary}" if dietary else ""}
{f"Cuisine style: {cuisine}" if cuisine else ""}

Return a JSON object with this exact format:
{{
  "title": "Recipe Name",
  "description": "Brief description (1-2 sentences)",
  "prep_time": "15 minutes",
  "cook_time": "25 minutes",
  "total_time": "40 minutes",
  "difficulty": "Easy/Medium/Hard",
  "servings": 4,
  "ingredients": [
    {{"item": "ingredient", "amount": "quantity", "notes": "optional prep note"}},
    ...
  ],
  "instructions": [
    "Step 1: ...",
    "Step 2: ...",
    ...
  ],
  "tips": ["tip 1", "tip 2"],
  "cuisine": "cuisine type"
}}

Return ONLY the JSON object, no other text."""

    result = await call_mimo_pro(prompt)
    content = result["choices"][0]["message"]["content"]
    
    try:
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]
        return json.loads(content.strip())
    except json.JSONDecodeError:
        return {
            "title": "Simple Mixed Dish",
            "description": "A quick recipe using available ingredients",
            "prep_time": "10 minutes",
            "cook_time": "20 minutes",
            "total_time": "30 minutes",
            "difficulty": "Easy",
            "servings": 2,
            "ingredients": [{"item": i["name"], "amount": i["quantity"], "notes": ""} for i in ingredients],
            "instructions": ["Prepare all ingredients", "Cook until done", "Serve hot"],
            "tips": [],
            "cuisine": "Fusion"
        }

async def analyze_nutrition(recipe: dict) -> dict:
    """Stage 3: Analyze nutritional content"""
    ingredients_text = json.dumps(recipe.get("ingredients", []))
    
    prompt = f"""Analyze the nutritional content of this recipe:

Title: {recipe.get('title', 'Unknown')}
Ingredients: {ingredients_text}
Servings: {recipe.get('servings', 1)}

Return a JSON object with this exact format:
{{
  "calories_per_serving": 450,
  "protein_g": 25,
  "carbs_g": 40,
  "fat_g": 15,
  "fiber_g": 8,
  "allergens": ["gluten", "dairy"],
  "dietary_tags": ["high-protein", "low-carb"],
  "health_score": 8
}}

Return ONLY the JSON object, no other text."""

    result = await call_mimo_pro(prompt)
    content = result["choices"][0]["message"]["content"]
    
    try:
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]
        return json.loads(content.strip())
    except json.JSONDecodeError:
        return {
            "calories_per_serving": 400,
            "protein_g": 20,
            "carbs_g": 35,
            "fat_g": 15,
            "fiber_g": 5,
            "allergens": [],
            "dietary_tags": [],
            "health_score": 7
        }

async def get_substitutions(recipe: dict, dietary: str) -> list:
    """Stage 4: Get ingredient substitutions for dietary restrictions"""
    ingredients_text = json.dumps(recipe.get("ingredients", []))
    
    prompt = f"""Suggest ingredient substitutions for this recipe to make it {dietary}:

Recipe: {recipe.get('title', 'Unknown')}
Ingredients: {ingredients_text}

Return a JSON array with this exact format:
[
  {{"original": "original ingredient", "substitute": "替代 ingredient", "reason": "why this works", "ratio": "1:1"}},
  ...
]

Return ONLY the JSON array, no other text."""

    result = await call_mimo_pro(prompt)
    content = result["choices"][0]["message"]["content"]
    
    try:
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0]
        elif "```" in content:
            content = content.split("```")[1].split("```")[0]
        return json.loads(content.strip())
    except json.JSONDecodeError:
        return []

def save_recipe(recipe: dict, nutrition: dict, tokens_used: int, image_path: str = ""):
    """Save recipe to database"""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        INSERT INTO recipes (title, ingredients, instructions, nutrition, cook_time, difficulty, 
                           cuisine, dietary, calories, image_path, tokens_used)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        recipe.get("title", ""),
        json.dumps(recipe.get("ingredients", [])),
        json.dumps(recipe.get("instructions", [])),
        json.dumps(nutrition),
        recipe.get("total_time", ""),
        recipe.get("difficulty", ""),
        recipe.get("cuisine", ""),
        "",  # dietary
        nutrition.get("calories_per_serving", 0),
        image_path,
        tokens_used
    ))
    conn.commit()
    conn.close()

@app.post("/api/analyze")
async def analyze_food(
    image: UploadFile = File(...),
    dietary: str = Form(""),
    cuisine: str = Form("")
):
    """Main endpoint: upload food photo → get complete recipe"""
    try:
        # Read and encode image
        image_data = await image.read()
        image_b64 = base64.b64encode(image_data).decode()
        
        # Stage 1: Detect ingredients
        ingredients = await detect_ingredients(image_b64)
        
        # Stage 2: Generate recipe
        recipe = await generate_recipe(ingredients, dietary, cuisine)
        
        # Stage 3: Analyze nutrition
        nutrition = await analyze_nutrition(recipe)
        
        # Stage 4: Get substitutions if dietary restriction specified
        substitutions = []
        if dietary:
            substitutions = await get_substitutions(recipe, dietary)
        
        # Calculate total tokens (estimate)
        tokens_used = 2800  # Average across all calls
        
        # Save to database
        save_recipe(recipe, nutrition, tokens_used)
        
        return JSONResponse({
            "success": True,
            "recipe": recipe,
            "nutrition": nutrition,
            "ingredients_detected": ingredients,
            "substitutions": substitutions,
            "tokens_used": tokens_used
        })
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/recipes")
async def list_recipes(limit: int = 20):
    """List saved recipes"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.execute(
        "SELECT id, title, cook_time, difficulty, calories, cuisine, created_at FROM recipes ORDER BY created_at DESC LIMIT ?",
        (limit,)
    )
    recipes = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return {"recipes": recipes}

@app.get("/api/recipes/{recipe_id}")
async def get_recipe(recipe_id: int):
    """Get specific recipe details"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.execute("SELECT * FROM recipes WHERE id = ?", (recipe_id,))
    recipe = cursor.fetchone()
    conn.close()
    
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    
    recipe_dict = dict(recipe)
    recipe_dict["ingredients"] = json.loads(recipe_dict["ingredients"])
    recipe_dict["instructions"] = json.loads(recipe_dict["instructions"])
    recipe_dict["nutrition"] = json.loads(recipe_dict["nutrition"])
    return recipe_dict

@app.get("/api/stats")
async def get_stats():
    """Get usage statistics"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.execute("SELECT COUNT(*), SUM(tokens_used), AVG(calories) FROM recipes")
    count, total_tokens, avg_calories = cursor.fetchone()
    conn.close()
    
    return {
        "total_recipes": count or 0,
        "total_tokens_used": total_tokens or 0,
        "avg_calories_per_recipe": round(avg_calories or 0),
        "estimated_cost_usd": round((total_tokens or 0) * 0.000001, 4)
    }

# Serve static files
app.mount("/", StaticFiles(directory="static", html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=7860)
