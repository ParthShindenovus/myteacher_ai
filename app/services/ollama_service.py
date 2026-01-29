import asyncio
import json
from typing import Optional, List, Dict, AsyncGenerator
import httpx
from app.core.config import get_settings

settings = get_settings()


class OllamaService:
    """Service for interacting with Ollama models."""
    
    def __init__(self):
        self.base_url = settings.ollama_host
        self.client: Optional[httpx.AsyncClient] = None
    
    async def connect(self):
        """Initialize HTTP client."""
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=httpx.Timeout(60.0, connect=10.0)
        )
    
    async def disconnect(self):
        """Close HTTP client."""
        if self.client:
            await self.client.aclose()
    
    async def generate(
        self,
        prompt: str,
        model: str = None,
        system: str = None,
        temperature: float = None,
        top_p: float = None,
        max_tokens: int = None,
        stream: bool = False
    ) -> str:
        """Generate completion from Ollama."""
        model = model or settings.ollama_main_model
        temperature = temperature or settings.temperature
        top_p = top_p or settings.top_p
        max_tokens = max_tokens or settings.max_response_tokens
        
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": stream,
            "options": {
                "temperature": temperature,
                "top_p": top_p,
                "num_predict": max_tokens,
            }
        }
        
        if system:
            payload["system"] = system
        
        response = await self.client.post("/api/generate", json=payload)
        response.raise_for_status()
        
        result = response.json()
        return result.get("response", "")
    
    async def generate_stream(
        self,
        prompt: str,
        model: str = None,
        system: str = None,
        temperature: float = None,
        top_p: float = None,
        max_tokens: int = None
    ) -> AsyncGenerator[str, None]:
        """Stream completion from Ollama."""
        model = model or settings.ollama_main_model
        temperature = temperature or settings.temperature
        top_p = top_p or settings.top_p
        max_tokens = max_tokens or settings.max_response_tokens
        
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": True,
            "options": {
                "temperature": temperature,
                "top_p": top_p,
                "num_predict": max_tokens,
            }
        }
        
        if system:
            payload["system"] = system
        
        async with self.client.stream("POST", "/api/generate", json=payload) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if line:
                    try:
                        chunk = json.loads(line)
                        if "response" in chunk:
                            yield chunk["response"]
                    except json.JSONDecodeError:
                        continue
    
    async def generate_embedding(self, text: str, model: str = None) -> List[float]:
        """Generate embedding for text."""
        model = model or settings.ollama_embedding_model
        
        payload = {
            "model": model,
            "prompt": text
        }
        
        response = await self.client.post("/api/embeddings", json=payload)
        response.raise_for_status()
        
        result = response.json()
        return result.get("embedding", [])
    
    async def classify_query(self, query: str) -> Dict[str, any]:
        """Classify student query using small, fast model."""
        prompt = f"""Classify this student question and return ONLY valid JSON:

Question: {query}

Return format:
{{"subject": "math/science/history/english/programming/other", "difficulty": "basic/intermediate/advanced", "requires_examples": true/false}}

JSON:"""
        
        response = await self.generate(
            prompt=prompt,
            model=settings.ollama_classifier_model,
            temperature=0,
            max_tokens=100
        )
        
        # Parse JSON response
        try:
            # Extract JSON from response (handle potential markdown formatting)
            response = response.strip()
            if response.startswith("```json"):
                response = response[7:]
            if response.startswith("```"):
                response = response[3:]
            if response.endswith("```"):
                response = response[:-3]
            
            classification = json.loads(response.strip())
            return classification
        except json.JSONDecodeError:
            # Fallback
            return {
                "subject": "other",
                "difficulty": "intermediate",
                "requires_examples": True
            }
    
    async def summarize_conversation(self, messages: List[Dict[str, str]]) -> str:
        """Summarize conversation using summarizer model."""
        conversation = "\n".join([
            f"{msg['role']}: {msg['content']}" for msg in messages
        ])
        
        prompt = f"""Summarize the following conversation between a student and teacher concisely:

{conversation}

Summary (2-3 sentences):"""
        
        summary = await self.generate(
            prompt=prompt,
            model=settings.ollama_summarizer_model,
            temperature=0.5,
            max_tokens=200
        )
        
        return summary.strip()
    
    async def health_check(self) -> bool:
        """Check if Ollama is accessible."""
        try:
            response = await self.client.get("/api/tags")
            return response.status_code == 200
        except Exception:
            return False


# Global Ollama service instance
ollama_service = OllamaService()


async def get_ollama() -> OllamaService:
    """Dependency for getting Ollama service."""
    return ollama_service
