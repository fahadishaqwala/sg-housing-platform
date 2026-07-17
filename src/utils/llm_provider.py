from abc import ABC, abstractmethod
import anthropic
import boto3
import json
from src.config.settings import settings
from src.utils.logging import logger

class LLMProvider(ABC):
    @abstractmethod
    def invoke(self, messages: list, max_tokens: int = None, temperature: float = 0.7) -> str:
        pass

class AnthropicProvider(LLMProvider):
    def __init__(self):
        self.client = anthropic.Anthropic()
    
    def invoke(self, messages: list, max_tokens: int = None, temperature: float = 0.7) -> str:
        try:
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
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
        self.client = boto3.client("bedrock-runtime", region_name=settings.aws_region)
        self.model_id = settings.bedrock_model_id
    
    def invoke(self, messages: list, max_tokens: int = None, temperature: float = 0.7) -> str:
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
    """Factory: select provider via env."""
    provider = settings.llm_provider.lower()
    if provider == "anthropic":
        return AnthropicProvider()
    elif provider == "bedrock":
        return BedrockProvider()
    else:
        raise ValueError(f"Unknown LLM provider: {provider}")

llm = get_llm_provider()
