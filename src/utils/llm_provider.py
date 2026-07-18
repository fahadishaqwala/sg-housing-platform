from abc import ABC, abstractmethod
from dotenv import load_dotenv
import json
import os
from src.utils.logging import logger

load_dotenv()

class LLMProvider(ABC):
    @abstractmethod
    def invoke(self, messages: list, max_tokens: int = None, temperature: float = 0.7) -> str:
        pass

class MockProvider(LLMProvider):
    def invoke(self, messages: list, max_tokens: int = None, temperature: float = 0.7) -> str:
        user_msg = messages[-1]["content"] if messages else ""
        logger.info("llm_invoke", provider="mock")
        return json.dumps({
            "query": "SELECT SUM(f.resale_price) FROM sg_housing.hdb.fact_resale_transaction f JOIN sg_housing.hdb.dim_flat df ON f.flat_sk = df.flat_sk JOIN sg_housing.hdb.dim_location dl ON f.location_sk = dl.location_sk WHERE df.flat_type = '3 ROOM' AND dl.town = 'Bedok'",
            "reasoning": "User asked for total resale price for 3-room flats in Bedok"
        })

class AnthropicProvider(LLMProvider):
    def __init__(self):
        import anthropic
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY not set in .env")
        self.client = anthropic.Anthropic(api_key=api_key)
    
    def invoke(self, messages: list, max_tokens: int = None, temperature: float = 0.7) -> str:
        from src.config.settings import settings
        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=max_tokens or settings.bedrock_max_tokens,
                temperature=temperature,
                messages=messages,
            )
            text = response.content[0].text
            logger.info("llm_invoke", provider="anthropic", tokens=response.usage.input_tokens)
            return text
        except Exception as e:
            logger.error("llm_error", provider="anthropic", error=str(e))
            raise

class BedrockProvider(LLMProvider):
    def __init__(self):
        import boto3
        from src.config.settings import settings
        self.client = boto3.client("bedrock-runtime", region_name=settings.aws_region)
        self.model_id = settings.bedrock_model_id
    
    def invoke(self, messages: list, max_tokens: int = None, temperature: float = 0.7) -> str:
        from src.config.settings import settings
        try:
            body = {
                "anthropic_version": "bedrock-2023-06-01",
                "max_tokens": max_tokens or settings.bedrock_max_tokens,
                "temperature": temperature,
                "messages": messages,
            }
            response = self.client.invoke_model(
                modelId=self.model_id,
                body=json.dumps(body),
            )
            result = json.loads(response["body"].read())
            text = result["content"][0]["text"]
            logger.info("llm_invoke", provider="bedrock", tokens=result.get("usage", {}).get("input_tokens", 0))
            return text
        except Exception as e:
            logger.error("llm_error", provider="bedrock", error=str(e))
            raise

def get_llm_provider() -> LLMProvider:
    from src.config.settings import settings
    provider = settings.llm_provider.lower()
    if provider == "mock":
        return MockProvider()
    elif provider == "anthropic":
        return AnthropicProvider()
    elif provider == "bedrock":
        return BedrockProvider()
    else:
        raise ValueError(f"Unknown LLM provider: {provider}")

llm = get_llm_provider()
