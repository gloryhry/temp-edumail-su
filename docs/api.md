# API 开发文档

## 1. 文档范围

本文档基于以下输入生成：

- `report-2026-04-18-api.md`
- `report-2026-04-18-gpt-5.4.md`

实现目标是将报告中已确认的接口完整映射为 Python 库接口，不对未在报告中验证的能力做主观扩展。

---

## 2. 安装与运行

### 2.1 uv 环境初始化

```powershell
uv venv
```

### 2.2 测试命令

```powershell
uv run python -m unittest discover -s tests -v
```

---

## 3. 核心协议说明

### 3.1 会话机制

edumail.su 不是传统账号登录体系，而是：

- 匿名 Cookie 会话
- `XSRF-TOKEN` Cookie + 页面 `<meta name="csrf-token">` + `X-CSRF-TOKEN` 组合防护
- `email` / `emails` 业务状态 Cookie
- Livewire `serverMemo.checksum` 驱动状态一致性
- Livewire 响应中的 `serverMemo` 可能是**增量更新**，客户端需要基于已有状态合并，而不是直接整体覆盖

### 3.2 Livewire 组件

根据真实运行结果，初始化阶段与进入收件箱后的组件集合可能不同：

| 组件名 | 作用 |
| --- | --- |
| `frontend.nav` | 导航状态 |
| `frontend.actions` | 域名切换、创建邮箱、随机邮箱、同步邮箱 |
| `frontend.page` | 首屏页面容器 |
| `frontend.app` | 拉取邮件、同步邮箱、维护收件箱状态 |

说明：

- 首次初始化时，页面可能只包含 `frontend.actions`、`frontend.nav`、`frontend.page`
- 创建邮箱并跳转到真实收件箱页后，`frontend.app` 才会出现

库初始化时会从 HTML 的 `wire:initial-data` 属性中解析当前页面已有组件的：

- `fingerprint`
- `serverMemo`
- `effects`

---

## 4. Python 库模块结构

```text
edumail_api/
├── __init__.py
├── client.py
├── exceptions.py
├── livewire.py
├── models.py
└── transport.py
```

### 4.1 模块职责

| 文件 | 职责 |
| --- | --- |
| `client.py` | 高层业务 API 与调用流程编排 |
| `transport.py` | 基于 `urllib` 的 Cookie 会话与 HTTP 请求 |
| `livewire.py` | 解析 `/mailbox` 页面中的 Livewire 初始状态 |
| `models.py` | 响应模型、邮件模型、组件快照模型 |
| `exceptions.py` | 统一异常类型 |

---

## 5. API 一览

## 5.1 `EdumailClient`

### 构造函数

```python
EdumailClient(
    base_url: str = "https://edumail.su",
    *,
    transport: BaseTransport | None = None,
    mailbox_path: str = "/mailbox",
)
```

#### 参数

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `base_url` | `str` | 站点根地址 |
| `transport` | `BaseTransport | None` | 自定义传输层，便于测试/扩展 |
| `mailbox_path` | `str` | 邮箱页面路径 |

---

## 5.2 页面与初始化接口

### `bootstrap() -> MailboxPage`

#### 映射接口
- `GET /mailbox`

#### 作用
- 建立匿名会话
- 解析当前页面中的 Livewire 组件
- 提取页面 `<meta name="csrf-token">`
- 缓存当前组件状态供后续 Livewire 请求复用

#### 真实运行说明
- 初始化后不保证一定存在 `frontend.app`
- 若页面仍处于首屏容器阶段，通常会看到 `frontend.actions`、`frontend.nav`、`frontend.page`
- 调用 `create_email()` 或 `create_random_email()` 并完成重载后，通常会切换到包含 `frontend.app` 的收件箱页面

#### 返回值
`MailboxPage`

#### 异常
- `EdumailProtocolError`：页面中没有可解析的 Livewire 组件
- `EdumailTransportError`：HTTP 请求失败

### `get_mailbox_page() -> MailboxPage`

`bootstrap()` 的语义别名。

---

## 5.3 动作组件接口 `frontend.actions`

### `post_frontend_actions(payload: dict) -> LivewireResponse`

#### 映射接口
- `POST /livewire/message/frontend.actions`

#### 作用
- 原始透传 `frontend.actions` 的 Livewire payload
- 用于补充高级方法未覆盖的实验性调用

#### payload 结构

```python
{
    "fingerprint": {...},
    "serverMemo": {...},
    "updates": [...],
}
```

---

### `set_domain(domain: str) -> LivewireResponse`

#### 对应报告动作
- `callMethod.setDomain(domain)`

#### 用途
切换待创建邮箱的目标域名。

#### 示例

```python
client.bootstrap()
client.set_domain("edumail.edu.rs")
```

---

### `create_email(username: str, *, domain: str | None = None, reload_mailbox: bool = True) -> EmailOperationResult`

#### 对应报告动作
- `syncInput.user`
- `callMethod.create()`

#### 行为
1. 如传入 `domain`，先调用 `set_domain(domain)`
2. 发送 `syncInput(user=username)`
3. 再发送 `callMethod(create)`
4. 如响应中存在 `effects.redirect` 且 `reload_mailbox=True`，自动重新加载 `/mailbox`
5. 重载后，客户端通常可获取 `frontend.app` 组件并进入正常收件箱流程

#### 返回值 `EmailOperationResult`

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `email` | `str` | 新创建的邮箱地址 |
| `domain` | `str | None` | 当前域名 |
| `emails` | `tuple[str, ...]` | 会话中的邮箱历史列表 |
| `response` | `LivewireResponse` | 原始 Livewire 响应模型 |

#### 示例

```python
result = client.create_email("kuyygtdjyrstjdzx", domain="edumail.edu.rs")
print(result.email)
```

---

### `create_random_email(*, domain: str | None = None, reload_mailbox: bool = True) -> EmailOperationResult`

#### 对应报告动作
- `callMethod.random()`

#### 用途
随机生成邮箱地址。

#### 真实运行说明
该方法是从首屏进入真实收件箱页的最常见入口之一。

#### 示例

```python
result = client.create_random_email(domain="neo.oxfor.edu.pl")
print(result.email)
```

---

### `sync_action_email(email: str) -> LivewireResponse`

#### 对应报告动作
- `fireEvent.syncEmail(email)`
- 路径：`POST /livewire/message/frontend.actions`

#### 用途
同步动作组件内部的当前邮箱状态。

---

## 5.4 收件箱组件接口 `frontend.app`

> 仅当当前页面已进入真实收件箱视图时，`frontend.app` 才可用。

### `post_frontend_app(payload: dict) -> LivewireResponse`

#### 映射接口
- `POST /livewire/message/frontend.app`

#### 用途
- 原始透传 `frontend.app` 的 Livewire payload
- 用于高级场景与调试

---

### `sync_mailbox_email(email: str) -> LivewireResponse`

#### 对应报告动作
- `fireEvent.syncEmail(email)`
- 路径：`POST /livewire/message/frontend.app`

#### 用途
同步收件箱组件的当前邮箱状态。

---

### `fetch_messages(*, email: str | None = None, sync_email: bool = True) -> MailboxState`

#### 对应报告动作
- `fireEvent.fetchMessages()`

#### 行为
- 若传入 `email` 且 `sync_email=True`，先调用 `sync_mailbox_email(email)`
- 然后发起 `fetchMessages`
- 将返回的增量 `serverMemo` 合并回本地组件状态
- 返回结构化 `MailboxState`

#### 返回值 `MailboxState`

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `email` | `str` | 当前邮箱 |
| `messages` | `tuple[MailMessage, ...]` | 邮件列表 |
| `deleted` | `tuple[int, ...]` | 已删除邮件 ID 列表 |
| `error` | `str` | 错误消息 |
| `initial` | `bool` | 是否初始状态 |
| `overflow` | `bool` | 是否溢出 |

#### `MailMessage`

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `id` | `int` | 邮件 ID |
| `subject` | `str` | 主题 |
| `sender_email` | `str` | 发件邮箱 |
| `sender_name` | `str | None` | 发件人名称 |
| `timestamp` | `Timestamp | None` | 原始时间戳 |
| `date` | `str | None` | 服务器格式化时间 |
| `datediff` | `str | None` | 相对时间 |
| `content` | `str | None` | 完整 HTML 正文 |

#### 示例

```python
state = client.fetch_messages(email="box@neo.oxfor.edu.pl")
for message in state.messages:
    print(message.subject)
```

---

### `poll_messages(*, email: str | None = None, interval_seconds: float = 5.0, timeout_seconds: float = 60.0, sync_email: bool = True) -> MailboxState`

#### 用途
以短轮询方式持续拉取邮件，直到收件箱出现至少一封邮件或超时。

#### 行为细节
- 首次轮询可自动同步邮箱
- 后续轮询默认不再重复同步同一邮箱
- 超时后抛出 `TimeoutError`

#### 示例

```python
state = client.poll_messages(email="box@neo.oxfor.edu.pl", interval_seconds=5, timeout_seconds=120)
print(state.messages[0].subject)
```

---

## 5.5 辅助接口

### `get_speculation_rules() -> dict`

#### 映射接口
- `GET /cdn-cgi/speculation`

#### 用途
获取 Cloudflare speculation/prefetch 规则。

#### 返回示例

```python
{
    "prefetch": [
        {
            "eagerness": "conservative",
            "source": "document",
            "where": {"and": [...]}
        }
    ]
}
```

---

### `post_funding_choices(url: str, *, body: bytes | str = b"", headers: dict[str, str] | None = None) -> HttpResponse`

#### 映射接口
- `POST https://fundingchoicesmessages.google.com/...`

#### 用途
对报告中出现的第三方上报接口做原样透传，以便完整覆盖报告里的全部 HTTP 接口。

#### 说明
- 非临时邮箱核心业务接口
- 不做协议封装，只做传输透传
- 典型响应为 HTTP 204

---

## 5.6 属性接口

### `current_email -> str | None`
读取当前组件状态中的活动邮箱。

- 若 `frontend.app` 已存在，优先读取收件箱组件状态
- 若 `frontend.app` 尚不存在，则回退到 `frontend.actions`
- 若首屏尚未生成邮箱，则可能为 `None`

### `available_domains -> tuple[str, ...]`
读取 `frontend.actions.serverMemo.data.domains` 中的域名列表。

### `actions_component -> LivewireComponentSnapshot`
读取当前缓存的 `frontend.actions` 组件快照。

### `app_component -> LivewireComponentSnapshot`
读取当前缓存的 `frontend.app` 组件快照。

- 如果当前页面还没有进入真实收件箱页，该属性会抛出组件不存在异常

---

## 6. 低层模型说明

### `LivewireComponentSnapshot`

```python
LivewireComponentSnapshot(
    component_id: str,
    fingerprint: dict,
    server_memo: dict,
    effects: dict,
    raw: dict,
)
```

#### 关键能力
- `build_payload(updates)`：构造标准 Livewire 请求体
- `apply_response(response)`：将增量 `serverMemo` 合并到现有组件快照
- `mailbox_state`：尝试将 `server_memo.data` 解析为 `MailboxState`

### `LivewireResponse`

```python
LivewireResponse(
    effects: dict,
    server_memo: dict,
    raw: dict,
)
```

#### 关键属性
- `redirect`：从 `effects.redirect` 读取重定向地址
- `mailbox_state`：将 `serverMemo.data` 转为 `MailboxState`

---

## 7. 错误处理

| 异常 | 说明 |
| --- | --- |
| `EdumailApiError` | 库级基础异常 |
| `EdumailTransportError` | HTTP 请求失败、Cookie 会话异常 |
| `EdumailProtocolError` | Livewire 结构不匹配、缺字段、状态失配 |
| `ComponentNotFoundError` | 页面中未找到目标组件 |
| `TimeoutError` | 轮询超时 |

---

## 8. 典型调用流程

### 8.1 创建自定义邮箱并拉取收件箱

```python
from edumail_api import EdumailClient

client = EdumailClient()
page = client.bootstrap()

print(sorted(page.components))
# 首次初始化时可能还没有 frontend.app

result = client.create_email("kuyygtdjyrstjdzx", domain="edumail.edu.rs")
state = client.fetch_messages(email=result.email)

print(result.email)
print(len(state.messages))
```

### 8.2 随机邮箱 + 轮询

```python
client = EdumailClient()
client.bootstrap()

result = client.create_random_email(domain="neo.oxfor.edu.pl")
state = client.poll_messages(email=result.email, interval_seconds=5, timeout_seconds=120)

for item in state.messages:
    print(item.subject, item.sender_email)
```

### 8.3 原始 Livewire 调用

```python
client = EdumailClient()
client.bootstrap()

payload = client.actions_component.build_payload([
    {
        "type": "callMethod",
        "payload": {
            "id": "abcd",
            "method": "setDomain",
            "params": ["edumail.edu.rs"],
        },
    }
])

response = client.post_frontend_actions(payload)
print(response.server_memo)
```

---

## 9. 测试覆盖

当前测试覆盖以下关键路径：

1. `/mailbox` 页面解析
2. 首页无 `frontend.app` 时的兼容行为
3. `set_domain()` 的 Livewire 请求构造
4. `create_email()` 的 `syncInput + create + redirect` 流程
5. `fetch_messages()` 的 `syncEmail + fetchMessages` 流程
6. `get_speculation_rules()` 辅助接口

---

## 10. 边界与限制

1. 文档和实现都基于 **2026-04-18** 的协议快照。
2. 真实运行时首页组件集合可能与报告快照不同，不能假设初始化后一定存在 `frontend.app`。
3. Livewire 的 `fingerprint/serverMemo/checksum` 高度依赖页面实时状态。
4. 若站点后续改版，优先更新 `/mailbox` 页面解析、CSRF 提取逻辑与 `serverMemo` 合并逻辑。
5. 报告未出现“删除邮箱”“删除邮件”“单独查看邮件详情”等独立接口，因此本库未臆造这些 API。
