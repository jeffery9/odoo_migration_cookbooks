# 18→19 单位与产品

> Zone: CE

覆盖：`uom` 层级化重写、`uom.category` 移除、`factor` 语义变化、`product.packaging` 移除、`product.template` 字段。

## 1. 模型存废

| 模型 | 18.0 | 19.0 |
|---|---|---|
| `uom.category` | 有（`uom/models/uom_uom.py:12`） | **无** |
| `uom.uom` | 有（`:45`） | 有（`:18`） |
| `product.packaging` | 有 | **无** |

## 2. `uom.uom` 字段对照

| 18.0 | 19.0 | 说明 |
|---|---|---|
| `_order = "factor DESC, id"` | `_order = 'sequence, relative_uom_id, id'` | 排序依据从比值改成树 |
| — | `_parent_name = 'relative_uom_id'` / `_parent_store = True` | 物化路径树 |
| `category_id`（`:51`） | `relative_uom_id`（`:39`） | 指向父单位本身 |
| `factor`（`:54`，分类内比值） | `factor`（`:41`，`compute='_compute_factor', recursive=True, store=True`） | **同名，语义变了** |
| `factor_inv`（`:57`） | **移除** | 无对偶字段 |
| `uom_type`（`:66`） | **移除** | 树取代 bigger/reference/smaller |
| `ratio`（`:71`） | **移除** | — |
| — | `relative_factor`（`:35`，`default=1.0`） | 相对父单位的「含多少个」 |
| — | `related_uom_ids`（`:40`） | 子单位 |
| — | `parent_path`（`:42`） | `_parent_store` 路径 |
| `_sql_constraints factor_gt_zero` | `_factor_gt_zero = models.Constraint('CHECK (relative_factor!=0)', ...)`（`:44`） | 顺带换约束机制 |

`factor` 这条最危险：字段还在、类型还是 Float、加载不报错，但 18.0 是「分类内比值」、19.0 是「沿树递归算出的绝对量」。任何 `qty * uom.factor` 都要重读。

## 3. 正确换算入口

```python
qty_in_target = uom_from._compute_quantity(qty, uom_to)
price_in_target = uom_from._compute_price(price, uom_to)
```

| 方法 | 19.0 位置 |
|---|---|
| `_compute_quantity` | `uom/models/uom_uom.py:147` |
| `_compute_price` | `:196` |

不要自己乘 `factor` / `relative_factor`——层级树的边界条件（同根、跨根）由这两个方法处理。

## 4. `product.template` 字段

| 字段 | 18.0 | 19.0 | 说明 |
|---|---|---|---|
| `uom_po_id` | 有 | **移除** | 采购单位并入 `uom_ids` |
| `uom_category_id` | 有 | **移除** | category 没了 |
| `uom_ids` | 无 | **新增** | 一个产品可挂多个单位 |
| `packaging_ids` | 有 | **移除** | 见 §5 |
| `pricelist_item_count` | 有 | **移除** | 改名 `pricelist_rule_ids` |

## 5. `product.packaging` 移除的连带

- `product.template.packaging_ids` 消失。
- `stock.move.product_packaging_id` / `product_packaging_qty` / `product_packaging_quantity` 消失，改由 `packaging_uom_id` / `packaging_uom_qty`（19.0 新增）。
- POS 侧原本也在声明 `product.packaging`，一并未了。

## 6. 迁移顺序

1. 清引用：`env['uom.category']`、`category_id` 的 domain、`uom_type` 判断、`factor_inv` 计算。
2. 换换算入口（§3）。
3. 数据侧重建单位树：一个「单位族」= 一条 `relative_uom_id` 父链；父链根就是原来的 category 参考单位。
4. `product.template.uom_po_id` 的记录并到 `uom_ids`。
5. 包装：`product.packaging` 记录迁到 `packaging_uom_*`，或改用 `stock.package`（见 `inventory-valuation.md` §4）。

## 7. 症状索引

| 症状 | 原因 |
|---|---|
| `Model 'uom.category' is not available` | 模型移除 |
| 换算结果差一个数量级 | 用 `factor` 当比值乘 |
| `AttributeError: factor_inv` | 字段移除 |
| 产品表单单位下拉为空/报错 | `uom_category_id` 的 domain 还在 |
| 采购单位取不到 | `uom_po_id` 已并入 `uom_ids` |
| 包装数量为 0 | `product_packaging_qty` → `packaging_uom_qty` |

## 8. 红线

- 不要用 `relative_factor` 手算换算：它只对直接父子成立，跨层要连乘，边界（同根判定）由 `_compute_quantity` 负责。
- 不要把 `uom.category` 强行建成一个自定义模型来「保持兼容」——`stock.move.product_uom_category_id` 也一并没了，兼容层撑不住。
