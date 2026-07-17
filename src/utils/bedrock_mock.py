import json

class BedrockMock:
    def invoke(self, messages: list, max_tokens: int = None, temperature: float = 0.7) -> str:
        """Mock Claude response for development."""
        user_msg = messages[-1]["content"] if messages else ""
        
        # Mock responses
        if "Bedrock works" in user_msg:
            return "Bedrock works"
        if "SELECT" in user_msg.upper():
            return json.dumps({
                "query": "SELECT COUNT(*) FROM fact_resale_transaction",
                "reasoning": "User asked for transaction count"
            })
        
        return "Mock response (Bedrock access pending)"

bedrock = BedrockMock()
