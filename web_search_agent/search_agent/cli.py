from __future__ import annotations

import argparse
import sys
from pathlib import Path

from search_agent.config import (
    AppConfig,
    ConfigurationError,
    SearchConfig,
    clamp,
    env_first,
    load_dotenv,
)
from search_agent.core import SearchAgent
from search_agent.http import JsonHttpClient
from search_agent.newapi import DEFAULT_MODEL_FALLBACK, NewApiClient
from search_agent.serper import SerperClient
from search_agent.time_context import build_time_context


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="最简单的联网搜索 Agent：NewAPI + Serper 搜索")
    parser.add_argument("question", nargs="*", help="想问 Agent 的问题。也可以通过 stdin 传入。")
    parser.add_argument("--base-url", help="NewAPI 的服务地址，支持带或不带 /v1。")
    parser.add_argument("--model", help="指定模型 ID；不传则尝试自动发现。")
    parser.add_argument("--timezone", help="显式指定相对日期所使用的时区，例如 Asia/Shanghai。")
    parser.add_argument("--max-results", type=int, default=5, help="搜索工具默认最多返回几条结果。")
    parser.add_argument("--verbose", action="store_true", help="打印工具调用日志。")
    return parser


def extract_question(args: argparse.Namespace) -> str:
    if args.question:
        return " ".join(args.question).strip()

    if not sys.stdin.isatty():
        content = sys.stdin.read().strip()
        if content:
            return content

    try:
        return input("请输入问题: ").strip()
    except EOFError:
        return ""


def resolve_config(args: argparse.Namespace) -> AppConfig:
    new_api_key = env_first("new_api_key", "NEW_API_KEY", "OPENAI_API_KEY")
    serper_api_key = env_first("serper_api_key", "SERPER_API_KEY")
    new_api_base_url = args.base_url or env_first("new_api_base_url", "NEW_API_BASE_URL", "OPENAI_BASE_URL")
    timezone_name = args.timezone or env_first("agent_timezone", "AGENT_TIMEZONE", "TZ") or "Asia/Shanghai"

    if not new_api_key:
        raise ConfigurationError("缺少 NewAPI Key。请在 .env 中设置 new_api_key 或 NEW_API_KEY。")
    if not serper_api_key:
        raise ConfigurationError("缺少 Serper Key。请在 .env 中设置 serper_api_key 或 SERPER_API_KEY。")
    if not new_api_base_url:
        raise ConfigurationError(
            "缺少 NewAPI Base URL。请在 .env 中增加 new_api_base_url=https://你的-newapi-地址/v1，或运行时传 --base-url。"
        )

    return AppConfig(
        new_api_key=new_api_key,
        new_api_base_url=new_api_base_url,
        model=args.model or env_first("new_api_model", "NEW_API_MODEL", "OPENAI_MODEL"),
        timezone=timezone_name,
        verbose=args.verbose,
        max_results=clamp(args.max_results, 1, 10),
        search=SearchConfig(
            api_key=serper_api_key,
            gl=env_first("serper_gl", "SERPER_GL") or "us",
            hl=env_first("serper_hl", "SERPER_HL") or "zh-cn",
            search_url=env_first("serper_search_url", "SERPER_SEARCH_URL"),
        ),
    )


def main() -> int:
    load_dotenv(Path(".env"))
    args = build_parser().parse_args()

    question = extract_question(args)
    if not question:
        print("没有拿到问题输入。", file=sys.stderr)
        return 1

    try:
        config = resolve_config(args)
        time_context = build_time_context(config.timezone)
    except ConfigurationError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    http_client = JsonHttpClient()
    llm_client = NewApiClient(
        http_client,
        api_key=config.new_api_key,
        base_url=config.new_api_base_url,
    )

    try:
        model = llm_client.resolve_model(config.model)
    except Exception as exc:
        model = DEFAULT_MODEL_FALLBACK
        if config.verbose:
            print(f"[warn] 自动获取模型失败，回退到 {model}: {exc}", file=sys.stderr)

    agent = SearchAgent(
        llm_client=llm_client,
        search_client=SerperClient(http_client, config.search, time_context),
        time_context=time_context,
        model=model,
        verbose=config.verbose,
    )

    try:
        answer = agent.run(question, max_results=config.max_results)
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        return 1

    print(answer)
    return 0
