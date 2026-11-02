# 18→19 库存与成本估值（头号断裂）

> Zone: CE

覆盖：`stock.valuation.layer` 消失、估值字段上移 `stock.move`、`product.value`、`procurement.group` 链、包装模型、`stock.picking` / `stock.move` 字段。

## 1. 估值架构：从「单据表」到「移动上的字段」

| 项 | 18.0 | 19.0 |
|---|---|---|
| 模型 | `stock.valuation.layer`（`stock_account/models/stock_valuation_layer.py:16`） | **不存在**（文件也没了） |
| 载体 | 每次入库/出库生成一条 layer | `stock.move` 上的字段 |
| 手工调值历史 | layer 上 | 新模型 `product.value`（`stock_account/models/product_value.py:17`） |

19.0 `stock_account/models/stock_move.py` 对 `stock.move` 的扩展：

| 行 | 字段 | 说明 |
|---|---|---|
| `:24` | `value` | 本次移动的估值金额（`copy=False`） |
| `:29` | `value_justification` | 估值说明（compute） |
| `:31` | `value_computed_justification` | 计算口径（compute） |
| `:34` | `value_manual` | 手工调值（compute + inverse） |
| `:36` | `standard_price` | 单位成本（compute） |
| `:40` | `price_unit` | 注释「To remove and only use value」 |
| `:42` | `is_in` | 入库且计价（compute + store） |
| `:43` | `is_out` | 出库且计价（compute + store） |
| `:44` | `is_dropship` | 直发（compute + store） |
| `:45` | `is_valued` | 是否计价（compute） |
| `:47` | `remaining_qty` | 剩余数量（compute + `search_remaining_qty`） |
| `:50` | `remaining_value` | 剩余金额（compute） |
| `:52` | `analytic_account_line_ids` | 分析行（m2m） |
| `:53` | `account_move_id` | 关联凭证 |

## 2. 改造成本

这是一次**架构换位**，不是改名。典型受影响代码：

| 18.0 写法 | 19.0 |
|---|---|
| `move.stock_valuation_layer_ids` | `move.value`（单条移动一个金额） |
| `layer.value` | `move.value` |
| `layer.remaining_value` | `move.remaining_value` |
| `layer.remaining_qty` | `move.remaining_qty` |
| `layer.quantity` | `move.quantity`（`stock.move` 自身字段） |
| `layer.unit_cost` | `move.value / move.quantity`（或 `move.standard_price`） |
| `env['stock.valuation.layer'].search([...])` | `env['stock.move'].search([('is_valued','=',True), ...])` |
| `_create_valuation_layer(...)` 覆写 | 覆写 `_compute_value` 系列（`[verify]`：具体钩子名按你们场景再定位） |
| `layer.account_move_id` | `move.account_move_id` |

历史 layer 数据在 19.0 **没有表可落**。要么升前导出成分析表，要么接受「估值历史只剩移动级汇总」。

## 3. `product.value`

手工调值历史表：

| 字段 | 行 | 说明 |
|---|---|---|
| `product_id` | `:19` | 产品 |
| `lot_id` | `:20` | 批次 |
| `move_id` | `:21` | 关联移动（`index='btree_not_null'`） |
| `value` | `:21` | 调整后的值（Monetary，required） |
| `company_id` | `:23-26` | compute + store + `precompute=True` |
| `currency_id` | `:27` | related 公司币别 |
| `date` / `user_id` | `:29` / `:30` | 审计 |
| `description` | `:32` | 说明 |
| `current_value` | `:35` | related `move_id.value` |
| `current_value_details` / `current_value_description` / `computed_value_description` | `:36-38` | 展示用 |

它不是 layer 的替代品——只记「人改过值」这件事。

## 4. 包装模型

| 18.0 | 19.0 |
|---|---|
| `stock.quant.package` | `stock.package`（`stock/models/stock_package.py:18`） |
| `stock.package_level` | **移除** |
| `stock.picking.package_level_ids` / `package_level_ids_details` | 移除 |
| `stock.move.package_level_id` | 移除 |
| — | `stock.package.history` 新增；`stock.picking.package_history_ids` / `packages_count` |
| `stock.move.picking_type_entire_packs` | 移除 |
| — | `stock.move.package_ids` 新增 |

## 5. `procurement.group` 与 `group_id` 链

| 18.0 | 19.0 |
|---|---|
| `procurement.group` 模型 | 移除 |
| `stock.move.group_id` | 移除 |
| `stock.picking.group_id` | 移除 |
| `sale.order.procurement_group_id` | 移除 |
| — | `stock.reference`（新增，**非替代**） |

`stock.reference`（`stock/models/stock_reference.py`）：`_description = 'Reference between stock documents'`，`move_ids` m2m + 计算 `picking_ids`。承接的是原 `origin` 字符串里的单据关系，不含采购分组语义。

迁移：

1. 报表按 `origin` 或 `move.sale_line_id.order_id` 重写。
2. 需要「同源单据」用 `reference_ids`。
3. 升前导出 `procurement_group` + `stock_move.group_id` 映射，否则历史口径永久丢。

## 6. `stock.picking` 字段

移除：`date`、`group_id`、`has_packages`、`package_level_ids`、`package_level_ids_details`、`move_ids_without_package`、`move_line_ids_without_package`、`move_line_exist`。

新增：`is_date_editable`、`package_history_ids`、`packages_count`、`partner_country_id`、`picking_warning_text`、`reference_ids`、`set_package_type`。

日期字段实况：

| 18.0 | 19.0 |
|---|---|
| `scheduled_date:588` | `scheduled_date:595` |
| `date_deadline:592` | `date_deadline:599` |
| `date:599` | **无** |
| `date_done:603` | `date_done:606` |

## 7. `stock.move` 字段

移除：`name`、`group_id`、`package_level_id`、`picking_type_entire_packs`、`product_packaging_id`、`product_packaging_qty`、`product_packaging_quantity`、`product_uom_category_id`、`scrapped`。

新增：`description_picking`（`:52`，compute + inverse）、`description_picking_manual`（`:53`）、`package_ids`、`packaging_uom_id`、`packaging_uom_qty`、`reference_ids`、`allowed_uom_ids`、`product_category_id`、`inventory_name`、`procurement_values`。

**`stock.move.name` 消失**：19.0 该文件里 `name` 的字段声明数为 0，取而代之是 `description_picking`（compute + inverse）与 `description_picking_manual`。拣货单、条码界面、报表里所有 `move.name` 都要改。

## 8. 症状索引

| 症状 | 原因 |
|---|---|
| `Model 'stock.valuation.layer' is not available` | 模型移除 |
| 成本报表全 0 | 还在读 layer |
| `Invalid field 'group_id' on model 'stock.move'` | 采购组链移除 |
| `Invalid field 'name' on model 'stock.move'` | 改 `description_picking` |
| 拣货单「无包裹行」筛选失效 | `move_ids_without_package` 移除 |
| 看板按 `date` 排序报错 | `date` 移除，用 `scheduled_date` |
| `Invalid field 'package_level_ids'` | `stock.package_level` 移除 |
| 包装数量为 0 | `product_packaging_qty` → `packaging_uom_qty` |

## 9. 红线

- 不要试图用 `product.value` 重建 layer 表：语义不同（前者是人工调值历史，后者是每次移动的估值记账）。
- 不要假设 OpenUpgrade 会搬估值数据：layer → move 的映射依赖业务口径（哪些 layer 对应哪条 move），只能按客户数据定。
