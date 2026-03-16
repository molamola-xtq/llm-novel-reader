import requests
from typing import Optional, List, Dict
import config
from llm.context_manager import TokenCounter, HistoryCompressor


class SiliconFlowClient:
    def __init__(self):
        self.api_key = config.SILICONFLOW_API_KEY
        self.base_url = config.SILICONFLOW_BASE_URL
        self.model = config.SILICONFLOW_MODEL
        self._is_available: Optional[bool] = None
        self.total_tokens_used = 0
        self.request_count = 0

    def check_availability(self) -> bool:
        if not self.api_key or self.api_key == "your_api_key_here":
            self._is_available = False
            return False

        try:
            response = requests.get(
                f"{self.base_url}/models",
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=5
            )
            self._is_available = response.status_code == 200
            return self._is_available
        except Exception:
            self._is_available = False
            return False

    @property
    def is_available(self) -> bool:
        if self._is_available is None:
            return self.check_availability()
        return self._is_available

    def chat(self, messages: List[Dict[str, str]], temperature: float = 0.7, 
             max_tokens: int = 2000, compress_history: bool = True) -> Optional[str]:
        if not self.is_available:
            return None
        
        if compress_history and len(messages) > 6:
            system_messages = [m for m in messages if m["role"] == "system"]
            other_messages = [m for m in messages if m["role"] != "system"]
            
            compressed = HistoryCompressor.compress_history(
                other_messages, 
                max_tokens=800,
                keep_recent=2
            )
            messages = system_messages + compressed

        estimated_input = TokenCounter.estimate_messages_tokens(messages)
        
        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": self.model,
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens
                },
                timeout=30
            )

            if response.status_code == 200:
                result = response.json()
                content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
                
                usage = result.get("usage", {})
                self.total_tokens_used += usage.get("total_tokens", estimated_input + len(content))
                self.request_count += 1
                
                return content
            return None
        except Exception:
            return None

    def chat_with_context(self, system_prompt: str, user_message: str, 
                          history: List[Dict[str, str]] = None,
                          temperature: float = 0.7) -> Optional[str]:
        messages = [{"role": "system", "content": system_prompt}]
        
        if history:
            messages.extend(history[-8:])
        
        messages.append({"role": "user", "content": user_message})
        
        return self.chat(messages, temperature, compress_history=False)

    def get_usage_stats(self) -> Dict[str, int]:
        return {
            "total_tokens": self.total_tokens_used,
            "request_count": self.request_count,
            "avg_tokens_per_request": self.total_tokens_used // max(self.request_count, 1)
        }
