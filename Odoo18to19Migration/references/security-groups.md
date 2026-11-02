# 18→19 安全：`res.groups` privilege 重构

> Zone: CORE

覆盖：`res.groups` / `res.users` 组字段改名、新模型 `res.groups.privilege`、XML 写法、ACL 文件红线。

## 1. 文件结构变化

| 版本 | `res.groups` 定义位置 |
|---|---|
| 18.0 | `odoo/addons/base/models/res_users.py:176`（与 `res.users` 同文件） |
| 19.0 | `odoo/addons/base/models/res_groups.py:10` + `res_groups_privilege.py:5` |

## 2. 字段对照

| 18.0 | 19.0 | 位置 |
|---|---|---|
| `res.groups.users` | `res.groups.user_ids` | 18.0 `res_users.py:184` → 19.0 `res_groups.py:17` |
| `res.groups.category_id` | `res.groups.privilege_id` | 18.0 `:191` → 19.0 `res_groups.py:36` |
| `res.groups.trans_implied_ids` | `res.groups.all_implied_ids`（`recursive=True`） | 18.0 `:1464` → 19.0 `res_groups.py:71` |
| 唯一约束 `(category_id, name)` | `UNIQUE (privilege_id, name)` | 18.0 `:199` → 19.0 `res_groups.py:39` |
| `res.users.groups_id` | `res.users.group_ids` | 18.0 `res_users.py:386` → 19.0 `res_users.py:257` |
| — | `res.users.all_group_ids` | 19.0 新增（含隐含组） |
| — | `res.groups.all_user_ids` | 19.0 `res_groups.py:18`（含隐含用户） |

**`res.groups` 没有 `groups_id` 字段**——18.0 和 19.0 都没有。任何 `res.groups.groups_id → group_ids` 的映射行都是凭空造的。

## 3. 新模型 `res.groups.privilege`

| 字段 | 说明 |
|---|---|
| `name:9` | 特权名（translate） |
| `description:10` | 说明 |
| `placeholder:11` | 用户表单选择框的占位文案 |
| `sequence:12` | 排序（默认 100） |
| `category_id:13` | 仍指向 `ir.module.category` |
| `group_ids:14` | `One2many('res.groups', 'privilege_id')` |

也就是说：**`ir.module.category` 没有消失**，它从 `res.groups` 挪到了 privilege 上。一个 privilege 属于一个应用分类，一组 group 属于一个 privilege。

## 4. XML 配方

19.0 官方模块写法（`addons/account/security/account_security.xml:40-44`、`:59`）：

```xml
<record model="res.groups.privilege" id="res_groups_privilege_accounting">
    <field name="name">Accounting</field>
    <field name="category_id" ref="base.module_category_accounting"/>
    <field name="sequence">7</field>
</record>

<record id="group_account_invoice" model="res.groups">
    <field name="name">Billing</field>
    <field name="privilege_id" ref="res_groups_privilege_accounting"/>
    <field name="implied_ids" eval="[(4, ref('base.group_user'))]"/>
</record>
```

- 旧写法 `<field name="category_id" ref="..."/>` 直接写在 `res.groups` 上会**报字段不存在**。
- 成员关系写 `user_ids`（18.0 是 `users`）。
- `implied_ids` 名字不变；变化的是「传递闭包」字段改叫 `all_implied_ids`。

## 5. 加载顺序

1. `res.groups.privilege` 记录要在引用它的 `res.groups` 之前（同文件里按顺序即可）。
2. `res.groups` 要在引用它们的 `ir.model.access.csv` 之前。
3. 记录规则的 `groups=` 属性按既有 group XML-ID 校验，悬空引用会在安装时报错。

## 6. ACL 文件格式不变（红线）

| 项 | 19.0 实况 |
|---|---|
| `security/ir.model.access.csv` | 存在，共 **224 个** |
| `ir.access.csv` | **0 个** |
| 列 | `id,name,model_id:id,group_id:id,perm_read,perm_write,perm_create,perm_unlink` 照旧 |

**不要**套 19→20 的 `ir.access.csv` + `operation` 转换；那条 codemod（`19.4-00-ir-access`）在 19.0 树里并不存在。

## 7. 数据迁移要点

- 升级时 `res_groups` 表的 `category_id` 列会被 `privilege_id` 取代；存量 group 的「应用分类」语义需要重建为 privilege 记录，否则用户表单的分组展示会全塌。
- `res_groups_users_rel` 关系表名**没变**（19.0 `user_ids` 仍用它），所以成员数据本身不会丢。
- 建议 `migrations/19.0/pre-migrate.py` 里先按 `category_id` 建 privilege，再回填 `privilege_id`。

## 8. 症状索引

| 症状 | 原因 | 修法 |
|---|---|---|
| 安装时 `ValueError: Invalid field 'category_id' on model 'res.groups'` | 旧 XML 写 category | §4 |
| 用户表单「应用」分组全部消失 | 存量 group 没有 `privilege_id` | §7 |
| `AttributeError: 'res.users' object has no attribute 'groups_id'` | 用户侧字段改名 | §2 |
| 隐含组不生效 | 覆写了 `trans_implied_ids` | §2（`all_implied_ids`） |
| ACL 导入报未知列 | 误套了 19→20 的格式 | §6 |
