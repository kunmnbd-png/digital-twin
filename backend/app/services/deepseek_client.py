"""
DeepSeek API 客户端封装
基于 openai-python SDK（DeepSeek 兼容 OpenAI 接口格式）
"""

from loguru import logger
from openai import AsyncOpenAI

from app.core.config import DeepSeekSettings
from app.models.chat_history import ChatMessage, ChatRole


# 系统提示词（定义 AI 的角色和能力边界）
SYSTEM_PROMPT = """你是一个数字孪生智能运维助手。你的职责是：
1. 帮助用户分析设备运行状态和遥测数据
2. 提供设备故障诊断建议和运维方案
3. 解释告警信息的含义和严重程度
4. 回答与工业物联网、数字孪生相关的技术问题

请保持回答专业、简洁、实用。如果涉及安全操作，请提醒用户需要人工确认后再执行。"""


class DeepSeekClient:
    """DeepSeek API 客户端"""

    def __init__(self, settings: DeepSeekSettings):
        self.settings = settings
        self.client = AsyncOpenAI(
            api_key=settings.DEEPSEEK_API_KEY,
            base_url=settings.DEEPSEEK_BASE_URL,
        )

    async def chat(
        self,
        messages: list[ChatMessage],
        user_message: str,
    ) -> tuple[str, dict]:
        """
        发送对话请求

        Args:
            messages: 历史对话消息列表
            user_message: 当前用户消息

        Returns:
            (回复文本, token使用情况)
        """
        # 构建消息列表
        api_messages = [{"role": "system", "content": SYSTEM_PROMPT}]

        # 添加历史消息
        for msg in messages:
            if msg.role != ChatRole.SYSTEM and not msg.is_compressed:
                api_messages.append({"role": msg.role.value, "content": msg.content})

        try:
            response = await self.client.chat.completions.create(
                model=self.settings.DEEPSEEK_MODEL,
                messages=api_messages,
                temperature=0.7,
                max_tokens=2000,
            )

            reply = response.choices[0].message.content or "抱歉，我无法生成回复。"
            token_usage = {
                "prompt_tokens": response.usage.prompt_tokens if response.usage else 0,
                "completion_tokens": response.usage.completion_tokens if response.usage else 0,
                "total_tokens": response.usage.total_tokens if response.usage else 0,
            }

            logger.info(f"DeepSeek 调用成功，token 使用：{token_usage}")
            return reply, token_usage

        except Exception as e:
            logger.error(f"DeepSeek API 调用失败：{e}")
            return f"AI 服务暂时不可用：{e}", {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
