import boto3
import json
from src.config.settings import settings
from src.utils.logging import logger

class BedrockClient:
    def __init__(self):
        self.client = boto3.client("bedrock-runtime", region_name=settings.aws_region)
        self.model_id = settings.bedrock_model_id
    
    def invoke(self, messages: list, max_tokens: int = None, temperature: float = 0.7) -> str:
        """Invoke Claude via Bedrock. Returns text response."""
        
        body = {
            "anthropic_version": "bedrock-2023-06-01",
            "max_tokens": max_tokens or settings.bedrock_max_tokens,
            "temperature": temperature,
            "messages": messages,
        }
        
        try:
            response = self.client.invoke_model(
                modelId=self.model_id,
                body=json.dumps(body),
            )
            
            result = json.loads(response["body"].read())
            text = result["content"][0]["text"]
            
            logger.info("bedrock_invoke", model=self.model_id, tokens=result.get("usage", {}).get("input_tokens", 0))
            return text
            
        except Exception as e:
            logger.error("bedrock_error", error=str(e))
            raise

bedrock = BedrockClient()
