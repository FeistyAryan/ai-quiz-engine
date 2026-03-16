import json
import asyncio
from openai import AsyncOpenAI
from typing import List
from app.core.config import settings

class LLMService:
    def __init__(self):
        self.client = AsyncOpenAI(
            api_key=settings.DEEPSEEK_API_KEY.strip(),
            base_url=settings.DEEPSEEK_BASE_URL
        )

    async def categorize_blocks(self, blocks: List[str], available_topics: List[str], subject: str = "General") -> List[str]:
        """
        Uses DeepSeek to categorize content blocks.
        """
        if not available_topics:
            return ["General"] * len(blocks)

        prompt = f"""
        You are an expert educational content classifier.
        
        SUBJECT: {subject}
        AVAILABLE TOPICS: {", ".join(available_topics)}

        INSTRUCTIONS:
        1. Analyze each question block provided in the JSON list below.
        2. Map each block to EXACTLY ONE topic from the 'AVAILABLE TOPICS' list.
        3. Do not invent new topics.
        4. Return your answer as a JSON object with a key "topics".

        Question Blocks:
        {json.dumps(blocks, indent=2)}

        Response Format:
        {{"topics": ["Topic A", "Topic B"]}}
        """

        print(f"DEBUG: [DeepSeek] Categorizing {len(blocks)} blocks for subject '{subject}'")

        try:
            response = await self.client.chat.completions.create(
                model=settings.DEEPSEEK_MODEL_NAME,
                messages=[
                    {"role": "system", "content": "You are a helpful assistant that outputs JSON."},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"}
            )
            
            result = json.loads(response.choices[0].message.content)
            topics_list = result.get("topics", [])
            
            cleaned_topics = []
            for t in topics_list:
                match = next((avail for avail in available_topics if avail.lower() == str(t).strip().lower()), None)
                cleaned_topics.append(match if match else available_topics[0])
            
            if len(cleaned_topics) != len(blocks):
                print(f"DEBUG: Length mismatch in DeepSeek response. Padding...")
                cleaned_topics = (cleaned_topics + [available_topics[0]] * len(blocks))[:len(blocks)]
                
            return cleaned_topics
            
        except Exception as e:
            print(f"DEBUG: DeepSeek Categorization Error: {str(e)}")
            return [available_topics[0]] * len(blocks)
