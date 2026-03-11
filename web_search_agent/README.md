# 最简单的联网搜索 Agent

这个目录现在是一个最小可运行版本：

- 大模型调用走 NewAPI 的 `POST /v1/chat/completions`
- 联网搜索工具走 Serper 的 Google Search API
- 代码是标准库实现，不依赖第三方包
- 入口 `agent.py` 很薄，核心逻辑已经拆到 `search_agent/` 目录
- 相对时间会显式绑定到本地时区的绝对日期，降低“今天/昨天”答错的概率

参考文档：

- [NewAPI Chat Completions](https://docs.newapi.pro/api/openai-chat/)
- [NewAPI 中文 API 文档](https://docs.newapi.pro/zh/docs/api/ai-model/chat/openai/create-chat-completion)
- [Serper 官网](https://serper.dev/)

## 1. 环境变量

你现有 `.env` 里已经有：

```env
new_api_key=...
```

现在搜索改为 Serper，请新增：

```env
serper_api_key=...
```

还需要补一个 NewAPI 服务地址，因为 NewAPI 文档要求必须显式指定 Base URL：

```env
new_api_base_url=https://你的-newapi-地址/v1
```

可选：

```env
new_api_model=gpt-4.1
serper_gl=us
serper_hl=zh-cn
agent_timezone=Asia/Shanghai
```

如果不写 `new_api_model`，脚本会先尝试 `GET /v1/models` 自动挑一个常见聊天模型；失败时回退到 `gpt-4.1`。

## 2. 运行

```bash
python3 agent.py "今天 OpenAI 有什么新发布？"
```

或：

```bash
python3 agent.py --base-url https://你的-newapi-地址/v1 "帮我查一下 Manus 最近一周的新闻"
```

查看工具调用日志：

```bash
python3 agent.py --verbose "LangGraph 是什么？"
```

指定时区：

```bash
python3 agent.py --timezone Asia/Shanghai "今天 OpenAI 有什么新发布？"
```

## 3. 说明

- 入口是 [agent.py](/Users/weichy/Desktop/bjzgca/2026春季课/AI Agent实战与开发/web_search_agent/agent.py)
- CLI 和配置解析在 [search_agent/cli.py](/Users/weichy/Desktop/bjzgca/2026春季课/AI Agent实战与开发/web_search_agent/search_agent/cli.py)
- Agent 主循环在 [search_agent/core.py](/Users/weichy/Desktop/bjzgca/2026春季课/AI Agent实战与开发/web_search_agent/search_agent/core.py)
- 时间上下文和“今天/昨天”锚定在 [search_agent/time_context.py](/Users/weichy/Desktop/bjzgca/2026春季课/AI Agent实战与开发/web_search_agent/search_agent/time_context.py) 与 [search_agent/prompts.py](/Users/weichy/Desktop/bjzgca/2026春季课/AI Agent实战与开发/web_search_agent/search_agent/prompts.py)
- Serper 搜索封装在 [search_agent/serper.py](/Users/weichy/Desktop/bjzgca/2026春季课/AI Agent实战与开发/web_search_agent/search_agent/serper.py)
- NewAPI 封装在 [search_agent/newapi.py](/Users/weichy/Desktop/bjzgca/2026春季课/AI Agent实战与开发/web_search_agent/search_agent/newapi.py)
- 默认会让模型在需要时自动调用 `web_search`
- 回答要求模型附带 `参考来源`
- 默认会优先尝试 `https://google.serper.dev/search`，如果你的账号文档要求别的地址，也可以在 `.env` 里加 `serper_search_url=...`
