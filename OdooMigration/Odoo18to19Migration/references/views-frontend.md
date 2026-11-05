# 18→19 视图与前端

> Zone: CORE

覆盖：Owl（**本步未变**）、`web_editor` 拆分、`kanban-box` 兼容分支移除、`target='inline'` 移除、`t-esc` 实况。

## 1. Owl：18.0 与 19.0 是同一份字节（红线）

| 分支 | `addons/web/static/lib/owl/owl.js` sha256 |
|---|---|
| 18.0 | `284adc93a9d044e338897b73e1e57250829f1dce4fb97842bb59b28b5c4d4b4e` |
| 19.0 | 同上 |
| 20.0 | 不同（文件头从 UMD 变成 `var owl = (() => {`） |

**Owl 3 是 19→20 的项。** 18→19 不要重写 JS 组件：`setup()` 强制化、prop 校验、生命周期合并这些说法，在 19.0 上找不到对应证据。

复现：

```bash
git show 18.0:addons/web/static/lib/owl/owl.js | shasum -a 256
git show 19.0:addons/web/static/lib/owl/owl.js | shasum -a 256
```

## 2. `web_editor` 消失

| 模块 | 18.0 | 19.0 |
|---|---|---|
| `html_editor` | 有 | 有 |
| `web_editor` | **有** | **无** |
| `html_builder` | 无 | **新增** |

`'depends': ['web_editor']` 在 19.0 装不上（模块不存在）。

| 用途 | 19.0 依赖 |
|---|---|
| 富文本 / 编辑器内核 | `html_editor` |
| 网站构建器 / 片段 | `html_builder` |

若模块只在 `assets` 里引用 `web_editor.assets` 而没写 depends，表现不是安装失败，而是**前端资源 404 后界面空白**——这类最难查。

## 3. `kanban-box` 兼容分支被移除

| 分支 | `kanban_arch_parser.js` |
|---|---|
| 18.0 | `:25` 定义 `LEGACY_KANBAN_BOX_ATTRIBUTE = "kanban-box"`；`:153` 打 `console.warn("'kanban-box' is deprecated, define a 'card' template instead")` |
| 19.0 | `:8` 只剩 `KANBAN_CARD_ATTRIBUTE = "card"`（兼容分支没了） |

- 18.0：写 `kanban-box` 能用，只在控制台告警。
- 19.0：**不再识别**。
- `t-name="card"` 自 18.0 起就是主名（18.0 有 46 个文件在用），所以这不是「新增写法」，是「旧别名下线」。

## 4. `target='inline'` 移除

| 分支 | `ir_actions.py` 中 `'inline'` 出现次数 |
|---|---|
| 18.0 | 1 |
| 19.0 | 0 |

`ir.actions.act_window.target` 只接受 `current` / `new` / `fullscreen` / `main`。扫 XML 与 py 里的 `target='inline'`。

## 5. `t-esc` 实况（不是本步的事）

19.0 `ir_qweb.py:2491-2492` 仍在发「Found deprecated directive @t-esc … Replace by @t-out」。自 15.0 起就是弃用状态，两版一致。顺手清可以，别记成 18→19 的断裂。

## 6. 视图校验：四条社区说法

| 说法 | 实况 |
|---|---|
| 「19.0 硬拒 `<tree>`」 | 17.5 就改了；19.0 只是没有 `tree` 这个类型，写 `<tree>` 会 `Invalid view type` |
| 「`record` 必须声明 `model`」 | 19.0 `ir_ui_view.py` 里 `model` 非 required |
| 「`oe_button_box` 必须带 name」 | 19.0 未见该校验 |
| 「xpath 校验更严」 | 无源码依据 |

后三条来自社区文章，**没有在 19.0 找到判定行**，不要写进迁移清单。

## 7. 症状索引

| 症状 | 原因 | 修法 |
|---|---|---|
| 安装失败：`web_editor not found` | 模块移除 | §2 |
| 界面空白但无后端报错 | `assets` 里引了 `web_editor.*` | §2 |
| 看板卡片不渲染 | `t-name="kanban-box"` | §3 |
| 动作打开报 `Invalid target` | `target='inline'` | §4 |
| JS 组件报 `setup` 相关错 | 其实是 20.0 的问题，不是本步 | §1 |

## 8. 红线

- 不要为 18→19 重写 Owl 组件。
- 不要看到社区文章写「Owl 3 是 19 的头号工作量」就开始排期——先跑 §1 的 sha256。
