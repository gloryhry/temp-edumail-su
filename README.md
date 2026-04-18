# edumail-api

基于 `report-2026-04-18-api.md` 与 `report-2026-04-18-gpt-5.4.md` 实现的 Python 临时邮箱 API 调用库。

## 目标

- 封装报告中已识别的全部接口
- 提供高层 API 与底层 Livewire 原始调用能力
- 在 `uv` 环境下可直接运行与测试
- 输出完整的接口开发文档

## 已覆盖接口

| 报告接口 | 库方法 | 说明 |
| --- | --- | --- |
| `GET /mailbox` | `EdumailClient.bootstrap()` / `get_mailbox_page()` | 初始化匿名会话并解析 Livewire 组件状态 |
| `POST /livewire/message/frontend.actions` | `post_frontend_actions()` / `set_domain()` / `create_email()` / `create_random_email()` / `sync_action_email()` | 动作组件原始调用与高层封装 |
| `POST /livewire/message/frontend.app` | `post_frontend_app()` / `sync_mailbox_email()` / `fetch_messages()` / `poll_messages()` | 收件箱组件原始调用与轮询封装 |
| `GET /cdn-cgi/speculation` | `get_speculation_rules()` | 读取 Cloudflare speculation 规则 |
| `POST https://fundingchoicesmessages.google.com/...` | `post_funding_choices()` | 原样透传第三方上报接口 |

## 快速开始

### 1. 创建 uv 环境

```powershell
uv venv
```

### 2. 运行测试

```powershell
uv run python -m unittest discover -s tests -v
```

### 3. 基本使用

```python
from edumail_api import EdumailClient

client = EdumailClient()
page = client.bootstrap()

print(sorted(page.components))
# 首次打开通常会看到 frontend.actions / frontend.nav / frontend.page
# 创建邮箱并进入 /mailbox 后，frontend.app 会出现在组件列表中。

result = client.create_random_email(domain="neo.oxfor.edu.pl")
state = client.fetch_messages(email=result.email)

print(result.email)
print(len(state.messages))
for message in state.messages:
    print(message.subject, message.sender_email)
```

### 4. 真实调用示例脚本

仓库内提供了可直接运行的真实调用示例：

```powershell
uv run python "examples/demo.py"
```

创建随机邮箱并轮询收件箱：

```powershell
uv run python "examples/demo.py" --poll --timeout 120
```

指定域名创建自定义邮箱并轮询：

```powershell
uv run python "examples/demo.py" --domain "edumail.edu.rs" --username "testuser123" --poll
```

## 设计说明

### KISS
- 仅实现报告中已验证的接口与状态流。
- 无额外 CLI、无额外异步层、无无依据的删除接口猜测。

### DRY
- 所有 Livewire 请求都复用 `_send_component_message()`。
- 所有响应模型集中在 `edumail_api/models.py`。

### SOLID
- `transport.py` 只管 HTTP 会话。
- `livewire.py` 只管页面解析。
- `client.py` 只管业务编排。
- `models.py` 只管数据结构。

## 文档

- 完整 API 文档：`docs/api.md`
- 协议分析输入：`report-2026-04-18-api.md`、`report-2026-04-18-gpt-5.4.md`

## 注意事项

- 当前实现严格基于 **2026-04-18** 报告中的协议快照。
- 已按真实运行时修正：首次首页组件可能没有 `frontend.app`，只有创建邮箱跳转到 `/mailbox` 后才会出现。
- 站点若更新 Livewire 结构、Cookie 策略或 `serverMemo` 字段，本库需同步调整。
- `post_funding_choices()` 为第三方接口透传，仅用于报告完整覆盖，不属于核心邮箱业务。
