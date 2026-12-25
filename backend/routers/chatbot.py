import os
import re
import httpx
from fastapi import APIRouter, HTTPException, Request
from backend.main import ChatHistoryItem, ChatRequest, enforce_rate_limit

router = APIRouter()

EMERGENCY = re.compile(r"(trouble breathing|difficulty breathing|chest pain|blue lips|unconscious|seizure|stroke|suicid|severe bleeding|anaphylaxis|can't breathe|cannot breathe)", re.I)
SERVICE_QUESTION = re.compile(r"\b(service|services|website|web app|site|platform|features|sections|pages)\b|available here|what can i do here|how to use this site|what does this app", re.I)
SENSITIVE = re.compile(r"(pregnan|breastfeed|infant|newborn|baby|child under|taking .*medicine|medication|drug interaction|blood thinner|chemotherapy)", re.I)
DOSING = re.compile(r"(\bdose\b|dosage|\bmg\b|\bml\b|how much .* (take|drink|use)|how many .* (take|drink|use|leaves|cups|teaspoons)|cure|treat my|treat .* disease|replace .* medicine)", re.I)
SYMPTOM = re.compile(r"(fever|cold|cough|sore throat|symptom|pain|sick|ill|rash|vomit|diarrh|headache|burn|constipat|nausea)", re.I)

def safe_reply(message: str, history: list[ChatHistoryItem]) -> str:
    if EMERGENCY.search(message):
        return "This may be an emergency. Contact your local emergency service now or go to the nearest emergency department. Please do not delay care to try a plant or home remedy."
    if SENSITIVE.search(message) or DOSING.search(message):
        return "I can share general plant history, but I can't recommend a medicinal dose or say a remedy will treat a condition. Herbs can interact with medicines and may be unsafe in pregnancy, breastfeeding, or for children. Please check with a licensed clinician or pharmacist before using one."
    if SYMPTOM.search(message):
        asked = any(item.role == "assistant" and re.search(r"what symptom|when did it start|how severe", str(item.text), re.I) for item in history)
        if asked:
            return "Thanks for explaining. I can't diagnose the cause. For mild discomfort, familiar basics such as rest and fluids may help you feel more comfortable; a warm drink or salt-water gargle may soothe a sore throat if appropriate for you. These don't treat the cause. Seek medical advice if symptoms are severe, worsening, persistent, or worrying."
        return "I'm sorry you're dealing with that. What symptom is bothering you, when did it start, and is it mild, moderate, or severe? You don't need to share your name or other identifying details. I can offer general comfort information, not a diagnosis."
    return "I can explain plant profiles and traditional uses, discuss gentle everyday home-care ideas, or help you find a section of this site. What would you like to know?"

@router.post("/api/chat")
async def chat(data: ChatRequest, request: Request):
    enforce_rate_limit(f"chat:{request.client.host if request.client else 'unknown'}", 20, 60)
    message = data.message.strip()
    if not message: raise HTTPException(422, "Please enter a message.")
    if EMERGENCY.search(message):
        return {"reply": safe_reply(message, data.history)}
    if SERVICE_QUESTION.search(message):
        if re.search(r"\b(kya|kiya|hai|hain|kaise|mujhe|batao|kar|karo)\b", message, re.I):
            answer = "Aushadi Veda par plant profiles, Ayurveda/Yoga/Unani/Siddha/Homeopathy ki jaankari, home-remedy notes, virtual garden, personal journal aur gardener marketplace available hain. Gardener seller account bana kar photo, description, price aur stock ke saath plants list kar sakte hain. Buyers cash-on-delivery se order kar sakte hain. Aapko kis section mein madad chahiye?"
        else:
            answer = "Aushadi Veda offers searchable plant profiles, traditional wellness pages (Ayurveda, Yoga, Unani, Siddha and Homeopathy), educational home-remedy notes, a virtual garden, a personal journal, and a gardener marketplace. Sellers can register and list plants with photos, descriptions, prices and stock. Buyers can place cash-on-delivery orders. I can help you find any of these sections."
        return {"reply": answer}
    if SENSITIVE.search(message) or DOSING.search(message):
        return {"reply": safe_reply(message, data.history)}
    api_key = os.getenv("GROQ_API_KEY") or os.getenv("Groq_API_key")
    if api_key:
        system = ("You are Veda, Aushadi Veda's educational plant and home-wellness assistant. Help users understand plants, traditional uses, and gentle everyday home-care ideas. Clearly distinguish traditional claims from reliable evidence. You may suggest low-risk comfort measures such as rest, fluids, or a warm drink for mild discomfort, but never diagnose, promise a cure, recommend a medicinal herb dose, or tell anyone to stop or replace prescribed care. For symptoms, ask only what symptom, when it started, and severity; do not request names, addresses, or unrelated personal details. Ask about pregnancy, a young child, medicines, or health conditions only when directly relevant, and advise a clinician/pharmacist before medicinal herb use. For emergency symptoms, recommend immediate local emergency help. Be concise, kind, and answer in the language the user uses when possible. Explain site services when asked.")
        messages = [{"role": "system", "content": system}]
        for item in data.history[-8:]:
            role = item.role
            if role in ("user", "assistant"):
                messages.append({"role": role, "content": item.text[:1200]})
        messages.append({"role": "user", "content": message})
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(15.0), follow_redirects=False) as client:
                response = await client.post("https://api.groq.com/openai/v1/chat/completions", headers={"Authorization": f"Bearer {api_key}"}, json={"model": os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"), "messages": messages, "temperature": 0.25, "max_tokens": 400})
                response.raise_for_status()
                reply = response.json()["choices"][0]["message"]["content"].strip()
                if reply:
                    return {"reply": reply[:5000]}
        except (httpx.HTTPError, KeyError, IndexError, ValueError):
            pass
    return {"reply": safe_reply(message, data.history)}
