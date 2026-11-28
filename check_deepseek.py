"""Manually check the same DeepSeek client the campus assistant uses."""

import os

from app import ROOT
from deepseek_client import UpstreamError, ask_deepseek


def main():
    if not os.getenv("DEEPSEEK_API_KEY", "").strip():
        print("尚未设置 DEEPSEEK_API_KEY，本次未发送请求。")
        return 1

    prompt = (ROOT / "prompts/system.md").read_text(encoding="utf-8")
    try:
        # Empty evidence should produce a valid unknown response from the live model.
        result = ask_deepseek(prompt, [], "测试事项在哪里办理？", "zh", "")
    except UpstreamError as exc:
        print(f"接入诊断：{exc}")
        return 1
    if result["status"] != "unknown":
        print("已收到模型回复，但空资料测试未返回预期的 unknown。")
        return 1
    print("DeepSeek 已接通。项目后端已收到并解析真实模型回复。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
