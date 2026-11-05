# 18→19 HTTP、认证与二进制

> Zone: CORE

覆盖：`type='json'` → `jsonrpc`、`authenticate` 签名、外部 RPC 弃用、二进制/报表稳定性。

## 1. 路由：`type='json'` → `type='jsonrpc'`

| 分支 | 证据 |
|---|---|
| 18.0 | `odoo/http.py` 无相关弃用路径 |
| 19.0 | `odoo/http.py:815` — `"Since 19.0, @route(type='json') is a deprecated alias to @route(type='jsonrpc')"` |

```python
# 18
@app.route('/my/endpoint', type='json', auth='user')
def my_endpoint(self): ...

# 19
@app.route('/my/endpoint', type='jsonrpc', auth='user')
def my_endpoint(self): ...
```

- 线协议完全相同 → **不需要改任何 JavaScript**。
- 只影响 `@http.route(type='json')`；`type='http'` 不受影响。
- codemod `18.1-02-route-jsonrpc` 自动改。
- 注意口径：这是「19.0 起给的弃用别名」，不是「18.1 就强制改名」。18.0 的 `http.py` 里找不到这条路径。

## 2. `authenticate` 从 classmethod 变实例方法

| 分支 | 位置 | 签名 |
|---|---|---|
| 18.0 | `odoo/addons/base/models/res_users.py:951` | `def authenticate(cls, db, credential, user_agent_env)` |
| 19.0 | `odoo/addons/base/models/res_users.py:784` | `def authenticate(self, credential, user_agent_env)` |

- `db` 参数没了，`cls` 变 `self`：调用方从「显式传库名」变成「在当前 env 上调用」。
- 影响自定义登录控制器 / 自定义 auth；普通 RPC 客户端不受影响。

## 3. 外部 RPC 弃用（非断裂）

自 19.0 起 XML-RPC / JSON-RPC 端点被标记弃用，但**仍可用**。真正移除在 20.0 之后。18→19 只需知道，不要动集成代码。

## 4. 二进制 / 报表 / 时间

| 项 | 18→19 状态 |
|---|---|
| `fields.Binary` | 稳定 |
| Excel / PDF 报表渲染 | 稳定 |
| `zoneinfo` / 时区辅助 | 稳定（`pytz` → `zoneinfo` 属 19→20 指引） |
| `ir_qweb` 指令 | 稳定（`t-esc` 仍弃用告警，见 `views-frontend.md` §5） |

若报表模板依赖 `web_editor` 的编辑器，见 `views-frontend.md` §2。

## 5. 症状索引

| 症状 | 原因 | 修法 |
|---|---|---|
| 日志里每条 JSON 路由都有一条弃用 | `type='json'` | §1 |
| 自定义登录 `TypeError: authenticate() takes ...` | 签名变化 | §2 |
| 报表空白 | `web_editor` 依赖丢失 | `views-frontend.md` §2 |
| XML-RPC 集成突然失败 | 不该发生（仅弃用） | 检查是否误改了端点 |

## 6. 红线

- 不要因为弃用就同时改 JS 调用：线协议没变。
- 不要把 `authenticate` 的新签名写成 `authenticate(request.env, creds)` 了事——19.0 的 `authenticate` 是**实例方法**，接收 `(credential, user_agent_env)` 两个参数。
